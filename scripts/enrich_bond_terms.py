"""Buduje kompletny panel deweloperow Catalyst (439 serii): finanse GPW + pelne wskazniki, makro NBP/FRED, Obligacje.pl i skan PDF kowenantow."""

from __future__ import annotations

import io
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from bs4 import BeautifulSoup
from curl_cffi import requests
import numpy as np
import pandas as pd
import pypdf

CATALYST_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = CATALYST_ROOT / "data"
RAW_SRC_DIR = CATALYST_ROOT / "raw_files"
CATALYST_PARQUET = DB_DIR / "catalyst.parquet"
DEV_PARQUET = DB_DIR / "deweloperzy_baza.parquet"
OUT_EXCEL = DB_DIR / "deweloperzy_pelne_dane.xlsx"
OUT_PARQUET = DB_DIR / "deweloperzy_baza.parquet"
PDF_DIR = RAW_SRC_DIR / "pdf_issues"

# Pelna lista 27 deweloperow (17 z pelnymi sprawozdaniami kwartalnymi BiznesRadar + 10 niegieldowych/wycofanych)
ALL_DEV_CODES: dict[str, tuple[str, bool]] = {
    "ECH": ("Echo Investment", True),
    "DVL": ("Develia", True),
    "LCC": ("Develia", True),
    "ARH": ("Archicom", True),
    "ROB": ("Robyg", True),
    "MVP": ("Marvipol Development", True),
    "ATL": ("Atal", True),
    "CAV": ("Cavatina Holding", True),
    "BBI": ("BBI Development", True),
    "BBD": ("BBI Development", True),
    "DEK": ("Dekpol", True),
    "DKP": ("Dekpol", True),
    "MUR": ("Murapol", True),
    "DOM": ("Dom Development", True),
    "LKD": ("Lokum Deweloper", True),
    "GTC": ("GTC", True),
    "MLP": ("MLP Group", True),
    "PHN": ("PHN", True),
    "INP": ("Inpro", True),
    "WIK": ("Wikana", True),
    # Niegieldowe / wycofane bez kart BiznesRadar (gotowe pod e-KRS lub IR)
    "GHE": ("Ghelamco Invest", False),
    "GHI": ("Ghelamco Invest", False),
    "GHJ": ("Ghelamco Invest", False),
    "GHC": ("Ghelamco Invest", False),
    "VID": ("Victoria Dom", False),
    "VI": ("Victoria Dom", False),
    "RON": ("Ronson Development", False),
    "PND": ("Polnord", False),
    "VTG": ("Vantage Development", False),
    "VAN": ("Vantage Development", False),
    "I2D": ("i2 Development", False),
    "WSD": ("White Stone Development", False),
    "JWC": ("J.W. Construction", False),
    "JHM": ("JHM Development", False),
    "HMH": ("HM Inwest", False),
    "SIR": ("7R", False),
    "ACH": ("Arche", False),
    "DVR": ("Developres", False),
}

NAME_TO_COMPANY: dict[str, str] = {
    "echo investment": "Echo Investment",
    "develia": "Develia",
    "lc corp": "Develia",
    "archicom": "Archicom",
    "robyg": "Robyg",
    "marvipol": "Marvipol Development",
    "atal": "Atal",
    "cavatina": "Cavatina Holding",
    "bbi dev": "BBI Development",
    "dekpol": "Dekpol",
    "murapol": "Murapol",
    "dom dev": "Dom Development",
    "lokum": "Lokum Deweloper",
    "gtc": "GTC",
    "mlp": "MLP Group",
    "polski holding nieruch": "PHN",
    "phn": "PHN",
    "inpro": "Inpro",
    "wikana": "Wikana",
    "ghelamco": "Ghelamco Invest",
    "victoria dom": "Victoria Dom",
    "ronson": "Ronson Development",
    "polnord": "Polnord",
    "vantage": "Vantage Development",
    "i2 dev": "i2 Development",
    "white stone": "White Stone Development",
    "j.w. construction": "J.W. Construction",
    "jw construction": "J.W. Construction",
    "jhm": "JHM Development",
    "hm inwest": "HM Inwest",
    "7r ": "7R",
    "7r s.a": "7R",
}

DEV_KEYWORDS = list(NAME_TO_COMPANY.keys()) + ["arche", "budlex", "cordia"]


def _parse_period_key(okres: str) -> tuple[int, int, str]:
    m_q = re.match(r"(\d{4})/Q([1-4])", str(okres))
    if m_q:
        return int(m_q.group(1)), int(m_q.group(2)), "Q"
    m_y = re.match(r"(\d{4})\b", str(okres))
    if m_y:
        return int(m_y.group(1)), 4, "Y"
    return 0, 0, "UNK"


