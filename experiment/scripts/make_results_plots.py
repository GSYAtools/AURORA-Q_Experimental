"""Generate one independent LaTeX-ready figure per comparison from frozen results.

This generator never runs a solver. It reads only the frozen JSON outputs
(results/experiment_results.json and results/sensitivity_results.json) in
read-only mode and writes eight separate figures into results/plots/: six
comparative results plots, the Section 3 framework overview (07), and the
Section 6.2/6.4 classical Q0 coupling graph (08). By default it produces
vector PDFs (pdf.fonttype = 42, bbox_inches = 'tight') in a clean LaTeX-ready
layout; annotated chrome and PNG previews are optional.

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/make_results_plots.py
    ~/.venvs/aurora-q/bin/python scripts/make_results_plots.py --format pdf,png
    ~/.venvs/aurora-q/bin/python scripts/make_results_plots.py --with-chrome --format pdf,png
    ~/.venvs/aurora-q/bin/python scripts/make_results_plots.py --only 01,03
    ~/.venvs/aurora-q/bin/python scripts/make_results_plots.py --no-sensitivity
"""

import argparse
import hashlib
import json
import math
import statistics
from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch  # noqa: E402
from matplotlib.ticker import FuncFormatter, SymmetricalLogLocator  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
DEFAULT_PRIMARY = RESULTS / "experiment_results.json"
DEFAULT_SENSITIVITY = RESULTS / "sensitivity_results.json"
DEFAULT_OUT_DIR = RESULTS / "plots"

TEXT = "#1A202C"
MUTED = "#4A5568"
GRID = "#E2E8F0"

# Distinct colors and markers shared by every figure; QAOA is always marked as
# a classical simulation, never as QPU hardware.
ALGOS = [
    ("exact", "Exhaustive", "#1A202C", "o"),
    ("ortools", "CP-SAT", "#2A6F7F", "s"),
    ("greedy", "Greedy", "#3C7A4A", "^"),
    ("sa", "SA (30 runs)", "#C05621", "D"),
    ("qaoa", "QAOA p=1 (sim.)", "#4C51BF", "v"),
]
COLOR = {key: color for key, _, color, _ in ALGOS}
MARKER = {key: marker for key, _, _, marker in ALGOS}
LABEL = {key: label for key, label, _, _ in ALGOS}
OFFSET = {"exact": -0.20, "ortools": -0.10, "greedy": 0.00, "sa": 0.12, "qaoa": 0.24}

VARIANTS = [
    ("tau95", r"$\tau=0.95$"),
    ("tau995", r"$\tau=0.995$"),
    ("role", "Role"),
    ("sens1", "SENS1"),
    ("sens2", "SENS2"),
    ("klow", r"$K_{\mathrm{low}}$"),
    ("khigh", r"$K_{\mathrm{high}}$"),
]

HIT_TOL = 1e-9
# Nominal canvas sizes; bbox_inches='tight' crops them to ~6.6 x 4.0 in
# (~6.6 x 5.7 in for the two-panel sensitivity figure).
FIGSIZE_CLEAN = (7.0, 4.5)
FIGSIZE_CLEAN_TALL = (7.3, 5.9)
FIGSIZE_CHROME = (8.0, 4.9)
FIGSIZE_CHROME_TALL = (8.0, 6.2)

# Runtime configuration set by main().
CLEAN = True
FORMATS = ("pdf",)
DPI = 300

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.8,
        "axes.titlesize": 10.0,
        "axes.labelsize": 9.2,
        "xtick.labelsize": 8.4,
        "ytick.labelsize": 8.4,
        "legend.fontsize": 8.0,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E0",
        "axes.linewidth": 0.8,
    }
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(primary):
    """Primary campaign instances sorted by n, without importing src."""
    items = sorted(primary["instances"].values(), key=lambda r: int(r["n"]))
    if not items:
        raise RuntimeError("primary JSON contains no instances")
    return items


def gaps_and_deltas(values, reference):
    """Relative gap and absolute delta of a list of F0 values."""
    gaps = [(v - reference) / (abs(reference) + 1e-12) for v in values]
    deltas = [abs(v - reference) for v in values]
    return gaps, deltas


def series_for_instance(rec):
    """Per-algorithm relative gaps, absolute deltas and F0 values."""
    ref = float(rec["exact"]["F0"])
    sa_vals = [float(run["F0"]) for run in rec["sa"]["runs"]]
    qaoa_vals = [float(run["F0"]) for run in rec["qaoa"]["runs"] if run.get("feasible_run")]
    values = {
        "exact": [ref],
        "ortools": [float(rec["ortools"]["F0"])],
        "greedy": [float(rec["greedy"]["F0"])],
        "sa": sa_vals,
        "qaoa": qaoa_vals,
    }
    return {key: gaps_and_deltas(vals, ref) for key, vals in values.items()}


def summary_stats(vals):
    return min(vals), statistics.median(vals), max(vals)


def figsize(tall=False):
    if CLEAN:
        return FIGSIZE_CLEAN_TALL if tall else FIGSIZE_CLEAN
    return FIGSIZE_CHROME_TALL if tall else FIGSIZE_CHROME


