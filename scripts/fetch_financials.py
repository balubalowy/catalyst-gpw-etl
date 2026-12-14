"""Pobiera surowe kwartalne dane finansowe deweloperow z BiznesRadar.pl i laczy z baza GPW Catalyst."""

from __future__ import annotations

import re
import time
from pathlib import Path

from bs4 import BeautifulSoup
from curl_cffi import requests
import numpy as np
import pandas as pd

CATALYST_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = CATALYST_ROOT / "data"
CATALYST_PARQUET = DB_DIR / "catalyst.parquet"
OUT_EXCEL = DB_DIR / "deweloperzy_pelne_dane.xlsx"
OUT_PARQUET = DB_DIR / "deweloperzy_baza.parquet"

# Mapowanie kodow emitentow z Catalyst na kanoniczne nazwy i startowe slugi BiznesRadar
ISSUER_TO_COMPANY: dict[str, tuple[str, str]] = {
    "ECH": ("Echo Investment", "ECHO"),
    "DVL": ("Develia", "DEVELIA"),
    "LCC": ("Develia", "DEVELIA"),
    "ARH": ("Archicom", "ARCHICOM"),
    "ROB": ("Robyg", "ROBYG"),
    "MVP": ("Marvipol Development", "MARVIPOL"),
    "ATL": ("Atal", "ATAL"),
    "CAV": ("Cavatina Holding", "CAVATINA"),
    "BBI": ("BBI Development", "BBI-DEVELOPMENT"),
    "BBD": ("BBI Development", "BBI-DEVELOPMENT"),
    "DEK": ("Dekpol", "DEKPOL"),
    "DKP": ("Dekpol", "DEKPOL"),
    "MUR": ("Murapol", "MURAPOL"),
    "DOM": ("Dom Development", "DOM-DEVELOPMENT"),
    "LKD": ("Lokum Deweloper", "LOKUM"),
    "GTC": ("GTC", "GTC"),
    "MLP": ("MLP Group", "MLP-GROUP"),
    "PHN": ("PHN", "PHN"),
    "INP": ("Inpro", "INPRO"),
    "WIK": ("Wikana", "WIKANA"),
}

REPORT_SPECS = [
    ("bilans", "https://www.biznesradar.pl/raporty-finansowe-bilans/{slug},Q,0"),
    ("rzis", "https://www.biznesradar.pl/raporty-finansowe-rachunek-zyskow-i-strat/{slug},Q,0"),
    ("cf", "https://www.biznesradar.pl/raporty-finansowe-przeplywy-pieniezne/{slug},Q,0"),
]


def _clean_float(text: str | None) -> float:
    if not text:
        return np.nan
    s = text.replace("\xa0", "").replace(" ", "").replace(",", ".").strip()
    if s in ("", "-", "---", "b.d."):
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan


def resolve_canonical_slug(entry_slug: str) -> str:
    """Znajduje kanoniczny slug BiznesRadar, ktory odblokowuje tabele kwartalne (,Q,0)."""
    url = f"https://www.biznesradar.pl/raporty-finansowe-bilans/{entry_slug}"
    resp = requests.get(url, impersonate="chrome120", timeout=20)
    if resp.status_code != 200:
        return entry_slug
    m = re.search(r'/raporty-finansowe-bilans/([^,"\']+),Q,0', resp.text)
    if m:
        return m.group(1)
    m2 = re.search(r'/raporty-finansowe-bilans/([^,"\']+)"', resp.text)
    return m2.group(1) if m2 else entry_slug


