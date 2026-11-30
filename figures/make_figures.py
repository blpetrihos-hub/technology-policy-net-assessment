"""Draw the four charts used in the paper.

Every number below is taken from the official source named beside it, and the
same source is cited under the figure in the paper. Each chart is written as
PNG (for the PDF) and SVG (for the website).

Usage:  python figures/make_figures.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent

INK = "#1c2430"
MUTED = "#6b7280"
GRID = "#d9dde3"
US = "#1f3a5f"      # navy
CHINA = "#b5443a"   # brick red
NEUTRAL = "#9aa3ae"
ACCENT = "#c8922a"  # ochre, used to pick out one bar

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"],
    "font.size": 9.5,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.edgecolor": GRID,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "svg.fonttype": "none",
    "figure.dpi": 100,
})


def finish(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=300, facecolor="white")
    fig.savefig(OUT / f"{name}.svg", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def fig_chips():
    # CRS R47523: appropriations in the CHIPS Act of 2022 (Division A of P.L. 117-167), FY2022-FY2027.
    funds = [
        ("Commerce: manufacturing incentives", 39.0),
        ("Commerce: research and development", 11.0),
        ("Defense: CHIPS defense fund", 2.0),
        ("State: international fund (ITSI)", 0.5),
        ("NSF: workforce and education", 0.2),
    ]
    total = 52.7
    labels = [f[0] for f in funds][::-1]
    values = [f[1] for f in funds][::-1]
    colors = [ACCENT if "ITSI" in l else US for l in labels]
    fig, ax = plt.subplots(figsize=(6.5, 2.9))
    bars = ax.barh(labels, values, color=colors, height=0.62)
    for bar, v in zip(bars, values):
        ax.text(v + 0.5, bar.get_y() + bar.get_height() / 2,
                f"${v:g} bn  ({v / total:.1%})", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, 50)
    ax.set_xlabel("Appropriated, FY2022–FY2027 (US$ billion)", color=MUTED)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    finish(fig, "fig2_chips_appropriations")


def fig_rd():
    # National Science Board, Science and Engineering Indicators 2026, Figure 23:
    # share of global R&D expenditures (per cent), purchasing power parity.
    years = [2000, 2010, 2024]
    series = [
        ("United States", [38.9, 31.2, 29.0], US, 2.4),
        ("China", [4.8, 16.2, 29.6], CHINA, 2.4),
        ("EU-27", [23.6, 21.0, 17.6], NEUTRAL, 1.6),
        ("Japan", [14.3, 10.7, 6.7], "#c3c9d1", 1.6),
    ]
    fig, ax = plt.subplots(figsize=(6.5, 3.3))
    for name, vals, color, lw in series:
        ax.plot(years, vals, color=color, linewidth=lw, marker="o", markersize=4.5)
        dy = {"United States": -2.6, "China": 1.6}.get(name, 0)
        ax.text(2024.6, vals[-1] + dy, f"{name}  {vals[-1]:.1f}%", va="center", fontsize=9,
                color=color if name in ("United States", "China") else MUTED,
                fontweight="bold" if name in ("United States", "China") else "normal")
        ax.text(1999.4, vals[0], f"{vals[0]:.1f}%", va="center", ha="right", fontsize=8.5, color=MUTED)
    ax.set_xticks(years)
    ax.set_xlim(1997, 2033.5)
    ax.set_ylim(0, 43)
    ax.set_ylabel("Share of global R&D spending (%)", color=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", colors=MUTED)
    fig.tight_layout()
    finish(fig, "fig1_rd_shares")


def fig_fdi():
    # UNCTAD, World Investment Report 2026, chapter I: FDI inflows, US$ billion.
    # Latin America and the Caribbean excludes Caribbean offshore financial centres.
    regions = ["Africa", "Latin America and\nthe Caribbean"]
    v2024 = [94, 165]
    v2025 = [70, 188]
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    width = 0.34
    xs = range(len(regions))
    b1 = ax.bar([x - width / 2 for x in xs], v2024, width, color="#aab4c0", label="2024")
    b2 = ax.bar([x + width / 2 for x in xs], v2025, width, color=US, label="2025")
    b3 = ax.bar([2 + width / 2], [277], width, color=NEUTRAL)
    for bars in (b1, b2, b3):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 4, f"${bar.get_height():.0f} bn",
                    ha="center", fontsize=9, color=INK)
    ax.text(0, 118, "−26%", ha="center", fontsize=9, color=CHINA, fontweight="bold")
    ax.text(1, 212, "+14%", ha="center", fontsize=9, color=US, fontweight="bold")
    ax.set_xticks([0, 1, 2 + width / 2])
    ax.set_xticklabels(regions + ["United States\n(2025, for scale)"])
    ax.set_ylim(0, 320)
    ax.set_ylabel("FDI inflows (US$ billion)", color=MUTED)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0, colors=INK)
    ax.tick_params(axis="y", colors=MUTED)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    fig.tight_layout()
    finish(fig, "fig3_fdi_inflows")


def fig_minerals():
    # IEA, Global Critical Minerals Outlook 2026: China's share of global refining or
    # processing. The IEA gives copper as "just under 50%" and graphite as "over 90%".
    items = [
        ("Copper refining capacity", 50, "just under 50%"),
        ("Lithium refining", 70, "70%"),
        ("Cobalt refining", 75, "75%"),
        ("Magnet rare earth separation", 85, "85%"),
        ("Battery-grade graphite", 90, "over 90%"),
    ]
    labels = [i[0] for i in items][::-1]
    values = [i[1] for i in items][::-1]
    notes = [i[2] for i in items][::-1]
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ax.barh(labels, [100] * len(values), color="#eceff3", height=0.6)
    bars = ax.barh(labels, values, color=CHINA, height=0.6)
    for bar, note in zip(bars, notes):
        ax.text(bar.get_width() - 1.5, bar.get_y() + bar.get_height() / 2, note,
                va="center", ha="right", fontsize=9, color="white", fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("China's share of world total (%)", color=MUTED)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    finish(fig, "fig4_mineral_refining")


if __name__ == "__main__":
    fig_rd()
    fig_chips()
    fig_fdi()
    fig_minerals()
