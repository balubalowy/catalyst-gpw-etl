"""
Market-wide GPW Catalyst macro figures (2010 Q1 - 2026 Q4).

Generates 3 two-panel publication figures (300 DPI PNG) from catalyst.parquet:
- fig_cat1_market_size_quarterly.png: Active issuers & ISINs per quarter
- fig_cat2_turnover_monthly_quarterly.png: Monthly rolling order-book turnover & block-trade share
- fig_cat3_corporate_stress_and_liquidity.png: Corporate distress (<80% / <50%) & zero-trade share
"""

from __future__ import annotations

import argparse
from pathlib import Path

from matplotlib.lines import Line2D
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


INK = "#111827"
CHARCOAL = "#374151"
MUTED = "#6B7280"
NAVY = "#1E3A5F"
STEEL = "#2B5B84"
TERRACOTTA = "#B44332"
BRONZE = "#7C5C3E"
SLATE_BLUE = "#6488A6"
OCHRE = "#C27D2C"
GRID = "#E5E7EB"
BAND = "#F3F4F6"

CAT_MAP = {
    "Obligacje korporacyjne": "Corporate",
    "Obligacje komunalne": "Municipal & EIB",
    "Obligacje komunalne i EBI": "Municipal & EIB",
    "Listy zastawne hipoteczne": "Covered Bonds",
    "Listy zastawne publiczne": "Covered Bonds",
    "Obligacje spółdzielcze": "Cooperative",
    "Obligacje skarbowe i BGK": "Treasury & BGK",
}

CAT_COLORS = {
    "Corporate": TERRACOTTA,
    "Municipal & EIB": BRONZE,
    "Treasury & BGK": NAVY,
    "Covered Bonds": SLATE_BLUE,
    "Cooperative": OCHRE,
}


def configure_style() -> None:
    """Apply clean journal figure styling consistent with developer bond charts."""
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
            "xtick.labelsize": 8.3,
            "ytick.labelsize": 8.3,
            "xtick.color": CHARCOAL,
            "ytick.color": CHARCOAL,
            "legend.fontsize": 8.2,
            "legend.frameon": False,
            "savefig.dpi": 300,
            "savefig.facecolor": "white",
        }
    )


def style_axes(ax: plt.Axes, grid_axis: str = "y") -> None:
    """Apply clean left/bottom spines and single-axis subtle gridlines."""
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
    """Render editorial top rule, title, and muted quantitative subtitle."""
    rule = Line2D([left, right], [0.968, 0.968], transform=fig.transFigure, color=INK, linewidth=1.6)
    fig.add_artist(rule)
    fig.text(left, 0.946, title, fontsize=12.0, fontweight="bold", color=INK, va="top", ha="left")
    fig.text(left, 0.902, subtitle, fontsize=8.9, color=MUTED, va="top", ha="left")


def add_source(fig: plt.Figure, text: str, left: float = 0.06) -> None:
    """Render muted bottom source note."""
    fig.text(left, 0.022, text, fontsize=7.6, color=MUTED, va="bottom", ha="left")


def load_catalyst_frame(parquet_path: Path) -> pd.DataFrame:
    """Load and normalize Catalyst daily rows from 2010 Q1 through 2026 Q4."""
    cp = pd.read_parquet(
        parquet_path,
        columns=[
            "session_date",
            "isin",
            "ticker",
            "category",
            "currency",
            "close_price_pct",
            "trades_count",
            "turnover_value_thous",
            "block_turnover_thous",
        ],
    )
    cp["cat"] = cp["category"].map(CAT_MAP)
    cp = cp[cp["cat"].notna()].copy()
    dt = pd.to_datetime(cp["session_date"])
    cp["dt"] = dt
    cp["yq"] = dt.dt.to_period("Q")
    cp["ym"] = dt.dt.to_period("M")
    cp = cp[cp["yq"] >= "2010Q1"].copy()
    cp["issuer_code"] = (
        cp["ticker"]
        .fillna("")
        .str.extract(r"^([A-Z0-9]{2,4}?)(?=\d{4}$)", expand=False)
        .fillna(cp["ticker"].str[:3])
    )
    return cp


