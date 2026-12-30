"""Run the main AURORA-Q experiment for the six frozen benchmark sizes.

Every instance is scored on the six-decimal unpenalised QUBO Q0, which is the
objective fixed by Section 6.9 of the manuscript:

    x^T Q0 x = F0(x) = -w1 B(x) + w2 D(x) + w3 C(x)

The penalised QUBO Q = Q0 + P (sum x - K)^2 is used only by the solvers that
need a cardinality constraint encoded in the energy landscape (QAOA). Greedy and
simulated annealing work on Q0 directly, because both explore fixed-cardinality
points or prefixes where the penalty is constant.

Output: results/experiment_results.json

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/run_experiment.py
    ~/.venvs/aurora-q/bin/python scripts/run_experiment.py --plots
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.optimization.controls import BENCHMARK_SIZES, K_MAIN
from src.optimization.qubo_builder import QUBOBuilder
from src.solvers.exhaustive import ExhaustiveSolver
from src.solvers.greedy import GreedySolver
from src.solvers.ortools_solver import OrtoolsSolver
from src.solvers.qaoa_solver import QAOASolver
from src.solvers.sa import SASolver
from src.utils.config import (
    NEAR_OPT_TOL,
    OBJ_WEIGHTS_MAIN,
    PENALTY,
    PROCESSED_DIR,
    QAOA_SEEDS,
    RESULTS_DIR,
    SA_SEEDS,
)
from src.utils.environment import collect_environment

TAU = 0.99
IMPACT_PROFILE = "neutral"
QAOA_SHOTS = 1024
QAOA_MAXITER = 100


def quantised_F0(x, Q0):
    """Protocol objective of a portfolio, from the quantised coefficients."""
    return QUBOBuilder.qubo_value(x, Q0)


def gap(value, reference):
    """Relative gap with respect to the exact optimum."""
    return (value - reference) / (abs(reference) + 1e-12)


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


def main(plots=False):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    risk_path = PROCESSED_DIR / f"risk_scenarios_tau{int(TAU * 100)}_{IMPACT_PROFILE}.csv"
    rho_df = pd.read_csv(risk_path)
    builder = QUBOBuilder(rho_df)

    exhaustive = ExhaustiveSolver()
    ortools = OrtoolsSolver()
    greedy = GreedySolver()
    sa_solver = SASolver()
    qaoa_solver = QAOASolver(shots=QAOA_SHOTS, maxiter=QAOA_MAXITER, p=1)

    output = {
        "meta": {
            "tau": TAU,
            "impact_profile": IMPACT_PROFILE,
            "objective_weights": list(OBJ_WEIGHTS_MAIN),
            "penalty": PENALTY,
            "objective": "quantised unpenalised QUBO (6 decimals), x^T Q0 x",
            "qaoa_p": 1,
            "qaoa_shots": QAOA_SHOTS,
            "qaoa_maxiter": QAOA_MAXITER,
            "qaoa_seeds": list(QAOA_SEEDS),
            "sa_seeds": list(SA_SEEDS),
            "near_optimal_tolerance": NEAR_OPT_TOL,
            "environment": collect_environment(),
        },
        "instances": {},
    }

    for n in BENCHMARK_SIZES:
        K = K_MAIN[n]
        key = f"n{n}_K{K}"
        print(f"\n=== n={n}, K={K} ===")

        Q0 = builder.build_unpenalised_qubo(n, K)
        Q = builder.build_qubo(n, K)

        # --- exact references -------------------------------------------------
        t0 = time.time()
        exact = exhaustive.solve(Q0, n, K)
        t_exact = time.time() - t0
        exact_F0 = quantised_F0(exact["x"], Q0)

        t0 = time.time()
        cp = ortools.solve(Q0, n, K)
        t_ortools = time.time() - t0
        if abs(cp["energy"] - exact_F0) > 1e-9:
            raise RuntimeError(
                f"exact references disagree at n={n}: "
                f"exhaustive={exact_F0}, or-tools={cp['energy']}"
            )

        m_exact = builder.portfolio_metrics(exact["x"], n, K)
        print(f"EXACT   F0={exact_F0:+.6f} TCI={m_exact['TCI']:.6f} "
              f"x={list(map(int, exact['x']))}")

        record = {
            "n": n,
            "K": K,
            "qubo_unpenalised": Q0.tolist(),
            "exact": {
                "x": list(map(int, exact["x"])),
                "F0": exact_F0,
                "metrics": m_exact,
                "feasible_count": int(exact["feas_count"]),
                "time": t_exact,
            },
            "ortools": {
                "x": list(map(int, cp["x"])),
                "F0": cp["energy"],
                "status": cp["status"],
                "proven_optimal": cp["proven_optimal"],
                "time": t_ortools,
            },
        }

        # --- greedy -----------------------------------------------------------
        t0 = time.time()
        res_g = greedy.solve(Q0, n, K)
        t_g = time.time() - t0
        F0_g = quantised_F0(res_g["x"], Q0)
        m_g = builder.portfolio_metrics(res_g["x"], n, K)
        print(f"GREEDY  F0={F0_g:+.6f} gap={gap(F0_g, exact_F0):+.6f}")
        record["greedy"] = {
            "x": list(map(int, res_g["x"])),
            "F0": F0_g,
            "gap": gap(F0_g, exact_F0),
            "metrics": m_g,
            "time": t_g,
        }

        # --- simulated annealing ---------------------------------------------
        sa_runs = []
        t0 = time.time()
        for seed in SA_SEEDS:
            res_s = sa_solver.solve(Q0, n, K, seed=seed)
            F0_s = quantised_F0(res_s["x"], Q0)
            m_s = builder.portfolio_metrics(res_s["x"], n, K)
            sa_runs.append({
                "seed": int(seed),
                "x": list(map(int, res_s["x"])),
                "F0": F0_s,
                "gap": gap(F0_s, exact_F0),
                "metrics": m_s,
            })
        t_sa = time.time() - t0
        sa_gaps = [run["gap"] for run in sa_runs]
        print(f"SA      {summarise(sa_gaps)}")
        record["sa"] = {
            "runs": sa_runs,
            "summary": summarise(sa_gaps),
            "time": t_sa,
        }

        # --- QAOA -------------------------------------------------------------
        qaoa_runs = []
        t0 = time.time()
        for seed in QAOA_SEEDS:
            res_q = qaoa_solver.solve(
                Q, Q0, n, K,
                seed=int(seed),
                reference_F0=exact_F0,
            )
            if not res_q["feasible_run"]:
                qaoa_runs.append({"seed": int(seed), "feasible_run": False})
                print(f"QAOA seed {seed}: no feasible sample")
                continue
            m_q = builder.portfolio_metrics(res_q["x"], n, K)
            qaoa_runs.append({
                "seed": int(seed),
                "feasible_run": True,
                "x": res_q["x"],
                "F0": res_q["F0"],
                "gap": res_q["gap"],
                "metrics": m_q,
                "modal_x": res_q["modal_x"],
                "modal_F0": res_q["modal_F0"],
                "modal_gap": res_q["modal_gap"],
                "modal_probability": res_q["modal_probability"],
                "mass_feasible": res_q["mass_feasible"],
                "mass_optimal": res_q["mass_optimal"],
                "mass_near_optimal": res_q["mass_near_optimal"],
                "params": res_q["params"],
                "objective": res_q["objective"],
                "n_evaluations": res_q["n_evaluations"],
                "circuit_depth": res_q["circuit_depth"],
                "circuit_ops": res_q["circuit_ops"],
                "counts_top": res_q["counts_top"],
                "time_optimisation": res_q["time_optimisation"],
                "time_sampling": res_q["time_sampling"],
            })
        t_q = time.time() - t0

        feasible_runs = [run for run in qaoa_runs if run["feasible_run"]]
        qaoa_summary = summarise([run["gap"] for run in feasible_runs])
        qaoa_summary["feasible_runs"] = len(feasible_runs)
        qaoa_summary["total_runs"] = len(qaoa_runs)
        qaoa_summary["optimum_hit_rate"] = (
            sum(1 for run in feasible_runs if abs(run["gap"]) <= 1e-9)
            / len(feasible_runs) if feasible_runs else 0.0
        )
        qaoa_summary["near_optimal_hit_rate"] = (
            sum(1 for run in feasible_runs if run["gap"] <= NEAR_OPT_TOL)
            / len(feasible_runs) if feasible_runs else 0.0
        )
        qaoa_summary["median_mass_optimal"] = (
            float(np.median([run["mass_optimal"] for run in feasible_runs]))
            if feasible_runs else 0.0
        )
        qaoa_summary["median_mass_feasible"] = (
            float(np.median([run["mass_feasible"] for run in feasible_runs]))
            if feasible_runs else 0.0
        )
        print(f"QAOA    feasible={len(feasible_runs)}/{len(qaoa_runs)} "
              f"median_gap={qaoa_summary.get('median_gap', float('nan')):+.6f} "
              f"hit_rate={qaoa_summary['optimum_hit_rate']:.2f}")

        record["qaoa"] = {
            "runs": qaoa_runs,
            "summary": qaoa_summary,
            "time": t_q,
        }

        output["instances"][key] = record

        # Persist after every instance so that an interrupted run keeps the
        # instances already finished.
        out_path = RESULTS_DIR / "experiment_results.json"
        out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
        print(f"  written {out_path}")

    print("\nDone. Results saved to results/experiment_results.json")

    if plots:
        generator = Path(__file__).resolve().parent / "make_results_plots.py"
        print("\nGenerating figures from the frozen results (no solvers are rerun)...")
        subprocess.run(
            [sys.executable, str(generator), "--primary", str(out_path)],
            check=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--plots",
        action="store_true",
        help="call make_results_plots.py at the end (figures only; no solver is rerun)",
    )
    main(plots=parser.parse_args().plots)
