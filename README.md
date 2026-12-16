# Baza Notowań Catalyst GPW i Analiza Rynku Długu Korporacyjnego (2009-2026)

<details>
<summary><strong>English version (click to expand)</strong></summary>

This repository began as an idempotent Python ETL scraping daily session bulletins from the **Warsaw Stock Exchange Catalyst** debt market (`2009-09-30` to `2026-12-14`, `2,240,804` rows across `2,850` unique ISINs) into **SQLite** and **Parquet**. It now covers both market-wide Catalyst dynamics (`2010 Q1 - 2026 Q4`) and an empirical fixed-income pipeline spanning `439` real-estate developer bond series across `29` issuers (`335` with pre-debut financials, `273` matched to covenant programs).

### Key findings in English

1. **Does Catalyst keep shrinking?** No. After contracting from its `2014-2017` peak (`550` corporate ISINs, `225` corporate issuer codes) to a `2022-2023` trough (`297` corporate ISINs in `2022`, `101` corporate issuers in `2023`), the corporate bond segment rebounded to `396` series in `2025` (`392` in `2026`) and `115` issuers (`114` in `2026`), while annual PLN order-book turnover expanded to `1,847.5M PLN` in `2024` (`1,815.7M` in `2025`). Meanwhile, Municipal & EIB series surged to `526` in `2026` (overtaking corporate series), Treasury & BGK turnover reached `4,577.5M PLN` in `2025`, and cooperative bank bonds declined to `2` active series.

![GPW Catalyst market size quarterly](assets/figures/en/fig_cat1_market_size_quarterly.png)

*Figure 1.* Quarterly evolution of the GPW Catalyst bond market (`2010 Q1 - 2026 Q4`, `2,240,804` session rows across `2,850` ISINs). Panel A shows active issuer codes (corporate peak `188` in `2014 Q4`, down to `105` in `2026 Q4`; municipal & EIB rising to `111`). Panel B shows listed ISIN series (corporate peak `454` in `2017 Q4`, trough `297` in `2022`, `324` in `2026 Q4`; municipal & EIB peak `521` in `2026 Q1`, `518` in `2026 Q4`; Treasury & BGK `79` series since `2018-04-16`; covered bonds `37`; cooperative declining from `41` in `2015 Q3` to `2` in `2026 Q4`).

![GPW Catalyst secondary liquidity](assets/figures/en/fig_cat2_turnover_monthly_quarterly.png)

*Figure 2.* Secondary order-book liquidity (`2010 - 2026`). Panel A plots 3-month rolling averages of monthly PLN order-book turnover excluding block trades (peaks: `355M PLN` for corporate bonds and `599M PLN` for Treasury & BGK). Panel B compares quarterly PLN session turnover vs. quarterly block-trade share (median `5.0%`, `90th` percentile `33.2%`).

![Corporate distress and zero-trading share](assets/figures/en/fig_cat3_corporate_stress_and_liquidity.png)

*Figure 3.* Quarterly corporate bond price distress and illiquidity (`2011 Q1 - 2026 Q4`, quarters with `>= 90` corporate ISINs). Deep-discount share (`clean price < 80%`) peaked at `12.1%` (`2020 Q2`), dropped to `0.0%` (`2024 Q4`), and stood at `2.2%` (`2026 Q4`). Zero-trade session share declined from `87.1%` (`2011`) to a low of `62.6%` (`2023 Q4`), standing at `69.3%` in `2026 Q4`.

2. **Real-estate developer primary spreads:** In issuer-clustered OLS on GPW PLN series (`n = 211`, `R2 = 0.589`), spreads widen with pre-debut `Net Debt (IFRS 16) / Equity` (`+1.2461 pp, p = 3.86e-05`) and compress with `Log(Total Assets)` (`-1.0552 pp, p = 4.27e-06`). In `2022-2026` (`n = 88`, `R2 = 0.679`), the leverage coefficient rises to `+1.6268 pp` (`p = 2.73e-07`) vs. `+0.9414 pp` (`p = 0.0586`) in `2015-2021`. Across `24` developers with both measures, issuer medians correlate positively (`r = +0.50, p = 0.013`).

![Developer bond cycle 2010-2026](assets/figures/en/fig0_market_cycle_2010_2026.png)

*Figure 4.* Primary issuance cycle of real-estate developer bonds on Catalyst (`n = 439` series across `29` issuers, `2010 - 2026`). Panel A shows annual debut counts (from `5` in `2010` to `41` in `2024`) and median 3M WIBOR (`0.21%` in `2021` to `7.01%` in `2022`, `3.85%` in `2026`). Panel B tracks annual medians of estimated primary spreads (`5.77 pp` in `2010`, `3.43 pp` in `2018`, `4.81 pp` in `2023`, `3.26 pp` in `2026`) alongside median 30-day active sessions (jumping to `22.0` in `2024`).

