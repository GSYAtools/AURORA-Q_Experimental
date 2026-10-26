"""Build Fig. 2, the methodological benchmark schematic.

The figure summarises the frozen experimental design, not the numerical
results. It reads the control order and K_main from the source code, so the
six nested prefixes shown in the panel cannot drift from the protocol.

Usage:
    ~/.venvs/aurora-q/bin/python scripts/make_fig2_benchmark.py
"""

from pathlib import Path
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.optimization.controls import CONTROL_ORDER, K_MAIN


OUT = ROOT.parent / "Fig2_AURORAQ_Benchmark.pdf"
PREVIEW = Path(tempfile.gettempdir()) / "fig2_auroraq_preview.png"

TEXT = "#1A202C"
MUTED = "#4A5568"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 7.2,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.linewidth": 0,
    }
)


def add_box(ax, x0, y0, x1, y1, text, face, edge, fontsize=7.2, weight="normal"):
    patch = FancyBboxPatch(
        (x0, y0),
        x1 - x0,
        y1 - y0,
        boxstyle="round,pad=0.22,rounding_size=0.8",
        linewidth=1.0,
        edgecolor=edge,
        facecolor=face,
        zorder=2,
    )
    ax.add_patch(patch)
    ax.text(
        (x0 + x1) / 2,
        (y0 + y1) / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=TEXT,
        fontweight=weight,
        linespacing=1.22,
        zorder=3,
    )


def add_arrow(ax, x0, y0, x1, y1, color=MUTED, lw=1.0):
    ax.add_patch(
        FancyArrowPatch(
            (x0, y0),
            (x1, y1),
            arrowstyle="-|>",
            mutation_scale=8,
            linewidth=lw,
            color=color,
            shrinkA=0,
            shrinkB=0,
            zorder=4,
        )
    )


