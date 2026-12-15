"""
Publication-grade figures for the GPW Catalyst real-estate developer bond study.

Generates 6 minimalist academic figures (300 DPI PNG) directly from processed
Parquet datasets and econometric JSON summary in an editorial journal style
(no boxed stat callouts, direct line labeling, muted print palette).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from matplotlib.lines import Line2D
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


INK = "#111827"
CHARCOAL = "#374151"
MUTED = "#6B7280"
STEEL = "#2B5B84"
TERRACOTTA = "#B44332"
OCHRE = "#C27D2C"
GRID = "#E5E7EB"
BAND = "#F3F4F6"


def configure_style() -> None:
    """Set clean academic-journal typography and minimalist axes defaults."""
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#9CA3AF",
            "axes.linewidth": 0.75,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": GRID,
            "grid.linestyle": "-",
            "grid.linewidth": 0.55,
            "axes.axisbelow": True,
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial"],
            "font.size": 9.2,
            "axes.titlesize": 10.2,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.0,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "xtick.color": CHARCOAL,
            "ytick.color": CHARCOAL,
            "legend.fontsize": 8.4,
            "legend.frameon": False,
            "savefig.dpi": 300,
            "savefig.facecolor": "white",
        }
    )


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    """Keep only clean left/bottom spines and subtle single-axis gridlines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#9CA3AF")
    ax.spines["bottom"].set_color("#9CA3AF")
    ax.tick_params(axis="both", length=3.5, width=0.7, color="#9CA3AF")
    ax.grid(False)
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, color=GRID, linewidth=0.55)


def add_masthead(
    fig: plt.Figure, title: str, subtitle: str, left: float = 0.06, right: float = 0.97
) -> None:
    """Add an editorial top rule, bold title, and muted quantitative subtitle."""
    rule = Line2D([left, right], [0.968, 0.968], transform=fig.transFigure, color=INK, linewidth=1.6)
    fig.add_artist(rule)
    fig.text(left, 0.946, title, fontsize=12.2, fontweight="bold", color=INK, va="top", ha="left")
    fig.text(left, 0.902, subtitle, fontsize=9.0, color=MUTED, va="top", ha="left")


def add_source(fig: plt.Figure, text: str, left: float = 0.06) -> None:
    """Add a clean frameless source line along the bottom margin."""
    fig.text(left, 0.022, text, fontsize=7.6, color=MUTED, va="bottom", ha="left")


def draw_raincloud(
    ax: plt.Axes,
    vals: np.ndarray,
    pos: float,
    color: str,
    rng: np.random.Generator,
    side: float = 1.0,
    width: float = 0.28,
) -> dict[str, float]:
    """Draw half-violin KDE + IQR interval bar + diamond median + jittered points."""
    vals = np.asarray(vals, dtype=float)
    vals = vals[np.isfinite(vals)]
    vmin, vmax = float(vals.min()), float(vals.max())
    q25, med, q75 = np.percentile(vals, [25, 50, 75])
    iqr = q75 - q25
    lo_w = float(vals[vals >= q25 - 1.5 * iqr].min())
    hi_w = float(vals[vals <= q75 + 1.5 * iqr].max())

    if len(vals) >= 5 and vmax > vmin:
        grid = np.linspace(vmin, vmax, 160)
        kde = stats.gaussian_kde(vals, bw_method=0.4)
        dens = kde(grid)
        if dens.max() > 0:
            dens = dens / dens.max() * (width * 0.85)
        ax.fill_betweenx(
            grid,
            pos,
            pos + side * dens,
            facecolor=color,
            alpha=0.22,
            edgecolor="none",
            zorder=2,
        )
        ax.plot(
            pos + side * dens,
            grid,
            color=color,
            linewidth=1.1,
            alpha=0.75,
            zorder=3,
        )

    jitter = rng.uniform(0.03, width * 0.42, size=len(vals))
    ax.scatter(
        np.full(len(vals), pos) - side * jitter,
        vals,
        color=color,
        alpha=0.32,
        s=12,
        edgecolors="none",
        zorder=2,
    )

    ax.plot([pos, pos], [lo_w, hi_w], color=CHARCOAL, linewidth=1.1, zorder=4)
    ax.plot([pos, pos], [q25, q75], color=color, linewidth=4.8, solid_capstyle="round", zorder=5)
    ax.scatter(
        [pos],
        [med],
        marker="D",
        s=42,
        facecolor="white",
        edgecolor=INK,
        linewidth=1.3,
        zorder=6,
    )
    return {"n": float(len(vals)), "med": float(med), "q25": float(q25), "q75": float(q75), "hi_w": hi_w}


