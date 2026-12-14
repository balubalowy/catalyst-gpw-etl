"""Wstepna analiza statystyczna i ekonometryczna obligacji deweloperow na Catalyst.

Czyta wylacznie:
- data/deweloperzy_baza.parquet
- data/catalyst.parquet

Saves empirical output tables to data/analysis_summary.json oraz wypisuje
zwiezly raport liczbowy na stdout.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor

CATALYST_ROOT = Path(__file__).resolve().parent.parent
DB_DIR = CATALYST_ROOT / "data"
DEV_PARQUET = DB_DIR / "deweloperzy_baza.parquet"
CATALYST_PARQUET = DB_DIR / "catalyst.parquet"
OUT_JSON = DB_DIR / "analysis_summary.json"

PERIOD_ORDER = ["2009-2014", "2015-2021", "2022-2026"]
MARKET_ORDER = ["GPW RR", "GPW ASO", "BS ASO"]
DECAY_WINDOWS = [(1, 5), (6, 20), (21, 60), (61, 120)]


def _clean_num(val: Any, ndigits: int = 4) -> float | None:
    """Konwertuje skalar numeryczny na float zgodny ze scislym JSON (NaN/inf -> None)."""
    if val is None:
        return None
    fval = float(val)
    if math.isnan(fval) or math.isinf(fval):
        return None
    return round(fval, ndigits)


def _clean_pval(val: Any) -> float | None:
    """Zachowuje precyzje malych p-value w notacji naukowej zamiast obcinac do 0.0."""
    if val is None:
        return None
    fval = float(val)
    if math.isnan(fval) or math.isinf(fval):
        return None
    return float(f"{fval:.4e}") if 0.0 < abs(fval) < 1e-4 else round(fval, 6)


def _fmt_p(p: float | None) -> str:
    """Formatuje p-value czytelnie dla raportu tekstowego."""
    if p is None:
        return "NA"
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def load_and_prepare_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Wczytuje oba pliki parquet i dodaje zmienne pomocnicze do analizy."""
    dev = pd.read_parquet(DEV_PARQUET).copy()
    cat = pd.read_parquet(CATALYST_PARQUET).copy()

    # 3 okresy stop wyznaczone rokiem debiutu zgodnie ze specyfikacja badania
    dev["okres_3"] = pd.cut(
        dev["rok_debiutu"],
        bins=[2008, 2014, 2021, 2030],
        labels=PERIOD_ORDER,
    ).astype(str)
    dev["ma_finanse"] = dev["fin_aktywa_razem"].notna()
    dev["log_aktywa"] = np.where(dev["fin_aktywa_razem"] > 0, np.log(dev["fin_aktywa_razem"]), np.nan)
    dev["log_nominal"] = np.where(dev["nominal_value"] > 0, np.log(dev["nominal_value"]), np.nan)
    dev["log1p_obr_30d"] = np.log1p(dev["obr_30d"].clip(lower=0))
    dev["is_gpw_rr"] = (dev["rynek_debiut"] == "GPW RR").astype(int)
    dev["is_gpw_aso"] = (dev["rynek_debiut"] == "GPW ASO").astype(int)
    dev["is_wysokie_stopy"] = (dev["rok_debiutu"] >= 2022).astype(int)

    # Filtrowanie dziennych notowan do 439 serii deweloperskich i indeksowanie sesji od debiutu
    cat_dev = cat[cat["isin"].isin(dev["isin"])].sort_values(["isin", "session_date"]).copy()
    cat_dev["sess_idx"] = cat_dev.groupby("isin").cumcount() + 1
    return dev, cat_dev


def _group_profile(df: pd.DataFrame, group_col: str, order: list[str]) -> list[dict[str, Any]]:
    """Buduje tabele przekrojowa liczebnosci i median/srednich dla podanej kolumny grupujacej."""
    total = len(df)
    rows = []
    for label in order:
        sub = df[df[group_col] == label]
        rows.append({
            "grupa": label,
            "n_serii": int(len(sub)),
            "udzial_pct": _clean_num(100.0 * len(sub) / total, 2) if total else None,
            "n_emitentow": int(sub["spolka"].nunique()),
            "n_pln": int((sub["currency"] == "PLN").sum()),
            "n_eur": int((sub["currency"] == "EUR").sum()),
            "dni_tr_30d_med": _clean_num(sub["dni_tr_30d"].median(), 2),
            "dni_tr_30d_sr": _clean_num(sub["dni_tr_30d"].mean(), 2),
            "obr_30d_med": _clean_num(sub["obr_30d"].median(), 2),
            "obr_30d_sr": _clean_num(sub["obr_30d"].mean(), 2),
            "spread_wibor3m_med": _clean_num(sub["spread_vs_wibor3m_szac_pp"].median(), 3),
            "spread_wibor3m_sr": _clean_num(sub["spread_vs_wibor3m_szac_pp"].mean(), 3),
            "sr_kurs_30d_med": _clean_num(sub["sr_kurs_30d"].median(), 3),
            "lata_do_wykupu_med": _clean_num(sub["lata_do_wykupu"].median(), 2),
        })
    return rows


