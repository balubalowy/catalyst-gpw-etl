# Baza Notowań Catalyst GPW i Analiza Rynku Długu Korporacyjnego (2009-2026)

<details>
<summary><strong>English version (click to expand)</strong></summary>

This repository began as an idempotent Python ETL scraping daily session bulletins from the **Warsaw Stock Exchange Catalyst** debt market (`2009-09-30` to `2026-12-14`, `2,240,804` rows across `2,850` unique ISINs) into **SQLite** and **Parquet**. It now covers both market-wide Catalyst dynamics (`2010 Q1 - 2026 Q4`) and an empirical fixed-income pipeline spanning `439` real-estate developer bond series across `29` issuers (`335` with pre-debut financials, `273` matched to covenant programs).

### Key findings in English

1. **Does Catalyst keep shrinking?** No. After contracting from its `2014-2017` peak (`550` corporate ISINs, `225` corporate issuer codes) to a `2022-2023` trough (`297` corporate ISINs in `2022`, `101` corporate issuers in `2023`), the corporate bond segment rebounded to `396` series in `2025` (`392` in `2026`) and `115` issuers (`114` in `2026`), while annual PLN order-book turnover expanded to `1,847.5M PLN` in `2024` (`1,815.7M` in `2025`). Meanwhile, Municipal & EIB series surged to `526` in `2026` (overtaking corporate series), Treasury & BGK turnover reached `4,577.5M PLN` in `2025`, and cooperative bank bonds declined to `2` active series.

![GPW Catalyst market size quarterly](assets/figures/en/fig_cat1_market_size_quarterly.png)

![GPW Catalyst secondary liquidity](assets/figures/en/fig_cat2_turnover_monthly_quarterly.png)

![Corporate distress and zero-trading share](assets/figures/en/fig_cat3_corporate_stress_and_liquidity.png)

2. **Real-estate developer primary spreads:** In issuer-clustered OLS on GPW PLN series (`n = 211`, `R2 = 0.589`), spreads widen with pre-debut `Net Debt (IFRS 16) / Equity` (`+1.2461 pp, p = 3.86e-05`) and compress with `Log(Total Assets)` (`-1.0552 pp, p = 4.27e-06`). In `2022-2026` (`n = 88`, `R2 = 0.679`), the leverage coefficient rises to `+1.6268 pp` (`p = 2.73e-07`) vs. `+0.9414 pp` (`p = 0.0586`) in `2015-2021`. Across `24` developers with both measures, issuer medians correlate positively (`r = +0.50, p = 0.013`).

![Developer bond cycle 2010-2026](assets/figures/en/fig0_market_cycle_2010_2026.png)

![Primary spread OLS across regimes](assets/figures/en/fig1_spread_fundamentals_regimes.png)

![Risk-pricing landscape across 24 developers](assets/figures/en/fig5_issuer_leverage_spread_map.png)

3. **Collateral risk selection (`n = 276`):** Secured developer bonds exhibit wider spreads (`4.635` vs. `3.85 pp`, `p = 3.19e-10`), higher contractual margins (`5.00` vs. `4.00 pp`, `p = 2.39e-07`), and higher pre-debut leverage (`0.6054` vs. `0.4543`, `p = 5.75e-07`).

![Collateral risk selection](assets/figures/en/fig2_collateral_selection.png)

4. **Post-debut liquidity decay & par rigidity:** Median 30-day active sessions jumped from `1.0` (`2015-2021`) to `15.0` (`2022-2026`, `p = 1.61e-12`), yet zero-trade incidence remains high outside `GPW RR` (`GPW ASO`: `68.8%-80.8%`, `BS ASO`: `94.6%-95.8%`) while 30-day clean prices hug par (`100.30%-100.38%`, `p = 0.215`, `OLS adjR2 <= 0.04`).

![Post-debut zero-trade share and venue segmentation](assets/figures/en/fig3_liquidity_decay_and_segments.png)

