"""Verify the sensitivity campaign and the Section 7.5 fragment.

The verifier is deliberately redundant with the runner and the renderer:

  * it rebuilds every variant QUBO from the processed scenario CSVs,
  * it re-enumerates every fixed-cardinality portfolio with a different loop
    than the runner,
  * it re-derives every gap, median and hit count from the per-run records,
  * it parses the three LaTeX tables out of RESULTS.md and compares every cell
    with the JSON,
  * it checks that the shipped Section 7.5 is exactly the rendered section.

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/verify_results_section75.py
    ~/.venvs/aurora-q/bin/python scripts/verify_results_section75.py --results-md ../../RESULTS.md
"""

import argparse
import itertools
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.optimization.controls import K_HIGH, K_LOW, K_MAIN  # noqa: E402
from src.optimization.qubo_builder import QUBOBuilder  # noqa: E402
from src.utils.config import (  # noqa: E402
    OBJ_WEIGHTS_MAIN,
    OBJ_WEIGHTS_SENS1,
    OBJ_WEIGHTS_SENS2,
    PROCESSED_DIR,
)

RESULTS = ROOT / "results"
DEFAULT_JSON = RESULTS / "sensitivity_results.json"
DEFAULT_PRIMARY = RESULTS / "experiment_results.json"
DEFAULT_SECTION = RESULTS / "section75.md"
DEFAULT_REPORT = ROOT.parent / "RESULTS.md"

SEEDS = [260813, 260814, 260815]
SIZES = (12, 16)
TOL = 1e-9
DISPLAY_TOL = 5.1e-7

LABELS = {
    "tau95": r"$\tau=0.95$",
    "tau995": r"$\tau=0.995$",
    "role": "Role",
    "sens1": "SENS1",
    "sens2": "SENS2",
    "klow": r"$K_{\mathrm{low}}$",
    "khigh": r"$K_{\mathrm{high}}$",
}
ORDER = ["tau95", "tau995", "role", "sens1", "sens2", "klow", "khigh"]
VARIANT_SETTINGS = {
    "tau95": ("risk_scenarios_tau95_neutral.csv", OBJ_WEIGHTS_MAIN, K_MAIN),
    "tau995": ("risk_scenarios_tau995_neutral.csv", OBJ_WEIGHTS_MAIN, K_MAIN),
    "role": ("risk_scenarios_tau99_role.csv", OBJ_WEIGHTS_MAIN, K_MAIN),
    "sens1": ("risk_scenarios_tau99_neutral.csv", OBJ_WEIGHTS_SENS1, K_MAIN),
    "sens2": ("risk_scenarios_tau99_neutral.csv", OBJ_WEIGHTS_SENS2, K_MAIN),
    "klow": ("risk_scenarios_tau99_neutral.csv", OBJ_WEIGHTS_MAIN, K_LOW),
    "khigh": ("risk_scenarios_tau99_neutral.csv", OBJ_WEIGHTS_MAIN, K_HIGH),
}


class Verifier:
    def __init__(self):
        self.checks = 0
        self.failures = []

    def check(self, condition, message):
        self.checks += 1
        if not condition:
            self.failures.append(message)

    def close(self, value, expected, message, tol=TOL):
        self.check(
            value is not None and abs(float(value) - float(expected)) <= tol,
            f"{message}: {value!r} != {expected!r}",
        )

    def summary(self, label):
        if self.failures:
            print(f"\nFAIL {label}: {len(self.failures)} of {self.checks} checks failed")
            for failure in self.failures:
                print(f"  - {failure}")
            return False
        print(f"PASS {label}: {self.checks} checks")
        return True


def clean_number(text):
    text = text.strip().replace("$", "").strip()
    return float(text)


def extract_section(report_text):
    lines = report_text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("## 7.5 ")]
    ends = [i for i, line in enumerate(lines) if line.startswith("## 7.6 ")]
    if len(starts) != 1 or len(ends) != 1:
        raise RuntimeError("Section 7.5/7.6 boundary not found")
    return "\n".join(lines[starts[0]:ends[0]]).rstrip(), "\n".join(
        lines[starts[0]:ends[0]])


