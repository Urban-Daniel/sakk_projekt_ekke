# SAKKALKALMAZÁS
## Rendszerterv

**Webes sakkalkalmazás: architektúra, adatmodell, szolgáltatások és az öt új fejlesztés műszaki terve**

| Kulcs | Érték |
| --- | --- |
| Projekt | Sakkalkalmazás (chess-app) |
| Dokumentum | Rendszerterv |
| Verzió | 1.1 |
| Dátum | 2026. október 28. |
| Állapot | Jóváhagyásra kész tervezet |
| Kapcsolódó dokumentumok | Funkcionális specifikáció · Tesztelési jegyzőkönyv · Bugriport |

### Verziótörténet

| Verzió | Dátum | Változás |
| --- | --- | --- |
| 0.9 | 2026.10.28. | A kiinduló rendszer műszaki leírása a forráskód alapján. |
| 1.1 | 2026.10.28. | Az öt új fejlesztés műszaki terve: `hu.py`, `explain.py`, bővített elemzési rekord, `chessutil.ts`, `StepNav.tsx`, `Analysis.tsx`, kiemelések CSS-e. |

### Tartalomjegyzék

1. Bevezetés
   1.1 Cél és hatókör
   1.2 Tervezési alapelvek
2. Architektúra
   2.1 Áttekintés
   2.2 Technológiai verem
3. Backend tervezés
   3.1 Modulok
   3.2 Játszmaszoba és WebSocket-protokoll
   3.3 Óra, bot, pontozás
   3.4 Edző és védőkorlátok
   3.5 Játékvégi elemzés
   3.6 Hibamagyarázat (`explain.py`)
   3.7 Honosítás (`hu.py`)
4. Adatmodell
   4.1 Adatszótár
5. Interfészek (REST API)
6. Frontend tervezés
   6.1 Modulok
   6.2 Visszajátszás és navigáció (FR-24)
   6.3 Lehetséges lépések és kiemelések (FR-22, FR-23)
   6.4 Az elemzés nézet (FR-21)
7. Biztonság
8. Telepítés és üzemeltetés
   8.1 Indítás
   8.2 Konfiguráció (környezeti változók)
   8.3 Megfigyelhetőség
9. Tesztelési stratégia
10. Tervezési döntések
11. Korlátok és kockázatok

---

## 1. Bevezetés

### 1.1 Cél és hatókör
A dokumentum a sakkalkalmazás felépítését írja le: az architektúrát, a komponenseket, az adatmodellt, az interfészeket és az üzemeltetési szempontokat. Kiemelten tárgyalja az öt új fejlesztés (FR-20 … FR-24) műszaki megoldását. A követelmények a Funkcionális specifikációban találhatók.

### 1.2 Tervezési alapelvek
* **A szabályok a szerveren élnek.** Minden lépést a szerver ellenőriz; a kliens csak megjelenít és javasol. A kliens saját szabályszámítása (pöttyök, visszajátszás) kizárólag megjelenítési célú.
* **A motor nem blokkol.** A Stockfish külön folyamatokban fut, minden hívás időkorlátos és awaitelhető; a hosszú elemzés háttérfeldolgozóba kerül.
* **Belső és megjelenített jelölés szétválasztása.** Belül szabványos SAN és UCI van (motor, védőkorlátok, tárolás); a magyar nevek csak a megjelenítési rétegben keletkeznek.
* **Az LLM opcionális és korlátozott.** API-kulcs nélkül minden funkció működik sablonszöveggel; az LLM kimenetét védőkorlátok ellenőrzik, mielőtt a felhasználó látná.
* **Visszafelé kompatibilitás.** Az adatbázis sémája nem változik; az elemzés JSON-ja csak bővül, a régi rekordok olvashatók maradnak.

---

## 2. Architektúra

### 2.1 Áttekintés
A rendszer öt konténerből áll (Docker Compose; 1. ábra). A böngészőből érkező kéréseket a Caddy fogadja: a statikus kliensfájlokat kiszolgálja, az `/api/*` és `/ws/*` útvonalakat a backendnek továbbítja. A játszmaállapot és a lépések a PostgreSQL-ben, a jelenlét, a bejelentkezési korlát és a feladatsor a Redisben van.

