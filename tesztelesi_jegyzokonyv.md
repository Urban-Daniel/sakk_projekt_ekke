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
