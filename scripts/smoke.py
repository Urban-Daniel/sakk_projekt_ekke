#!/usr/bin/env python3
"""Végponttól végpontig füstteszt a futó rendszeren (docker compose up után).

Használat:  python scripts/smoke.py [http://localhost]
Szükséges:  pip install httpx websockets
Minden lépés után kiírja, hogy sikerült-e; az első hibánál a részletekkel leáll.
"""
import asyncio
import json
import secrets
import sys

import httpx
import websockets

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost"
WS = BASE.replace("http", "ws", 1)
steps: list[tuple[str, bool, str]] = []


def step(name: str, ok: bool, detail: str = "") -> None:
    steps.append((name, ok, detail))
    print(f"[{'OK ' if ok else 'HIBA'}] {name}" + (f" – {detail}" if detail and not ok else ""))
    if not ok:
        print("\nA hiba oka valószínűleg a backend naplójában látszik:  docker compose logs backend worker --tail 80")
        sys.exit(1)


async def recv_until(ws, pred, timeout=25):
    async def loop():
        while True:
            msg = json.loads(await ws.recv())
            if pred(msg):
                return msg
    return await asyncio.wait_for(loop(), timeout)


async def main() -> None:
    name = "smoke_" + secrets.token_hex(3)
    async with httpx.AsyncClient(base_url=BASE + "/api", timeout=30) as c:
        r = await c.get("/healthz")
        step("healthz", r.status_code == 200, r.text)

        r = await c.post("/auth/register", json={"username": name, "password": "smoke-jelszo-1"})
        step("regisztráció", r.status_code == 201, r.text)
        tokens = r.json()
        h = {"Authorization": f"Bearer {tokens['access_token']}"}

        r = await c.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        step("tokenfrissítés", r.status_code == 200, r.text)
        h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r = await c.get("/users/me", headers=h)
        step("profil (Elo 1200)", r.status_code == 200 and r.json()["elo"] == 1200, r.text)

        r = await c.post("/games", json={"mode": "bot", "bot_level": "beginner", "color": "white"}, headers=h)
        step("bot elleni játszma létrehozása", r.status_code == 201, r.text)
        game_id = r.json()["id"]

        async with websockets.connect(f"{WS}/ws/presence") as pws:
            await pws.send(json.dumps({"type": "auth", "token": h["Authorization"].split()[1]}))
            await pws.send('{"type":"ping"}')
            msg = await recv_until(pws, lambda m: m["type"] == "pong", 10)
            step("jelenlét-WebSocket (ping/pong)", msg["type"] == "pong")

            async with websockets.connect(f"{WS}/ws/game/{game_id}") as ws:
                await ws.send(json.dumps({"type": "auth", "token": h["Authorization"].split()[1]}))
                state = await recv_until(ws, lambda m: m["type"] == "state", 10)
                step("játékállapot a WebSocketen", state["turn"] == "white" and state["moves"] == [])

                await ws.send(json.dumps({"type": "move", "uci": "e2e5"}))
                err = await recv_until(ws, lambda m: m["type"] == "error", 10)
                step("szabálytalan lépés elutasítva", "Szabálytalan" in err["message"], str(err))

                await ws.send(json.dumps({"type": "move", "uci": "e2e4"}))
                state = await recv_until(ws, lambda m: m["type"] == "state" and len(m["moves"]) >= 2, 40)
                step("a Stockfish-bot válaszolt", len(state["moves"]) == 2, str(state["moves"]))

                r = await c.post(f"/games/{game_id}/hint", json={"level": 1}, headers=h)
                step("edzői tipp (1. szint)", r.status_code == 200 and r.json().get("text"), r.text)
                tip = r.json()["text"]
                step("a tipp nem árulja el a lépést", state["moves"][1] not in tip.replace(" ", "").lower())

                await ws.send(json.dumps({"type": "resign"}))
                state = await recv_until(ws, lambda m: m["type"] == "state" and m["status"] == "finished", 10)
                step("feladás lezárja a játszmát", state["result"] == "0-1", str(state))

        r = await c.get("/users/me/games", headers=h)
        step("a játszma a történetben van", r.status_code == 200 and r.json()[0]["id"] == game_id, r.text)
        r = await c.get("/leaderboard")
        step("ranglista elérhető", r.status_code == 200, r.text)
        print("\nMinden lépés sikerült. (Az elemzés a háttérben készül: a 4 lépésnél rövidebb játszma nem kap elemzést.)")


asyncio.run(main())