def _num_series(df: pd.DataFrame, col: str, fill_zero: bool = False) -> pd.Series:
    if col not in df.columns:
        return pd.Series(0.0 if fill_zero else np.nan, index=df.index)
    s = pd.to_numeric(df[col], errors="coerce")
    return s.fillna(0.0) if fill_zero else s


def rebuild_full_financial_panel(bilans_all: pd.DataFrame, rzis_cf_all: pd.DataFrame) -> pd.DataFrame:
    """Buduje kompletny panel wskaznikow (dlug, rentownosc, plynnosc, CF, dynamika r/r) z surowych tabel."""
    flow_cols = [c for c in rzis_cf_all.columns if c not in ("spolka", "slug_biznesradar", "jednostka", "okres_surowy", "Data publikacji")]
    merged = bilans_all.merge(
        rzis_cf_all[["spolka", "okres_surowy"] + flow_cols],
        on=["spolka", "okres_surowy"],
        how="left",
    )

    keys = merged["okres_surowy"].apply(_parse_period_key)
    merged["rok"] = [k[0] for k in keys]
    merged["kwartal"] = [k[1] for k in keys]
    merged["typ_okresu"] = [k[2] for k in keys]
    merged = merged[merged["typ_okresu"].isin(["Q", "Y"])].sort_values(["spolka", "rok", "kwartal"]).reset_index(drop=True)

    panel_parts = []
    for _, grp in merged.groupby("spolka", sort=False):
        g = grp.copy().reset_index(drop=True)
        is_q = g["typ_okresu"] == "Q"

        pub_raw = pd.to_datetime(g.get("Data publikacji"), errors="coerce")
        q_end = pd.to_datetime(
            g["rok"].astype(str) + "-" + (g["kwartal"] * 3).astype(str).str.zfill(2) + "-01",
            errors="coerce",
        ) + pd.offsets.MonthEnd(0)
        g["data_publikacji_efektywna"] = pub_raw.fillna(q_end + pd.Timedelta(days=60))
        g["zrodlo_daty_pub"] = np.where(pub_raw.notna(), "BiznesRadar", "Szacunek_koniec_Q+60d")

        g["aktywa_razem"] = _num_series(g, "Aktywa razem")
        g["aktywa_obrotowe"] = _num_series(g, "Aktywa obrotowe")
        g["zapasy"] = _num_series(g, "Zapasy")
        kw_dom = _num_series(g, "Kapitał własny akcjonariuszy jednostki dominującej", fill_zero=True)
        udz_n = _num_series(g, "Udziały niekontrolujące", fill_zero=True)
        g["kapital_wlasny_razem"] = np.where(
            _num_series(g, "Kapitał własny akcjonariuszy jednostki dominującej").notna(),
            kw_dom + udz_n,
            np.nan,
        )
        g["gotowka"] = _num_series(g, "Środki pieniężne i inne aktywa pieniężne", fill_zero=True)
        g["kredyty_lt"] = _num_series(g, "[LT] Kredyty i pożyczki", fill_zero=True)
        g["obligacje_lt"] = _num_series(g, "[LT] Z tytułu emisji dłużnych papierów wartościowych", fill_zero=True)
        g["leasing_lt"] = _num_series(g, "[LT] Zobowiązania z tytułu leasingu finansowego", fill_zero=True)
        g["kredyty_st"] = _num_series(g, "[ST] Kredyty i pożyczki", fill_zero=True)
        g["obligacje_st"] = _num_series(g, "[ST] Z tytułu emisji dłużnych papierów wartościowych", fill_zero=True)
        g["leasing_st"] = _num_series(g, "[ST] Zobowiązania z tytułu leasingu finansowego", fill_zero=True)
        g["zobowiazania_lt"] = _num_series(g, "Zobowiązania długoterminowe", fill_zero=True)
        g["zobowiazania_st"] = _num_series(g, "Zobowiązania krótkoterminowe", fill_zero=True)
        g["zobowiazania_ogolem"] = g["zobowiazania_lt"] + g["zobowiazania_st"]

        g["dlug_fin_brutto_bez_leas"] = g["kredyty_lt"] + g["obligacje_lt"] + g["kredyty_st"] + g["obligacje_st"]
        g["dlug_fin_brutto_z_leas"] = g["dlug_fin_brutto_bez_leas"] + g["leasing_lt"] + g["leasing_st"]
        g["dlug_netto_bez_leas"] = g["dlug_fin_brutto_bez_leas"] - g["gotowka"]
        g["dlug_netto_z_leas"] = g["dlug_fin_brutto_z_leas"] - g["gotowka"]
        g["obligacje_razem"] = g["obligacje_lt"] + g["obligacje_st"]

        for src_col, out_col in [
            ("Przychody ze sprzedaży", "przychody_ltm"),
            ("Zysk operacyjny (EBIT)", "ebit_ltm"),
            ("Koszty finansowe", "koszty_fin_ltm"),
            ("Zysk netto", "zysk_netto_ltm"),
            ("Amortyzacja", "amortyzacja_ltm"),
            ("Przepływy pieniężne z działalności operacyjnej", "cfo_ltm"),
        ]:
            s = _num_series(g, src_col, fill_zero=False)
            g[out_col] = s.rolling(4, min_periods=4).sum() if is_q.all() else s

        g["ebitda_ltm"] = g["ebit_ltm"] + g["amortyzacja_ltm"].fillna(0.0)
        g["dynamika_przychodow_yoy_pct"] = np.where(
            g["przychody_ltm"].shift(4) > 0,
            (g["przychody_ltm"] / g["przychody_ltm"].shift(4) - 1.0) * 100.0,
            np.nan,
        )

        # Wskazniki zadluzenia, pokrycia, plynnosci i rentownosci
        g["nd_bez_leas_do_ebitda"] = np.where(g["ebitda_ltm"] > 0, g["dlug_netto_bez_leas"] / g["ebitda_ltm"], np.nan)
        g["nd_z_leas_do_ebitda"] = np.where(g["ebitda_ltm"] > 0, g["dlug_netto_z_leas"] / g["ebitda_ltm"], np.nan)
        g["nd_z_leas_do_kw"] = np.where(g["kapital_wlasny_razem"] > 0, g["dlug_netto_z_leas"] / g["kapital_wlasny_razem"], np.nan)
        g["zadluzenie_ogolne_pct"] = np.where(g["aktywa_razem"] > 0, (g["zobowiazania_ogolem"] / g["aktywa_razem"]) * 100.0, np.nan)
        g["udzial_obligacji_w_dlugu_pct"] = np.where(g["dlug_fin_brutto_z_leas"] > 0, (g["obligacje_razem"] / g["dlug_fin_brutto_z_leas"]) * 100.0, np.nan)
        g["udzial_dlugu_st_pct"] = np.where(
            g["dlug_fin_brutto_z_leas"] > 0,
            ((g["kredyty_st"] + g["obligacje_st"] + g["leasing_st"]) / g["dlug_fin_brutto_z_leas"]) * 100.0,
            np.nan,
        )
        g["pokrycie_odsetek_ebitda"] = np.where(g["koszty_fin_ltm"] > 0, g["ebitda_ltm"] / g["koszty_fin_ltm"], np.nan)
        g["cfo_do_dlugu_brutto_pct"] = np.where(g["dlug_fin_brutto_z_leas"] > 0, (g["cfo_ltm"] / g["dlug_fin_brutto_z_leas"]) * 100.0, np.nan)

        g["plynnosc_biezaca"] = np.where(g["zobowiazania_st"] > 0, g["aktywa_obrotowe"] / g["zobowiazania_st"], np.nan)
        g["plynnosc_gotowkowa"] = np.where(g["zobowiazania_st"] > 0, g["gotowka"] / g["zobowiazania_st"], np.nan)
        g["roe_ltm_pct"] = np.where(g["kapital_wlasny_razem"] > 0, (g["zysk_netto_ltm"] / g["kapital_wlasny_razem"]) * 100.0, np.nan)
        g["roa_ltm_pct"] = np.where(g["aktywa_razem"] > 0, (g["zysk_netto_ltm"] / g["aktywa_razem"]) * 100.0, np.nan)
        g["marza_ebit_ltm_pct"] = np.where(g["przychody_ltm"] > 0, (g["ebit_ltm"] / g["przychody_ltm"]) * 100.0, np.nan)
        g["marza_netto_ltm_pct"] = np.where(g["przychody_ltm"] > 0, (g["zysk_netto_ltm"] / g["przychody_ltm"]) * 100.0, np.nan)

        keep_cols = [
            "spolka", "jednostka", "okres_surowy", "rok", "kwartal", "typ_okresu", "data_publikacji_efektywna", "zrodlo_daty_pub",
            "aktywa_razem", "aktywa_obrotowe", "zapasy", "kapital_wlasny_razem", "gotowka", "kredyty_lt", "obligacje_lt",
            "leasing_lt", "kredyty_st", "obligacje_st", "leasing_st", "zobowiazania_st", "dlug_fin_brutto_bez_leas",
            "dlug_fin_brutto_z_leas", "dlug_netto_bez_leas", "dlug_netto_z_leas", "obligacje_razem", "przychody_ltm",
            "dynamika_przychodow_yoy_pct", "ebit_ltm", "amortyzacja_ltm", "ebitda_ltm", "koszty_fin_ltm", "zysk_netto_ltm",
            "cfo_ltm", "nd_bez_leas_do_ebitda", "nd_z_leas_do_ebitda", "nd_z_leas_do_kw", "zadluzenie_ogolne_pct",
            "udzial_obligacji_w_dlugu_pct", "udzial_dlugu_st_pct", "pokrycie_odsetek_ebitda", "cfo_do_dlugu_brutto_pct",
            "plynnosc_biezaca", "plynnosc_gotowkowa", "roe_ltm_pct", "roa_ltm_pct", "marza_ebit_ltm_pct", "marza_netto_ltm_pct",
        ]
        panel_parts.append(g[keep_cols])

    return pd.concat(panel_parts, ignore_index=True)


