"""Porzadkuje kolejnosc kolumn, formatuje arkusze w deweloperzy_pelne_dane.xlsx i tworzy zakladke Spis_i_Braki."""

from __future__ import annotations

import re
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
import pandas as pd

CATALYST_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = CATALYST_ROOT / "data"
EXCEL_PATH = DB_DIR / "deweloperzy_pelne_dane.xlsx"

# Logiczna kolejnosc kolumn pogrupowana tematycznie
COLUMN_GROUPS: list[tuple[str, str, list[str]]] = [
    ("IDENTYFIKACJA", "1F4E78", [
        "spolka", "kod_emitenta", "ticker", "isin", "zrodlo_finansow", "ma_biznesradar",
        "rynek_debiut", "currency", "nominal_value", "debiut_catalyst", "rok_debiutu",
        "maturity_date", "lata_do_wykupu", "ostatnia_sesja", "liczba_sesji",
        "typ_oprocentowania", "liczba_kuponow", "kupon_debiut", "rezim_stop",
    ]),
    ("RYNEK_PO_DEBIUCIE", "0F6B75", [
        "dni_tr_5d", "l_tr_5d", "obr_5d", "pierwszy_kurs_5d", "sr_kurs_5d",
        "dni_tr_20d", "l_tr_20d", "obr_20d", "pierwszy_kurs_20d", "sr_kurs_20d",
        "dni_tr_30d", "l_tr_30d", "obr_30d", "pierwszy_kurs_30d", "sr_kurs_30d", "odchylenie_od_100_30d",
        "dni_tr_60d", "l_tr_60d", "obr_60d", "pierwszy_kurs_60d", "sr_kurs_60d",
        "min_kurs_calosc", "distress_ponizej_80", "obrot_calosc_tys", "pakiet_calosc_tys",
    ]),
    ("MAKRO_I_EMISJA", "5B3A70", [
        "nbp_ref_pct", "wibor_3m_pct", "pl_10y_pct", "inflacja_hicp_yoy_pct",
        "pl_hpi_real_idx", "hpi_real_yoy_pct", "spread_vs_nbp_pp", "spread_vs_wibor3m_szac_pp",
        "rodzaj_oprocentowania", "marza_kontrakt_pp", "seria_obl", "oprocentowanie_obl",
        "wyplata_odsetek", "zabezpieczenie_obl", "zabezpieczenie_0_1",
        "wartosc_emisji_mln", "wartosc_emisji_tekst",
    ]),
    ("FINANSE_PRZED_DEBIUTEM", "27533B", [
        "fin_okres_surowy", "fin_data_publikacji_efektywna", "fin_zrodlo_daty_pub",
        "fin_aktywa_razem", "fin_kapital_wlasny_razem", "fin_gotowka",
        "fin_dlug_fin_brutto_bez_leas", "fin_dlug_fin_brutto_z_leas",
        "fin_dlug_netto_bez_leas", "fin_dlug_netto_z_leas",
        "fin_przychody_ltm", "fin_dynamika_przychodow_yoy_pct",
        "fin_ebit_ltm", "fin_ebitda_ltm", "fin_koszty_fin_ltm", "fin_zysk_netto_ltm", "fin_cfo_ltm",
        "fin_nd_bez_leas_do_ebitda", "fin_nd_z_leas_do_ebitda", "fin_nd_z_leas_do_kw",
        "fin_zadluzenie_ogolne_pct", "fin_udzial_obligacji_w_dlugu_pct", "fin_udzial_dlugu_st_pct",
        "fin_pokrycie_odsetek_ebitda", "fin_cfo_do_dlugu_brutto_pct",
        "fin_plynnosc_biezaca", "fin_plynnosc_gotowkowa",
        "fin_roe_ltm_pct", "fin_roa_ltm_pct", "fin_marza_ebit_ltm_pct", "fin_marza_netto_ltm_pct",
    ]),
    ("KOWENANTY_I_PDF", "9E4B00", [
        "liczba_kowenantow_fin", "prog_kowenantu_nd_kw", "zapas_kowenantu_nd_kw",
        "prog_kowenantu_nd_ebitda", "prog_zadl_ogolne_pct", "zapas_zadl_ogolne_pp",
        "kw_min_mln", "kowenant_pewnosc", "kowenant_inne", "kowenant_zrodlo",
        "uwagi_warunki_emisji", "pdf_status", "kowenanty_progi_pdf",
        "kowenanty_wyciag_pdf", "info_dodatkowe", "doc_url",
    ]),
]