![Primary spread OLS across regimes](assets/figures/en/fig1_spread_fundamentals_regimes.png)

*Figure 5.* Pre-debut balance sheet and primary spreads across rate regimes (GPW-listed PLN series, OLS with issuer-clustered SEs). Panel A plots `Net Debt (IFRS 16) / Equity` vs. primary spread for `2015-2021` (`n = 91`, `14` clusters, `R2 = 0.658`, slope `+0.9414 pp`, `p = 0.0586`) and `2022-2026` (`n = 88`, `14` clusters, `R2 = 0.679`, slope `+1.6268 pp`, `p = 2.73e-07`); full sample `2009-2026` (`n = 211`, `R2 = 0.589`) gives high-rate dummy `+0.4914 pp` (`p = 0.0007`). Panel B shows issuer scale (`log Total Assets`) slopes (`-1.1002 pp`, `p = 2.46e-07` in `2015-2021`; `-1.3483 pp`, `p = 1.04e-06` in `2022-2026`).

![Risk-pricing landscape across 24 developers](assets/figures/en/fig5_issuer_leverage_spread_map.png)

*Figure 6.* Issuer-level medians of pre-debut `Net Debt (IFRS 16) / Equity` vs. primary spread across `24` developers (`15` GPW-listed, `9` non-listed or delisted; Pearson `r = +0.50`, `p = 0.013`). Bubble size is proportional to series count (`n` shown in parentheses for labeled boundary issuers).

3. **Collateral risk selection (`n = 276`):** Secured developer bonds exhibit wider spreads (`4.635` vs. `3.85 pp`, `p = 3.19e-10`), higher contractual margins (`5.00` vs. `4.00 pp`, `p = 2.39e-07`), and higher pre-debut leverage (`0.6054` vs. `0.4543`, `p = 5.75e-07`).

![Collateral risk selection](assets/figures/en/fig2_collateral_selection.png)

*Figure 7.* Collateral status and issuer risk selection (`n = 276` series; boxes show IQR with median line, whiskers `1.5 x IQR`). Panel A compares unsecured vs. secured estimated spreads (`3.85`, `n = 181` vs. `4.635 pp`, `n = 86`, Mann-Whitney `p = 3.19e-10`) and contractual margins (`4.00`, `n = 91` vs. `5.00 pp`, `n = 47`, `p = 2.39e-07`). Panel B compares pre-debut `Net Debt (IFRS 16) / Equity` (`0.4543`, `n = 172` vs. `0.6054`, `n = 66`, `p = 5.75e-07`).

4. **Post-debut liquidity decay & par rigidity:** Median 30-day active sessions jumped from `1.0` (`2015-2021`) to `15.0` (`2022-2026`, `p = 1.61e-12`), yet zero-trade incidence remains high outside `GPW RR` (`GPW ASO`: `68.8%-80.8%`, `BS ASO`: `94.6%-95.8%`) while 30-day clean prices hug par (`100.30%-100.38%`, `p = 0.215`, `OLS adjR2 <= 0.04`).

![Post-debut zero-trade share and venue segmentation](assets/figures/en/fig3_liquidity_decay_and_segments.png)

*Figure 8.* Post-debut secondary trading decay and market segmentation. Panel A shows zero-trade session shares across post-debut windows `1-5` to `61-120` sessions (`GPW RR`, `n = 66`: `24.8%` to `39.0%`; `GPW ASO`, `n = 266`: `68.8%` to `80.8%`; `BS ASO`, `n = 107`: `94.6%` to `95.8%`; Wilcoxon test `1-5` vs. `21-60` daily trades: full sample `p = 1.69e-15`, `GPW RR p = 4.77e-07`). Panel B shows median 30-day active sessions by regime (`2015-2021`: `1.0` vs. `2022-2026`: `15.0`, Mann-Whitney `p = 1.61e-12`; Kruskal-Wallis across venues `H = 129.95`, `p = 6.04e-29`); 30-day clean prices stay near par (`100.298%` vs. `100.383%`, `p = 0.215`, `OLS adjR2 <= 0.04`).

5. **Covenant slack & delayed repricing:** Total-debt slack correlates negatively with contractual margins (`Spearman r = -0.5301, p = 0.0006, n = 38`), though raw balance-sheet ratios require adjustment for contractual carve-outs (`Atal`, `Cavatina Holding`, `White Stone Development`). High guarantor headroom (`+29.73 pp`) did not prevent delayed May `2025` repricing across `8` `Ghelamco Invest` series (`median 317.5 sessions post-debut`).

