# GPW Catalyst Bond Market ETL (2009-2026)

Automated, idempotent Python ETL pipeline that scrapes, parses, normalizes, and stores daily session bulletins from the **Warsaw Stock Exchange Catalyst** debt market (`gpwcatalyst.pl`, from launch on `2009-09-30` onward) into a relational **SQLite** database and a compressed **Parquet** analytical dataset.

Built to support fixed-income empirical research on Polish corporate bonds, illiquidity, dirty pricing, and credit distress.

## Architecture & key features

- **TLS fingerprint handling (`curl_cffi`):** `gpwcatalyst.pl` sits behind an F5 BIG-IP firewall that drops standard Python HTTP clients (`urllib`, `requests`, `httpx`). `catalyst_etl.py` uses `curl_cffi` browser TLS impersonation with rate-limit backoff (`240s` cooldown if throttled) and low-concurrency workers.
- **Idempotent ingestion (`etl_file_log`):** Tracks every processed `.xls` and `.xlsx` session file so interrupted runs resume seamlessly and re-runs only download or parse missing sessions.
- **Relational schema & analytical views:** Normalizes heterogeneous legacy `.xls` (`xlrd`) and modern `.xlsx` (`openpyxl`) layouts into `bonds_daily` with 5 indexes (`session_date`, `isin`, `ticker`, `category`, `close_price_pct`) and prebuilt SQL views (`v_corporate_bonds`, `v_distressed_bonds`, `v_market_liquidity_daily`).
- **DuckDB ZSTD Parquet export:** Converts the full SQLite table into `catalyst.parquet` for fast analytical queries in DuckDB, Pandas, Polars, or R.

## Database schema (`bonds_daily`)

| Column | Type | Description |
| :--- | :--- | :--- |
| `session_date` | `TEXT` | Trading date (`YYYY-MM-DD`, composite primary key) |
| `isin` | `TEXT` | Instrument ISIN (composite primary key) |
| `ticker` | `TEXT` | Catalyst series ticker (e.g. `ABE0227`) |
| `category` | `TEXT` | Bond type (corporate, municipal, treasury, covered, cooperative) |
| `market` / `segment` | `TEXT` | Trading venue (`GPW ASO`, `GPW RR`, `BS RR`, `BS ASO`) |
| `trading_system` / `currency` | `TEXT` | Continuous (`C`) or single-price (`J`); `PLN` or `EUR` |
| `nominal_value` | `REAL` | Face value per bond (e.g. `100`, `1,000`, or `10,000`) |
| `coupon_pct` / `accrued_interest` | `REAL` | Current period coupon rate (%) and accrued interest per unit |
| `maturity_date` | `TEXT` | Redemption date (`YYYY-MM-DD`) |
| `close_price_pct` / `ref_price_pct` | `REAL` | Clean closing price and reference price (% of par) |
| `open_price_pct`, `min_price_pct`, `max_price_pct`, `last_price_pct` | `REAL` | Session OHLC clean price series |
| `trades_count`, `volume_units`, `turnover_value_thous` | `INTEGER` / `REAL` | Order-book session activity |
| `block_volume_units`, `block_turnover_thous` | `INTEGER` / `REAL` | Off-book / block trades |

A 50-row sample of aggregated series metadata is included in [`sample_corporate_bonds.csv`](sample_corporate_bonds.csv) (raw Excel downloads, `catalyst.db`, and `catalyst.parquet` are excluded via `.gitignore`).

## Example analytical SQL queries

### 1. Screen deeply discounted / potentially distressed series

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

### 2. Compute dirty price in PLN for active corporate bonds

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
WHERE session_date = '2026-10-23' AND trades_count > 0
ORDER BY turnover_value_thous DESC;
```

### 3. Annual market liquidity & turnover aggregation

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

Requires Python 3.10+. Configure `START_YEAR` / `END_YEAR` and `END_MONTH` at the top of `catalyst_etl.py`, then run:

```bash
pip install -r requirements.txt
python catalyst_etl.py
```

The generated `catalyst.db` opens directly in JetBrains DataGrip or any SQLite client, while `catalyst.parquet` can be queried directly via DuckDB or Python.
