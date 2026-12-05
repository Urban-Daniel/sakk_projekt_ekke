import json
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..db import get_session
from ..deps import get_current_user, get_hub, get_manager, get_redis
from ..models import FriendLink, Game, User
from ..services import social

router = APIRouter(prefix="/friends", tags=["friends"])


class Target(BaseModel):
    username: str


class Respond(BaseModel):
    accept: bool


class InviteBody(BaseModel):
    username: str
    base_seconds: int = Field(300, ge=0, le=7200)
    inc_seconds: int = Field(0, ge=0, le=60)
    rated: bool = False


async def _user(session: AsyncSession, username: str) -> User:
    user = await session.scalar(select(User).where(User.username == username))
    if not user:
        raise HTTPException(404, "Nincs ilyen felhasználó.")
    return user


@router.get("")
async def list_friends(user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session),
                       hub=Depends(get_hub)):
    ids = await social.friend_ids(session, user.id)
    users = (await session.scalars(select(User).where(User.id.in_(ids)))).all() if ids else []
    friends = [{"id": u.id, "username": u.username, "elo": u.elo, "status": await hub.status(u.id)} for u in users]
    links = (await session.scalars(select(FriendLink).where(FriendLink.status == "pending",
                                                            or_(FriendLink.requester_id == user.id,
                                                                FriendLink.addressee_id == user.id)))).all()
    names = {u.id: u.username for u in (await session.scalars(select(User).where(User.id.in_(
        [l.requester_id for l in links] + [l.addressee_id for l in links])))).all()} if links else {}
    return {"friends": friends,
            "incoming": [{"id": l.id, "username": names[l.requester_id]} for l in links if l.addressee_id == user.id],
            "outgoing": [{"id": l.id, "username": names[l.addressee_id]} for l in links if l.requester_id == user.id]}


@router.post("/requests", status_code=201)
async def send_request(body: Target, user: User = Depends(get_current_user),
                       session: AsyncSession = Depends(get_session), hub=Depends(get_hub)):
    target = await _user(session, body.username)
    if target.id == user.id:
        raise HTTPException(400, "Magadat nem jelölheted be.")
    if await social.is_blocked(session, user.id, target.id):
        raise HTTPException(403, "Nem küldhetsz kérelmet ennek a felhasználónak.")
    links = await social.link_between(session, user.id, target.id)
    if any(l.status in ("accepted", "pending") for l in links):
        raise HTTPException(409, "Már barátok vagytok, vagy van függő kérelem.")
    link = next((l for l in links if l.requester_id == user.id), None)
    if link:
        link.status = "pending"  # elutasított / visszavont kérelem újraküldése
    else:
        session.add(FriendLink(requester_id=user.id, addressee_id=target.id, status="pending"))
    await session.commit()
    await hub.push(target.id, {"type": "friend_request", "from": user.username})
    return {"status": "pending"}


@router.post("/requests/{link_id}/respond")
async def respond_request(link_id: int, body: Respond, user: User = Depends(get_current_user),
                          session: AsyncSession = Depends(get_session), hub=Depends(get_hub)):
    link = await session.get(FriendLink, link_id)
    if not link or link.addressee_id != user.id or link.status != "pending":
        raise HTTPException(404, "Nincs ilyen függő kérelem.")
    link.status = "accepted" if body.accept else "declined"
    await session.commit()
    await hub.push(link.requester_id, {"type": "friend_update"})
    if body.accept:
        await hub.announce(user.id)
        await hub.announce(link.requester_id)
    return {"status": link.status}


@router.delete("/requests/{link_id}", status_code=204)
async def cancel_request(link_id: int, user: User = Depends(get_current_user),
                         session: AsyncSession = Depends(get_session)):
    link = await session.get(FriendLink, link_id)
    if not link or link.requester_id != user.id or link.status != "pending":
        raise HTTPException(404, "Nincs ilyen függő kérelem.")
    link.status = "cancelled"
    await session.commit()