5. **Covenant slack & delayed repricing:** Total-debt slack correlates negatively with contractual margins (`Spearman r = -0.5301, p = 0.0006, n = 38`), though raw balance-sheet ratios require adjustment for contractual carve-outs (`Atal`, `Cavatina Holding`, `White Stone Development`). High guarantor headroom (`+29.73 pp`) did not prevent delayed May `2025` repricing across `8` `Ghelamco Invest` series (`median 317.5 sessions post-debut`).

![Covenant slack and delayed repricing](assets/figures/en/fig4_covenant_slack_and_distress.png)

### Quick start (English)

```bash
pip install -r requirements.txt
python scripts/catalyst_etl.py
python scripts/generate_market_figures.py
python scripts/fetch_financials.py
python scripts/enrich_bond_terms.py
python scripts/merge_dataset.py
python scripts/run_analysis.py
python scripts/generate_figures.py
```

</details>

---

Projekt powstał jako w pełni zautomatyzowany, idempotentny skrypt ETL pobierający dzienne statystyki sesyjne rynku **GPW Catalyst** (`2009-09-30` - `2026-12-14`, `2 240 804` rekordy dla `2 850` kodów ISIN) do bazy **SQLite** oraz plików **Parquet**. Obecnie obejmuje dwa moduły analityczne: przekrojową ewolucję całego rynku Catalyst w ujęciu kwartalnym i miesięcznym (`2010-2026`) oraz szczegółowe badanie `439` serii obligacji `29` deweloperów połączonych ze sprawozdaniami finansowymi (`335` serii) i kowenantami emisji (`273` dopasowane serie).

## Struktura repozytorium

```text
catalyst-gpw-etl/
├── assets/
│   └── figures/
│       ├── pl/                                       # 9 wykresów w języku polskim (300 DPI)
│       │   ├── fig_cat1_market_size_quarterly.png
│       │   ├── fig_cat2_turnover_monthly_quarterly.png
│       │   ├── fig_cat3_corporate_stress_and_liquidity.png
│       │   ├── fig0_market_cycle_2010_2026.png
│       │   ├── fig1_spread_fundamentals_regimes.png
│       │   ├── fig2_collateral_selection.png
│       │   ├── fig3_liquidity_decay_and_segments.png
│       │   ├── fig4_covenant_slack_and_distress.png
│       │   └── fig5_issuer_leverage_spread_map.png
│       └── en/                                       # 9 wykresów w języku angielskim (300 DPI)
│           └── *.png
├── data/
│   ├── analysis_summary.json                         # Przeliczone tabele testów i regresji OLS
│   ├── developer_covenants_programs.csv              # 34 programy emisji dla 23 emitentów
│   ├── developer_non_listed_financials.csv           # 65 sprawozdań dla 8 spółek niegiełdowych/wycofanych
│   └── sample_corporate_bonds.csv                    # Próbka 50 serii obligacji korporacyjnych
├── scripts/
│   ├── catalyst_etl.py                               # Główny scraper Catalyst + SQLite/Parquet
│   ├── generate_market_figures.py                    # Generuje 3 wykresy makro dla całego Catalyst
│   ├── fetch_financials.py                           # Sprawozdania spółek GPW i zmienne makro
│   ├── enrich_bond_terms.py                          # Warunki emisji i kowenanty z prospektów PDF
│   ├── merge_dataset.py                              # Łączenie spółek niegiełdowych i bufora kowenantów
│   ├── format_workbook.py                            # Eksporter 8 arkuszy Excel
│   ├── run_analysis.py                               # Testy nieparametryczne i OLS klastrowany
│   └── generate_figures.py                           # Generuje 6 wykresów dla obligacji deweloperów
├── .gitignore                                        # Ignoruje ciężkie .db, .parquet, .xlsx oraz raw_files/
├── README.md
└── requirements.txt
```

---

## Część 1. Cały rynek Catalyst w latach 2009-2026 (ujęcie kwartalne i miesięczne)

### Czy wielkość rynku Catalyst dalej spada?

