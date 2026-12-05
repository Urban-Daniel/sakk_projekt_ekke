"""WebSocket végpontok. A token az első üzenetben érkezik (nem az URL-ben), így nem kerül a naplókba."""
import asyncio
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from ..security import decode_access_token

router = APIRouter()
log = logging.getLogger(__name__)


async def _authenticate(ws: WebSocket) -> int | None:
    await ws.accept()
    try:
        msg = await asyncio.wait_for(ws.receive_json(), timeout=5)
    except Exception:
        await ws.close(code=4401)
        return None
    uid = decode_access_token(msg.get("token", "")) if msg.get("type") == "auth" else None
    if uid is None:
        await ws.close(code=4401)
    return uid


@router.websocket("/ws/game/{game_id}")
async def game_ws(ws: WebSocket, game_id: str):
    uid = await _authenticate(ws)
    if uid is None:
        return
    room = await ws.app.state.manager.get_room(game_id)
    if not room or room.color_of(uid) is None:
        await ws.send_json({"type": "error", "message": "A játszma nem található vagy véget ért."})
        await ws.close(code=4404)
        return
    await room.connect(uid, ws)
    try:
        while True:
            await room.handle(uid, await ws.receive_json())
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("WebSocket-hiba (game=%s)", game_id)
    finally:
        await room.disconnect(uid, ws)


@router.websocket("/ws/presence")
async def presence_ws(ws: WebSocket):
    uid = await _authenticate(ws)
    if uid is None:
        return
    hub = ws.app.state.hub
    await hub.add(uid, ws)
    try:
        while True:
            # Ha 45 másodpercig nem jön szívverés, a kapcsolatot zombinak tekintjük.
            msg = await asyncio.wait_for(ws.receive_json(), timeout=45)
            if msg.get("type") == "ping":
                await hub.heartbeat(uid)
                await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    except Exception:
        log.exception("Jelenlét-WebSocket hiba")
    finally:
        await hub.remove(uid, ws)
