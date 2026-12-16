"""
Market-wide GPW Catalyst macro figures (2010 Q1 - 2026 Q4) in academic journal style.

Generates 3 two-panel serif figures (300 DPI PNG) from catalyst.parquet
with minimal in-plot text so statistical details sit in document captions.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


C_INK = "#111827"
C_NAVY = "#1D4E89"
C_RED = "#A63429"
C_BRONZE = "#7C5C3E"
C_SLATE = "#5B7C99"
C_OCHRE = "#B5651D"
C_GRAY = "#4B5563"
C_GRID = "#D1D5DB"
C_BAND = "#F3F4F6"

CAT_MAP = {
    "Obligacje korporacyjne": "Corporate",
    "Obligacje komunalne": "Municipal & EIB",
    "Obligacje komunalne i EBI": "Municipal & EIB",
    "Listy zastawne hipoteczne": "Covered Bonds",
    "Listy zastawne publiczne": "Covered Bonds",
    "Obligacje spółdzielcze": "Cooperative",
    "Obligacje skarbowe i BGK": "Treasury & BGK",
}

CAT_STYLES = {
    "Corporate": {"color": C_RED, "ls": "-", "lw": 1.9},
    "Municipal & EIB": {"color": C_NAVY, "ls": "--", "lw": 1.8},
    "Treasury & BGK": {"color": C_INK, "ls": "-", "lw": 1.6},
    "Covered Bonds": {"color": C_SLATE, "ls": "-.", "lw": 1.4},
    "Cooperative": {"color": C_OCHRE, "ls": ":", "lw": 1.5},
}

TEXTS = {
    "en": {
        "cats": {
            "Corporate": "Corporate",
            "Municipal & EIB": "Municipal & EIB",
            "Treasury & BGK": "Treasury & BGK (since 2018-04)",
            "Covered Bonds": "Covered bonds",
            "Cooperative": "Cooperative",
        },
        "cat1_a_title": "Panel A: Active issuers per quarter",
        "cat1_a_ylabel": "Unique issuer codes",
        "cat1_b_title": "Panel B: Listed bond series (ISINs) per quarter",
        "cat1_b_ylabel": "Unique ISINs",
        "cat2_a_title": "Panel A: Monthly order-book turnover (3M avg.)",
        "cat2_a_ylabel": "Turnover excl. blocks (PLN million)",
        "cat2_leg_other": "Municipal, covered & coop.",
        "cat2_leg_corp": "Corporate",
        "cat2_leg_tr": "Treasury & BGK (since 2018-04)",
        "cat2_b_title": "Panel B: Quarterly turnover and block-trade share",
        "cat2_b_ylabel": "Quarterly turnover (PLN million)",
        "cat2_b_rylabel": "Block share (%)",
        "cat2_leg_ord": "Order-book turnover",
        "cat2_leg_blk": "Block trades",
        "cat2_leg_sh": "Block share (4Q avg., right)",
        "cat3_a_title": "Panel A: Share of corporate ISINs in discount",
        "cat3_a_ylabel": "Quoted corporate ISINs (%)",
        "cat3_leg_80": "Clean price < 80% of par",
        "cat3_leg_50": "Clean price < 50% of par",
        "cat3_b_title": "Panel B: Corporate zero-trade session share",
        "cat3_b_ylabel": "Sessions with zero trades (%)",
        "cat3_leg_q": "Quarterly share",
        "cat3_leg_r": "4-quarter moving average",
    },
    "pl": {
        "cats": {
            "Corporate": "Korporacyjne",
            "Municipal & EIB": "Komunalne i EBI",
            "Treasury & BGK": "Skarbowe i BGK (od 2018-04)",
            "Covered Bonds": "Listy zastawne",
            "Cooperative": "Spółdzielcze",
        },
        "cat1_a_title": "Panel A: Aktywni emitenci w kwartale",
        "cat1_a_ylabel": "Liczba kodów emitentów",
        "cat1_b_title": "Panel B: Notowane serie (ISIN) w kwartale",
        "cat1_b_ylabel": "Liczba unikalnych serii ISIN",
        "cat2_a_title": "Panel A: Miesięczny obrót sesyjny (średnia 3M)",
        "cat2_a_ylabel": "Obrót bez pakietów (mln PLN)",
        "cat2_leg_other": "Komunalne, listy i spółdz.",
        "cat2_leg_corp": "Korporacyjne",
        "cat2_leg_tr": "Skarbowe i BGK (od 2018-04)",
        "cat2_b_title": "Panel B: Obrót kwartalny i udział pakietów",
        "cat2_b_ylabel": "Obrót kwartalny (mln PLN)",
        "cat2_b_rylabel": "Udział pakietów (%)",
        "cat2_leg_ord": "Obrót sesyjny",
        "cat2_leg_blk": "Transakcje pakietowe",
        "cat2_leg_sh": "Udział pakietów (śr. 4Q, prawa)",
        "cat3_a_title": "Panel A: Odsetek serii korporacyjnych w dyskoncie",
        "cat3_a_ylabel": "Kwotowane serie ISIN (%)",
        "cat3_leg_80": "Kurs czysty < 80% nominału",
        "cat3_leg_50": "Kurs czysty < 50% nominału",
        "cat3_b_title": "Panel B: Odsetek sesji bez obrotu (korporacyjne)",
        "cat3_b_ylabel": "Sesje z zerowym obrotem (%)",
        "cat3_leg_q": "Udział kwartalny",
        "cat3_leg_r": "Średnia krocząca 4Q",
    },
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
    """Remove top/right spines and keep thin dark axes."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.tick_params(axis="both", length=3.0, width=0.65, color="#333333")
    ax.grid(False)
    if grid_axis in ("x", "y", "both"):
        ax.grid(True, axis=grid_axis, color=C_GRID, linestyle=":", linewidth=0.55)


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


