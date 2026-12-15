# GPW Catalyst Bond Market ETL & Corporate Debt Research Pipeline (2009-2026)

[Wersja polska poniżej / Polish version available in collapsible section](#wersja-polska)

This repository started as an automated, idempotent Python ETL scraping daily session bulletins from the **Warsaw Stock Exchange Catalyst** debt market (`2009-09-30` through `2026-12-14`, `2,240,804` daily rows across `2,850` unique ISINs) into **SQLite** and **Parquet**. It now includes a complete empirical pipeline linking secondary bond market microstructure (`catalyst_corporate_daily.parquet`) with pre-debut financial statements (listed and non-listed issuers) and bond indenture covenants across **439 real-estate developer series** issued by **29 companies**.

## Repository structure

```text
catalyst-gpw-etl/
├── assets/
│   └── figures/
│       ├── fig0_market_cycle_2010_2026.png
│       ├── fig1_spread_fundamentals_regimes.png
│       ├── fig2_collateral_selection.png
│       ├── fig3_liquidity_decay_and_segments.png
│       ├── fig4_covenant_slack_and_distress.png
│       └── fig5_issuer_leverage_spread_map.png
├── data/
│   ├── analysis_summary.json               # Precomputed statistical and OLS results
│   ├── developer_covenants_programs.csv    # 34 bond programs across 23 issuers
│   ├── developer_non_listed_financials.csv # 65 historical reports for 8 non-GPW/delisted issuers
│   └── sample_corporate_bonds.csv          # 50-row sample of aggregated series metadata
├── scripts/
│   ├── catalyst_etl.py                     # Core GPW Catalyst bulletin scraper + SQLite/Parquet builder
│   ├── fetch_financials.py                 # Listed financial statements & macro regime merge
│   ├── enrich_bond_terms.py                # Primary issue terms & bond prospectus parser
│   ├── merge_dataset.py                    # Joins non-GPW financials, covenants & financial slack
│   ├── format_workbook.py                  # 8-sheet research Excel formatter
│   ├── run_analysis.py                     # Non-parametric tests, liquidity decay & clustered OLS
│   └── generate_figures.py                 # Reproduces the 6 PNG figures below (300 DPI)
├── .gitignore                              # Excludes heavy local DBs, Parquet files, XLSX, raw XLS/PDFs
├── README.md
└── requirements.txt
```

---

## Empirical findings: Polish real-estate developer bonds (2009-2026)

### 1. Sample and coverage

The merged dataset covers `439` series (`417` denominated in `PLN`, `22` in `EUR`, debuts from `2010-04-27` to `2026-11-24`, `288,394` daily session observations through `2026-12-14`). Pre-debut financial statements match `335` series (`76.3%`, `25` issuers: `244` listed GPW series and `91` non-listed or delisted series). Covenant programs match `273` series, collateral status covers `276` series, `ND/Equity` covenant thresholds cover `116` series (`113` with balance-sheet slack), and total debt thresholds cover `91` series (`66` with slack).

| Sample slice | Series (`n`) | Share / Issuers | Median spread vs. WIBOR 3M | Median active days (30d) | Median turnover 30d (kPLN) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `2009-2014` | `79` | `18.0%` (`18` issuers) | `4.70 pp` | `1.0` | `0.00` |
| `2015-2021` | `211` | `48.1%` (`27` issuers) | `4.07 pp` | `1.0` | `10.02` |
| `2022-2026` | `149` | `33.9%` (`25` issuers) | `4.29 pp` | `15.0` | `711.66` |
| `GPW RR` (retail regulated) | `66` | `15.0%` | - | `25.5` | `1,151.69` |
| `GPW ASO` (alternative) | `266` | `60.6%` | - | `2.0` | `27.73` |
| `BS ASO` (BondSpot ASO) | `107` | `24.4%` | - | `0.0` | `0.00` |

![Market cycle and issuance 2010-2026](assets/figures/fig0_market_cycle_2010_2026.png)

### 2. Primary credit spreads price issuer fundamentals across rate regimes

In issuer-clustered OLS regressions on GPW PLN issues (`max VIF <= 3.20`), larger balance sheets compress spreads while higher pre-debut net leverage (including `IFRS 16` leases) widens primary pricing. In the elevated-rate regime (`2022-2026`), the slope on `Net Debt / Equity` strengthens to `+1.627 pp` (`p = 2.73e-07`, `R2 = 0.679`) versus `+0.941 pp` (`p = 0.0586`, `R2 = 0.658`) in `2015-2021`. Extending the sample to non-listed issuers (`n = 301`, `24` clusters) confirms the direction (`ND/Equity = +1.753 pp, p = 2.19e-08`), though explanatory power drops (`R2 = 0.340`) without uniform EBITDA interest-coverage controls.

| Explanatory variable | GPW `2009-2026` (`n=211`, `R2=0.589`) | GPW `2015-2021` (`n=91`, `R2=0.658`) | GPW `2022-2026` (`n=88`, `R2=0.679`) | Extended GPW + non-GPW `2009-2026` (`n=301`, `R2=0.340`) |
| :--- | :---: | :---: | :---: | :---: |
| `Log(Total Assets)` | `-1.0552 (p = 4.27e-06)` | `-1.1002 (p = 2.46e-07)` | `-1.3483 (p = 1.04e-06)` | `-0.7629 (p = 0.0063)` |
| `Net Debt (incl. IFRS 16) / Equity` | `+1.2461 (p = 3.86e-05)` | `+0.9414 (p = 0.0586)` | `+1.6268 (p = 2.73e-07)` | `+1.7526 (p = 2.19e-08)` |
| `EBITDA Interest Coverage` | `-0.0140 (p = 6.88e-05)` | `-0.0201 (p = 0.0004)` | `-0.0134 (p = 0.0761)` | - |
| `Current Ratio` | `-0.1194 (p = 0.1348)` | `-0.4390 (p = 0.0537)` | `-0.2258 (p = 0.0494)` | - |
| `Real HPI YoY (%)` | `-0.0359 (p = 0.0050)` | `+0.2085 (p = 1.23e-08)` | `-0.0004 (p = 0.975)` | - |
| `High-Rate Regime (2022-2026)` | `+0.4914 (p = 0.0007)` | - | - | `+0.4073 (p = 0.0266)` |

![Primary spread vs leverage and regime shift](assets/figures/fig1_spread_fundamentals_regimes.png)

Across the `24` issuers with both pre-debut balance-sheet leverage and estimated primary spreads (`15` GPW-listed, `9` non-listed or delisted), issuer-level medians maintain a positive correlation (`r = +0.50, p = 0.013`): low-leverage residential leaders (`Dom Development`, `Atal`, `Archicom`) borrow below `3.1 pp` over `WIBOR 3M`, whereas higher-leverage or non-listed issuers cluster above `4.3-6.0 pp`.

![Risk-pricing landscape across 24 developers](assets/figures/fig5_issuer_leverage_spread_map.png)

### 3. Collateralization exhibits adverse risk selection

Across the cross-section, secured developer issues on Catalyst carry higher spreads, higher contractual margins, and higher pre-debut net leverage (`ND/Equity`) than unsecured issues (`n = 276`), consistent with risk-screening selection. Larger total assets in the secured subset reflect large multi-entity groups guaranteeing SPV or secured programs.

| Metric | Unsecured median (`n`) | Secured median (`n`) | Mann-Whitney U `p-value` | Spearman correlation (`r`) |
| :--- | :---: | :---: | :---: | :---: |
| `Est. Spread vs. WIBOR 3M (pp)` | `3.85` (`181`) | `4.635` (`86`) | `3.19e-10` | `+0.3857 (p = 6.74e-11)` |
| `Contractual Margin (pp)` | `4.00` (`91`) | `5.00` (`47`) | `2.39e-07` | `+0.4197 (p = 4.94e-07)` |
| `Pre-debut ND (IFRS 16) / Equity` | `0.4543` (`172`) | `0.6054` (`66`) | `5.75e-07` | - |
| `Active trading days (30d)` | `3.0` (`184`) | `10.0` (`92`) | `0.0031` | `+0.1850 (p = 0.0024)` |
| `Mean 30d clean price (%)` | `100.47%` (`109`) | `100.20%` (`73`) | `0.0113` | `-0.2037 (p = 0.0065)` |

![Collateral risk selection](assets/figures/fig2_collateral_selection.png)

### 4. Liquidity decays sharply post-debut while clean prices hug par

1. **Venue segmentation and rate regime jump:** active trading days in the first `30` sessions jumped from a median of `1.0` in `2015-2021` to `15.0` in `2022-2026` (`U = 9034.5, p = 1.61e-12`), while cumulative turnover increased from `10.02` to `711.66` kPLN (`p = 1.11e-11`). Across trading venues, Kruskal-Wallis tests confirm sharp separation in both active days (`H = 129.95, p = 6.04e-29`) and turnover (`H = 103.88, p = 2.77e-23`; all pairwise Mann-Whitney `p <= 6.46e-07`).
2. **Post-debut trading fade:** average daily trades decline across session windows `1-5`, `6-20`, `21-60`, and `61-120` from `5.371` to `1.958`, `1.518`, and `0.897` on the full sample (`Wilcoxon p = 1.69e-15`, `60.07%` declines), and from `12.942` to `6.311`, `3.995`, and `2.785` on `GPW RR` (`p = 4.77e-07`, `72.31%` declines).
3. **Par price rigidity:** 30-day secondary clean prices show zero regime shift (`100.298%` vs `100.383%`, `p = 0.215`) and zero sensitivity to issuer balance-sheet ratios (`model_3_kurs_odchylenie_od_100` `adjR2 <= 0.04`, all coefficients `p >= 0.10`), indicating that credit risk is priced into primary coupons instead of immediate post-listing discounts.

![Post-debut liquidity decay and venue segmentation](assets/figures/fig3_liquidity_decay_and_segments.png)

### 5. Covenant slack, accounting carve-outs, and delayed repricing

For issues with explicit total-debt limits (`n = 66`), larger balance-sheet covenant headroom correlates negatively with contractual primary margins (`Spearman r = -0.5301, p = 0.0006, n = 38` PLN) and estimated spreads (`r = -0.3048, p = 0.0169, n = 61`). More permissive `ND/Equity` ceilings coincide with wider primary spreads (`r = +0.2720, p = 0.0031, n = 116`).

Auditing negative raw slack outliers reveals two empirical traps when comparing standardized accounting ratios directly against bond covenants:
- **Contractual carve-outs explain negative raw slack:** all `7` cases with negative raw `ND/Equity` slack (`Atal`) reflect indenture formulas excluding shareholder loans and `IFRS 16` leases (`0.60` limit vs `0.63-1.17` unadjusted ratio). Similarly, all `20` negative raw total-debt slack cases (`Cavatina Holding` `16`, `White Stone Development` `4`) occur because their bond terms test net financial debt over assets minus cash and goodwill, excluding residential customer prepayments that inflate statutory liabilities.
- **High guarantor slack did not prevent delayed distress:** across `2022-2026`, all `8` series breaching the `80%` clean-price threshold (`Ghelamco Invest`: `GHE0226` through `GHE1128`, min `51.80%`) traded near par at debut (`100.13%` vs `100.44%`, `p = 0.2427`) with heavy retail participation (`29.0` vs `14.0` active days, `p = 0.0025`). Consolidated guarantor statements (`Granbero Holdings Ltd.`, `n = 10`) reported lower total liabilities (`40.27%` vs `62.36%`, `p = 3.21e-06`) and `+29.73 pp` headroom below the `70%` covenant prior to the May `2025` repricing (`median 317.5 sessions post-debut`).

![Covenant slack and delayed distress](assets/figures/fig4_covenant_slack_and_distress.png)

### 6. Data limitations

1. **Standardized ratios vs. bespoke covenant formulas:** current slack variables subtract generic balance-sheet leverage from contractual limits without adjusting for issuer-specific carve-outs (`Atal`, `Cavatina Holding`, `White Stone Development`).
2. **Pre-debut statement gaps:** `104` series (`23.7%`) lack pre-debut statements, concentrated in `Arche` (`14`), `Developres` (`5`), `JHM Development` (`4`), `J.W. Construction` (`3`), and early `2010-2016` issues predating public archive coverage or gated in electronic registry portals.
3. **Calendar regime cutoff and EUR series:** Q4 `2021` issues (`8` series spanning initial rate hikes) sit inside `2015-2021` under calendar-year binning, while `22` `EUR`-denominated issues are excluded from `PLN` spread OLS models.

---

## Core ETL architecture (`scripts/catalyst_etl.py`)

- **TLS fingerprint handling (`curl_cffi`):** `gpwcatalyst.pl` uses an F5 BIG-IP firewall that drops standard Python HTTP clients (`urllib`, `requests`, `httpx`). `catalyst_etl.py` impersonates browser TLS handshakes with low-concurrency workers and rate-limit cooldown (`240s`).
- **Idempotent ingestion (`etl_file_log`):** Tracks every processed `.xls` and `.xlsx` session bulletin so interrupted runs resume cleanly and re-runs only fetch or parse new trading days.
- **Relational schema & analytical views:** Normalizes heterogeneous legacy `.xls` (`xlrd`) and `.xlsx` (`openpyxl`) layouts into `bonds_daily` with `5` indexes (`session_date`, `isin`, `ticker`, `category`, `close_price_pct`) and prebuilt SQL views (`v_corporate_bonds`, `v_distressed_bonds`, `v_market_liquidity_daily`).
- **DuckDB ZSTD Parquet export:** Exports `bonds_daily` to `data/catalyst.parquet` for fast analytical queries in DuckDB, Pandas, Polars, or R.

### Database schema (`bonds_daily`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `session_date` | `TEXT` | Trading date (`YYYY-MM-DD`, composite primary key) |
| `isin` | `TEXT` | Instrument ISIN (composite primary key) |
| `ticker` | `TEXT` | Catalyst series ticker (e.g., `ABE0227`) |
| `category` | `TEXT` | Bond type (corporate, municipal, treasury, covered, cooperative) |
| `market` / `segment` | `TEXT` | Trading venue (`GPW ASO`, `GPW RR`, `BS RR`, `BS ASO`) |
| `trading_system` / `currency` | `TEXT` | Continuous (`C`) or single-price (`J`); `PLN` or `EUR` |
| `nominal_value` | `REAL` | Face value per bond (`100`, `1,000`, `10,000`) |
| `coupon_pct` / `accrued_interest` | `REAL` | Current period coupon rate (%) and accrued interest per unit |
| `maturity_date` | `TEXT` | Redemption date (`YYYY-MM-DD`) |
| `close_price_pct` / `ref_price_pct` | `REAL` | Clean closing price and reference price (% of par) |
| `open_price_pct`, `min_price_pct`, `max_price_pct`, `last_price_pct` | `REAL` | Session OHLC clean price series |
| `trades_count`, `volume_units`, `turnover_value_thous` | `INTEGER` / `REAL` | Order-book session activity |
| `block_volume_units`, `block_turnover_thous` | `INTEGER` / `REAL` | Off-book / block trades |

### Example analytical SQL queries

1. **Screen deeply discounted / potentially distressed series:**

```sql
SELECT
    session_date,
    ticker,
    isin,
    close_price_pct AS clean_price_pct,
    coupon_pct,
    maturity_date,
    trades_count,
    turnover_value_thous
FROM v_distressed_bonds
WHERE session_date = (SELECT MAX(session_date) FROM bonds_daily)
ORDER BY close_price_pct ASC;
```

2. **Compute dirty price in PLN for active corporate bonds:**

```sql
SELECT
    session_date,
    ticker,
    isin,
    nominal_value,
    close_price_pct,
    accrued_interest,
    dirty_price_pln,
    trades_count,
    turnover_value_thous
FROM v_corporate_bonds
WHERE session_date = '2026-12-14' AND trades_count > 0
ORDER BY turnover_value_thous DESC;
```

3. **Annual market liquidity and turnover aggregation:**

```sql
SELECT
    SUBSTR(session_date, 1, 4) AS year,
    COUNT(DISTINCT session_date) AS trading_days,
    ROUND(AVG(listed_bonds_count), 0) AS avg_listed_bonds,
    ROUND(AVG(traded_bonds_count), 0) AS avg_traded_bonds_per_day,
    ROUND(AVG(liquidity_pct), 1) AS avg_liquidity_rate_pct,
    ROUND(SUM(total_turnover_kpln) / 1000.0, 2) AS total_annual_turnover_million_pln
FROM v_market_liquidity_daily
GROUP BY SUBSTR(session_date, 1, 4)
ORDER BY year DESC;
```

## Quick start

Requires Python 3.10+. Configure `START_YEAR` / `END_YEAR` / `END_MONTH` in `scripts/catalyst_etl.py`, then run:

```bash
pip install -r requirements.txt
python scripts/catalyst_etl.py
```

To reproduce the empirical developer-bond enrichment, statistical tables, and publication charts after building `data/catalyst.parquet`:

```bash
python scripts/fetch_financials.py
python scripts/enrich_bond_terms.py
python scripts/merge_dataset.py
python scripts/run_analysis.py
python scripts/generate_figures.py
```

---

<a name="wersja-polska"></a>
<details>
<summary><strong>Wersja polska / Polish version (rozwiń)</strong></summary>

## Ewolucja projektu i zakres danych (2009-2026)

Repozytorium powstało jako w pełni zautomatyzowany, idempotentny skrypt ETL pobierający dzienne statystyki sesyjne rynku **GPW Catalyst** (`2009-09-30` - `2026-12-14`, `2 240 804` rekordy, `2 850` unikalnych kodów ISIN) do bazy **SQLite** (`data/catalyst.db`) i formatu **Parquet**. W kolejnym etapie pipeline został rozbudowany o analizę empiryczną obligacji deweloperów mieszkaniowych i komercyjnych: `439` serii wyemitowanych przez `29` podmiotów (`417` w `PLN`, `22` w `EUR`), połączonych ze sprawozdaniami przed debiutem (`335` serii: `244` GPW + `91` niegiełdowych/wycofanych z GPW) oraz `34` zestawami warunków emisji (`273` dopasowane serie).

### Główne wyniki empiryczne (deweloperzy `2009-2026`)

| Obszar badania | Próba i metoda | Zweryfikowany wynik |
| :--- | :--- | :--- |
| Wycena ryzyka na rynku pierwotnym | OLS klastrowany na emitencie (`GPW PLN`: `n=211`, `R2=0,589`; pełna próba: `n=301`, `R2=0,340`) | Większa skala aktywów obniża spread (`-1,055 p.p., p = 4,27e-06`), a wyższa dźwignia `ND/KW` (`MSSF 16`) go podnosi (`+1,246 p.p., p = 3,86e-05`). W latach `2022-2026` wrażliwość na `ND/KW` wzrosła do `+1,627 p.p.` (`p = 2,73e-07`, `R2 = 0,679`) wobec `+0,941 p.p.` (`p = 0,0586`) w latach `2015-2021`. |
| Selekcja negatywna zabezpieczeń | Mann-Whitney U + Spearman (`n=276`) | Obligacje zabezpieczone mają wyższy spread (`4,635` vs `3,85 p.p.`, `p = 3,19e-10`), wyższą marżę kontraktową (`5,00` vs `4,00 p.p.`, `p = 2,39e-07`) oraz wyższe przeddebiutowe `ND/KW` (`0,6054` vs `0,4543`, `p = 5,75e-07`). |
| Płynność wtórna i ceny po debiucie | Kruskal-Wallis, Wilcoxon, OLS (`n=439` / `n=185`) | Mediana `dni_tr_30d` wzrosła z `1,0` (`2015-2021`) do `15,0` (`2022-2026`, `p = 1,61e-12`). Aktywność koncentruje się w `GPW RR` (`mediana 25,5 dnia`, `H = 129,95, p = 6,04e-29`) i spada po pierwszych 5 sesjach (`Wilcoxon p = 1,69e-15`). Odchylenie kursu 30d od `100%` nie reaguje na fundamenty (`adjR2 <= 0,04`). |
| Bufor kowenantów i wyłączenia definicyjne | Spearman (`n=38` / `n=61`) + analiza odchyleń | Zapas zadłużenia ogólnego koreluje ujemnie z marżą kontraktową (`r = -0,5301, p = 0,0006`). Wszystkie ujemne bufory na surowym bilansie (`Atal`: `7`, `Cavatina Holding`: `16`, `White Stone Development`: `4`) wynikają z wyłączeń w warunkach emisji (pożyczki wspólników, `MSSF 16`, zaliczki od nabywców mieszkań). |
| Opóźniona przecena (`Ghelamco Invest`) | `8` serii `<80%` (`2023-2024`) vs `141` zdrowych serii `2022-2026` | Przy debiucie brak dyskonta w kursie (`100,13%` vs `100,44%`, `p = 0,2427`) przy wyższym obrocie detalicznym (`29,0` vs `14,0` dni, `p = 0,0025`). Bilans gwaranta wykazywał `+29,73 p.p.` bufora pod progiem `70%`, a spadek poniżej `80%` nastąpił po medianie `317,5` sesji (`maj 2025`, min. `51,80%`). |

### Wykresy i ograniczenia metodologiczne

Wszystkie `6` wykresów publikacyjnych (`300 DPI`) znajdują się w katalogu `assets/figures/` i zostały wpięte w sekcji angielskiej powyżej (`fig0` - `fig5`: cykl rynkowy `2010-2026`, regresje spreadu, mapa `24` emitentów, selekcja zabezpieczeń, udział sesji bez obrotu oraz bufor kowenantów i przecena `Ghelamco Invest`). Główne ograniczenia obecnego etapu to brak korekty formuły kowenantów o indywidualne wyłączenia umowne w zmiennej bufora, `104` serie bez sprawozdań przedemisjowych (`Arche`, `Developres`, `JHM Development`, `J.W. Construction` oraz starsze emisje sprzed `2016` r.), kalendarzowe przypisanie Q4 `2021` (`8` serii) do przedziału `2015-2021` oraz pominięcie `22` serii w `EUR` w regresjach spreadu `PLN`.

### Szybkie uruchomienie (DataGrip + Python)

Po zainstalowaniu pakietów (`pip install -r requirements.txt`) uruchom kolejno:

```bash
python scripts/catalyst_etl.py
python scripts/fetch_financials.py
python scripts/enrich_bond_terms.py
python scripts/merge_dataset.py
python scripts/run_analysis.py
python scripts/generate_figures.py
```

Wygenerowany plik `data/catalyst.db` można podłączyć bezpośrednio w JetBrains DataGrip jako źródło SQLite (tabele `bonds_daily`, `etl_file_log` i widoki `v_corporate_bonds`, `v_distressed_bonds`, `v_market_liquidity_daily`).

</details>