def analyze_sample_characteristics(dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 1: charakterystyka pelnej proby (439) i proby z finansami kwartalnymi (263)."""
    fin = dev[dev["ma_finanse"]].copy()
    fin_pln = fin[fin["currency"] == "PLN"].copy()
    q4_2021_hike = int(
        ((dev["rok_debiutu"] == 2021) & (dev["rezim_stop"].str.contains("podwyzek", na=False))).sum()
    )
    return {
        "pelna_proba": {
            "n_serii": int(len(dev)),
            "n_emitentow": int(dev["spolka"].nunique()),
            "zakres_debiutow": [str(dev["debiut_catalyst"].min()), str(dev["debiut_catalyst"].max())],
            "zakres_notowan_koniec": str(dev["ostatnia_sesja"].max()),
            "n_pln": int((dev["currency"] == "PLN").sum()),
            "n_eur": int((dev["currency"] == "EUR").sum()),
            "uwaga_q4_2021_cykl_podwyzek_w_2015_2021": q4_2021_hike,
            "wg_okresu_stop": _group_profile(dev, "okres_3", PERIOD_ORDER),
            "wg_segmentu_rynku": _group_profile(dev, "rynek_debiut", MARKET_ORDER),
        },
        "proba_z_finansami": {
            "n_serii": int(len(fin)),
            "n_emitentow": int(fin["spolka"].nunique()),
            "n_pln": int(len(fin_pln)),
            "n_emitentow_pln": int(fin_pln["spolka"].nunique()),
            "n_eur": int((fin["currency"] == "EUR").sum()),
            "wg_okresu_stop": _group_profile(fin, "okres_3", PERIOD_ORDER),
            "wg_segmentu_rynku": _group_profile(fin, "rynek_debiut", MARKET_ORDER),
        },
    }


def _mann_whitney_test(
    s1: pd.Series,
    s2: pd.Series,
    label1: str,
    label2: str,
    variable: str,
) -> dict[str, Any]:
    """Wykonuje dwustronny test Manna-Whitneya U i oblicza efekt rank-biserial r."""
    x = pd.to_numeric(s1, errors="coerce").dropna()
    y = pd.to_numeric(s2, errors="coerce").dropna()
    n1, n2 = int(len(x)), int(len(y))
    if n1 == 0 or n2 == 0:
        return {"zmienna": variable, "blad": "Brak obserwacji w jednej z grup"}
    u_stat, p_val = stats.mannwhitneyu(x, y, alternative="two-sided")
    # Rank-biserial correlation: r = 2*U/(n1*n2) - 1 (dodatnie -> grupa 1 > grupa 2)
    rank_biserial = (2.0 * u_stat) / (n1 * n2) - 1.0
    med1, med2 = float(x.median()), float(y.median())
    return {
        "zmienna": variable,
        "grupa_1": label1,
        "grupa_2": label2,
        "n_1": n1,
        "n_2": n2,
        "mediana_1": _clean_num(med1, 4),
        "mediana_2": _clean_num(med2, 4),
        "roznica_median_2_minus_1": _clean_num(med2 - med1, 4),
        "srednia_1": _clean_num(x.mean(), 4),
        "srednia_2": _clean_num(y.mean(), 4),
        "u_stat": _clean_num(u_stat, 2),
        "p_value": _clean_pval(p_val),
        "rank_biserial_r": _clean_num(rank_biserial, 4),
    }


def analyze_mann_whitney_tests(dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 2: testy Manna-Whitneya U (rezimy stop, zabezpieczenie, segmenty rynku)."""
    # 2a. 2015-2021 vs 2022-2026
    g_low = dev[dev["okres_3"] == "2015-2021"]
    g_high = dev[dev["okres_3"] == "2022-2026"]
    rate_vars = ["dni_tr_30d", "obr_30d", "spread_vs_wibor3m_szac_pp", "sr_kurs_30d"]
    res_rates = [
        _mann_whitney_test(g_low[v], g_high[v], "2015-2021", "2022-2026", v)
        for v in rate_vars
    ]

    # 2b. Zabezpieczone (TAK) vs niezabezpieczone (NIE) + test selekcji ryzyka
    g_sec = dev[dev["zabezpieczenie_obl"] == "TAK"]
    g_unsec = dev[dev["zabezpieczenie_obl"] == "NIE"]
    sec_vars = [
        "marza_kontrakt_pp",
        "spread_vs_wibor3m_szac_pp",
        "sr_kurs_30d",
        "dni_tr_30d",
        "log_aktywa",
        "fin_aktywa_razem",
        "fin_nd_z_leas_do_kw",
    ]
    res_sec = [
        _mann_whitney_test(g_unsec[v], g_sec[v], "NIE", "TAK", v)
        for v in sec_vars
    ]

    # 2c. Segmenty rynku (GPW RR vs GPW ASO vs BS ASO) + Kruskal-Wallis
    seg_pairs = [("GPW RR", "GPW ASO"), ("GPW RR", "BS ASO"), ("GPW ASO", "BS ASO")]
    seg_tests: list[dict[str, Any]] = []
    kw_tests: list[dict[str, Any]] = []
    for var in ["dni_tr_30d", "obr_30d"]:
        groups = [dev[dev["rynek_debiut"] == m][var].dropna() for m in MARKET_ORDER]
        h_stat, p_kw = stats.kruskal(*groups)
        kw_tests.append({
            "zmienna": var,
            "kruskal_h": _clean_num(h_stat, 3),
            "p_value": _clean_pval(p_kw),
        })
        for m1, m2 in seg_pairs:
            seg_tests.append(
                _mann_whitney_test(
                    dev[dev["rynek_debiut"] == m1][var],
                    dev[dev["rynek_debiut"] == m2][var],
                    m1,
                    m2,
                    var,
                )
            )

    return {
        "okresy_2015_2021_vs_2022_2026": res_rates,
        "zabezpieczenie_tak_vs_nie": res_sec,
        "segmenty_rynku_kruskal_wallis": kw_tests,
        "segmenty_rynku_pary_mw": seg_tests,
    }


def _compute_decay_panel(cat_sub: pd.DataFrame) -> pd.DataFrame:
    """Oblicza srednia dzienna liczbe transakcji i obrotu dla kazdej serii i okna sesji."""
    parts = []
    for lo, hi in DECAY_WINDOWS:
        win = cat_sub[(cat_sub["sess_idx"] >= lo) & (cat_sub["sess_idx"] <= hi)]
        agg = win.groupby("isin").agg(
            sr_dzienna_l_tr=("trades_count", "mean"),
            sr_dzienny_obr=("turnover_value_thous", "mean"),
            odsetek_dni_z_tr=("trades_count", lambda s: float((s > 0).mean() * 100.0)),
            n_sesji_w_oknie=("session_date", "count"),
        )
        agg["okno"] = f"{lo}-{hi}"
        parts.append(agg.reset_index())
    return pd.concat(parts, ignore_index=True)


def _summarize_decay_subset(panel: pd.DataFrame, isin_filter: set[str] | None = None) -> dict[str, Any]:
    """Agreguje krzywa wygasania i wykonuje sparowany test Wilcoxona (1-5 vs 21-60)."""
    sub = panel if isin_filter is None else panel[panel["isin"].isin(isin_filter)]
    window_rows = []
    for lo, hi in DECAY_WINDOWS:
        label = f"{lo}-{hi}"
        w = sub[sub["okno"] == label]
        window_rows.append({
            "okno_sesji": label,
            "n_serii": int(w["isin"].nunique()),
            "l_tr_dziennie_sr": _clean_num(w["sr_dzienna_l_tr"].mean(), 4),
            "l_tr_dziennie_med": _clean_num(w["sr_dzienna_l_tr"].median(), 4),
            "l_tr_dziennie_q75": _clean_num(w["sr_dzienna_l_tr"].quantile(0.75), 4),
            "obr_dziennie_tys_sr": _clean_num(w["sr_dzienny_obr"].mean(), 3),
            "obr_dziennie_tys_med": _clean_num(w["sr_dzienny_obr"].median(), 4),
            "obr_dziennie_tys_q75": _clean_num(w["sr_dzienny_obr"].quantile(0.75), 3),
            "odsetek_dni_z_tr_sr": _clean_num(w["odsetek_dni_z_tr"].mean(), 2),
        })

    # Sparowany test Wilcoxona (1-5 vs 21-60) na seriach obecnych w obu oknach
    w1 = sub[sub["okno"] == "1-5"].set_index("isin")
    w3 = sub[sub["okno"] == "21-60"].set_index("isin")
    common = w1.index.intersection(w3.index)
    wilcoxon_res = {}
    for metric in ["sr_dzienna_l_tr", "sr_dzienny_obr"]:
        v1 = w1.loc[common, metric]
        v3 = w3.loc[common, metric]
        diff = v3 - v1
        n_nonzero = int((diff != 0).sum())
        if n_nonzero > 0:
            w_stat, p_val = stats.wilcoxon(v1, v3, zero_method="wilcox", alternative="two-sided")
        else:
            w_stat, p_val = np.nan, np.nan
        wilcoxon_res[metric] = {
            "n_par": int(len(common)),
            "n_niezerowych_roznic": n_nonzero,
            "mediana_1_5": _clean_num(v1.median(), 4),
            "mediana_21_60": _clean_num(v3.median(), 4),
            "srednia_1_5": _clean_num(v1.mean(), 4),
            "srednia_21_60": _clean_num(v3.mean(), 4),
            "udzial_spadkow_w_niezerowych_pct": _clean_num(
                100.0 * float((diff < 0).sum()) / n_nonzero, 2
            ) if n_nonzero else None,
            "wilcoxon_stat": _clean_num(w_stat, 2),
            "p_value": _clean_pval(p_val),
        }

    return {"okna": window_rows, "wilcoxon_1_5_vs_21_60": wilcoxon_res}


def analyze_liquidity_decay(dev: pd.DataFrame, cat_dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 3: krzywa wygasania plynnosci po debiucie (wszystkie, aktywne 60d i GPW RR)."""
    panel = _compute_decay_panel(cat_dev)
    active_60d = set(dev.loc[dev["l_tr_60d"] > 0, "isin"])
    gpw_rr_isins = set(dev.loc[dev["rynek_debiut"] == "GPW RR", "isin"])
    return {
        "wszystkie_serie": _summarize_decay_subset(panel),
        "serie_aktywne_w_60d": _summarize_decay_subset(panel, active_60d),
        "tylko_gpw_rr": _summarize_decay_subset(panel, gpw_rr_isins),
    }


def _fit_clustered_ols(
    df: pd.DataFrame,
    y_col: str,
    x_cols: list[str],
    cluster_col: str = "spolka",
) -> dict[str, Any]:
    """Estymuje OLS z bledami odpornymi klastrowanymi po emitencie oraz liczy VIF."""
    data = df[[y_col, cluster_col] + x_cols].dropna().copy()
    x_valid = [c for c in x_cols if data[c].nunique() > 1]
    dropped_collinear: list[str] = [c for c in x_cols if c not in x_valid]

    # Eliminacja pulapki zmiennych zero-jedynkowych (np. brak BS ASO w podprobie 2022-2026)
    if "is_gpw_rr" in x_valid and "is_gpw_aso" in x_valid:
        if (data["is_gpw_rr"] + data["is_gpw_aso"] == 1).all():
            x_valid.remove("is_gpw_aso")
            dropped_collinear.append("is_gpw_aso (brak BS ASO -> GPW ASO jako baza)")

    X = sm.add_constant(data[x_valid], has_constant="add")
    model = sm.OLS(data[y_col], X).fit(
        cov_type="cluster",
        cov_kwds={"groups": data[cluster_col]},
    )

    # VIF liczony na macierzy ze stala (standardowa formula 1 / (1 - R^2_j))
    vifs: dict[str, float | None] = {}
    if len(x_valid) > 1:
        x_mat = X.values
        for idx, col in enumerate(X.columns):
            if col != "const":
                vifs[col] = _clean_num(variance_inflation_factor(x_mat, idx), 2)

    ci = model.conf_int()
    coefs = {}
    for var in model.params.index:
        coefs[var] = {
            "coef": _clean_num(model.params[var], 4),
            "se_cluster": _clean_num(model.bse[var], 4),
            "t_stat": _clean_num(model.tvalues[var], 3),
            "p_value": _clean_pval(model.pvalues[var]),
            "ci_low": _clean_num(ci.loc[var, 0], 4),
            "ci_high": _clean_num(ci.loc[var, 1], 4),
            "vif": vifs.get(var),
        }

    return {
        "y": y_col,
        "n_obs": int(model.nobs),
        "n_klastrow": int(data[cluster_col].nunique()),
        "r2": _clean_num(model.rsquared, 4),
        "adj_r2": _clean_num(model.rsquared_adj, 4),
        "f_stat": _clean_num(model.fvalue, 3),
        "f_pvalue": _clean_pval(model.f_pvalue),
        "max_vif": max((v for v in vifs.values() if v is not None), default=None),
        "pominiete_kolinearne": dropped_collinear,
        "parametry": coefs,
    }


def analyze_regressions(dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 4: wielowymiarowe modele OLS (klastrowane po spolce) na probie PLN z finansami."""
    fp = dev[(dev["currency"] == "PLN") & (dev["ma_finanse"])].copy()
    sub_low = fp[fp["okres_3"] == "2015-2021"]
    sub_high = fp[fp["okres_3"] == "2022-2026"]

    m1_base = [
        "log_aktywa",
        "fin_pokrycie_odsetek_ebitda",
        "fin_roa_ltm_pct",
        "fin_plynnosc_biezaca",
        "lata_do_wykupu",
        "hpi_real_yoy_pct",
        "is_gpw_rr",
    ]
    m1_kw_full = ["log_aktywa", "fin_nd_z_leas_do_kw"] + m1_base[1:] + ["is_wysokie_stopy"]
    m1_kw_sub = ["log_aktywa", "fin_nd_z_leas_do_kw"] + m1_base[1:]
    m1_eb_full = ["log_aktywa", "fin_nd_z_leas_do_ebitda"] + m1_base[1:] + ["is_wysokie_stopy"]
    m1_eb_sub = ["log_aktywa", "fin_nd_z_leas_do_ebitda"] + m1_base[1:]

    m1_all_full = [
        "log_aktywa",
        "fin_nd_z_leas_do_kw",
        "fin_zadluzenie_ogolne_pct",
        "fin_roa_ltm_pct",
        "lata_do_wykupu",
        "hpi_real_yoy_pct",
        "is_gpw_rr",
        "is_wysokie_stopy",
    ]
    m1_all_sub = [c for c in m1_all_full if c != "is_wysokie_stopy"]

    m2_full = [
        "is_gpw_rr",
        "is_gpw_aso",
        "log_nominal",
        "is_wysokie_stopy",
        "log_aktywa",
        "spread_vs_wibor3m_szac_pp",
    ]
    m2_sub = [c for c in m2_full if c != "is_wysokie_stopy"]

    m3_full = [
        "fin_nd_z_leas_do_kw",
        "fin_zadluzenie_ogolne_pct",
        "log_aktywa",
        "spread_vs_wibor3m_szac_pp",
        "is_wysokie_stopy",
    ]
    m3_sub = [c for c in m3_full if c != "is_wysokie_stopy"]

    return {
        "proba_regresyjna_info": {
            "n_pln_z_finansami": int(len(fp)),
            "n_emitentow": int(fp["spolka"].nunique()),
            "wykluczony_emitent_tylko_eur": sorted(
                set(dev.loc[dev["ma_finanse"], "spolka"]) - set(fp["spolka"])
            ),
            "n_2015_2021": int(len(sub_low)),
            "n_2022_2026": int(len(sub_high)),
        },
        "model_1_spread_nd_kw": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "spread_vs_wibor3m_szac_pp", m1_kw_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "spread_vs_wibor3m_szac_pp", m1_kw_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "spread_vs_wibor3m_szac_pp", m1_kw_sub),
        },
        "model_1_spread_nd_ebitda": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "spread_vs_wibor3m_szac_pp", m1_eb_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "spread_vs_wibor3m_szac_pp", m1_eb_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "spread_vs_wibor3m_szac_pp", m1_eb_sub),
        },
        "model_1_rozszerzony_gpw_i_niegieldowe": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "spread_vs_wibor3m_szac_pp", m1_all_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "spread_vs_wibor3m_szac_pp", m1_all_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "spread_vs_wibor3m_szac_pp", m1_all_sub),
        },
        "model_2_plynnosc_log1p_obr30d": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "log1p_obr_30d", m2_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "log1p_obr_30d", m2_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "log1p_obr_30d", m2_sub),
        },
        "model_2_plynnosc_dni_tr_30d": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "dni_tr_30d", m2_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "dni_tr_30d", m2_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "dni_tr_30d", m2_sub),
        },
        "model_3_kurs_odchylenie_od_100": {
            "pelna_2009_2026": _fit_clustered_ols(fp, "odchylenie_od_100_30d", m3_full),
            "niskie_stopy_2015_2021": _fit_clustered_ols(sub_low, "odchylenie_od_100_30d", m3_sub),
            "wysokie_stopy_2022_2026": _fit_clustered_ols(sub_high, "odchylenie_od_100_30d", m3_sub),
        },
    }


