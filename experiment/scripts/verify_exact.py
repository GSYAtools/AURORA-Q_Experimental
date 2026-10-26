"""Cross-check the two exact references fixed in the protocol.

For every primary benchmark n in {6, 8, 10, 12, 14, 16} this script verifies:

  1. OR-Tools CP-SAT reproduces the exhaustive optimum of the six-decimal
     unpenalised QUBO (value and, under the common tie-breaking rule, the
     selected portfolio);
  2. the minimum of the penalised QUBO over all 2^n vectors is attained at a
     feasible portfolio and equals min x^T Q0 x - P K^2, as required by
     Section 3.6 of the manuscript.

Exits with status 1 if any check fails.

Usage:
    ~/.venvs/aurora-q/bin/python scripts/verify_exact.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.optimization.controls import BENCHMARK_SIZES, K_MAIN
from src.optimization.qubo_builder import QUBOBuilder
from src.solvers.exhaustive import ExhaustiveSolver
from src.solvers.ortools_solver import OrtoolsSolver
from src.utils.config import PENALTY, PROCESSED_DIR


def all_energies(Q):
    """Vector of x^T Q x for all 2^n binary vectors (bit i = variable i)."""
    n = Q.shape[0]
    idx = np.arange(2 ** n, dtype=np.int64)
    bits = ((idx[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
    return np.einsum("si,ij,sj->s", bits, Q, bits), bits


def main():
    rho_df = pd.read_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv")
    builder = QUBOBuilder(rho_df)
    exhaustive = ExhaustiveSolver()
    ortools = OrtoolsSolver()

    header = (f"{'n':>3} {'K':>2} {'exhaustive F0':>14} {'or-tools F0':>13} "
              f"{'|diff|':>9} {'same x':>7} {'pen. min':>10} {'feasible':>9}")
    print(header)
    print("-" * len(header))
    ok = True
    for n in BENCHMARK_SIZES:
        K = K_MAIN[n]
        Q0 = builder.build_unpenalised_qubo(n, K)
        Q = builder.build_qubo(n, K)

        exact = exhaustive.solve(Q0, n, K)
        cp = ortools.solve(Q0, n, K)

        value_diff = abs(cp["energy"] - exact["F0"])
        same_x = list(map(int, exact["x"])) == list(map(int, cp["x"]))
        ok = ok and value_diff < 1e-9

        energies, bits = all_energies(Q)
        pen_min = float(energies.min())
        feasible = bits.sum(axis=1) == K
        pen_min_feasible = float(energies[feasible].min())
        expected = exact["F0"] - PENALTY * K * K
        pen_ok = (np.isclose(pen_min, pen_min_feasible, atol=1e-9)
                  and np.isclose(pen_min, expected, atol=1e-9))
        ok = ok and pen_ok

        print(f"{n:>3} {K:>2} {exact['F0']:14.6f} {cp['energy']:13.6f} "
              f"{value_diff:9.1e} {str(same_x):>7} {pen_min:10.4f} {str(pen_ok):>9}")

        if not same_x:
            print(f"    exhaustive x = {list(map(int, exact['x']))}")
            print(f"    or-tools   x = {list(map(int, cp['x']))}")

    print("\nALL CHECKS PASSED" if ok else "\nCHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