def parse_report_table(html: str, tag: str) -> tuple[str, pd.DataFrame]:
    """Parsuje tabele report-table z BiznesRadar bez doklejonych procentow r/r i k/k."""
    unit_match = re.search(r"w\s+(tys\.\s*[A-Z]{3})", html, re.I)
    unit = unit_match.group(1) if unit_match else "nieznana"
    soup = BeautifulSoup(html, "lxml")
    tbl = soup.select_one("table.report-table")
    if tbl is None:
        return unit, pd.DataFrame()

    rows = tbl.select("tr")
    if len(rows) < 2:
        return unit, pd.DataFrame()

    raw_cols = [cell.get_text(" ", strip=True) for cell in rows[0].select("th,td")]
    periods: list[str] = []
    valid_col_idx: list[int] = []
    for idx, col_name in enumerate(raw_cols[1:], start=1):
        clean_col = re.sub(r"\s+", " ", col_name).strip()
        if not clean_col or clean_col.startswith("col_") or "Unnamed" in clean_col:
            continue
        periods.append(clean_col)
        valid_col_idx.append(idx)

    data: dict[str, list] = {}
    debt_section = ""

    for tr in rows[1:]:
        cells = tr.select("th,td")
        if not cells:
            continue
        raw_label = re.sub(r"\s+", " ", cells[0].get_text(" ", strip=True)).strip()
        if not raw_label:
            continue

        # Rozdzielamy powtarzajace sie nazwy pozycji w zobowiazaniach LT vs ST
        if tag == "bilans":
            if raw_label == "Zobowiązania długoterminowe":
                debt_section = "[LT] "
                label = raw_label
            elif raw_label == "Zobowiązania krótkoterminowe":
                debt_section = "[ST] "
                label = raw_label
            elif raw_label in ("Rozliczenia międzyokresowe", "Pasywa razem"):
                debt_section = ""
                label = raw_label
            elif debt_section and raw_label in (
                "Z tytułu dostaw i usług",
                "Kredyty i pożyczki",
                "Z tytułu emisji dłużnych papierów wartościowych",
                "Zobowiązania z tytułu leasingu finansowego",
            ):
                label = f"{debt_section}{raw_label}"
            else:
                label = raw_label
        else:
            label = raw_label

        is_pub_row = raw_label.lower().startswith("data publikacji")
        vals = []
        for idx in valid_col_idx:
            if idx >= len(cells):
                vals.append(np.nan)
                continue
            td = cells[idx]
            if is_pub_row:
                txt = td.get_text(" ", strip=True)
                m_dt = re.search(r"\d{4}-\d{2}-\d{2}", txt)
                vals.append(m_dt.group(0) if m_dt else None)
            else:
                val_span = td.select_one(".value")
                vals.append(_clean_float(val_span.get_text(strip=True)) if val_span else np.nan)

        data[label] = vals

    df = pd.DataFrame(data, index=periods)
    df.index.name = "okres_surowy"
    return unit, df.reset_index()