def style_axis(ax):
    ax.grid(True, color=GRID, linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(colors=MUTED, length=3)


def add_chrome(fig, title, subtitle=None, footnote=None):
    """Full titles/subtitles/footers only in --with-chrome mode."""
    if CLEAN:
        return
    fig.text(0.02, 0.955, title, fontsize=12.0, fontweight="bold", color=TEXT, va="top")
    if subtitle:
        fig.text(0.02, 0.905, subtitle, fontsize=8.5, color=MUTED, va="top")
    if footnote:
        fig.text(0.02, 0.015, footnote, fontsize=7.0, color=MUTED, va="bottom", linespacing=1.45)


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if "png" in FORMATS:
        png_path = path.with_suffix(".png")
        fig.savefig(png_path, dpi=DPI, bbox_inches="tight")
        print(f"  {png_path}")
    if "pdf" in FORMATS:
        pdf_path = path.with_suffix(".pdf")
        fig.savefig(pdf_path, bbox_inches="tight")
        print(f"  {pdf_path}")
    plt.close(fig)


def errorbar_series(
    ax, xs, key, stats_per_n, color,
    suppress_lower_at=(), linestyle="-", label=True,
):
    """stats_per_n: list of (best, median, worst) tuples, one per instance.

    For sizes in suppress_lower_at the downward (median-to-best) whisker is
    omitted and the best value is marked with a hollow symbol instead, so a
    wide best-to-median spread does not look like a bar dropping to zero.
    """
    x = [v + OFFSET[key] for v in xs]
    med = [t[1] for t in stats_per_n]
    yerr = [
        [
            0.0 if v in suppress_lower_at else max(0.0, t[1] - t[0])
            for v, t in zip(xs, stats_per_n)
        ],
        [max(0.0, t[2] - t[1]) for t in stats_per_n],
    ]
    ax.errorbar(
        x,
        med,
        yerr=yerr,
        color=color,
        marker=MARKER[key],
        markersize=5.2,
        linewidth=1.4,
        capsize=2.5,
        elinewidth=1.0,
        linestyle=linestyle,
        label=(
            LABEL[key] + " (median, range)" if label is True
            else (label or "_nolegend_")
        ),
        zorder=3 if key == "qaoa" else 2,
    )
    for v, t in zip(xs, stats_per_n):
        if v in suppress_lower_at and t[0] < t[1] - 1e-12:
            ax.scatter(
                [v + OFFSET[key]],
                [t[0]],
                s=36,
                facecolors="white",
                edgecolors=color,
                marker=MARKER[key],
                linewidths=1.1,
                zorder=5,
            )


def n6_note(recs):
    """Automatic n = 6 caveat built from the frozen numbers (English)."""
    r6 = next(r for r in recs if int(r["n"]) == 6)
    gaps, deltas = series_for_instance(r6)["sa"]
    return (
        r"at $n=6$, $|F_0^*| = "
        f"{abs(float(r6['exact']['F0'])):.6f}$ (nearly zero), so SA median "
        rf"$\mathrm{{Gap}}_F = {statistics.median(gaps):.2f}$ while median "
        rf"$|\Delta F_0| = {statistics.median(deltas):.6f}$."
    )


def common_footnote(primary_path, sensitivity_path=None, n6_text=None):
    parts = [f"Source: {primary_path.name}"]
    if sensitivity_path is not None:
        parts.append(f" and {sensitivity_path.name}")
    lines = [
        " · ".join(parts) + " (frozen campaign; no solvers re-run).",
        "QAOA p=1: ideal classical simulation with Qiskit Aer/statevector, not a QPU.",
    ]
    if n6_text:
        lines.append(
            r"$\mathrm{Gap}_F = (F_0 - F_0^*) / (|F_0^*| + 10^{-12})$; " + n6_text
        )
    return "\n".join(lines)


def fig_01_relative_gap(recs, primary_path, sensitivity_path, out_dir):
    xs = [int(r["n"]) for r in recs]
    series = [series_for_instance(r) for r in recs]
    fig = plt.figure(figsize=figsize())
    ax = fig.add_axes([0.13, 0.20, 0.83, 0.72] if CLEAN else [0.11, 0.25, 0.85, 0.58])
    style_axis(ax)
    add_chrome(
        fig,
        r"Relative solution quality: median $\mathrm{Gap}_F$ by algorithm",
        r"Exact $F_0^*$ from exhaustive enumeration and CP-SAT · lower is better · $n=6$ flagged for near-zero denominator",
        common_footnote(primary_path, None, n6_text=n6_note(recs)),
    )
    ax.axhline(0, color="#A0AEC0", linewidth=0.9, linestyle="--", zorder=1)
    for key in ("exact", "ortools", "greedy"):
        ys = [statistics.median(s[key][0]) for s in series]
        ax.scatter(
            [v + OFFSET[key] for v in xs],
            ys,
            color=COLOR[key],
            marker=MARKER[key],
            s=30,
            label=LABEL[key] + r" ($\mathrm{Gap}_F=0$)",
            zorder=4,
        )
    for key in ("sa", "qaoa"):
        stats = [summary_stats(s[key][0]) for s in series]
        if key == "sa":
            # Disconnect the n = 6 outlier from the rest of the series so no
            # steep connecting line or downward whisker suggests a drop to 0.
            errorbar_series(
                ax, xs[:1], key, stats[:1], COLOR[key],
                suppress_lower_at=(6,), linestyle="None",
            )
            errorbar_series(ax, xs[1:], key, stats[1:], COLOR[key], label=False)
        else:
            errorbar_series(ax, xs, key, stats, COLOR[key])
    ax.set_yscale("symlog", linthresh=0.5)
    ax.yaxis.set_major_locator(SymmetricalLogLocator(linthresh=0.5, base=10))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}"))
    ax.set_ylim(-0.02, 400)
    ax.set_xlim(5.5, 16.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"n={n}" for n in xs])
    ax.set_ylabel(
        r"$\mathrm{Gap}_F$ (symlog)" if CLEAN else r"$\mathrm{Gap}_F$ (symlog, linthresh = 0.5)"
    )
    ax.set_xlabel(
        "Instance size $n$" if CLEAN else "Instance size $n$ ($K$ = 2, 3, 4, 5, 5, 6)"
    )
    ax.legend(
        loc="upper right",
        ncol=2,
        frameon=False,
        columnspacing=1.1,
    )

    s6 = series[0]
    sa6_gap = statistics.median(s6["sa"][0])
    sa6_delta = statistics.median(s6["sa"][1])
    if CLEAN:
        # Single short direct-readout marker; full explanation belongs in the caption.
        ax.text(
            6 + OFFSET["sa"] + 0.18,
            sa6_gap,
            f"{sa6_gap:.2f}*",
            fontsize=7.4,
            color=COLOR["sa"],
            va="center",
            ha="left",
            zorder=6,
        )
    else:
        sa6_hits = sum(1 for g in s6["sa"][0] if abs(g) <= HIT_TOL)
        ax.annotate(
            rf"SA n=6: median $\mathrm{{Gap}}_F = {sa6_gap:.2f}$" + "\n"
            rf"median $|\Delta F_0| = {sa6_delta:.6f}$" + "\n"
            f"best 0 ({sa6_hits}/30); hollow = best",
            xy=(6 + OFFSET["sa"], sa6_gap),
            xytext=(6.9, 8),
            fontsize=7.8,
            color=COLOR["sa"],
            bbox=dict(boxstyle="round,pad=0.3", fc="#FFF7ED", ec=COLOR["sa"], lw=0.8),
            arrowprops=dict(arrowstyle="->", color=COLOR["sa"], lw=1.0),
            zorder=5,
        )
    save(fig, out_dir / "01_relative_gap.pdf")