def build_cat1_market_size(cp: pd.DataFrame, out_dir: Path, lang: str) -> None:
    """Figure Cat-1: Quarterly active issuers and listed ISINs by category."""
    t = TEXTS[lang]
    q_iss = cp.groupby(["yq", "cat"])["issuer_code"].nunique().unstack(fill_value=0).sort_index()
    q_ser = cp.groupby(["yq", "cat"])["isin"].nunique().unstack(fill_value=0).sort_index()
    dates = q_iss.index.to_timestamp()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.4))
    fig.subplots_adjust(wspace=0.23, top=0.84, bottom=0.14, left=0.07, right=0.98)

    order = ["Corporate", "Municipal & EIB", "Treasury & BGK", "Covered Bonds", "Cooperative"]
    xticks_even = [pd.Timestamp(f"{y}-01-01") for y in range(2010, 2027, 2)]

    for ax in (ax1, ax2):
        ax.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=C_BAND, alpha=0.7, zorder=0)

    style_axes(ax1, "y")
    for cat in order:
        s = q_iss[cat]
        mask = s > 0 if cat == "Treasury & BGK" else pd.Series(True, index=s.index)
        st = CAT_STYLES[cat]
        ax1.plot(dates[mask], s[mask], color=st["color"], linestyle=st["ls"], linewidth=st["lw"], label=t["cats"][cat])

    ax1.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2027-03-01"))
    ax1.set_ylim(0, 210)
    ax1.set_xticks(xticks_even)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title(t["cat1_a_title"], loc="left", pad=8)
    ax1.set_ylabel(t["cat1_a_ylabel"])

    style_axes(ax2, "y")
    for cat in order:
        s = q_ser[cat]
        mask = s > 0 if cat == "Treasury & BGK" else pd.Series(True, index=s.index)
        st = CAT_STYLES[cat]
        ax2.plot(dates[mask], s[mask], color=st["color"], linestyle=st["ls"], linewidth=st["lw"])

    ax2.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2027-03-01"))
    ax2.set_ylim(0, 560)
    ax2.set_xticks(xticks_even)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title(t["cat1_b_title"], loc="left", pad=8)
    ax2.set_ylabel(t["cat1_b_ylabel"])

    h, lbls = ax1.get_legend_handles_labels()
    fig.legend(h, lbls, loc="upper center", bbox_to_anchor=(0.52, 0.99), ncol=5, fontsize=8.0)
    fig.savefig(out_dir / "fig_cat1_market_size_quarterly.png")
    plt.close(fig)