@router.post("/block", status_code=204)
async def block(body: Target, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    target = await _user(session, body.username)
    for l in await social.link_between(session, user.id, target.id):
        await session.delete(l)
    await session.flush()
    session.add(FriendLink(requester_id=user.id, addressee_id=target.id, status="blocked"))
    await session.commit()


@router.delete("/block/{username}", status_code=204)
async def unblock(username: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    target = await _user(session, username)
    for l in await social.link_between(session, user.id, target.id):
        if l.status == "blocked" and l.requester_id == user.id:
            await session.delete(l)
    await session.commit()


@router.delete("/{username}", status_code=204)
async def unfriend(username: str, user: User = Depends(get_current_user), session: AsyncSession = Depends(get_session)):
    target = await _user(session, username)
    for l in await social.link_between(session, user.id, target.id):
        if l.status == "accepted":
            await session.delete(l)
    await session.commit()


# ---- egykattintásos játékra hívás ----
@router.post("/invites", status_code=201)
async def send_invite(body: InviteBody, user: User = Depends(get_current_user),
                      session: AsyncSession = Depends(get_session), hub=Depends(get_hub), redis=Depends(get_redis)):
    target = await _user(session, body.username)
    if await social.is_blocked(session, user.id, target.id):
        raise HTTPException(403, "Nem hívhatod meg ezt a felhasználót.")
    if not await social.are_friends(session, user.id, target.id):
        raise HTTPException(403, "Csak barátot hívhatsz meg.")
    status = await hub.status(target.id)
    if status == "in_game":
        raise HTTPException(409, "A barátod éppen játszik.")
    if status == "offline":
        raise HTTPException(409, "A barátod nem elérhető.")
    invite_id = secrets.token_urlsafe(8)
    await redis.set(f"invite:{invite_id}", json.dumps({"from": user.id, "to": target.id, **body.model_dump(exclude={"username"})}),
                    ex=settings.invite_ttl_s)
    await hub.push(target.id, {"type": "invite", "invite_id": invite_id, "from": user.username,
                               "base_seconds": body.base_seconds, "inc_seconds": body.inc_seconds,
                               "rated": body.rated, "expires_in": settings.invite_ttl_s})
    return {"invite_id": invite_id, "expires_in": settings.invite_ttl_s}


@router.post("/invites/{invite_id}/respond")
async def respond_invite(invite_id: str, body: Respond, user: User = Depends(get_current_user),
                         session: AsyncSession = Depends(get_session), hub=Depends(get_hub),
                         redis=Depends(get_redis), manager=Depends(get_manager)):
    raw = await redis.get(f"invite:{invite_id}")
    if not raw:
        raise HTTPException(410, "A meghívó lejárt.")
    inv = json.loads(raw)
    if inv["to"] != user.id:  # idegen nem égetheti el a meghívót
        raise HTTPException(403, "Ez a meghívó nem neked szól.")
    if not await redis.getdel(f"invite:{invite_id}"):  # atomi felhasználás: csak egyszer fogadható el
        raise HTTPException(410, "A meghívó lejárt.")
    if not body.accept:
        await hub.push(inv["from"], {"type": "invite_declined", "by": user.username})
        return {"accepted": False}
    if await social.is_blocked(session, inv["from"], user.id):
        raise HTTPException(403, "A meghívó már nem érvényes.")
    if "in_game" in (await hub.status(inv["from"]), await hub.status(user.id)):
        raise HTTPException(409, "Valamelyik fél már játékban van.")
    white, black = (inv["from"], user.id) if secrets.randbelow(2) else (user.id, inv["from"])
    game = Game(id=secrets.token_urlsafe(12), white_id=white, black_id=black, rated=inv["rated"],
                base_seconds=inv["base_seconds"], inc_seconds=inv["inc_seconds"], status="active",
                white_ms=inv["base_seconds"] * 1000 or None, black_ms=inv["base_seconds"] * 1000 or None)
    session.add(game)
    await session.commit()
    await manager.start(game.id)
    await hub.push(inv["from"], {"type": "game_started", "game_id": game.id})
    return {"accepted": True, "game_id": game.id}