def build_cat1_market_size(cp: pd.DataFrame, out_dir: Path) -> None:
    """Figure Cat-1: Quarterly active issuers and listed ISINs by bond category."""
    q_iss = cp.groupby(["yq", "cat"])["issuer_code"].nunique().unstack(fill_value=0).sort_index()
    q_ser = cp.groupby(["yq", "cat"])["isin"].nunique().unstack(fill_value=0).sort_index()
    dates = q_iss.index.to_timestamp()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    fig.subplots_adjust(wspace=0.26, top=0.79, bottom=0.14, left=0.06, right=0.92)

    add_masthead(
        fig,
        "GPW Catalyst Market Size & Structural Shift (2010 Q1 - 2026 Q4)",
        "Quarterly active issuer codes (left) and listed ISIN series (right) across all bond categories; Treasury & BGK reported in bulletins since 2018-04",
        left=0.06,
        right=0.92,
    )

    order = ["Corporate", "Municipal & EIB", "Covered Bonds", "Treasury & BGK", "Cooperative"]
    for ax in (ax1, ax2):
        ax.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=BAND, alpha=0.75, zorder=0)

    # Panel A: Active issuers per quarter
    style_axes(ax1, "y")
    for cat in order:
        s = q_iss[cat]
        mask = s > 0 if cat == "Treasury & BGK" else pd.Series(True, index=s.index)
        lw = 2.3 if cat in ("Corporate", "Municipal & EIB") else 1.5
        ax1.plot(dates[mask], s[mask], color=CAT_COLORS[cat], linewidth=lw, label=cat)

    # Peak & end labels on Panel A
    corp_peak_idx = q_iss["Corporate"].idxmax()
    ax1.scatter([corp_peak_idx.to_timestamp()], [q_iss.loc[corp_peak_idx, "Corporate"]], color=TERRACOTTA, s=28, zorder=5)
    ax1.text(corp_peak_idx.to_timestamp() + pd.Timedelta(days=150), q_iss.loc[corp_peak_idx, "Corporate"] + 6, f"Peak: {int(q_iss.loc[corp_peak_idx, 'Corporate'])} ({corp_peak_idx})", ha="left", va="bottom", fontsize=7.7, fontweight="bold", color=TERRACOTTA)

    end_x = dates[-1] + pd.Timedelta(days=65)
    end_offsets_a = {"Municipal & EIB": 6, "Corporate": -7, "Treasury & BGK": 4, "Covered Bonds": 2, "Cooperative": -4}
    for cat in order:
        val = int(q_iss[cat].iloc[-1])
        ax1.text(end_x, val + end_offsets_a[cat], f"{cat.split(' ')[0]}: {val}", va="center", ha="left", fontsize=7.6, fontweight="bold" if cat in ("Corporate", "Municipal & EIB") else "normal", color=CAT_COLORS[cat])

    xticks_even = [pd.Timestamp(f"{y}-01-01") for y in range(2010, 2027, 2)]
    ax1.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2029-08-01"))
    ax1.set_ylim(0, 248)
    ax1.set_xticks(xticks_even)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title("(A) Active Issuers per Quarter", loc="left", pad=8)
    ax1.set_ylabel("Unique issuer codes per quarter")
    ax1.legend(loc="upper left", ncol=2, fontsize=7.7)

    # Panel B: Listed ISINs per quarter
    style_axes(ax2, "y")
    for cat in order:
        s = q_ser[cat]
        mask = s > 0 if cat == "Treasury & BGK" else pd.Series(True, index=s.index)
        lw = 2.3 if cat in ("Corporate", "Municipal & EIB") else 1.5
        ax2.plot(dates[mask], s[mask], color=CAT_COLORS[cat], linewidth=lw)

    ser_peak_idx = q_ser["Corporate"].idxmax()
    ax2.scatter([ser_peak_idx.to_timestamp()], [q_ser.loc[ser_peak_idx, "Corporate"]], color=TERRACOTTA, s=28, zorder=5)
    ax2.text(ser_peak_idx.to_timestamp(), q_ser.loc[ser_peak_idx, "Corporate"] + 12, f"Corp. peak: {int(q_ser.loc[ser_peak_idx, 'Corporate'])}\n({ser_peak_idx})", ha="center", va="bottom", fontsize=7.7, fontweight="bold", color=TERRACOTTA)

    mun_peak_idx = q_ser["Municipal & EIB"].idxmax()
    ax2.scatter([mun_peak_idx.to_timestamp()], [q_ser.loc[mun_peak_idx, "Municipal & EIB"]], color=BRONZE, s=28, zorder=5)
    ax2.text(mun_peak_idx.to_timestamp() - pd.Timedelta(days=360), q_ser.loc[mun_peak_idx, "Municipal & EIB"] + 10, f"Muni peak: {int(q_ser.loc[mun_peak_idx, 'Municipal & EIB'])}", ha="right", va="bottom", fontsize=7.7, fontweight="bold", color=BRONZE)

    end_offsets_b = {"Municipal & EIB": 0, "Corporate": 0, "Treasury & BGK": 6, "Covered Bonds": 8, "Cooperative": -10}
    for cat in order:
        val = int(q_ser[cat].iloc[-1])
        ax2.text(end_x, val + end_offsets_b[cat], f"{cat.split(' ')[0]}: {val}", va="center", ha="left", fontsize=7.6, fontweight="bold" if cat in ("Corporate", "Municipal & EIB") else "normal", color=CAT_COLORS[cat])

    ax2.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2029-08-01"))
    ax2.set_ylim(0, 585)
    ax2.set_xticks(xticks_even)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title("(B) Listed Bond Series (ISINs) per Quarter", loc="left", pad=8)
    ax2.set_ylabel("Unique ISINs traded/quoted per quarter")

    add_source(fig, "Source: GPW Catalyst daily bulletins (2010 Q1 - 2026 Q4, n = 2,240,804 rows). Legacy Municipal and Municipal & EIB series merged for continuity.", left=0.06)
    fig.savefig(out_dir / "fig_cat1_market_size_quarterly.png")
    plt.close(fig)