def extract_all_developer_debuts() -> pd.DataFrame:
    """Wyciaga wszystkie serie deweloperow (439 serii) z bazy Catalyst do 2026-12-14."""
    df = pd.read_parquet(CATALYST_PARQUET)
    corp = df[df["category"] == "Obligacje korporacyjne"].copy()
    corp["kod_emitenta"] = corp["ticker"].fillna("").str.rstrip("0123456789")
    corp = corp[corp["kod_emitenta"].isin(ALL_DEV_CODES.keys())].sort_values(["isin", "session_date"]).copy()
    corp["spolka"] = corp["kod_emitenta"].map(lambda c: ALL_DEV_CODES[c][0])
    corp["ma_biznesradar"] = corp["kod_emitenta"].map(lambda c: ALL_DEV_CODES[c][1])
    corp["sess_idx"] = corp.groupby("isin").cumcount() + 1

    deb = corp[corp["sess_idx"] == 1][
        ["spolka", "ma_biznesradar", "kod_emitenta", "ticker", "isin", "session_date", "market", "currency", "nominal_value", "coupon_pct", "maturity_date"]
    ].rename(columns={"session_date": "debiut_catalyst", "coupon_pct": "kupon_debiut", "market": "rynek_debiut"})
    deb["rok_debiutu"] = deb["debiut_catalyst"].str[:4].astype(int)
    deb["lata_do_wykupu"] = ((pd.to_datetime(deb["maturity_date"], errors="coerce") - pd.to_datetime(deb["debiut_catalyst"])).dt.days / 365.25).round(2)

    life = corp.groupby("isin").agg(
        ostatnia_sesja=("session_date", "max"),
        liczba_sesji=("session_date", "count"),
        liczba_kuponow=("coupon_pct", "nunique"),
        min_kurs_calosc=("close_price_pct", "min"),
        obrot_calosc_tys=("turnover_value_thous", "sum"),
        pakiet_calosc_tys=("block_turnover_thous", "sum"),
    ).reset_index()
    life["typ_oprocentowania"] = np.where(life["liczba_kuponow"] > 1, "Zmienne", "Stale")
    life["distress_ponizej_80"] = life["min_kurs_calosc"] < 80.0

    def _window_stats(n_days: int) -> pd.DataFrame:
        sub = corp[corp["sess_idx"] <= n_days]
        g_all = sub.groupby("isin").agg(
            dni_tr=("trades_count", lambda s: (s > 0).sum()),
            l_tr=("trades_count", "sum"),
            obr=("turnover_value_thous", "sum"),
        )
        g_act = sub[sub["trades_count"] > 0].groupby("isin").agg(
            sr_kurs=("close_price_pct", "mean"),
            pierwszy_kurs=("close_price_pct", "first"),
        )
        out = g_all.join(g_act)
        out.columns = [f"{c}_{n_days}d" for c in out.columns]
        return out.reset_index()

    res = deb.merge(life, on="isin", how="left")
    for w in (5, 20, 30, 60):
        res = res.merge(_window_stats(w), on="isin", how="left")
    res["odchylenie_od_100_30d"] = (res["sr_kurs_30d"] - 100.0).round(3)
    return res.sort_values(["spolka", "debiut_catalyst", "ticker"]).reset_index(drop=True)