**Nie - po wieloletnim spadku segment korporacyjny odbił po `2022-2023` r., a cały rynek zmienił strukturę ciężaru.** W ujęciu rocznym i kwartalnym widać cztery wyraźne trendy w biuletynach sesyjnych GPW Catalyst (`2010 Q1 - 2026 Q4`):

1. **Odbicie obligacji korporacyjnych:** po szczycie w `2014-2017` (`225` kodów emitentów w `2014` r., `550` serii ISIN w `2017` r.) rynek korporacyjny kurczył się aż do `2022-2023` (`297` serii w `2022` r., `101` emitentów w `2023` r.). W latach `2024-2026` liczba notowanych serii wróciła do `396` (`2025`) i `392` (`2026`), a roczny obrót sesyjny `PLN` bez pakietów wzrósł z `977,1 mln PLN` (`2021`) do rekordowych `1 847,5 mln PLN` (`2024`) i `1 815,7 mln PLN` (`2025`).
2. **Ekspansja obligacji komunalnych i EBI:** liczba notowanych serii wzrosła ze `130` (`2015`) do `485` (`2025`) oraz `526` (`2026`, `518` aktywnych ISIN-ów w `2026 Q4`), wyprzedzając segment korporacyjny pod względem liczby serii i emitentów (`111` wobec `105` kodów w `2026 Q4`), przy znikomym obrocie wtórnym (`0,0-2,0 mln PLN` rocznie).
3. **Skarbowe i BGK jako główny motor obrotu:** od włączenia tej kategorii do statystyk dziennych (`2018-04-16`) roczny obrót sesyjny bez pakietów wzrósł ze `147,2 mln PLN` (`2018`) do `4 577,5 mln PLN` (`2025`, szczyt kwartalny `1 577,8 mln PLN`, szczyt średniej 3-miesięcznej `599 mln PLN`).
4. **Zanik obligacji spółdzielczych:** z `41` serii (`22` emitentów) w `2015` r. na rynku pozostały tylko `2` serie w `2025-2026` r. z zerowym obrotem sesyjnym.

| Kategoria obligacji | Szczyt serii ISIN (kwartał / rok) | Dołek po `2018` r. | Stan `2025` / `2026` (rok; `2026 Q4`) | Obrót sesyjny `PLN` bez pakietów (`2021` -> `2024` / `2025`) |
| :--- | :---: | :---: | :---: | :---: |
| **Obligacje korporacyjne** | `550` (`2017`; `454` w `2017 Q4`) | `297` (`2022`) | `396` / `392` (`324` w `2026 Q4`) | `977,1 mln` -> `1 847,5 mln` / `1 815,7 mln` |
| **Obligacje komunalne i EBI** | `526` (`2026`; `521` w `2026 Q1`) | - | `485` / `526` (`518` w `2026 Q4`) | `102,7 mln` -> `2,0 mln` / `0,0 mln` |
| **Skarbowe i BGK** *(od `2018-04-16`)* | `83` (`2025-2026`; `79` w `2026 Q3-Q4`) | `52` (`2018`) | `83` / `83` (`79` w `2026 Q4`) | `912,8 mln` -> `2 487,4 mln` / `4 577,5 mln` |
| **Listy zastawne (hip. + publ.)** | `61` (`2018-2019`; `57` w `2018 Q4`) | `43` (`2023`) | `46` / `44` (`37` w `2026 Q4`) | `7,6 mln` -> `7,0 mln` / `13,9 mln` (`137,9 mln` w `2026`) |
| **Obligacje spółdzielcze** | `41` (`2015`; `41` w `2015 Q3`) | `2` (`2025-2026`) | `2` / `2` (`2` w `2026 Q4`) | `10,6 mln` -> `0,5 mln` / `0,0 mln` |

![Wielkość rynku Catalyst kwartalnie 2010-2026](assets/figures/pl/fig_cat1_market_size_quarterly.png)

![Płynność sesyjna i pakietowa Catalyst 2010-2026](assets/figures/pl/fig_cat2_turnover_monthly_quarterly.png)

### Empiryczny indeks stresu cenowego i niepłynności (`2011 Q1 - 2026 Q4`)