def fig_02_absolute_delta(recs, primary_path, sensitivity_path, out_dir):
    xs = [int(r["n"]) for r in recs]
    series = [series_for_instance(r) for r in recs]
    fig = plt.figure(figsize=figsize())
    ax = fig.add_axes([0.13, 0.20, 0.83, 0.72] if CLEAN else [0.11, 0.25, 0.85, 0.58])
    style_axis(ax)
    add_chrome(
        fig,
        r"Absolute solution quality: median $|\Delta F_0|$ by algorithm",
        r"Deviation from the exact optimum $F_0^*$ · linear companion to $\mathrm{Gap}_F$ without the $n=6$ denominator effect",
        common_footnote(primary_path, None, n6_text=n6_note(recs)),
    )
    ax.axhline(0, color="#A0AEC0", linewidth=0.9, linestyle="--", zorder=1)
    for key in ("exact", "ortools", "greedy"):
        ys = [statistics.median(s[key][1]) for s in series]
        ax.scatter(
            [v + OFFSET[key] for v in xs],
            ys,
            color=COLOR[key],
            marker=MARKER[key],
            s=30,
            label=LABEL[key] + r" ($|\Delta F_0|\approx 0$)",
            zorder=4,
        )
    for key in ("sa", "qaoa"):
        errorbar_series(
            ax,
            xs,
            key,
            [summary_stats(s[key][1]) for s in series],
            COLOR[key],
            suppress_lower_at=(6,) if key == "sa" else (),
        )
    ax.set_ylim(-0.003, 0.062)
    ax.set_yticks([0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06])
    ax.set_xlim(5.5, 16.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"n={n}" for n in xs])
    ax.set_ylabel(
        r"$|\Delta F_0|$" if CLEAN else r"$|\Delta F_0| = |F_0(x) - F_0^*|$"
    )
    ax.set_xlabel(
        "Instance size $n$" if CLEAN else "Instance size $n$ ($K$ = 2, 3, 4, 5, 5, 6)"
    )
    ax.legend(
        loc="upper right",
        ncol=2,
        frameon=False,
        columnspacing=1.1,
    )
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:.3f}"))

    sa6_delta = statistics.median(series[0]["sa"][1])
    if CLEAN:
        ax.text(
            6 + OFFSET["sa"] + 0.18,
            sa6_delta,
            f"{sa6_delta:.4f}*",
            fontsize=7.4,
            color=COLOR["sa"],
            va="center",
            ha="left",
            zorder=6,
        )
    else:
        sa6_gap = statistics.median(series[0]["sa"][0])
        sa6_hits = sum(1 for g in series[0]["sa"][0] if abs(g) <= HIT_TOL)
        ax.annotate(
            rf"SA n=6: median $|\Delta F_0| = {sa6_delta:.6f}$" + "\n"
            rf"$\mathrm{{Gap}}_F = {sa6_gap:.2f}$" + "\n"
            f"best 0 ({sa6_hits}/30); hollow = best",
            xy=(6 + OFFSET["sa"], sa6_delta),
            xytext=(6.9, 0.020),
            fontsize=7.8,
            color=COLOR["sa"],
            bbox=dict(boxstyle="round,pad=0.3", fc="#FFF7ED", ec=COLOR["sa"], lw=0.8),
            arrowprops=dict(arrowstyle="->", color=COLOR["sa"], lw=1.0),
            zorder=5,
        )
    save(fig, out_dir / "02_absolute_delta_f0.pdf")


