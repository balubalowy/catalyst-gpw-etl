"""
Publication-grade figures for the GPW Catalyst real-estate developer bond study.

Generates 4 two-panel figures (300 DPI PNG) directly from the processed
Parquet datasets and econometric JSON summary without modifying source data.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


NAVY = "#1B365D"
SLATE = "#4A7C9B"
CRIMSON = "#B83A2D"
AMBER = "#C87D28"
GRAY = "#64748B"
LIGHT_BG = "#F8FAFC"


def configure_style() -> None:
    """Set consistent academic journal figure styling."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.9,
            "axes.grid": True,
            "grid.color": "#E2E8F0",
            "grid.linestyle": "-",
            "grid.linewidth": 0.6,
            "grid.alpha": 0.7,
            "axes.axisbelow": True,
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial"],
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "xtick.labelsize": 8.8,
            "ytick.labelsize": 8.8,
            "legend.fontsize": 8.5,
            "legend.frameon": True,
            "legend.facecolor": "white",
            "legend.edgecolor": "#E2E8F0",
            "savefig.dpi": 300,
            "savefig.facecolor": "white",
        }
    )


def clean_spines(ax: plt.Axes) -> None:
    """Remove top and right spines for a clean journal layout."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def build_fig1_spread_fundamentals(
    df: pd.DataFrame, summary: dict, out_path: Path
) -> None:
    """Figure 1: Spread vs. leverage across regimes and clustered OLS forest plot."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0))
    fig.subplots_adjust(wspace=0.32, bottom=0.17, top=0.88, left=0.06, right=0.98)

    gpw = df[
        (df["currency"] == "PLN")
        & (df["ma_biznesradar"] == True)
        & df["spread_vs_wibor3m_szac_pp"].notna()
        & df["fin_nd_z_leas_do_kw"].notna()
    ].copy()

    r_low = gpw[(gpw["rok_debiutu"] >= 2015) & (gpw["rok_debiutu"] <= 2021)]
    r_high = gpw[gpw["rok_debiutu"] >= 2022]

    sns.regplot(
        data=r_low,
        x="fin_nd_z_leas_do_kw",
        y="spread_vs_wibor3m_szac_pp",
        ax=ax1,
        color=NAVY,
        scatter_kws={"alpha": 0.65, "s": 34, "edgecolors": "white", "linewidths": 0.4},
        line_kws={"linewidth": 2.0},
        label="2015-2021 (Low rates, n = 91)",
        ci=95,
    )
    sns.regplot(
        data=r_high,
        x="fin_nd_z_leas_do_kw",
        y="spread_vs_wibor3m_szac_pp",
        ax=ax1,
        color=CRIMSON,
        scatter_kws={"alpha": 0.68, "s": 34, "edgecolors": "white", "linewidths": 0.4},
        line_kws={"linewidth": 2.0},
        label="2022-2026 (High rates, n = 88)",
        ci=95,
    )

    ols_low = summary["sekcja_4_regresje_ols"]["model_1_spread_nd_kw"][
        "niskie_stopy_2015_2021"
    ]
    ols_high = summary["sekcja_4_regresje_ols"]["model_1_spread_nd_kw"][
        "wysokie_stopy_2022_2026"
    ]
    b_low = ols_low["parametry"]["fin_nd_z_leas_do_kw"]
    b_high = ols_high["parametry"]["fin_nd_z_leas_do_kw"]

    box_txt = (
        f"Clustered OLS slope (ND/Equity):\n"
        f"2015-2021: +{b_low['coef']:.2f} pp (p = {b_low['p_value']:.3f}, R2 = {ols_low['r2']:.3f})\n"
        f"2022-2026: +{b_high['coef']:.2f} pp (p < 0.001, R2 = {ols_high['r2']:.3f})"
    )
    ax1.text(
        0.03,
        0.96,
        box_txt,
        transform=ax1.transAxes,
        va="top",
        ha="left",
        fontsize=8.2,
        bbox={"boxstyle": "round,pad=0.4", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax1.set_xlim(-0.35, 2.35)
    ax1.set_ylim(0.8, 8.2)
    ax1.set_title("(A) Primary Spread vs. Pre-Debut Net Leverage (GPW PLN)", loc="left", pad=10)
    ax1.set_xlabel("Pre-debut Net Debt (incl. IFRS 16) / Equity")
    ax1.set_ylabel("Estimated Primary Spread vs. WIBOR 3M (pp)")
    ax1.legend(loc="lower right")
    clean_spines(ax1)

    # Panel B: Forest plot of comparable-scale clustered OLS coefficients
    vars_map = [
        ("fin_plynnosc_biezaca", "Current Ratio"),
        ("fin_nd_z_leas_do_kw", "Net Debt / Equity\n(incl. IFRS 16)"),
        ("log_aktywa", "Log(Total Assets)"),
    ]
    y_pos = np.arange(len(vars_map))
    offset = 0.14

    for idx, (var_key, _) in enumerate(vars_map):
        p_l = ols_low["parametry"][var_key]
        p_h = ols_high["parametry"][var_key]
        ax2.errorbar(
            p_l["coef"],
            y_pos[idx] + offset,
            xerr=1.96 * p_l["se_cluster"],
            fmt="o",
            color=NAVY,
            ecolor=NAVY,
            elinewidth=1.8,
            capsize=4,
            markersize=6.5,
            label="2015-2021 (14 clusters)" if idx == 0 else "",
        )
        ax2.errorbar(
            p_h["coef"],
            y_pos[idx] - offset,
            xerr=1.96 * p_h["se_cluster"],
            fmt="s",
            color=CRIMSON,
            ecolor=CRIMSON,
            elinewidth=1.8,
            capsize=4,
            markersize=6.0,
            label="2022-2026 (14 clusters)" if idx == 0 else "",
        )
        ax2.text(
            p_l["coef"],
            y_pos[idx] + offset + 0.12,
            f"{p_l['coef']:+.2f} (p={p_l['p_value']:.3f})"
            if p_l["p_value"] >= 0.001
            else f"{p_l['coef']:+.2f} (p<0.001)",
            ha="center",
            va="bottom",
            fontsize=7.9,
            color=NAVY,
        )
        ax2.text(
            p_h["coef"],
            y_pos[idx] - offset - 0.13,
            f"{p_h['coef']:+.2f} (p={p_h['p_value']:.3f})"
            if p_h["p_value"] >= 0.001
            else f"{p_h['coef']:+.2f} (p<0.001)",
            ha="center",
            va="top",
            fontsize=7.9,
            color=CRIMSON,
        )

    ax2.axvline(0.0, color=GRAY, linestyle="--", linewidth=1.1)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in vars_map])
    ax2.set_ylim(-0.65, 2.65)
    ax2.set_xlim(-2.2, 2.6)
    ax2.set_title("(B) Clustered OLS Coefficients (95% CI, Issuer-Clustered)", loc="left", pad=10)
    ax2.set_xlabel("Effect on Primary Spread (percentage points)")
    ax2.legend(loc="lower right")
    ax2.grid(axis="y", visible=False)
    clean_spines(ax2)

    fig.text(
        0.06,
        0.02,
        "Note: OLS controls (not shown for scale): EBITDA Interest Coverage (-0.020 pp in 2015-2021, p < 0.001; -0.013 pp in 2022-2026, p = 0.076), ROA, Maturity, GPW RR dummy, Real HPI YoY.\n"
        "In the pooled 2009-2026 model (n = 211, R2 = 0.589), the High-Rate Regime indicator adds +0.491 pp (p = 0.0007). Extended GPW + non-listed sample: n = 301, R2 = 0.340.",
        fontsize=7.7,
        color="#475569",
    )
    fig.savefig(out_path / "fig1_spread_fundamentals_regimes.png")
    plt.close(fig)


