# SAKKALKALMAZÁS
## Bugriport

**A fejlesztés során talált hibák, eltérések és nyitott kockázatok nyilvántartása**

| Kulcs | Érték |
| --- | --- |
| Projekt | Sakkalkalmazás (chess-app) |
| Dokumentum | Bugriport |
| Verzió | 1.0 |
| Dátum | 2026. október 28. |
| Állapot | 9 hiba javítva; 4 ellenőrzési kockázat és 5 örökölt korlát nyitott |

### Verziótörténet

| Verzió | Dátum | Változás |
| --- | --- | --- |
| 1.0 | 2026.10.28. | Első kiadás: BUG-001 … BUG-009 és KOCKÁZAT-01 … KOCKÁZAT-04, valamint a README-ben dokumentált örökölt korlátok. |

### Tartalomjegyzék

1. Alapadatok
   1.1 A hibajelentés célja és forrásai
   1.2 Súlyossági skála és állapotok
2. Összefoglaló
3. Hibalista
4. Ellenőrzési kockázatok
5. Örökölt, dokumentált korlátok
6. Részletes hibaleírások

---

## 1. Alapadatok

### 1.1 A hibajelentés célja és forrásai
A dokumentum a feltöltött projekt átvizsgálása és az öt új fejlesztés beépítése közben azonosított tételeket tartalmazza: javított hibákat, a követelményektől való eltéréseket, nyitott kockázatokat és a README-ben már rögzített, örökölt korlátokat. A tételek forrása kód- és felületátvizsgálás, a követelményekkel való összevetés és az automatizált ellenőrzések; az élő környezetben talált hibák a kézi tesztek (lásd Tesztelési jegyzőkönyv) után kerülnek ide.

> **Mit jelent a „javítva”?** A hibát a kódban kijavítottuk, és ahol lehetett, automatizált ellenőrzés igazolja. Ahol az igazolás sakkcsomagot vagy böngészőt igényel (lásd Tesztelési jegyzőkönyv, AT-11 … AT-14), a javítás élő környezetben még ellenőrzésre vár.

### 1.2 Súlyossági skála és állapotok

| Súlyosság | Jelentés |
| --- | --- |
| Kritikus | Az alkalmazás nem használható, adatvesztés vagy biztonsági rés. |
| Magas | Fő funkció nem működik, nincs kerülőmegoldás. |
| Közepes | Funkció hibás vagy hiányos, van kerülőmegoldás; vagy jelentős kockázat. |
| Alacsony | Kozmetikai, szóhasználati vagy karbantartási kérdés. |

| Állapot | Jelentés |
| --- | --- |
| Nyitott | Azonosított, még nem javított tétel vagy ellenőrzendő kockázat. |
| Javítva | A javítás elkészült. |
| Lezárva | Javítva, és a tesztelő élő környezetben igazolta. |

---

## 2. Összefoglaló

| Kategória | Összes | Javítva | Nyitott | Lezárva |
| --- | --- | --- | --- | --- |
| Hibák és eltérések (BUG) | 9 | 9 | 0 | 0 |
| Ellenőrzési kockázatok (KOCKÁZAT) | 4 | 0 | 4 | 0 |
| Örökölt, dokumentált korlátok (ÖRÖKÖLT) | 5 | 0 | 5 | 0 |
| **Összesen** | **18** | **9** | **9** | **0** |

Súlyosság szerint a hibák (BUG): 0 kritikus, 0 magas, 4 közepes (BUG-002, BUG-006, BUG-007, BUG-008), 5 alacsony. Egyik tétel sem „Lezárva”, mert élő környezetben még nem történt igazolás.

---

## 3. Hibalista