def fetch_nbp_policy_rates() -> pd.DataFrame:
    r = requests.get("https://static.nbp.pl/dane/stopy/stopy_procentowe_archiwum.xml", impersonate="chrome120", timeout=20)
    root = ET.fromstring(r.content)
    records = []
    for poz in root.findall(".//pozycje"):
        dt = poz.attrib.get("obowiazuje_od")
        for item in poz:
            if item.attrib.get("id") == "ref":
                records.append({"data": pd.to_datetime(dt), "nbp_ref_pct": float(item.attrib["oprocentowanie"].replace(",", "."))})
                break
    return pd.DataFrame(records).sort_values("data").reset_index(drop=True)


def fetch_fred_csv(series_id: str, col_name: str) -> pd.DataFrame:
    r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}", impersonate="chrome120", timeout=20)
    df = pd.read_csv(io.StringIO(r.text))
    df = df.rename(columns={df.columns[0]: "data", df.columns[1]: col_name})
    df["data"] = pd.to_datetime(df["data"])
    df[col_name] = pd.to_numeric(df[col_name], errors="coerce")
    return df.dropna(subset=[col_name]).sort_values("data").reset_index(drop=True)


def build_macro_panel() -> dict[str, pd.DataFrame]:
    nbp = fetch_nbp_policy_rates()
    wibor3m = fetch_fred_csv("IR3TIB01PLM156N", "wibor_3m_pct")
    pl10y = fetch_fred_csv("IRLTLT01PLM156N", "pl_10y_pct")
    hicp = fetch_fred_csv("CP0000PLM086NEST", "hicp_idx")
    hicp["inflacja_hicp_yoy_pct"] = (hicp["hicp_idx"] / hicp["hicp_idx"].shift(12) - 1.0) * 100.0
    hpi = fetch_fred_csv("QPLR628BIS", "pl_hpi_real_idx")
    hpi["hpi_real_yoy_pct"] = (hpi["pl_hpi_real_idx"] / hpi["pl_hpi_real_idx"].shift(4) - 1.0) * 100.0
    return {"nbp": nbp, "wibor3m": wibor3m, "pl10y": pl10y, "hicp": hicp, "hpi": hpi}