Dzienne biuletyny GPW Catalyst nie zawierają kwoty całej emisji (w mld zł) ani formalnego rejestru przypadków niewykupienia papierów, lecz pozwalają dokładnie mierzyć w czasie **dyskonto cenowe i brak handlu na rynku wtórnym**. Po fali dyskont z lat `2015` (`9,9%` w `2016 Q1`) oraz `2018-2020` (szczyt w `2020 Q2`: `12,1%` korporacyjnych ISIN-ów notowanych poniżej `80%` nominału), w `2024 Q4` odsetek serii w głębokim dyskoncie spadł do `0,0%`, by w `2025-2026` wzrosnąć punktowo do `2,2%` (`2026 Q4`). Równocześnie udział sesji bez żadnej transakcji na obligacjach korporacyjnych obniżył się z `87,1%` w `2011` r. do minimum `62,6%` w `2023 Q4` (`69,3%` w `2026 Q4`).

![Stres cenowy i niepłynność obligacji korporacyjnych 2011-2026](assets/figures/pl/fig_cat3_corporate_stress_and_liquidity.png)

---

## Część 2. Badanie obligacji deweloperów na rynku Catalyst (2009-2026)

### 1. Próba i pokrycie danych

Baza deweloperów obejmuje `439` serii obligacji (`417` w `PLN`, `22` w `EUR`) wyemitowanych przez `29` podmiotów między `2010-04-27` a `2026-11-24` (`288 394` obserwacji dziennych do `2026-12-14`). Sprawozdania finansowe przed debiutem dopasowano do `335` serii (`76,3%`, `25` emitentów: `244` serie spółek GPW i `91` serii spółek niegiełdowych/wycofanych z GPW). Programy kowenantowe obejmują `273` serie (`34` programy dla `23` emitentów), status zabezpieczenia potwierdzono dla `276` serii, próg `ND/KW` dla `116` serii (`113` z wyliczonym buforem), a próg zadłużenia ogólnego dla `91` serii (`66` z buforem).

| Przekrój próby | Liczba serii (`n`) | Udział / emitenci | Mediana spreadu vs WIBOR 3M | Mediana aktywnych dni (30d) | Mediana obrotu 30d (tys. PLN) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `2009-2014` | `79` | `18,0%` (`18` emitentów) | `4,70 p.p.` | `1,0` | `0,00` |
| `2015-2021` | `211` | `48,1%` (`27` emitentów) | `4,07 p.p.` | `1,0` | `10,02` |
| `2022-2026` | `149` | `33,9%` (`25` emitentów) | `4,29 p.p.` | `15,0` | `711,66` |
| `GPW RR` (regulowany detal) | `66` | `15,0%` | - | `25,5` | `1 151,69` |
| `GPW ASO` (alternatywny) | `266` | `60,6%` | - | `2,0` | `27,73` |
| `BS ASO` (BondSpot ASO) | `107` | `24,4%` | - | `0,0` | `0,00` |

![Cykl emisji i marże deweloperów 2010-2026](assets/figures/pl/fig0_market_cycle_2010_2026.png)

### 2. Determinanty marży pierwotnej w regresjach OLS (błędy klastrowane na emitencie)

W regresjach `OLS` dla serii GPW w `PLN` (`max VIF <= 3,20`) większa skala aktywów obniża spread pierwotny, natomiast wyższa dźwignia netto z uwzględnieniem `MSSF 16` podnosi marżę ponad `WIBOR 3M`. W okresie wysokich stóp (`2022-2026`) nachylenie dla `ND/KW` wzrosło do `+1,6268 p.p.` (`p = 2,73e-07`, `R2 = 0,679`) wobec `+0,9414 p.p.` (`p = 0,0586`, `R2 = 0,658`) w latach `2015-2021`. W rozszerzonej próbie ze spółkami niegiełdowymi (`n = 301`, `24` klastry) kierunek pozostaje identyczny (`ND/KW = +1,7526 p.p., p = 2,19e-08`), przy niższym dopasowaniu (`R2 = 0,340`) z uwagi na brak jednolitego wskaźnika pokrycia odsetek EBITDA w starszych sprawozdaniach PDF.