| Szolgáltatás | Technológia | Feladat |
| --- | --- | --- |
| `web` | Caddy + statikus kliens | A felépített React-kliens kiszolgálása, reverse proxy, automatikus HTTPS (`SITE_ADDRESS`), gzip tömörítés. Az ismeretlen útvonalak az `index.html`-re esnek (kliensoldali útválasztás). |
| `backend` | FastAPI (async) | REST API, WebSocket-kapcsolatok, játszmaszobák, óra, bot, edző. Saját Stockfish-folyamatkészletet futtat. |
| `worker` | Arq | A lezárt játszmák háttérben futó elemzése (Stockfish, minősítés, hibamagyarázat, opcionális LLM). |
| `db` | PostgreSQL 16 | Felhasználók, tokenek, barátságok, játszmák, elemzések. |
| `redis` | Redis 7 | Jelenlét, bejelentkezési korlát számlálók, az elemzési feladatsor. |

```
                       +-----------------------------------+
                       |             Böngésző              |
                       |     React + TypeScript + Vite     |
                       |       Chessground, chess.js       |
                       +-----------------+-----------------+
                                         | HTTP, WebSocket
                                         v
                       +-----------------------------------+
                       |            web (Caddy)            |
                       |    statikus fájlok, reverse proxy |
                       |    /api/* és /ws/* -> backend     |
                       +--------+-----------------+--------+
                                |                 |
                                v                 v
+---------------------------------------------------------------------------------+
|                               backend (FastAPI)                                 |
|                                                                                 |
|   +-------------------------------+         +-------------------------------+   |
|   |         REST routerek         |         |           WebSocket           |   |
|   |    auth · users · friends     |         |     /ws/game · /ws/presence   |   |
|   |       games · leaderboard     |         +---------------+---------------+   |
|   +---------------+---------------+                         |                   |
|                   |                                         v                   |
|                   v                         +-------------------------------+   |
|   +-------------------------------+         |          GameManager          |   |
|   |         Edző (coach)          |         |       GameRoom · Clock        |   |
|   |           + guards            |         +---------------+---------------+   |
|   +-------+---------------+-------+                         |                   |
|           |               |                                 |                   |
|           |               +----------------+----------------+                   |
|           |                                |                                    |
|           |                                v                                    |
|           |                 +-------------------------------+                   |
|           |                 |          EnginePool           |                   |
|           |                 |           Stockfish           |                   |
|           |                 +-------------------------------+                   |
+-----------|---------------------------------------------------------------------+
            |                                         |
            | (opcionális)                            | (mentés)
            v                                         v
+-----------------------+               +---------------------------+
|     Anthropic API     |               |        PostgreSQL         |
|  (edző és elemző is)  |               +---------------------------+
+-----------------------+                             ^
            ^                                         |
            |                                         | (mentés)
+-----------|-----------------------------------------|---------------------------+
|           |                    worker (Arq)         |                           |
|           |                                         |                           |
|   +-------+-----------------------------------------+-------+                   |
|   |                     Játékvégi elemzés                   |                   |
|   |               analysis · classify · explain             |                   |
|   +----------------------------+----------------------------+                   |
|                                |                                                |
|                                v                                                |
|                 +-------------------------------+                               |
|                 |          EnginePool           |                               |
|                 |           Stockfish           |                               |
|                 +-------------------------------+                               |
+---------------------------------------------------------------------------------+
                                 ^
                                 | elemzési feladat
                 +---------------+---------------+
                 |             Redis             |
                 |     jelenlét · korlátozás ·   |
                 |           feladatsor          |
                 +-------------------------------+
```
*1. ábra: A rendszer komponensei és kapcsolataik*

### 2.2 Technológiai verem

| Réteg | Technológia |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy (async, asyncpg), Alembic, python-chess, argon2, JWT (HS256), Arq, Redis kliens |
| Sakkmotor | Stockfish (UCI), folyamatkészletként; bot-erősség: Skill Level, UCI_Elo, mélység és időkorlát kombinációja |
| LLM (opcionális) | Anthropic API; az edzői tippekhez és az elemzés magyarázataihoz |
| Frontend | React, TypeScript, Vite, Chessground (tábla), chess.js (szabályok, visszajátszás) |
| Tesztelés | pytest (SQLite és fakeredis a Postgres/Redis helyett), vitest |
| Üzemeltetés | Docker Compose, Caddy |

---