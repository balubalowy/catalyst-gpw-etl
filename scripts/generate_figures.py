"""
Publication-grade figures for the GPW Catalyst real-estate developer bond study.

Generates 6 minimalist serif figures (300 DPI PNG) in Polish (pl/) and/or
English (en/) matching economics & finance journal conventions: clean axes,
classic boxplots/scatter/line plots, and minimal in-plot annotations.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.dates as mdates
from matplotlib.patches import Patch
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


C_INK = "#111827"
C_NAVY = "#1D4E89"
C_RED = "#A63429"
C_OCHRE = "#B5651D"
C_GRAY = "#4B5563"
C_GRID = "#D1D5DB"
C_BAND = "#F3F4F6"

TEXTS = {
    "en": {
        "fig0_a_title": "Panel A: Annual series debuts and WIBOR 3M",
        "fig0_a_ylabel": "New series per year",
        "fig0_a_rylabel": "WIBOR 3M (%)",
        "fig0_leg_n": "Series debuts (left)",
        "fig0_leg_wb": "Median WIBOR 3M (right)",
        "fig0_b_title": "Panel B: Primary spread over WIBOR 3M and 30-day activity",
        "fig0_b_ylabel": "Primary spread (pp)",
        "fig0_b_rylabel": "Median active days in 30d",
        "fig0_leg_iqr": "Spread IQR (Q25-Q75)",
        "fig0_leg_sp": "Median spread (left)",
        "fig0_leg_tr": "Median active days 30d (right)",
        "fig1_a_title": "Panel A: Primary spread vs. pre-debut leverage",
        "fig1_a_xlabel": "Pre-debut Net Debt (incl. IFRS 16) / Equity",
        "fig1_a_ylabel": "Estimated spread vs. WIBOR 3M (pp)",
        "fig1_a_low": "2015-2021 (n = 91)",
        "fig1_a_high": "2022-2026 (n = 88)",
        "fig1_b_title": "Panel B: Clustered OLS coefficients (95% CI)",
        "fig1_b_xlabel": "Marginal effect on spread (pp)",
        "fig1_b_low": "2015-2021 (14 clusters)",
        "fig1_b_high": "2022-2026 (14 clusters)",
        "fig1_vars": [("fin_plynnosc_biezaca", "Current ratio"), ("fin_nd_z_leas_do_kw", "Net Debt / Equity\n(incl. IFRS 16)"), ("log_aktywa", "Log(Total assets)")],
        "fig2_a_title": "Panel A: Primary spreads and margins by collateral",
        "fig2_a_ylabel": "Percentage points over WIBOR (pp)",
        "fig2_x1": "Est. spread vs. WIBOR 3M",
        "fig2_x2": "Contractual margin",
        "fig2_unsec": "Unsecured",
        "fig2_sec": "Secured",
        "fig2_b_title": "Panel B: Pre-debut Net Debt (IFRS 16) / Equity",
        "fig2_b_xlabel": "Collateral status",
        "fig2_b_ylabel": "Net Debt (incl. IFRS 16) / Equity",
        "fig3_a_title": "Panel A: Zero-trade session share after debut",
        "fig3_a_ylabel": "Mean zero-trade sessions (%)",
        "fig3_wins": ["Sessions\n1-5", "Sessions\n6-20", "Sessions\n21-60", "Sessions\n61-120"],
        "fig3_b_title": "Panel B: Median active days in first 30 sessions",
        "fig3_b_xlabel": "Median sessions with >= 1 trade (out of 30)",
        "fig3_cats": [
            "Period: 2009-2014",
            "Period: 2015-2021",
            "Period: 2022-2026",
            "Venue: BS ASO",
            "Venue: GPW ASO",
            "Venue: GPW RR",
        ],
        "fig4_a_title": "Panel A: Total-debt covenant slack vs. contractual margin",
        "fig4_a_xlabel": "Raw balance-sheet slack (Limit minus Liabilities/Assets, pp)",
        "fig4_a_ylabel": "Contractual margin over WIBOR (pp)",
        "fig4_leg_pos": "Positive raw slack (n = {n})",
        "fig4_leg_neg": "Carve-out anomaly < 0 pp (n = {n})",
        "fig4_b_title": "Panel B: Daily secondary clean prices (2023-2026)",
        "fig4_b_xlabel": "Trading session date",
        "fig4_b_ylabel": "Clean price (% of par)",
        "fig4_leg_hlth": "Healthy 2022-2026 peers median (n = {n})",
        "fig4_leg_dist": "Ghelamco Invest median (n = {n})",
        "fig4_leg_thr": "80% distress threshold",
        "fig5_title": "Issuer median pre-debut leverage vs. primary spread (24 developers)",
        "fig5_xlabel": "Issuer median pre-debut Net Debt (incl. IFRS 16) / Equity",
        "fig5_ylabel": "Issuer median primary spread vs. WIBOR 3M (pp)",
        "fig5_leg_gpw": "GPW-listed issuer (15)",
        "fig5_leg_ngpw": "Non-listed / delisted issuer (9)",
    },
    "pl": {
        "fig0_a_title": "Panel A: Roczna liczba debiutów oraz stawka WIBOR 3M",
        "fig0_a_ylabel": "Liczba nowych serii w roku",
        "fig0_a_rylabel": "WIBOR 3M (%)",
        "fig0_leg_n": "Liczba debiutów (lewa)",
        "fig0_leg_wb": "Mediana WIBOR 3M (prawa)",
        "fig0_b_title": "Panel B: Spread pierwotny ponad WIBOR 3M i aktywność w 30 sesji",
        "fig0_b_ylabel": "Spread pierwotny (p.p.)",
        "fig0_b_rylabel": "Mediana aktywnych dni w 30d",
        "fig0_leg_iqr": "Rozstęp IQR spreadu (Q25-Q75)",
        "fig0_leg_sp": "Mediana spreadu (lewa)",
        "fig0_leg_tr": "Mediana aktywnych dni 30d (prawa)",
        "fig1_a_title": "Panel A: Spread pierwotny vs dźwignia przed debiutem",
        "fig1_a_xlabel": "Przeddebiutowy Dług Netto (z MSSF 16) / Kapitał Własny",
        "fig1_a_ylabel": "Szacowany spread vs WIBOR 3M (p.p.)",
        "fig1_a_low": "2015-2021 (n = 91)",
        "fig1_a_high": "2022-2026 (n = 88)",
        "fig1_b_title": "Panel B: Współczynniki OLS (95% CI, klastrowane)",
        "fig1_b_xlabel": "Wpływ krańcowy na spread (p.p.)",
        "fig1_b_low": "2015-2021 (14 klastrów)",
        "fig1_b_high": "2022-2026 (14 klastrów)",
        "fig1_vars": [("fin_plynnosc_biezaca", "Płynność bieżąca"), ("fin_nd_z_leas_do_kw", "Dług Netto / KW\n(z MSSF 16)"), ("log_aktywa", "Log(Aktywa razem)")],
        "fig2_a_title": "Panel A: Spread i marża kontraktowa wg zabezpieczenia",
        "fig2_a_ylabel": "Punkty procentowe ponad WIBOR (p.p.)",
        "fig2_x1": "Spread szac. vs WIBOR 3M",
        "fig2_x2": "Marża kontraktowa",
        "fig2_unsec": "Niezabezpieczone",
        "fig2_sec": "Zabezpieczone",
        "fig2_b_title": "Panel B: Przeddebiutowy Dług Netto (MSSF 16) / KW",
        "fig2_b_xlabel": "Status zabezpieczenia",
        "fig2_b_ylabel": "Dług Netto (z MSSF 16) / Kapitał Własny",
        "fig3_a_title": "Panel A: Odsetek sesji bez obrotu po debiucie",
        "fig3_a_ylabel": "Średni udział sesji bez obrotu (%)",
        "fig3_wins": ["Sesje\n1-5", "Sesje\n6-20", "Sesje\n21-60", "Sesje\n61-120"],
        "fig3_b_title": "Panel B: Mediana aktywnych dni w pierwszych 30 sesjach",
        "fig3_b_xlabel": "Mediana sesji z >= 1 transakcją (na 30)",
        "fig3_cats": [
            "Okres: 2009-2014",
            "Okres: 2015-2021",
            "Okres: 2022-2026",
            "Rynek: BS ASO",
            "Rynek: GPW ASO",
            "Rynek: GPW RR",
        ],
        "fig4_a_title": "Panel A: Bufor zadłużenia ogólnego vs marża kontraktowa",
        "fig4_a_xlabel": "Surowy bufor bilansowy (Limit minus Zobowiązania/Aktywa, p.p.)",
        "fig4_a_ylabel": "Marża kontraktowa ponad WIBOR (p.p.)",
        "fig4_leg_pos": "Dodatni surowy bufor (n = {n})",
        "fig4_leg_neg": "Wyłączenie definicyjne < 0 p.p. (n = {n})",
        "fig4_b_title": "Panel B: Dzienne kursy czyste (2023-2026)",
        "fig4_b_xlabel": "Data sesji",
        "fig4_b_ylabel": "Kurs czysty (% nominału)",
        "fig4_leg_hlth": "Mediana zdrowych serii 2022-2026 (n = {n})",
        "fig4_leg_dist": "Mediana Ghelamco Invest (n = {n})",
        "fig4_leg_thr": "Próg stresu 80%",
        "fig5_title": "Mediana przeddebiutowego ND/KW vs spread pierwotny (24 deweloperów)",
        "fig5_xlabel": "Mediana przeddebiutowego Długu Netto (z MSSF 16) / Kapitału Własnego",
        "fig5_ylabel": "Mediana spreadu pierwotnego ponad WIBOR 3M (p.p.)",
        "fig5_leg_gpw": "Spółki notowane na GPW (15)",
        "fig5_leg_ngpw": "Niegiełdowe / wycofane z GPW (9)",
    },
}

CHAR_LABELS = {
    "Dom Development": (0.04, -0.05, "left"),
    "Atal": (0.04, 0.0, "left"),
    "Develia": (-0.05, -0.02, "right"),
    "Robyg": (0.05, -0.04, "left"),
    "Echo Investment": (0.06, -0.04, "left"),
    "BBI Development": (-0.04, 0.14, "right"),
    "Victoria Dom": (-0.05, 0.16, "right"),
    "Wikana": (-0.04, 0.14, "right"),
    "Cavatina Holding": (-0.04, -0.22, "right"),
    "7R": (0.04, 0.0, "left"),
}

SHORT_LABELS = {
    "BBI Development": "BBI Dev.",
}


def configure_style() -> None:
    """Apply clean Calibri typography matching the article style."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#333333",
            "axes.linewidth": 0.7,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": C_GRID,
            "grid.linestyle": ":",
            "grid.linewidth": 0.55,
            "axes.axisbelow": True,
            "font.family": "sans-serif",
            "font.sans-serif": ["Calibri", "DejaVu Sans", "Arial"],
            "font.size": 9.8,
            "axes.titlesize": 10.6,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.8,
            "ytick.labelsize": 8.8,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "legend.fontsize": 8.6,
            "legend.frameon": False,
            "savefig.dpi": 300,
            "savefig.facecolor": "white",
        }
    )


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    """Keep clean left/bottom spines and subtle dotted single-axis gridlines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.tick_params(axis="both", length=3.0, width=0.65, color="#333333")
    ax.grid(False)
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, color=C_GRID, linestyle=":", linewidth=0.55)


def draw_classic_box(ax: plt.Axes, vals: np.ndarray, pos: float, fill_color: str, width: float = 0.25) -> None:
    """Draw a restrained academic boxplot without scatter clutter."""
    ax.boxplot(
        [vals],
        positions=[pos],
        widths=width,
        orientation="vertical",
        patch_artist=True,
        showfliers=False,
        medianprops={"color": C_INK, "linewidth": 1.6},
        whiskerprops={"color": "#333333", "linewidth": 0.9, "linestyle": "-"},
        capprops={"color": "#333333", "linewidth": 0.9},
        boxprops={"facecolor": fill_color, "alpha": 0.35, "edgecolor": "#333333", "linewidth": 0.9},
    )


def build_fig0_market_cycle(df: pd.DataFrame, out_path: Path, lang: str) -> None:
    """Figure 0: Annual issuance volume, WIBOR 3M, spreads, and liquidity."""
    t = TEXTS[lang]
    yr = (
        df.groupby("rok_debiutu")
        .agg(
            n=("ticker", "count"),
            sp=("spread_vs_wibor3m_szac_pp", "median"),
            sp_q25=("spread_vs_wibor3m_szac_pp", lambda x: np.nanpercentile(x.dropna(), 25)),
            sp_q75=("spread_vs_wibor3m_szac_pp", lambda x: np.nanpercentile(x.dropna(), 75)),
            wb=("wibor_3m_pct", "median"),
            tr=("dni_tr_30d", "median"),
        )
        .reset_index()
        .sort_values("rok_debiutu")
    )
    years = yr["rok_debiutu"].to_numpy()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11.2, 5.4), sharex=True)
    fig.subplots_adjust(hspace=0.25, top=0.92, bottom=0.10, left=0.07, right=0.92)

    for ax in (ax1, ax2):
        ax.axvspan(2021.5, 2026.5, color=C_BAND, alpha=0.75, zorder=0)

    style_axes(ax1, "y")
    ax1.bar(years, yr["n"], width=0.52, color=C_NAVY, alpha=0.28, edgecolor="#333333", linewidth=0.5, label=t["fig0_leg_n"])
    ax1.set_ylim(0, 50)
    ax1.set_ylabel(t["fig0_a_ylabel"])
    ax1.set_title(t["fig0_a_title"], loc="left", pad=6)

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    ax1_r.spines["left"].set_visible(False)
    ax1_r.spines["right"].set_color("#333333")
    ax1_r.spines["right"].set_linewidth(0.65)
    ax1_r.plot(years, yr["wb"], color=C_RED, linewidth=1.8, linestyle="-", marker="o", markersize=4.0, label=t["fig0_leg_wb"])
    ax1_r.set_ylim(-0.3, 8.4)
    ax1_r.set_ylabel(t["fig0_a_rylabel"])
    ax1_r.grid(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h1r, l1r = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h1r, l1 + l1r, loc="upper left", ncol=2, fontsize=7.9)

    style_axes(ax2, "y")
    ax2.fill_between(years, yr["sp_q25"], yr["sp_q75"], color=C_INK, alpha=0.10, label=t["fig0_leg_iqr"])
    ax2.plot(years, yr["sp"], color=C_INK, linewidth=1.9, marker="s", markersize=3.8, label=t["fig0_leg_sp"])
    ax2.set_ylim(2.0, 7.6)
    ax2.set_ylabel(t["fig0_b_ylabel"])
    ax2.set_title(t["fig0_b_title"], loc="left", pad=6)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color("#333333")
    ax2_r.spines["right"].set_linewidth(0.65)
    ax2_r.plot(years, yr["tr"], color=C_NAVY, linewidth=1.7, linestyle="--", marker="o", markersize=3.8, label=t["fig0_leg_tr"])
    ax2_r.set_ylim(-1.2, 28.0)
    ax2_r.set_ylabel(t["fig0_b_rylabel"])
    ax2_r.grid(False)

    h2, l2 = ax2.get_legend_handles_labels()
    h2r, l2r = ax2_r.get_legend_handles_labels()
    ax2.legend(h2 + h2r, l2 + l2r, loc="upper center", ncol=3, fontsize=7.8)

    ax2.set_xticks(years)
    ax2.set_xticklabels([str(int(y)) for y in years])
    fig.savefig(out_path / "fig0_market_cycle_2010_2026.png")
    plt.close(fig)


def build_fig1_spread_fundamentals(
    df: pd.DataFrame, summary: dict, out_path: Path, lang: str
) -> None:
    """Figure 1: Spread vs. leverage across regimes and clustered OLS forest plot."""
    t = TEXTS[lang]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.4))
    fig.subplots_adjust(wspace=0.33, top=0.90, bottom=0.15, left=0.07, right=0.98)

    gpw = df[
        (df["currency"] == "PLN")
        & (df["ma_biznesradar"] == True)
        & df["spread_vs_wibor3m_szac_pp"].notna()
        & df["fin_nd_z_leas_do_kw"].notna()
    ].copy()
    r_low = gpw[(gpw["rok_debiutu"] >= 2015) & (gpw["rok_debiutu"] <= 2021)]
    r_high = gpw[gpw["rok_debiutu"] >= 2022]

    ols_low = summary["sekcja_4_regresje_ols"]["model_1_spread_nd_kw"]["niskie_stopy_2015_2021"]
    ols_high = summary["sekcja_4_regresje_ols"]["model_1_spread_nd_kw"]["wysokie_stopy_2022_2026"]

    style_axes(ax1, "y")
    for sub_df, col, ls, mk, lbl in [
        (r_low, C_NAVY, "--", "o", t["fig1_a_low"]),
        (r_high, C_RED, "-", "^", t["fig1_a_high"]),
    ]:
        x = sub_df["fin_nd_z_leas_do_kw"].to_numpy()
        y = sub_df["spread_vs_wibor3m_szac_pp"].to_numpy()
        ax1.scatter(x, y, color=col, marker=mk, alpha=0.52, s=24, edgecolors="none")
        slope, intercept, _, _, _ = stats.linregress(x, y)
        xg = np.linspace(x.min(), x.max(), 100)
        yg = intercept + slope * xg
        se_fit = np.sqrt(
            np.sum((y - (intercept + slope * x)) ** 2) / (len(x) - 2)
            * (1.0 / len(x) + (xg - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))
        )
        t_crit = stats.t.ppf(0.975, df=len(x) - 2)
        ax1.fill_between(xg, yg - t_crit * se_fit, yg + t_crit * se_fit, color=col, alpha=0.10)
        ax1.plot(xg, yg, color=col, linestyle=ls, linewidth=1.8, label=lbl)

    ax1.set_xlim(-0.35, 2.35)
    ax1.set_ylim(0.8, 8.6)
    ax1.set_title(t["fig1_a_title"], loc="left", pad=8)
    ax1.set_xlabel(t["fig1_a_xlabel"])
    ax1.set_ylabel(t["fig1_a_ylabel"])
    ax1.legend(loc="lower right")

    style_axes(ax2, "x")
    vars_map = t["fig1_vars"]
    y_pos = np.arange(len(vars_map))
    offset = 0.13

    for idx, (var_key, _) in enumerate(vars_map):
        p_l = ols_low["parametry"][var_key]
        p_h = ols_high["parametry"][var_key]
        ax2.errorbar(
            p_l["coef"], y_pos[idx] + offset, xerr=1.96 * p_l["se_cluster"],
            fmt="o", color=C_NAVY, ecolor=C_NAVY, elinewidth=1.4, capsize=3.2, markersize=5.5,
            label=t["fig1_b_low"] if idx == 0 else "",
        )
        ax2.errorbar(
            p_h["coef"], y_pos[idx] - offset, xerr=1.96 * p_h["se_cluster"],
            fmt="s", color=C_RED, ecolor=C_RED, elinewidth=1.4, capsize=3.2, markersize=5.2,
            label=t["fig1_b_high"] if idx == 0 else "",
        )

    ax2.axvline(0.0, color="#333333", linestyle="--", linewidth=0.9)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in vars_map])
    ax2.set_ylim(-0.55, 2.55)
    ax2.set_xlim(-2.1, 2.5)
    ax2.set_title(t["fig1_b_title"], loc="left", pad=8)
    ax2.set_xlabel(t["fig1_b_xlabel"])
    ax2.legend(loc="lower right")

    fig.savefig(out_path / "fig1_spread_fundamentals_regimes.png")
    plt.close(fig)


def build_fig2_collateral_selection(df: pd.DataFrame, out_path: Path, lang: str) -> None:
    """Figure 2: Clean academic boxplots comparing secured vs. unsecured bonds."""
    t = TEXTS[lang]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.3))
    fig.subplots_adjust(wspace=0.25, top=0.90, bottom=0.15, left=0.07, right=0.98)

    sub = df[df["zabezpieczenie_0_1"].isin([0, 1])].copy()
    sub["Collateral"] = np.where(sub["zabezpieczenie_0_1"] == 1, "Secured", "Unsecured")

    style_axes(ax1, "y")
    specs_a = [
        (-0.18, sub[sub["Collateral"] == "Unsecured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), C_NAVY),
        (0.18, sub[sub["Collateral"] == "Secured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), C_RED),
        (0.82, sub[sub["Collateral"] == "Unsecured"]["marza_kontrakt_pp"].dropna().to_numpy(), C_NAVY),
        (1.18, sub[sub["Collateral"] == "Secured"]["marza_kontrakt_pp"].dropna().to_numpy(), C_RED),
    ]
    for pos, vals, col in specs_a:
        draw_classic_box(ax1, vals, pos, col, width=0.26)

    legend_handles = [
        Patch(facecolor=C_NAVY, alpha=0.35, edgecolor="#333333", label=t["fig2_unsec"]),
        Patch(facecolor=C_RED, alpha=0.35, edgecolor="#333333", label=t["fig2_sec"]),
    ]
    ax1.set_xticks([0.0, 1.0])
    ax1.set_xticklabels([t["fig2_x1"], t["fig2_x2"]])
    ax1.set_xlim(-0.55, 1.55)
    ax1.set_ylim(0.8, 8.15)
    ax1.set_title(t["fig2_a_title"], loc="left", pad=8)
    ax1.set_ylabel(t["fig2_a_ylabel"])
    ax1.legend(handles=legend_handles, loc="upper left")

    style_axes(ax2, "y")
    sub_b = sub[sub["fin_nd_z_leas_do_kw"].notna()]
    u_vals = sub_b[sub_b["Collateral"] == "Unsecured"]["fin_nd_z_leas_do_kw"].to_numpy()
    s_vals = sub_b[sub_b["Collateral"] == "Secured"]["fin_nd_z_leas_do_kw"].to_numpy()

    draw_classic_box(ax2, u_vals, 0.0, C_NAVY, width=0.36)
    draw_classic_box(ax2, s_vals, 1.0, C_RED, width=0.36)
    ax2.set_xticks([0.0, 1.0])
    ax2.set_xticklabels([t["fig2_unsec"], t["fig2_sec"]])
    ax2.set_xlim(-0.55, 1.55)
    ax2.set_ylim(-0.35, 2.2)
    ax2.set_title(t["fig2_b_title"], loc="left", pad=8)
    ax2.set_xlabel(t["fig2_b_xlabel"])
    ax2.set_ylabel(t["fig2_b_ylabel"])

    fig.savefig(out_path / "fig2_collateral_selection.png")
    plt.close(fig)


def build_fig3_liquidity_decay(
    df: pd.DataFrame, daily_path: Path, out_path: Path, lang: str
) -> None:
    """Figure 3: Zero-trading share decay across venues and median 30d activity."""
    t = TEXTS[lang]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.3))
    fig.subplots_adjust(wspace=0.40, top=0.90, bottom=0.16, left=0.07, right=0.98)

    ref = df[["ticker", "rynek_debiut"]]
    daily = pd.read_parquet(daily_path, columns=["session_date", "ticker", "trades_count"])
    d = daily.merge(ref, on="ticker", how="inner").sort_values(["ticker", "session_date"])
    d["seq"] = d.groupby("ticker").cumcount() + 1
    d["win"] = pd.cut(d["seq"], bins=[0, 5, 20, 60, 120], labels=["1-5", "6-20", "21-60", "61-120"])
    d = d[d["win"].notna()].copy()
    d["zero"] = (d["trades_count"].fillna(0) == 0).astype(float) * 100.0
    per_ser = d.groupby(["rynek_debiut", "ticker", "win"], observed=True)["zero"].mean().reset_index()
    seg_zero = per_ser.groupby(["rynek_debiut", "win"], observed=True)["zero"].mean().unstack("win")

    style_axes(ax1, "y")
    x_idx = np.arange(4)

    for seg_key, lbl, col, ls, mk in [
        ("BS ASO", "BS ASO (n = 107)", C_GRAY, ":", "^"),
        ("GPW ASO", "GPW ASO (n = 266)", C_NAVY, "--", "s"),
        ("GPW RR", "GPW RR (n = 66)", C_RED, "-", "o"),
    ]:
        vals = seg_zero.loc[seg_key, ["1-5", "6-20", "21-60", "61-120"]].to_numpy()
        ax1.plot(x_idx, vals, color=col, linestyle=ls, linewidth=1.8, marker=mk, markersize=5.0, label=lbl)

    ax1.set_xticks(x_idx)
    ax1.set_xticklabels(t["fig3_wins"])
    ax1.set_xlim(-0.2, 3.25)
    ax1.set_ylim(10, 106)
    ax1.set_title(t["fig3_a_title"], loc="left", pad=8)
    ax1.set_ylabel(t["fig3_a_ylabel"])
    ax1.legend(loc="center right", fontsize=7.8)

    style_axes(ax2, "x")
    meds = [
        float(df[df["rok_debiutu"] <= 2014]["dni_tr_30d"].median()),
        float(df[(df["rok_debiutu"] >= 2015) & (df["rok_debiutu"] <= 2021)]["dni_tr_30d"].median()),
        float(df[df["rok_debiutu"] >= 2022]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "BS ASO"]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "GPW ASO"]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "GPW RR"]["dni_tr_30d"].median()),
    ]
    colors = [C_NAVY, C_NAVY, C_RED, C_GRAY, C_NAVY, C_RED]
    y_b = np.array([5.4, 4.4, 3.4, 2.0, 1.0, 0.0])

    ax2.barh(y_b, meds, height=0.52, color=colors, alpha=0.72, edgecolor="#333333", linewidth=0.5)
    ax2.axhline(2.7, color="#9CA3AF", linestyle="--", linewidth=0.8)
    ax2.set_yticks(y_b)
    ax2.set_yticklabels(t["fig3_cats"])
    ax2.set_xlim(0, 30.5)
    ax2.set_ylim(-0.6, 6.0)
    ax2.set_title(t["fig3_b_title"], loc="left", pad=8)
    ax2.set_xlabel(t["fig3_b_xlabel"])

    fig.savefig(out_path / "fig3_liquidity_decay_and_segments.png")
    plt.close(fig)


def build_fig4_covenant_slack_and_distress(
    df: pd.DataFrame, daily_path: Path, out_path: Path, lang: str
) -> None:
    """Figure 4: Covenant slack vs. margin & Ghelamco delayed repricing."""
    t = TEXTS[lang]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    fig.subplots_adjust(wspace=0.25, top=0.90, bottom=0.15, left=0.07, right=0.98)

    s4 = df[
        (df["currency"] == "PLN")
        & df["zapas_zadl_ogolne_pp"].notna()
        & df["marza_kontrakt_pp"].notna()
    ].copy()
    pos = s4[s4["zapas_zadl_ogolne_pp"] >= 0]
    neg = s4[s4["zapas_zadl_ogolne_pp"] < 0]

    style_axes(ax1, "y")
    x_all = s4["zapas_zadl_ogolne_pp"].to_numpy()
    y_all = s4["marza_kontrakt_pp"].to_numpy()
    slope, intercept, _, _, _ = stats.linregress(x_all, y_all)
    xg = np.linspace(x_all.min(), x_all.max(), 100)
    yg = intercept + slope * xg
    se_fit = np.sqrt(
        np.sum((y_all - (intercept + slope * x_all)) ** 2) / (len(x_all) - 2)
        * (1.0 / len(x_all) + (xg - x_all.mean()) ** 2 / np.sum((x_all - x_all.mean()) ** 2))
    )
    t_crit = stats.t.ppf(0.975, df=len(x_all) - 2)
    ax1.fill_between(xg, yg - t_crit * se_fit, yg + t_crit * se_fit, color=C_GRAY, alpha=0.10)
    ax1.plot(xg, yg, color=C_INK, linestyle="--", linewidth=1.4)

    ax1.scatter(pos["zapas_zadl_ogolne_pp"], pos["marza_kontrakt_pp"], color=C_NAVY, s=36, alpha=0.80, edgecolors="white", linewidths=0.4, label=t["fig4_leg_pos"].format(n=len(pos)))
    ax1.scatter(neg["zapas_zadl_ogolne_pp"], neg["marza_kontrakt_pp"], color=C_OCHRE, marker="D", s=36, alpha=0.88, edgecolors="white", linewidths=0.4, label=t["fig4_leg_neg"].format(n=len(neg)))
    ax1.axvline(0.0, color="#6B7280", linestyle=":", linewidth=1.0)

    ax1.set_xlim(-14.0, 35.5)
    ax1.set_ylim(1.4, 8.2)
    ax1.set_title(t["fig4_a_title"], loc="left", pad=8)
    ax1.set_xlabel(t["fig4_a_xlabel"])
    ax1.set_ylabel(t["fig4_a_ylabel"])
    ax1.legend(loc="upper right", fontsize=7.8)

    style_axes(ax2, "y")
    ref_22_26 = df[df["rok_debiutu"] >= 2022]
    distress_tickers = set(ref_22_26[ref_22_26["min_kurs_calosc"] < 80.0]["ticker"])
    healthy_tickers = set(ref_22_26[ref_22_26["min_kurs_calosc"] >= 80.0]["ticker"])

    daily = pd.read_parquet(daily_path, columns=["session_date", "ticker", "close_price_pct"])
    daily = daily[daily["session_date"] >= "2023-02-01"].copy()
    daily["session_dt"] = pd.to_datetime(daily["session_date"])

    d_dist = daily[daily["ticker"].isin(distress_tickers) & daily["close_price_pct"].notna()]
    d_hlth = daily[daily["ticker"].isin(healthy_tickers) & daily["close_price_pct"].notna()]

    for _, grp in d_dist.groupby("ticker"):
        grp = grp.sort_values("session_dt")
        ax2.plot(grp["session_dt"], grp["close_price_pct"], color=C_RED, alpha=0.22, linewidth=0.85)

    dist_med = d_dist.groupby("session_dt")["close_price_pct"].median().sort_index()
    hlth_med = d_hlth.groupby("session_dt")["close_price_pct"].median().sort_index()

    ax2.plot(hlth_med.index, hlth_med.values, color=C_NAVY, linewidth=1.9, label=t["fig4_leg_hlth"].format(n=len(healthy_tickers)))
    ax2.plot(dist_med.index, dist_med.values, color=C_RED, linewidth=2.0, label=t["fig4_leg_dist"].format(n=len(distress_tickers)))
    ax2.axhline(80.0, color="#333333", linestyle="--", linewidth=0.9, label=t["fig4_leg_thr"])

    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax2.set_xlim(pd.Timestamp("2023-01-15"), pd.Timestamp("2026-12-31"))
    ax2.set_ylim(46.0, 106.5)
    ax2.set_title(t["fig4_b_title"], loc="left", pad=8)
    ax2.set_xlabel(t["fig4_b_xlabel"])
    ax2.set_ylabel(t["fig4_b_ylabel"])
    ax2.legend(loc="lower left", fontsize=7.8)

    fig.savefig(out_path / "fig4_covenant_slack_and_distress.png")
    plt.close(fig)


def build_fig5_issuer_map(df: pd.DataFrame, out_path: Path, lang: str) -> None:
    """Figure 5: Scatter map of 24 developers labeling only characteristic outliers/leaders."""
    t = TEXTS[lang]
    iss = (
        df.groupby(["spolka", "ma_biznesradar"])
        .agg(n=("ticker", "count"), sp=("spread_vs_wibor3m_szac_pp", "median"), ndkw=("fin_nd_z_leas_do_kw", "median"))
        .reset_index()
    )
    iss = iss[iss["sp"].notna() & iss["ndkw"].notna()].copy()

    fig, ax = plt.subplots(figsize=(10.6, 5.0))
    fig.subplots_adjust(top=0.91, bottom=0.14, left=0.08, right=0.97)
    style_axes(ax, "both")

    x_i = iss["ndkw"].to_numpy()
    y_i = iss["sp"].to_numpy()
    slope, intercept, _, _, _ = stats.linregress(x_i, y_i)
    xg = np.linspace(-0.4, 1.6, 100)
    ax.plot(xg, intercept + slope * xg, color=C_GRAY, linestyle="--", linewidth=1.1, alpha=0.75, zorder=1)

    gpw = iss[iss["ma_biznesradar"] == True]
    ngpw = iss[iss["ma_biznesradar"] == False]

    scale = 14.0
    ax.scatter(gpw["ndkw"], gpw["sp"], s=gpw["n"] * scale + 32, color=C_NAVY, alpha=0.68, edgecolors="#1F2937", linewidths=0.7, zorder=3)
    ax.scatter(ngpw["ndkw"], ngpw["sp"], s=ngpw["n"] * scale + 32, color=C_OCHRE, alpha=0.75, edgecolors="#1F2937", linewidths=0.7, zorder=3)
    ax.scatter([], [], s=70, color=C_NAVY, alpha=0.75, edgecolors="#1F2937", linewidths=0.7, label=t["fig5_leg_gpw"])
    ax.scatter([], [], s=70, color=C_OCHRE, alpha=0.80, edgecolors="#1F2937", linewidths=0.7, label=t["fig5_leg_ngpw"])

    for _, row in iss.iterrows():
        name = str(row["spolka"])
        if name == "Ghelamco Invest":
            ax.annotate(
                "Ghelamco Invest (60)",
                xy=(float(row["ndkw"]) + 0.03, float(row["sp"]) + 0.14),
                xytext=(0.76, 5.45),
                ha="left", va="center", fontsize=8.0, color=C_INK,
                arrowprops={"arrowstyle": "-", "color": "#4B5563", "lw": 0.8}, zorder=6,
            )
            continue
        if name not in CHAR_LABELS:
            continue
        dx, dy, ha = CHAR_LABELS[name]
        disp = SHORT_LABELS.get(name, name)
        lbl = f"{disp} ({int(row['n'])})" if row["n"] >= 20 or name == "Dom Development" else disp
        ax.text(float(row["ndkw"]) + dx, float(row["sp"]) + dy, lbl, ha=ha, va="center", fontsize=8.0, color=C_INK, zorder=5)

    ax.set_xlim(-0.42, 1.65)
    ax.set_ylim(1.15, 6.50)
    ax.set_title(t["fig5_title"], loc="left", pad=8)
    ax.set_xlabel(t["fig5_xlabel"])
    ax.set_ylabel(t["fig5_ylabel"])
    ax.legend(loc="upper left", fontsize=8.2)
    fig.savefig(out_path / "fig5_issuer_leverage_spread_map.png")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate Catalyst research figures.")
    parser.add_argument("--data-dir", type=Path, default=root / "data")
    parser.add_argument("--out-dir", type=Path, default=root / "assets" / "figures")
    parser.add_argument("--lang", choices=["pl", "en", "both"], default="both")
    args = parser.parse_args()

    configure_style()
    df = pd.read_parquet(args.data_dir / "deweloperzy_baza.parquet")
    summary_path = args.data_dir / "wyniki_wstepne.json"
    if not summary_path.exists():
        summary_path = args.data_dir / "analysis_summary.json"
    with summary_path.open("r", encoding="utf-8") as f:
        summary = json.load(f)

    daily_path = args.data_dir / "catalyst_corporate_daily.parquet"
    if not daily_path.exists():
        daily_path = args.data_dir / "catalyst.parquet"

    langs = ["pl", "en"] if args.lang == "both" else [args.lang]
    for lang in langs:
        target = args.out_dir / lang
        target.mkdir(parents=True, exist_ok=True)
        build_fig0_market_cycle(df, target, lang)
        build_fig1_spread_fundamentals(df, summary, target, lang)
        build_fig2_collateral_selection(df, target, lang)
        build_fig3_liquidity_decay(df, daily_path, target, lang)
        build_fig4_covenant_slack_and_distress(df, daily_path, target, lang)
        build_fig5_issuer_map(df, target, lang)
        print(f"Generated 6 developer figures ({lang}) in: {target}")


if __name__ == "__main__":
    main()