def hit_rate(key, rec):
    if key == "exact":
        return 1.0, "1/1"
    if key in ("ortools", "greedy"):
        ok = abs(float(rec[key]["F0"]) - float(rec["exact"]["F0"])) <= HIT_TOL
        return (1.0 if ok else 0.0), ("1/1" if ok else "0/1")
    ref = float(rec["exact"]["F0"])
    runs = rec["sa"]["runs"] if key == "sa" else [
        r for r in rec["qaoa"]["runs"] if r.get("feasible_run")
    ]
    hits = sum(1 for r in runs if abs(float(r["F0"]) - ref) <= HIT_TOL)
    return hits / len(runs), f"{hits}/{len(runs)}"


def fig_03_hit_rate(recs, primary_path, sensitivity_path, out_dir):
    xs = [int(r["n"]) for r in recs]
    by_n = {int(r["n"]): r for r in recs}
    fig = plt.figure(figsize=figsize())
    if CLEAN:
        ax = fig.add_axes([0.12, 0.31, 0.84, 0.54])
        strip = fig.add_axes([0.12, 0.08, 0.84, 0.16])
    else:
        ax = fig.add_axes([0.11, 0.35, 0.85, 0.41])
        strip = fig.add_axes([0.11, 0.19, 0.85, 0.11])
    style_axis(ax)
    strip.axis("off")
    add_chrome(
        fig,
        "Optimum hit rate by algorithm",
        r"Fraction of runs reaching $F_0^*$ · SA: 30 runs, QAOA p=1: 10 simulated runs · counts shown below the x-axis",
        common_footnote(primary_path, None, n6_text=n6_note(recs)),
    )

    width = 0.15
    for i, (key, _, _, _) in enumerate(ALGOS):
        rates = [hit_rate(key, r)[0] * 100 for r in recs]
        centers = [v + (i - 2) * width for v in xs]
        ax.bar(
            centers,
            rates,
            width=width * 0.92,
            color=COLOR[key],
            label=LABEL[key],
            zorder=3,
        )
        # Mark zero-height bars explicitly so they cannot be read as omitted bars.
        for x, rate in zip(centers, rates):
            if rate == 0.0:
                ax.plot(
                    [x - width * 0.46, x + width * 0.46],
                    [0.0, 0.0],
                    color=COLOR[key],
                    linewidth=1.8,
                    zorder=5,
                )
    ax.set_ylim(0, 108)
    ax.set_xlim(5.4, 16.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Optimum hit rate (%)")
    ax.legend(
        loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=5, frameon=False
    )

    # Aligned count readout (including explicit zeros) below the plot.
    strip.set_xlim(5.4, 16.6)
    strip.set_ylim(-0.25, 1.0)
    for key, y, name in (
        ("sa", 0.72, "SA"),
        ("qaoa", 0.28, "QAOA p=1 (sim.)"),
    ):
        strip.text(
            5.32, y, name, ha="right", va="center",
            fontsize=7.8, fontweight="bold", color=COLOR[key],
        )
        for n in xs:
            strip.text(
                n, y, hit_rate(key, by_n[n])[1],
                ha="center", va="center", fontsize=7.6, color=COLOR[key],
            )
    strip.text(5.32, -0.12, "Size", ha="right", va="center", fontsize=7.8, color=MUTED)
    for n in xs:
        strip.text(n, -0.12, f"n={n}", ha="center", va="center", fontsize=7.8, color=MUTED)
    save(fig, out_dir / "03_optimum_hit_rate.pdf")


def fig_04_runtime(recs, primary_path, sensitivity_path, out_dir):
    xs = [int(r["n"]) for r in recs]
    fig = plt.figure(figsize=figsize())
    ax = fig.add_axes([0.13, 0.20, 0.83, 0.72] if CLEAN else [0.11, 0.27, 0.85, 0.56])
    style_axis(ax)
    footnote = "\n".join([
        f"Source: {primary_path.name} (frozen campaign; no solvers re-run).",
        "Total times per instance: 30 SA runs, 10 QAOA simulated runs.",
        "QAOA p=1: ideal classical simulation with Qiskit Aer/statevector (optimisation + sampling), not a QPU.",
        "The SA/QAOA crossover at n = 14–16 reflects campaign totals (30 vs. 10 runs), not the cost per run.",
    ])
    add_chrome(
        fig,
        "Runtime by algorithm",
        "Log scale · total campaign time measured for each instance size",
        footnote,
    )
    time_key = {
        "exact": ("exact", "time"),
        "ortools": ("ortools", "time"),
        "greedy": ("greedy", "time"),
        "sa": ("sa", "time"),
        "qaoa": ("qaoa", "time"),
    }
    labels = {
        "sa": "SA (30 runs)",
        "qaoa": "QAOA p=1 (sim., 10 runs)",
    }
    for key, (block, field) in time_key.items():
        ys = [float(r[block][field]) for r in recs]
        ax.plot(
            [v + OFFSET[key] for v in xs],
            ys,
            color=COLOR[key],
            marker=MARKER[key],
            markersize=5.2,
            linewidth=1.4,
            label=labels.get(key, LABEL[key]),
            zorder=3,
        )
    ax.set_yscale("log")
    ax.set_ylim(1e-5, 60)
    ax.set_xlim(5.5, 16.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"n={n}" for n in xs])
    ax.set_ylabel("Time (s, log scale)")
    ax.set_xlabel(
        "Instance size $n$" if CLEAN else "Instance size $n$ ($K$ = 2, 3, 4, 5, 5, 6)"
    )
    ax.legend(loc="upper left", ncol=2, frameon=False)
    save(fig, out_dir / "04_runtime.pdf")


