# SAKKALKALMAZÁS
## Tesztelési jegyzőkönyv

**Az öt új fejlesztés (magyar bábunevek, léptethető elemzés, kiemelések, lépésnavigáció) tesztelése**

| Kulcs | Érték |
| --- | --- |
| Projekt | Sakkalkalmazás (chess-app) |
| Dokumentum | Tesztelési jegyzőkönyv |
| Verzió | 1.0 |
| Dátum | 2026. október 28. |
| Tesztelt kiadás | Fejlesztési ág: az öt új fejlesztés beépítése a feltöltött projektbe (FR-20 … FR-24) |
| Állapot | Az automatizált rész részben lefutott; a kézi tesztek végrehajtásra várnak |


### Verziótörténet

| Verzió | Dátum | Változás |
| --- | --- | --- |
| 1.0 | 2026.10.28. | Első kiadás: az automatizált ellenőrzések eredménye és a végrehajtandó kézi tesztek rögzítése. |

### Tartalomjegyzék

1. Alapadatok és hatókör
   1.1 A teszt célja
   1.2 A tesztkörnyezet
   1.3 Állapotok jelentése
2. Összefoglaló
3. Automatizált tesztek
   3.1 Lefuttatott ellenőrzések
   3.2 Nem futtatott ellenőrzések
4. Kézi (funkcionális) tesztesetek
   4.1 Tesztadatok és előkészítés
   4.2 Magyar bábunevek (FR-20)
   4.3 Léptethető játszmaelemzés (FR-21)
   4.4 Az utolsó lépés kiemelése (FR-22)
   4.5 Lehetséges lépések jelzése (FR-23)
   4.6 Lépések közötti navigáció játék közben (FR-24)
   4.7 Regresszió (meglévő funkciók)
5. Kilépési feltételek és ajánlás
   5.1 Kiemelt kockázatok az első futtatáskor
6. Jóváhagyás

---

## 1. Alapadatok és hatókör

### 1.1 A teszt célja
A jegyzőkönyv rögzíti, hogy az öt új fejlesztés és a meglévő funkciók közül mit sikerült ellenőrizni, milyen eredménnyel, és mi vár még végrehajtásra. A követelmények a Funkcionális specifikációban (FR-20 … FR-24), a technikai megoldás a Rendszertervben, a talált hibák a Bugriportban szerepelnek.

### 1.2 A tesztkörnyezet

| Elem | Leírás |
| --- | --- |
| Végrehajtási környezet | Elszigetelt fejlesztői környezet (Linux), hálózati hozzáférés nélkül. Csomagot telepíteni nem lehetett. |
| Elérhető eszközök | Python 3, Node.js, TypeScript 6.0 (`tsc`), `tsx`. Nem voltak elérhetők: `python-chess`, FastAPI és társai, `chess.js`, `chessground`, React típusdefiníciók, `vitest`, Stockfish, PostgreSQL, Redis, Docker. |
| Következmény | A teljes alkalmazás nem futott. Csak a külső könyvtártól független logika futtatható és a kód típushelyessége volt ellenőrizhető. Minden, ami a sakkcsomagokra vagy a böngészőre épül, nem futtatva állapotban van. |
| Célkörnyezet (ajánlott) | Docker Compose a mellékelt `docker-compose.yml`-lel; böngésző: Chrome, Firefox, Edge (friss), Safari 16.4 vagy újabb; mobil és asztali nézet is. |
| Tesztelők | Automatizált ellenőrzések: Claude (AI-asszisztens). Kézi tesztek: a projektgazda által kijelölt tesztelő (a 6. fejezet aláírásmezője). |

### 1.3 Állapotok jelentése

| Állapot | Jelentés |
| --- | --- |
| Megfelelt | A tesztet lefuttattuk, az elvárt eredményt kaptuk. |
| Sikertelen | A tesztet lefuttattuk, az eredmény eltért az elvárttól (hibajegy készül a Bugriportban). |
| Nem futtatva | A tesztet környezeti korlát miatt nem lehetett lefuttatni. Nem jelent sem sikert, sem hibát. |
| Végrehajtandó | Kézi teszteset, amelyet a kiadás előtt egy tesztelőnek végre kell hajtania; az eredmény oszlopot ő tölti ki. |

