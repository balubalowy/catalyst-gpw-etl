"""Scala zweryfikowane finanse niegieldowe oraz kowenanty z baza deweloperow, liczy financial slack i formatuje Excela."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import format_workbook as formatuj_excel

CATALYST_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = CATALYST_ROOT / "data"
EXCEL_PATH = DB_DIR / "deweloperzy_pelne_dane.xlsx"
DEV_PARQUET = DB_DIR / "deweloperzy_baza.parquet"
KOW_CSV = DB_DIR / "developer_covenants_programs.csv"
FIN_NG_CSV = DB_DIR / "developer_non_listed_financials.csv"


def fix_misattributed_tickers(deb: pd.DataFrame) -> pd.DataFrame:
    """Rozdziela blednie przypisane tickery ACH (Arche) oraz DVR (Developres) od Archicomu i Develii."""
    d = deb.copy()
    fin_cols = [c for c in d.columns if c.startswith("fin_")]
    for code, true_name in [("ACH", "Arche"), ("DVR", "Developres")]:
        mask = d["kod_emitenta"] == code
        if mask.any():
            d.loc[mask, "spolka"] = true_name
            d.loc[mask, "ma_biznesradar"] = False
            d.loc[mask, "zrodlo_finansow"] = "Niegieldowa_do_eKRS"
            for fc in fin_cols:
                d.loc[mask, fc] = np.nan
            print(f"Poprawiono mapowanie {code} -> {true_name}: {int(mask.sum())} serii.", flush=True)
    return d


def merge_non_gpw_financials(deb: pd.DataFrame, fin_ng: pd.DataFrame) -> pd.DataFrame:
    """Dopisuje zweryfikowane sprawozdania roczne/polroczne dla 8 niegieldowych deweloperow przed data debiutu."""
    d = deb.copy()
    d["deb_dt"] = pd.to_datetime(d["debiut_catalyst"])
    f = fin_ng.copy()
    f["pub_dt"] = pd.to_datetime(f["data_publikacji_szac"], errors="coerce")
    f = f.sort_values(["spolka", "pub_dt"])

    mapping = {
        "okres": "fin_okres_surowy",
        "pub_dt": "fin_data_publikacji_efektywna",
        "aktywa_razem": "fin_aktywa_razem",
        "kapital_wlasny_razem": "fin_kapital_wlasny_razem",
        "gotowka": "fin_gotowka",
        "dlug_fin_brutto": "fin_dlug_fin_brutto_z_leas",
        "dlug_netto": "fin_dlug_netto_z_leas",
        "przychody": "fin_przychody_ltm",
        "ebit": "fin_ebit_ltm",
        "ebitda": "fin_ebitda_ltm",
        "zysk_netto": "fin_zysk_netto_ltm",
        "nd_do_kw": "fin_nd_z_leas_do_kw",
        "nd_do_ebitda": "fin_nd_z_leas_do_ebitda",
        "zadluzenie_ogolne_pct": "fin_zadluzenie_ogolne_pct",
    }

    added = 0
    per_company: dict[str, int] = {}
    for idx, row in d.iterrows():
        if pd.notna(row["fin_okres_surowy"]):
            continue
        cand = f[(f["spolka"] == row["spolka"]) & (f["pub_dt"] < row["deb_dt"])]
        if cand.empty:
            continue
        best = cand.iloc[-1]
        for src_col, dst_col in mapping.items():
            d.at[idx, dst_col] = best[src_col]
        # Uzupelniamy ROA, ROE i marze dla pelnych sprawozdan rocznych (FY)
        if str(best.get("typ_okresu")) == "FY":
            if pd.notna(best["zysk_netto"]) and pd.notna(best["kapital_wlasny_razem"]) and best["kapital_wlasny_razem"] > 0:
                d.at[idx, "fin_roe_ltm_pct"] = (best["zysk_netto"] / best["kapital_wlasny_razem"]) * 100.0
            if pd.notna(best["zysk_netto"]) and pd.notna(best["aktywa_razem"]) and best["aktywa_razem"] > 0:
                d.at[idx, "fin_roa_ltm_pct"] = (best["zysk_netto"] / best["aktywa_razem"]) * 100.0
            if pd.notna(best["ebit"]) and pd.notna(best["przychody"]) and best["przychody"] > 0:
                d.at[idx, "fin_marza_ebit_ltm_pct"] = (best["ebit"] / best["przychody"]) * 100.0
            if pd.notna(best["zysk_netto"]) and pd.notna(best["przychody"]) and best["przychody"] > 0:
                d.at[idx, "fin_marza_netto_ltm_pct"] = (best["zysk_netto"] / best["przychody"]) * 100.0
        d.at[idx, "fin_zrodlo_daty_pub"] = f"IR_PDF ({best['typ_okresu']})"
        d.at[idx, "zrodlo_finansow"] = "IR_Sprawozdanie_PDF"
        added += 1
        per_company[row["spolka"]] = per_company.get(row["spolka"], 0) + 1

    print(f"Dolaczono zweryfikowane finanse niegieldowe do {added} serii: {per_company}", flush=True)
    return d.drop(columns=["deb_dt"])


def _extract_sec_flag(text: str) -> float:
    low = str(text or "").strip().lower()
    if low.startswith("tak"):
        return 1.0
    if low.startswith("nie"):
        return 0.0
    return np.nan


def merge_covenants(deb: pd.DataFrame, kow: pd.DataFrame) -> pd.DataFrame:
    """Dopisuje zweryfikowane kowenanty po spolce, tickerze i oknie lat programu oraz liczy financial slack."""
    d = deb.copy()
    prio = {"PEWNE_PDF": 3, "PEWNE_WEB_OFICJALNE": 2, "CZESCIOWE": 1}
    k = kow.copy()
    k["prio"] = k["pewnosc"].map(lambda x: prio.get(str(x), 0))

    for col in [
        "prog_zadl_ogolne_pct", "kw_min_mln", "kowenant_inne", "kowenant_pewnosc",
        "kowenant_zrodlo", "zapas_kowenantu_nd_kw", "zapas_zadl_ogolne_pp",
    ]:
        d[col] = np.nan if col not in ("kowenant_inne", "kowenant_pewnosc", "kowenant_zrodlo") else ""

    matched_prog = 0
    for idx, row in d.iterrows():
        sp = row["spolka"]
        yr = int(row["rok_debiutu"])
        tkr = str(row["ticker"]).upper()
        ser_obl = str(row.get("seria_obl") or "").upper()

        cand = k[(k["spolka"] == sp) & (k["rok_od"] <= yr) & (k["rok_do"] >= yr)].copy()
        if cand.empty:
            continue

        # Pierwszenstwo ma jawne wskazanie konkretnego tickera lub nazwy serii w zakresie programu
        def _spec_score(zakres: str) -> int:
            z = str(zakres).upper()
            if tkr and tkr in z:
                return 3
            if ser_obl and len(ser_obl) >= 5 and ser_obl in z:
                return 2
            return 0

        cand["spec"] = cand["zakres_serii_lub_program"].map(_spec_score)
        cand = cand.sort_values(["spec", "prio", "rok_od"], ascending=[False, False, False])
        best = cand.iloc[0]

        if pd.isna(d.at[idx, "zabezpieczenie_0_1"]):
            sec_val = _extract_sec_flag(best["zabezpieczenie_domyslne"])
            if pd.notna(sec_val):
                d.at[idx, "zabezpieczenie_0_1"] = sec_val

        d.at[idx, "liczba_kowenantow_fin"] = best["liczba_kowenantow_fin"]
        d.at[idx, "prog_kowenantu_nd_kw"] = best["prog_nd_kw"]
        d.at[idx, "prog_kowenantu_nd_ebitda"] = best["prog_nd_ebitda"]
        d.at[idx, "prog_zadl_ogolne_pct"] = best["prog_zadl_ogolne_pct"]
        d.at[idx, "kw_min_mln"] = best["kw_min_mln"]
        d.at[idx, "kowenant_inne"] = "" if pd.isna(best["inne_kowenanty"]) else str(best["inne_kowenanty"])
        d.at[idx, "kowenant_pewnosc"] = "" if pd.isna(best["pewnosc"]) else str(best["pewnosc"])
        d.at[idx, "kowenant_zrodlo"] = "" if pd.isna(best["zrodlo"]) else str(best["zrodlo"])
        matched_prog += 1

    # Covenant financial slack: contractual covenant threshold minus pre-debut reported ratio
    d["zapas_kowenantu_nd_kw"] = np.where(
        d["prog_kowenantu_nd_kw"].notna() & d["fin_nd_z_leas_do_kw"].notna(),
        (d["prog_kowenantu_nd_kw"] - d["fin_nd_z_leas_do_kw"]).round(4),
        np.nan,
    )
    d["zapas_zadl_ogolne_pp"] = np.where(
        d["prog_zadl_ogolne_pct"].notna() & d["fin_zadluzenie_ogolne_pct"].notna(),
        (d["prog_zadl_ogolne_pct"] - d["fin_zadluzenie_ogolne_pct"]).round(2),
        np.nan,
    )
    print(
        f"Dopasowano programy kowenantow do {matched_prog}/{len(d)} serii"
        f" | zapas ND/KW={d['zapas_kowenantu_nd_kw'].notna().sum()}"
        f" | zapas zadl. og.={d['zapas_zadl_ogolne_pp'].notna().sum()}"
        f" | zabezp_0_1={d['zabezpieczenie_0_1'].notna().sum()}",
        flush=True,
    )
    return d


def rebuild_formatted_workbook(deb: pd.DataFrame, kow: pd.DataFrame, fin_ng: pd.DataFrame) -> None:
    """Zapisuje 8 czytelnych, sformatowanych zakladek w deweloperzy_pelne_dane.xlsx."""
    bilans = pd.read_parquet(DB_DIR / "bilans_surowy_q.parquet")
    rzis_cf = pd.read_parquet(DB_DIR / "rzis_cf_surowy_q.parquet")
    xl_old = pd.ExcelFile(EXCEL_PATH)
    oferty = xl_old.parse("Oferty_Obligacje_PL")
    wskazniki = xl_old.parse("Wskazniki_i_LTM")
    xl_old.close()

    ordered_cols: list[str] = []
    group_colors: dict[str, str] = {}
    for _, color_hex, cols in formatuj_excel.COLUMN_GROUPS:
        for c in cols:
            if c in deb.columns and c not in ordered_cols:
                ordered_cols.append(c)
                group_colors[c] = color_hex
    for c in deb.columns:
        if c not in ordered_cols:
            ordered_cols.append(c)
            group_colors[c] = "333333"

    deb_ord = formatuj_excel._clean_df(deb[ordered_cols])
    spis = formatuj_excel._clean_df(formatuj_excel.build_summary_sheet(deb_ord))
    kow_clean = formatuj_excel._clean_df(kow)
    fin_ng_clean = formatuj_excel._clean_df(fin_ng)
    oferty_clean = formatuj_excel._clean_df(oferty)
    wsk_clean = formatuj_excel._clean_df(wskazniki)
    bil_clean = formatuj_excel._clean_df(bilans)
    rc_clean = formatuj_excel._clean_df(rzis_cf)

    tmp_path = EXCEL_PATH.with_suffix(".tmp.xlsx")
    with pd.ExcelWriter(tmp_path, engine="openpyxl") as writer:
        spis.to_excel(writer, sheet_name="Spis_i_Braki", index=False)
        deb_ord.to_excel(writer, sheet_name="Analiza_Debiuty", index=False)
        kow_clean.to_excel(writer, sheet_name="Kowenanty_Programy", index=False)
        fin_ng_clean.to_excel(writer, sheet_name="Finanse_Niegieldowe", index=False)
        oferty_clean.to_excel(writer, sheet_name="Oferty_Obligacje_PL", index=False)
        wsk_clean.to_excel(writer, sheet_name="Wskazniki_i_LTM", index=False)
        bil_clean.to_excel(writer, sheet_name="Bilans_Surowy_Q", index=False)
        rc_clean.to_excel(writer, sheet_name="RZiS_CF_Surowy_Q", index=False)

        formatuj_excel._style_worksheet(writer.sheets["Spis_i_Braki"], spis, freeze_cell="B2")
        formatuj_excel._style_worksheet(writer.sheets["Analiza_Debiuty"], deb_ord, group_colors=group_colors, freeze_cell="E2")
        formatuj_excel._style_worksheet(writer.sheets["Kowenanty_Programy"], kow_clean, freeze_cell="C2")
        formatuj_excel._style_worksheet(writer.sheets["Finanse_Niegieldowe"], fin_ng_clean, freeze_cell="C2")
        formatuj_excel._style_worksheet(writer.sheets["Oferty_Obligacje_PL"], oferty_clean, freeze_cell="C2")
        formatuj_excel._style_worksheet(writer.sheets["Wskazniki_i_LTM"], wsk_clean, freeze_cell="D2")
        formatuj_excel._style_worksheet(writer.sheets["Bilans_Surowy_Q"], bil_clean, freeze_cell="E2")
        formatuj_excel._style_worksheet(writer.sheets["RZiS_CF_Surowy_Q"], rc_clean, freeze_cell="E2")

    tmp_path.replace(EXCEL_PATH)
    print(f"Zapisano pelny 8-zakladkowy Excel: {EXCEL_PATH}", flush=True)


def main() -> None:
    deb = pd.read_parquet(DEV_PARQUET)
    kow = pd.read_csv(KOW_CSV)
    fin_ng = pd.read_csv(FIN_NG_CSV)

    deb = fix_misattributed_tickers(deb)
    deb = merge_non_gpw_financials(deb, fin_ng)
    deb = merge_covenants(deb, kow)
    deb = deb.sort_values(["spolka", "debiut_catalyst", "ticker"]).reset_index(drop=True)

    deb.to_parquet(DEV_PARQUET, index=False)
    rebuild_formatted_workbook(deb, kow, fin_ng)


if __name__ == "__main__":
    main()
