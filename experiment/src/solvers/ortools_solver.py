"""Exact reference solver based on Google OR-Tools CP-SAT.

The manuscript (Section 6.6) specifies a second exact reference in addition to
exhaustive enumeration:

  * quadratic terms are linearised with auxiliary product variables,
  * the cardinality condition sum_j x_j = K is imposed explicitly,
  * the six-decimal QUBO coefficients are multiplied by 10^6 so that CP-SAT
    receives an integer objective,
  * the optimum must agree with exhaustive enumeration before any approximate
    result is interpreted.

Because the QUBO matrix is symmetric and the objective is read as x^T Q x, each
pair (i, j) with i < j contributes 2 Q_ij x_i x_j; the auxiliary variable z_ij
therefore carries the coefficient 2 Q_ij.
"""

import time

import numpy as np
from ortools.sat.python import cp_model

SCALE = 1_000_000


class OrtoolsSolver:
    """CP-SAT model of the cardinality-constrained QUBO."""

    def __init__(self, time_limit=60.0, workers=1, seed=0):
        self.time_limit = time_limit
        self.workers = workers
        self.seed = seed

    def solve(self, Q, n, K):
        Q = np.asarray(Q, dtype=float)
        model = cp_model.CpModel()
        x = [model.NewBoolVar(f"x{j}") for j in range(n)]
        model.Add(sum(x) == K)

        objective_terms = []
        for i in range(n):
            coeff = int(round(Q[i, i] * SCALE))
            if coeff != 0:
                objective_terms.append(coeff * x[i])
        for i in range(n):
            for j in range(i + 1, n):
                coeff = int(round(2.0 * Q[i, j] * SCALE))
                if coeff == 0:
                    continue
                z = model.NewBoolVar(f"z{i}_{j}")
                model.Add(z <= x[i])
                model.Add(z <= x[j])
                model.Add(z >= x[i] + x[j] - 1)
                objective_terms.append(coeff * z)

        model.Minimize(sum(objective_terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit
        solver.parameters.num_search_workers = self.workers
        solver.parameters.random_seed = self.seed
        start = time.time()
        status = solver.Solve(model)
        elapsed = time.time() - start

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {"x": None, "energy": None, "status": solver.StatusName(status),
                    "time": elapsed, "proven_optimal": False}

        best_value = int(round(solver.ObjectiveValue()))

        # Deterministic tie-breaking: among all optimal portfolios, keep the
        # lexicographically smallest bit vector (x_0 most significant), which is
        # the same rule used by exhaustive enumeration.
        model.Add(sum(objective_terms) == best_value)
        weights = [1 << (n - 1 - j) for j in range(n)]
        model.Minimize(sum(weights[j] * x[j] for j in range(n)))
        solver2 = cp_model.CpSolver()
        solver2.parameters.max_time_in_seconds = self.time_limit
        solver2.parameters.num_search_workers = self.workers
        solver2.parameters.random_seed = self.seed
        status2 = solver2.Solve(model)

        if status2 in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            x_best = np.array([int(solver2.Value(x[j])) for j in range(n)], dtype=int)
        else:  # pragma: no cover - the tie-break model is always feasible
            x_best = np.array([int(solver.Value(x[j])) for j in range(n)], dtype=int)

        return {
            "x": x_best,
            "energy": best_value / SCALE,
            "status": solver.StatusName(status),
            "proven_optimal": status == cp_model.OPTIMAL,
            "time": elapsed,
        }