def extract_tables(section):
    start = section.index("```latex") + len("```latex")
    end = section.index("```", start)
    latex = section[start:end]
    blocks = re.findall(r"\\begin\{table\}.*?\\end\{table\}", latex, re.S)
    if len(blocks) != 3:
        raise RuntimeError(f"expected three tables, found {len(blocks)}")
    labels = [re.search(r"\\label\{([^}]+)\}", block).group(1) for block in blocks]
    tables = {}
    for label, block in zip(labels, blocks):
        body = block[block.index(r"\midrule") + len(r"\midrule"):block.index(r"\bottomrule")]
        rows = []
        for line in body.splitlines():
            stripped = line.strip()
            if (not stripped or stripped.startswith(r"\midrule")
                    or stripped.startswith(r"\addlinespace")):
                continue
            stripped = re.sub(r"\\\\\s*$", "", stripped).strip()
            rows.append([cell.strip() for cell in stripped.split("&")])
        tables[label] = rows
    return tables


def verify_json(data, primary):
    v = Verifier()
    v.check(set(data["variants"]) == set(ORDER), "seven modelling variants")
    v.check(set(data["depth"]) == {"n8", "n12", "n16"}, "three depth sizes")
    v.check(data["meta"]["protocol"]["seeds"] == SEEDS, "protocol seeds")
    v.check(data["meta"]["protocol"]["qaoa_p_modelling"] == 1, "modelling p=1")
    v.check(data["meta"]["protocol"]["qaoa_p_depth"] == 2, "depth p=2")
    v.check(
        data["meta"]["validation"]["scenario_rho_max_abs_diff"] <= TOL,
        "tau=0.99 scenario validation recorded",
    )
    v.check(
        all(item["max_abs_diff"] == 0.0 for item in
            data["meta"]["validation"]["primary_qubo"].values()),
        "primary QUBO validation recorded",
    )

    # Scenario tables.
    for profile, filename in (
        ("tau95", "risk_scenarios_tau95_neutral.csv"),
        ("tau995", "risk_scenarios_tau995_neutral.csv"),
        ("primary", "risk_scenarios_tau99_neutral.csv"),
        ("role", "risk_scenarios_tau99_role.csv"),
    ):
        rows = data["scenarios"][profile]
        v.check(len(rows) == 21, f"{profile} has 21 scenarios")
        v.close(sum(row["rho"] for row in rows), 1.0, f"{profile} rho sum", 1e-12)
        frame = pd.read_csv(PROCESSED_DIR / filename)
        v.check(len(frame) == 21, f"{filename} has 21 rows")
        for row in rows:
            match = frame[frame["risk_id"] == row["risk_id"]]
            v.check(len(match) == 1, f"{profile} {row['risk_id']} in CSV")
            if len(match) == 1:
                csv_row = match.iloc[0]
                v.close(row["evidence"], csv_row["evidence"], f"{profile} {row['risk_id']} evidence")
                v.close(row["risk_raw"], csv_row["risk_raw"], f"{profile} {row['risk_id']} risk_raw")
                v.close(row["rho"], csv_row["rho"], f"{profile} {row['risk_id']} rho")
                v.close(
                    row["risk_raw"], row["evidence"] * row["impact"],
                    f"{profile} {row['risk_id']} impact",
                )

    # Rebuild every QUBO and every exact reference independently.
    builders = {}
    for variant, (filename, weights, capacity) in VARIANT_SETTINGS.items():
        scenario = pd.read_csv(PROCESSED_DIR / filename)
        if filename not in builders:
            builders[filename] = QUBOBuilder(scenario)
        builder = builders[filename]
        for n in SIZES:
            cell = data["variants"][variant]["cells"][f"n{n}"]
            K = capacity[n]
            v.check(cell["K"] == K, f"{variant} n={n} K")
            v.check(cell["objective_weights"] == list(weights), f"{variant} n={n} weights")
            Q0 = builder.build_unpenalised_qubo(n, K, weights=weights)
            Q = builder.build_qubo(n, K, weights=weights)
            stored = np.asarray(cell["qubo_unpenalised"], dtype=float)
            v.close(np.abs(Q0 - stored).max(), 0.0, f"{variant} n={n} QUBO")

            # Different enumeration loop from the runner.
            best = math.inf
            best_set = []
            for columns in itertools.combinations(range(n), K):
                x = np.zeros(n, dtype=int)
                x[list(columns)] = 1
                value = float(x @ Q0 @ x)
                if value < best - 1e-12:
                    best = value
                    best_set = [x]
                elif abs(value - best) <= 1e-12:
                    best_set.append(x)
            v.close(cell["exact"]["F0"], best, f"{variant} n={n} exact F0")
            stored_ties = [tie["x"] for tie in cell["exact"]["ties"]]
            v.check(
                sorted(tuple(x) for x in best_set) == sorted(tuple(x) for x in stored_ties),
                f"{variant} n={n} exhaustive tie set",
            )
            for tie in cell["exact"]["ties"]:
                value = float(np.asarray(tie["x"]) @ Q0 @ np.asarray(tie["x"]))
                v.close(tie["F0"], value, f"{variant} n={n} tie F0")
                v.check(sum(tie["x"]) == K, f"{variant} n={n} tie cardinality")
            v.check(cell["exact"]["tie_count"] == len(cell["exact"]["ties"]), f"{variant} n={n} tie count")
            v.check(
                cell["exact"]["feasible_count"] == math.comb(n, K),
                f"{variant} n={n} feasible count",
            )
            v.close(
                cell["cp_sat"]["F0"], cell["exact"]["F0"],
                f"{variant} n={n} CP-SAT agreement",
            )
            v.check(cell["cp_sat"]["agrees"] and cell["cp_sat"]["in_tie_set"], f"{variant} n={n} CP-SAT flags")
            v.check(cell["penalty"]["margin"] > 0, f"{variant} n={n} penalty margin")
            expected_margin = (
                float(
                    np.min([
                        np.asarray(tie["x"]) @ Q @ np.asarray(tie["x"])
                        for tie in cell["exact"]["ties"]
                    ])
                )
            )
            v.close(cell["penalty"]["min_feasible"], expected_margin, f"{variant} n={n} penalty min")

            # Metrics and greedy.
            metrics = builder.portfolio_metrics(cell["exact"]["x"], n, K, weights=weights)
            v.close(cell["exact"]["metrics"]["F0"], metrics["F0"], f"{variant} n={n} metrics F0")
            v.close(cell["exact"]["metrics"]["TCI"], metrics["TCI"], f"{variant} n={n} metrics TCI")
            v.close(
                float(np.asarray(cell["greedy"]["x"]) @ Q0 @ np.asarray(cell["greedy"]["x"])),
                cell["greedy"]["F0"], f"{variant} n={n} greedy F0",
            )
            v.close(cell["greedy"]["gap"], 0.0, f"{variant} n={n} greedy gap")

            _verify_qaoa(v, cell["qaoa"], n, K, cell["exact"]["F0"], builder, weights, variant)

            # Stability entry.
            portfolio = cell["primary_portfolio"]
            if portfolio["feasible"]:
                primary_x = np.asarray(portfolio["x"], dtype=int)
                v.close(
                    float(primary_x @ Q0 @ primary_x), portfolio["F0"],
                    f"{variant} n={n} primary F0",
                )
                v.close(
                    portfolio["delta_vs_variant_optimum"],
                    portfolio["F0"] - cell["exact"]["F0"],
                    f"{variant} n={n} primary delta",
                )

            # Structural tie claim in the table caption.
            if cell["exact"]["tie_count"] == 2:
                first, second = [set(tie["portfolio"]) for tie in cell["exact"]["ties"]]
                difference = first.symmetric_difference(second)
                if variant == "klow" and n == 12:
                    v.check(difference == {"C2", "C16"}, f"{variant} n={n} tie structure")
                else:
                    v.check(difference == {"C1", "C4"}, f"{variant} n={n} tie structure")

    # Depth block.
    for n in (8, 12, 16):
        block = data["depth"][f"n{n}"]
        key = f"n{n}_K{K_MAIN[n]}"
        archived = primary["instances"][key]
        v.check(block["K"] == K_MAIN[n], f"depth n={n} K")
        v.close(block["exact"]["F0"], archived["exact"]["F0"], f"depth n={n} exact F0")
        v.check(block["exact"]["x"] == archived["exact"]["x"], f"depth n={n} exact portfolio")
        v.check(
            [run["seed"] for run in block["p2"]["runs"]] == SEEDS,
            f"depth n={n} p2 seeds",
        )
        v.check(
            [run["seed"] for run in block["p1"]["runs"]] == SEEDS,
            f"depth n={n} p1 seeds",
        )
        for source, target in zip(
            [run for run in archived["qaoa"]["runs"] if run["seed"] in SEEDS],
            block["p1"]["runs"],
        ):
            v.check(source["x"] == target["x"], f"depth n={n} p1 portfolio seed {source['seed']}")
            v.close(source["F0"], target["F0"], f"depth n={n} p1 F0 seed {source['seed']}")
        depth_builder = builders["risk_scenarios_tau99_neutral.csv"]
        depth_Q0 = depth_builder.build_unpenalised_qubo(n, K_MAIN[n])
        v.check(
            block["p2"]["runs"][0]["circuit_depth"] > block["p1"]["runs"][0]["circuit_depth"],
            f"depth n={n} circuit depth increases",
        )
        _verify_qaoa_list(
            v, block["p2"], n, K_MAIN[n], block["exact"]["F0"],
            f"depth n={n} p2", depth_Q0, depth_builder, OBJ_WEIGHTS_MAIN,
        )

    return v