def fetch_obligacje_pl_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    r_narz = requests.get("https://obligacje.pl/pl/narzedzia", impersonate="chrome120", timeout=20)
    t_narz = pd.read_html(io.StringIO(r_narz.text), flavor="lxml")[0]
    t_narz.columns = [
        "emitent_narz", "ticker", "wykup_narz", "rodzaj_oprocentowania",
        "marza_kontrakt_pp", "aktualny_kupon_narz", "rentownosc_narz"
    ]
    t_narz["ticker"] = t_narz["ticker"].astype(str).str.strip()
    t_narz["marza_kontrakt_pp"] = pd.to_numeric(t_narz["marza_kontrakt_pp"], errors="coerce")

    r_em = requests.get("https://obligacje.pl/pl/emisje/obligacje", impersonate="chrome120", timeout=25)
    soup = BeautifulSoup(r_em.text, "lxml")
    em_rows = []
    for tbl7 in soup.select("table.table-7"):
        box = tbl7.find_parent("div")
        iss = box.select_one('a[href^="/pl/emitent/"]') if box else None
        iss_name = iss.get_text(strip=True) if iss else ""
        tbl8 = box.select_one("table.table-8") if box else None
        doc = box.select_one('a[href^="/pl/d/"]') if box else None
        ths = [th.get_text(" ", strip=True) for th in tbl7.select("tr th")]
        tds = [td.get_text(" ", strip=True) for td in tbl7.select("tr td")]
        if len(tds) < 6 or "Seria" not in ths:
            continue
        row = dict(zip(ths, tds[:len(ths)]))
        comp = next((v for k, v in NAME_TO_COMPANY.items() if k in iss_name.lower()), None)
        if not (comp or any(k in iss_name.lower() for k in DEV_KEYWORDS)):
            continue
        wart_str = row.get("Wartość emisji", "")
        wart_pln = np.nan
        m_val = re.search(r"([\d\s]+)\s*(PLN|EUR)", wart_str)
        if m_val:
            wart_pln = float(m_val.group(1).replace(" ", "").replace("\xa0", "")) / 1e6
        em_rows.append({
            "spolka_baza": comp or "",
            "emitent_obligacje_pl": iss_name,
            "seria_obl": row.get("Seria", ""),
            "oprocentowanie_obl": row.get("Oprocentowanie", ""),
            "wyplata_odsetek": row.get("Wypłata odsetek", ""),
            "zabezpieczenie_obl": row.get("Zabezpieczenie", ""),
            "wykup_obl": row.get("Termin wykupu obligacji", ""),
            "wartosc_emisji_tekst": wart_str,
            "wartosc_emisji_mln": wart_pln,
            "doc_url": ("https://obligacje.pl" + doc.get("href")) if doc else "",
            "info_dodatkowe": tbl8.get_text(" | ", strip=True) if tbl8 else "",
        })
    return t_narz, pd.DataFrame(em_rows)