def fig_05_probability_mass(recs, primary_path, sensitivity_path, out_dir):
    xs = [int(r["n"]) for r in recs]
    p_opt = [float(r["qaoa"]["summary"]["median_mass_optimal"]) * 100 for r in recs]
    p_feas = [float(r["qaoa"]["summary"]["median_mass_feasible"]) * 100 for r in recs]
    footnote = "\n".join([
        f"Source: {primary_path.name} (frozen campaign; no solvers re-run).",
        "QAOA p=1: ideal classical simulation with Qiskit Aer/statevector, 1,024 shots, 10 seeds, not a QPU.",
        r"$P_{\mathrm{opt}}$ includes exact ties; median over feasible seeds.",
    ])
    fig = plt.figure(figsize=figsize())
    if CLEAN:
        ax1 = fig.add_axes([0.11, 0.20, 0.38, 0.72])
        ax2 = fig.add_axes([0.57, 0.20, 0.38, 0.72])
    else:
        ax1 = fig.add_axes([0.10, 0.27, 0.40, 0.53])
        ax2 = fig.add_axes([0.58, 0.27, 0.38, 0.53])
    for ax in (ax1, ax2):
        style_axis(ax)
    add_chrome(
        fig,
        "Sampled probability mass of QAOA p=1 (simulation)",
        "Hits up to n = 12 come from sampling 1,024 shots, not from concentration on the optimum",
        footnote,
    )

    for ax, ys, ylabel, ylim, yticks, decimals in (
        (ax1, p_feas, r"$P_{\mathrm{feas}}$ (%)", (0, 55), [0, 10, 20, 30, 40, 50], 1),
        (ax2, p_opt, r"$P_{\mathrm{opt}}$ (%)", (-0.005, 9), [0, 2, 4, 6, 8], 3),
    ):
        ax.bar(xs, ys, width=0.55, color=COLOR["qaoa"], alpha=0.85, zorder=3)
        for x, y in zip(xs, ys):
            # Keep near-zero bars legible with a cap line and a numeric readout.
            if y == 0 or y < 0.5:
                ax.plot(
                    [x - 0.275, x + 0.275], [y, y],
                    color=COLOR["qaoa"], linewidth=1.4, zorder=4,
                )
            ax.text(
                x,
                y + (1.2 if ylim[0] == 0 else 0.18),
                f"{y:.{decimals}f}",
                ha="center",
                va="bottom",
                fontsize=7.0,
                color=TEXT,
            )
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_xlim(5.3, 16.7)
        ax.set_xticks(xs)
        ax.set_xticklabels([str(n) for n in xs])
        ax.set_ylabel(ylabel)
        ax.set_xlabel("Instance size $n$")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}"))
    save(fig, out_dir / "05_qaoa_probability_mass.pdf")


def fig_06_modelling_sensitivity(primary_path, sensitivity_path, out_dir):
    data = load(sensitivity_path)
    if set(data["variants"]) != {key for key, _ in VARIANTS}:
        raise RuntimeError("sensitivity JSON does not contain the expected seven variants")
    footnote = "\n".join([
        f"Sources: {primary_path.name} and {sensitivity_path.name} (frozen campaign; no solvers re-run).",
        "QAOA p=1: ideal classical simulation with Qiskit Aer/statevector, 3 seeds, not a QPU.",
        r"Stability: $|\Delta F_0|$ of the primary optimal portfolio evaluated under each variant; 0 = remains optimal; n/a = $K$ changes.",
    ])
    fig = plt.figure(figsize=figsize(tall=True))
    if CLEAN:
        ax1 = fig.add_axes([0.22, 0.53, 0.74, 0.36])
        ax2 = fig.add_axes([0.22, 0.14, 0.74, 0.25])
    else:
        ax1 = fig.add_axes([0.20, 0.55, 0.76, 0.30])
        ax2 = fig.add_axes([0.20, 0.22, 0.76, 0.19])
    for ax in (ax1, ax2):
        style_axis(ax)
    add_chrome(
        fig,
        "Modelling sensitivity: seven variants at n = 12 and n = 16",
        r"Each variant solved exactly on its own $Q_0$ · QAOA p=1 simulated (Aer/statevector)",
        footnote,
    )

    labels = [label for _, label in VARIANTS]
    ys = list(range(len(labels)))
    gaps12, gaps16, hits12, hits16 = [], [], [], []
    stab12, stab16 = [], []
    for key, _ in VARIANTS:
        cells = data["variants"][key]["cells"]
        for n, gap_list, hit_list, stab_list in (
            ("n12", gaps12, hits12, stab12),
            ("n16", gaps16, hits16, stab16),
        ):
            cell = cells[n]
            summ = cell["qaoa"]["summary"]
            gap_list.append(float(summ["median_gap"]))
            hit_list.append(f"{summ['optimum_hits']}/{summ['total_runs']}")
            delta = cell["primary_portfolio"]["delta_vs_variant_optimum"]
            stab_list.append(None if delta is None else abs(float(delta)))

    height = 0.34
    ax1.barh(
        [y + height / 2 for y in ys], gaps12, height=height,
        color="#4C51BF", alpha=0.9, label="n = 12", zorder=3,
    )
    b16 = ax1.barh(
        [y - height / 2 for y in ys], gaps16, height=height,
        color="#2A6F7F", alpha=0.9, label="n = 16", zorder=3,
    )
    for bars, hits in ((ax1.containers[0], hits12), (b16, hits16)):
        for bar, hit in zip(bars, hits):
            ax1.text(
                bar.get_width() + 0.006,
                bar.get_y() + bar.get_height() / 2,
                hit,
                va="center",
                ha="left",
                fontsize=6.8,
                color=MUTED,
            )
    ax1.set_yticks(ys)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 0.40)
    ax1.set_xlabel(r"Median $\mathrm{Gap}_F$ of QAOA p=1 (sim.); hits $h/3$ at bar ends")
    if not CLEAN:
        ax1.set_title(
            r"Median $\mathrm{Gap}_F$ by modelling variant",
            fontsize=9.6, color=TEXT, pad=7,
        )
        ax1.legend(loc="lower right", ncol=2, frameon=False)
    else:
        # One compact shared legend for both panels (n = 12 / n = 16).
        fig.legend(
            handles=[
                plt.Line2D([], [], color="#4C51BF", marker="o", linewidth=0,
                           markersize=5),
                plt.Line2D([], [], color="#2A6F7F", marker="s", linewidth=0,
                           markersize=5),
            ],
            labels=["n = 12", "n = 16"],
            loc="upper right", bbox_to_anchor=(0.96, 0.99),
            ncol=2, frameon=False,
        )

    stab_offset = 0.25
    for offset, vals, color, label in (
        (stab_offset, stab12, "#4C51BF", "n = 12"),
        (-stab_offset, stab16, "#2A6F7F", "n = 16"),
    ):
        for y, val in zip(ys, vals):
            if val is None:
                continue
            ax2.scatter(
                [val], [y + offset], color=color, marker="D", s=20,
                label=label, zorder=3,
            )
            ax2.text(
                val + 0.0012, y + offset, f"{val:.4f}",
                va="center", fontsize=6.0, color=color,
            )
    # One "n/a" per capacity variant, aligned with its row in a clean right column.
    for y, v12, v16 in zip(ys, stab12, stab16):
        if v12 is None and v16 is None:
            ax2.text(0.048, y, "n/a", ha="right", va="center", fontsize=7.3, color=MUTED)
    ax2.axvline(0, color="#A0AEC0", linewidth=0.9, linestyle="--", zorder=1)
    ax2.set_yticks(ys)
    ax2.set_yticklabels(labels)
    ax2.invert_yaxis()
    ax2.set_xlim(-0.003, 0.050)
    ax2.set_xticks([0.0, 0.01, 0.02, 0.03, 0.04])
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.2f}"))
    ax2.set_xlabel(
        r"$|\Delta F_0|$ of primary portfolio vs. variant optimum"
    )
    if not CLEAN:
        ax2.set_title(
            "Stability of the optimal portfolio", fontsize=9.6, color=TEXT, pad=7
        )
    save(fig, out_dir / "06_modelling_sensitivity.pdf")