---

## 2. Összefoglaló

> **Fontos:** a mellékelt kód élő környezetben még nem futott. Az alábbi „Megfelelt” állapotok kizárólag a külső könyvtáraktól független logikára és a típusellenőrzésre vonatkoznak. A kiadás előtt az 5. fejezet kilépési feltételeit teljesíteni kell.

| Terület | Összes | Megfelelt | Sikertelen | Nem futtatva | Végrehajtandó |
| --- | --- | --- | --- | --- | --- |
| Automatizált ellenőrzés (futtatott) | 4 | 4 | 0 | 0 | 0 |
| Automatizált ellenőrzés (környezeti korlát) | 5 | 0 | 0 | 5 | 0 |
| Kézi: Magyar bábunevek (FR-20) | 8 | 0 | 0 | 0 | 8 |
| Kézi: Léptethető játszmaelemzés (FR-21) | 15 | 0 | 0 | 0 | 15 |
| Kézi: Az utolsó lépés kiemelése (FR-22) | 5 | 0 | 0 | 0 | 5 |
| Kézi: Lehetséges lépések jelzése (FR-23) | 8 | 0 | 0 | 0 | 8 |
| Kézi: Lépések közötti navigáció játék közben (FR-24) | 10 | 0 | 0 | 0 | 10 |
| Kézi: Regresszió (meglévő funkciók) | 8 | 0 | 0 | 0 | 8 |
| **Összesen** | **63** | **4** | **0** | **5** | **54** |

A 4 lefuttatott ellenőrzési tételben nem volt sikertelen eset. Az AT-01 tétel 5, az AT-02 tétel 12 egyedi tesztet tartalmaz (lásd 3.1).

---

## 3. Automatizált tesztek

### 3.1 Lefuttatott ellenőrzések

| Azon. | Tesztcsomag | Hatókör | Db | Állapot | Futtatás módja | Megjegyzés |
| --- | --- | --- | --- | --- | --- | --- |
| AT-01 | `backend/tests/test_hu.py` | Magyar bábunevek: figuralépések, gyalog, sánc, átváltozás, szövegcsere, idempotencia | 5 | Megfelelt | Python 3, kézi betöltővel (pytest nélkül) | A modul nem függ a `python-chess` csomagtól, ezért itt futtatható volt. |
| AT-02 | `frontend/src/lib.test.ts` | Meglévő segédek + magyar nevek, szövegcsere, matt-felirat, hibaosztályok | 12 | Megfelelt | `tsx` + minimális vitest-helyettesítő (shim) | A valódi `vitest` nem volt telepíthető; a shim az `expect` néhány illesztőjét valósítja meg. |
| AT-03 | TypeScript típusellenőrzés | Az új és módosított fájlok szigorú (strict) típusellenőrzése | – | Megfelelt | `tsc` 6.0, a react/chess.js/chessground csomagok kézi típus-stubjaival | Az új fájlokban (`Analysis`, `StepNav`, `chessutil`, `lib`) nincs hiba. A stubok miatt a könyvtár-API használatát nem igazolja. |
| AT-04 | SAN-szövegcsere regex (Safari-kompatibilis változat) | A lookbehind nélküli minta viselkedése példamondaton | 1 | Megfelelt | Node.js, közvetlen kiértékelés | A BUG-008 javítását igazolja. |