![Covenant slack and delayed repricing](assets/figures/en/fig4_covenant_slack_and_distress.png)

*Figure 9.* Covenant headroom and delayed secondary repricing. Panel A plots raw balance-sheet headroom under total-debt thresholds against contractual margin (`Spearman r = -0.5301`, `p = 0.0006`, `n = 38` PLN series); negative raw readings (`Cavatina Holding`: `14` PLN / `16` total) reflect contractual customer-advance carve-outs. Panel B compares post-debut price trajectories across `8` `Ghelamco Invest` series dropping below `80%` (min `51.80%`, repriced in May `2025` after median `317.5` sessions despite `+29.73 pp` guarantor headroom below `70%`) against `141` `2022-2026` peer series.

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

*Rysunek 1.* Kwartalna ewolucja rynku obligacji GPW Catalyst (`2010 Q1 - 2026 Q4`, `2 240 804` obserwacje sesyjne dla `2 850` kodów ISIN). Panel A przedstawia liczbę aktywnych emitentów (korporacyjne: szczyt `188` w `2014 Q4`, spadek do `105` w `2026 Q4`; komunalne i EBI: wzrost do `111`). Panel B prezentuje liczbę notowanych serii ISIN (korporacyjne: szczyt `454` w `2017 Q4`, minimum `297` w `2022` r., `324` w `2026 Q4`; komunalne i EBI: szczyt `521` w `2026 Q1`, `518` w `2026 Q4`; Skarbowe i BGK od `2018-04-16`: `79` serii; listy zastawne: `37`; spółdzielcze: spadek z `41` w `2015 Q3` do `2` w `2026 Q4`).

![Płynność sesyjna i pakietowa Catalyst 2010-2026](assets/figures/pl/fig_cat2_turnover_monthly_quarterly.png)

*Rysunek 2.* Płynność wtórna na rynku GPW Catalyst (`2010 - 2026`). Panel A pokazuje 3-miesięczną średnią kroczącą miesięcznych obrotów sesyjnych `PLN` bez transakcji pakietowych (szczyt korporacyjnych: `355 mln PLN`, Skarbowych i BGK: `599 mln PLN`). Panel B zestawia kwartalny obrót sesyjny w `PLN` z udziałem transakcji pakietowych (mediana kwartalna `5,0%`, `90.` percentyl `33,2%`).

### Empiryczny indeks stresu cenowego i niepłynności (`2011 Q1 - 2026 Q4`)

Dzienne biuletyny GPW Catalyst nie zawierają kwoty całej emisji (w mld zł) ani formalnego rejestru przypadków niewykupienia papierów, lecz pozwalają dokładnie mierzyć w czasie **dyskonto cenowe i brak handlu na rynku wtórnym**. Po fali dyskont z lat `2015` (`9,9%` w `2016 Q1`) oraz `2018-2020` (szczyt w `2020 Q2`: `12,1%` korporacyjnych ISIN-ów notowanych poniżej `80%` nominału), w `2024 Q4` odsetek serii w głębokim dyskoncie spadł do `0,0%`, by w `2025-2026` wzrosnąć punktowo do `2,2%` (`2026 Q4`). Równocześnie udział sesji bez żadnej transakcji na obligacjach korporacyjnych obniżył się z `87,1%` w `2011` r. do minimum `62,6%` w `2023 Q4` (`69,3%` w `2026 Q4`).

![Stres cenowy i niepłynność obligacji korporacyjnych 2011-2026](assets/figures/pl/fig_cat3_corporate_stress_and_liquidity.png)

*Rysunek 3.* Kwartalny stres cenowy i niepłynność obligacji korporacyjnych na Catalyst (`2011 Q1 - 2026 Q4`, kwartały z `>= 90` seriami korporacyjnymi). Odsetek serii notowanych poniżej `80%` nominału osiągnął szczyt `12,1%` w `2020 Q2`, spadł do `0,0%` w `2024 Q4` i wyniósł `2,2%` w `2026 Q4`. Udział sesji bez transakcji spadł z `87,1%` (`2011`) do minimum `62,6%` (`2023 Q4`), osiągając `69,3%` w `2026 Q4`.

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

