# SAKKALKALMAZÁS
## Funkcionális specifikáció

**Webes sakkalkalmazás: a rendszer funkciói és az öt új fejlesztés követelményei**

| Kulcs | Érték |
| --- | --- |
| Projekt | Sakkalkalmazás (chess-app) |
| Dokumentum | Funkcionális specifikáció |
| Verzió | 1.1 |
| Dátum | 2026. október 28. |
| Állapot | Jóváhagyásra kész tervezet |
| Kapcsolódó dokumentumok | Rendszerterv · Tesztelési jegyzőkönyv · Bugriport |

### Verziótörténet

| Verzió | Dátum | Változás |
| --- | --- | --- |
| 0.9 | 2026.10.28. | A kiinduló rendszer funkcióinak rögzítése a forráskód és a README alapján (FR-01 … FR-19). |
| 1.1 | 2026.10.28. | Az öt új fejlesztés felvétele: magyar bábunevek, léptethető elemzés, utolsó lépés kiemelése, lehetséges lépések jelzése, partinavigáció (FR-20 … FR-24). |

### Tartalomjegyzék

1. Bevezetés
   1.1 Cél
   1.2 Hatókör
   1.3 Fogalmak
2. Általános leírás
   2.1 Szerepkörök
   2.2 Működési környezet
   2.3 Felületek
3. Meglévő funkciók követelményei
   3.1 Fiók és hitelesítés
   3.2 Játszmák
   3.3 Ellenfelek, edző és közösség
   3.4 Pontozás és áttekintés
4. Az öt új fejlesztés részletes specifikációja
   4.1 FR-20 Magyar bábunevek
   4.2 FR-21 Léptethető játszmaelemzés
   4.3 FR-22 Az utolsó lépés kiemelése
   4.4 FR-23 Lehetséges lépések jelzése
   4.5 FR-24 Lépések közötti navigáció játék közben
5. Nemfunkcionális követelmények
6. Korlátok, feltevések, nyitott kérdések
7. Nyomonkövetési mátrix

---

## 1. Bevezetés

### 1.1 Cél
A dokumentum a sakkalkalmazás funkcionális követelményeit rögzíti. Egyrészt leírja a rendszer meglévő funkcióit (FR-01 … FR-19), másrészt részletesen specifikálja az öt új fejlesztést (FR-20 … FR-24), elfogadási kritériumokkal. A technikai megvalósítás a Rendszertervben, az ellenőrzés a Tesztelési jegyzőkönyvben található.

### 1.2 Hatókör

| Hatókörben | Hatókörön kívül |
| --- | --- |
| Regisztráció, bejelentkezés, munkamenet<br>Sakkjáték embertől és Stockfish-botoktól<br>Barátok, jelenlét, meghívók<br>Elo-pontszám és ranglista<br>Tippek (edző) és játékvégi elemzés<br>Az öt új fejlesztés (FR-20 … FR-24) | Mobilalkalmazás (natív)<br>Több szerverpéldányos (skálázott) üzem<br>Versenyek, tornák, nézők (megfigyelők)<br>Játszma újraelemzése, elemzés nyitott állásból<br>Nyitókönyv-böngésző, saját variáns-szerkesztő<br>Más nyelvű felület (a felület magyar) |

### 1.3 Fogalmak

| Fogalom | Jelentés |
| --- | --- |
| Játszma (parti) | Egy sakkjáték kezdettől a végeredményig. |
| Fél-lépés (ply) | Egyetlen játékos egy lépése; a lépések számozása ezt használja (1. fél-lépés: világos első lépése). |
| SAN | Szabványos algebrai jelölés (pl. Nf3, Qxf5+, O-O), a motor és a szerver belső lépésjelölése. |
| UCI-lépés | Mezőpár-jelölés (pl. e2e4, e7e8q); a lépések tárolási formátuma. |
| FEN | Egy állás szöveges leírása. |
| Centipawn (cp) | A kiértékelés egysége: 100 cp = egy gyalog értéke. |
| Elo | Erősségpontszám; új játékos kezdőértéke 1200. |
| Stockfish | A játékerőt és az elemzést adó sakkmotor. |
| Pontszámos játszma | Olyan játszma, amelynek eredménye az Elo-t változtatja. |
| Minősítés | A lépés gyengeségének besorolása: pontatlanság, hiba, nagy hiba (a centipawn-veszteség alapján). |
| Utolsó lépés | A táblán a legutóbb megtett lépés kiinduló és célmezője. |
| Élő állás | A játszma aktuális állása; ellentéte a partitörténetben visszalépve nézett korábbi állás. |

---

## 2. Általános leírás

### 2.1 Szerepkörök

| Szerepkör | Jogosultságok |
| --- | --- |
| Vendég | Regisztrálhat és bejelentkezhet. A játék, a barátok és az elemzés bejelentkezést igényel. |
| Játékos | Játszmát hoz létre és játszik (bot vagy ember ellen), tippet kér, barátokat kezel, megnyitja saját játszmái elemzését, megnézi a ranglistát és a profilokat. |
| Rendszer | Automatikus szereplők: a Stockfish-bot, az edző (tippek), az elemző feldolgozó (worker) és az óra. |

### 2.2 Működési környezet
* **Kliens:** modern asztali és mobil böngésző (Chrome, Firefox, Edge friss verziója; Safari 16.4 vagy újabb). A felület reszponzív, 820 pixel alatt a panelek egymás alá kerülnek.
* **Nyelv:** a teljes felület magyar; a figurák és lépések megnevezése magyar (FR-20).
* **Szerver:** Docker Compose; PostgreSQL, Redis, Stockfish, opcionálisan Anthropic API az edzői és elemző szövegekhez. API-kulcs nélkül a rendszer sablonszövegekkel működik.

### 2.3 Felületek

| Képernyő | Feladata |
| --- | --- |
| Belépés / regisztráció | Fiók létrehozása és bejelentkezés. |
| Előszoba (lobby) | Új játszma indítása bot, nyitott fogadás vagy meghívó link ellen; nyitott játszmák listája. |
| Játszma | Tábla, óra, lépéslista, partinavigáció, feladás, döntetlen, tipp (FR-08 … FR-13, FR-20, FR-22 … FR-24). |
| Elemzés | Játékvégi elemzés léptethető táblával (FR-19, FR-21). |
| Barátok | Barátkérések, barátlista, jelenlét, kihívás. |
| Ranglista | Elo-sorrend a legalább 10 pontszámos játszmát játszott játékosokról. |
| Profil | Statisztika, Elo, játszmák listája az elemzés linkjével. |

---
