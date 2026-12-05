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

## 3. Meglévő funkciók követelményei
A meglévő funkciókat a forráskód és a README alapján rögzítettük. A „P” oszlop a prioritás (M = kötelező, F = fontos).

### 3.1 Fiók és hitelesítés

| Azon. | Követelmény | P |
| --- | --- | --- |
| FR-01 | Regisztráció. A felhasználónév 3–24 karakter (betű, szám, aláhúzás), egyedi; a jelszó 8–128 karakter. A jelszót a rendszer argon2 hash-ként tárolja. | M |
| FR-02 | Bejelentkezés. Sikeres belépés után a rendszer rövid élettartamú belépési jelet (15 perc) és frissítő jelet (14 nap) ad. | M |
| FR-03 | Munkamenet-frissítés. A lejárt belépési jelet a kliens a frissítő jellel cseréli. A frissítő jelből csak a hash tárolódik. | M |
| FR-04 | Kijelentkezés. A frissítő jel visszavonódik. | M |
| FR-05 | Bejelentkezési korlátozás. Felhasználónév szerint 5 sikertelen kísérlet után 10 percre zárolás; IP-címre tágabb keret (négyszeres). | M |

### 3.2 Játszmák

| Azon. | Követelmény | P |
| --- | --- | --- |
| FR-06 | Játszma létrehozása. A játékos színt (világos, sötét, véletlen), pontszámos jelleget és időkontrollt (alapidő + növekmény) választ. Módok: bot ellen, nyitott játszma (lobby), meghívó link. | M |
| FR-07 | Csatlakozás. Nyitott játszmához vagy meghívó linkkel lehet csatlakozni; a játszma a második játékos belépésekor indul. | M |
| FR-08 | Lépés és szabályellenőrzés. A szerver minden lépést ellenőriz (szabályosság, soron levő fél); szabálytalan lépést elutasít. Gyalogátváltozásnál a játékos bábut választ. A lépések a szerveren mentődnek. | M |
| FR-09 | Sakkóra. Szerveroldali óra (alapidő + növekmény). Emberek között az óra az első lépéspár után indul. Bot ellen nincs óra. Az idő lejártakor a játszma lezárul. | M |
| FR-10 | A játszma vége. Matt, patt és szabály szerinti döntetlen; feladás; döntetlenajánlat (ajánlás, elfogadás, elutasítás); időtúllépés. A lezárás rögzíti az eredményt és az okot. | M |
| FR-11 | Újracsatlakozás. Kapcsolatszakadás után 45 másodperces türelmi idő; ezen belül a játszma folytatható, utána az eredmény rögzül. Újraindítás után a játszma a mentett lépésekből folytatható. | F |

### 3.3 Ellenfelek, edző és közösség

| Azon. | Követelmény | P |
| --- | --- | --- |
| FR-12 | Bot ellenfél. Nyolc szint a Stockfish erősségének korlátozásával. Csak a kalibrált szintek (Haladó és felette) adhatnak Elo-pontot. | M |
| FR-13 | Edző (tippek). Játszmánként legfeljebb 5 tipp, három szinten: 1. általános irány, 2. a lényeges figura vagy terület, 3. a konkrét lépés. Az 1–2. szint nem árulhatja el a lépést (védőkorlát). API-kulcs nélkül sablonszöveg. Tipp csak a saját lépés előtt kérhető; pontszámos játszmában emberi ellenfél ellen nem kérhető; bot elleni pontszámos játszmában a tipp kérése után a játszma pontszám nélkülivé válik. | F |
| FR-14 | Barátok. Barátkérés küldése, elfogadása, elutasítása, visszavonása; barát törlése; felhasználó tiltása és a tiltás feloldása. | F |
| FR-15 | Jelenlét és kihívás. A barátok online állapota (szívverés, 45 másodperces időkorlát); játszmára hívás, a meghívó 60 másodpercig érvényes. | F |

### 3.4 Pontozás és áttekintés

| Azon. | Követelmény | P |
| --- | --- | --- |
| FR-16 | Elo és statisztika. Kezdőérték 1200. K-faktor: az első 30 pontszámos játszmában 40, utána 20, 2400 felett 10. Emberek között a két K átlagával, így a változás zéróösszegű. Bot ellen csak az ember pontja változik: nyereség legfeljebb 12; 200 ponttal gyengébb bot ellen nincs pontszerzés. A győzelem/vereség/döntetlen számláló minden játszmánál frissül. | M |
| FR-17 | Ranglista. Elo szerint csökkenő sorrend, lapozható; csak a legalább 10 pontszámos játszmát játszott játékosokkal. | F |
| FR-18 | Profil és játszmalista. Statisztika, Elo és a játékos lejátszott játszmái. | F |
| FR-19 | Játékvégi elemzés (alap). Legalább 4 fél-lépéses játszma lezárása után a rendszer automatikusan, háttérben elemzést készít Stockfish-sel (mélység 14). Lépésenként: értékelés előtte/utána, centipawn-veszteség, minősítés (pontatlanság $\ge 50$, hiba $\ge 100$, nagy hiba $\ge 300\text{ cp}$; a kiértékelés $\pm 1000\text{ cp}$-re vágva; a nyitás első fél-lépései külön szabály szerint minősülnek, megadott nyitókönyv esetén a könyvi lépések „nyitás” besorolást kapnak), legjobb lépés és főváltozat. Oldalanként átlagos veszteség, számlálók és a legrosszabb legfeljebb 5 hiba szöveges magyarázata (LLM vagy sablon). | M |

---