def _deep_scan_covenants(pdf_bytes: bytes) -> tuple[str, int, str, str]:
    """Przeszukuje wszystkie strony lokalnego PDF pod katem kowenantow i progow wskaznikowych."""
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    except Exception as exc:
        return f"BLAD:{type(exc).__name__}", 0, "", ""

    n_pages = len(reader.pages)
    kw_snippets: list[str] = []
    ratio_thresh: list[str] = []
    total_chars = 0

    kw_re = re.compile(
        r"(?:wskaźnik\w*\s+(?:zadłużenia|finansow\w*|dźwigni|pokrycia)|"
        r"dług\w*\s+netto\s*/\s*(?:ebitda|kapitał)|"
        r"zadłużen\w+\s+netto|przypad(?:ek|ki)\s+naruszenia|"
        r"podstaw(?:a|y)\s+wcześniejszego\s+wykupu|zabezpieczeni\w+\s+obligacji|"
        r"hipotek\w*|poręczeni\w*)",
        re.I,
    )
    ratio_re = re.compile(
        r"(?:wskaźnik\w*\s+(?:zadłużenia|dźwigni|pokrycia)|dług\w*\s+netto|zadłużen\w+\s+netto|kapitał\w*\s+własny\w*)"
        r"[^\.]{0,110}?(?:\d+[\.,]\d+\s*x?|\d+\s*%|\d+\s*mln)",
        re.I,
    )

    for p_idx, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        total_chars += len(raw)
        clean = re.sub(r"[\x00-\x1f\x7f]+", " ", raw)
        clean = re.sub(r"\s+", " ", clean)
        for m in ratio_re.finditer(clean):
            s_hit = f"[s.{p_idx}] {clean[max(0, m.start()-15):min(len(clean), m.end()+40)].strip()}"
            if s_hit not in ratio_thresh and len(ratio_thresh) < 4:
                ratio_thresh.append(s_hit)
        for m in kw_re.finditer(clean):
            s_hit = f"[s.{p_idx}] {clean[max(0, m.start()-25):min(len(clean), m.end()+120)].strip()}"
            if s_hit not in kw_snippets and len(kw_snippets) < 4:
                kw_snippets.append(s_hit)

    if total_chars < 200:
        return "SKAN_DO_OCR", n_pages, "", ""
    if ratio_thresh:
        return "OK_PROGI", n_pages, " || ".join(ratio_thresh)[:1100], " || ".join(kw_snippets)[:1100]
    if kw_snippets:
        return "OK_TEKST", n_pages, "", " || ".join(kw_snippets)[:1100]
    return "BRAK_SLÓW_KLUCZ", n_pages, "", ""


def scan_cached_pdfs(em_dev: pd.DataFrame) -> pd.DataFrame:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    doc_urls = sorted(set(u for u in em_dev["doc_url"] if u))
    pdf_cache: dict[str, tuple[str, int, str, str]] = {}

    for url in doc_urls:
        h = url.rstrip("/").split("/")[-1]
        fpath = PDF_DIR / f"{h}.pdf"
        if fpath.exists() and fpath.stat().st_size > 1000:
            pdf_bytes = fpath.read_bytes()
        else:
            time.sleep(0.15)
            resp = requests.get(url, impersonate="chrome120", timeout=20)
            if resp.status_code == 200 and resp.content.startswith(b"%PDF"):
                fpath.write_bytes(resp.content)
                pdf_bytes = resp.content
            else:
                pdf_cache[url] = (f"HTTP_{resp.status_code}", 0, "", "")
                continue
        pdf_cache[url] = _deep_scan_covenants(pdf_bytes)

    res = em_dev.copy()
    res["pdf_status"] = res["doc_url"].map(lambda u: pdf_cache.get(u, ("BRAK_URL", 0, "", ""))[0])
    res["pdf_strony"] = res["doc_url"].map(lambda u: pdf_cache.get(u, ("BRAK_URL", 0, "", ""))[1])
    res["kowenanty_progi_pdf"] = res["doc_url"].map(lambda u: pdf_cache.get(u, ("BRAK_URL", 0, "", ""))[2])
    res["kowenanty_wyciag_pdf"] = res["doc_url"].map(lambda u: pdf_cache.get(u, ("BRAK_URL", 0, "", ""))[3])
    return res


