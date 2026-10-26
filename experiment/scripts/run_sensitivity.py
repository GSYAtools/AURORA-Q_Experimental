"""Run the pre-declared AURORA-Q sensitivity campaign.

This script implements exactly the comparison set frozen in Section 6.13 of the
manuscript and announced in Section 7.5:

  * modelling sensitivities at n = 12 and n = 16:
        tau = 0.95, tau = 0.995, role-aware impact,
        weights SENS1 = (0.75, 0.15, 0.10),
        weights SENS2 = (0.50, 0.25, 0.25),
        K_LOW and K_HIGH capacities;
  * depth sensitivity at n = 8, 12 and 16 with QAOA p = 2.

Both blocks use the first three frozen QAOA seeds (260813, 260814, 260815). The
p = 1 depth counterpart is not re-run: it is extracted from the corrected
primary campaign in results/experiment_results.json, which used the same seeds.

Every modelling variant gets its own exact reference, because changing tau,
impact, weights or K changes the objective. The reference is computed twice
(exhaustive enumeration over all fixed-cardinality portfolios and OR-Tools
CP-SAT), the complete tie set is retained, and the cardinality penalty is
checked independently.

Outputs
-------
results/sensitivity_results.json
results/sensitivity_2026-10-26.log
data/processed/risk_scenarios_tau95_neutral.csv
data/processed/risk_scenarios_tau995_neutral.csv
data/processed/risk_scenarios_tau99_role.csv
data/processed/kri_device_details_tau95.csv
data/processed/kri_device_details_tau995.csv

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/run_sensitivity.py
    ~/.venvs/aurora-q/bin/python scripts/run_sensitivity.py --resume
"""

import argparse
import hashlib
import itertools
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.optimization.controls import BENCHMARK_SIZES, K_HIGH, K_LOW, K_MAIN
from src.optimization.qubo_builder import QUBOBuilder
from src.risk_compiler.kri_calculator import KRICalculator
from src.solvers.greedy import GreedySolver
from src.solvers.ortools_solver import OrtoolsSolver
from src.solvers.qaoa_solver import QAOASolver, penalised_energies
from src.utils.config import (
    HASH_ATTACK_CSV,
    HASH_BENIGN_CSV,
    KRI_D_FEATURES,
    KRI_S_FEATURES,
    KRI_V_FEATURE,
    NEAR_OPT_TOL,
    OBJ_WEIGHTS_MAIN,
    OBJ_WEIGHTS_SENS1,
    OBJ_WEIGHTS_SENS2,
    PENALTY,
    PROCESSED_DIR,
    QAOA_SEEDS,
    RESULTS_DIR,
    raw_file,
)
from src.utils.environment import collect_environment

# --------------------------------------------------------------------------- #
# Frozen protocol values for this campaign
# --------------------------------------------------------------------------- #
SEEDS = QAOA_SEEDS[:3]                 # 260813, 260814, 260815
MODELLING_SIZES = (12, 16)
DEPTH_SIZES = (8, 12, 16)
QAOA_SHOTS = 1024
QAOA_MAXITER = 100
QAOA_P_MODELLING = 1
QAOA_P_DEPTH = 2
TIE_TOL = 1e-9                         # same tolerance as the primary campaign
VALIDATION_TOL = 1e-9

OUTPUT_JSON = RESULTS_DIR / "sensitivity_results.json"
LOG_PATH = RESULTS_DIR / "sensitivity_2026-10-26.log"