def _verify_qaoa_list(v, payload, n, K, exact_F0, tag, Q0, builder, weights):
    v.check(len(payload["runs"]) == 3, f"{tag} three runs")
    gaps = []
    for run in payload["runs"]:
        v.check(run["seed"] in SEEDS, f"{tag} seed")
        v.check(run["feasible_run"], f"{tag} feasible")
        v.check(sum(run["x"]) == K, f"{tag} cardinality")
        value = float(run["F0"])
        v.close(
            value, float(np.asarray(run["x"]) @ Q0 @ np.asarray(run["x"])),
            f"{tag} F0 seed {run['seed']}",
        )
        metrics = builder.portfolio_metrics(run["x"], n, K, weights=weights)
        v.close(run["metrics"]["TCI"], metrics["TCI"], f"{tag} TCI seed {run['seed']}")
        expected_gap = (value - exact_F0) / (abs(exact_F0) + 1e-12)
        if abs(expected_gap) <= 1e-12:
            expected_gap = 0.0
        v.close(run["gap"], expected_gap, f"{tag} gap seed {run['seed']}", 1e-9)
        gaps.append(run["gap"])
    summary = payload["summary"]
    v.close(summary["median_gap"], float(np.median(gaps)), f"{tag} median gap")
    v.close(summary["best_gap"], min(gaps), f"{tag} best gap")
    v.close(summary["worst_gap"], max(gaps), f"{tag} worst gap")
    hits = sum(1 for gap in gaps if abs(gap) <= 1e-9)
    v.check(summary["optimum_hits"] == hits, f"{tag} hit count")