| Azon. | Cím | Súlyosság | Terület | Állapot | Felfedezés módja |
| --- | --- | --- | --- | --- | --- |
| BUG-001 | A lépéslista nyers UCI-jelölést mutat | Alacsony | Frontend / Játék | Javítva | Kód- és felületátvizsgálás |
| BUG-002 | Angol figurabetűk (Q, N, B, R, K) a tippekben és az elemzésben | Közepes | Backend + Frontend / Honosítás | Javítva | Követelmény-összevetés |
| BUG-003 | Következetlen megnevezés: „vezér” és „királynő” | Alacsony | Backend + Frontend | Javítva | Kód- és felületátvizsgálás |
| BUG-004 | Az utolsó lépés kiemelése nem sötétebb árnyalatú | Alacsony | Frontend / Tábla | Javítva | Követelmény-összevetés |
| BUG-005 | A lehetséges lépések jelzése zöld, nem szürke | Alacsony | Frontend / Tábla | Javítva | Követelmény-összevetés |
| BUG-006 | Az elemzés oldalon nincs sakktábla: a hiba helye nem látható | Közepes | Frontend / Elemzés | Javítva | Követelmény-összevetés |
| BUG-007 | LLM nélküli tartalék magyarázat nem mondja meg, miért jobb a másik lépés | Közepes | Backend / Elemzés | Javítva | Kód-átvizsgálás |
| BUG-008 | A SAN-szövegcsere regexe lookbehindet használ: régi Safarin az oldal nem töltődik be | Közepes | Frontend / Kompatibilitás | Javítva | Önellenőrzés a dokumentálás során |
| BUG-009 | Használaton kívüli CSS-szabály (`.moves`) | Alacsony | Frontend / Stílus | Javítva | Kód-átvizsgálás |

---

## 4. Ellenőrzési kockázatok

| Azon. | Cím | Súlyosság | Terület | Állapot | Leírás | Teendő |
| --- | --- | --- | --- | --- | --- | --- |
| KOCKÁZAT-01 | A chessground API-hívások nincsenek valódi könyvtárral kipróbálva | Közepes | Frontend | Nyitott | A `setAutoShapes`, `cancelMove`, `Api`/`DrawShape` típusimportok és a beépített ecsetnevek (`red`, `yellow`, `green`) a chessground 9.x ismeretén alapulnak; a környezetben a csomag nem volt telepíthető. | Az első `npm run build` és a TC-E-04 … TC-E-05, TC-P-01 teszt. Eltérés esetén az `Analysis.tsx` és a `GameView.tsx` néhány sorának módosítása. |
| KOCKÁZAT-02 | A kiemelések és pöttyök CSS-felülírásokon alapulnak | Alacsony | Frontend | Nyitott | A `.board cg-board square.…` szelektorok a chessground belső osztályneveit használják. Egy jövőbeli verzió átnevezése esetén a megjelenés az alapértelmezettre állhat vissza, hiba nélkül. | A chessground verziójának rögzítése a `package.json`-ban; vizuális regressziós ellenőrzés frissítéskor (TC-L-01, TC-P-01). |
| KOCKÁZAT-03 | A „Miért jobb?” szöveg heurisztikára épül | Közepes | Backend / Elemzés | Nyitott | Az anyagmérleg a motor főváltozatának első 4 fél-lépésére számol (páros hosszra vágva). Rövid főváltozatnál vagy hosszú cserénél a szöveg kevésbé pontos lehet; ilyenkor az értékelésváltozást adó általános szöveg jelenik meg. | Valós Stockfish-kimenetű mintajátszmák átnézése (TC-E-06, TC-E-07); szükség esetén a küszöb (`MIN_MATERIAL_LOSS`) vagy a horizont hangolása. |
| KOCKÁZAT-04 | A teljes teszt- és build-futtatás hiánya | Közepes | Teljes rendszer | Nyitott | A backend teljes tesztkészlete (87), az explain tesztek (5), a chessutil tesztek (6) és a frontend build nem futottak. A README szerint a teljes rendszer Docker + PostgreSQL + Redis + Stockfish környezetben korábban sem volt kipróbálva. | A Tesztelési jegyzőkönyv 5. fejezetének kilépési feltételei. |

---