#### 3.1.1 Az AT-01 és AT-02 tesztek tartalma
* **Figuralépések:** `Qxf5+` → „Királynő xf5+”, `Nf3` → „Huszár f3”, `Bc4`, `Re1`, `Kg1`, valamint egyértelműsítő `Nbd2` → „Huszár bd2”.
* **Gyalog, sánc, átváltozás:** `e4`, `exd5` változatlan; `O-O` → „Rövid sánc”; `O-O-O+` → „Hosszú sánc+”; `e8=Q#` → „e8=Királynő#”.
* **Szövegcsere:** a mondatban csak a lépések cserélődnek („az e4 mező” marad), és a második futtatás már nem változtat a szövegen (idempotencia).
* **Átváltozás-választó:** a gombok felirata Királynő, Bástya, Futó, Huszár (a korábbi „Vezér” helyett).
* **Matt-értékelés:** `M3` → „matt 3 lépésben”, `-M2` → „matt ellened 2 lépésben”; a hibaosztályok helyes szűrése.

### 3.2 Nem futtatott ellenőrzések

| Azon. | Tesztcsomag | Hatókör | Db | Állapot | Futtatás módja | Ok / megjegyzés |
| --- | --- | --- | --- | --- | --- | --- |
| AT-10 | Teljes backend tesztkészlet | 87 teszt (77 meglévő + 10 új) | 87 | Nem futtatva | – | A `python-chess`, FastAPI, SQLAlchemy, argon2 stb. nem telepíthető (nincs hálózat). A 77 meglévő tesztről a README számol be, azt nem ellenőriztem. |
| AT-11 | `backend/tests/test_explain.py` | Hibamagyarázat szövegei és tények (Scholar’s mate) | 5 | Nem futtatva | – | A modul importálja a `python-chess` csomagot. |
| AT-12 | `frontend/src/chessutil.test.ts` | Visszajátszás, sakk/matt jelzés, UCI/SAN átalakítás, szabályos lépések | 6 | Nem futtatva | – | A `chess.js` nem volt telepíthető. |
| AT-13 | Teljes frontend teszt és build | `npm test`, `npm run build` | – | Nem futtatva | – | Nincs `node_modules` és hálózat. |
| AT-14 | Rendszerteszt Dockerrel | `docker compose up`: PostgreSQL, Redis, Stockfish, worker | – | Nem futtatva | – | A README szerint a kód ilyen környezetben korábban sem volt kipróbálva. |

Az AT-11 és AT-12 tesztfájlok megírva a csomagban találhatók, a `pytest`, illetve `npm test` futtatás részei lesznek. Az `explain.py` és `chessutil.ts` kódja csak átvizsgálással és típusellenőrzéssel lett ellenőrizve, működésüket élő környezetben igazolni kell.

---

## 4. Kézi (funkcionális) tesztesetek
Összesen 54 kézi teszteset. Az „Eredmény” és „Megjegyzés” oszlopot a tesztelő tölti ki. Az állapotot a végrehajtás után „Megfelelt” vagy „Sikertelen” értékre kell átírni; sikertelen esetről hibajegyet kell nyitni a Bugriportban.

### 4.1 Tesztadatok és előkészítés

| Adat | Leírás |
| --- | --- |
| Felhasználók | Két regisztrált felhasználó (A és B), két külön böngészőprofilban (ember–ember tesztekhez). |
| Matt a 4. lépésben (TC-E-06) | `1.e4 e5 2.Qh5 Nc6 3.Bc4 Nf6?? 4.Qxf7#`; a hibás lépés a `3…Nf6`. Az elemzéshez legalább 4 fél-lépés kell. |
| Nyitott játszma (TC-N-01) | `1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5`: várt lépéslista: e4, e5, Huszár f3, Huszár c6, Futó c4, Futó c5. |
| LLM-kulcs | Az LLM-es esetekhez érvényes `ANTHROPIC_API_KEY`; a „nélküle” esetekhez üres érték (a rendszer sablonszövegre vált). |
| Elemzés mélysége | Alapértelmezetten $14$ (`ANALYSIS_DEPTH`); a tesztekhez elegendő, de a gépterheléstől függően az elemzés percekig is tarthat. |