def _verify_qaoa(v, payload, n, K, exact_F0, builder, weights, variant):
    tag = f"{variant} n={n} QAOA"
    v.check(len(payload["runs"]) == 3, f"{tag} three runs")
    gaps = []
    for run in payload["runs"]:
        v.check(run["seed"] in SEEDS, f"{tag} seed")
        v.check(run["feasible_run"], f"{tag} feasible")
        v.check(sum(run["x"]) == K, f"{tag} cardinality")
        value = float(run["F0"])
        expected_gap = (value - exact_F0) / (abs(exact_F0) + 1e-12)
        if abs(expected_gap) <= 1e-12:
            expected_gap = 0.0
        v.close(run["gap"], expected_gap, f"{tag} gap seed {run['seed']}", 1e-9)
        metrics = builder.portfolio_metrics(run["x"], n, K, weights=weights)
        v.close(run["metrics"]["TCI"], metrics["TCI"], f"{tag} TCI seed {run['seed']}")
        gaps.append(run["gap"])
    summary = payload["summary"]
    v.close(summary["median_gap"], float(np.median(gaps)), f"{tag} median gap")
    v.check(
        summary["optimum_hits"] == sum(1 for gap in gaps if abs(gap) <= 1e-9),
        f"{tag} hit count",
    )
    v.close(summary["median_tci"],
            float(np.median([run["metrics"]["TCI"] for run in payload["runs"]])),
            f"{tag} median TCI")