def attach_financials(debuts: pd.DataFrame, fin_panel: pd.DataFrame) -> pd.DataFrame:
    d = debuts.copy()
    d["deb_dt"] = pd.to_datetime(d["debiut_catalyst"])
    f = fin_panel.copy().sort_values(["spolka", "data_publikacji_efektywna"])

    fin_cols = [
        "okres_surowy", "data_publikacji_efektywna", "zrodlo_daty_pub", "aktywa_razem",
        "kapital_wlasny_razem", "gotowka", "dlug_fin_brutto_bez_leas", "dlug_fin_brutto_z_leas",
        "dlug_netto_bez_leas", "dlug_netto_z_leas", "przychody_ltm", "dynamika_przychodow_yoy_pct",
        "ebit_ltm", "ebitda_ltm", "koszty_fin_ltm", "zysk_netto_ltm", "cfo_ltm",
        "nd_bez_leas_do_ebitda", "nd_z_leas_do_ebitda", "nd_z_leas_do_kw", "zadluzenie_ogolne_pct",
        "udzial_obligacji_w_dlugu_pct", "udzial_dlugu_st_pct", "pokrycie_odsetek_ebitda",
        "cfo_do_dlugu_brutto_pct", "plynnosc_biezaca", "plynnosc_gotowkowa", "roe_ltm_pct",
        "roa_ltm_pct", "marza_ebit_ltm_pct", "marza_netto_ltm_pct",
    ]
    matched_rows = []
    for _, row in d.iterrows():
        base_dict = row.to_dict()
        cand = f[(f["spolka"] == row["spolka"]) & (f["data_publikacji_efektywna"] < row["deb_dt"])]
        if not cand.empty:
            best = cand.iloc[-1]
            for col in fin_cols:
                base_dict[f"fin_{col}"] = best[col]
        matched_rows.append(base_dict)

    out = pd.DataFrame(matched_rows).drop(columns=["deb_dt"])
    out["zrodlo_finansow"] = np.where(
        out["fin_okres_surowy"].notna(),
        "BiznesRadar_Q",
        np.where(out["ma_biznesradar"], "Brak_przed_IPO_BiznesRadar", "Niegieldowa_do_eKRS"),
    )
    return out


def classify_rate_regime(dt_series: pd.Series) -> pd.Series:
    yr = dt_series.dt.year
    return pd.Series(
        np.select(
            [yr <= 2014, dt_series < "2021-10-01", dt_series < "2024-01-01"],
            ["2009-2014", "2015-2021 (niskie stopy)", "2021-2023 (cykl podwyzek)"],
            default="2024-2026 (szczyt i obnizki)",
        ),
        index=dt_series.index,
    )