def build_fig0_market_cycle(df: pd.DataFrame, out_path: Path) -> None:
    """Figure 0: 17-year issuance, WIBOR 3M cycle, credit spreads, and liquidity."""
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

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.2, 6.2), sharex=True)
    fig.subplots_adjust(hspace=0.22, top=0.82, bottom=0.11, left=0.07, right=0.92)

    add_masthead(
        fig,
        "Seventeen Years of Developer Issuance Across Monetary Regimes (2010-2026)",
        "Annual bond series debuts (bars), benchmark WIBOR 3M at issue (%), median primary spread with IQR band, and 30-day trading activity",
        left=0.07,
        right=0.92,
    )

    for ax in (ax1, ax2):
        ax.axvspan(2014.5, 2021.5, color=BAND, alpha=0.85, zorder=0)
        ax.axvspan(2021.5, 2026.5, color="#FDF2F2", alpha=0.55, zorder=0)

    # Panel A: Annual debut count + WIBOR 3M
    style_axes(ax1, "y")
    ax1.bar(years, yr["n"], width=0.58, color=STEEL, alpha=0.28, edgecolor="none", label="New series debuts (left axis)")
    for x_v, n_v in zip(years, yr["n"]):
        if n_v < 10:
            ax1.text(x_v, n_v + 0.9, str(int(n_v)), ha="center", va="bottom", fontsize=7.5, color=CHARCOAL)
        else:
            ax1.text(x_v, 1.3, str(int(n_v)), ha="center", va="bottom", fontsize=7.5, color=CHARCOAL)
    ax1.set_ylim(0, 56)
    ax1.set_ylabel("New series per year (count)", color=STEEL)
    ax1.set_title("(A) Annual Issuance Volume vs. WIBOR 3M Regime", loc="left", pad=6, color=INK)

    ax1_r = ax1.twinx()
    ax1_r.spines["top"].set_visible(False)
    ax1_r.spines["left"].set_visible(False)
    ax1_r.spines["right"].set_color("#9CA3AF")
    ax1_r.plot(years, yr["wb"], color=TERRACOTTA, linewidth=2.2, marker="o", markersize=4.5, label="Median WIBOR 3M at debut (right axis)")
    ax1_r.set_ylim(-0.9, 9.1)
    ax1_r.set_ylabel("WIBOR 3M (%)", color=TERRACOTTA)
    ax1_r.grid(False)

    ax1.text(2018.0, 53.0, "Low-rate regime (2015-2021)", ha="center", va="top", fontsize=8.1, color=CHARCOAL, style="italic")
    ax1.text(2024.0, 53.0, "Tightening & high-rate regime (2022-2026)", ha="center", va="top", fontsize=8.1, color=TERRACOTTA, style="italic")
    ax1_r.text(2022.0, 7.25, "7.01%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=TERRACOTTA)
    ax1_r.text(2021.0, 0.58, "0.21%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=TERRACOTTA)
    ax1_r.text(2026.0, 4.18, "3.85%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=TERRACOTTA)

    # Panel B: Median spread (IQR ribbon) + active days 30d
    style_axes(ax2, "y")
    ax2.fill_between(years, yr["sp_q25"], yr["sp_q75"], color=INK, alpha=0.12, label="Primary spread IQR (Q25-Q75)")
    ax2.plot(years, yr["sp"], color=INK, linewidth=2.2, marker="s", markersize=4.2, label="Median primary spread vs. WIBOR 3M (left)")
    ax2.set_ylim(2.0, 7.7)
    ax2.set_ylabel("Primary spread vs. WIBOR 3M (pp)", color=INK)
    ax2.set_title("(B) Primary Spread Compression vs. Secondary Liquidity Surge", loc="left", pad=6, color=INK)

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color("#9CA3AF")
    ax2_r.plot(years, yr["tr"], color=STEEL, linewidth=2.0, linestyle="--", marker="o", markersize=4.3, label="Median 30d active trading days (right)")
    ax2_r.set_ylim(-1.5, 29.0)
    ax2_r.set_ylabel("Median active days in 30d (out of 30)", color=STEEL)
    ax2_r.grid(False)

    ax2.text(2010.0, 6.08, "5.77 pp", ha="left", fontsize=7.9, fontweight="bold", color=INK)
    ax2.text(2018.0, 2.88, "3.43 pp", ha="center", fontsize=7.9, fontweight="bold", color=INK)
    ax2.text(2023.0, 5.12, "4.81 pp", ha="center", fontsize=7.9, fontweight="bold", color=INK)
    ax2.text(2025.8, 2.70, "3.26 pp", ha="right", fontsize=7.9, fontweight="bold", color=INK)
    ax2_r.text(2024.0, 23.3, "22.0 days", ha="center", fontsize=7.9, fontweight="bold", color=STEEL)

    h2, l2 = ax2.get_legend_handles_labels()
    h2r, l2r = ax2_r.get_legend_handles_labels()
    ax2.legend(h2 + h2r, l2 + l2r, loc="upper right", bbox_to_anchor=(0.99, 1.0), ncol=2, fontsize=7.8)

    ax2.set_xticks(years)
    ax2.set_xticklabels([str(int(y)) for y in years])
    add_source(fig, "Source: GPW Catalyst session bulletins (n = 439 developer series across 29 issuers, 2010-2026).", left=0.07)
    fig.savefig(out_path / "fig0_market_cycle_2010_2026.png")
    plt.close(fig)


def build_fig1_spread_fundamentals(df: pd.DataFrame, summary: dict, out_path: Path) -> None:
    """Figure 1: Spread vs. leverage across regimes and clustered OLS forest plot."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.1))
    fig.subplots_adjust(wspace=0.33, top=0.79, bottom=0.15, left=0.06, right=0.97)

    add_masthead(
        fig,
        "Primary Spreads Price Balance-Sheet Leverage Stronger in High-Rate Years",
        "GPW PLN developer bonds (2015-2021 vs. 2022-2026); issuer-clustered OLS estimates (max VIF = 3.20)",
        left=0.06,
        right=0.97,
    )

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
    for sub_df, col, lbl in [
        (r_low, STEEL, "2015-2021 (Low rates, n = 91)"),
        (r_high, TERRACOTTA, "2022-2026 (High rates, n = 88)"),
    ]:
        x = sub_df["fin_nd_z_leas_do_kw"].to_numpy()
        y = sub_df["spread_vs_wibor3m_szac_pp"].to_numpy()
        ax1.scatter(x, y, color=col, alpha=0.58, s=30, edgecolors="white", linewidths=0.4)
        slope, intercept, _, _, _ = stats.linregress(x, y)
        xg = np.linspace(x.min(), x.max(), 100)
        yg = intercept + slope * xg
        # 95% confidence band of simple fit
        se_fit = np.sqrt(
            np.sum((y - (intercept + slope * x)) ** 2) / (len(x) - 2)
            * (1.0 / len(x) + (xg - x.mean()) ** 2 / np.sum((x - x.mean()) ** 2))
        )
        t_crit = stats.t.ppf(0.975, df=len(x) - 2)
        ax1.fill_between(xg, yg - t_crit * se_fit, yg + t_crit * se_fit, color=col, alpha=0.14)
        ax1.plot(xg, yg, color=col, linewidth=2.1, label=lbl)

    b_low = ols_low["parametry"]["fin_nd_z_leas_do_kw"]
    b_high = ols_high["parametry"]["fin_nd_z_leas_do_kw"]
    ax1.text(
        0.02,
        0.96,
        f"Clustered OLS ND/Equity slope:\n"
        f"2015-2021: {b_low['coef']:+.2f} pp (p = {b_low['p_value']:.3f}, R2 = {ols_low['r2']:.3f})\n"
        f"2022-2026: {b_high['coef']:+.2f} pp (p < 0.001, R2 = {ols_high['r2']:.3f})",
        transform=ax1.transAxes,
        va="top",
        ha="left",
        fontsize=8.1,
        color=CHARCOAL,
    )
    ax1.set_xlim(-0.35, 2.35)
    ax1.set_ylim(0.8, 9.1)
    ax1.set_title("(A) Spread vs. Pre-Debut Net Leverage", loc="left", pad=8)
    ax1.set_xlabel("Pre-debut Net Debt (incl. IFRS 16) / Equity")
    ax1.set_ylabel("Estimated Primary Spread vs. WIBOR 3M (pp)")
    ax1.legend(loc="lower right")

    # Panel B: Forest plot
    style_axes(ax2, "x")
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
            p_l["coef"], y_pos[idx] + offset, xerr=1.96 * p_l["se_cluster"],
            fmt="o", color=STEEL, ecolor=STEEL, elinewidth=1.7, capsize=3.5, markersize=6.2,
            label="2015-2021 (14 clusters)" if idx == 0 else "",
        )
        ax2.errorbar(
            p_h["coef"], y_pos[idx] - offset, xerr=1.96 * p_h["se_cluster"],
            fmt="s", color=TERRACOTTA, ecolor=TERRACOTTA, elinewidth=1.7, capsize=3.5, markersize=5.8,
            label="2022-2026 (14 clusters)" if idx == 0 else "",
        )
        ax2.text(
            p_l["coef"], y_pos[idx] + offset + 0.11,
            f"{p_l['coef']:+.2f} (p={p_l['p_value']:.3f})" if p_l["p_value"] >= 0.001 else f"{p_l['coef']:+.2f} (p<0.001)",
            ha="center", va="bottom", fontsize=7.9, color=STEEL,
        )
        ax2.text(
            p_h["coef"], y_pos[idx] - offset - 0.12,
            f"{p_h['coef']:+.2f} (p={p_h['p_value']:.3f})" if p_h["p_value"] >= 0.001 else f"{p_h['coef']:+.2f} (p<0.001)",
            ha="center", va="top", fontsize=7.9, color=TERRACOTTA,
        )

    ax2.axvline(0.0, color=MUTED, linestyle="--", linewidth=1.0)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in vars_map])
    ax2.set_ylim(-0.62, 2.62)
    ax2.set_xlim(-2.15, 2.55)
    ax2.set_title("(B) Clustered OLS Coefficients & 95% CI", loc="left", pad=8)
    ax2.set_xlabel("Marginal Effect on Primary Spread (percentage points)")
    ax2.legend(loc="lower right")

    add_source(
        fig,
        "Source: Clustered OLS controls include EBITDA coverage (-0.020 / -0.013 pp), ROA, maturity, GPW RR venue, and Real HPI YoY. Pooled 2009-2026 High-Rate Regime: +0.491 pp (p = 0.0007).",
        left=0.06,
    )
    fig.savefig(out_path / "fig1_spread_fundamentals_regimes.png")
    plt.close(fig)


def build_fig2_collateral_selection(df: pd.DataFrame, out_path: Path) -> None:
    """Figure 2: Raincloud plots showing adverse selection of secured bonds."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 5.0))
    fig.subplots_adjust(wspace=0.28, top=0.79, bottom=0.15, left=0.06, right=0.97)

    add_masthead(
        fig,
        "Secured Bond Issues Carry Wider Spreads and Higher Pre-Debut Leverage",
        "Half-violin density, IQR bars (thick vertical), and median diamonds across 276 real-estate developer series",
        left=0.06,
        right=0.97,
    )

    sub = df[df["zabezpieczenie_0_1"].isin([0, 1])].copy()
    sub["Collateral"] = np.where(sub["zabezpieczenie_0_1"] == 1, "Secured", "Unsecured")
    rng = np.random.default_rng(42)

    style_axes(ax1, "y")
    specs_a = [
        (-0.22, sub[sub["Collateral"] == "Unsecured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), STEEL, -1.0),
        (0.22, sub[sub["Collateral"] == "Secured"]["spread_vs_wibor3m_szac_pp"].dropna().to_numpy(), TERRACOTTA, 1.0),
        (0.78, sub[sub["Collateral"] == "Unsecured"]["marza_kontrakt_pp"].dropna().to_numpy(), STEEL, -1.0),
        (1.22, sub[sub["Collateral"] == "Secured"]["marza_kontrakt_pp"].dropna().to_numpy(), TERRACOTTA, 1.0),
    ]
    for pos, vals, col, side in specs_a:
        st = draw_raincloud(ax1, vals, pos, col, rng, side=side, width=0.22)
        ax1.text(
            pos,
            st["hi_w"] + 0.25,
            f"{st['med']:.2f} pp\n(n={int(st['n'])})",
            ha="center",
            va="bottom",
            fontsize=7.9,
            color=col,
            fontweight="bold",
        )

    ax1.scatter([], [], color=STEEL, marker="s", s=55, label="Unsecured")
    ax1.scatter([], [], color=TERRACOTTA, marker="s", s=55, label="Secured")
    ax1.set_xticks([0.0, 1.0])
    ax1.set_xticklabels(["Est. Spread vs. WIBOR 3M", "Contractual Margin"])
    ax1.set_xlim(-0.55, 1.55)
    ax1.set_ylim(0.8, 9.0)
    ax1.text(0.5, 0.96, "Mann-Whitney: p = 3.19e-10 (Spread) | p = 2.39e-07 (Margin)", transform=ax1.transAxes, ha="center", va="top", fontsize=8.1, color=CHARCOAL)
    ax1.set_title("(A) Pricing Spread and Contractual Margin", loc="left", pad=8)
    ax1.set_ylabel("Percentage points over WIBOR (pp)")
    ax1.legend(loc="lower right")

    style_axes(ax2, "y")
    sub_b = sub[sub["fin_nd_z_leas_do_kw"].notna()]
    u_vals = sub_b[sub_b["Collateral"] == "Unsecured"]["fin_nd_z_leas_do_kw"].to_numpy()
    s_vals = sub_b[sub_b["Collateral"] == "Secured"]["fin_nd_z_leas_do_kw"].to_numpy()

    st_u = draw_raincloud(ax2, u_vals, 0.0, STEEL, rng, side=1.0, width=0.28)
    st_s = draw_raincloud(ax2, s_vals, 1.0, TERRACOTTA, rng, side=1.0, width=0.28)

    ax2.text(0.0, st_u["hi_w"] + 0.14, f"med = {st_u['med']:.3f}\n(n = {int(st_u['n'])})", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=STEEL)
    ax2.text(1.0, st_s["hi_w"] + 0.14, f"med = {st_s['med']:.3f}\n(n = {int(st_s['n'])})", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=TERRACOTTA)
    ax2.text(0.5, 0.96, "Mann-Whitney U = 3,298.5, p = 5.75e-07", transform=ax2.transAxes, ha="center", va="top", fontsize=8.1, color=CHARCOAL)

    ax2.set_xticks([0.0, 1.0])
    ax2.set_xticklabels(["Unsecured", "Secured"])
    ax2.set_xlim(-0.48, 1.55)
    ax2.set_ylim(-0.4, 2.75)
    ax2.set_title("(B) Pre-Debut Net Debt (IFRS 16) / Equity", loc="left", pad=8)
    ax2.set_xlabel("Issue Collateralization")
    ax2.set_ylabel("Net Debt (incl. IFRS 16) / Equity")

    add_source(fig, "Source: GPW Catalyst, bond terms, and pre-debut financials (all series with confirmed collateral status).", left=0.06)
    fig.savefig(out_path / "fig2_collateral_selection.png")
    plt.close(fig)


def build_fig3_liquidity_decay(
    df: pd.DataFrame, daily_path: Path, out_path: Path
) -> None:
    """Figure 3: Segment zero-trading incidence over 120 sessions & Cleveland dot plot."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.0))
    fig.subplots_adjust(wspace=0.45, top=0.79, bottom=0.15, left=0.06, right=0.97)

    add_masthead(
        fig,
        "Secondary Illiquidity Intensifies Rapidly Outside the Retail Regulated Segment",
        "Zero-trading session share across post-debut windows (left) and median active days in the first 30 sessions (right)",
        left=0.06,
        right=0.97,
    )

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
    win_labels = ["Sessions\n1-5", "Sessions\n6-20", "Sessions\n21-60", "Sessions\n61-120"]

    seg_styles = [
        ("BS ASO", "BS ASO (n=107)", MUTED, 2.0, "^", 2.0),
        ("GPW ASO", "GPW ASO (n=266)", STEEL, 2.2, "s", 2.0),
        ("GPW RR", "GPW RR (n=66)", TERRACOTTA, 2.4, "o", -4.5),
    ]
    for seg_key, seg_lbl, col, lw, mk, end_off in seg_styles:
        vals = seg_zero.loc[seg_key, ["1-5", "6-20", "21-60", "61-120"]].to_numpy()
        ax1.plot(x_idx, vals, color=col, linewidth=lw, marker=mk, markersize=6.0)
        for xi, yi in zip(x_idx, vals):
            y_shift = -4.2 if seg_key == "GPW RR" else (3.0 if xi in (0, 1) and seg_key == "GPW ASO" else (2.5 if seg_key == "BS ASO" else 3.0))
            if xi == 3:
                ax1.text(xi + 0.08, yi, f"{seg_lbl}\n{yi:.1f}%", va="center", ha="left", fontsize=7.9, fontweight="bold", color=col)
            else:
                ax1.text(xi, yi + y_shift, f"{yi:.1f}%", ha="center", va="bottom" if y_shift > 0 else "top", fontsize=7.9, color=col, fontweight="bold")

    ax1.text(0.02, 0.04, "Wilcoxon trade decay (1-5 vs 21-60): All series p = 1.69e-15 | GPW RR p = 4.77e-07", transform=ax1.transAxes, fontsize=7.9, color=CHARCOAL)
    ax1.set_xticks(x_idx)
    ax1.set_xticklabels(win_labels)
    ax1.set_xlim(-0.25, 4.15)
    ax1.set_ylim(6, 108)
    ax1.set_title("(A) Share of Sessions with Zero Trades (%)", loc="left", pad=8)
    ax1.set_ylabel("Mean Share of Zero-Trade Sessions (%)")

    # Panel B: Cleveland dot plot
    style_axes(ax2, "x")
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
    colors = [STEEL, STEEL, TERRACOTTA, MUTED, STEEL, TERRACOTTA]
    y_b = np.array([5.4, 4.4, 3.4, 2.0, 1.0, 0.0])

    for yi, val, col in zip(y_b, meds, colors):
        ax2.plot([0, val], [yi, yi], color="#CBD5E1", linewidth=2.2, zorder=2)
        ax2.scatter([val], [yi], color=col, s=75, zorder=4, edgecolors="white", linewidths=0.8)
        ax2.text(val + 0.85, yi, f"{val:.1f} days", va="center", ha="left", fontsize=8.4, fontweight="bold", color=INK)

    ax2.axhline(2.7, color="#CBD5E1", linestyle="--", linewidth=0.9)
    ax2.text(30.2, 4.4, "2015-21 vs 2022-26: p = 1.61e-12", ha="right", va="center", fontsize=8.0, color=CHARCOAL)
    ax2.text(30.2, 1.5, "Venues Kruskal-Wallis: H = 129.95, p = 6.04e-29", ha="right", va="center", fontsize=8.0, color=CHARCOAL)
    ax2.set_yticks(y_b)
    ax2.set_yticklabels(cats)
    ax2.set_xlim(-0.8, 31.2)
    ax2.set_ylim(-0.6, 6.0)
    ax2.set_title("(B) Median Active Days in First 30 Sessions", loc="left", pad=8)
    ax2.set_xlabel("Median Sessions with >= 1 Trade (out of 30)")

    add_source(fig, "Source: GPW Catalyst daily bulletins (n = 439 developer series). Clean 30-day prices hug par (100.30%-100.38%, p = 0.215).", left=0.06)
    fig.savefig(out_path / "fig3_liquidity_decay_and_segments.png")
    plt.close(fig)


def build_fig4_covenant_slack_and_distress(
    df: pd.DataFrame, daily_path: Path, out_path: Path
) -> None:
    """Figure 4: Covenant slack vs. margin & Ghelamco delayed repricing trajectories."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 5.1))
    fig.subplots_adjust(wspace=0.26, top=0.79, bottom=0.15, left=0.06, right=0.97)

    add_masthead(
        fig,
        "Covenant Slack Compresses Primary Margins, Yet Balance-Sheet Buffers Missed Delayed Distress",
        "Raw total-debt slack vs. contractual margin (left) and daily secondary clean prices of Ghelamco Invest vs. peers (right)",
        left=0.06,
        right=0.97,
    )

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
    ax1.fill_between(xg, yg - t_crit * se_fit, yg + t_crit * se_fit, color=MUTED, alpha=0.12)
    ax1.plot(xg, yg, color=CHARCOAL, linestyle="--", linewidth=1.7)

    ax1.scatter(pos["zapas_zadl_ogolne_pp"], pos["marza_kontrakt_pp"], color=STEEL, s=46, alpha=0.85, edgecolors="white", linewidths=0.5, label=f"Positive Raw Slack (n = {len(pos)})")
    ax1.scatter(neg["zapas_zadl_ogolne_pp"], neg["marza_kontrakt_pp"], color=OCHRE, marker="D", s=46, alpha=0.9, edgecolors="white", linewidths=0.5, label=f"Carve-out Anomaly < 0 pp (Cavatina, n = {len(neg)})")
    ax1.axvline(0.0, color=MUTED, linestyle=":", linewidth=1.1)

    ax1.text(0.02, 0.03, f"Spearman r = -0.530, p = 0.0006 (n = {len(s4)} PLN)\nNegative raw slack reflects customer-prepayment carve-outs.", transform=ax1.transAxes, va="bottom", ha="left", fontsize=8.0, color=CHARCOAL)
    ax1.set_xlim(-14.0, 35.5)
    ax1.set_ylim(1.0, 8.4)
    ax1.set_title("(A) Total-Debt Covenant Slack vs. Margin", loc="left", pad=8)
    ax1.set_xlabel("Raw Balance-Sheet Slack (Limit minus Liabilities/Assets, pp)")
    ax1.set_ylabel("Contractual Margin over WIBOR (pp)")
    ax1.legend(loc="upper right", fontsize=8.0)

    # Panel B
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
        ax2.plot(grp["session_dt"], grp["close_price_pct"], color=TERRACOTTA, alpha=0.25, linewidth=0.95)

    dist_med = d_dist.groupby("session_dt")["close_price_pct"].median().sort_index()
    hlth_med = d_hlth.groupby("session_dt")["close_price_pct"].median().sort_index()

    ax2.plot(hlth_med.index, hlth_med.values, color=STEEL, linewidth=2.2, label=f"Healthy 2022-2026 Peers Median (n = {len(healthy_tickers)})")
    ax2.plot(dist_med.index, dist_med.values, color=TERRACOTTA, linewidth=2.3, label=f"Ghelamco Invest Median (n = {len(distress_tickers)} < 80%)")
    ax2.axhline(80.0, color=MUTED, linestyle="--", linewidth=1.0)
    ax2.text(pd.Timestamp("2023-02-15"), 81.2, "80% distress threshold", fontsize=7.9, color=MUTED)

    ax2.annotate(
        "May 2025 repricing\n(median 317.5 sessions post-debut;\nguarantor slack was +29.7 pp)",
        xy=(pd.Timestamp("2025-05-15"), 78.0),
        xytext=(pd.Timestamp("2023-05-01"), 65.0),
        fontsize=8.0,
        color=CHARCOAL,
        arrowprops={"arrowstyle": "->", "color": TERRACOTTA, "lw": 1.2},
    )
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax2.set_xlim(pd.Timestamp("2023-01-15"), pd.Timestamp("2026-12-31"))
    ax2.set_ylim(46.0, 106.5)
    ax2.set_title("(B) Delayed Credit Repricing: Ghelamco vs. Market", loc="left", pad=8)
    ax2.set_xlabel("Trading Session Date")
    ax2.set_ylabel("Daily Clean Price (% of par)")
    ax2.legend(loc="lower left", fontsize=8.0)

    add_source(fig, "Source: Bond indentures (34 programs) and daily GPW Catalyst closing clean prices through 2026-12-14.", left=0.06)
    fig.savefig(out_path / "fig4_covenant_slack_and_distress.png")
    plt.close(fig)


def build_fig5_issuer_map(df: pd.DataFrame, out_path: Path) -> None:
    """Figure 5: Cross-sectional map of 24 Polish developers (leverage vs. spread)."""
    iss = (
        df.groupby(["spolka", "ma_biznesradar"])
        .agg(
            n=("ticker", "count"),
            sp=("spread_vs_wibor3m_szac_pp", "median"),
            ndkw=("fin_nd_z_leas_do_kw", "median"),
        )
        .reset_index()
    )
    iss = iss[iss["sp"].notna() & iss["ndkw"].notna()].copy()

    fig, ax = plt.subplots(figsize=(12.2, 5.8))
    fig.subplots_adjust(top=0.81, bottom=0.14, left=0.07, right=0.97)

    add_masthead(
        fig,
        "Risk-Pricing Landscape Across 24 Polish Real-Estate Developers",
        "Issuer median pre-debut Net Debt (incl. IFRS 16) / Equity vs. median primary spread over WIBOR 3M; marker area reflects number of series",
        left=0.07,
        right=0.97,
    )

    style_axes(ax, "both")

    # Cross-sectional linear fit across issuer medians
    x_i = iss["ndkw"].to_numpy()
    y_i = iss["sp"].to_numpy()
    slope, intercept, r_val, p_val, _ = stats.linregress(x_i, y_i)
    xg = np.linspace(-0.4, 1.6, 100)
    ax.plot(xg, intercept + slope * xg, color=MUTED, linestyle="--", linewidth=1.2, alpha=0.8, zorder=1)
    ax.text(1.60, intercept + slope * 1.60 - 0.52, f"Issuer fit: r = {r_val:+.2f} (p = {p_val:.3f})", ha="right", va="top", fontsize=8.1, color=MUTED, style="italic")

    gpw = iss[iss["ma_biznesradar"] == True]
    ngpw = iss[iss["ma_biznesradar"] == False]

    scale = 16.0
    ax.scatter(gpw["ndkw"], gpw["sp"], s=gpw["n"] * scale + 35, color=STEEL, alpha=0.72, edgecolors="white", linewidths=1.0, zorder=3)
    ax.scatter(ngpw["ndkw"], ngpw["sp"], s=ngpw["n"] * scale + 35, color=OCHRE, alpha=0.78, edgecolors="white", linewidths=1.0, zorder=3)
    ax.scatter([], [], s=85, color=STEEL, alpha=0.85, edgecolors="white", linewidths=0.8, label="Listed on GPW equity market (15 issuers)")
    ax.scatter([], [], s=85, color=OCHRE, alpha=0.85, edgecolors="white", linewidths=0.8, label="Non-listed / Delisted (9 issuers)")

    offsets = {
        "Dom Development": (0.04, -0.14, "left"),
        "Atal": (0.04, -0.13, "left"),
        "Inpro": (-0.04, -0.17, "right"),
        "Archicom": (-0.03, 0.14, "right"),
        "Robyg": (0.05, -0.12, "left"),
        "Develia": (-0.05, 0.14, "right"),
        "PHN": (0.04, -0.12, "left"),
        "Echo Investment": (0.06, -0.12, "left"),
        "Lokum Deweloper": (-0.05, 0.01, "right"),
        "Ronson Development": (0.05, -0.16, "left"),
        "Polnord": (-0.05, -0.02, "right"),
        "Marvipol Development": (-0.05, 0.08, "right"),
        "i2 Development": (0.04, -0.26, "left"),
        "Vantage Development": (0.06, 0.14, "left"),
        "7R": (0.04, 0.04, "left"),
        "GTC": (0.04, 0.11, "left"),
        "Murapol": (0.01, 0.23, "center"),
        "White Stone Development": (-0.05, 0.03, "right"),
        "Dekpol": (-0.04, 0.19, "right"),
        "Victoria Dom": (0.04, 0.24, "left"),
        "Cavatina Holding": (-0.04, -0.24, "right"),
        "BBI Development": (-0.05, 0.16, "right"),
        "Wikana": (-0.04, 0.16, "right"),
    }
    short_names = {
        "Ronson Development": "Ronson",
        "Marvipol Development": "Marvipol",
        "Vantage Development": "Vantage",
        "White Stone Development": "White Stone",
        "i2 Development": "i2 Dev.",
        "BBI Development": "BBI Dev.",
        "Lokum Deweloper": "Lokum",
    }

    for _, row in iss.iterrows():
        name = str(row["spolka"])
        if name == "Ghelamco Invest":
            ax.annotate(
                "Ghelamco Invest (60)",
                xy=(float(row["ndkw"]) + 0.03, float(row["sp"]) + 0.14),
                xytext=(0.76, 5.55),
                ha="left",
                va="center",
                fontsize=8.1,
                fontweight="bold",
                color="#7C4A0E",
                arrowprops={"arrowstyle": "->", "color": OCHRE, "lw": 1.0},
                zorder=6,
            )
            continue
        disp = short_names.get(name, name)
        dx, dy, ha = offsets.get(name, (0.03, 0.08, "left"))
        label_txt = f"{disp} ({int(row['n'])})" if row["n"] >= 20 or name in ("Dom Development", "Atal", "Cavatina Holding") else disp
        ax.text(
            row["ndkw"] + dx,
            row["sp"] + dy,
            label_txt,
            ha=ha,
            va="center",
            fontsize=7.9,
            fontweight="bold" if name in ("Cavatina Holding", "Dom Development", "Atal") else "normal",
            color=INK if row["ma_biznesradar"] else "#7C4A0E",
            zorder=5,
        )

    ax.set_xlim(-0.42, 1.65)
    ax.set_ylim(1.15, 6.55)
    ax.set_xlabel("Issuer Median Pre-Debut Net Debt (incl. IFRS 16) / Equity")
    ax.set_ylabel("Issuer Median Primary Spread vs. WIBOR 3M (pp)")
    ax.legend(loc="upper left", fontsize=8.4)
    add_source(fig, "Source: GPW Catalyst bulletins and issuer statements (24 of 29 developers with both pre-debut leverage and primary spread; bubble counts shown for >=20 series).", left=0.07)
    fig.savefig(out_path / "fig5_issuer_leverage_spread_map.png")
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

    build_fig0_market_cycle(df, args.out_dir)
    build_fig1_spread_fundamentals(df, summary, args.out_dir)
    build_fig2_collateral_selection(df, args.out_dir)
    build_fig3_liquidity_decay(df, daily_path, args.out_dir)
    build_fig4_covenant_slack_and_distress(df, daily_path, args.out_dir)
    build_fig5_issuer_map(df, args.out_dir)
    print(f"Generated 6 figures in: {args.out_dir}")


if __name__ == "__main__":
    main()
