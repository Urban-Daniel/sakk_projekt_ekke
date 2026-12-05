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

## 4. Az öt új fejlesztés részletes specifikációja
Az alábbi követelmények az 1.1 verzióban kerültek a rendszerbe. Mindegyikhez elfogadási kritériumok (AC) tartoznak; az AC-k a Tesztelési jegyzőkönyv tesztesetein keresztül ellenőrizendők (lásd 7. fejezet).

### 4.1 FR-20 Magyar bábunevek
**Cél.** Az elemzésben és a tanácsokban a bábuk neve magyarul jelenjen meg; a „Q” helyett „Királynő” szerepeljen, és ugyanez vonatkozzon minden bábu jelölésére.

#### 4.1.1 Leképezés

| SAN-jel | Magyar név | Példa |
| --- | --- | --- |
| K | Király | Kg1 → „Király g1” |
| Q | Királynő | Qxf5+ → „Királynő xf5+” |
| R | Bástya | Re1 → „Bástya e1” |
| B | Futó | Bc4 → „Futó c4” |
| N | Huszár | Nbd2 → „Huszár bd2” |
| (gyalog) | (nincs jel) | e4, exd5 változatlan; átváltozás: e8=Q# → „e8=Királynő#” |
| O-O / O-O-O | Rövid / Hosszú sánc | O-O+ → „Rövid sánc+” |