def enrich_macro_and_obligacje(d: pd.DataFrame, macro: dict[str, pd.DataFrame], narz: pd.DataFrame, em_scanned: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["deb_dt"] = pd.to_datetime(d["debiut_catalyst"])
    d["rezim_stop"] = classify_rate_regime(d["deb_dt"])
    d = d.sort_values("deb_dt")

    d = pd.merge_asof(d, macro["nbp"], left_on="deb_dt", right_on="data", direction="backward").drop(columns=["data"])
    d = pd.merge_asof(d, macro["wibor3m"], left_on="deb_dt", right_on="data", direction="backward").drop(columns=["data"])
    d = pd.merge_asof(d, macro["pl10y"], left_on="deb_dt", right_on="data", direction="backward").drop(columns=["data"])
    d = pd.merge_asof(d, macro["hicp"][["data", "inflacja_hicp_yoy_pct"]].dropna(), left_on="deb_dt", right_on="data", direction="backward").drop(columns=["data"])
    d = pd.merge_asof(d, macro["hpi"][["data", "pl_hpi_real_idx", "hpi_real_yoy_pct"]].dropna(), left_on="deb_dt", right_on="data", direction="backward").drop(columns=["data"])

    is_pln = d["currency"] == "PLN"
    has_cpn = d["kupon_debiut"] > 0
    d["spread_vs_nbp_pp"] = np.where(is_pln & has_cpn, (d["kupon_debiut"] - d["nbp_ref_pct"]).round(3), np.nan)
    d["spread_vs_wibor3m_szac_pp"] = np.where(is_pln & has_cpn, (d["kupon_debiut"] - d["wibor_3m_pct"]).round(3), np.nan)

    narz_clean = narz[["ticker", "rodzaj_oprocentowania", "marza_kontrakt_pp"]].drop_duplicates(subset=["ticker"])
    d = d.merge(narz_clean, on="ticker", how="left")

    em_matchable = em_scanned[em_scanned["spolka_baza"] != ""].copy()
    em_matchable["mat_dt_obl"] = pd.to_datetime(em_matchable["wykup_obl"], errors="coerce")
    d["mat_dt"] = pd.to_datetime(d["maturity_date"], errors="coerce")

    cand = d[["isin", "spolka", "mat_dt"]].merge(
        em_matchable[[
            "spolka_baza", "mat_dt_obl", "seria_obl", "oprocentowanie_obl", "wyplata_odsetek",
            "zabezpieczenie_obl", "wartosc_emisji_mln", "wartosc_emisji_tekst", "doc_url",
            "pdf_status", "kowenanty_progi_pdf", "kowenanty_wyciag_pdf", "info_dodatkowe",
        ]],
        left_on="spolka",
        right_on="spolka_baza",
        how="inner",
    )
    cand["dt_diff"] = (cand["mat_dt"] - cand["mat_dt_obl"]).abs().dt.days
    cand = cand[cand["dt_diff"] <= 5].sort_values("dt_diff").drop_duplicates(subset=["isin"])
    cand = cand.drop(columns=["spolka", "spolka_baza", "mat_dt", "mat_dt_obl", "dt_diff"])

    d = d.merge(cand, on="isin", how="left").drop(columns=["deb_dt", "mat_dt"])

    def _parse_margin(row) -> float:
        if pd.notna(row["marza_kontrakt_pp"]):
            return float(row["marza_kontrakt_pp"])
        m = re.search(r"\+\s*([\d,\.]+)\s*%", str(row.get("oprocentowanie_obl") or ""))
        return float(m.group(1).replace(",", ".")) if m else np.nan

    d["marza_kontrakt_pp"] = d.apply(_parse_margin, axis=1)
    d["zabezpieczenie_0_1"] = np.where(d["zabezpieczenie_obl"] == "TAK", 1.0, np.where(d["zabezpieczenie_obl"] == "NIE", 0.0, np.nan))
    for col in ["liczba_kowenantow_fin", "prog_kowenantu_nd_ebitda", "prog_kowenantu_nd_kw"]:
        d[col] = np.nan
    d["uwagi_warunki_emisji"] = ""
    return d.sort_values(["spolka", "debiut_catalyst", "ticker"]).reset_index(drop=True)


def main() -> None:
    xl_in = pd.ExcelFile(OUT_EXCEL)
    bilans_all = xl_in.parse("Bilans_Surowy_Q")
    rzis_cf_all = xl_in.parse("RZiS_CF_Surowy_Q")
    xl_in.close()

    print("Przeliczanie pelnych wskaznikow (rentownosc, plynnosc, CF, zadluzenie)...", flush=True)
    fin_panel = rebuild_full_financial_panel(bilans_all, rzis_cf_all)

    print("Wyciaganie pelnej proby 27 deweloperow z Catalyst...", flush=True)
    debuts = extract_all_developer_debuts()
    with_fin = attach_financials(debuts, fin_panel)

    print("Pobieranie makro (NBP + FRED) oraz danych Obligacje.pl...", flush=True)
    macro = build_macro_panel()
    narz, em_dev = fetch_obligacje_pl_data()

    print(f"Gleboki skan PDF z lokalnego cache ({len(em_dev)} ofert)...", flush=True)
    em_scanned = scan_cached_pdfs(em_dev)
    final_df = enrich_macro_and_obligacje(with_fin, macro, narz, em_scanned)

    final_df.to_parquet(OUT_PARQUET, index=False)

    def _clean_excel_str(frame: pd.DataFrame) -> pd.DataFrame:
        out = frame.copy()
        for c in out.select_dtypes(include=["object", "string"]).columns:
            out[c] = out[c].map(lambda x: re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", x) if isinstance(x, str) else x)
        return out

    with pd.ExcelWriter(OUT_EXCEL.with_suffix(".tmp.xlsx"), engine="openpyxl") as writer:
        _clean_excel_str(final_df).to_excel(writer, sheet_name="Analiza_Debiuty", index=False)
        _clean_excel_str(em_scanned).to_excel(writer, sheet_name="Oferty_Obligacje_PL", index=False)
        _clean_excel_str(fin_panel).to_excel(writer, sheet_name="Wskazniki_i_LTM", index=False)
        _clean_excel_str(bilans_all).to_excel(writer, sheet_name="Bilans_Surowy_Q", index=False)
        _clean_excel_str(rzis_cf_all).to_excel(writer, sheet_name="RZiS_CF_Surowy_Q", index=False)
    OUT_EXCEL.with_suffix(".tmp.xlsx").replace(OUT_EXCEL)
    bilans_all.to_parquet(DB_DIR / "bilans_surowy_q.parquet", index=False)
    rzis_cf_all.to_parquet(DB_DIR / "rzis_cf_surowy_q.parquet", index=False)

    print(
        f"\nZAKONCZONO: {len(final_df)} serii ({final_df['spolka'].nunique()} emitentow)"
        f" | finanse_Q={final_df['fin_okres_surowy'].notna().sum()}"
        f" | marza_kontrakt={final_df['marza_kontrakt_pp'].notna().sum()}"
        f" | zabezp/wartosc={final_df['zabezpieczenie_obl'].notna().sum()}"
        f" | progi_PDF={(final_df['kowenanty_progi_pdf'].fillna('') != '').sum()}"
        f" | tekst_kowenant_PDF={(final_df['kowenanty_wyciag_pdf'].fillna('') != '').sum()}",
        flush=True,
    )


if __name__ == "__main__":
    main()