*Rysunek 4.* Cykl emisji obligacji deweloperów na GPW Catalyst (`n = 439` serii, `29` emitentów, `2010 - 2026`). Panel A przedstawia roczną liczbę debiutów (od `5` w `2010` r. do `41` w `2024` r.) oraz medianę stawki `WIBOR 3M` (`0,21%` w `2021`, `7,01%` w `2022`, `3,85%` w `2026`). Panel B pokazuje roczne mediany szacowanego spreadu pierwotnego (`5,77 p.p.` w `2010`, `3,43 p.p.` w `2018`, `4,81 p.p.` w `2023`, `3,26 p.p.` w `2026`) oraz medianę liczby aktywnych dni obrotu w pierwszych `30` sesjach (wzrost do `22,0` w `2024` r.).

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

*Rysunek 5.* Przeddebiutowa sytuacja bilansowa a spread pierwotny w dwóch reżimach stóp procentowych (serie GPW w `PLN`, regresja `OLS` z błędami standardowymi klastrowanymi na emitencie). Panel A zestawia wskaźnik `ND (z MSSF 16) / KW` w latach `2015-2021` (`n = 91`, `14` klastrów, `R2 = 0,658`, nachylenie `+0,9414 p.p.`, `p = 0,0586`) oraz `2022-2026` (`n = 88`, `14` klastrów, `R2 = 0,679`, `+1,6268 p.p.`, `p = 2,73e-07`); na całej próbie `2009-2026` (`n = 211`, `R2 = 0,589`) zmienna reżimu wysokich stóp wynosi `+0,4914 p.p.` (`p = 0,0007`). Panel B prezentuje zależność od skali aktywów (`log Aktywa razem`: `-1,1002 p.p.`, `p = 2,46e-07` w `2015-2021`; `-1,3483 p.p.`, `p = 1,04e-06` w `2022-2026`).

W przekroju `24` emitentów posiadających jednocześnie wyliczone `ND/KW` oraz szacowany spread pierwotny (`15` spółek GPW i `9` niegiełdowych/wycofanych) zachodzi dodatnia korelacja (`r = +0,50, p = 0,013`): najwięksi deweloperzy mieszkaniowi z niskim lewarem (`Dom Development`, `Atal`, `Archicom`) emitują poniżej `3,1 p.p.`, podczas gdy spółki o wyższym lewarowaniu lub pozagiełdowe skupiają się w przedziale `4,3-6,0 p.p.`.

![Mapa ryzyka i wyceny 24 deweloperów](assets/figures/pl/fig5_issuer_leverage_spread_map.png)

*Rysunek 6.* Mediany przeddebiutowego wskaźnika `ND (z MSSF 16) / KW` oraz szacowanego spreadu pierwotnego na poziomie `24` emitentów (`15` spółek GPW i `9` spółek niegiełdowych/wycofanych; korelacja Pearsona `r = +0,50`, `p = 0,013`). Wielkość punktu odpowiada liczbie serii emitenta (podana w nawiasie dla podpisanych podmiotów granicznych).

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

*Rysunek 7.* Status zabezpieczenia a selekcja ryzyka emitentów (`n = 276` serii; wykresy pudełkowe pokazują rozstęp ćwiartkowy `IQR` z medianą i wąsami `1,5 x IQR`). Panel A porównuje serie niezabezpieczone i zabezpieczone pod względem spreadu szacowanego (`3,85`, `n = 181` vs `4,635 p.p.`, `n = 86`, test Manna-Whitneya `p = 3,19e-10`) oraz marży kontraktowej (`4,00`, `n = 91` vs `5,00 p.p.`, `n = 47`, `p = 2,39e-07`). Panel B zestawia przeddebiutową dźwignię `ND (MSSF 16) / KW` (`0,4543`, `n = 172` vs `0,6054`, `n = 66`, `p = 5,75e-07`).

### 4. Wygasanie płynności wtórnej i sztywność kursu wokół nominału

1. **Skok płynności w `2022-2026` i segmentacja:** mediana aktywnych dni w pierwszych `30` sesjach wzrosła z `1,0` (`2015-2021`) do `15,0` (`2022-2026`, `U = 9034,5, p = 1,61e-12`), a obrót skumulowany z `10,02` do `711,66 tys. PLN` (`p = 1,11e-11`). Między segmentami testy Kruskala-Wallisa potwierdzają rozdział dni handlu (`H = 129,95, p = 6,04e-29`) i obrotu (`H = 103,88, p = 2,77e-23`; każda para `p <= 6,46e-07`).
2. **Zanik obrotu po sesji piątej:** między oknami `1-5` a `21-60` sesji średnia dzienna liczba transakcji spada z `5,371` do `1,518` na całej próbie (`Wilcoxon p = 1,69e-15`, `60,07%` spadków) i z `12,942` do `3,995` w `GPW RR` (`p = 4,77e-07`, `72,31%` spadków). Udział sesji bez żadnej transakcji w oknach `1-5 -> 61-120` rośnie z `24,8%` do `39,0%` w `GPW RR`, z `68,8%` do `80,8%` w `GPW ASO` i sięga `94,6%-95,8%` w `BS ASO`.
3. **Brak reakcji kursu czystego `30d` na bilans:** mediana kursu w `30` dni po debiucie nie zmienia się między okresami (`100,298%` vs `100,383%`, `p = 0,215`), a regresje odchylenia od `100%` nie wykazują żadnej zmiennej o `p < 0,10` (`adjR2 <= 0,04`).

