# ČURDA – Streamlit: experimentální vrstva OCR + libreto

Toto je samostatná testovací verze dosavadní aplikace, připravená 29. 12. 2026. **Nejde o nasazenou změnu na produkčním webu.** Původní OCR CSV je přiloženo v přesně shodné verzi. V této implementaci se žádný OCR záznam ani korekční soubor nepřepisuje, neprobíhá OCR ani nové zarovnávání libret.

## Zprovoznění

Lokálně rozbalte ZIP do nového adresáře, v něm spusťte:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Stávající projekt Streamlit Cloud / GitHub (KCJFFOU/curda-hudba podle dosavadní dokumentace): nejprve vytvořte testovací větev nebo samostatnou kopii, poté umístěte do stejného adresáře jako původní app.py následující soubory:

- app.py
- correction_engine.py
- lexikalni_navrhy.csv
- poradi_navrhy.csv
- prehled_oper.csv
- corrections_manifest.json

Soubor requirements.txt není nutné měnit. Soubor handel_operas_all.csv je totožný s dodanou výchozí verzí; ponechte existující soubor, pokud se jeho kontrolní součet shoduje s manifestem. Pokud ne, korekce budou automaticky nedostupné a původní OCR bude fungovat samostatně. Neměňte pořadí ani formát výchozího CSV, protože source_row je stabilní logická adresa původního záznamu. Pro návrat k výchozí aplikaci je přiložen app_original.py; obnovte jej pod názvem app.py.

## Ovládání

1. Výchozí režim je **Původní OCR**. Chová se jako dosavadní aplikace. Zachovává 39 unikátních oper, 40 datových celků, 282 906 OCR záznamů a 430 238 kandidátů slovních tokenů.
2. Vyberte **OCR + libreto (experimentální)**. Výchozí aktivní vrstvy v tomto režimu jsou segmentace a pořadí. Znakové korekce jsou vypnuté, mohou být samostatně zapnuty.
3. Vyhledávejte jako dosud (varianty wildcard, výběr oper, min. OCR confidence); karta **Porovnání profilů** zobrazuje původní a aktivní frekvence, absolutní a relativní změnu, frekvenci na 10 000 kandidátů a srovnání po operách.
4. Volitelně vyhodnoťte změny kontextů. Porovnáváme skupiny výskytů v témže původním zdrojovém OCR řádku, neprovádíme domnělé párování jednotlivých tokenů při změně segmentace. Do změny se započítává i změna pozice. Pro mimořádně široké dotazy je stanoven limit 25 000 výskytů v obou profilech dohromady. Vypnutí této volby neomezuje frekvenční výsledky.
5. Exporty obsahují identifikaci profilu, SHA-256 zdrojového CSV a u experimentálního profilu SHA-256 korekčního manifestu. Konkordance s původním/aktivním word_id a logickým source_row jsou dohledatelné. Stáhne se výsledný výběr, nikoliv změněná původní databáze.

## Jak vznikly aktivní vrstvy

Z poslední plošné diagnostiky všech 40 datových celků byly pro segmentaci ponechány pouze návrhy s jediným referenčním místem, pro pořadí jednoznačné souvislé permutace a pro znaky návrhy s jediným navrženým zněním. Známé zamítnuté návrhy z předchozího pilotu Giulio Cesare byly vyřazeny (3 segmentace, 8 znakových korekcí, 1 původní chybná permutace). Přednost mají všechna dříve schválená rozhodnutí pilotu (217 lexikálních rozhodnutí, 41 pořadových řetězců včetně dříve ručně upraveného). Tyto dřívější výsledky byly použity z již existujících tabulek, žádná partitura nebyla nově otevírána. Automatické návrhy, které by překrývaly pilotní pořadové rozhodnutí, jsou deaktivovány.

| Vrstva | Aktivních zásahů / řetězců | Z toho již dříve zkontrolován pilot |
|---|---:|---:|
| Segmentace | 4 985 | 204 |
| Pořadí | 691 (2 359 změn word_id) | 41 |
| Znaky | 591 | 13 |

V tabulkách zůstávají i neaktivní návrhy s příznakem enabled=False a důvodem exclude_reason. U přijatých starších rozhodnutí je review_status=previously_reviewed; u plošných návrhů unverified. Ostatní plošné návrhy nebyly vizuálně ověřeny a **nelze je považovat za skutečné korekce partitur**. Neexistuje automatické doplňování chybějících slov, vyřazování opakování, přesuny mimo původní systém/stranu ani nový odhad confidence.

Segmentační režim zachovává normalizovanou sekvenci písmen (NFKD + casefold + latinková písmena a-z); při použití navrženého znění se mohou současně změnit povrchové podoby diakritiky, písmen, interpunkce či apostrofů. Nejde pouze o přesun mezer v původním řetězci. Znakový režim mění jeden normalizovaný znak v jednom tokenu uvnitř delšího OCR bloku a nemění počet tokenů v bloku. Uživatel může vrstvy vypínat odděleně. Původní OCR confidence není odhadem správnosti korekce, pouze původní rozpoznávací jistotou.

## Kontroly

- Původní profil porovnán s čistými funkcemi původního app.py: přesně všech 430 238 tokenů, jejich pořadí, pozice, hranice kontextů a 21 kombinací dotazů, výběrů a confidence. Výsledky shodné.
- Všechny 8 kombinací vrstev testovány na skutečném korpusu; v každé zachován počet OCR záznamů, adresy i všechny jiné původní sloupce než efektivní final_word a word_id. Samotné pořadí nemění tokenové frekvence. Ověřená permutace na PDF straně 20/systém 7 Giulio Cesare zachována.
- Testy odmítnutí poškozeného CSV a pozměněné korekční tabulky; původní CSV zůstalo byte-for-byte nezměněno.
- Příklad, celý korpus bez filtru OCR confidence, dotaz amore: 204 výskytů původního OCR; 236 ve standardním experimentálním režimu (segmentace + pořadí), rozdíl +32 / +15,69 %. Výsledek je ilustrace citlivosti analýzy na navržené korekce, nikoli nově ověřený počet zpívaných výskytů.
- Původní 430 238 kandidátů slovních tokenů; experimentální režim segmentace + pořadí 428 181. Počet OCR záznamů zůstává stejný.
- Syntaxe Python kódu zkontrolována. V pracovním prostředí nebyl nainstalovaný Streamlit, takže plný webový runtime, klikání a nasazení na Streamlit Cloud nebyly zde ověřeny. Před publikací zkontrolovat ovládání v testovací instanci.

Testy datové logiky bez Streamlitu:
```bash
python test_engine.py
python test_original_regression.py
```

Soubor test_results.json obsahuje výsledky všech profilů. app_original.py je záložní původní zdroj, README_original.md je předchozí projektová dokumentace. Replikační skript prepare_release.py je vložen v replikace/ pro sestavení korekční vrstvy z původních auditních balíčků; k běhu aplikace není potřeba.

## Prameny a licence

Experimentální návrhy vycházejí z dřívějšího archivu CURDA_Handel_libreta_TXT.zip; konkrétní zdroje pracovních libret jsou zaznamenány v prehled_oper.csv a ve zdrojových tabulkách dříve dodaného CURDA_diagnostika_40_oper.zip. Některé moderní přepisy jsou Colin Wake (2022), CC BY-NC-SA 4.0, https://creativecommons.org/licenses/by-nc-sa/4.0/. Při sdílení dat a případném dalším užití zachovat atribuci a respektovat podmínky původních zdrojů. Aplikace neslouží jako kritická edice nebo plně validovaný korpus zpívaného textu.