# Frozen control order from src/optimization/controls.py (index j -> control ID).
# Used only to label the 16 coordinates of Q0; all graph structure and weights
# are read strictly from the frozen Q0 matrix in experiment_results.json.
CONTROL_ORDER = [
    "C2", "C16", "C1", "C4", "C9", "C13", "C3", "C7",
    "C5", "C10", "C8", "C14", "C6", "C12", "C15", "C11",
]


def circular_cluster_order(sim):
    """Deterministic average-linkage seriation of a symmetric similarity matrix."""
    n = len(sim)
    clusters = [frozenset([i]) for i in range(n)]
    merges = {}
    while len(clusters) > 1:
        best_sim, best_pair = -1.0, None
        for a, b in combinations(range(len(clusters)), 2):
            score = sum(
                sim[i][j] for i in clusters[a] for j in clusters[b]
            ) / (len(clusters[a]) * len(clusters[b]))
            if score > best_sim:
                best_sim, best_pair = score, (a, b)
        a, b = best_pair
        merged = clusters[a] | clusters[b]
        merges[merged] = (clusters[a], clusters[b])
        clusters = [
            c for k, c in enumerate(clusters) if k not in best_pair
        ] + [merged]

    order = []

    def flatten(cluster):
        if len(cluster) == 1:
            order.append(next(iter(cluster)))
            return
        left, right = merges[cluster]
        flatten(left)
        flatten(right)

    flatten(clusters[0])
    return order