| Zmienna objaśniająca | GPW `2009-2026` (`n=211`, `R2=0,589`) | GPW `2015-2021` (`n=91`, `R2=0,658`) | GPW `2022-2026` (`n=88`, `R2=0,679`) | GPW + niegiełdowe `2009-2026` (`n=301`, `R2=0,340`) |
| :--- | :---: | :---: | :---: | :---: |
| `Log(Aktywa razem)` | `-1,0552 (p = 4,27e-06)` | `-1,1002 (p = 2,46e-07)` | `-1,3483 (p = 1,04e-06)` | `-0,7629 (p = 0,0063)` |
| `ND (z MSSF 16) / Kapitał własny` | `+1,2461 (p = 3,86e-05)` | `+0,9414 (p = 0,0586)` | `+1,6268 (p = 2,73e-07)` | `+1,7526 (p = 2,19e-08)` |
| `Pokrycie odsetek EBITDA` | `-0,0140 (p = 6,88e-05)` | `-0,0201 (p = 0,0004)` | `-0,0134 (p = 0,0761)` | - |
| `Płynność bieżąca` | `-0,1194 (p = 0,1348)` | `-0,4390 (p = 0,0537)` | `-0,2258 (p = 0,0494)` | - |
| `Realny HPI r/r (%)` | `-0,0359 (p = 0,0050)` | `+0,2085 (p = 1,23e-08)` | `-0,0004 (p = 0,975)` | - |
| `Reżim wysokich stóp (2022-2026)` | `+0,4914 (p = 0,0007)` | - | - | `+0,4073 (p = 0,0266)` |

![Spread pierwotny vs dźwignia w dwóch reżimach stóp](assets/figures/pl/fig1_spread_fundamentals_regimes.png)

W przekroju `24` emitentów posiadających jednocześnie wyliczone `ND/KW` oraz szacowany spread pierwotny (`15` spółek GPW i `9` niegiełdowych/wycofanych) zachodzi dodatnia korelacja (`r = +0,50, p = 0,013`): najwięksi deweloperzy mieszkaniowi z niskim lewarem (`Dom Development`, `Atal`, `Archicom`) emitują poniżej `3,1 p.p.`, podczas gdy spółki o wyższym lewarowaniu lub pozagiełdowe skupiają się w przedziale `4,3-6,0 p.p.`.

![Mapa ryzyka i wyceny 24 deweloperów](assets/figures/pl/fig5_issuer_leverage_spread_map.png)

### 3. Selekcja ryzyka przez zabezpieczenia

W próbie `276` serii z potwierdzonym statusem zabezpieczenia obligacje zabezpieczone oferują wyższy spread pierwotny, wyższą marżę kontraktową oraz wyższe przeddebiutowe `ND/KW` niż obligacje niezabezpieczone, co odpowiada selekcji ryzyka (zabezpieczenie towarzyszy bardziej ryzykownym lub celowym emisjom). Większa mediana `log_aktywa` w grupie zabezpieczonej odzwierciedla duże grupy wielopodmiotowe poręczające emisje spółek celowych.

| Zmienna | Niezabezpieczone (`n`) | Zabezpieczone (`n`) | Mann-Whitney U (`p`) | Korelacja Spearmana (`r`) |
| :--- | :---: | :---: | :---: | :---: |
| `Spread szacowany vs WIBOR 3M (p.p.)` | `3,85` (`181`) | `4,635` (`86`) | `3,19e-10` | `+0,3857 (p = 6,74e-11)` |
| `Marża kontraktowa (p.p.)` | `4,00` (`91`) | `5,00` (`47`) | `2,39e-07` | `+0,4197 (p = 4,94e-07)` |
| `Przeddebiutowe ND (MSSF 16) / KW` | `0,4543` (`172`) | `0,6054` (`66`) | `5,75e-07` | - |
| `Aktywne dni obrotu (30d)` | `3,0` (`184`) | `10,0` (`92`) | `0,0031` | `+0,1850 (p = 0,0024)` |
| `Średni kurs czysty 30d (%)` | `100,47%` (`109`) | `100,20%` (`73`) | `0,0113` | `-0,2037 (p = 0,0065)` |