def analyze_ghelamco_validation(dev: pd.DataFrame, cat_dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 5: test walidacyjny serii Ghelamco (<80%) vs zdrowe emisje 2022-2026."""
    d22 = dev[dev["rok_debiutu"] >= 2022].copy()
    ghe_dist = d22[(d22["spolka"] == "Ghelamco Invest") & (d22["distress_ponizej_80"])].copy()
    healthy = d22[~d22["distress_ponizej_80"]].copy()

    # Czas od debiutu do pierwszego spadku kursu ponizej 80%
    c_ghe = cat_dev[cat_dev["isin"].isin(ghe_dist["isin"])].copy()
    below80 = c_ghe[c_ghe["close_price_pct"] < 80.0]
    timeline = below80.groupby("isin").agg(
        pierwszy_spadek_ponizej_80=("session_date", "min"),
        sesja_pierwszego_spadku=("sess_idx", "min"),
        liczba_sesji_ponizej_80=("session_date", "count"),
        min_kurs=("close_price_pct", "min"),
    ).reset_index()

    ghe_detail = ghe_dist[
        [
            "isin", "ticker", "debiut_catalyst", "currency", "rynek_debiut",
            "spread_vs_wibor3m_szac_pp", "marza_kontrakt_pp", "sr_kurs_30d",
            "odchylenie_od_100_30d", "dni_tr_30d", "obr_30d", "min_kurs_calosc",
        ]
    ].merge(timeline, on="isin", how="left")

    compare_vars = [
        "spread_vs_wibor3m_szac_pp",
        "marza_kontrakt_pp",
        "sr_kurs_30d",
        "odchylenie_od_100_30d",
        "dni_tr_30d",
        "obr_30d",
        "min_kurs_calosc",
    ]
    mw_tests = [
        _mann_whitney_test(healthy[v], ghe_dist[v], "Zdrowe_2022_2026", "Ghelamco_distress", v)
        for v in compare_vars
    ]

    return {
        "n_ghelamco_distress": int(len(ghe_dist)),
        "n_ghelamco_distress_pln": int((ghe_dist["currency"] == "PLN").sum()),
        "n_zdrowe_2022_2026": int(len(healthy)),
        "n_zdrowe_2022_2026_bez_ghelamco": int((healthy["spolka"] != "Ghelamco Invest").sum()),
        "uwaga_brak_biznesradar_ghelamco": bool(ghe_dist["ma_finanse"].sum() == 0),
        "mediana_sesji_do_spadku_ponizej_80": _clean_num(ghe_detail["sesja_pierwszego_spadku"].median(), 1),
        "min_sesji_do_spadku_ponizej_80": _clean_num(ghe_detail["sesja_pierwszego_spadku"].min(), 0),
        "zakres_dat_pierwszego_spadku": [
            str(ghe_detail["pierwszy_spadek_ponizej_80"].min()),
            str(ghe_detail["pierwszy_spadek_ponizej_80"].max()),
        ],
        "testy_mw_zdrowe_vs_ghelamco": mw_tests,
        "szczegoly_serii_ghelamco": [
            {k: (_clean_num(v, 3) if isinstance(v, (int, float, np.number)) else v) for k, v in rec.items()}
            for rec in ghe_detail.to_dict(orient="records")
        ],
    }


def _spearman_row(df: pd.DataFrame, x: str, y: str) -> dict[str, Any]:
    sub = df[[x, y]].dropna()
    if len(sub) < 5 or sub[x].nunique() < 2 or sub[y].nunique() < 2:
        return {"x": x, "y": y, "n": int(len(sub)), "r": None, "p_value": None}
    r, p = stats.spearmanr(sub[x], sub[y])
    return {"x": x, "y": y, "n": int(len(sub)), "r": _clean_num(r, 4), "p_value": _clean_pval(p)}


def analyze_covenants_and_slack(dev: pd.DataFrame) -> dict[str, Any]:
    """Sekcja 6: statystyki kowenantow, zapasu bezpieczenstwa (financial slack), zabezpieczen 276 serii i fundamentow Ghelamco."""
    desc = {}
    for col in ["prog_kowenantu_nd_kw", "zapas_kowenantu_nd_kw", "prog_zadl_ogolne_pct", "zapas_zadl_ogolne_pp"]:
        s = dev[col].dropna()
        desc[col] = {
            "n": int(len(s)),
            "mediana": _clean_num(s.median(), 3),
            "q25": _clean_num(s.quantile(0.25), 3),
            "q75": _clean_num(s.quantile(0.75), 3),
            "iqr": _clean_num(s.quantile(0.75) - s.quantile(0.25), 3),
            "min": _clean_num(s.min(), 3),
            "max": _clean_num(s.max(), 3),
            "n_ponizej_zera": int((s < 0).sum()),
            "odsetek_ponizej_zera_pct": _clean_num(100.0 * float((s < 0).sum()) / len(s), 2) if len(s) else None,
        }

    pln = dev[dev["currency"] == "PLN"].copy()
    spearman_tests = []
    for x in ["zapas_kowenantu_nd_kw", "zapas_zadl_ogolne_pp", "prog_kowenantu_nd_kw", "zabezpieczenie_0_1"]:
        for y in ["spread_vs_wibor3m_szac_pp", "marza_kontrakt_pp", "dni_tr_30d", "sr_kurs_30d"]:
            spearman_tests.append(_spearman_row(pln, x, y))

    # Pelny test zabezpieczenia_0_1 (276 serii)
    sec0 = dev[dev["zabezpieczenie_0_1"] == 0.0]
    sec1 = dev[dev["zabezpieczenie_0_1"] == 1.0]
    mw_sec_full = [
        _mann_whitney_test(sec0[v], sec1[v], "NIE_pelne", "TAK_pelne", v)
        for v in [
            "spread_vs_wibor3m_szac_pp", "marza_kontrakt_pp", "dni_tr_30d",
            "sr_kurs_30d", "log_aktywa", "fin_nd_z_leas_do_kw", "fin_zadluzenie_ogolne_pct",
        ]
    ]

    # Fundamenty Ghelamco w 2022-2026 vs reszta rynku
    d22 = dev[(dev["rok_debiutu"] >= 2022) & dev["fin_aktywa_razem"].notna()].copy()
    ghe22 = d22[d22["spolka"] == "Ghelamco Invest"]
    oth22 = d22[d22["spolka"] != "Ghelamco Invest"]
    ghe_fin = {
        "n_ghe_2022_2026_z_fin": int(len(ghe22)),
        "ghe_zadl_ogolne_med": _clean_num(ghe22["fin_zadluzenie_ogolne_pct"].median(), 2),
        "inne_zadl_ogolne_med": _clean_num(oth22["fin_zadluzenie_ogolne_pct"].median(), 2),
        "ghe_zapas_zadl_og_med_pp": _clean_num(ghe22["zapas_zadl_ogolne_pp"].median(), 2),
        "ghe_nd_kw_med": _clean_num(ghe22["fin_nd_z_leas_do_kw"].median(), 3),
        "inne_nd_kw_med": _clean_num(oth22["fin_nd_z_leas_do_kw"].median(), 3),
        "mw_zadluzenie_ogolne": _mann_whitney_test(oth22["fin_zadluzenie_ogolne_pct"], ghe22["fin_zadluzenie_ogolne_pct"], "Zdrowe_2022_2026", "Ghelamco_2022_2026", "fin_zadluzenie_ogolne_pct"),
        "mw_nd_kw": _mann_whitney_test(oth22["fin_nd_z_leas_do_kw"], ghe22["fin_nd_z_leas_do_kw"], "Zdrowe_2022_2026", "Ghelamco_2022_2026", "fin_nd_z_leas_do_kw"),
    }

    return {
        "statystyki_opisowe": desc,
        "korelacje_spearman_pln": spearman_tests,
        "mw_zabezpieczenie_0_1_pelne": mw_sec_full,
        "ghelamco_fundamenty_vs_rynek": ghe_fin,
    }


def _print_report(res: dict[str, Any]) -> None:
    """Wypisuje zwiezly, czytelny raport wynikow na stdout."""
    s1 = res["sekcja_1_charakterystyka"]
    print("=== 1. CHARAKTERYSTYKA PROBY ===")
    print(
        f"Pelna: n={s1['pelna_proba']['n_serii']} ({s1['pelna_proba']['n_emitentow']} emitentow, "
        f"PLN={s1['pelna_proba']['n_pln']}, EUR={s1['pelna_proba']['n_eur']})"
    )
    for row in s1["pelna_proba"]["wg_okresu_stop"]:
        print(
            f"  [Okres {row['grupa']}] n={row['n_serii']:3d} ({row['udzial_pct']:5.1f}%), "
            f"em={row['n_emitentow']:2d}, spread_med={row['spread_wibor3m_med']}, "
            f"dni30_med={row['dni_tr_30d_med']}, obr30_med={row['obr_30d_med']}"
        )
    print(
        f"Z finansami Q: n={s1['proba_z_finansami']['n_serii']} "
        f"({s1['proba_z_finansami']['n_emitentow']} emitentow, PLN={s1['proba_z_finansami']['n_pln']})"
    )
    for row in s1["pelna_proba"]["wg_segmentu_rynku"]:
        print(
            f"  [Rynek {row['grupa']:7s}] n={row['n_serii']:3d} ({row['udzial_pct']:5.1f}%), "
            f"dni30_med={row['dni_tr_30d_med']}, obr30_med={row['obr_30d_med']}"
        )

    print("\n=== 2. TESTY MANNA-WHITNEYA U ===")
    s2 = res["sekcja_2_mann_whitney"]
    for label, block in [
        ("2015-2021 vs 2022-2026", s2["okresy_2015_2021_vs_2022_2026"]),
        ("Zabezpieczenie NIE vs TAK", s2["zabezpieczenie_tak_vs_nie"]),
        ("Segmenty rynku (pary)", s2["segmenty_rynku_pary_mw"]),
    ]:
        print(f"--- {label} ---")
        for r in block:
            print(
                f"  {r['zmienna']:26s} | {r['grupa_1']}({r['n_1']}) med={r['mediana_1']} vs "
                f"{r['grupa_2']}({r['n_2']}) med={r['mediana_2']} | U={r['u_stat']} p={_fmt_p(r['p_value'])}"
            )

    print("\n=== 3. KRZYWA WYGASANIA PLYNNOSCI ===")
    for k in ["wszystkie_serie", "serie_aktywne_w_60d", "tylko_gpw_rr"]:
        blk = res["sekcja_3_wygasanie_plynnosci"][k]
        print(f"--- {k} ---")
        for w in blk["okna"]:
            print(
                f"  {w['okno_sesji']:6s} (n={w['n_serii']:3d}): tr_sr={w['l_tr_dziennie_sr']:.3f} "
                f"tr_med={w['l_tr_dziennie_med']:.3f} | obr_sr={w['obr_dziennie_tys_sr']:.2f} "
                f"obr_med={w['obr_dziennie_tys_med']:.3f}"
            )
        wt = blk["wilcoxon_1_5_vs_21_60"]["sr_dzienna_l_tr"]
        wo = blk["wilcoxon_1_5_vs_21_60"]["sr_dzienny_obr"]
        print(
            f"  Wilcoxon 1-5 vs 21-60: tr W={wt['wilcoxon_stat']} p={_fmt_p(wt['p_value'])} "
            f"(spadki={wt['udzial_spadkow_w_niezerowych_pct']}%); "
            f"obr W={wo['wilcoxon_stat']} p={_fmt_p(wo['p_value'])} "
            f"(spadki={wo['udzial_spadkow_w_niezerowych_pct']}%)"
        )

    print("\n=== 4. REGRESJE OLS (KLASTROWANE PO SPOLCE) ===")
    s4 = res["sekcja_4_regresje_ols"]
    for mkey in [
        "model_1_spread_nd_kw",
        "model_1_spread_nd_ebitda",
        "model_1_rozszerzony_gpw_i_niegieldowe",
        "model_2_plynnosc_log1p_obr30d",
        "model_2_plynnosc_dni_tr_30d",
        "model_3_kurs_odchylenie_od_100",
    ]:
        print(f"--- {mkey} ---")
        for pkey, mod in s4[mkey].items():
            sig = [
                f"{v}={d['coef']} (p={_fmt_p(d['p_value'])})"
                for v, d in mod["parametry"].items()
                if v != "const" and d["p_value"] is not None and d["p_value"] < 0.10
            ]
            print(
                f"  {pkey:23s}: n={mod['n_obs']:3d}, cl={mod['n_klastrow']:2d}, "
                f"R2={mod['r2']:.3f}, adjR2={mod['adj_r2']:.3f}, maxVIF={mod['max_vif']} | "
                f"istotne(p<0.1): {', '.join(sig) if sig else 'brak'}"
            )

    print("\n=== 5. WALIDACJA GHELAMCO (<80%) VS ZDROWE 2022-2026 ===")
    s5 = res["sekcja_5_walidacja_ghelamco"]
    print(
        f"Ghelamco<80%: n={s5['n_ghelamco_distress']} vs Zdrowe 2022-2026: n={s5['n_zdrowe_2022_2026']} | "
        f"mediana sesji do <80%: {s5['mediana_sesji_do_spadku_ponizej_80']} "
        f"(daty: {s5['zakres_dat_pierwszego_spadku'][0]} - {s5['zakres_dat_pierwszego_spadku'][1]})"
    )
    for r in s5["testy_mw_zdrowe_vs_ghelamco"]:
        print(
            f"  {r['zmienna']:26s} | Zdrowe({r['n_1']}) med={r['mediana_1']} vs "
            f"GHE({r['n_2']}) med={r['mediana_2']} | U={r['u_stat']} p={_fmt_p(r['p_value'])}"
        )


def main() -> None:
    dev, cat_dev = load_and_prepare_data()
    results = {
        "metadane": {
            "zrodlo_deweloperzy": str(DEV_PARQUET.name),
            "zrodlo_catalyst": str(CATALYST_PARQUET.name),
            "n_serii_deweloperow": int(len(dev)),
            "n_wierszy_dziennych_deweloperow": int(len(cat_dev)),
        },
        "sekcja_1_charakterystyka": analyze_sample_characteristics(dev),
        "sekcja_2_mann_whitney": analyze_mann_whitney_tests(dev),
        "sekcja_3_wygasanie_plynnosci": analyze_liquidity_decay(dev, cat_dev),
        "sekcja_4_regresje_ols": analyze_regressions(dev),
        "sekcja_5_walidacja_ghelamco": analyze_ghelamco_validation(dev, cat_dev),
        "sekcja_6_kowenanty_i_slack": analyze_covenants_and_slack(dev),
    }

    OUT_JSON.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    _print_report(results)
    s6 = results["sekcja_6_kowenanty_i_slack"]
    print("\n=== 6. KOWENANTY, SLACK I PELNE ZABEZPIECZENIE (276 SERII) ===")
    for k, d_stat in s6["statystyki_opisowe"].items():
        print(f"  {k:24s}: n={d_stat['n']:3d}, med={d_stat['mediana']}, IQR={d_stat['iqr']}, min={d_stat['min']}, max={d_stat['max']}, <0={d_stat['n_ponizej_zera']} ({d_stat['odsetek_ponizej_zera_pct']}%)")
    print("  --- MW zabezpieczenie_0_1 (NIE vs TAK) ---")
    for r in s6["mw_zabezpieczenie_0_1_pelne"]:
        print(f"    {r['zmienna']:26s} | NIE({r['n_1']}) med={r['mediana_1']} vs TAK({r['n_2']}) med={r['mediana_2']} | U={r['u_stat']} p={_fmt_p(r['p_value'])}")
    print("  --- Spearman slack/kowenanty (PLN) ---")
    for r in s6["korelacje_spearman_pln"]:
        if r["p_value"] is not None and r["p_value"] < 0.15:
            print(f"    {r['x']:24s} -> {r['y']:26s}: r={r['r']:+.4f}, p={_fmt_p(r['p_value'])} (n={r['n']})")
    gf = s6["ghelamco_fundamenty_vs_rynek"]
    print(f"  --- Ghelamco fundamenty 2022-2026 (n={gf['n_ghe_2022_2026_z_fin']}) ---")
    print(f"    zadl_ogolne: GHE med={gf['ghe_zadl_ogolne_med']}% vs inne med={gf['inne_zadl_ogolne_med']}% (p={_fmt_p(gf['mw_zadluzenie_ogolne']['p_value'])}) | zapas do 70%: {gf['ghe_zapas_zadl_og_med_pp']} pp")
    print(f"    ND/KW: GHE med={gf['ghe_nd_kw_med']} vs inne med={gf['inne_nd_kw_med']} (p={_fmt_p(gf['mw_nd_kw']['p_value'])})")
    print(f"\nZapisano pelne wyniki do: {OUT_JSON}")


if __name__ == "__main__":
    main()