def fig_08_coupling_graph(recs, primary_path, sensitivity_path, out_dir):
    """Circular coupling graph built strictly from frozen Q0 (n = 16)."""
    rec16 = next(r for r in recs if int(r["n"]) == 16)
    q0 = [[float(v) for v in row] for row in rec16["qubo_unpenalised"]]
    n = len(q0)
    if n != 16 or any(len(row) != n for row in q0):
        raise RuntimeError("expected a 16 x 16 Q0 matrix")
    if not all(abs(q0[i][j] - q0[j][i]) < 1e-12 for i in range(n) for j in range(n)):
        raise RuntimeError("Q0 in the frozen JSON is not symmetric")
    weights = [(q0[i][j], i, j) for i in range(n) for j in range(i + 1, n)]
    w_max = max(w for w, _, _ in weights)
    if w_max <= 0:
        raise RuntimeError("Q0 has no positive off-diagonal couplings")

    # Full-overlap components (d_jk = 1), read from the strongest Q0 couplings.
    twin_edges = [(i, j) for w, i, j in weights if w > 0.999 * w_max]
    adjacency = {i: set() for i in range(n)}
    for i, j in twin_edges:
        adjacency[i].add(j)
        adjacency[j].add(i)
    groups, seen = [], set()
    for i in range(n):
        if i in seen or not adjacency[i]:
            continue
        stack, comp = [i], set()
        while stack:
            v = stack.pop()
            if v in comp:
                continue
            comp.add(v)
            stack.extend(adjacency[v] - comp)
        seen |= comp
        groups.append(sorted(comp))
    groups.sort(key=lambda g: -len(g))

    optimum = {i for i, bit in enumerate(rec16["exact"]["x"]) if int(bit) == 1}
    optimum_ids = {CONTROL_ORDER[i] for i in optimum}
    if optimum_ids != {"C2", "C16", "C1", "C4", "C9", "C3"}:
        raise RuntimeError("frozen n = 16 optimum does not match the expected control IDs")

    sim = [[0.0 if i == j else q0[i][j] for j in range(n)] for i in range(n)]
    order = circular_cluster_order(sim)
    pos = {}
    for k, idx in enumerate(order):
        theta = math.pi / 2 - 2 * math.pi * k / n
        pos[idx] = (math.cos(theta), math.sin(theta))
    group_pos = {idx: g_idx for g_idx, group in enumerate(groups) for idx in group}

    # Only node IDs and the two twin-group callouts live inside the graphic.
    # Exact edge values, colour/width encoding, provenance and the classical
    # problem disclaimer belong in the LaTeX \caption, not in the PDF.
    fig = plt.figure(figsize=(7.0, 6.6))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_aspect("equal")
    ax.set_xlim(-1.66, 1.66)
    ax.set_ylim(-1.52, 1.52)
    ax.axis("off")

    # Coupling edges: width and colour both encode the frozen Q0 off-diagonal.
    cold = (0.68, 0.76, 0.81)
    warm = (0.72, 0.47, 0.12)
    for w, i, j in sorted(weights, key=lambda t: t[0]):
        if w <= 0:
            continue
        t = w / w_max
        rgb = tuple(c + (wc - c) * (t ** 1.2) for c, wc in zip(cold, warm))
        lw = 0.28 + 4.6 * (t ** 1.4)
        x1, y1 = pos[i]
        x2, y2 = pos[j]
        ax.plot(
            [x1, x2], [y1, y2], color=rgb,
            linewidth=lw, alpha=0.25 + 0.65 * t,
            solid_capstyle="round", zorder=1 + int(t * 2),
        )

    # Nodes: filled = optimal portfolio; amber halo = full-overlap twin group.
    for i in range(n):
        x, y = pos[i]
        if i in group_pos:
            ax.add_patch(Circle((x, y), 0.098, facecolor="none",
                                edgecolor="#B7791F", linewidth=1.6, zorder=5))
        is_opt = i in optimum
        ax.add_patch(Circle(
            (x, y), 0.072,
            facecolor="#2A6F7F" if is_opt else "white",
            edgecolor="#2A6F7F", linewidth=1.2, zorder=6,
        ))
        theta = math.atan2(y, x)
        lx, ly = 1.16 * math.cos(theta), 1.16 * math.sin(theta)
        ha = "left" if math.cos(theta) > 0.25 else ("right" if math.cos(theta) < -0.25 else "center")
        va = "bottom" if math.sin(theta) > 0.25 else ("top" if math.sin(theta) < -0.25 else "center")
        ax.text(
            lx, ly, CONTROL_ORDER[i],
            ha=ha, va=va, fontsize=8.3 if is_opt else 7.8,
            fontweight="bold" if is_opt else "normal",
            color="#1E4F5C" if is_opt else TEXT, zorder=7,
        )

    # Two self-contained callouts placed in the open corners adjacent to their
    # haloed arcs: group 0 in the upper left, group 1 in the lower right.
    group_specs = [
        (groups[0], (-1.62, 1.46), "left", "top"),
        (groups[1], (1.62, -1.46), "right", "bottom"),
    ]
    for group, (tx, ty), ha, va in group_specs:
        members = " / ".join(CONTROL_ORDER[i] for i in group)
        ax.text(
            tx, ty, "Full-overlap twins ($d_{jk}=1$)\n" + members,
            ha=ha, va=va, fontsize=7.4, color="#8A5A12",
            linespacing=1.3,
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFBF2",
                      edgecolor="#E2C790", linewidth=0.7),
            zorder=8,
        )
    save(fig, out_dir / "08_qubo_coupling_graph.pdf")