![Selekcja ryzyka przez zabezpieczenia](assets/figures/pl/fig2_collateral_selection.png)

### 4. Wygasanie płynności wtórnej i sztywność kursu wokół nominału

1. **Skok płynności w `2022-2026` i segmentacja:** mediana aktywnych dni w pierwszych `30` sesjach wzrosła z `1,0` (`2015-2021`) do `15,0` (`2022-2026`, `U = 9034,5, p = 1,61e-12`), a obrót skumulowany z `10,02` do `711,66 tys. PLN` (`p = 1,11e-11`). Między segmentami testy Kruskala-Wallisa potwierdzają rozdział dni handlu (`H = 129,95, p = 6,04e-29`) i obrotu (`H = 103,88, p = 2,77e-23`; każda para `p <= 6,46e-07`).
2. **Zanik obrotu po sesji piątej:** między oknami `1-5` a `21-60` sesji średnia dzienna liczba transakcji spada z `5,371` do `1,518` na całej próbie (`Wilcoxon p = 1,69e-15`, `60,07%` spadków) i z `12,942` do `3,995` w `GPW RR` (`p = 4,77e-07`, `72,31%` spadków). Udział sesji bez żadnej transakcji w oknach `1-5 -> 61-120` rośnie z `24,8%` do `39,0%` w `GPW RR`, z `68,8%` do `80,8%` w `GPW ASO` i sięga `94,6%-95,8%` w `BS ASO`.
3. **Brak reakcji kursu czystego `30d` na bilans:** mediana kursu w `30` dni po debiucie nie zmienia się między okresami (`100,298%` vs `100,383%`, `p = 0,215`), a regresje odchylenia od `100%` nie wykazują żadnej zmiennej o `p < 0,10` (`adjR2 <= 0,04`).

![Płynność po debiucie i segmentacja Catalyst](assets/figures/pl/fig3_liquidity_decay_and_segments.png)

### 5. Bufor kowenantów, wyłączenia definicyjne i opóźniona przecena

Większy zapas poniżej progu zadłużenia ogólnego wiąże się ujemnie z marżą kontraktową (`Spearman r = -0,5301, p = 0,0006, n = 38` PLN) oraz spreadem szacowanym (`r = -0,3048, p = 0,0169, n = 61`). Analiza przypadków ujemnego bufora na surowym bilansie ujawnia dwa mechanizmy konstrukcyjne umów emisji:

- **Wyłączenia definicyjne (*carve-outs*):** wszystkie `7` przypadków ujemnego surowego zapasu `ND/KW` (`Atal`) wynika ze stosowania w kowenancie wyłączenia pożyczek podmiotów powiązanych i zobowiązań leasingowych `MSSF 16`, a wszystkie `20` przypadków dla zadłużenia ogólnego (`Cavatina Holding` `16`, `White Stone Development` `4`) wynika z wyłączenia zaliczek od nabywców mieszkań z definicji długu w warunkach emisji.
- **Opóźniona reakcja rynku wtórnego (`Ghelamco Invest`):** wszystkie `8` serii przełamujących próg `80%` w latach `2022-2026` (`GHE0226` - `GHE1128`, minimum `51,80%`) startowało przy nominale (`100,13%` vs `100,44%`, `p = 0,2427`) przy wysokim obrocie detalicznym (`29,0` vs `14,0` aktywnych dni, `p = 0,0025`). Skonsolidowane raporty gwaranta (`Granbero Holdings Ltd.`, `n = 10`) wykazywały zapas `+29,73 p.p.` pod progiem `70%` aż do załamania cen w maju `2025` r. (`mediana 317,5 sesji po debiucie`).

![Bufor kowenantów i przypadek Ghelamco Invest](assets/figures/pl/fig4_covenant_slack_and_distress.png)

### 6. Ograniczenia danych