## 5. Örökölt, dokumentált korlátok
Ezek nem az új fejlesztések hibái; a projekt README-je „Ismert korlátok” fejezetéből, illetve az új fejlesztések mellékhatásából kerültek ide, hogy egy helyen legyenek.

| Azon. | Cím | Súlyosság | Terület | Állapot | Leírás | Forrás |
| --- | --- | --- | --- | --- | --- | --- |
| ÖRÖKÖLT-01 | A játékszobák egy szerverpéldány memóriájában élnek | Közepes | Backend / Skálázás | Nyitott | Több backend-példányhoz a szobák Redis pub/sub-ra kötése még hátravan. A lépések minden lépés után mentődnek, ezért újraindítás után a játszma folytatható. | README, „Ismert korlátok” |
| ÖRÖKÖLT-02 | Újraindítás után a szoba az utoljára mentett órállást használja | Alacsony | Backend / Óra | Nyitott | Újraindításkor az óra az utolsó mentett állapotra áll vissza, ezért az eltelt idő kismértékben eltérhet a valóditól. | README, „Ismert korlátok” |
| ÖRÖKÖLT-03 | Az access/refresh token a `localStorage`-ban van | Közepes | Frontend / Biztonság | Nyitott | XSS esetén a token ellophatóvá válik; éles üzemhez httpOnly cookie javasolt. | README, „Ismert korlátok” |
| ÖRÖKÖLT-04 | A kezdő Alembic-migráció kézzel készült | Alacsony | Adatbázis | Nyitott | `alembic revision --autogenerate` futtatásával ellenőrizendő, hogy nem jelez eltérést a modellekhez képest. Az öt új fejlesztés nem módosít adatbázis-sémát. | README, „Ismert korlátok” |
| ÖRÖKÖLT-05 | A régebben mentett elemzésekben nincs „Miért jobb?” szöveg | Alacsony | Backend / Elemzés | Nyitott | A frissítés előtt mentett elemzések JSON-ja nem tartalmazza a `uci`, `best_uci`, `*_hu` és `why` mezőket. A kliens a magyar neveket és a jobb lépés nyilát visszamenőleg számolja, a `why` szöveg viszont hiányzik. Újraelemzés funkció nincs. | Új fejlesztés mellékhatása |

---

## 6. Részletes hibaleírások

### BUG-001 · A lépéslista nyers UCI-jelölést mutat

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Alacsony |
| Terület | Frontend / Játék |
| Állapot | Javítva |
| Felfedezés módja | Kód- és felületátvizsgálás |
| Leírás | Játék közben a „Lépések” lista a szerver UCI-formátumát (pl. `e2e4`, `g1f3`) írta ki, nem olvasható sakklépést. |
| Reprodukálás | 1. Indíts játszmát. 2. Lépj néhányat. 3. Nézd az oldalsó lépéslistát. |
| Elvárt viselkedés | Olvasható, magyar nevű lépések (pl. „Huszár f3”). |
| Tényleges viselkedés | Nyers UCI-karakterláncok: `e2e4`, `g1f3`. |
| Kiváltó ok | A kliens közvetlenül a `snap.moves` tömböt jelenítette meg; nem volt SAN-átalakítás. |
| Javítás | A `chessutil.replay` `chess.js`-sel visszajátssza a játszmát és SAN-t ad; a lista `sanHu()`-val magyarosítva jelenik meg, kattintható (`GameView.tsx`). |
| Igazolás | TC-N-01, AT-12 (`chessutil.test.ts`: `replay`) |