#### 4.1.2 Követelmények
* A lépések mindenhol a fenti magyar alakban jelennek meg: lépéslista (játékban és elemzésben), tippek, elemzés főváltozata, hibakártyák, részletes táblázat, átváltozás-választó.
* Az átváltozás-választó gombjai: Királynő, Bástya, Futó, Huszár.
* A mondatokban használt figuranevek is magyarok (király, királynő, bástya, futó, huszár, gyalog); tárgyesetben a hibamagyarázatokban (pl. „leüti a huszárt”).
* A szerver az LLM-nek szóló utasításban megtiltja az angol betűjelek használatát. Ha az LLM kimenetében mégis lépésjelölés marad, az a védőkorlát-ellenőrzés után magyarra cserélődik.
* A sakk (+) és matt (#) jel megmarad a magyar alakban is.
* A belső működés (motor, védőkorlátok, tárolás) továbbra is a szabványos SAN/UCI jelölést használja; a magyarítás csak megjelenítési réteg.

#### 4.1.3 Elfogadási kritériumok
* **AC-20.1** A lépéslistában nincs angol betűjel és nincs nyers UCI-lépés.
* **AC-20.2** A 3. szintű tipp, az elemzés és az LLM-szövegek bármely lépése magyar alakban jelenik meg.
* **AC-20.3** API-kulcs nélkül, sablonszövegeknél is magyar nevek szerepelnek.
* **AC-20.4** A szövegcsere idempotens: egy már magyar szöveg másodszori feldolgozása nem változtat rajta.

### 4.2 FR-21 Léptethető játszmaelemzés
**Cél.** A játszma elemzése után a teljes parti egy vizuálisan léptethető sakktáblán jelenjen meg. A hibákat és a jobb lehetőségeket színek és nyilak jelöljék: egyértelmű legyen, melyik lépés volt hibás, hová kellett volna lépni, és miért lett volna az jobb.

#### 4.2.1 Az oldal felépítése
* **Összegzés:** mindkét félre az átlagos veszteség (cp) és a pontatlanságok, hibák, nagy hibák száma.
* **Tábla:** a játszma állása a kiválasztott lépés után; tájolása a játékos színe szerinti.
* **Léptető sor:** `«` az elejére, `‹` vissza, `›` előre, `»` a végére. Billentyűk: `←`, `→`, `Home`, `End`. Az elején és a végén a megfelelő gombok le vannak tiltva.
* **Hibaugrás:** „Előző hiba” és „Következő hiba” gomb; az ugrás a hibás lépésre történik, a „jobb lépés” nézettel.
* **Lépéslista:** két oszlopban (világos, sötét), kattintható; a pontatlanság, hiba és nagy hiba színes bal csíkkal jelölt; az aktuális lépés kiemelt és a lista görgetése követi.
* **Részletkártya:** a kiválasztott lépés adatai (lásd alább).
* Jelmagyarázat a tábla alatt, és egy nyitható részletes táblázat minden lépés adatával.

#### 4.2.2 Színek és nyilak

| Minősítés | Küszöb | Az utolsó lépés mezői | A játszott lépés nyila |
| --- | --- | --- | --- |
| Pontatlanság | $\ge 50\text{ cp}$ | sárgás árnyalat | sárga |
| Hiba | $\ge 100\text{ cp}$ | narancs árnyalat | piros |
| Nagy hiba | $\ge 300\text{ cp}$ | piros árnyalat | piros |
| Jó / nyitás | – | a normál (sötétebb kék) kiemelés | nincs |
| A jobb lépés | – | zöld keret a táblán | zöld |

#### 4.2.3 A „jobb lépés” nézet
Ha a kiválasztott lépésnél a motor legjobb lépése eltér a játszottól, a részletkártyán megjelenik a „Mutasd a jobb lépést a táblán” gomb. Bekapcsolva a tábla a lépés előtti állást mutatja két nyíllal: a játszott lépés piros (pontatlanságnál sárga), a jobb lépés zöld; a tábla zöld kerettel jelzi, hogy ez a „jobb lépés” nézet. A gomb visszaváltja a nézetet. A léptetés és a lista kattintása kikapcsolja a nézetet; a hibaugrás bekapcsolja.

#### 4.2.4 Részletkártya tartalma hibás lépésnél
* **Cím:** a lépés sorszáma, a fél és a lépés magyar neve, valamint a minősítés jelvénye.
* **Értékelés:** a lépés előtti és utáni értékelés (matt szövegesen: „matt 3 lépésben”, „matt ellened 2 lépésben”) és a veszteség.
* Játszott és jobb lépés megnevezve, a színjelzés szerinti négyzettel.
* „Miért jobb?” determinisztikus magyarázat (lásd lent).
* **Edzői magyarázat:** az LLM- vagy sablonszöveg, ha az adott lépés a legrosszabb 5 hiba közé tartozik.
* A motor főváltozata magyar lépésnevekkel.
#### 4.2.5 A „Miért jobb?” szöveg szabályai
A szöveget a szerver a motor főváltozatából állítja elő, LLM nélkül, ezért minden pontatlansághoz, hibához és nagy hibához rendelkezésre áll. Két rész: mi romlott el, és mit adott volna a jobb lépés.

| Helyzet | Szöveg |
| --- | --- |
| A lépés után az ellenfél mattot adhat | „A lépés után az ellenfél N lépésben mattot adhat (a mattoló lépés neve).” |
| Az ellenfél válasza leüt egy bábut, és anyagot nyer (legalább 2 gyalognyi különbség) | „Az ellenfél a(z) … lépéssel leüti a … (tárgyesetben), és anyagot nyer.” |
| Anyagot veszít, de a válasz nem ütés | „A motor főváltozata szerint ezzel kb. N gyalognyi anyagot veszítesz.” |
| A jobb lépés mattot adott volna | „A(z) … lépéssel N lépésben mattot adhattál volna.” |
| A jobb lépés ütött volna (és anyagot nyert) | „A(z) … lépéssel leüthetted volna a …” |
| A jobb lépés sakkot adott volna (és anyagot nyert) | „A(z) … sakkot adott volna, így megtartottad volna a kezdeményezést.” |
| Más helyzet | „A motor szerint a(z) … erősebb volt: az értékelés X → Y lett a lejátszott lépés után.” |

> Az anyagmérleg a motor főváltozatának első 4 fél-lépésére számol. Ez heurisztika: pozíciós okú előnyt (pl. aktivitás, királybiztonság) a szöveg nem nevez meg, ilyenkor az általános értékelésváltozásos mondat jelenik meg.

#### 4.2.6 Adatok (API)
Az elemzés minden lépés-rekordja a következő mezőkkel bővül. A régebben mentett elemzések ezeket nem tartalmazzák; a kliens a hiányzó magyar neveket és a jobb lépés mezőit visszamenőleg számolja, a „Miért jobb?” szöveg viszont ilyenkor nem jelenik meg.

| Mező | Típus | Tartalom |
| --- | --- | --- |
| `uci` | szöveg | A játszott lépés UCI-jelölése (pl. g8f6). |
| `best_uci` | szöveg / null | A motor legjobb lépése UCI-ban (a nyílhoz). |
| `played_hu`, `best_hu` | szöveg | A játszott és a legjobb lépés magyar alakja. |
| `main_line_hu` | szöveglista | A főváltozat magyar lépésnevekkel (legfeljebb 5 fél-lépés). |
| `why` | szöveg / null | A „Miért jobb?” magyarázat; csak pontatlanság, hiba, nagy hiba esetén, ha a legjobb lépés eltér a játszottól. |

#### 4.2.7 Elfogadási kritériumok
* **AC-21.1** Az elemzés oldal tábláján a partit gombokkal, billentyűkkel és a lista kattintásával végig lehet lépkedni.
* **AC-21.2** Minden hibás lépésnél látszik a minősítés színe, a játszott lépés nyila és a jobb lépés neve.
* **AC-21.3** A „jobb lépés” nézetben egyszerre látszik a piros (játszott) és a zöld (jobb) nyíl a lépés előtti állásban.
* **AC-21.4** Minden hibás lépéshez van „Miért jobb?” szöveg (új elemzésnél), API-kulcs nélkül is.
* **AC-21.5** Matt-szituációnál a szöveg megnevezi a mattot (pl. 3…Nf6?? után: az ellenfél 1 lépésben mattot adhat).
* **AC-21.6** Régebbi elemzés megnyitható, hiba nélkül; a magyar nevek és a jobb lépés nyila működnek.
* **AC-21.7** Sötéttel játszott játszmánál a tábla sötét szemszögű.

### 4.3 FR-22 Az utolsó lépés kiemelése
**Cél.** A táblán az utoljára megtett lépés mezői sötétebb színnel emelődjenek ki.
* A lépés kiinduló és célmezője az alap mezőszínnél sötétebb árnyalatot kap (sötétkék, átlátszó réteg), világos és sötét mezőn egyaránt.
* A kiemelés a játékban az élő állásnál és a partitörténet bármely korábbi állásánál is az éppen nézett lépést jelöli; a kiinduló állásnál nincs kiemelés.
* Az elemzésben ugyanez érvényes; hibás lépésnél a kiemelés a minősítés színét veszi fel (FR-21).
* A kiemelés nem takarja el a bábukat és a szürke lépéspöttyöket (FR-23).
* **AC-22.1** Minden lépés után (saját és ellenfél) a két érintett mező sötétebb.
* **AC-22.2** Visszalépéskor a kiemelés a nézett lépésre vált.
* **AC-22.3** Világos és sötét operációsrendszer-témánál is jól elkülönül.

### 4.4 FR-23 Lehetséges lépések jelzése
**Cél.** Ha a játékos rákattint egy bábura, szürke pöttyökkel jelölje a tábla azokat a mezőket, ahová szabályosan léphet.
* A saját lépésnél egy saját bábu kijelölésekor a bábu összes szabályos célmezőjén szürke pötty jelenik meg; a kijelölt mező is szürkés árnyalatot kap.
* Ha a lépés ütés, a pötty helyett az ellenfél bábuját szürke gyűrű veszi körül.
* Csak szabályos lépés jelölődik: kötött báb, sakk alatti állás, sánc és en passant szabályai érvényesek (a szabályos lépéseket a szerverrel azonos szabályrendszer adja).
* A pöttyre kattintás vagy a bábu odahúzása végrehajtja a lépést; a pöttyök eltűnnek.
* Az ellenfél lépésénél és a partitörténet korábbi állásainál nincs pötty, és a bábuk nem mozdíthatók.
* Egérmutató alatt a célmező halvány szürkére vált.
* **AC-23.1** Egy báburakattintás után pontosan a szabályos célmezők kapnak szürke pöttyöt.
* **AC-23.2** Ütésnél gyűrű, nem pötty jelenik meg.
* **AC-23.3** Nem saját lépésnél, illetve korábbi állásnál nem jelenik meg pötty.
* **AC-23.4** A jelzés zöld színt sehol nem használ.

### 4.5 FR-24 Lépések közötti navigáció játék közben
**Cél.** A játékos játék közben nyilakkal előre és hátra léphessen a partitörténetben, hogy megtekinthesse a korábbi állásokat.
* A tábla alatt négy gomb: `«` az elejére, `‹` egy lépés vissza, `›` egy lépés előre, `»` a végére (az élő állásra). Billentyűk: `←`, `→`, `Home`, `End` (beviteli mezőben és módosító billentyűvel nem aktívak).
* A lépéslista kattintható: egy lépésre kattintva a tábla az adott lépés utáni állást mutatja; az aktuális lépés kiemelt.
* Korábbi állás nézésekor a tábla csak olvasható: lépni nem lehet, pöttyök nincsenek. A tábla fölött/alatt sáv jelzi: „Korábbi állást nézel (X/Y. lépés)”, és gomb viszi vissza az aktuális álláshoz.
* A nézés nem hat a játszmára: az óra jár, az ellenfél lépése megérkezik, az időtúllépés és a feladás a szokásos módon működik. Új lépés érkezésekor a nézett állás nem ugrik el; a sáv lépésszáma frissül.
* Az utolsó lépésre lépve (vagy a gombbal) a nézet újra az élő állást követi.
* Navigáció közben a nyitott átváltozási párbeszéd bezárul, lépés nem történik.
* Befejezett játszmában is működik; az élő állás ilyenkor a végállás.
* **AC-24.1** Gombokkal és billentyűkkel végig lehet lépni az állásokat; a határoknál a gombok le vannak tiltva.
* **AC-24.2** Korábbi állásban nem lehet lépni.
* **AC-24.3** Az ellenfél közben megtett lépése nem rántja el a nézett állást, és az élő nézetre visszatérve látszik.
* **AC-24.4** A lista kattintása és a gombok ugyanazt az állást adják.

---

## 5. Nemfunkcionális követelmények

| Terület | Követelmény |
| --- | --- |
| Biztonság | A jelszó argon2 hash; a belépési és frissítő jelek rövid élettartamúak, a frissítő jelből csak hash tárolódik; WebSocketen a jel az első üzenetben érkezik (nem az URL-ben), 5 másodpercen belül; bejelentkezési korlátozás (FR-05); minden szabályellenőrzés a szerveren történik. |
| Teljesítmény | A motorszámítás nem blokkolja a kiszolgálót (külön folyamatkészlet, időkorláttal: $15\text{ s}$); az elemzés háttérfeldolgozóban fut. A tábla léptetése helyi számításból történik, hálózati kérés nélkül. |
| Megbízhatóság | Lefagyott motorpéldány cseréje; a lépések minden lépés után mentődnek; LLM-hiba vagy hiánya esetén sablonszöveg. |
| Használhatóság | Magyar felület; billentyűs léptetés; a gombok `aria-label` felirattal és tooltippel; az aktuális lépés `aria-current` jelöléssel; színek mellett szöveges jelzés is van (minősítés neve, jelvény), így a színtévesztő felhasználó sem veszít információt. |
| Megjelenés | Világos és sötét téma; $820\text{ px}$ alatt egyoszlopos elrendezés; vízszintes görgetés nélkül. |
| Kompatibilitás | Friss Chrome, Firefox, Edge; Safari 16.4+. A kliens nem használ olyan nyelvi elemet, amely régebbi Safarin megakadályozná a betöltést. |
| Karbantarthatóság | A magyar leképezés a backendben és a kliensben azonos (`hu.py`, `lib.ts`), mindkettőhöz tesztek tartoznak. |
| Visszafelé kompatibilitás | A frissítés előtt mentett elemzések megnyithatók és megjeleníthetők. |

---

## 6. Korlátok, feltevések, nyitott kérdések
* A „Miért jobb?” magyarázat heurisztika (4 fél-lépéses horizont); nem helyettesíti az LLM-es edzői szöveget, hanem kiegészíti azt.
* Régebbi elemzéseknél a „Miért jobb?” hiányzik; újraelemzés funkció nincs a rendszerben (lehetséges későbbi fejlesztés).
* Az elemzésben a jobb lépés nyila csak olyan lépésnél jelenik meg, ahol a motor legjobb lépése eltér a játszottól.
* Az elemzés és az edző szövegei csak akkor LLM-alapúak, ha az `ANTHROPIC_API_KEY` meg van adva.
* A rendszer élő környezetben (Docker, PostgreSQL, Redis, Stockfish) még nem lett végigpróbálva; lásd a Tesztelési jegyzőkönyv kilépési feltételeit.
* **Nyitott kérdés:** szükséges-e a régebbi elemzések újragenerálása, hogy náluk is megjelenjen a „Miért jobb?” szöveg?

---

## 7. Nyomonkövetési mátrix
A követelmények és az ellenőrzésükre szolgáló tesztesetek (részletek: Tesztelési jegyzőkönyv).

| Követelmény | Tárgy | Tesztesetek |
| --- | --- | --- |
| FR-20 | Magyar bábunevek | TC-N-01 … TC-N-08 (8 db); AT-01, AT-02 |
| FR-21 | Léptethető játszmaelemzés | TC-E-01 … TC-E-15 (15 db); AT-11, AT-12 |
| FR-22 | Az utolsó lépés kiemelése | TC-L-01 … TC-L-05 (5 db) |
| FR-23 | Lehetséges lépések jelzése | TC-P-01 … TC-P-08 (8 db); AT-12 |
| FR-24 | Lépések közötti navigáció | TC-V-01 … TC-V-10 (10 db); AT-12 |
| FR-01 … FR-19 | Meglévő funkciók (regresszió) | TC-R-01 … TC-R-08 (8 db); a meglévő backend tesztkészlet (AT-10) |