1. **Jednolity bilans vs wyłączenia kowenantowe:** obecny bufor zestawia umowny próg ze standardowym wskaźnikiem bilansowym bez korekty o wyłączenia z prospektów (`Atal`, `Cavatina Holding`, `White Stone Development`).
2. **Braki przeddebiutowe:** `104` serie (`23,7%`) nie posiadają raportu sprzed debiutu (głównie `Arche` `14`, `Developres` `5`, `JHM Development` `4`, `J.W. Construction` `3` oraz najstarsze emisje `2010-2016`).
3. **Granica kalendarzowa i serie `EUR`:** `8` serii z Q4 `2021` r. w obecnym grupowaniu rocznym leży w grupie `2015-2021`, a `22` serie w `EUR` są wyłączone z regresji spreadu `PLN`.

---

## Część 3. Architektura ETL, schemat SQLite i uruchomienie

- **Obejście TLS (`curl_cffi`):** serwer `gpwcatalyst.pl` korzysta z zapory F5 BIG-IP odrzucającej standardowych klientów Pythona (`urllib`, `requests`, `httpx`). Skrypt `scripts/catalyst_etl.py` imituje TLS przeglądarki z mechanizmem opóźnień (`240s` przy limicie) i idempotentną tabelą `etl_file_log`.
- **Schemat `bonds_daily` i eksport Parquet:** normalizuje historyczne pliki `.xls` (`xlrd`) i `.xlsx` (`openpyxl`) z `5` indeksami (`session_date`, `isin`, `ticker`, `category`, `close_price_pct`), gotowymi widokami (`v_corporate_bonds`, `v_distressed_bonds`, `v_market_liquidity_daily`) oraz eksportem ZSTD do `data/catalyst.parquet` przez DuckDB.

### Gotowe zapytania SQL (`data/catalyst.db` w DataGrip)

1. **Wyszukanie serii w głębokim dyskoncie na ostatniej sesji:**

```sql
SELECT session_date, ticker, isin, close_price_pct AS clean_price_pct, coupon_pct, maturity_date, trades_count, turnover_value_thous
FROM v_distressed_bonds
WHERE session_date = (SELECT MAX(session_date) FROM bonds_daily)
ORDER BY close_price_pct ASC;
```

2. **Wyliczenie ceny brudnej (`Dirty Price`) dla aktywnych obligacji korporacyjnych:**

```sql
SELECT session_date, ticker, isin, nominal_value, close_price_pct, accrued_interest, dirty_price_pln, trades_count, turnover_value_thous
FROM v_corporate_bonds
WHERE session_date = '2026-12-14' AND trades_count > 0
ORDER BY turnover_value_thous DESC;
```

3. **Roczne podsumowanie płynności całego Catalyst:**

```sql
SELECT SUBSTR(session_date, 1, 4) AS year, COUNT(DISTINCT session_date) AS trading_days,
       ROUND(AVG(listed_bonds_count), 0) AS avg_listed_bonds, ROUND(AVG(traded_bonds_count), 0) AS avg_traded_bonds_per_day,
       ROUND(AVG(liquidity_pct), 1) AS avg_liquidity_rate_pct, ROUND(SUM(total_turnover_kpln) / 1000.0, 2) AS total_annual_turnover_million_pln
FROM v_market_liquidity_daily
GROUP BY SUBSTR(session_date, 1, 4)
ORDER BY year DESC;
```

### Szybki start

Wymagany Python `3.10+`. Parametry zakresu dat (`START_YEAR`, `END_YEAR`, `END_MONTH`) znajdują się na początku `scripts/catalyst_etl.py`:

```bash
pip install -r requirements.txt
python scripts/catalyst_etl.py
python scripts/generate_market_figures.py
```

Pełne odtworzenie części badawczej dla deweloperów (wymaga wcześniejszego wygenerowania `data/catalyst.parquet`):

```bash
python scripts/fetch_financials.py
python scripts/enrich_bond_terms.py
python scripts/merge_dataset.py
python scripts/run_analysis.py
python scripts/generate_figures.py
```