def build_cat2_turnover(cp: pd.DataFrame, out_dir: Path, lang: str) -> None:
    """Figure Cat-2: Monthly 3M rolling PLN order-book turnover & quarterly block share."""
    t = TEXTS[lang]
    pln = cp[cp["currency"] == "PLN"].copy()
    m_ord = pln.groupby(["ym", "cat"])["turnover_value_thous"].sum().unstack(fill_value=0).sort_index() / 1000.0
    m_roll = m_ord.rolling(3, min_periods=1).mean()
    m_dates = m_roll.index.to_timestamp()

    q_ord = pln.groupby("yq")["turnover_value_thous"].sum().sort_index() / 1000.0
    q_blk = pln.groupby("yq")["block_turnover_thous"].sum().sort_index() / 1000.0
    blk_share = (q_blk / (q_ord + q_blk).replace(0, np.nan)) * 100.0
    q_dates = q_ord.index.to_timestamp()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    fig.subplots_adjust(wspace=0.27, top=0.88, bottom=0.14, left=0.07, right=0.93)
    xticks_even = [pd.Timestamp(f"{y}-01-01") for y in range(2010, 2027, 2)]

    style_axes(ax1, "y")
    ax1.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=C_BAND, alpha=0.7, zorder=0)
    other_cats = [c for c in ("Municipal & EIB", "Covered Bonds", "Cooperative") if c in m_roll.columns]
    m_other = m_roll[other_cats].sum(axis=1)
    t_mask = m_roll["Treasury & BGK"] > 0

    ax1.plot(m_dates, m_roll["Corporate"], color=C_RED, linewidth=1.9, linestyle="-", label=t["cat2_leg_corp"])
    ax1.plot(m_dates[t_mask], m_roll["Treasury & BGK"][t_mask], color=C_INK, linewidth=1.7, linestyle="--", label=t["cat2_leg_tr"])
    ax1.plot(m_dates, m_other, color=C_SLATE, linewidth=1.3, linestyle=":", label=t["cat2_leg_other"])

    ax1.set_xlim(pd.Timestamp("2010-01-01"), pd.Timestamp("2027-03-01"))
    ax1.set_ylim(0, 660)
    ax1.set_xticks(xticks_even)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title(t["cat2_a_title"], loc="left", pad=8)
    ax1.set_ylabel(t["cat2_a_ylabel"])
    ax1.legend(loc="upper left", fontsize=7.8)

    style_axes(ax2, "y")
    bar_w = 66
    ax2.bar(q_dates, q_ord.values, width=bar_w, color=C_NAVY, alpha=0.78, label=t["cat2_leg_ord"])
    ax2.bar(q_dates, q_blk.values, bottom=q_ord.values, width=bar_w, color=C_OCHRE, alpha=0.82, label=t["cat2_leg_blk"])
    ax2.set_xlim(pd.Timestamp("2009-10-01"), pd.Timestamp("2027-04-01"))
    ax2.set_ylim(0, 2450)
    ax2.set_xticks(xticks_even)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title(t["cat2_b_title"], loc="left", pad=8)
    ax2.set_ylabel(t["cat2_b_ylabel"])

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color("#333333")
    ax2_r.spines["right"].set_linewidth(0.65)
    ax2_r.tick_params(axis="y", length=3.0, width=0.65, color="#333333")
    ax2_r.plot(q_dates, blk_share.rolling(4, min_periods=1).mean(), color=C_INK, linewidth=1.4, linestyle="--", label=t["cat2_leg_sh"])
    ax2_r.set_ylim(0, 100)
    ax2_r.set_ylabel(t["cat2_b_rylabel"], color="#333333")
    ax2_r.grid(False)

    h2, l2 = ax2.get_legend_handles_labels()
    h2r, l2r = ax2_r.get_legend_handles_labels()
    ax2.legend(h2 + h2r, l2 + l2r, loc="upper left", fontsize=7.7)

    fig.savefig(out_dir / "fig_cat2_turnover_monthly_quarterly.png")
    plt.close(fig)