def build_cat2_turnover(cp: pd.DataFrame, out_dir: Path) -> None:
    """Figure Cat-2: Monthly 3M rolling PLN order-book turnover & quarterly block share."""
    pln = cp[cp["currency"] == "PLN"].copy()
    m_ord = pln.groupby(["ym", "cat"])["turnover_value_thous"].sum().unstack(fill_value=0).sort_index() / 1000.0
    m_roll = m_ord.rolling(3, min_periods=1).mean()
    m_dates = m_roll.index.to_timestamp()

    q_ord = pln.groupby("yq")["turnover_value_thous"].sum().sort_index() / 1000.0
    q_blk = pln.groupby("yq")["block_turnover_thous"].sum().sort_index() / 1000.0
    q_tot = q_ord + q_blk
    blk_share = (q_blk / q_tot.replace(0, np.nan)) * 100.0
    q_dates = q_ord.index.to_timestamp()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.2))
    fig.subplots_adjust(wspace=0.28, top=0.79, bottom=0.14, left=0.06, right=0.93)

    add_masthead(
        fig,
        "GPW Catalyst Secondary Liquidity: Order-Book & Block Turnover (2010-2026)",
        "3-month trailing average of monthly PLN order-book turnover excluding blocks (left) and quarterly order-book vs. block volume (right)",
        left=0.06,
        right=0.93,
    )

    # Panel A: Monthly 3M rolling order-book turnover
    style_axes(ax1, "y")
    ax1.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=BAND, alpha=0.75, zorder=0)

    other_cats = [c for c in ("Municipal & EIB", "Covered Bonds", "Cooperative") if c in m_roll.columns]
    m_other = m_roll[other_cats].sum(axis=1)

    t_mask = m_roll["Treasury & BGK"] > 0
    ax1.plot(m_dates, m_other, color=BRONZE, linewidth=1.35, alpha=0.85, label="Municipal, Covered & Coop.")
    ax1.plot(m_dates, m_roll["Corporate"], color=TERRACOTTA, linewidth=2.2, label="Corporate bonds")
    ax1.plot(m_dates[t_mask], m_roll["Treasury & BGK"][t_mask], color=NAVY, linewidth=2.0, label="Treasury & BGK (from 2018-04)")

    corp_pk = m_roll["Corporate"].idxmax()
    tr_pk = m_roll["Treasury & BGK"].idxmax()
    ax1.text(corp_pk.to_timestamp(), m_roll.loc[corp_pk, "Corporate"] + 16, f"Corp. peak\n{m_roll.loc[corp_pk, 'Corporate']:.0f}M", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=TERRACOTTA)
    ax1.text(tr_pk.to_timestamp(), m_roll.loc[tr_pk, "Treasury & BGK"] + 16, f"Treasury peak\n{m_roll.loc[tr_pk, 'Treasury & BGK']:.0f}M", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=NAVY)

    ax1.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2027-03-01"))
    ax1.set_ylim(0, 690)
    ax1.xaxis.set_major_locator(mdates.YearLocator(2))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title("(A) Monthly Order-Book Turnover (3M Avg, PLN M)", loc="left", pad=8)
    ax1.set_ylabel("Monthly turnover excl. blocks (PLN million)")
    ax1.legend(loc="upper left", fontsize=7.9)

    # Panel B: Quarterly Order-Book vs Block turnover + block share %
    style_axes(ax2, "y")
    bar_w = 68
    ax2.bar(q_dates, q_ord.values, width=bar_w, color=STEEL, alpha=0.80, label="Order-book turnover (PLN M)")
    ax2.bar(q_dates, q_blk.values, bottom=q_ord.values, width=bar_w, color=OCHRE, alpha=0.85, label="Block / off-book trades (PLN M)")
    ax2.set_xlim(pd.Timestamp("2009-10-01"), pd.Timestamp("2027-04-01"))
    ax2.set_ylim(0, 2550)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title("(B) Quarterly Total Turnover & Block Share", loc="left", pad=8)
    ax2.set_ylabel("Quarterly PLN turnover (PLN million)")

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color("#9CA3AF")
    ax2_r.plot(q_dates, blk_share.rolling(4, min_periods=1).mean(), color=INK, linewidth=1.6, linestyle="--", label="Block share 4Q avg (%, right)")
    ax2_r.set_ylim(0, 100)
    ax2_r.set_ylabel("Block trades share of total (%)", color=CHARCOAL)
    ax2_r.grid(False)

    h2, l2 = ax2.get_legend_handles_labels()
    h2r, l2r = ax2_r.get_legend_handles_labels()
    ax2.legend(h2 + h2r, l2 + l2r, loc="upper left", fontsize=7.7)

    add_source(fig, "Source: GPW Catalyst daily bulletins (PLN-denominated sessions, 2010 Q1 - 2026 Q4).", left=0.06)
    fig.savefig(out_dir / "fig_cat2_turnover_monthly_quarterly.png")
    plt.close(fig)