### BUG-002 · Angol figurabetűk (Q, N, B, R, K) a tippekben és az elemzésben

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Közepes |
| Terület | Backend + Frontend / Honosítás |
| Állapot | Javítva |
| Felfedezés módja | Követelmény-összevetés |
| Leírás | A 3. szintű tipp („Lépés: Nf3”), az elemzés főváltozata, a hibakártyák és az LLM által írt magyarázatok szabványos angol SAN-jelölést használtak. |
| Reprodukálás | 1. Kérj 3. szintű tippet. 2. Nyiss meg egy elemzést. |
| Elvárt viselkedés | Minden lépés és szöveg magyar figuranevekkel („Huszár f3”, „Királynő xf5”). |
| Tényleges viselkedés | Betűjeles SAN: `Nf3`, `Qxf5+`. |
| Kiváltó ok | A megjelenítés és az LLM-prompt nem tartalmazott honosítást; az LLM a bemenetben látott SAN-t idézte. |
| Javítás | Új `services/hu.py` (`san_hu`, `localize_text`), a promptokba névszabály; a szerver az LLM-kimenet ellenőrzése után cseréli a lépéseket; a kliensben `sanHu`, `localizeText` (`lib.ts`); az API új `*_hu` mezőket ad. |
| Igazolás | TC-N-02 … TC-N-08, AT-01, AT-02 |

### BUG-003 · Következetlen megnevezés: „vezér” és „királynő”

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Alacsony |
| Terület | Backend + Frontend |
| Állapot | Javítva |
| Felfedezés módja | Kód- és felületátvizsgálás |
| Leírás | A figura neve a tippekhez használt szótárban és az átváltozás-választóban „vezér” volt, a követelmény szerint „Királynő”. |
| Reprodukálás | 1. Léptess gyalogot az utolsó sorra. 2. Nézd a párbeszéd gombjait. |
| Elvárt viselkedés | Mindenhol „Királynő”. |
| Tényleges viselkedés | A gomb felirata „Vezér”, a tippszótárban „vezér”. |
| Kiváltó ok | Eltérő szóhasználat a `coach.py`-ban és a `lib.ts` `PROMO_CHOICES` listában. |
| Javítás | Egységes „királynő / Királynő”; a szótár a `hu.py`-ból épül; a prompt példái és a `test_guards.py` mintamondata frissítve. |
| Igazolás | TC-N-03, AT-02 |

### BUG-004 · Az utolsó lépés kiemelése nem sötétebb árnyalatú

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Alacsony |
| Terület | Frontend / Tábla |
| Állapot | Javítva |
| Felfedezés módja | Követelmény-összevetés |
| Leírás | A chessground alapértelmezett halványzöld kiemelését használtuk, ami világosabb az alap mezőszínnél; a követelmény sötétebb árnyalatot kér. |
| Reprodukálás | 1. Lépj. 2. Nézd a kiindulási és célmezőt. |
| Elvárt viselkedés | A két mező az alap mezőszínnél sötétebb. |
| Tényleges viselkedés | Halványzöld, világosabb kiemelés. |
| Kiváltó ok | A kiemelés színét nem írtuk felül. |
| Javítás | `styles.css`: `.board cg-board square.last-move { background-color: rgba(12, 38, 66, .38); }`; hibás lépésnél minősítés szerinti szín (`.err-*`). |
| Igazolás | TC-L-01 … TC-L-05 |

### BUG-005 · A lehetséges lépések jelzése zöld, nem szürke

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Alacsony |
| Terület | Frontend / Tábla |
| Állapot | Javítva |
| Felfedezés módja | Követelmény-összevetés |
| Leírás | Egy báburakattintás zöld pöttyöket mutatott (chessground alapstílus); a követelmény szürke pöttyöket kér. |
| Reprodukálás | 1. Kattints egy saját bábura. |
| Elvárt viselkedés | Szürke pöttyök a szabályos célmezőkön, szürke gyűrű ütésnél. |
| Tényleges viselkedés | Zöld pöttyök és gyűrű. |
| Kiváltó ok | Az alapstílus nem lett felülírva. |
| Javítás | `styles.css`: `move-dest`, `oc.move-dest`, `selected` felülírása szürke színekkel; a szabályos lépések számítása a `legalDests()` függvényben (`chessutil.ts`). |
| Igazolás | TC-P-01 … TC-P-08 |