# variant key -> (scenario profile, objective weights, capacity table, label)
VARIANTS = {
    "tau95": ("tau95", OBJ_WEIGHTS_MAIN, K_MAIN,
              r"KRI threshold $\tau=0.95$, neutral impact"),
    "tau995": ("tau995", OBJ_WEIGHTS_MAIN, K_MAIN,
               r"KRI threshold $\tau=0.995$, neutral impact"),
    "role": ("role", OBJ_WEIGHTS_MAIN, K_MAIN,
             "Role-aware impact profile, $\\tau=0.99$"),
    "sens1": ("primary", OBJ_WEIGHTS_SENS1, K_MAIN,
              r"Coverage-dominant weights $(0.75,0.15,0.10)$"),
    "sens2": ("primary", OBJ_WEIGHTS_SENS2, K_MAIN,
              r"Balanced weights $(0.50,0.25,0.25)$"),
    "klow": ("primary", OBJ_WEIGHTS_MAIN, K_LOW,
             r"Low capacity $K_{\mathrm{low}}$"),
    "khigh": ("primary", OBJ_WEIGHTS_MAIN, K_HIGH,
              r"High capacity $K_{\mathrm{high}}$"),
}


class Tee:
    """Write a stream to stdout and to the campaign log at the same time."""

    def __init__(self, path):
        self.terminal = sys.stdout
        path.parent.mkdir(parents=True, exist_ok=True)
        self.log = path.open("w", encoding="utf-8")

    def write(self, text):
        self.terminal.write(text)
        self.log.write(text)

    def flush(self):
        self.terminal.flush()
        self.log.flush()

    def close(self):
        self.log.close()