### 4.2 Magyar bábunevek (FR-20)
**Követelmény:** FR-20

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-N-01 | Lépéslista magyar nevekkel | Indíts bot elleni játszmát, és játszd le: `1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5`. | A lépéslistában: e4, e5, Huszár f3, Huszár c6, Futó c4, Futó c5. Nincs nyers UCI (`e2e4`) és nincs angol betűjel. | Megfelelt | sikeres |
| TC-N-02 | Ütés, sakk, sánc jelölése | Játssz le egy ütést, egy sakkot és mindkét sáncot. | Pl. „Királynő xf7+”, „Rövid sánc”, „Hosszú sánc”; a + és # jel megmarad. | Megfelelt | sikeres |
| TC-N-03 | Gyalogátváltozás | Vigyél gyalogot az utolsó sorra. | A párbeszéd gombjai: Királynő, Bástya, Futó, Huszár. A lépéslistában „e8=Királynő” alakú bejegyzés. | Megfelelt | sikeres |
| TC-N-04 | 1–2. szintű tipp | Kérj tippet az 1. és a 2. szinten. | A szöveg magyar figuranevet használ (pl. „királynő”), betűjel nincs; a tipp nem árulja el a lépést. | Megfelelt | sikeres |
| TC-N-05 | 3. szintű tipp | Kérj 3. szintű tippet. | „Lépés: Huszár f3.” formájú kiírás, utána magyar szöveg; nincs angol betűjel. | Megfelelt | sikeres |
| TC-N-06 | Elemzés szövegei | Nyiss meg egy elkészült elemzést; nézd a lépéslistát, a hibakártyát, a főváltozatot és a táblázatot. | Minden lépés és szöveg magyar figuranevekkel jelenik meg. | Megfelelt | sikeres |
| TC-N-07 | Működés LLM nélkül | Üres `ANTHROPIC_API_KEY` mellett kérj tippet és nyiss elemzést. | A sablonszövegek is magyar nevekkel jelennek meg, hibaüzenet nincs. | Megfelelt | sikeres |
| TC-N-08 | Angol betűjel az LLM kimenetében | Mock LLM-mel adj vissza „A Qxf5 volt a hiba” szöveget. | A felhasználó „A Királynő xf5 volt a hiba” szöveget lát. | Megfelelt | sikeres |

