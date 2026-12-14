"""
================================================================================
CATALYST GPW - KOMPLEKSOWY SKRYPT ETL (POBIERANIE I BUDOWA BAZY DANYCH)
================================================================================
Autor: Bartosz Drobisz (Uniwersytet Ekonomiczny we Wroclawiu)
Przeznaczenie: Badania naukowe rynku Catalyst (analiza obligacji korporacyjnych,
               płynności, distressu, kuponów i rentowności).

Wymagane biblioteki:
    pip install curl_cffi xlrd openpyxl duckdb
================================================================================
"""

import os
import re
import sys
import time
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from curl_cffi import requests
import xlrd
import openpyxl

# ==============================================================================
# PARAMETRY KONFIGURACYJNE (ZMIENIAJ WEDŁUG POTRZEB)
# ==============================================================================
# 1. Zakres czasowy:
START_YEAR = 2009          # Początek Catalyst (pierwsza sesja: 30.09.2009)
START_MONTH = 9            # Miesiąc początkowy (9 = wrzesień)
END_YEAR = 2026            # Rok końcowy
END_MONTH = 12             # Miesiąc końcowy (12 = grudzień)

# 2. Ścieżki do plików docelowych (automatycznie zakotwiczone w katalogu skryptu):
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CATALYST_ROOT = os.path.dirname(SCRIPT_DIR)
DB_PATH = os.path.join(CATALYST_ROOT, "data", "catalyst.db")                 # Główny plik bazy SQLite (DataGrip)
RAW_DIR = os.path.join(CATALYST_ROOT, "raw_files")                 # Folder z pobranymi plikami Excela
EXPORT_PARQUET = True                                                                  # Czy wygenerować również plik Parquet
PARQUET_PATH = os.path.join(CATALYST_ROOT, "data", "catalyst.parquet")       # Ścieżka do pliku Parquet

# 3. Ochrona przed banem i limitem serwera F5 BIG-IP:
MAX_DOWNLOAD_WORKERS = 2                # 2 wątki to w 100% bezpieczna prędkość pod radar F5
DELAY_BETWEEN_REQUESTS = 0.35           # Opóźnienie między żądaniami w wątku (sekundy)
REQUEST_TIMEOUT = 25                    # Timeout w sekundach na pojedynczy plik
BATCH_SIZE = 100                        # Po ilu plikach następuje zrzut do bazy SQLite
# ==============================================================================

AJAX_URL = "https://gpwcatalyst.pl/ajaxindex.php?action=BSDailyStatistics&start=list&format=html&ajax2=1&lang=PL"
BASE_URL = "https://gpwcatalyst.pl/"