def sha256_file(path):
    """SHA-256 of a large input file, read in blocks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def git_state():
    """Commit hash and short dirty-file list of the working copy."""
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"], capture_output=True, text=True, check=False
    ).stdout.splitlines()
    return {"commit": commit, "dirty": status}


def quantised_F0(x, Q0):
    """Protocol objective from the six-decimal unpenalised QUBO."""
    return QUBOBuilder.qubo_value(x, Q0)


def gap(value, reference):
    """Relative gap with respect to the exact optimum.

    Differences below 1e-12 are floating-point noise from evaluating the same
    portfolio through two multiplication orders; they are reported as exact
    hits instead of as tiny negative gaps.
    """
    delta = value - reference
    if abs(delta) <= 1e-12:
        return 0.0
    return delta / (abs(reference) + 1e-12)


def portfolio(x, n):
    """Control identifiers selected by a bit vector in frozen order."""
    from src.optimization.controls import CONTROL_ORDER

    return [CONTROL_ORDER[j] for j in range(n) if int(x[j]) == 1]


def enumerate_optima(Q0, n, K, tol=TIE_TOL):
    """Enumerate every fixed-cardinality portfolio and return the complete tie set.

    Ranking uses the six-decimal Q0, exactly as the primary campaign. The tie
    tolerance is absolute on F0; portfolios within `tol` of the minimum are
    treated as optimal and reported separately.
    """
    index_sets = list(itertools.combinations(range(n), K))
    X = np.zeros((len(index_sets), n), dtype=float)
    for row, columns in enumerate(index_sets):
        X[row, list(columns)] = 1.0
    values = np.einsum("ci,ij,cj->c", X, Q0, X)
    best = float(values.min())
    selected = np.flatnonzero(values <= best + tol)
    ties = [
        {"x": X[i].astype(int).tolist(), "F0": float(values[i])}
        for i in selected
    ]
    ties.sort(key=lambda item: tuple(item["x"]))
    return ties, best, len(index_sets)


def summarise(values):
    """Median, best, worst and interquartile range of a list of gaps."""
    if not values:
        return {"count": 0}
    arr = np.asarray(values, dtype=float)
    q25, q75 = np.percentile(arr, [25, 75])
    return {
        "count": int(arr.size),
        "median_gap": float(np.median(arr)),
        "best_gap": float(arr.min()),
        "worst_gap": float(arr.max()),
        "iqr_gap": float(q75 - q25),
    }


def qaoa_summary(runs):
    """Descriptive summary of three QAOA runs, mirroring the primary runner."""
    feasible = [run for run in runs if run.get("feasible_run")]
    summary = summarise([run["gap"] for run in feasible])
    summary.update({
        "feasible_runs": len(feasible),
        "total_runs": len(runs),
        "optimum_hits": sum(1 for run in feasible if abs(run["gap"]) <= 1e-9),
        "optimum_hit_rate": (
            sum(1 for run in feasible if abs(run["gap"]) <= 1e-9) / len(feasible)
            if feasible else 0.0
        ),
        "near_optimal_hits": sum(1 for run in feasible if run["gap"] <= NEAR_OPT_TOL),
        "near_optimal_hit_rate": (
            sum(1 for run in feasible if run["gap"] <= NEAR_OPT_TOL) / len(feasible)
            if feasible else 0.0
        ),
    })
    for key, field in (
        ("median_tci", "metrics"),
        ("median_mass_optimal", "mass_optimal"),
        ("median_mass_feasible", "mass_feasible"),
    ):
        if feasible:
            values = [
                run[field]["TCI"] if field == "metrics" else run[field]
                for run in feasible
            ]
            summary[key] = float(np.median(values))
        else:
            summary[key] = 0.0
    for key, field in (
        ("median_n_evaluations", "n_evaluations"),
        ("median_circuit_depth", "circuit_depth"),
        ("median_time_optimisation", "time_optimisation"),
        ("median_time_sampling", "time_sampling"),
    ):
        summary[key] = (
            float(np.median([run[field] for run in feasible])) if feasible else 0.0
        )
    return summary


def run_qaoa(solver, builder, Q, Q0, n, K, seeds, reference_F0):
    """Run QAOA for a list of seeds and return the per-run records."""
    runs = []
    for seed in seeds:
        result = solver.solve(
            Q, Q0, n, K, seed=int(seed), reference_F0=reference_F0
        )
        if not result["feasible_run"]:
            runs.append({"seed": int(seed), "feasible_run": False})
            print(f"    QAOA seed {seed}: no feasible sample")
            continue
        metrics = builder.portfolio_metrics(result["x"], n, K)
        run_gap = result["gap"]
        run_modal_gap = result["modal_gap"]
        if abs(run_gap) <= 1e-12:
            run_gap = 0.0
        if abs(run_modal_gap) <= 1e-12:
            run_modal_gap = 0.0
        runs.append({
            "seed": int(seed),
            "feasible_run": True,
            "x": result["x"],
            "F0": result["F0"],
            "gap": run_gap,
            "metrics": metrics,
            "modal_x": result["modal_x"],
            "modal_F0": result["modal_F0"],
            "modal_gap": run_modal_gap,
            "modal_probability": result["modal_probability"],
            "mass_feasible": result["mass_feasible"],
            "mass_optimal": result["mass_optimal"],
            "mass_near_optimal": result["mass_near_optimal"],
            "params": result["params"],
            "objective": result["objective"],
            "n_evaluations": result["n_evaluations"],
            "circuit_depth": result["circuit_depth"],
            "circuit_ops": result["circuit_ops"],
            "counts_top": result["counts_top"],
            "time_optimisation": result["time_optimisation"],
            "time_sampling": result["time_sampling"],
        })
    return runs


def penalty_check(Q, n, K):
    """Confirm that the best penalised state is feasible and by what margin."""
    energies = penalised_energies(Q)
    indices = np.arange(2 ** n, dtype=np.int64)
    bits = ((indices[:, None] >> np.arange(n)[None, :]) & 1)
    cardinality = bits.sum(axis=1)
    feasible = energies[cardinality == K]
    infeasible = energies[cardinality != K]
    return {
        "min_feasible": float(feasible.min()),
        "min_infeasible": float(infeasible.min()),
        "margin": float(infeasible.min() - feasible.min()),
    }


def validate_primary(scenarios_tau99, kri99, primary):
    """Prove that this pipeline reproduces the corrected primary campaign."""
    report = {}

    old_kri = pd.read_csv(PROCESSED_DIR / "kri_device_details_tau99.csv")
    merged = old_kri.merge(
        kri99, on=["device_name", "threat"], suffixes=("_old", "_new"), how="outer",
        indicator=True,
    )
    if not (merged["_merge"] == "both").all():
        raise RuntimeError("tau=0.99 KRI device set does not match the primary file")
    report["kri_rows"] = int(len(merged))
    for column in ("kri_v", "kri_s", "kri_d", "e_device"):
        diff = float((merged[f"{column}_old"] - merged[f"{column}_new"]).abs().max())
        report[f"kri_{column}_max_abs_diff"] = diff
        if diff > VALIDATION_TOL:
            raise RuntimeError(f"tau=0.99 KRI mismatch in {column}: {diff}")
    report["kri_n_windows_equal"] = bool(
        (merged["n_windows_old"] == merged["n_windows_new"]).all()
    )

    old_risk = pd.read_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv")
    merged = old_risk.merge(
        scenarios_tau99, on="risk_id", suffixes=("_old", "_new"), how="outer",
        indicator=True,
    )
    if not (merged["_merge"] == "both").all():
        raise RuntimeError("tau=0.99 scenario set does not match the primary file")
    report["scenario_rows"] = int(len(merged))
    for column in ("evidence", "risk_raw", "rho"):
        diff = float((merged[f"{column}_old"] - merged[f"{column}_new"]).abs().max())
        report[f"scenario_{column}_max_abs_diff"] = diff
        if diff > VALIDATION_TOL:
            raise RuntimeError(f"tau=0.99 scenario mismatch in {column}: {diff}")

    # Rebuild the six primary QUBOs and compare them with the archived matrices.
    builder = QUBOBuilder(scenarios_tau99)
    report["primary_qubo"] = {}
    for n in BENCHMARK_SIZES:
        key = f"n{n}_K{K_MAIN[n]}"
        Q0 = builder.build_unpenalised_qubo(n, K_MAIN[n])
        archived = np.asarray(primary["instances"][key]["qubo_unpenalised"], dtype=float)
        diff = float(np.abs(Q0 - archived).max())
        exact = quantised_F0(primary["instances"][key]["exact"]["x"], Q0)
        archived_F0 = float(primary["instances"][key]["exact"]["F0"])
        report["primary_qubo"][key] = {
            "max_abs_diff": diff,
            "exact_F0_diff": abs(exact - archived_F0),
        }
        if diff > 0.0:
            raise RuntimeError(f"primary QUBO mismatch at {key}: {diff}")
        if abs(exact - archived_F0) > VALIDATION_TOL:
            raise RuntimeError(f"primary exact F0 mismatch at {key}")
    return report


def validate_against_primary(record, key, primary):
    """Check that the rebuilt primary-depth reference equals the archived one."""
    archived = primary["instances"][key]
    if abs(record["exact"]["F0"] - float(archived["exact"]["F0"])) > VALIDATION_TOL:
        raise RuntimeError(f"exact F0 differs from the primary campaign at {key}")
    if record["exact"]["portfolio"] != portfolio(archived["exact"]["x"], record["n"]):
        raise RuntimeError(f"exact portfolio differs from the primary campaign at {key}")


def write_json(output):
    OUTPUT_JSON.write_text(json.dumps(output, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--resume", action="store_true",
        help="keep cells already present in sensitivity_results.json",
    )
    args = parser.parse_args()

    tee = Tee(LOG_PATH)
    sys.stdout = tee
    try:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        print("=" * 72)
        print("AURORA-Q pre-declared sensitivity campaign")
        print("=" * 72)

        started = time.time()

        # ---------------------------------------------------------------- inputs
        attack_path = raw_file("attack_samples_1sec.csv")
        benign_path = raw_file("benign_samples_1sec.csv")
        print(f"\nAttack file: {attack_path}")
        print(f"Benign file: {benign_path}")

        hashes = {
            "attack_csv": sha256_file(attack_path),
            "benign_csv": sha256_file(benign_path),
        }
        if hashes["attack_csv"] != HASH_ATTACK_CSV:
            raise RuntimeError("attack CSV hash does not match config.HASH_ATTACK_CSV")
        if hashes["benign_csv"] != HASH_BENIGN_CSV:
            raise RuntimeError("benign CSV hash does not match config.HASH_BENIGN_CSV")
        print("Input hashes match config.HASH_ATTACK_CSV and HASH_BENIGN_CSV")

        columns = ["device_name", "label2", KRI_V_FEATURE] + KRI_S_FEATURES + KRI_D_FEATURES
        attack = pd.read_csv(attack_path, usecols=columns)
        benign = pd.read_csv(benign_path, usecols=columns)
        print(f"Loaded attack={attack.shape}, benign={benign.shape}")

        calculator = KRICalculator(benign, attack)

        kri = {}
        t0 = time.time()
        for tau in (0.95, 0.99, 0.995):
            kri[tau] = calculator.compute_kri_for_tau(tau)
            print(f"KRI at tau={tau}: {len(kri[tau])} device-threat rows "
                  f"({time.time() - t0:.2f} s cumulative)")

        scenarios = {
            "tau95": calculator.build_risk_scenarios(
                kri[0.95], tau=0.95, impact_profile="neutral"),
            "tau995": calculator.build_risk_scenarios(
                kri[0.995], tau=0.995, impact_profile="neutral"),
            "primary": calculator.build_risk_scenarios(
                kri[0.99], tau=0.99, impact_profile="neutral"),
            "role": calculator.build_risk_scenarios(
                kri[0.99], tau=0.99, impact_profile="role"),
        }

        # Persist the three sensitivity scenario sets, in the same column order
        # as the primary processed CSV.
        scenario_files = {
            "tau95": "risk_scenarios_tau95_neutral.csv",
            "tau995": "risk_scenarios_tau995_neutral.csv",
            "role": "risk_scenarios_tau99_role.csv",
        }
        for key, filename in scenario_files.items():
            scenarios[key].to_csv(PROCESSED_DIR / filename, index=False)
            print(f"  wrote {PROCESSED_DIR / filename}")
        for tau, tag in ((0.95, "tau95"), (0.995, "tau995")):
            path = PROCESSED_DIR / f"kri_device_details_{tag}.csv"
            kri[tau].to_csv(path, index=False)
            print(f"  wrote {path}")

        # ------------------------------------------------------------ primary data
        primary_path = RESULTS_DIR / "experiment_results.json"
        primary = json.loads(primary_path.read_text(encoding="utf-8"))
        if list(primary["meta"]["objective_weights"]) != list(OBJ_WEIGHTS_MAIN):
            raise RuntimeError("primary campaign does not use the main weights")
        if primary["meta"]["qaoa_p"] != 1:
            raise RuntimeError("primary campaign is not the p=1 campaign")

        print("\nValidating the pipeline against the corrected primary campaign")
        validation = validate_primary(scenarios["primary"], kri[0.99], primary)
        validation["input_hashes"] = hashes
        print(f"  tau=0.99 KRI reproduced ({validation['kri_rows']} rows)")
        print(f"  tau=0.99 scenarios reproduced ({validation['scenario_rows']} rows)")
        print("  six primary QUBO matrices reproduced exactly")

        # --------------------------------------------------------------- output
        output = {
            "meta": {
                "campaign": "pre-declared sensitivity analyses (Section 6.13, Section 7.5)",
                "protocol": {
                    "sizes_modelling": list(MODELLING_SIZES),
                    "sizes_depth": list(DEPTH_SIZES),
                    "seeds": list(SEEDS),
                    "qaoa_p_modelling": QAOA_P_MODELLING,
                    "qaoa_p_depth": QAOA_P_DEPTH,
                    "qaoa_shots": QAOA_SHOTS,
                    "qaoa_maxiter": QAOA_MAXITER,
                    "tie_tolerance": TIE_TOL,
                    "note": (
                        "The p=1 depth counterpart is extracted from the corrected "
                        "primary campaign; no primary run is repeated."
                    ),
                },
                "objective_weights_main": list(OBJ_WEIGHTS_MAIN),
                "objective_weights_sens1": list(OBJ_WEIGHTS_SENS1),
                "objective_weights_sens2": list(OBJ_WEIGHTS_SENS2),
                "penalty": PENALTY,
                "near_optimal_tolerance": NEAR_OPT_TOL,
                "environment": collect_environment(),
                "git": git_state(),
                "validation": validation,
            },
            "scenarios": {
                key: df.to_dict(orient="records") for key, df in scenarios.items()
            },
            "variants": {},
            "depth": {},
        }

        if args.resume and OUTPUT_JSON.exists():
            previous = json.loads(OUTPUT_JSON.read_text(encoding="utf-8"))
            output["variants"] = previous.get("variants", {})
            output["depth"] = previous.get("depth", {})
            print(f"\nResume mode: {len(output['variants'])} variant(s), "
                  f"{len(output['depth'])} depth size(s) already present")

        # ---------------------------------------------------------- QUBO builders
        builders = {
            "tau95": QUBOBuilder(scenarios["tau95"]),
            "tau995": QUBOBuilder(scenarios["tau995"]),
            "role": QUBOBuilder(scenarios["role"]),
            "primary": QUBOBuilder(scenarios["primary"]),
        }

        exact_solver = OrtoolsSolver()
        greedy_solver = GreedySolver()
        qaoa_p1 = QAOASolver(shots=QAOA_SHOTS, maxiter=QAOA_MAXITER, p=1)

        # ------------------------------------------------------ modelling block
        print("\n" + "=" * 72)
        print("Modelling sensitivities (n = 12, 16; QAOA p = 1)")
        print("=" * 72)

        for variant, (scenario_key, weights, capacity, label) in VARIANTS.items():
            builder = builders[scenario_key]
            output["variants"].setdefault(variant, {
                "label": label,
                "scenario_profile": scenario_key,
                "objective_weights": list(weights),
                "capacity_table": "K_MAIN" if capacity is K_MAIN else (
                    "K_LOW" if capacity is K_LOW else "K_HIGH"),
                "cells": {},
            })
            for n in MODELLING_SIZES:
                K = capacity[n]
                cell_key = f"n{n}"
                if args.resume and cell_key in output["variants"][variant]["cells"]:
                    print(f"\n[{variant}] n={n}, K={K}: already present, skipped")
                    continue

                print(f"\n[{variant}] n={n}, K={K}, weights={weights}")
                Q0 = builder.build_unpenalised_qubo(n, K, weights=weights)
                Q = builder.build_qubo(n, K, weights=weights)

                t0 = time.time()
                ties, exact_F0, feasible_count = enumerate_optima(Q0, n, K)
                t_exact = time.time() - t0
                best_x = np.asarray(ties[0]["x"], dtype=int)
                metrics = builder.portfolio_metrics(best_x, n, K, weights=weights)

                t0 = time.time()
                cp = exact_solver.solve(Q0, n, K)
                t_cp = time.time() - t0
                if cp["x"] is None:
                    raise RuntimeError(f"CP-SAT failed at {variant} n={n}")
                agrees = abs(float(cp["energy"]) - exact_F0) <= TIE_TOL
                cp_in_ties = any(
                    list(map(int, cp["x"])) == tie["x"] for tie in ties
                )
                if not (agrees and cp_in_ties):
                    raise RuntimeError(
                        f"exact references disagree at {variant} n={n}: "
                        f"enumeration={exact_F0}, CP-SAT={cp['energy']}"
                    )

                margin = penalty_check(Q, n, K)
                if margin["margin"] <= 0:
                    raise RuntimeError(
                        f"penalised optimum is infeasible at {variant} n={n}: {margin}"
                    )

                t0 = time.time()
                greedy = greedy_solver.solve(Q0, n, K)
                t_greedy = time.time() - t0
                greedy_F0 = quantised_F0(greedy["x"], Q0)
                greedy_metrics = builder.portfolio_metrics(
                    greedy["x"], n, K, weights=weights)

                print(f"  EXACT  F0={exact_F0:+.6f} TCI={metrics['TCI']:.6f} "
                      f"portfolio={','.join(portfolio(best_x, n))} "
                      f"ties={len(ties)}/{feasible_count}")

                t0 = time.time()
                runs = run_qaoa(qaoa_p1, builder, Q, Q0, n, K, SEEDS, exact_F0)
                t_qaoa = time.time() - t0
                summary = qaoa_summary(runs)

                # Does the primary optimal portfolio survive this variant?
                primary_x = primary["instances"][f"n{n}_K{K_MAIN[n]}"]["exact"]["x"]
                primary_feasible = int(np.sum(primary_x)) == K
                if primary_feasible:
                    primary_F0 = quantised_F0(primary_x, Q0)
                    raw_delta = primary_F0 - exact_F0
                    primary_delta = 0.0 if abs(raw_delta) <= 1e-12 else raw_delta
                    primary_is_optimal = abs(primary_delta) <= TIE_TOL
                else:
                    primary_F0 = None
                    primary_delta = None
                    primary_is_optimal = False

                print(f"  GREEDY gap={gap(greedy_F0, exact_F0):+.6f} | "
                      f"QAOA hits={summary['optimum_hits']}/{summary['total_runs']} "
                      f"median_gap={summary.get('median_gap', float('nan')):+.6f}")
                print(f"  primary portfolio under this variant: "
                      f"{'optimal' if primary_is_optimal else 'NOT optimal'}"
                      + ("" if primary_feasible else " (capacity mismatch)"))

                output["variants"][variant]["cells"][cell_key] = {
                    "n": n,
                    "K": K,
                    "objective_weights": list(weights),
                    "qubo_unpenalised": Q0.tolist(),
                    "exact": {
                        "x": best_x.tolist(),
                        "portfolio": portfolio(best_x, n),
                        "F0": exact_F0,
                        "metrics": metrics,
                        "ties": [
                            {**tie, "portfolio": portfolio(tie["x"], n)} for tie in ties
                        ],
                        "tie_count": len(ties),
                        "feasible_count": feasible_count,
                        "time": t_exact,
                    },
                    "cp_sat": {
                        "x": list(map(int, cp["x"])),
                        "F0": float(cp["energy"]),
                        "agrees": agrees,
                        "in_tie_set": cp_in_ties,
                        "time": t_cp,
                    },
                    "penalty": margin,
                    "greedy": {
                        "x": list(map(int, greedy["x"])),
                        "portfolio": portfolio(greedy["x"], n),
                        "F0": greedy_F0,
                        "gap": gap(greedy_F0, exact_F0),
                        "metrics": greedy_metrics,
                        "time": t_greedy,
                    },
                    "qaoa": {"runs": runs, "summary": summary, "time": t_qaoa},
                    "primary_portfolio": {
                        "x": primary_x,
                        "portfolio": portfolio(primary_x, n),
                        "feasible": bool(primary_feasible),
                        "F0": primary_F0,
                        "delta_vs_variant_optimum": primary_delta,
                        "is_optimal": bool(primary_is_optimal),
                    },
                }
                write_json(output)

        # ---------------------------------------------------------- depth block
        print("\n" + "=" * 72)
        print("Depth sensitivity (n = 8, 12, 16; QAOA p = 1 vs p = 2)")
        print("=" * 72)

        builder = builders["primary"]
        qaoa_p2 = QAOASolver(shots=QAOA_SHOTS, maxiter=QAOA_MAXITER, p=2)

        for n in DEPTH_SIZES:
            K = K_MAIN[n]
            key = f"n{n}_K{K}"
            if args.resume and f"n{n}" in output["depth"]:
                print(f"\n[n={n}] already present, skipped")
                continue

            print(f"\n[n={n}, K={K}]")
            Q0 = builder.build_unpenalised_qubo(n, K)
            Q = builder.build_qubo(n, K)
            ties, exact_F0, feasible_count = enumerate_optima(Q0, n, K)
            metrics = builder.portfolio_metrics(ties[0]["x"], n, K)
            validate_against_primary(
                {"n": n, "exact": {
                    "F0": exact_F0,
                    "portfolio": portfolio(ties[0]["x"], n),
                    "x": ties[0]["x"],
                }},
                key, primary,
            )

            archived_runs = [
                dict(run) for run in primary["instances"][key]["qaoa"]["runs"]
                if int(run["seed"]) in SEEDS
            ]
            if [int(run["seed"]) for run in archived_runs] != list(SEEDS):
                raise RuntimeError(f"primary p=1 runs missing for {key}")
            for run in archived_runs:
                if run.get("gap") is not None and abs(run["gap"]) <= 1e-12:
                    run["gap"] = 0.0
            p1_summary = qaoa_summary(archived_runs)

            print(f"  EXACT F0={exact_F0:+.6f} TCI={metrics['TCI']:.6f} "
                  f"ties={len(ties)}/{feasible_count}")
            print(f"  p=1 (primary) hits={p1_summary['optimum_hits']}/3 "
                  f"median_gap={p1_summary.get('median_gap', float('nan')):+.6f}")

            t0 = time.time()
            p2_runs = run_qaoa(qaoa_p2, builder, Q, Q0, n, K, SEEDS, exact_F0)
            t_p2 = time.time() - t0
            p2_summary = qaoa_summary(p2_runs)
            print(f"  p=2 hits={p2_summary['optimum_hits']}/3 "
                  f"median_gap={p2_summary.get('median_gap', float('nan')):+.6f} "
                  f"({t_p2:.1f} s)")

            paired = []
            for run1, run2 in zip(archived_runs, p2_runs):
                if run1.get("feasible_run") and run2.get("feasible_run"):
                    paired.append({
                        "seed": int(run1["seed"]),
                        "gap_p1": run1["gap"],
                        "gap_p2": run2["gap"],
                        "delta_gap": run2["gap"] - run1["gap"],
                        "tci_p1": run1["metrics"]["TCI"],
                        "tci_p2": run2["metrics"]["TCI"],
                    })
                else:
                    paired.append({
                        "seed": int(run1["seed"]),
                        "gap_p1": run1.get("gap"),
                        "gap_p2": run2.get("gap"),
                        "delta_gap": None,
                        "tci_p1": None,
                        "tci_p2": None,
                    })

            output["depth"][f"n{n}"] = {
                "n": n,
                "K": K,
                "exact": {
                    "x": ties[0]["x"],
                    "portfolio": portfolio(ties[0]["x"], n),
                    "F0": exact_F0,
                    "metrics": metrics,
                    "ties": [
                        {**tie, "portfolio": portfolio(tie["x"], n)} for tie in ties
                    ],
                    "tie_count": len(ties),
                    "feasible_count": feasible_count,
                },
                "p1": {
                    "source": "experiment_results.json",
                    "runs": archived_runs,
                    "summary": p1_summary,
                },
                "p2": {"runs": p2_runs, "summary": p2_summary, "time": t_p2},
                "paired": paired,
            }
            write_json(output)

        output["meta"]["elapsed_seconds"] = time.time() - started
        write_json(output)

        print("\n" + "=" * 72)
        print(f"Done in {output['meta']['elapsed_seconds']:.1f} s")
        print(f"Results: {OUTPUT_JSON}")
        print(f"Log:     {LOG_PATH}")
        print("=" * 72)
    finally:
        sys.stdout = tee.terminal
        tee.close()


if __name__ == "__main__":
    main()