def build_cat3_stress_and_liquidity(cp: pd.DataFrame, out_dir: Path, lang: str) -> None:
    """Figure Cat-3: Corporate distress share (<80% / <50%) and zero-trade session share."""
    t = TEXTS[lang]
    corp = cp[(cp["cat"] == "Corporate") & (cp["yq"] >= "2011Q1")].copy()

    c_min = corp[corp["close_price_pct"].notna()].groupby(["yq", "isin"])["close_price_pct"].min().reset_index()
    c_min["d80"] = (c_min["close_price_pct"] < 80.0).astype(float) * 100.0
    c_min["d50"] = (c_min["close_price_pct"] < 50.0).astype(float) * 100.0
    q_st = c_min.groupby("yq")[["d80", "d50"]].mean().sort_index()
    q_zero = corp.groupby("yq")["trades_count"].apply(lambda x: (x.fillna(0) == 0).mean() * 100.0).sort_index()

    dates = q_st.index.to_timestamp()
    z_dates = q_zero.index.to_timestamp()
    xticks_even = [pd.Timestamp(f"{y}-01-01") for y in range(2012, 2027, 2)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3))
    fig.subplots_adjust(wspace=0.24, top=0.88, bottom=0.14, left=0.07, right=0.98)

    for ax in (ax1, ax2):
        ax.axvspan(pd.Timestamp("2022-01-01"), pd.Timestamp("2027-01-01"), color=C_BAND, alpha=0.7, zorder=0)

    style_axes(ax1, "y")
    ax1.fill_between(dates, 0, q_st["d80"], color=C_RED, alpha=0.12)
    ax1.plot(dates, q_st["d80"], color=C_RED, linewidth=1.8, linestyle="-", label=t["cat3_leg_80"])
    ax1.plot(dates, q_st["d50"], color=C_INK, linewidth=1.5, linestyle="--", label=t["cat3_leg_50"])

    ax1.set_xlim(pd.Timestamp("2011-01-01"), pd.Timestamp("2027-03-01"))
    ax1.set_ylim(0, 14.2)
    ax1.set_xticks(xticks_even)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax1.set_title(t["cat3_a_title"], loc="left", pad=8)
    ax1.set_ylabel(t["cat3_a_ylabel"])
    ax1.legend(loc="upper left", fontsize=7.9)

    style_axes(ax2, "y")
    z_roll = q_zero.rolling(4, min_periods=1).mean()
    ax2.plot(z_dates, q_zero.values, color=C_NAVY, linewidth=1.1, alpha=0.45, linestyle="-", label=t["cat3_leg_q"])
    ax2.plot(z_dates, z_roll.values, color=C_INK, linewidth=2.0, linestyle="-", label=t["cat3_leg_r"])

    ax2.set_xlim(pd.Timestamp("2011-01-01"), pd.Timestamp("2027-03-01"))
    ax2.set_ylim(55, 95)
    ax2.set_xticks(xticks_even)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax2.set_title(t["cat3_b_title"], loc="left", pad=8)
    ax2.set_ylabel(t["cat3_b_ylabel"])
    ax2.legend(loc="upper right", fontsize=7.9)

    fig.savefig(out_dir / "fig_cat3_corporate_stress_and_liquidity.png")
    plt.close(fig)


def generate_market_figures(data_dir: Path, out_dir: Path, lang_mode: str = "both") -> None:
    """Generate Catalyst macro figures into out_dir/pl and/or out_dir/en."""
    configure_style()
    cp = load_catalyst_frame(data_dir / "catalyst.parquet")
    langs = ["pl", "en"] if lang_mode == "both" else [lang_mode]
    for lang in langs:
        target = out_dir / lang
        target.mkdir(parents=True, exist_ok=True)
        build_cat1_market_size(cp, target, lang)
        build_cat2_turnover(cp, target, lang)
        build_cat3_stress_and_liquidity(cp, target, lang)
        print(f"Generated 3 market-wide Catalyst figures ({lang}) in: {target}")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate market-wide Catalyst macro figures.")
    parser.add_argument("--data-dir", type=Path, default=root / "data")
    parser.add_argument("--out-dir", type=Path, default=root / "assets" / "figures")
    parser.add_argument("--lang", choices=["pl", "en", "both"], default="both")
    args = parser.parse_args()
    generate_market_figures(args.data_dir, args.out_dir, args.lang)


if __name__ == "__main__":
    main()