def init_database(db_path: str) -> sqlite3.Connection:
    """Inicjalizuje schemat relacyjnej bazy SQLite wraz z indeksami i widokami."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("PRAGMA journal_mode = WAL;")
    cur.execute("PRAGMA synchronous = NORMAL;")
    cur.execute("PRAGMA cache_size = 20000;")

    cur.execute("""
    CREATE TABLE IF NOT EXISTS etl_file_log (
        filename TEXT PRIMARY KEY,
        session_date TEXT NOT NULL,
        row_count INTEGER NOT NULL,
        processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS bonds_daily (
        session_date TEXT NOT NULL,
        isin TEXT NOT NULL,
        ticker TEXT,
        category TEXT,
        market TEXT,
        segment TEXT,
        trading_system TEXT,
        currency TEXT DEFAULT 'PLN',
        nominal_value REAL,
        coupon_pct REAL,
        accrued_interest REAL,
        maturity_date TEXT,
        close_price_pct REAL,
        ref_price_pct REAL,
        change_pct_pts REAL,
        open_price_pct REAL,
        min_price_pct REAL,
        max_price_pct REAL,
        last_price_pct REAL,
        trades_count INTEGER DEFAULT 0,
        volume_units INTEGER DEFAULT 0,
        turnover_value_thous REAL DEFAULT 0.0,
        block_volume_units INTEGER DEFAULT 0,
        block_turnover_thous REAL DEFAULT 0.0,
        PRIMARY KEY (session_date, isin)
    );
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_bonds_date ON bonds_daily (session_date);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bonds_isin ON bonds_daily (isin);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bonds_ticker ON bonds_daily (ticker);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bonds_category ON bonds_daily (category);")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_bonds_price ON bonds_daily (close_price_pct);")

    cur.execute("""
    CREATE VIEW IF NOT EXISTS v_corporate_bonds AS
    SELECT 
        session_date,
        ticker,
        isin,
        close_price_pct,
        coupon_pct,
        maturity_date,
        trades_count,
        volume_units,
        turnover_value_thous,
        nominal_value,
        accrued_interest,
        ROUND((close_price_pct / 100.0 * nominal_value) + accrued_interest, 2) AS dirty_price_pln,
        market,
        trading_system,
        currency
    FROM bonds_daily
    WHERE category LIKE '%korporacyj%';
    """)

    cur.execute("""
    CREATE VIEW IF NOT EXISTS v_distressed_bonds AS
    SELECT 
        session_date,
        ticker,
        isin,
        category,
        close_price_pct,
        coupon_pct,
        maturity_date,
        trades_count,
        volume_units,
        turnover_value_thous
    FROM bonds_daily
    WHERE close_price_pct < 85.0 AND category LIKE '%korporacyj%'
    ORDER BY session_date DESC, close_price_pct ASC;
    """)

    cur.execute("""
    CREATE VIEW IF NOT EXISTS v_market_liquidity_daily AS
    SELECT 
        session_date,
        COUNT(*) AS listed_bonds_count,
        SUM(CASE WHEN trades_count > 0 THEN 1 ELSE 0 END) AS traded_bonds_count,
        ROUND(100.0 * SUM(CASE WHEN trades_count > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS liquidity_pct,
        SUM(trades_count) AS total_trades,
        ROUND(SUM(turnover_value_thous), 2) AS total_turnover_kpln
    FROM bonds_daily
    WHERE category LIKE '%korporacyj%'
    GROUP BY session_date
    ORDER BY session_date DESC;
    """)

    conn.commit()
    return conn


def fetch_month_links(year: int, month: int) -> list[str]:
    """Pobiera listę URL-i do raportów dziennych z danego miesiąca z formularza AJAX."""
    payload = {"year": str(year), "month": f"{month:02d}", "day": "0"}
    try:
        r = requests.post(AJAX_URL, data=payload, impersonate="chrome120", timeout=REQUEST_TIMEOUT)
        if r.status_code == 200:
            if "Bot Defence Request Rejected" in r.text:
                print(f"[Ostrzeżenie: limit F5 aktywny przy indeksowaniu {year}-{month:02d}]")
                return []
            raw_links = re.findall(r'href=[\'"]([^\'"]+\.xls[x]?)[\'"]', r.text)
            links = []
            for lnk in raw_links:
                full_url = BASE_URL + lnk if not lnk.startswith("http") else lnk
                links.append(full_url)
            return links
    except Exception as e:
        print(f"Błąd indeksowania {year}-{month:02d}: {e}")
    return []