def fetch_company_financials(company: str, entry_slug: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pobiera surowe tabele bilansu oraz RZiS+CF dla jednego emitenta."""
    canon = resolve_canonical_slug(entry_slug)
    frames: dict[str, pd.DataFrame] = {}
    unit_found = "w tys. PLN"

    for tag, template in REPORT_SPECS:
        url = template.format(slug=canon)
        time.sleep(0.25)
        resp = requests.get(url, impersonate="chrome120", timeout=20)
        if resp.status_code != 200:
            continue
        unit, parsed = parse_report_table(resp.text, tag)
        if unit != "nieznana":
            unit_found = unit
        if not parsed.empty:
            frames[tag] = parsed

    bilans_df = frames.get("bilans", pd.DataFrame()).copy()
    if not bilans_df.empty:
        bilans_df.insert(0, "spolka", company)
        bilans_df.insert(1, "slug_biznesradar", canon)
        bilans_df.insert(2, "jednostka", unit_found)

    rzis_cf = pd.DataFrame()
    if "rzis" in frames:
        rzis_cf = frames["rzis"].copy()
        if "cf" in frames:
            cf_cols = [c for c in frames["cf"].columns if c not in rzis_cf.columns or c == "okres_surowy"]
            rzis_cf = rzis_cf.merge(frames["cf"][cf_cols], on="okres_surowy", how="outer")
        rzis_cf.insert(0, "spolka", company)
        rzis_cf.insert(1, "slug_biznesradar", canon)
        rzis_cf.insert(2, "jednostka", unit_found)

    return bilans_df, rzis_cf


def _parse_period_key(okres: str) -> tuple[int, int, str]:
    m_q = re.match(r"(\d{4})/Q([1-4])", str(okres))
    if m_q:
        return int(m_q.group(1)), int(m_q.group(2)), "Q"
    m_y = re.match(r"(\d{4})\b", str(okres))
    if m_y:
        return int(m_y.group(1)), 4, "Y"
    if "O4K" in str(okres):
        return 9999, 9, "O4K"
    return 0, 0, "UNK"


def _num_series(df: pd.DataFrame, col: str, fill_zero: bool = False) -> pd.Series:
    if col not in df.columns:
        return pd.Series(0.0 if fill_zero else np.nan, index=df.index)
    s = pd.to_numeric(df[col], errors="coerce")
    return s.fillna(0.0) if fill_zero else s


def build_clean_panel(bilans_all: pd.DataFrame, rzis_cf_all: pd.DataFrame) -> pd.DataFrame:
    """Buduje czysty panel wskaznikow bilansowych i kroczacych sum 4-kwartalnych (LTM)."""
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

    # Obliczamy LTM wylacznie z kolejnych wierszy kwartalnych; przy danych rocznych (Y) bierzemy wartosc roczna
    panel_parts = []
    for company, grp in merged.groupby("spolka", sort=False):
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

        g["dlug_fin_brutto_bez_leas"] = g["kredyty_lt"] + g["obligacje_lt"] + g["kredyty_st"] + g["obligacje_st"]
        g["dlug_fin_brutto_z_leas"] = g["dlug_fin_brutto_bez_leas"] + g["leasing_lt"] + g["leasing_st"]
        g["dlug_netto_bez_leas"] = g["dlug_fin_brutto_bez_leas"] - g["gotowka"]
        g["dlug_netto_z_leas"] = g["dlug_fin_brutto_z_leas"] - g["gotowka"]
        g["zobowiazania_ogolem"] = _num_series(g, "Zobowiązania długoterminowe", fill_zero=True) + _num_series(g, "Zobowiązania krótkoterminowe", fill_zero=True)

        # Sumy LTM dla przeplywow i wynikow
        for src_col, out_col in [
            ("Przychody ze sprzedaży", "przychody_ltm"),
            ("Zysk operacyjny (EBIT)", "ebit_ltm"),
            ("Koszty finansowe", "koszty_fin_ltm"),
            ("Zysk netto", "zysk_netto_ltm"),
            ("Amortyzacja", "amortyzacja_ltm"),
            ("Przepływy pieniężne z działalności operacyjnej", "cfo_ltm"),
        ]:
            s = _num_series(g, src_col, fill_zero=False)
            if is_q.all():
                g[out_col] = s.rolling(4, min_periods=4).sum()
            else:
                # Jezeli firma ma mieszanke Y i Q, licz LTM na odcinkach Q, a dla Y zostaw wartosc roczna
                ltm_vals = np.full(len(g), np.nan)
                q_idx = g.index[is_q]
                if len(q_idx) >= 4:
                    ltm_q = s.loc[q_idx].rolling(4, min_periods=4).sum()
                    ltm_vals[q_idx] = ltm_q.values
                y_idx = g.index[~is_q]
                ltm_vals[y_idx] = s.loc[y_idx].values
                g[out_col] = ltm_vals

        g["ebitda_ltm"] = g["ebit_ltm"] + g["amortyzacja_ltm"].fillna(0.0)
        g["nd_bez_leas_do_ebitda"] = np.where(g["ebitda_ltm"] > 0, g["dlug_netto_bez_leas"] / g["ebitda_ltm"], np.nan)
        g["nd_z_leas_do_ebitda"] = np.where(g["ebitda_ltm"] > 0, g["dlug_netto_z_leas"] / g["ebitda_ltm"], np.nan)
        g["nd_z_leas_do_kw"] = np.where(g["kapital_wlasny_razem"] > 0, g["dlug_netto_z_leas"] / g["kapital_wlasny_razem"], np.nan)
        g["zadluzenie_ogolne_pct"] = np.where(g["aktywa_razem"] > 0, (g["zobowiazania_ogolem"] / g["aktywa_razem"]) * 100.0, np.nan)
        g["pokrycie_odsetek_ebitda"] = np.where(g["koszty_fin_ltm"] > 0, g["ebitda_ltm"] / g["koszty_fin_ltm"], np.nan)
        g["roe_ltm_pct"] = np.where(g["kapital_wlasny_razem"] > 0, (g["zysk_netto_ltm"] / g["kapital_wlasny_razem"]) * 100.0, np.nan)

        keep_cols = [
            "spolka", "jednostka", "okres_surowy", "rok", "kwartal", "typ_okresu", "data_publikacji_efektywna", "zrodlo_daty_pub",
            "aktywa_razem", "kapital_wlasny_razem", "gotowka", "kredyty_lt", "obligacje_lt", "leasing_lt",
            "kredyty_st", "obligacje_st", "leasing_st", "dlug_fin_brutto_bez_leas", "dlug_fin_brutto_z_leas",
            "dlug_netto_bez_leas", "dlug_netto_z_leas", "przychody_ltm", "ebit_ltm", "amortyzacja_ltm", "ebitda_ltm",
            "koszty_fin_ltm", "zysk_netto_ltm", "cfo_ltm", "nd_bez_leas_do_ebitda", "nd_z_leas_do_ebitda",
            "nd_z_leas_do_kw", "zadluzenie_ogolne_pct", "pokrycie_odsetek_ebitda", "roe_ltm_pct",
        ]
        panel_parts.append(g[keep_cols])

    return pd.concat(panel_parts, ignore_index=True)


def extract_catalyst_debuts() -> pd.DataFrame:
    """Wyznacza parametry startowe i zachowanie po debiucie z bazy Catalyst dla badanych emitentow."""
    df = pd.read_parquet(CATALYST_PARQUET)
    corp = df[df["category"] == "Obligacje korporacyjne"].copy()
    corp["kod_emitenta"] = corp["ticker"].fillna("").str.rstrip("0123456789")
    corp = corp[corp["kod_emitenta"].isin(ISSUER_TO_COMPANY.keys())].sort_values(["isin", "session_date"]).copy()
    corp["spolka"] = corp["kod_emitenta"].map(lambda c: ISSUER_TO_COMPANY[c][0])
    corp["sess_idx"] = corp.groupby("isin").cumcount() + 1

    deb = corp[corp["sess_idx"] == 1][
        ["spolka", "kod_emitenta", "ticker", "isin", "session_date", "market", "currency", "nominal_value", "coupon_pct", "maturity_date"]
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


def attach_latest_financials(debuts: pd.DataFrame, fin_panel: pd.DataFrame) -> pd.DataFrame:
    """Dopasowuje do kazdego debiutu ostatni raport finansowy opublikowany przed data debiutu."""
    d = debuts.copy()
    d["deb_dt"] = pd.to_datetime(d["debiut_catalyst"])
    f = fin_panel.copy().sort_values(["spolka", "data_publikacji_efektywna"])

    matched_rows = []
    for _, row in d.iterrows():
        cand = f[(f["spolka"] == row["spolka"]) & (f["data_publikacji_efektywna"] < row["deb_dt"])]
        base_dict = row.to_dict()
        if not cand.empty:
            best = cand.iloc[-1]
            for col in [
                "okres_surowy", "data_publikacji_efektywna", "zrodlo_daty_pub", "aktywa_razem",
                "kapital_wlasny_razem", "gotowka", "dlug_fin_brutto_bez_leas", "dlug_fin_brutto_z_leas",
                "dlug_netto_bez_leas", "dlug_netto_z_leas", "przychody_ltm", "ebit_ltm", "ebitda_ltm",
                "koszty_fin_ltm", "zysk_netto_ltm", "nd_bez_leas_do_ebitda", "nd_z_leas_do_ebitda",
                "nd_z_leas_do_kw", "zadluzenie_ogolne_pct", "pokrycie_odsetek_ebitda", "roe_ltm_pct",
            ]:
                base_dict[f"fin_{col}"] = best[col]
        matched_rows.append(base_dict)

    out = pd.DataFrame(matched_rows).drop(columns=["deb_dt"])
    # Puste kolumny robocze na kodowanie kowenantow z warunkow emisji
    for col in [
        "zabezpieczenie_0_1",
        "liczba_kowenantow_fin",
        "prog_kowenantu_nd_ebitda",
        "prog_kowenantu_nd_kw",
        "uwagi_warunki_emisji",
    ]:
        out[col] = np.nan if col != "uwagi_warunki_emisji" else ""
    return out


def main() -> None:
    unique_companies = {}
    for _, (comp, slug) in ISSUER_TO_COMPANY.items():
        unique_companies[comp] = slug

    print(f"Pobieranie surowych sprawozdan kwartalnych dla {len(unique_companies)} deweloperow...", flush=True)
    bilans_list, rzis_cf_list = [], []
    for comp, slug in sorted(unique_companies.items()):
        b_df, rc_df = fetch_company_financials(comp, slug)
        q_cnt = b_df["okres_surowy"].str.contains("/Q", na=False).sum() if not b_df.empty else 0
        print(f"  * {comp:22s}: bilans={len(b_df):2d} okresow (Q={q_cnt:2d}), rzis_cf={len(rc_df):2d}", flush=True)
        if not b_df.empty:
            bilans_list.append(b_df)
        if not rc_df.empty:
            rzis_cf_list.append(rc_df)

    bilans_all = pd.concat(bilans_list, ignore_index=True)
    rzis_cf_all = pd.concat(rzis_cf_list, ignore_index=True)
    fin_panel = build_clean_panel(bilans_all, rzis_cf_all)
    debuts = extract_catalyst_debuts()
    final_df = attach_latest_financials(debuts, fin_panel)

    matched_cnt = final_df["fin_okres_surowy"].notna().sum()
    print(f"\nDopasowano finanse przed debiutem dla {matched_cnt}/{len(final_df)} serii.", flush=True)

    final_df.to_parquet(OUT_PARQUET, index=False)
    with pd.ExcelWriter(OUT_EXCEL, engine="openpyxl") as writer:
        final_df.to_excel(writer, sheet_name="Analiza_Debiuty", index=False)
        fin_panel.to_excel(writer, sheet_name="Wskazniki_i_LTM", index=False)
        bilans_all.to_excel(writer, sheet_name="Bilans_Surowy_Q", index=False)
        rzis_cf_all.to_excel(writer, sheet_name="RZiS_CF_Surowy_Q", index=False)

    print(f"Zapisano gotowy Excel: {OUT_EXCEL}", flush=True)
    print(f"Zapisano Parquet:      {OUT_PARQUET}", flush=True)


if __name__ == "__main__":
    main()
