from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import FriendLink


async def link_between(session: AsyncSession, a: int, b: int) -> list[FriendLink]:
    q = select(FriendLink).where(or_(
        and_(FriendLink.requester_id == a, FriendLink.addressee_id == b),
        and_(FriendLink.requester_id == b, FriendLink.addressee_id == a)))
    return list((await session.scalars(q)).all())


async def is_blocked(session: AsyncSession, a: int, b: int) -> bool:
    """Igaz, ha bármelyik fél blokkolta a másikat."""
    return any(l.status == "blocked" for l in await link_between(session, a, b))


async def are_friends(session: AsyncSession, a: int, b: int) -> bool:
    return any(l.status == "accepted" for l in await link_between(session, a, b))


async def friend_ids(session: AsyncSession, uid: int) -> list[int]:
    q = select(FriendLink).where(FriendLink.status == "accepted",
                                 or_(FriendLink.requester_id == uid, FriendLink.addressee_id == uid))
    return [l.addressee_id if l.requester_id == uid else l.requester_id for l in (await session.scalars(q)).all()]