def download_single_file(url: str, dest_dir: str) -> str:
    """Pobiera pojedynczy plik z weryfikacją czy nie jest to strona blokady F5."""
    fname = os.path.basename(url)
    fpath = os.path.join(dest_dir, fname)
    if os.path.exists(fpath) and os.path.getsize(fpath) > 1024:
        return fpath

    time.sleep(DELAY_BETWEEN_REQUESTS)
    for attempt in range(1, 4):
        try:
            r = requests.get(url, impersonate="chrome120", timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                if len(r.content) < 500 and b"Bot Defence Request Rejected" in r.content:
                    # Wykryto limit prędkości F5
                    return "RATE_LIMITED"
                if len(r.content) > 1024:
                    with open(fpath, "wb") as f:
                        f.write(r.content)
                    return fpath
        except Exception:
            time.sleep(attempt * 1.0)

    return ""


def clean_num(val):
    if val is None or val == "" or val == "---":
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace(" ", "").replace("\xa0", "").replace(",", ".")
    try:
        return float(s)
    except:
        return None


def parse_bond_row(row, category: str, file_date: str):
    isin_idx = None
    for idx, c in enumerate(row):
        if c and isinstance(c, str) and re.match(r'^[A-Z]{2}[A-Z0-9]{10}$', c.strip()):
            isin_idx = idx
            break
    if isin_idx is None:
        return None

    isin = str(row[isin_idx]).strip()
    ticker = str(row[isin_idx + 1]).strip() if len(row) > isin_idx + 1 and row[isin_idx + 1] else None

    maturity = str(row[0]).strip().replace(".", "-") if row[0] else None
    coupon = clean_num(row[1])
    accrued = clean_num(row[2])
    nominal = clean_num(row[3])
    market = str(row[4]).strip() if len(row) > 4 and row[4] else None

    trading_system = str(row[5]).strip() if isin_idx >= 6 and row[5] else None
    segment = str(row[6]).strip() if isin_idx >= 7 and row[6] else None

    currency = "PLN"
    curr_idx = None
    for idx in range(isin_idx + 2, min(len(row), isin_idx + 5)):
        if row[idx] and str(row[idx]).strip() in ["PLN", "EUR", "USD"]:
            currency = str(row[idx]).strip()
            curr_idx = idx
            break

    price_start = (curr_idx + 1) if curr_idx is not None else (isin_idx + 2)
    while price_start < len(row) and (row[price_start] is None or row[price_start] == ''):
        price_start += 1

    close_price = clean_num(row[price_start]) if price_start < len(row) else None
    ref_price = clean_num(row[price_start + 1]) if price_start + 1 < len(row) else None
    change_pct = clean_num(row[price_start + 2]) if price_start + 2 < len(row) else None
    open_price = clean_num(row[price_start + 3]) if price_start + 3 < len(row) else None
    min_price = clean_num(row[price_start + 4]) if price_start + 4 < len(row) else None
    max_price = clean_num(row[price_start + 5]) if price_start + 5 < len(row) else None
    last_price = clean_num(row[price_start + 6]) if price_start + 6 < len(row) else None

    if len(row) >= 23:
        trades = clean_num(row[-5])
        vol = clean_num(row[-4])
        val = clean_num(row[-3])
        b_vol = clean_num(row[-2])
        b_val = clean_num(row[-1])
    else:
        trades = clean_num(row[-3])
        vol = clean_num(row[-2])
        val = clean_num(row[-1])
        b_vol = 0
        b_val = 0

    return (
        file_date, isin, ticker, category, market, segment, trading_system,
        currency, nominal, coupon, accrued, maturity, close_price, ref_price,
        change_pct, open_price, min_price, max_price, last_price,
        int(trades) if trades is not None else 0,
        int(vol) if vol is not None else 0,
        val if val is not None else 0.0,
        int(b_vol) if b_vol is not None else 0,
        b_val if b_val is not None else 0.0
    )


def parse_excel_file(fpath: str) -> tuple[str, list]:
    fname = os.path.basename(fpath)
    m = re.search(r'20\d{6}', fname)
    if not m:
        return "", []
    file_date = f"{m.group()[:4]}-{m.group()[4:6]}-{m.group()[6:]}"

    records = []
    try:
        if fname.endswith(".xlsx"):
            wb = openpyxl.load_workbook(fpath, data_only=True, read_only=True)
            if 'instrumenty' not in wb.sheetnames:
                return file_date, []
            ws = wb['instrumenty']
            cat = "Unknown"
            for r in ws.iter_rows(values_only=True):
                fne = next((c for c in r if c is not None and str(c).strip() != ""), None)
                if fne and any(k in str(fne).lower() for k in ['obligacje korporacyjne', 'obligacje skarbowe', 'obligacje komunalne', 'listy zastawne', 'obligacje sp', 'bankowe papiery']):
                    cat = str(fne).split('/')[0].strip()
                    continue
                parsed = parse_bond_row(r, cat, file_date)
                if parsed:
                    records.append(parsed)
        else:
            wb = xlrd.open_workbook(fpath)
            if 'instrumenty' not in wb.sheet_names():
                return file_date, []
            ws = wb.sheet_by_name('instrumenty')
            cat = "Unknown"
            for rx in range(ws.nrows):
                r = [ws.cell_value(rx, cx) for cx in range(ws.ncols)]
                fne = next((c for c in r if c is not None and str(c).strip() != ""), None)
                if fne and any(k in str(fne).lower() for k in ['obligacje korporacyjne', 'obligacje skarbowe', 'obligacje komunalne', 'listy zastawne', 'obligacje sp', 'bankowe papiery']):
                    cat = str(fne).split('/')[0].strip()
                    continue
                parsed = parse_bond_row(r, cat, file_date)
                if parsed:
                    records.append(parsed)
    except Exception as e:
        print(f"Błąd czytania {fname}: {e}")

    return file_date, records


def run_pipeline():
    sys.stdout.reconfigure(line_buffering=True)
    os.makedirs(RAW_DIR, exist_ok=True)
    t_start = time.time()
    print("=" * 80, flush=True)
    print("CATALYST GPW: ROZPOCZYNAM PROCEDURĘ POBIERANIA I BUDOWY BAZY", flush=True)
    print(f"Katalog roboczy: {SCRIPT_DIR}", flush=True)
    print(f"Baza docelowa:   {DB_PATH}", flush=True)
    print("=" * 80, flush=True)

    conn = init_database(DB_PATH)
    cur = conn.cursor()

    cur.execute("SELECT filename FROM etl_file_log;")
    already_processed = set(r[0] for r in cur.fetchall())

    # Krok 1: Indeksacja
    months = []
    for y in range(START_YEAR, END_YEAR + 1):
        m_start = START_MONTH if y == START_YEAR else 1
        m_end = END_MONTH if y == END_YEAR else 12
        for m in range(m_start, m_end + 1):
            months.append((y, m))

    print(f"\n[Krok 1/4] Indeksowanie sesji giełdowych ({len(months)} miesięcy)...", flush=True)
    all_urls = []
    with ThreadPoolExecutor(max_workers=MAX_DOWNLOAD_WORKERS) as executor:
        futures = [executor.submit(fetch_month_links, y, m) for y, m in months]
        for fut in as_completed(futures):
            res = fut.result()
            if res:
                all_urls.extend(res)

    all_urls = sorted(list(set(all_urls)))
    print(f"Znaleziono {len(all_urls)} dostępnych raportów sesyjnych od {START_YEAR} roku.", flush=True)

    # Krok 2: Pobieranie (z automatycznym dociąganiem i ochroną przed F5)
    print(f"\n[Krok 2/4] Pobieranie brakujących plików (wątki: {MAX_DOWNLOAD_WORKERS}, pacing: {DELAY_BETWEEN_REQUESTS}s)...", flush=True)
    existing_files = set(f for f in os.listdir(RAW_DIR) if os.path.getsize(os.path.join(RAW_DIR, f)) > 1024)
    urls_to_download = [u for u in all_urls if os.path.basename(u) not in existing_files]
    print(f"Plików już na dysku: {len(existing_files)}. Pozostało do pobrania: {len(urls_to_download)}.", flush=True)

    pass_num = 1
    while urls_to_download and pass_num <= 5:
        if pass_num > 1:
            print(f"\n--- Przejście {pass_num}: dociąganie brakujących {len(urls_to_download)} plików ---", flush=True)

        rate_limit_hits = 0
        with ThreadPoolExecutor(max_workers=MAX_DOWNLOAD_WORKERS) as executor:
            futures = {executor.submit(download_single_file, u, RAW_DIR): u for u in urls_to_download}
            done_cnt = 0
            for fut in as_completed(futures):
                done_cnt += 1
                res = fut.result()
                if res == "RATE_LIMITED":
                    rate_limit_hits += 1
                    if rate_limit_hits == 1:
                        print("\n[Wykryto limit prędkości F5 Bot Defence - wstrzymuję pobieranie na 240s...]", flush=True)
                        time.sleep(240)
                if done_cnt % 200 == 0 or done_cnt == len(urls_to_download):
                    print(f" -> Postęp: {done_cnt}/{len(urls_to_download)}...", flush=True)

        existing_files = set(f for f in os.listdir(RAW_DIR) if os.path.getsize(os.path.join(RAW_DIR, f)) > 1024)
        urls_to_download = [u for u in all_urls if os.path.basename(u) not in existing_files]
        pass_num += 1

    # Krok 3: Parsowanie
    raw_files = sorted([f for f in os.listdir(RAW_DIR) if f.endswith(('.xls', '.xlsx')) and os.path.getsize(os.path.join(RAW_DIR, f)) > 1024])
    files_to_parse = [f for f in raw_files if f not in already_processed]
    print(f"\n[Krok 3/4] Parsowanie plików Excela do bazy SQLite...", flush=True)
    print(f"Plików do sparsowania w tej sesji: {len(files_to_parse)} (wcześniej przetworzonych: {len(already_processed)})", flush=True)

    total_inserted = 0
    batch_records = []
    batch_log = []

    for i, fname in enumerate(files_to_parse, 1):
        fpath = os.path.join(RAW_DIR, fname)
        file_date, records = parse_excel_file(fpath)
        if records:
            batch_records.extend(records)
            batch_log.append((fname, file_date, len(records)))
            total_inserted += len(records)

        if len(batch_log) >= BATCH_SIZE or i == len(files_to_parse):
            if batch_records:
                cur.executemany("INSERT OR REPLACE INTO bonds_daily VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?);", batch_records)
                cur.executemany("INSERT OR REPLACE INTO etl_file_log (filename, session_date, row_count) VALUES (?,?,?);", batch_log)
                conn.commit()
                batch_records.clear()
                batch_log.clear()
            if i % 200 == 0 or i == len(files_to_parse):
                print(f" -> Sparsowano {i}/{len(files_to_parse)} plików... Wstawiono łącznie {total_inserted:,} wierszy.", flush=True)

    cur.execute("SELECT COUNT(*), COUNT(DISTINCT isin), MIN(session_date), MAX(session_date) FROM bonds_daily;")
    total_db_rows, unique_isins, min_dt, max_dt = cur.fetchone()
    print("\n" + "=" * 80, flush=True)
    print("STAN BAZY PO ZAKOŃCZENIU:", flush=True)
    print(f"  * Łączna liczba wierszy (bonds_daily): {total_db_rows:,}", flush=True)
    print(f"  * Liczba unikalnych serii obligacji (ISIN): {unique_isins:,}", flush=True)
    print(f"  * Zakres dat w bazie: {min_dt} do {max_dt}", flush=True)
    print("=" * 80, flush=True)

    if EXPORT_PARQUET:
        print(f"\n[Krok 4/4] Eksport do skompresowanego pliku Parquet ({PARQUET_PATH})...", flush=True)
        try:
            import duckdb
            dconn = duckdb.connect()
            dconn.execute(f"ATTACH '{DB_PATH}' AS sqlite_db (TYPE SQLITE);")
            dconn.execute(f"COPY sqlite_db.bonds_daily TO '{PARQUET_PATH}' (FORMAT PARQUET, COMPRESSION ZSTD);")
            pq_size_mb = os.path.getsize(PARQUET_PATH) / (1024 * 1024)
            print(f"Wygenerowano plik Parquet: {PARQUET_PATH} (rozmiar: {pq_size_mb:.2f} MB).", flush=True)
        except Exception as e:
            print(f"Pominięto eksport do Parquet: {e}", flush=True)

    conn.close()
    elapsed = time.time() - t_start
    print(f"\nCałość wykonana pomyślnie w czasie: {elapsed / 60:.2f} minut.", flush=True)


if __name__ == "__main__":
    run_pipeline()
