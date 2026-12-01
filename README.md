# Händelovy opery: korpusový vyhledávač textu z partitur

**Výzkumný projekt na pomezí muzikologie, kvantitativní lingvistiky a digital humanities**  
Pracovní dokumentace spolupráce s Čurdou | Stav k 1. prosinci 2026

- [Online aplikace (Streamlit)](https://almira-mc.streamlit.app/)
- [Zdrojový repozitář](https://github.com/KCJFFOU/curda-hudba)

## 1. Východisko a cíl projektu

Projekt vznikl z potřeby systematicky vyhledávat slova a jejich varianty přímo v operních partiturách Georga Friedricha Händela. Dlouhodobým výzkumným záměrem je zkoumat vztah mezi verbální a hudební složkou oper, zejména vztah lexika k hudebně-rétorickým figurám. Příkladem takové figury je *passus duriusculus*.

Pro tento účel nestačí prohledávat samostatně vydaná libreta. Zpívaný text v partituře se může od libreta lišit, mimo jiné opakováním slov, jejich rozložením a případnými textovými variantami. Muzikolog potřebuje nejen seznam nalezených výrazů, ale především možnost rychle otevřít odpovídající místo ve zdrojové partituře a posoudit jeho hudební kontext.

Z toho vychází rozhodnutí vytvořit **lokalizovatelný OCR index partitur**. Nejde zatím o kritickou digitální edici libret ani o plně validovaný lingvistický korpus. Aplikace má v současné fázi sloužit zejména k vyhledávání kandidátů pro následnou muzikologickou analýzu.

## 2. Vývoj projektu

| Období | Vývojový krok |
| --- | --- |
| Červenec 2026 | Pilotní práce s operou *Almira* (HWV 1). Experimenty s OCR, rozpoznáváním textu mezi osnovami, slovníkovou kontrolou a porovnáváním OCR výstupu s libretem. |
| Červenec 2026 | Paralelní experimenty s převodem notového zápisu do strukturovaných formátů a s detekcí chromatických melodických postupů. Tato větev zůstala oddělená od textového indexu. |
| 4.–6. září 2026 | Přechod k dávkovému zpracování partitur v Google Colabu. Rozpracování detekce systémů a slučování slabik, jednotné datové schéma, ukládání po stránkách a export jednotlivých oper. |
| 1. prosince 2026 | Kontrola společného CSV a rozšíření původní aplikace pro *Almiru* na celý dostupný pracovní korpus. Konkordance s kontextem ±5 výrazů, celočíselnou pozicí v systému, absolutními frekvencemi a exporty. |

Původní experimentální notebooky používaly i Tesseract, slovník Frami/Hunspell a zarovnání s libretem. Tyto experimenty nelze automaticky považovat za součást finální dávkové pipeline. Níže popsaná extrakce vychází z dochovaného notebooku `handel_operas_upload_from_pc.ipynb` z 6. září 2026; jeho předchůdcem byl mimo jiné `curda-dobry-260904.ipynb`.

## 3. Rozsah a složení korpusu

Korpus obsahuje položky HWV 1 a HWV 5–42, tedy 39 oper v rámci pracovního souboru 42 titulů. *Il pastor fido* je zastoupen dvěma samostatnými datovými celky (HWV 8a a 8bc); *Radamisto* jedním celkem označeným HWV 12ab. Chybějí HWV 2 (*Nero*), 3 (*Florindo*) a 4 (*Daphne*). Jejich nezařazení souvisí s nedochováním hudby, resp. fragmentárním dochováním; před publikací je třeba doložit toto vymezení katalogovým či muzikologickým pramenem.

### Stav dat k 1. 12. 2026

| Ukazatel | Hodnota |
| --- | ---: |
| Opery podle základního čísla HWV | 39 |
| Samostatné datové celky | 40 |
| Řádky CSV | 282 906 |
| Neprázdné hodnoty `final_word` | 282 886 |
| Prázdné hodnoty `final_word` | 20 |
| Řádky bez identifikovaného systému | 19 074 |
| Řádky s vyplněnou tištěnou stranou `score_page` | 0 |
| Kandidáti slovních tokenů po tokenizaci v aplikaci | 430 238 |

Tyto údaje byly spočítány přímo ze souboru `handel_operas_all.csv` a tokenizačního pravidla v `app.py`. Počet řádků CSV není počtem slov; ani počet kandidátů slovních tokenů není počtem ručně ověřených slov zpívaného textu. Přítomnost všech 39 titulů rovněž nezaručuje úplnost OCR každé partitury.

### Inventář datových celků

| Identifikátor v CSV | Řádky | Strany PDF s alespoň jedním záznamem |
| --- | ---: | ---: |
| `HWV_1_Almira` | 6 319 | 122 |
| `HWV_5_Rodrigo` | 6 435 | 113 |
| `HWV_6_Agrippina` | 7 294 | 146 |
| `HWV_7_Rinaldo` | 10 481 | 230 |
| `HWV_8a_Il_pastor_fido` | 3 809 | 88 |
| `HWV_8bc_Il_pastor_fido` | 7 509 | 134 |
| `HWV_9_Teseo` | 5 577 | 125 |
| `HWV_10_Silla` | 3 761 | 74 |
| `HWV_11_Amadigi_di_Gaula` | 4 901 | 113 |
| `HWV_12ab_Radamisto` | 10 628 | 222 |
| `HWV_13_Muzio_Scevola` | 6 544 | 86 |
| `HWV_14_Floridante` | 7 681 | 151 |
| `HWV_15_Ottone` | 9 307 | 157 |
| `HWV_16_Flavio` | 5 494 | 96 |
| `HWV_17_Giulio_Cesare` | 8 387 | 163 |
| `HWV_18_Tamerlano` | 9 248 | 170 |
| `HWV_19_Rodelinda` | 8 400 | 138 |
| `HWV_20_Scipione` | 7 832 | 154 |
| `HWV_21_Alessandro` | 6 833 | 150 |
| `HWV_22_Admeto` | 9 020 | 142 |
| `HWV_23_Riccardo_Primo` | 7 718 | 139 |
| `HWV_24_Siroe` | 6 924 | 117 |
| `HWV_25_Tolomeo` | 5 555 | 109 |
| `HWV_26_Lotario` | 7 325 | 137 |
| `HWV_27_Partenope` | 7 123 | 136 |
| `HWV_28_Poro` | 7 124 | 130 |
| `HWV_29_Ezio` | 6 939 | 129 |
| `HWV_30_Sosarme` | 6 612 | 124 |
| `HWV_31_Orlando` | 6 140 | 127 |
| `HWV_32_Arianna` | 6 095 | 129 |
| `HWV_33_Ariodante` | 7 082 | 154 |
| `HWV_34_Alcina` | 9 943 | 160 |
| `HWV_35_Atalanta` | 5 437 | 102 |
| `HWV_36_Arminio` | 5 926 | 113 |
| `HWV_37_Giustino` | 6 621 | 130 |
| `HWV_38_Berenice` | 4 822 | 109 |
| `HWV_39_Faramondo` | 6 978 | 138 |
| `HWV_40_Serse` | 5 811 | 128 |
| `HWV_41_Imeneo` | 8 418 | 124 |
| `HWV_42_Deidamia` | 8 853 | 154 |

Počet stran v tabulce vyjadřuje počet unikátních hodnot `pdf_page` v CSV, nikoli nutně celkový počet stran původního PDF.

## 4. Jak vznikla data: extrakce z partitur

### 4.1 Technické prostředí

Dochovaný dávkový notebook používá Python v Google Colabu a následující nástroje:

- PaddlePaddle `3.2.2` a PaddleOCR `3.7.0` (verze předepsané v instalační buňce).
- PyMuPDF pro převod stran PDF na obraz; měřítko vykreslení `2.5`.
- OpenCV a NumPy pro obrazovou analýzu a lokalizaci systémů.
- pandas a openpyxl pro tabulkové výstupy.
- OCR s nastavením `lang="german"` a `use_textline_orientation=True`.

Poslední bod je metodologicky důležitý: jazykové nastavení není přizpůsobeno každému jednotlivému jazyku operního textu. Jeho dopad na rozpoznávání italštiny a dalších jazyků je třeba empiricky ověřit. Konfigurace je doložena kódem notebooku, nikoli uloženým logem všech produkčních běhů.

### 4.2 Detekce systémů a OCR

Pro každou stránku se vytvoří rastrový obraz. Algoritmus převede obraz na odstíny šedi, použije inverzní Otsuovo prahování a morfologické otevření horizontálním jádrem o délce `max(40, width // 25)`. Z projekce horizontálních pixelů vybere řádky překračující 25 % jejího maxima, seskupí sousední řádky a odhadne polohy linek osnov.

Linky se seskupují podle vzdálenosti (hranice 3,2násobku mediánu kladných rozestupů; minimálně tři linky v klastru). Vertikální hranice odhadnutých systémů jsou stanoveny mezi středy sousedních klastrů. Čísla systémů začínají na každé straně od jedničky.

PaddleOCR je v tomto notebooku spuštěno **nad obrazem celé strany**, nikoli výlučně nad vyříznutými vokálními osnovami. Získané textové oblasti obsahují rozpoznaný text, confidence a souřadnice ohraničujícího obdélníku. Každá oblast je přiřazena k systému podle svislé polohy svého středu; pokud se systém nepodaří detekovat, zůstává identifikátor prázdný. Záznamy jsou řazeny podle stránky, systému, horní svislé souřadnice a levé vodorovné souřadnice.

Označení „systém“ je proto automatický prostorový odhad, nikoli muzikologicky anotovaný systém. Do OCR výstupu se mohou dostat i záhlaví, jména postav, vydavatelské údaje, instrumentální označení a další nezpívaný text.

### 4.3 Rekonstrukce slov rozdělených na slabiky

Operní text je v notovém zápisu často rozdělen na slabiky. Notebook proto pracuje s konektory (spojovníky, pomlčky a podtržítka), které se mohou objevit uvnitř OCR oblasti, na jejím konci nebo jako samostatný záznam.

Nejdříve se odstraňují konektorové sekvence uvnitř OCR oblasti (např. `Tra- di- men- to` → `Tradimento`). Následně se mohou spojit sousední oblasti, pokud jsou na stejné straně, ve stejném systému a přibližně na stejném textovém řádku (tolerance svislých středů: 1,2násobek větší z výšek obou oblastí). Přítomnost konektoru signalizuje pokračování slova. Při sloučení se rozšiřuje ohraničující obdélník a jako confidence se zachovává minimum dílčích hodnot.

Ve výsledku zůstává rekonstruovaný text (`final_word`) i původní OCR podoba spojených částí (`raw_text`). Cílem je zachovat pravopis a textová opakování z partitur, nikoli převádět text na moderní pravopis nebo jej nahrazovat zněním libreta. Heuristika ovšem může slabiky chybně spojit nebo naopak nespojit.

### 4.4 Dávkové zpracování a ukládání

V notebooku `handel_operas_upload_from_pc.ipynb` se PDF nahrávají přímo z počítače do `/content/input_pdfs`. Název opery se přebírá z názvu vstupního PDF bez přípony. Zpracování probíhá po jednotlivých stránkách a průběžně ukládá checkpointy na Google Drive.

```text
MyDrive/handel_operas/
├── checkpoints/       # samostatná složka každé opery, CSV po stránkách
├── xlsx/              # výsledný Excel každé opery
├── handel_operas_all.xlsx
├── handel_operas_all.csv
└── failed_operas.csv  # pouze pokud byly zaznamenány chyby
```

Při opětovném spuštění (`RESUME = True`) se existující checkpointy a hotové Excely přeskakují. To umožňuje navázat po přerušení Colabu; zároveň je nutné dát pozor, aby se při změně PDF nebo algoritmu omylem nepoužily staré checkpointy. Závěrečná buňka notebooku spojí neprázdné Excelové výstupy do jedné tabulky, seřadí ji podle opery, strany, systému a `word_id` a uloží do XLSX a CSV (UTF-8 s BOM).

## 5. Datové schéma

Společný soubor `handel_operas_all.csv` má osm sloupců:

| Sloupec | Význam |
| --- | --- |
| `opera` | Identifikátor opery/verze, typicky odvozený z názvu PDF, např. `HWV_17_Giulio_Cesare`. |
| `pdf_page` | Fyzické pořadí strany ve zdrojovém PDF, počítané od 1. |
| `score_page` | Zamýšlené číslo tištěné strany partitury; v aktuálním CSV všude prázdné. |
| `system` | Automaticky detekovaný systém na dané straně; může chybět. |
| `word_id` | Pořadí rekonstruovaného OCR záznamu v rámci strany a systému, od 1. |
| `final_word` | Výsledný OCR text po heuristickém spojování slabik; může obsahovat více slov, fragmenty nebo šum. |
| `raw_text` | Původní rozpoznaný text, případně několik oblastí před sloučením. |
| `ocr_confidence` | Jistota OCR v rozsahu 0–1; při sloučení oblastí minimum jejich hodnot. Není to empiricky změřená pravděpodobnost správnosti slova. |

Souřadnice textových oblastí se využívají při extrakci, ale nejsou součástí tohoto CSV. Identifikátor tak lokalizuje záznam na stránku a odhadnutý systém, nikoli na přesný takt, hlas či pixelovou souřadnici.

## 6. Vyhledávací aplikace

### 6.1 Od OCR záznamu ke kandidátovi slovního tokenu

`app.py` načte CSV, seřadí záznamy podle čísla HWV, verze, strany PDF, systému a `word_id`. Nad hodnotami `final_word` provede dodatečnou tokenizaci pomocí regulárního výrazu:

```python
r"[^\W\d_]+(?:['’\-‐‑][^\W\d_]+)*"
```

Vyhledávací jednotkou jsou sekvence písmen (včetně diakritiky), které mohou obsahovat vnitřní apostrofy a vybrané spojovníky. Okrajová interpunkce a samostatná čísla se do tokenů nezahrnují. Víceslovný OCR záznam se rozdělí na jednotlivé kandidáty slov. Původní `word_id` i pořadí tokenu uvnitř OCR záznamu jsou zachovány interně.

Tokenizace nepředstavuje lemmatizaci, jazykovou anotaci ani opravu všech chyb OCR. Například chybně segmentované `Si l l a` se může rozdělit na několik nesprávných kandidátů. Text se při načtení nepřepisuje v původním CSV.

### 6.2 Dotazovací syntaxe

Vyhledává se celý token, bez rozlišení velkých a malých písmen; typografický apostrof `’` se při porovnání sjednocuje s `'`. Diakritika se neodstraňuje. K dispozici jsou dva wildcardy:

| Dotaz | Význam |
| --- | --- |
| `amore` | Přesný slovní tvar bez ohledu na velikost písmen. |
| `amor*` | Výrazy začínající na `amor`; `*` zastupuje nula nebo více znaků. |
| `*mente` | Výrazy končící na `mente`. |
| `amor?` | Za `amor` musí následovat právě jeden znak. |
| `dol*r` | Výrazy začínající na `dol` a končící na `r`. |

Jiné znaky se interpretují doslovně, nikoli jako pokročilá regex syntaxe. Víceslovné dotazy, lemmata a automatické rozšiřování o pravopisné varianty nejsou implementovány. Uživatel může vybrat jednu či více oper/verzí; prázdný výběr znamená celý korpus.

Volitelný filtr minimální jistoty OCR působí pouze na samotný hledaný token. Kontext zůstává nefiltrovaný, aby se neposouvala pozice a neztrácela sousední slova. Hodnota 0 znamená vypnutý filtr.

### 6.3 Konkordance (KWIC)

Hlavní výstup aplikace má sedm sloupců:

| Sloupec | Interpretace |
| --- | --- |
| Opera / verze | Název opery s číslem HWV a případným označením verze. |
| Strana PDF | Fyzické pořadí stránky v konkrétním zdrojovém PDF. |
| Systém | Číslo automaticky detekovaného systému na stránce. |
| Pozice | Celočíselné pořadí kandidáta slovního tokenu v rámci stránky a systému, od 1. |
| 5 slov nalevo | Nejvýše pět předcházejících tokenů. |
| Hledaný výraz | Konkrétní nalezený tvar v původní velikosti písmen. |
| 5 slov napravo | Nejvýše pět následujících tokenů. |

Kontext nepřekračuje hranice opery/verze, stránky PDF ani systému. U záznamu bez známého systému se pozice neuvádí a kontext je omezen na tokeny téhož původního OCR záznamu. Pozice je nezávislá na nastaveném filtru confidence. Pořadí je odvozeno z OCR a nemusí odpovídat skutečnému pořadí zpívaných slov, zvláště v polyfonních pasážích.

Výsledky se zobrazují po stránkách (50, 100, 250 nebo 500 konkordancí). Do CSV lze exportovat celý výsledek, nejen právě zobrazenou stránku.

### 6.4 Absolutní frekvence a nalezené tvary

Aplikace zobrazuje počet nalezených tokenů v jednotlivých operách, včetně nulových hodnot u prohledávaných oper bez výskytu. Vybrané verze téže opery se sčítají podle základního identifikátoru HWV a názvu; shodné pasáže různých verzí nejsou deduplikovány. Třetí záložka obsahuje frekvence konkrétních nalezených tvarů (velikost písmen se zde zachovává). Oba přehledy lze exportovat do CSV.

**Relativní frekvence byly záměrně vypuštěny 1. prosince 2026.** Počet OCR záznamů není spolehlivým jmenovatelem: záznamy nemají jednotnou granularitu, obsahují i nezpívané texty a šum, a chybovost se může mezi operami lišit. Ani dodatečně tokenizovaný výstup zatím nepředstavuje validovaný počet slov. Absolutní počty jsou proto deskriptivními počty nalezených kandidátů, nikoli definitivními frekvencemi ve zpívaném textu. Pro srovnávací kvantitativní studii bude třeba nejprve stanovit a validovat vhodnou analytickou jednotku.

## 7. Technické spuštění

Soubory potřebné pro současnou aplikaci:

```text
curda-hudba/
├── README.md
├── app.py
├── handel_operas_all.csv
└── requirements.txt
```

Aplikace nepoužívá OCR za běhu; pouze načítá již vytvořené CSV. Pro lokální spuštění v prostředí Python:

```bash
git clone https://github.com/KCJFFOU/curda-hudba.git
cd curda-hudba
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Aktuální `requirements.txt`:

```text
streamlit>=1.35,<2
pandas>=2.0,<3
numpy>=1.24,<3
```

Na Streamlit Community Cloud je vstupním souborem `app.py`. Pro aktualizaci stačí změnit příslušné soubory v repozitáři. Původní samostatný Excel *Almiry* již aplikace nepotřebuje. Je vhodné jej archivovat spolu s ostatními dílčími výstupy mimo běžící aplikaci.

## 8. Metodologická omezení a plán další práce

Při práci s aplikací a při psaní článku je nutné rozlišovat **nález OCR**, **ověřený výskyt v partituře** a **hudebně-rétorickou interpretaci výskytu**. Jde o tři různé úrovně evidence. Současný nástroj automatizuje zejména první z nich.

- **Validace OCR:** stanovit přesnost rozpoznávání a záchyt hledaných slov na ručně anotovaném vzorku, ideálně stratifikovaném podle oper, jazyků a kvality skenů. Samotné confidence nenahrazuje validaci. Uvědomit si možnost falešných nálezů i nezachycených výskytů.
- **Oddělení zpívaného a nezpívaného textu:** identifikovat titulní strany, záhlaví, poznámky, jména postav, textové a instrumentální značky; zvážit opětovné využití souřadnic a rozpoznávání vokálních osnov.
- **Lokalizace:** ověřit detekci systémů, pořadí slov a případné záměny paralelních hlasů. Doplnit vazbu na tištěnou stranu, případně takt a hlas.
- **Verze a autorství:** vymezit zacházení s alternativními verzemi oper a opakovanými pasážemi. U kolektivně komponovaného *Muzio Scevola* určit, které části náležejí Händelovi.
- **Jazyk a tokenizace:** ověřit vliv německého OCR modelu na italský text, problematické apostrofy, spojovníky, dělení na slabiky a historické pravopisné varianty. Případná normalizace musí být samostatná vrstva, nikoli náhrada originálu.
- **Hudební analýza:** propojit ověřené lexikální výskyty s hudebním zápisem a případně automatickou detekcí figur. Experimenty s MIDI/MusicXML samy o sobě neprokazují, že byla tato vazba již vyřešena. V aktuálním CSV nejsou výšky tónů, takty ani příznaky rétorických figur.

## 9. Reprodukovatelnost a podklady pro budoucí článek

Současné README je dokumentace konkrétního pracovního stavu, nikoli definitivní metodická kapitola. Před publikací je potřeba uchovat a doplnit zejména:

- [ ] Manifest všech zdrojových PDF: HWV, verze, původní název souboru, edice, vydavatel, rok, URL či archivní identifikátor, datum získání, počet stran a kontrolní součet. Přesná bibliografie zdrojových partitur zatím není z dodaného CSV rekonstruovatelná.
- [ ] Archiv původních PDF, checkpointů, jednotlivých XLSX a přesně té verze OCR notebooku, která byla skutečně spuštěna. Nejnovější dohledaný notebook (`handel_operas_upload_from_pc.ipynb`) nemá uložené výstupy běhu; nelze z něj dokázat totožnou konfiguraci všech historických extrakcí.
- [ ] Protokol použitých verzí Pythonu, knihoven a OCR modelů, případných ručních zásahů a neúspěšných či opakovaných běhů.
- [ ] Dokončený validační protokol OCR a lokalizace, včetně postupu výběru vzorku a anotace.
- [ ] U každé analýzy archivovat přesný dotaz, výběr oper/verzí, minimální confidence, datum, export výsledků a Git commit kódu i dat.
- [ ] Ověřit právní režim a podmínky dalšího šíření jednotlivých skenů a odvozených dat; sjednotit autorství a licenci repozitáře.

### Identifikace aktuálního datového snapshotu

- Soubor: `handel_operas_all.csv`
- Velikost: 18 113 727 bajtů
- Rozměry: 282 906 × 8
- SHA-256: `8208fdfe78acc63ceb40024af5ae9fd199de7fdae24b00130e883f226c74e423`

Kontrolní součet umožní později ověřit, zda se skutečně pracuje s totožným souborem. Po aktualizaci dat je nutné zaznamenat nový snapshot, nikoli přepsat starou identifikaci bez záznamu.

## 10. Stručné shrnutí

Výsledkem dosavadní práce je prohledávatelný pracovní index textu extrahovaného z Händelových operních partitur. Aplikace umožňuje vyhledat konkrétní slovní tvary, zobrazit jejich omezený textový kontext a lokalizovat je ve zdrojovém PDF. Tím vytváří podmínky pro cílenou muzikologickou práci s místy, na nichž se verbální a hudební rovina setkávají. Automatická analýza samotného hudebního zápisu a kvantitativní validace textového korpusu zůstávají dalšími samostatnými výzkumnými kroky.