TEXT_WIDE_COLS = {
    "kowenanty_progi_pdf", "kowenanty_wyciag_pdf", "info_dodatkowe",
    "doc_url", "uwagi_warunki_emisji", "kowenant_inne", "kowenant_zrodlo",
}


def _clean_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in out.select_dtypes(include=["object", "string"]).columns:
        out[c] = out[c].map(lambda x: re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", x) if isinstance(x, str) else x)
    return out


def build_summary_sheet(deb: pd.DataFrame) -> pd.DataFrame:
    """Tworzy tabele podsumowujaca pokrycie danych i braki per emitent."""
    rows = []
    for spolka, g in deb.groupby("spolka"):
        n = len(g)
        fin_ok = int(g["fin_okres_surowy"].notna().sum())
        marza_ok = int(g["marza_kontrakt_pp"].notna().sum())
        zab_col = "zabezpieczenie_0_1" if "zabezpieczenie_0_1" in g.columns else "zabezpieczenie_obl"
        zab_ok = int(g[zab_col].notna().sum())
        pdf_ok = int((g["kowenanty_wyciag_pdf"].fillna("") != "").sum())
        has_prog = (
            g["prog_kowenantu_nd_kw"].notna()
            | g["prog_kowenantu_nd_ebitda"].notna()
            | (g["prog_zadl_ogolne_pct"].notna() if "prog_zadl_ogolne_pct" in g.columns else False)
        )
        kow_prog_ok = int(has_prog.sum())
        has_slack = (
            (g["zapas_kowenantu_nd_kw"].notna() if "zapas_kowenantu_nd_kw" in g.columns else False)
            | (g["zapas_zadl_ogolne_pp"].notna() if "zapas_zadl_ogolne_pp" in g.columns else False)
        )
        slack_ok = int(has_slack.sum()) if isinstance(has_slack, pd.Series) else 0

        is_gpw = bool(g["ma_biznesradar"].iloc[0])
        if is_gpw:
            typ = "GPW / BiznesRadar_Q"
        elif fin_ok > 0:
            typ = "Niegieldowa / IR_PDF"
        else:
            typ = "Niegieldowa / brak SF"

        braki = []
        if fin_ok == 0:
            braki.append("Brak sprawozdan (e-KRS/IR)")
        elif fin_ok < n:
            braki.append(
                f"Brak bilansu przed IPO dla {n - fin_ok} serii"
                if is_gpw
                else f"Brak starszych sprawozdan dla {n - fin_ok} serii"
            )
        if kow_prog_ok < n:
            braki.append(f"Brak progow kowenantow dla {n - kow_prog_ok} serii")

        rows.append({
            "Spolka": spolka,
            "Kategoria_danych": typ,
            "Liczba_serii": n,
            "Debiut_od": g["debiut_catalyst"].min(),
            "Debiut_do": g["debiut_catalyst"].max(),
            "Serie_z_finansami": fin_ok,
            "Serie_z_marza_ObligacjePL": marza_ok,
            "Serie_ze_statusem_zabezp": zab_ok,
            "Serie_z_progiem_kowenantu": kow_prog_ok,
            "Serie_ze_slackiem": slack_ok,
            "Serie_z_wyciagiem_PDF": pdf_ok,
            "Serie_z_aktywnym_handlem_30d": int((g["dni_tr_30d"] > 0).sum()),
            "Serie_distress_ponizej_80": int(g["distress_ponizej_80"].sum()),
            "Co_brakuje_do_uzupelnienia": " | ".join(braki) if braki else "Komplet podstawowy",
        })
    return pd.DataFrame(rows).sort_values(["Liczba_serii", "Spolka"], ascending=[False, True]).reset_index(drop=True)


def _style_worksheet(ws, df: pd.DataFrame, group_colors: dict[str, str] | None = None, freeze_cell: str = "B2") -> None:
    thin = Side(style="thin", color="D9D9D9")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    hdr_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10, color="111111")
    default_fill = PatternFill("solid", fgColor="1F4E78")

    ws.freeze_panes = freeze_cell
    ws.auto_filter.ref = f"A1:{get_column_letter(len(df.columns))}{len(df) + 1}"
    ws.row_dimensions[1].height = 28

    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=1, column=col_idx)
        fill_hex = group_colors.get(col_name, "1F4E78") if group_colors else "1F4E78"
        cell.fill = PatternFill("solid", fgColor=fill_hex)
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border

        series = df[col_name]
        is_int = pd.api.types.is_integer_dtype(series)
        is_float = pd.api.types.is_float_dtype(series)
        is_dt = pd.api.types.is_datetime64_any_dtype(series)

        # Format danych od wiersza 2
        for r_idx in range(2, len(df) + 2):
            c = ws.cell(row=r_idx, column=col_idx)
            c.font = body_font
            c.border = border
            if col_name in TEXT_WIDE_COLS:
                c.alignment = Alignment(vertical="top", wrap_text=True)
            elif is_dt:
                c.number_format = "yyyy-mm-dd"
                c.alignment = Alignment(horizontal="center", vertical="center")
            elif is_int:
                c.number_format = "#,##0"
            elif is_float:
                if any(k in col_name for k in ("aktywa", "kapital", "gotowka", "dlug_fin", "dlug_netto", "przychody", "ebit", "koszty_fin", "zysk", "cfo_ltm", "kredyty", "obligacje", "leasing", "zapasy", "zobowiazania")):
                    c.number_format = "#,##0"
                else:
                    c.number_format = "0.00"

        if col_name in TEXT_WIDE_COLS:
            ws.column_dimensions[get_column_letter(col_idx)].width = 48
        else:
            sample_vals = [str(v)[:35] for v in series.dropna().head(40)]
            max_len = max([len(str(col_name))] + [len(s) for s in sample_vals])
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 11), 32)