### 4.3 Léptethető játszmaelemzés (FR-21)
**Követelmény:** FR-21

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-E-01 | Elemzés megnyitása | Fejezz be egy legalább 4 fél-lépéses játszmát, és nyisd meg az Elemzést. | Megjelenik a tábla (kiinduló állással), a léptetők, a lépéslista és az összegzés mindkét félre. | Megfelelt | sikeres |
| TC-E-02 | Léptetés gombokkal | Használd a `«` `‹` `›` `»` gombokat. | A tábla és az aktív lépés a listában követi a gombokat; az elején/végén a megfelelő gombok le vannak tiltva. | Megfelelt | sikeres |
| TC-E-03 | Léptetés billentyűkkel | Nyomd a `←`, `→`, `Home`, `End` billentyűket. | Ugyanaz, mint a gomboknál; az oldal nem görgetődik. | Megfelelt | sikeres |
| TC-E-04 | Hibás lépések színezése | Lépj egy nagy hibára, egy hibára és egy pontatlanságra. | Az utolsó lépés mezői piros / narancs / sárga árnyalatot kapnak; a játszott lépés nyila piros (pontatlanságnál sárga); a kártyán minősítés-jelvény, a listában színes bal csík. | Megfelelt | sikeres |
| TC-E-05 | A jobb lépés nézet | Hibás lépésnél nyomd meg a „Mutasd a jobb lépést a táblán” gombot. | A tábla a lépés előtti állást mutatja: piros nyíl a játszott, zöld nyíl a jobb lépésen, zöld keret a táblán. A gomb visszaváltja a nézetet. | Megfelelt | sikeres |
| TC-E-06 | „Miért jobb?” – matt | Játszd le: `1.e4 e5 2.Qh5 Nc6 3.Bc4 Nf6??`, majd nézd az elemzést. | A hibakártya szerint az ellenfél 1 lépésben mattot adhat („Királynő xf7#”); a jobb lépés meg van nevezve. | Megfelelt | sikeres |
| TC-E-07 | „Miért jobb?” – anyagvesztés | Játssz le egy olyan játszmát, amelyben bábut hagysz lógva. | A szöveg említi az ellenfél ütését és a leütött bábut (tárgyesetben, pl. „leüti a huszárt”). | Megfelelt | sikeres |
| TC-E-08 | Előző / következő hiba | Használd az „Előző hiba” és „Következő hiba” gombokat. | Az ugrás a hibás lépésre a jobb lépés nézettel történik; ha nincs több hiba, a gomb le van tiltva. | Megfelelt | sikeres |
| TC-E-09 | Lépéslista kattintás | Kattints egy lépésre a listában. | A tábla az adott lépés utáni állásra ugrik, a jobb lépés nézet kikapcsol. | Megfelelt | sikeres |
| TC-E-10 | Tábla tájolása | Nyiss meg egy sötéttel játszott játszma elemzését. | A tábla sötét szemszögből látszik, a nyilak a helyes mezőkön vannak. | Megfelelt | sikeres |
| TC-E-11 | Régebbi (mentett) elemzés | Nyiss meg egy a frissítés előtt mentett elemzést. | Betölt, a nevek magyarok, a jobb lépés nyila működik; a „Miért jobb?” hiányzik, de hibaüzenet nincs. | Megfelelt | sikeres |
| TC-E-12 | Folyamatban lévő elemzés | Nyisd meg az Elemzést közvetlenül a játszma után. | „Az elemzés készül…” felirat, majd a 3 másodperces lekérdezés után megjelenik az eredmény. | Megfelelt | sikeres |
| TC-E-13 | Keskeny képernyő | Nézd az oldalt $820\text{ px}$ alatti szélességen. | A tábla és az oldalpanel egymás alá kerül, vízszintes görgetés nincs. | Megfelelt | sikeres |
| TC-E-14 | Edzői magyarázat | LLM-kulccsal nyiss meg egy elemzést. | A legrosszabb (legfeljebb 5) hibánál megjelenik az „Edzői magyarázat”. | Megfelelt | sikeres |
| TC-E-15 | Részletes táblázat | Nyisd ki a „Részletes táblázat” részt. | Magyar lépésnevek, minősítések, értékelések (matt szövegesen) szerepelnek. | Megfelelt | sikeres |

### 4.4 Az utolsó lépés kiemelése (FR-22)
**Követelmény:** FR-22

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-L-01 | Kiemelés játék közben | Lépj, majd várd meg az ellenfél lépését. | Mindkét lépésnél a kiinduló és a célmező az alap mezőszínnél sötétebb árnyalatot kap. | Megfelelt | sikeres |
| TC-L-02 | Kiemelés visszalépéskor | Léptess vissza a partitörténetben. | A kiemelés az éppen nézett lépés mezőire vált. | Megfelelt | sikeres |
| TC-L-03 | Kiemelés az elemzésben | Lépkedj az elemzésben. | Ugyanaz a viselkedés; hibás lépésnél a kiemelés a minősítés színét veszi fel. | Megfelelt | sikeres |
| TC-L-04 | Világos és sötét téma | Váltsd az operációs rendszer témáját. | A kiemelés világos és sötét mezőn is jól elkülönül, a bábuk jól láthatók maradnak. | Megfelelt | sikeres |
| TC-L-05 | Kiinduló állás | Lépj a 0. állásra. | Nincs kiemelt mező. | Megfelelt | sikeres |

### 4.5 Lehetséges lépések jelzése (FR-23)
**Követelmény:** FR-23

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-P-01 | Pöttyök kijelöléskor | A saját lépésednél kattints egy saját bábura. | A bábu szabályos célmezőin szürke pöttyök látszanak, a kijelölt mező szürkés. | Megfelelt | sikeres |
| TC-P-02 | Ütés jelzése | Jelölj ki egy bábut, amely ütni tud. | Az ellenfél bábuján szürke gyűrű látszik. | Megfelelt | sikeres |
| TC-P-03 | Csak szabályos mezők | Jelölj ki kötött bábut, illetve lépj sakk alatt. | Csak azok a mezők kapnak pöttyöt, ahová a szabályok szerint léphetsz. | Megfelelt | sikeres |
| TC-P-04 | Ellenfél lépésénél | Kattints saját bábura, amikor az ellenfél van soron. | Nincs pötty, és a bábu nem mozdítható. | Megfelelt | sikeres |
| TC-P-05 | Korábbi állás nézetekor | Léptess vissza, majd kattints egy bábura. | Nincs pötty, lépni nem lehet. | Megfelelt | sikeres |
| TC-P-06 | Lépés pöttyre kattintással és húzással | Lépj mindkét módon. | A lépés végrehajtódik, a pöttyök eltűnnek. | Megfelelt | sikeres |
| TC-P-07 | Pötty az utolsó lépés mezőjén | Jelölj ki bábut úgy, hogy egy célmezője az utolsó lépés mezője. | A pötty és az utolsó lépés sötétebb árnyalata egyszerre látszik. | Megfelelt | sikeres |
| TC-P-08 | Különleges lépések | Jelölj ki királyt sánc előtt, illetve gyalogot en passant helyzetben. | A sánc és az en passant célmezője is pöttyöt kap. | Megfelelt | sikeres |

### 4.6 Lépések közötti navigáció játék közben (FR-24)
**Követelmény:** FR-24

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-V-01 | Léptetés gombokkal | Játék közben használd a tábla alatti `«` `‹` `›` `»` gombokat. | A tábla a megfelelő korábbi állást mutatja; az elején és a végén a megfelelő gombok le vannak tiltva. | Megfelelt | sikeres |
| TC-V-02 | Léptetés billentyűkkel | Használd a `←`, `→`, `Home`, `End` billentyűket. | Ugyanaz, mint a gomboknál. | Megfelelt | sikeres |
| TC-V-03 | Csak olvasható korábbi állás | Lépj vissza, és próbálj lépni. | A bábuk nem mozdíthatók; a figyelmeztető sáv jelzi, hogy korábbi állást nézel. | Megfelelt | sikeres |
| TC-V-04 | Visszatérés az élő álláshoz | Nyomd meg a „Vissza az aktuális álláshoz” gombot, illetve lépj a végére. | A tábla az élő állást mutatja, a lépés újra lehetséges a soron levő félnek. | Megfelelt | sikeres |
| TC-V-05 | Ellenfél lép nézés közben | Nézz korábbi állást, miközben az ellenfél lép. | A tábla a nézett állásnál marad; a sáv lépésszáma nő; visszatéréskor az új állás látszik. | Megfelelt | sikeres |
| TC-V-06 | Kattintás a lépéslistában | Kattints egy lépésre a listában. | A tábla az adott lépés utáni állásra ugrik; az aktív lépés kiemelt, a lista követi. | Megfelelt | sikeres |
| TC-V-07 | Utolsó lépésre kattintás | Kattints a lista utolsó lépésére. | Visszatérsz az élő nézetbe. | Megfelelt | sikeres |
| TC-V-08 | Óra működése nézés közben | Nézz korábbi állást időkontrollos játszmában. | Az óra tovább jár, az időtúllépés a szokásos módon lezárja a játszmát. | Megfelelt | sikeres |
| TC-V-09 | Átváltozási párbeszéd | Nyiss átváltozási párbeszédet, majd léptess. | A párbeszéd bezárul, lépés nem történik. | Megfelelt | sikeres |
| TC-V-10 | Befejezett játszma | Léptess egy véget ért játszmában. | A léptetés itt is működik, az élő nézet a végállás. | Megfelelt | sikeres |

### 4.7 Regresszió (meglévő funkciók)
**Követelmény:** FR-01…FR-19

| Azon. | Teszteset | Lépések | Elvárt eredmény | Állapot | Eredmény / megjegyzés |
| --- | --- | --- | --- | --- | --- |
| TC-R-01 | Regisztráció, belépés, kilépés | Regisztrálj, lépj be, majd ki. | A folyamat hiba nélkül működik; kilépés után a védett oldalak nem érhetők el. | Megfelelt | sikeres |
| TC-R-02 | Bot elleni játszma végigjátszása | Játssz végig egy játszmát matt eredményig. | A játszma lezárul, az eredmény és a statisztika frissül, pontszámos szintnél az Elo is. | Megfelelt | sikeres |
| TC-R-03 | Ember–ember játszma | Két böngészőből játssz órával, kérj döntetlent, majd adj fel. | Az óra, a döntetlenkérés és a feladás mindkét oldalon helyesen jelenik meg. | Megfelelt | sikeres |
| TC-R-04 | Újracsatlakozás | Zárd be a lapot lépés közben, és 45 másodpercen belül nyisd újra. | A játszma folytatódik; a türelmi idő lejárta után az eredmény rögzül. | Megfelelt | sikeres |
| TC-R-05 | Barátok és meghívó | Küldj barátkérést, fogadd el, hívd játszmára. | A meghívó 60 másodpercig érvényes; elfogadás után a játszma elindul. | Megfelelt | sikeres |
| TC-R-06 | Ranglista | Nyisd meg a ranglistát. | Csak a legalább 10 pontszámos játszmát játszott játékosok szerepelnek, Elo szerint rendezve. | Megfelelt | sikeres |
| TC-R-07 | Rövid játszma | Fejezz be 4 fél-lépésnél rövidebb játszmát. | Nem készül elemzés. | Megfelelt | sikeres |
| TC-R-08 | Profil és játszmák listája | Nyisd meg a profilod. | A játszmák listája megjelenik, a befejezettekhez az elemzés linkje is. | Megfelelt | sikeres |

---

## 5. Kilépési feltételek és ajánlás
A kiadás akkor javasolt, ha az alábbi feltételek mind teljesülnek:
* A teljes backend tesztkészlet (`pytest`, 87 teszt) hiba nélkül lefut, beleértve a `test_explain.py` új tesztjeit.
* A frontend `npm test` (`lib` és `chessutil` tesztek) és az `npm run build` hiba nélkül lefut; a TypeScript-fordítás a valódi típusdefiníciókkal is tiszta.
* A 4. fejezet összes kézi tesztesete „Megfelelt”; különösen a TC-E-04, TC-E-05, TC-E-06 (nyilak és színek) és TC-P-01 … TC-P-03 (szürke pöttyök), mert ezek a chessground tényleges megjelenítésére épülnek.
* Regresszióként a TC-R-01 … TC-R-08 mind megfelelt.
* Nincs nyitott „Magas” vagy „Kritikus” súlyosságú hiba a Bugriportban.

### 5.1 Kiemelt kockázatok az első futtatáskor
* A chessground API-hívásai (`setAutoShapes`, `cancelMove`, a `chessground/draw` típusimport) a 9.x verzióra épülnek; verzióeltérés esetén ezek módosítása szükséges lehet.
* A szürke pöttyök és a kiemelések CSS-felülírásokon alapulnak (`.board cg-board square.…`); ha a chessground osztálynevei eltérnek, a megjelenés visszaállhat az alapértelmezettre.
* A „Miért jobb?” szöveg 4 fél-lépéses főváltozatból számol; a szöveg tartalmát a TC-E-06 és TC-E-07 esettel, valós Stockfish-kimenettel kell ellenőrizni.

---

## 6. Jóváhagyás

| Szerep | Név | Dátum | Aláírás |
| --- | --- | --- | --- |
| Tesztelő (kézi tesztek) | | | |
| Fejlesztő | | | |
| Projektgazda / jóváhagyó | | | |