def fig_07_framework(recs, primary_path, sensitivity_path, out_dir):
    """Restrained technical flowchart of the AURORA-Q pipeline (Section 3)."""
    accent = "#2A6F7F"
    rule = "#B8C2CC"
    fig = plt.figure(figsize=(7.0, 5.0))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 72)
    ax.axis("off")
    add_chrome(
        fig,
        "AURORA-Q framework: from 1 s telemetry to an audited security portfolio",
        "Frozen methodological pipeline · QAOA p=1 evaluated by ideal classical simulation",
        f"Source: {primary_path.name} (frozen results; read-only). No QPU was used.",
    )

    stages = [
        (61.0, 70.0, "1", "DataSense 1 s evidence",
         "Attack / benign windows · device-specific benign baseline"),
        (47.0, 57.0, "2", "AURORA Risk Compiler",
         "KRIs $V$, $S$, $D$ ($\\tau=0.99$), asset context, "
         "21 risk scenarios $R_1$–$R_{21}$\n"
         "Applicability matrix $A$ ($21\\times16$, row-normalised)"),
        (33.0, 43.0, "3", "Quantised $Q_0$ & penalty $P$",
         "Constant $PK^2$ omitted on export; see Eq. 15–16\n"
         "Six nested QUBOs ($n = 6$–$16$)"),
        (19.0, 29.0, "4", "Solvers",
         "Exact enumeration / CP-SAT · greedy · simulated annealing (30 runs)\n"
         "QAOA p=1 (classical Aer statevector simulation; no QPU)"),
        (5.0, 15.0, "5", "Audited portfolio",
         "$K$ selected controls; exact $F_0^*$ reference · TCI, TGI, mean burden"),
    ]
    for y0, y1, num, title, body in stages:
        ax.plot([4.0, 96.0], [y1 - 0.4, y1 - 0.4],
                color=rule, linewidth=0.6, zorder=1)
        ax.text(5.0, y1 - 2.6, f"({num})", ha="left", va="center",
                fontsize=8.6, fontweight="bold", color=accent, zorder=3)
        ax.text(12.0, y1 - 2.6, title, ha="left", va="center",
                fontsize=9.6, fontweight="bold", color=TEXT, zorder=3)
        ax.text(12.0, y0 + 1.0, body, ha="left", va="bottom",
                fontsize=8.0, color=MUTED, linespacing=1.3, zorder=3)

    # Downward arrows along a left-hand spine, labelled with the passed artefact.
    arrows = [
        (60.6, 57.4, "1 s evidence"),
        (46.6, 43.4, "KRIs, $R$, $A$"),
        (32.6, 29.4, "$Q_0$, $P$, $K$"),
        (18.6, 15.4, "$x^*$"),
    ]
    for y_start, y_end, label in arrows:
        ax.add_patch(FancyArrowPatch(
            (6.5, y_start), (6.5, y_end), arrowstyle="-|>",
            mutation_scale=9, linewidth=1.0, color=accent,
            shrinkA=0, shrinkB=0, zorder=2,
        ))
        ax.text(10.0, (y_start + y_end) / 2, label,
                ha="left", va="center", fontsize=7.4,
                color=MUTED, zorder=3)
    save(fig, out_dir / "07_auroraq_framework.pdf")


FIGURAS = {
    "01": ("relative_gap", fig_01_relative_gap, False),
    "02": ("absolute_delta_f0", fig_02_absolute_delta, False),
    "03": ("optimum_hit_rate", fig_03_hit_rate, False),
    "04": ("runtime", fig_04_runtime, False),
    "05": ("qaoa_probability_mass", fig_05_probability_mass, False),
    "06": ("modelling_sensitivity", fig_06_modelling_sensitivity, True),
    "07": ("auroraq_framework", fig_07_framework, False),
    "08": ("qubo_coupling_graph", fig_08_coupling_graph, False),
}


def main(argv=None):
    global CLEAN, FORMATS, DPI
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", type=Path, default=DEFAULT_PRIMARY)
    parser.add_argument("--sensitivity", type=Path, default=DEFAULT_SENSITIVITY)
    parser.add_argument("--no-sensitivity", action="store_true",
                        help="skip the modelling-sensitivity figure")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--dpi", type=int, default=300,
                        help="PNG resolution, must be >= 300 (default: 300)")
    parser.add_argument("--format", "--formats", dest="format", type=str, default=None,
                        help="comma-separated output formats (default: pdf; e.g. pdf,png)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--latex-clean", action="store_true",
                      help="clean LaTeX-ready layout (default)")
    mode.add_argument("--with-chrome", dest="with_chrome", action="store_true",
                      help="include titles, subtitles, footers and callouts")
    mode.add_argument("--png-preview", dest="png_preview", action="store_true",
                      help="annotated layout plus PDF and 300-dpi PNG previews")
    parser.add_argument("--only", type=str, default=None,
                        help="comma-separated figure numbers or names, e.g. 01,03 or runtime")
    args = parser.parse_args(argv)

    format_arg = args.format if args.format is not None else (
        "pdf,png" if args.png_preview else "pdf"
    )
    FORMATS = tuple(fmt.strip().lower() for fmt in format_arg.split(",") if fmt.strip())
    unknown = set(FORMATS) - {"pdf", "png"}
    if unknown or not FORMATS:
        raise RuntimeError(f"unsupported --format value: {format_arg!r}")
    if "png" in FORMATS and args.dpi < 300:
        raise RuntimeError("--dpi must be >= 300 when PNG output is requested")
    DPI = args.dpi
    CLEAN = not (args.with_chrome or args.png_preview)

    primary = load(args.primary)
    recs = records(primary)
    if args.only:
        tokens = {t.strip().lower() for t in args.only.split(",") if t.strip()}
        selected = [
            key for key, (stem, _, _) in FIGURAS.items()
            if key in tokens or stem in tokens
        ]
        if not selected:
            raise RuntimeError(f"no figure matches --only {args.only!r}")
    else:
        selected = list(FIGURAS)
    if args.no_sensitivity:
        selected = [key for key in selected if not FIGURAS[key][2]]

    sensitivity = None
    if any(FIGURAS[key][2] for key in selected):
        sensitivity = load(args.sensitivity)

    print(f"Primary:     {args.primary}")
    print(f"SHA-256:     {sha256(args.primary)}")
    print(f"Sensitivity: {args.sensitivity}")
    print(f"SHA-256:     {sha256(args.sensitivity)}")
    print(f"Output dir:  {args.out_dir}")
    print(f"Mode:        {'latex-clean' if CLEAN else 'with-chrome'}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for key in selected:
        _, builder, needs_sens = FIGURAS[key]
        if needs_sens:
            builder(args.primary, args.sensitivity, args.out_dir)
        else:
            builder(recs, args.primary, None, args.out_dir)
    print(
        f"Done: {len(selected)} figure(s) in "
        f"{', '.join(FORMATS).upper()} format; no solvers were run."
    )


if __name__ == "__main__":
    main()