def build_fig2_collateral_selection(df: pd.DataFrame, out_path: Path) -> None:
    """Figure 2: Adverse risk selection in secured vs. unsecured bonds."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.9))
    fig.subplots_adjust(wspace=0.28, bottom=0.16, top=0.87, left=0.07, right=0.97)

    sub = df[df["zabezpieczenie_0_1"].isin([0, 1])].copy()
    sub["Collateral"] = np.where(sub["zabezpieczenie_0_1"] == 1, "Secured", "Unsecured")

    rng = np.random.default_rng(42)

    def _draw_box(ax: plt.Axes, vals: np.ndarray, pos: float, color: str, width: float = 0.24) -> None:
        bp = ax.boxplot(
            [vals],
            positions=[pos],
            widths=width,
            orientation="vertical",
            patch_artist=True,
            showfliers=False,
            medianprops={"color": "white", "linewidth": 1.8},
            whiskerprops={"color": "#475569", "linewidth": 1.1},
            capprops={"color": "#475569", "linewidth": 1.1},
            boxprops={"facecolor": color, "alpha": 0.80, "edgecolor": "#334155", "linewidth": 1.0},
        )
        _ = bp
        jitter = rng.uniform(-width * 0.28, width * 0.28, size=len(vals))
        ax.scatter(
            np.full(len(vals), pos) + jitter,
            vals,
            color="#1E293B",
            alpha=0.28,
            s=11,
            zorder=3,
        )

    # Panel A: Spread & Contractual Margin side-by-side
    groups_a = [
        (-0.16, sub[sub["Collateral"] == "Unsecured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), NAVY),
        (0.16, sub[sub["Collateral"] == "Secured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), CRIMSON),
        (0.84, sub[sub["Collateral"] == "Unsecured"]["marza_kontrakt_pp"].dropna().to_numpy(), NAVY),
        (1.16, sub[sub["Collateral"] == "Secured"]["marza_kontrakt_pp"].dropna().to_numpy(), CRIMSON),
    ]
    for pos, vals, col in groups_a:
        _draw_box(ax1, vals, pos, col, width=0.25)
        med = float(np.median(vals))
        q95 = float(np.percentile(vals, 95))
        ax1.text(
            pos,
            q95 + 0.35,
            f"{med:.2f} pp\n(n={len(vals)})",
            ha="center",
            va="bottom",
            fontsize=7.8,
            color="#1E293B",
            bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "#CBD5E1", "alpha": 0.92},
        )

    ax1.scatter([], [], color=NAVY, marker="s", s=60, label="Unsecured")
    ax1.scatter([], [], color=CRIMSON, marker="s", s=60, label="Secured")
    ax1.set_xticks([0.0, 1.0])
    ax1.set_xticklabels(["Est. Spread vs. WIBOR 3M", "Contractual Margin"])
    ax1.set_xlim(-0.5, 1.5)
    ax1.text(
        0.5,
        0.96,
        "Mann-Whitney p = 3.19e-10 (Spread) | p = 2.39e-07 (Margin)",
        transform=ax1.transAxes,
        ha="center",
        va="top",
        fontsize=8.1,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax1.set_ylim(1.0, 9.2)
    ax1.set_title("(A) Pricing Spread and Margin by Collateral Status", loc="left", pad=10)
    ax1.set_xlabel("")
    ax1.set_ylabel("Percentage points over WIBOR (pp)")
    ax1.legend(title="", loc="lower right")
    clean_spines(ax1)

    # Panel B: Pre-debut ND/Equity
    sub_b = sub[sub["fin_nd_z_leas_do_kw"].notna()].copy()
    u_vals = sub_b[sub_b["Collateral"] == "Unsecured"]["fin_nd_z_leas_do_kw"].to_numpy()
    s_vals = sub_b[sub_b["Collateral"] == "Secured"]["fin_nd_z_leas_do_kw"].to_numpy()
    _draw_box(ax2, u_vals, 0.0, NAVY, width=0.38)
    _draw_box(ax2, s_vals, 1.0, CRIMSON, width=0.38)
    ax2.set_xticks([0.0, 1.0])
    ax2.set_xticklabels(["Unsecured", "Secured"])
    ax2.set_xlim(-0.55, 1.55)
    ax2.text(
        0,
        2.15,
        f"Median = {np.median(u_vals):.3f}\n(n = {len(u_vals)})",
        ha="center",
        va="bottom",
        fontsize=8.3,
        color=NAVY,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax2.text(
        1,
        2.15,
        f"Median = {np.median(s_vals):.3f}\n(n = {len(s_vals)})",
        ha="center",
        va="bottom",
        fontsize=8.3,
        color=CRIMSON,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax2.text(
        0.5,
        0.95,
        "Mann-Whitney U = 3,298.5, p = 5.75e-07",
        transform=ax2.transAxes,
        ha="center",
        va="top",
        fontsize=8.2,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax2.set_ylim(-0.35, 2.95)
    ax2.set_title("(B) Pre-Debut Net Debt / Equity by Collateral Status", loc="left", pad=10)
    ax2.set_xlabel("Issue Collateralization")
    ax2.set_ylabel("Pre-debut Net Debt (incl. IFRS 16) / Equity")
    clean_spines(ax2)

    fig.text(
        0.07,
        0.02,
        "Note: Secured issues on GPW Catalyst exhibit +0.785 pp higher median spread, +1.00 pp higher contractual margin, and higher pre-debut net leverage,\n"
        "consistent with risk-screening selection where collateral accompanies riskier or SPV-structured borrowing rather than lowering equilibrium yields.",
        fontsize=7.8,
        color="#475569",
    )
    fig.savefig(out_path / "fig2_collateral_selection.png")
    plt.close(fig)


def build_fig3_liquidity_decay(
    df: pd.DataFrame, summary: dict, out_path: Path
) -> None:
    """Figure 3: Post-debut trading decay and venue/rate-regime liquidity segmentation."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    fig.subplots_adjust(wspace=0.48, bottom=0.16, top=0.87, left=0.06, right=0.98)

    s3 = summary["sekcja_3_wygasanie_plynnosci"]
    all_win = pd.DataFrame(s3["wszystkie_serie"]["okna"])
    rr_win = pd.DataFrame(s3["tylko_gpw_rr"]["okna"])
    x_idx = np.arange(len(all_win))
    labels = ["Sessions\n1-5", "Sessions\n6-20", "Sessions\n21-60", "Sessions\n61-120"]

    ax1.plot(
        x_idx,
        rr_win["l_tr_dziennie_sr"],
        marker="o",
        linewidth=2.3,
        markersize=7,
        color=CRIMSON,
        label="GPW RR Retail Regulated (n = 66)",
    )
    ax1.plot(
        x_idx,
        all_win["l_tr_dziennie_sr"],
        marker="s",
        linewidth=2.3,
        markersize=6.5,
        color=NAVY,
        label="All Developer Series (n = 439)",
    )

    for i, val in enumerate(rr_win["l_tr_dziennie_sr"]):
        ax1.text(
            i,
            val + 0.45,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=8.3,
            fontweight="bold",
            color=CRIMSON,
        )
    for i, val in enumerate(all_win["l_tr_dziennie_sr"]):
        y_off = -0.75 if i == 0 else -0.68
        ax1.text(
            i,
            max(0.15, val + y_off),
            f"{val:.2f}",
            ha="center",
            va="top" if i > 0 else "top",
            fontsize=8.3,
            fontweight="bold",
            color=NAVY,
        )

    ax1.text(
        0.97,
        0.78,
        "Paired Wilcoxon (1-5 vs 21-60):\n"
        "All series: p = 1.69e-15 (60.1% decline)\n"
        "GPW RR: p = 4.77e-07 (72.3% decline)",
        transform=ax1.transAxes,
        ha="right",
        va="top",
        fontsize=8.1,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax1.set_xticks(x_idx)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(-0.6, 15.2)
    ax1.set_title("(A) Post-Debut Trading Activity Decay", loc="left", pad=10)
    ax1.set_ylabel("Mean Daily Trades per Session")
    ax1.legend(loc="upper right")
    clean_spines(ax1)

    # Panel B: Median 30-day active trading days by regime and venue
    cats = [
        "Period: 2009-2014 (n=79)",
        "Period: 2015-2021 (n=211)",
        "Period: 2022-2026 (n=149)",
        "Venue: BS ASO (n=107)",
        "Venue: GPW ASO (n=266)",
        "Venue: GPW RR (n=66)",
    ]
    meds = [
        float(df[df["rok_debiutu"] <= 2014]["dni_tr_30d"].median()),
        float(df[(df["rok_debiutu"] >= 2015) & (df["rok_debiutu"] <= 2021)]["dni_tr_30d"].median()),
        float(df[df["rok_debiutu"] >= 2022]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "BS ASO"]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "GPW ASO"]["dni_tr_30d"].median()),
        float(df[df["rynek_debiut"] == "GPW RR"]["dni_tr_30d"].median()),
    ]
    colors = [SLATE, SLATE, CRIMSON, GRAY, NAVY, CRIMSON]
    y_b = np.array([5.4, 4.4, 3.4, 2.0, 1.0, 0.0])

    bars = ax2.barh(y_b, meds, height=0.62, color=colors, alpha=0.88)
    for bar, val in zip(bars, meds):
        ax2.text(
            val + 0.5,
            bar.get_y() + bar.get_height() / 2.0,
            f"{val:.1f} days",
            va="center",
            ha="left",
            fontsize=8.4,
            fontweight="bold",
            color="#1E293B",
        )

    ax2.axhline(2.7, color="#CBD5E1", linestyle="--", linewidth=1.0)
    ax2.text(
        29.2,
        4.4,
        "2015-21 vs 2022-26:\np = 1.61e-12",
        ha="right",
        va="center",
        fontsize=8.0,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax2.text(
        29.2,
        1.5,
        "Venues Kruskal-Wallis:\nH = 129.95, p = 6.04e-29",
        ha="right",
        va="center",
        fontsize=8.0,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax2.set_yticks(y_b)
    ax2.set_yticklabels(cats)
    ax2.set_xlim(0, 31.5)
    ax2.set_title("(B) Median Active Days in First 30 Sessions", loc="left", pad=10)
    ax2.set_xlabel("Median Days with >= 1 Trade (out of 30 sessions)")
    ax2.grid(axis="y", visible=False)
    clean_spines(ax2)

    fig.text(
        0.06,
        0.02,
        "Note: Liquidity clusters heavily in retail-regulated issues (GPW RR) and elevated-rate regimes (2022-2026), while post-debut turnover fades sharply after session 5.\n"
        "In contrast, 30-day clean prices hug par (medians 100.30%-100.38%, p = 0.215) with no significant fundamental slope in OLS (adjR2 = 0.030-0.089).",
        fontsize=7.7,
        color="#475569",
    )
    fig.savefig(out_path / "fig3_liquidity_decay_and_segments.png")
    plt.close(fig)


def build_fig4_covenant_slack_and_distress(
    df: pd.DataFrame, daily_path: Path, out_path: Path
) -> None:
    """Figure 4: Covenant financial slack vs. margin & Ghelamco delayed distress trajectories."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.0))
    fig.subplots_adjust(wspace=0.26, bottom=0.17, top=0.87, left=0.06, right=0.98)

    # Panel A: Covenant slack vs contractual margin (PLN, n = 38)
    s4 = df[
        (df["currency"] == "PLN")
        & df["zapas_zadl_ogolne_pp"].notna()
        & df["marza_kontrakt_pp"].notna()
    ].copy()
    pos = s4[s4["zapas_zadl_ogolne_pp"] >= 0]
    neg = s4[s4["zapas_zadl_ogolne_pp"] < 0]

    sns.regplot(
        data=s4,
        x="zapas_zadl_ogolne_pp",
        y="marza_kontrakt_pp",
        ax=ax1,
        scatter=False,
        color=GRAY,
        line_kws={"linestyle": "--", "linewidth": 1.8},
        ci=95,
    )
    ax1.scatter(
        pos["zapas_zadl_ogolne_pp"],
        pos["marza_kontrakt_pp"],
        color=NAVY,
        s=46,
        alpha=0.85,
        edgecolor="white",
        linewidth=0.5,
        label=f"Positive Raw Slack (n = {len(pos)})",
    )
    ax1.scatter(
        neg["zapas_zadl_ogolne_pp"],
        neg["marza_kontrakt_pp"],
        color=AMBER,
        marker="D",
        s=48,
        alpha=0.9,
        edgecolor="white",
        linewidth=0.5,
        label=f"Carve-out Anomaly < 0 pp (Cavatina, n = {len(neg)})",
    )
    ax1.axvline(0.0, color=GRAY, linestyle=":", linewidth=1.2)
    ax1.text(
        0.03,
        0.04,
        f"Spearman r = -0.530, p = 0.0006 (n = {len(s4)} PLN)\n"
        "Negative raw values reflect contractual carve-outs\n"
        "(customer prepayments excluded in covenant formula).",
        transform=ax1.transAxes,
        va="bottom",
        ha="left",
        fontsize=8.0,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
    )
    ax1.set_xlim(-14.0, 35.5)
    ax1.set_ylim(1.6, 8.2)
    ax1.set_title("(A) Total-Debt Covenant Slack vs. Contractual Margin", loc="left", pad=10)
    ax1.set_xlabel("Raw Balance-Sheet Covenant Slack (Threshold minus Liabilities/Assets, pp)")
    ax1.set_ylabel("Contractual Primary Margin over WIBOR (pp)")
    ax1.legend(loc="upper right", fontsize=8.0)
    clean_spines(ax1)

    # Panel B: Daily clean price trajectories for Ghelamco distress vs other 2022-2026 series
    ref_22_26 = df[df["rok_debiutu"] >= 2022].copy()
    distress_tickers = set(ref_22_26[ref_22_26["min_kurs_calosc"] < 80.0]["ticker"])
    healthy_tickers = set(ref_22_26[ref_22_26["min_kurs_calosc"] >= 80.0]["ticker"])

    daily = pd.read_parquet(
        daily_path, columns=["session_date", "ticker", "close_price_pct"]
    )
    daily = daily[daily["session_date"] >= "2023-02-01"].copy()
    daily["session_dt"] = pd.to_datetime(daily["session_date"])

    d_dist = daily[
        daily["ticker"].isin(distress_tickers) & daily["close_price_pct"].notna()
    ].copy()
    d_hlth = daily[
        daily["ticker"].isin(healthy_tickers) & daily["close_price_pct"].notna()
    ].copy()

    for tkr, grp in d_dist.groupby("ticker"):
        grp = grp.sort_values("session_dt")
        ax2.plot(
            grp["session_dt"],
            grp["close_price_pct"],
            color=CRIMSON,
            alpha=0.28,
            linewidth=1.0,
        )

    dist_med = d_dist.groupby("session_dt")["close_price_pct"].median().sort_index()
    hlth_med = d_hlth.groupby("session_dt")["close_price_pct"].median().sort_index()

    ax2.plot(
        hlth_med.index,
        hlth_med.values,
        color=NAVY,
        linewidth=2.2,
        label=f"Healthy 2022-2026 Developers Median (n = {len(healthy_tickers)})",
    )
    ax2.plot(
        dist_med.index,
        dist_med.values,
        color=CRIMSON,
        linewidth=2.4,
        label=f"Ghelamco Invest Median (n = {len(distress_tickers)} series < 80%)",
    )
    ax2.axhline(80.0, color=GRAY, linestyle="--", linewidth=1.1, label="80% Distress Threshold")

    ax2.annotate(
        "May 2025 repricing\n(median 317.5 sessions post-debut;\nguarantor slack was +29.7 pp)",
        xy=(pd.Timestamp("2025-05-15"), 78.0),
        xytext=(pd.Timestamp("2023-06-01"), 63.0),
        fontsize=8.0,
        bbox={"boxstyle": "round,pad=0.35", "facecolor": LIGHT_BG, "edgecolor": "#CBD5E1"},
        arrowprops={"arrowstyle": "->", "color": CRIMSON, "lw": 1.2},
    )

    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax2.set_xlim(pd.Timestamp("2023-01-15"), pd.Timestamp("2026-12-31"))
    ax2.set_ylim(45.0, 107.0)
    ax2.set_title("(B) Delayed Credit Repricing: Ghelamco Invest vs. Market", loc="left", pad=10)
    ax2.set_xlabel("Trading Session Date")
    ax2.set_ylabel("Daily Clean Price (% of par)")
    ax2.legend(loc="lower left", fontsize=7.9)
    clean_spines(ax2)

    fig.text(
        0.06,
        0.02,
        "Note: Thin red lines represent individual Ghelamco Invest series (GHE0226-GHE1128, min 51.80%). At debut, Ghelamco traded near par (median 100.13%, p = 0.243)\n"
        "with elevated retail turnover (29.0 vs 14.0 active days, p = 0.0025), showing that high-level guarantor covenants did not prevent secondary repricing.",
        fontsize=7.7,
        color="#475569",
    )
    fig.savefig(out_path / "fig4_covenant_slack_and_distress.png")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate Catalyst research figures.")
    parser.add_argument("--data-dir", type=Path, default=root / "data")
    parser.add_argument("--out-dir", type=Path, default=root / "assets" / "figures")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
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

    build_fig1_spread_fundamentals(df, summary, args.out_dir)
    build_fig2_collateral_selection(df, args.out_dir)
    build_fig3_liquidity_decay(df, summary, args.out_dir)
    build_fig4_covenant_slack_and_distress(df, daily_path, args.out_dir)
    print(f"Generated 4 figures in: {args.out_dir}")


if __name__ == "__main__":
    main()