### BUG-006 · Az elemzés oldalon nincs sakktábla: a hiba helye nem látható

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Közepes |
| Terület | Frontend / Elemzés |
| Állapot | Javítva |
| Felfedezés módja | Követelmény-összevetés |
| Leírás | Az elemzés csak táblázatot és szöveges hibakártyákat mutatott; nem lehetett végiglépkedni a játszmán, és nem látszott, hová kellett volna lépni. |
| Reprodukálás | 1. Nyiss meg egy elkészült elemzést. |
| Elvárt viselkedés | Léptethető tábla; színek és nyilak jelölik a hibát és a jobb lépést. |
| Tényleges viselkedés | Csak szöveges táblázat. |
| Kiváltó ok | Hiányzó funkció. |
| Javítás | Új `pages/Analysis.tsx` (Chessground, `setAutoShapes`, léptető gombok, billentyűk, lépéslista, „jobb lépés” nézet). |
| Igazolás | TC-E-01 … TC-E-15 |

### BUG-007 · LLM nélküli tartalék magyarázat nem mondja meg, miért jobb a másik lépés

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Közepes |
| Terület | Backend / Elemzés |
| Állapot | Javítva |
| Felfedezés módja | Kód-átvizsgálás |
| Leírás | API-kulcs hiányában (vagy védőkorlát-elutasításkor) a magyarázat általános szöveg volt; a konkrét ok (matt, ütés, anyagvesztés) nem szerepelt. |
| Reprodukálás | 1. Üres `ANTHROPIC_API_KEY` mellett nyiss elemzést. |
| Elvárt viselkedés | Konkrét, adatokból képzett indoklás. |
| Tényleges viselkedés | Általános tipp, a jobb lépés oka nélkül. |
| Kiváltó ok | A tartalék szöveg nem használta a Stockfish főváltozatát. |
| Javítás | Új `services/explain.py`: tények a főváltozatból (mattok, ütések, anyagmérleg) és determinisztikus magyar szöveg (`why` mező), minden hibás lépéshez. |
| Igazolás | TC-E-06, TC-E-07, TC-N-07, AT-11 |

### BUG-008 · A SAN-szövegcsere regexe lookbehindet használ: régi Safarin az oldal nem töltődik be

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Közepes |
| Terület | Frontend / Kompatibilitás |
| Állapot | Javítva |
| Felfedezés módja | Önellenőrzés a dokumentálás során |
| Leírás | A `lib.ts` első változata `(?<!\w)` lookbehind kifejezést tartalmazott. A Safari 16.4 előtti verziói ezt nem ismerik; a regex-literál szintaktikai hibát okoz a modul betöltésekor, így az egész alkalmazás nem indul el. |
| Reprodukálás | 1. Nyisd meg az alkalmazást Safari 16.3 vagy régebbi verzióban. |
| Elvárt viselkedés | Az alkalmazás betölt. |
| Tényleges viselkedés | Betöltési hiba (szintaktikai hiba a regex-literálnál). Régi böngészőben nem reprodukáltuk; a hibát a nyelvi támogatás alapján azonosítottuk. |
| Kiváltó ok | Lookbehind használata egy kliensoldali regexben. |
| Javítás | A minta előtte álló nem-szó karaktert fog meg (`(^|\W)`), és a cserefüggvény visszaírja. A backend Python-regexe nem érintett. |
| Igazolás | AT-02 (12/12), AT-04 |

### BUG-009 · Használaton kívüli CSS-szabály (`.moves`)

| Mező | Tartalom |
| --- | --- |
| Súlyosság | Alacsony |
| Terület | Frontend / Stílus |
| Állapot | Javítva |
| Felfedezés módja | Kód-átvizsgálás |
| Leírás | Az új lépéslista a régi kétoszlopos `.moves` szabályt feleslegessé tette. |
| Reprodukálás | – |
| Elvárt viselkedés | Nincs halott stíluskód. |
| Tényleges viselkedés | A szabály benne maradt a `styles.css`-ben. |
| Kiváltó ok | A lista átalakítása után nem takarítottuk ki. |
| Javítás | A szabály törölve. |
| Igazolás | Kódáttekintés |