def build_cat3_stress_and_liquidity(cp: pd.DataFrame, out_dir: Path) -> None:
    """Figure Cat-3: Corporate distress share (<80% / <50%) and zero-trade session share."""
    corp = cp[(cp["cat"] == "Corporate") & (cp["yq"] >= "2011Q1")].copy()

    c_min = corp[corp["close_price_pct"].notna()].groupby(["yq", "isin"])["close_price_pct"].min().reset_index()
    c_min["d80"] = (c_min["close_price_pct"] < 80.0).astype(float) * 100.0
    c_min["d50"] = (c_min["close_price_pct"] < 50.0).astype(float) * 100.0
    q_st = c_min.groupby("yq")[["d80", "d50"]].mean().sort_index()
    q_zero = corp.groupby("yq")["trades_count"].apply(lambda x: (x.fillna(0) == 0).mean() * 100.0).sort_index()

    dates = q_st.index.to_timestamp()
    z_dates = q_zero.index.to_timestamp()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.1))
    fig.subplots_adjust(wspace=0.26, top=0.79, bottom=0.14, left=0.06, right=0.97)

    add_masthead(
        fig,
        "Corporate Bond Market Stress & Zero-Trading Incidence on Catalyst (2011-2026)",
        "Quarterly share of listed corporate ISINs trading below 80% and 50% of par (left) and share of sessions with zero trades (right)",
        left=0.06,
        right=0.97,
    )

    for ax in (ax1, ax2):
        ax.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=BAND, alpha=0.75, zorder=0)

    # Panel A: Corporate distress shares
    style_axes(ax1, "y")
    ax1.fill_between(dates, 0, q_st["d80"], color=TERRACOTTA, alpha=0.18)
    ax1.plot(dates, q_st["d80"], color=TERRACOTTA, linewidth=2.1, label="Clean price < 80% of par (%)")
    ax1.fill_between(dates, 0, q_st["d50"], color=INK, alpha=0.14)
    ax1.plot(dates, q_st["d50"], color=INK, linewidth=1.7, label="Deep distress < 50% of par (%)")

    pk_q = q_st["d80"].idxmax()
    ax1.text(pk_q.to_timestamp(), q_st.loc[pk_q, "d80"] + 0.5, f"Peak: {q_st.loc[pk_q, 'd80']:.1f}%\n({pk_q})", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=TERRACOTTA)
    ax1.annotate(
        f"2024 Q4: {q_st.loc['2024Q4', 'd80']:.1f}%",
        xy=(pd.Timestamp("2024-10-01"), 0.05),
        xytext=(pd.Timestamp("2024-03-15"), 2.3),
        ha="center",
        va="bottom",
        fontsize=7.8,
        color=CHARCOAL,
        arrowprops={"arrowstyle": "-", "color": MUTED, "lw": 0.8},
    )
    ax1.text(dates[-1], q_st["d80"].iloc[-1] + 0.7, f"2026 Q4: {q_st['d80'].iloc[-1]:.1f}%", ha="right", va="bottom", fontsize=7.8, fontweight="bold", color=TERRACOTTA)

    ax1.set_xlim(pd.Timestamp("2011-01-01"), pd.Timestamp("2027-03-01"))
    ax1.set_ylim(0, 15.2)
    ax1.xaxis.set_major_locator(mdates.YearLocator(2))
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title("(A) Distressed Share Among Corporate ISINs", loc="left", pad=8)
    ax1.set_ylabel("Share of quarterly quoted corporate ISINs (%)")
    ax1.legend(loc="upper left", fontsize=8.0)

    # Panel B: Quarterly zero-trading share
    style_axes(ax2, "y")
    z_roll = q_zero.rolling(4, min_periods=1).mean()
    ax2.plot(z_dates, q_zero.values, color=STEEL, linewidth=1.2, alpha=0.55, label="Quarterly zero-trade share (%)")
    ax2.plot(z_dates, z_roll.values, color=INK, linewidth=2.2, label="4-quarter rolling average (%)")

    min_q = q_zero.idxmin()
    ax2.scatter([min_q.to_timestamp()], [q_zero.loc[min_q]], color=TERRACOTTA, s=30, zorder=5)
    ax2.text(min_q.to_timestamp(), q_zero.loc[min_q] - 2.8, f"Min: {q_zero.loc[min_q]:.1f}%\n({min_q})", ha="center", va="top", fontsize=7.8, fontweight="bold", color=TERRACOTTA)
    ax2.text(z_dates[0] + pd.Timedelta(days=30), 90.8, f"{q_zero.iloc[0]:.1f}%", ha="left", va="bottom", fontsize=7.8, color=CHARCOAL)
    ax2.text(z_dates[-1], q_zero.iloc[-1] + 2.2, f"2026 Q4:\n{q_zero.iloc[-1]:.1f}%", ha="right", va="bottom", fontsize=7.8, fontweight="bold", color=INK)

    ax2.set_xlim(pd.Timestamp("2011-01-01"), pd.Timestamp("2027-03-01"))
    ax2.set_ylim(52, 95)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title("(B) Corporate Zero-Trade Session Share", loc="left", pad=8)
    ax2.set_ylabel("Share of sessions with trades_count == 0 (%)")
    ax2.legend(loc="upper right", fontsize=8.0)

    add_source(fig, "Source: GPW Catalyst corporate bonds (2011 Q1 - 2026 Q4, >= 90 ISINs per quarter).", left=0.06)
    fig.savefig(out_dir / "fig_cat3_corporate_stress_and_liquidity.png")
    plt.close(fig)


def generate_market_figures(data_dir: Path, out_dir: Path) -> None:
    """Entry point callable both standalone and from the main figure pipeline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    configure_style()
    cp = load_catalyst_frame(data_dir / "catalyst.parquet")
    build_cat1_market_size(cp, out_dir)
    build_cat2_turnover(cp, out_dir)
    build_cat3_stress_and_liquidity(cp, out_dir)
    print(f"Generated 3 market-wide Catalyst figures in: {out_dir}")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate market-wide Catalyst macro figures.")
    parser.add_argument("--data-dir", type=Path, default=root / "data")
    parser.add_argument("--out-dir", type=Path, default=root / "assets" / "figures")
    args = parser.parse_args()
    generate_market_figures(args.data_dir, args.out_dir)


if __name__ == "__main__":
    main()
