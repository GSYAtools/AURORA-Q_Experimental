"""Render the Section 7.5 block of RESULTS.md from the sensitivity JSON.

The renderer is the only place where the manuscript numbers are produced. It
reads results/sensitivity_results.json, formats the three pre-declared tables
and the accompanying prose, and can replace the existing Section 7.5 block in a
RESULTS.md file in place.

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/render_results_section75.py
    ~/.venvs/aurora-q/bin/python scripts/render_results_section75.py --apply ../../RESULTS.md

Without --apply the section is written to results/section75.md, which the
verifier compares against the fragment that is actually shipped.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.optimization.controls import K_MAIN  # noqa: E402

RESULTS = ROOT / "results"
DEFAULT_JSON = RESULTS / "sensitivity_results.json"
DEFAULT_PRIMARY = RESULTS / "experiment_results.json"
DEFAULT_OUT = RESULTS / "section75.md"

VARIANT_ORDER = [
    ("tau95", r"$\tau=0.95$"),
    ("tau995", r"$\tau=0.995$"),
    ("role", "Role"),
    ("sens1", "SENS1"),
    ("sens2", "SENS2"),
    ("klow", r"$K_{\mathrm{low}}$"),
    ("khigh", r"$K_{\mathrm{high}}$"),
]


def f6(value):
    """Six decimals with the negative zero removed."""
    if value is None:
        return "n/a"
    if abs(value) < 5e-7:
        return "0.000000"
    return f"{value:.6f}"


def m6(value):
    """Math-mode six-decimal number."""
    return f"${f6(value)}$"


def pp(value):
    """Absolute percentage-point difference, two decimals."""
    return f"{abs(value) * 100:.2f}"


def load(json_path, primary_path):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    primary = json.loads(Path(primary_path).read_text(encoding="utf-8"))

    if len(data["variants"]) != 7:
        raise RuntimeError("expected seven modelling variants")
    for key, _ in VARIANT_ORDER:
        cells = data["variants"][key]["cells"]
        if set(cells) != {"n12", "n16"}:
            raise RuntimeError(f"variant {key} does not have exactly n=12 and n=16")
    if set(data["depth"]) != {"n8", "n12", "n16"}:
        raise RuntimeError("depth block is incomplete")
    return data, primary


def primary_reference(primary, n):
    record = primary["instances"][f"n{n}_K{K_MAIN[n]}"]
    return record["exact"]["metrics"], float(record["exact"]["F0"])


def modelling_table(data):
    lines = [
        r"\begin{table}[ht]",
        r"\centering",
        r"\caption{Pre-declared modelling sensitivities at $n=12$ and $n=16$, each "
        r"solved exactly on its own six-decimal QUBO. $TCI^*$ and $F_0^*$ are the "
        r"exact values of the variant optimum; Hits is the number of exact QAOA "
        r"hits over the three frozen seeds. SENS1 is $(0.75,0.15,0.10)$ and SENS2 is "
        r"$(0.50,0.25,0.25)$. When Ties is two, the two optimal portfolios differ "
        r"only by exchanging C1 and C4, except for $K_{\mathrm{low}}$ at $n=12$, "
        r"where they exchange C2 and C16.}",
        r"\label{tab:results_sensitivity_modelling}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{@{}llrrlrrrr@{}}",
        r"\toprule",
        r"Sensitivity & $n$ & $K$ & Ties & Optimal portfolio & TCI$^*$ & $F_0^*$ & Hits & Median $Gap_F$ \\",
        r"\midrule",
    ]
    for key, label in VARIANT_ORDER:
        cells = data["variants"][key]["cells"]
        for n in (12, 16):
            cell = cells[f"n{n}"]
            exact = cell["exact"]
            summary = cell["qaoa"]["summary"]
            lines.append(
                f"{label} & {n} & {cell['K']} & {exact['tie_count']} & "
                f"{', '.join(exact['portfolio'])} & "
                f"{m6(exact['metrics']['TCI'])} & {m6(exact['F0'])} & "
                f"{summary['optimum_hits']}/{summary['total_runs']} & "
                f"{m6(summary['median_gap'])} \\\\"
            )
        if key != VARIANT_ORDER[-1][0]:
            lines.append(r"\addlinespace[2pt]")
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]
    return "\n".join(lines)


def depth_table(data):
    lines = [
        r"\begin{table}[ht]",
        r"\centering",
        r"\caption{Depth sensitivity at $n=8$, $12$ and $16$. The $p=1$ rows are the "
        r"three-seed subset of the primary campaign; the $p=2$ rows were run anew "
        r"with the same seeds. $P_{\mathrm{opt}}$ is the median probability mass on "
        r"optimal bit strings, Depth is the circuit depth and $t_{\mathrm{opt}}$ is "
        r"the median statevector optimisation time.}",
        r"\label{tab:results_sensitivity_depth}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{@{}rrrrrrrrrrr@{}}",
        r"\toprule",
        r"$n$ & $K$ & $p$ & Hits & Median $Gap_F$ & Best & Worst & TCI & "
        r"$P_{\mathrm{opt}}$ & Depth & $t_{\mathrm{opt}}$ (s) \\",
        r"\midrule",
    ]
    for n in (8, 12, 16):
        cell = data["depth"][f"n{n}"]
        for p in ("p1", "p2"):
            summary = cell[p]["summary"]
            lines.append(
                f"{n} & {cell['K']} & {p[1]} & "
                f"{summary['optimum_hits']}/{summary['total_runs']} & "
                f"{m6(summary['median_gap'])} & {m6(summary['best_gap'])} & "
                f"{m6(summary['worst_gap'])} & {m6(summary['median_tci'])} & "
                f"{m6(summary['median_mass_optimal'])} & "
                f"{summary['median_circuit_depth']:.0f} & "
                f"{summary['median_time_optimisation']:.3f} \\\\"
            )
        if n != 16:
            lines.append(r"\midrule")
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]
    return "\n".join(lines)


def stability_table(data):
    lines = [
        r"\begin{table}[ht]",
        r"\centering",
        r"\caption{Stability of the primary optimal portfolio under each modelling "
        r"variant. $\Delta F_0$ is the objective of the primary portfolio evaluated "
        r"under the variant minus the variant optimum, so a zero entry means that "
        r"the primary portfolio remains exactly optimal. The capacity variants "
        r"change the cardinality, so the comparison is not defined (n/a).}",
        r"\label{tab:results_sensitivity_stability}",
        r"\small",
        r"\begin{tabular}{@{}lrr@{}}",
        r"\toprule",
        r"Sensitivity & $\Delta F_0$, $n=12$ & $\Delta F_0$, $n=16$ \\",
        r"\midrule",
    ]
    for key, label in VARIANT_ORDER:
        cells = data["variants"][key]["cells"]
        entries = []
        for n in (12, 16):
            portfolio = cells[f"n{n}"]["primary_portfolio"]
            if not portfolio["feasible"]:
                entries.append("n/a")
            else:
                entries.append(m6(portfolio["delta_vs_variant_optimum"]))
        lines.append(f"{label} & {entries[0]} & {entries[1]} \\\\")
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
    ]
    return "\n".join(lines)


def prose(data, primary):
    cells = data["variants"]
    primary_tci = {}
    primary_f0 = {}
    for n in (12, 16):
        metrics, f0 = primary_reference(primary, n)
        primary_tci[n] = metrics["TCI"]
        primary_f0[n] = f0

    stability_keys = ("tau95", "tau995", "role")
    tci_shift = max(
        abs(cells[k]["cells"][f"n{n}"]["exact"]["metrics"]["TCI"] - primary_tci[n])
        for k in stability_keys for n in (12, 16)
    )
    f0_shift = max(
        abs(cells[k]["cells"][f"n{n}"]["exact"]["F0"] - primary_f0[n])
        for k in stability_keys for n in (12, 16)
    )
    medians = [
        cells[k]["cells"][f"n{n}"]["qaoa"]["summary"]["median_gap"]
        for k in stability_keys for n in (12, 16)
    ]
    hits = sum(
        cells[k]["cells"][f"n{n}"]["qaoa"]["summary"]["optimum_hits"]
        for k in stability_keys for n in (12, 16)
    )
    runs = sum(
        cells[k]["cells"][f"n{n}"]["qaoa"]["summary"]["total_runs"]
        for k in stability_keys for n in (12, 16)
    )

    sens = {k: cells[k]["cells"] for k in ("sens1", "sens2")}
    sens1_n12, sens1_n16 = sens["sens1"]["n12"], sens["sens1"]["n16"]
    sens2_n12, sens2_n16 = sens["sens2"]["n12"], sens["sens2"]["n16"]

    klow = {n: cells["klow"]["cells"][f"n{n}"] for n in (12, 16)}
    khigh = {n: cells["khigh"]["cells"][f"n{n}"] for n in (12, 16)}

    total_hits = sum(
        cell["qaoa"]["summary"]["optimum_hits"]
        for variant in cells.values() for cell in variant["cells"].values()
    )
    total_runs = sum(
        cell["qaoa"]["summary"]["total_runs"]
        for variant in cells.values() for cell in variant["cells"].values()
    )
    greedy_exact = sum(
        1 for variant in cells.values() for cell in variant["cells"].values()
        if abs(cell["greedy"]["gap"]) < 1e-12
    )

    depth = data["depth"]
    p1, p2 = {}, {}
    for n in (8, 12, 16):
        p1[n] = depth[f"n{n}"]["p1"]["summary"]
        p2[n] = depth[f"n{n}"]["p2"]["summary"]

    cap_hits = {
        n: sum(
            1 for run in depth[f"n{n}"]["p2"]["runs"]
            if run["n_evaluations"] >= data["meta"]["protocol"]["qaoa_maxiter"]
        )
        for n in (8, 12, 16)
    }

    p1_median = "/".join(f6(p1[n]["median_gap"]) for n in (8, 12, 16))
    p2_median = "/".join(f6(p2[n]["median_gap"]) for n in (8, 12, 16))
    p1_time = "/".join(f"{p1[n]['median_time_optimisation']:.3f}" for n in (8, 12, 16))
    p2_time = "/".join(f"{p2[n]['median_time_optimisation']:.3f}" for n in (8, 12, 16))
    p1_depth = "/".join(f"{p1[n]['median_circuit_depth']:.0f}" for n in (8, 12, 16))
    p2_depth = "/".join(f"{p2[n]['median_circuit_depth']:.0f}" for n in (8, 12, 16))
    ratios = [p2[n]["median_time_optimisation"] / p1[n]["median_time_optimisation"]
              for n in (8, 12, 16)]

    text = []
    text.append(r"\subsection{Pre-declared sensitivity analyses}")
    text.append("")
    text.append(
        r"Table~\ref{tab:results_sensitivity_modelling} reports the seven pre-declared "
        r"modelling variants at $n=12$ and $n=16$. Changing the benign KRI threshold "
        r"from $0.99$ to $0.95$ or $0.995$, or switching from neutral to role-aware "
        r"impacts, leaves the optimal portfolio unchanged at both sizes: C2, C16, C4, "
        r"C9, C3 at $n=12$ (tied with the C1 variant) and C2, C16, C1, C4, C9, C3 at "
        r"$n=16$. The exact TCI moves by at most "
        f"{pp(tci_shift)} percentage points and $F_0^*$ by at most {f6(f0_shift)}. "
        f"QAOA returns {hits}/{runs} exact optima in this block, with median $Gap_F$ "
        f"between {f6(min(medians))} and {f6(max(medians))}. Within the precision of "
        r"three seeds, the treatment recommendation is therefore not an artefact of "
        r"the threshold or of the impact profile."
    )
    text.append("")
    text.append(
        r"Table~\ref{tab:results_sensitivity_stability} summarises the same comparison "
        r"as a single number: the cost, in $F_0$, of retaining the primary portfolio "
        r"under each variant. The objective weights are the sensitive choice. SENS1 "
        r"leaves $n=16$ "
        r"unchanged but at $n=12$ replaces C9 with C1, raising TCI by "
        f"{pp(sens1_n12['exact']['metrics']['TCI'] - primary_tci[12])} percentage "
        f"points; the primary portfolio is {f6(sens1_n12['primary_portfolio']['delta_vs_variant_optimum'])} "
        r"worse under that objective. SENS2 changes both sizes: at $n=12$ it drops the "
        r"C1/C4 pair and adds C8, lowering TCI by "
        f"{pp(sens2_n12['exact']['metrics']['TCI'] - primary_tci[12])} percentage "
        f"points (primary portfolio {f6(sens2_n12['primary_portfolio']['delta_vs_variant_optimum'])} "
        r"worse), and at $n=16$ it adds C8, lowering TCI by "
        f"{pp(sens2_n16['exact']['metrics']['TCI'] - primary_tci[16])} percentage "
        f"points (primary portfolio {f6(sens2_n16['primary_portfolio']['delta_vs_variant_optimum'])} "
        r"worse). The direction follows the weights: coverage-dominant weights buy the "
        r"high-coverage C1, balanced weights buy the low-burden C8. The identity of "
        r"the preferred portfolio is thus robust to the threshold and to the impact "
        r"profile, but not to the objective weights. Capacity variants change the "
        r"cardinality and are not directly comparable with the primary portfolios; "
        r"the nested core C2/C16, C3 survives, C8 enters under $K_{\mathrm{low}}$ and "
        r"C5 and C8 under $K_{\mathrm{high}}$, and exact TCI rises from "
        f"{f6(klow[12]['exact']['metrics']['TCI'])}/{f6(klow[16]['exact']['metrics']['TCI'])} "
        r"to "
        f"{f6(khigh[12]['exact']['metrics']['TCI'])}/{f6(khigh[16]['exact']['metrics']['TCI'])}. "
        f"Greedy reaches the exact optimum in all {greedy_exact} modelling cells, so "
        r"none of these variants makes the landscape hard for a simple heuristic."
    )
    text.append("")
    text.append(
        r"Table~\ref{tab:results_sensitivity_depth} reports the depth sensitivity. At "
        r"$n=8$, $p=2$ reproduces the three exact hits of $p=1$. At $n=12$ it raises "
        f"the hits from {p1[12]['optimum_hits']}/3 to {p2[12]['optimum_hits']}/3 and "
        f"lowers the median $Gap_F$ from {f6(p1[12]['median_gap'])} to "
        f"{f6(p2[12]['median_gap'])}; the paired comparison is mixed, with two seeds "
        r"improving and one degrading from zero to "
        f"{f6(next(item['gap_p2'] for item in depth['n12']['paired'] if item['delta_gap'] > 0))}. "
        r"At $n=16$ the median falls from "
        f"{f6(p1[16]['median_gap'])} to {f6(p2[16]['median_gap'])}, again with two "
        r"seeds improving and one degrading, but no run reaches the optimum and the "
        f"best $p=2$ run ({f6(p2[16]['best_gap'])}) is worse than the best $p=1$ run "
        f"({f6(p1[16]['best_gap'])}). Circuit depth rises from {p1_depth} to {p2_depth} "
        f"and median statevector optimisation time from {p1_time} s to {p2_time} s "
        f"(a factor of {min(ratios):.1f} to {max(ratios):.1f}); {cap_hits[8]} of the three $p=2$ "
        r"runs at $n=8$ and "
        f"{cap_hits[16]} of the three at $n=16$ reached the 100-evaluation cap. Extra "
        r"depth therefore helps at $n=12$ and slightly at $n=16$, but it does not close "
        r"the gap at the largest instance or change the classical-versus-quantum "
        r"comparison."
    )
    text.append("")
    text.append(
        f"Across the modelling block QAOA reaches {total_hits}/{total_runs} exact "
        r"optima. All sensitivity comparisons use the three frozen seeds and are "
        r"descriptive; with three runs per cell no significance test is reported. "
        r"The $p=1$ depth values are the same three-seed subset of the ten-seed "
        r"primary campaign reported in Section~\ref{sec:results}, not an independent "
        r"estimate."
    )
    return "\n".join(text)


def render(data, primary):
    block = [
        "## 7.5 Pre-declared sensitivity analyses",
        "",
        "```latex",
        prose(data, primary),
        "",
        modelling_table(data),
        "",
        stability_table(data),
        "",
        depth_table(data),
        "```",
        "",
    ]
    return "\n".join(block)


def apply_to_results(path, section):
    """Replace the Section 7.5 block, from its heading up to Section 7.6."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("## 7.5 ")]
    ends = [i for i, line in enumerate(lines) if line.startswith("## 7.6 ")]
    if len(starts) != 1 or len(ends) != 1 or ends[0] < starts[0]:
        raise RuntimeError("could not locate a unique Section 7.5/7.6 boundary")
    start, end = starts[0], ends[0]
    new = section.rstrip("\n").splitlines() + [""]
    path.write_text("\n".join(lines[:start] + new + lines[end:]) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", default=str(DEFAULT_JSON))
    parser.add_argument("--primary", default=str(DEFAULT_PRIMARY))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument(
        "--apply", default=None,
        help="replace Section 7.5 in this RESULTS.md file",
    )
    args = parser.parse_args()

    data, primary = load(args.json, args.primary)
    section = render(data, primary)
    Path(args.out).write_text(section, encoding="utf-8")
    print(f"wrote {args.out}")

    if args.apply:
        apply_to_results(args.apply, section)
        print(f"replaced Section 7.5 in {args.apply}")


if __name__ == "__main__":
    main()