def verify_document(data, section, generated, tables):
    v = Verifier()
    v.check("TODO" not in section, "no TODO in Section 7.5")
    v.check("not executed" not in section.lower(), "Section 7.5 is not marked as pending")
    v.check(section == generated.rstrip(), "Section 7.5 equals the rendered section")

    modelling = tables["tab:results_sensitivity_modelling"]
    v.check(len(modelling) == 14, "modelling table has 14 rows")
    row = 0
    for variant in ORDER:
        for n in SIZES:
            cells = modelling[row]
            row += 1
            v.check(len(cells) == 9, f"modelling table row {row} has 9 columns")
            cell = data["variants"][variant]["cells"][f"n{n}"]
            exact = cell["exact"]
            summary = cell["qaoa"]["summary"]
            v.check(cells[0] == LABELS[variant], f"modelling row {row} label")
            v.check(int(cells[1]) == n, f"modelling row {row} n")
            v.check(int(cells[2]) == cell["K"], f"modelling row {row} K")
            v.check(int(cells[3]) == exact["tie_count"], f"modelling row {row} ties")
            v.check(cells[4] == ", ".join(exact["portfolio"]), f"modelling row {row} portfolio")
            v.close(clean_number(cells[5]), exact["metrics"]["TCI"], f"modelling row {row} TCI", DISPLAY_TOL)
            v.close(clean_number(cells[6]), exact["F0"], f"modelling row {row} F0", DISPLAY_TOL)
            v.check(cells[7] == f"{summary['optimum_hits']}/{summary['total_runs']}",
                    f"modelling row {row} hits")
            v.close(clean_number(cells[8]), summary["median_gap"], f"modelling row {row} median gap", DISPLAY_TOL)

    stability = tables["tab:results_sensitivity_stability"]
    v.check(len(stability) == 7, "stability table has 7 rows")
    for row, variant in enumerate(ORDER):
        cells = stability[row]
        v.check(len(cells) == 3, f"stability row {row} has 3 columns")
        v.check(cells[0] == LABELS[variant], f"stability row {row} label")
        for column, n in ((1, 12), (2, 16)):
            portfolio = data["variants"][variant]["cells"][f"n{n}"]["primary_portfolio"]
            if portfolio["feasible"]:
                v.close(clean_number(cells[column]), portfolio["delta_vs_variant_optimum"],
                        f"stability {variant} n={n}", DISPLAY_TOL)
            else:
                v.check(cells[column] == "n/a", f"stability {variant} n={n} n/a")

    depth = tables["tab:results_sensitivity_depth"]
    v.check(len(depth) == 6, "depth table has 6 rows")
    row = 0
    for n in (8, 12, 16):
        for p in ("p1", "p2"):
            cells = depth[row]
            row += 1
            v.check(len(cells) == 11, f"depth row {row} has 11 columns")
            summary = data["depth"][f"n{n}"][p]["summary"]
            v.check(int(cells[0]) == n, f"depth row {row} n")
            v.check(int(cells[1]) == data["depth"][f"n{n}"]["K"], f"depth row {row} K")
            v.check(int(cells[2]) == int(p[1]), f"depth row {row} p")
            v.check(cells[3] == f"{summary['optimum_hits']}/{summary['total_runs']}",
                    f"depth row {row} hits")
            v.close(clean_number(cells[4]), summary["median_gap"], f"depth row {row} median", DISPLAY_TOL)
            v.close(clean_number(cells[5]), summary["best_gap"], f"depth row {row} best", DISPLAY_TOL)
            v.close(clean_number(cells[6]), summary["worst_gap"], f"depth row {row} worst", DISPLAY_TOL)
            v.close(clean_number(cells[7]), summary["median_tci"], f"depth row {row} TCI", DISPLAY_TOL)
            v.close(clean_number(cells[8]), summary["median_mass_optimal"], f"depth row {row} Popt", DISPLAY_TOL)
            v.check(int(cells[9]) == round(summary["median_circuit_depth"]), f"depth row {row} depth")
            v.close(clean_number(cells[10]), summary["median_time_optimisation"],
                    f"depth row {row} time", 5.1e-4)
    return v


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", default=str(DEFAULT_JSON))
    parser.add_argument("--primary", default=str(DEFAULT_PRIMARY))
    parser.add_argument("--section", default=str(DEFAULT_SECTION))
    parser.add_argument("--results-md", default=str(DEFAULT_REPORT))
    args = parser.parse_args()

    data = json.loads(Path(args.json).read_text(encoding="utf-8"))
    primary = json.loads(Path(args.primary).read_text(encoding="utf-8"))
    generated = Path(args.section).read_text(encoding="utf-8")
    report = Path(args.results_md).read_text(encoding="utf-8")
    section, _ = extract_section(report)
    tables = extract_tables(section)

    json_verifier = verify_json(data, primary)
    doc_verifier = verify_document(data, section, generated, tables)

    ok_json = json_verifier.summary("sensitivity_results.json")
    ok_doc = doc_verifier.summary(str(args.results_md))
    ok = ok_json and ok_doc
    print("\nRESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