![Płynność po debiucie i segmentacja Catalyst](assets/figures/pl/fig3_liquidity_decay_and_segments.png)

*Rysunek 8.* Zanik obrotu po debiucie i segmentacja rynku Catalyst. Panel A pokazuje udział sesji bez transakcji w oknach od `1-5` do `61-120` sesji (`GPW RR`, `n = 66`: `24,8%` do `39,0%`; `GPW ASO`, `n = 266`: `68,8%` do `80,8%`; `BS ASO`, `n = 107`: `94,6%` do `95,8%`; test Wilcoxona `1-5` vs `21-60` transakcji dziennie: cała próba `p = 1,69e-15`, `GPW RR p = 4,77e-07`). Panel B zestawia mediany aktywnych dni w `30d` według okresu (`2015-2021`: `1,0` vs `2022-2026`: `15,0`, test Manna-Whitneya `p = 1,61e-12`; test Kruskala-Wallisa między segmentami `H = 129,95`, `p = 6,04e-29`); mediana kursu czystego `30d` pozostaje blisko nominału (`100,298%` vs `100,383%`, `p = 0,215`, `OLS adjR2 <= 0,04`).

### 5. Bufor kowenantów, wyłączenia definicyjne i opóźniona przecena

Większy zapas poniżej progu zadłużenia ogólnego wiąże się ujemnie z marżą kontraktową (`Spearman r = -0,5301, p = 0,0006, n = 38` PLN) oraz spreadem szacowanym (`r = -0,3048, p = 0,0169, n = 61`). Analiza przypadków ujemnego bufora na surowym bilansie ujawnia dwa mechanizmy konstrukcyjne umów emisji:

- **Wyłączenia definicyjne (*carve-outs*):** wszystkie `7` przypadków ujemnego surowego zapasu `ND/KW` (`Atal`) wynika ze stosowania w kowenancie wyłączenia pożyczek podmiotów powiązanych i zobowiązań leasingowych `MSSF 16`, a wszystkie `20` przypadków dla zadłużenia ogólnego (`Cavatina Holding` `16`, `White Stone Development` `4`) wynika z wyłączenia zaliczek od nabywców mieszkań z definicji długu w warunkach emisji.
- **Opóźniona reakcja rynku wtórnego (`Ghelamco Invest`):** wszystkie `8` serii przełamujących próg `80%` w latach `2022-2026` (`GHE0226` - `GHE1128`, minimum `51,80%`) startowało przy nominale (`100,13%` vs `100,44%`, `p = 0,2427`) przy wysokim obrocie detalicznym (`29,0` vs `14,0` aktywnych dni, `p = 0,0025`). Skonsolidowane raporty gwaranta (`Granbero Holdings Ltd.`, `n = 10`) wykazywały zapas `+29,73 p.p.` pod progiem `70%` aż do załamania cen w maju `2025` r. (`mediana 317,5 sesji po debiucie`).

![Bufor kowenantów i przypadek Ghelamco Invest](assets/figures/pl/fig4_covenant_slack_and_distress.png)

*Rysunek 9.* Bufor kowenantów i opóźniona przecena na rynku wtórnym. Panel A zestawia surowy zapas poniżej progu zadłużenia ogólnego z marżą kontraktową (`Spearman r = -0,5301`, `p = 0,0006`, `n = 38` serii `PLN`); ujemne obserwacje (`Cavatina Holding`: `14` serii w `PLN`, `16` ogółem) wynikają z umownego wyłączenia zaliczek od klientów. Panel B porównuje ścieżki kursu czystego `8` serii `Ghelamco Invest` schodzących poniżej `80%` nominału (minimum `51,80%`, przecena w maju `2025` r. po medianie `317,5` sesji od debiutu mimo zapasu gwaranta `+29,73 p.p.` pod progiem `70%`) ze `141` zdrowymi seriami z lat `2022-2026`.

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