def main():
    fig, ax = plt.subplots(figsize=(7.2, 4.25))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    # ---------------------------------------------------------------- row 1
    add_box(
        ax,
        2,
        44,
        19,
        56,
        "DataSense CIC IIoT 2025\n90,391 attack windows\n136,800 benign windows",
        "#E8F1F5",
        "#2A6F7F",
    )
    add_box(
        ax,
        22,
        44,
        36,
        56,
        "Device-specific KRI\n$V$: volume\n$S$: surface\n$D$: disruption\n$\\tau = 0.99$",
        "#EAF4EA",
        "#3C7A4A",
        fontsize=6.9,
    )
    add_box(
        ax,
        39,
        44,
        54,
        56,
        "21 risk scenarios\n$E_i = \\mathrm{mean}(V,S,D)$\n$\\rho_i = \\mathrm{risk}_i / \\sum \\mathrm{risk}$",
        "#EAF4EA",
        "#3C7A4A",
        fontsize=6.7,
    )
    add_box(
        ax,
        57,
        44,
        72,
        56,
        "Applicability $A$\n$21 \\times 16$ raw entries\nrow-normalised",
        "#FFF4E0",
        "#B7791F",
    )
    add_box(
        ax,
        75,
        44,
        98,
        56,
        "QUBO\n$Q_0$ rounded to 6 decimals\n$Q = Q_0 + P(\\sum_j x_j - K)^2$",
        "#FFF4E0",
        "#B7791F",
        fontsize=6.8,
    )

    for x0, x1 in ((19, 22), (36, 39), (54, 57), (72, 75)):
        add_arrow(ax, x0 + 0.2, 50, x1 - 0.2, 50)

    # ---------------------------------------------------------------- row 2
    ax.text(
        12,
        40.6,
        "Frozen control order (nested prefixes)",
        ha="left",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color=TEXT,
    )

    n_controls = len(CONTROL_ORDER)
    square_w = 4.9
    gap = 0.35
    x_start = 12.0
    y0, y1 = 30.0, 36.8
    cmap = plt.cm.Blues
    for i, control in enumerate(CONTROL_ORDER):
        x0 = x_start + i * (square_w + gap)
        shade = 0.13 + 0.42 * i / (n_controls - 1)
        ax.add_patch(
            FancyBboxPatch(
                (x0, y0),
                square_w,
                y1 - y0,
                boxstyle="round,pad=0.04,rounding_size=0.35",
                linewidth=0.8,
                edgecolor="#2A6F7F",
                facecolor=cmap(shade),
                zorder=2,
            )
        )
        ax.text(
            x0 + square_w / 2,
            (y0 + y1) / 2,
            control,
            ha="center",
            va="center",
            fontsize=6.6,
            color=TEXT,
            zorder=3,
        )

    # Nested-prefix brackets. All start at the first control and end at n.
    bracket_levels = [24.6, 23.7, 22.8, 21.9, 21.0, 20.1]
    for level, n in zip(bracket_levels, (6, 8, 10, 12, 14, 16)):
        x_end = x_start + n * (square_w + gap) - gap
        ax.plot([x_start, x_end], [level, level], color=MUTED, lw=0.7, zorder=2)
        ax.plot([x_start, x_start], [level - 0.25, level + 0.25], color=MUTED, lw=0.7)
        ax.plot([x_end, x_end], [level - 0.25, level + 0.25], color=MUTED, lw=0.7)
        ax.text(
            x_start - 0.8,
            level,
            f"$n={n}$, $K={K_MAIN[n]}$",
            ha="right",
            va="center",
            fontsize=6.2,
            color=MUTED,
        )

    ax.text(
        12,
        18.6,
        "Each $n$ uses the first $n$ controls; "
        "$K_{\\mathrm{main}}(n) = \\lfloor 3n/8 + 1/2 \\rfloor$.",
        ha="left",
        va="center",
        fontsize=6.5,
        color=MUTED,
        style="italic",
    )

    # A thin visual link from the QUBO box to the benchmark panel.
    add_arrow(ax, 86.5, 43.8, 86.5, 37.2, color="#B7791F", lw=0.8)
    ax.text(87.2, 40.5, "six QUBOs", ha="left", va="center", fontsize=6.0, color="#8A5A12")

    # ---------------------------------------------------------------- row 3
    ax.text(
        2,
        16.4,
        "Solvers and evaluation",
        ha="left",
        va="center",
        fontsize=8.0,
        fontweight="bold",
        color=TEXT,
    )

    add_box(
        ax,
        2,
        10.6,
        30,
        15.6,
        "Exact references\nexhaustive enumeration; OR-Tools CP-SAT",
        "#EEF2F7",
        "#3B5B7A",
        fontsize=6.6,
    )
    add_box(
        ax,
        2,
        5.3,
        30,
        10.0,
        "Classical approximate\ngreedy; thermal SA (30 seeds)",
        "#EEF2F7",
        "#3B5B7A",
        fontsize=6.6,
    )
    add_box(
        ax,
        2,
        1.4,
        30,
        4.9,
        "Quantum-assisted\nQAOA $p=1$ (10 seeds); Aer, 1,024 shots",
        "#EEF2F7",
        "#3B5B7A",
        fontsize=6.5,
    )

    for y in (13.1, 7.65, 3.15):
        add_arrow(ax, 30.3, y, 34.5, y)

    add_box(
        ax,
        34.8,
        1.4,
        64,
        15.6,
        "Evaluation\n$Gap_F$\nTCI / TGI\noptimum hit rate\nwall-clock time",
        "#F3EAF6",
        "#6B4C7A",
        fontsize=6.8,
    )

    add_box(
        ax,
        68,
        1.4,
        98,
        15.6,
        "Protocol invariants\n"
        "same $A$ and $\\rho$ for every solver\n"
        "weights 0.60 / 0.25 / 0.15\n"
        "$P=2.0$; $K_{\\mathrm{main}}$\n"
        "6-decimal $Q_0$\n"
        "no post-hoc tuning",
        "#F7F7F7",
        "#6B7280",
        fontsize=6.5,
    )

    fig.subplots_adjust(left=0.005, right=0.995, top=0.995, bottom=0.005)
    fig.savefig(OUT, bbox_inches="tight", pad_inches=0.02)
    fig.savefig(PREVIEW, dpi=220, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    print(f"written {OUT}")
    print(f"preview {PREVIEW}")


if __name__ == "__main__":
    main()