def main() -> None:
    deb = pd.read_parquet(DB_DIR / "deweloperzy_baza.parquet")
    bilans = pd.read_parquet(DB_DIR / "bilans_surowy_q.parquet")
    rzis_cf = pd.read_parquet(DB_DIR / "rzis_cf_surowy_q.parquet")

    xl_old = pd.ExcelFile(EXCEL_PATH)
    oferty = xl_old.parse("Oferty_Obligacje_PL")
    wskazniki = xl_old.parse("Wskazniki_i_LTM")
    xl_old.close()

    # Przebudowa kolejnosci kolumn w Analiza_Debiuty
    ordered_cols: list[str] = []
    group_colors: dict[str, str] = {}
    for _, color_hex, cols in COLUMN_GROUPS:
        for c in cols:
            if c in deb.columns and c not in ordered_cols:
                ordered_cols.append(c)
                group_colors[c] = color_hex
    for c in deb.columns:
        if c not in ordered_cols:
            ordered_cols.append(c)
            group_colors[c] = "333333"
    deb_ord = _clean_df(deb[ordered_cols])
    spis = _clean_df(build_summary_sheet(deb_ord))
    oferty = _clean_df(oferty)
    wskazniki = _clean_df(wskazniki)
    bilans = _clean_df(bilans)
    rzis_cf = _clean_df(rzis_cf)

    tmp_path = EXCEL_PATH.with_suffix(".tmp.xlsx")
    with pd.ExcelWriter(tmp_path, engine="openpyxl") as writer:
        spis.to_excel(writer, sheet_name="Spis_i_Braki", index=False)
        deb_ord.to_excel(writer, sheet_name="Analiza_Debiuty", index=False)
        oferty.to_excel(writer, sheet_name="Oferty_Obligacje_PL", index=False)
        wskazniki.to_excel(writer, sheet_name="Wskazniki_i_LTM", index=False)
        bilans.to_excel(writer, sheet_name="Bilans_Surowy_Q", index=False)
        rzis_cf.to_excel(writer, sheet_name="RZiS_CF_Surowy_Q", index=False)

        _style_worksheet(writer.sheets["Spis_i_Braki"], spis, freeze_cell="B2")
        _style_worksheet(writer.sheets["Analiza_Debiuty"], deb_ord, group_colors=group_colors, freeze_cell="E2")
        _style_worksheet(writer.sheets["Oferty_Obligacje_PL"], oferty, freeze_cell="C2")
        _style_worksheet(writer.sheets["Wskazniki_i_LTM"], wskazniki, freeze_cell="D2")
        _style_worksheet(writer.sheets["Bilans_Surowy_Q"], bilans, freeze_cell="E2")
        _style_worksheet(writer.sheets["RZiS_CF_Surowy_Q"], rzis_cf, freeze_cell="E2")

    tmp_path.replace(EXCEL_PATH)
    print(f"Zapisano i sformatowano czytelnie Excel: {EXCEL_PATH}", flush=True)


if __name__ == "__main__":
    main()
