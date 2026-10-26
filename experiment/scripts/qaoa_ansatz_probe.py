"""QAOA implementation probe.

Purpose: decide, with evidence, whether the QAOA circuit described in the
manuscript (Qiskit `QAOAAnsatz` over an explicit QUBO-to-Hamiltonian mapping)
reproduces the QUBO objective on the frozen software environment, and how it
compares with the temporary manual Rx/Rz/RZZ circuit used in the first run.

Checks performed:
  1. The QUBO-to-Ising mapping satisfies <x|H|x> = x^T Q x for every basis state.
  2. `QAOAAnsatz` + Statevector gives the same expectation as brute-force
     enumeration of the 2^n energies.
  3. Aer can sample the optimised circuit.
  4. The manual circuit used in the first run is compared against the same QUBO
     objective at identical angles, to quantify the previous implementation.
  5. The penalised QUBO minimum coincides with the constrained optimum.
  6. End-to-end optimisation on n=8 (three primary seeds) and the cost of one
     expectation at n=16, to size the full re-run.

Run with:  ~/.venvs/aurora-q/bin/python scripts/qaoa_ansatz_probe.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from qiskit import QuantumCircuit
from qiskit.circuit.library import QAOAAnsatz
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit_aer import AerSimulator
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.optimization.controls import K_MAIN
from src.optimization.qubo_builder import QUBOBuilder
from src.solvers.exhaustive import ExhaustiveSolver
from src.utils.config import PENALTY, PROCESSED_DIR, RESULTS_DIR


# ---------------------------------------------------------------------------
# QUBO helpers
# ---------------------------------------------------------------------------

def qubo_to_ising(Q):
    """Map Q (x^T Q x, x in {0,1}) to a diagonal Ising Hamiltonian.

    Uses x_i = (1 - Z_i) / 2. The identity term is kept so that expectation
    values can be compared directly with x^T Q x.

    Qiskit writes Pauli labels as q_{n-1}...q_0, so qubit i occupies position
    n-1-i of the label string and bit i of the basis-state index.
    """
    n = Q.shape[0]
    const = 0.0
    z_coeff = np.zeros(n)
    zz_coeff = {}
    for i in range(n):
        const += Q[i, i] / 2.0
        z_coeff[i] -= Q[i, i] / 2.0
    for i in range(n):
        for j in range(i + 1, n):
            if Q[i, j] == 0.0:
                continue
            # Q is symmetric and the energy is x^T Q x, so the pair (i, j)
            # contributes 2 Q_ij x_i x_j.
            pair = 2.0 * Q[i, j]
            const += pair / 4.0
            z_coeff[i] -= pair / 4.0
            z_coeff[j] -= pair / 4.0
            zz_coeff[(i, j)] = pair / 4.0

    paulis = ["I" * n]
    coeffs = [const]
    for i in range(n):
        if abs(z_coeff[i]) > 1e-15:
            label = ["I"] * n
            label[n - 1 - i] = "Z"
            paulis.append("".join(label))
            coeffs.append(float(z_coeff[i]))
    for (i, j), c in zz_coeff.items():
        label = ["I"] * n
        label[n - 1 - i] = "Z"
        label[n - 1 - j] = "Z"
        paulis.append("".join(label))
        coeffs.append(float(c))
    return SparsePauliOp(paulis, coeffs)


def basis_bits(n):
    """Matrix of shape (2^n, n) whose row s holds the bits of s (bit i = qubit i)."""
    idx = np.arange(2 ** n, dtype=np.int64)
    return ((idx[:, None] >> np.arange(n)[None, :]) & 1).astype(np.float64)


def brute_force_energies(Q):
    """Return the vector of x^T Q x for all 2^n basis states."""
    bits = basis_bits(Q.shape[0])
    return np.einsum("si,ij,sj->s", bits, Q, bits)


def bitstring_to_x(bitstring, n):
    """Qiskit prints q_{n-1}...q_0, so qubit i is at position n-1-i."""
    return np.array([int(bitstring[n - 1 - i]) for i in range(n)], dtype=int)


def build_ansatz(H):
    """Flat p=1 QAOA circuit.

    `flatten=True` is essential: the default (lazy) representation keeps a
    single opaque `QAOA` instruction that Statevector/Aer try to expand via exact
    matrix exponentiation, which is intractable beyond a few qubits.
    """
    ansatz = QAOAAnsatz(cost_operator=H, reps=1, flatten=True)
    return ansatz.decompose()


# ---------------------------------------------------------------------------
# Manual circuit used in the first run (kept only for comparison)
# ---------------------------------------------------------------------------

def manual_circuit(Q, gammas, betas):
    n = Q.shape[0]
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for layer in range(len(gammas)):
        for i in range(n):
            if abs(Q[i, i]) > 1e-18:
                qc.rz(2.0 * gammas[layer] * Q[i, i], i)
        for i in range(n):
            for j in range(i + 1, n):
                if abs(Q[i, j]) > 1e-18:
                    qc.rzz(2.0 * gammas[layer] * Q[i, j], i, j)
        for i in range(n):
            qc.rx(2.0 * betas[layer], i)
    return qc


# ---------------------------------------------------------------------------
# Probes
# ---------------------------------------------------------------------------

def probe_objective_consistency(builder, n, K, label, samples=200):
    """Check that x^T Q0 x reproduces the manuscript objective F0(x).

    The comparison is at full metric precision, so a small difference is
    expected from six-decimal quantisation.
    """
    Q0 = builder.build_unpenalised_qubo(n, K)
    Q = builder.build_qubo(n, K)
    rng = np.random.default_rng(12345)
    worst_q0 = 0.0
    worst_pen = 0.0
    for _ in range(samples):
        x = np.zeros(n, dtype=int)
        x[rng.choice(n, size=K, replace=False)] = 1
        F0 = builder.portfolio_metrics(x, n, K)["F0"]
        q0 = QUBOBuilder.qubo_value(x, Q0)
        pen = QUBOBuilder.qubo_value(x, Q)
        worst_q0 = max(worst_q0, abs(q0 - F0))
        worst_pen = max(worst_pen, abs(pen - (F0 - PENALTY * K * K)))
    print(f"[{label}] |x^T Q0 x - F0| max={worst_q0:.2e} over {samples} feasible "
          f"portfolios; |x^T Q x - (F0 - P K^2)| max={worst_pen:.2e}")
    return {"max_abs_q0_minus_F0": worst_q0, "max_abs_penalised_minus_F0": worst_pen}


def probe_mapping(Q, label):
    n = Q.shape[0]
    H = qubo_to_ising(Q)
    energies = brute_force_energies(Q)
    diag = H.to_matrix(sparse=True).diagonal().real
    max_err = float(np.max(np.abs(diag - energies)))
    print(f"[{label}] H: qubits={H.num_qubits} terms={len(H)} "
          f"max|x^TQx - <x|H|x>| = {max_err:.3e}")
    return H, energies, max_err


def probe_ansatz(H, energies, label):
    ansatz = build_ansatz(H)
    beta, gamma = 0.37, 1.21
    sv = Statevector(ansatz.assign_parameters([beta, gamma]))
    probs = sv.probabilities()
    exp_sv = float(sv.expectation_value(H).real)
    exp_bf = float(energies @ probs)
    print(f"[{label}] ansatz ops={dict(ansatz.count_ops())} depth={ansatz.depth()}")
    print(f"[{label}] <H> statevector={exp_sv:.10f} brute-force={exp_bf:.10f} "
          f"diff={abs(exp_sv - exp_bf):.3e}")
    return ansatz, exp_sv, exp_bf


def probe_manual_vs_qubo(Q, energies, label):
    """Show that the manual circuit phases do not implement the QUBO phase."""
    gamma, beta = 0.37, 1.21
    probs_manual = Statevector.from_instruction(manual_circuit(Q, [gamma], [beta])).probabilities()
    exp_manual_on_qubo = float(energies @ probs_manual)

    # The manual circuit applies exp(-i gamma (sum Q_ii Z_i + sum Q_ij Z_i Z_j)),
    # i.e. the phase depends on z_i = 1 - 2 x_i instead of on x_i.
    n = Q.shape[0]
    z = 1.0 - 2.0 * basis_bits(n)
    z_energy = z @ np.diag(Q) + np.einsum("si,ij,sj->s", z, np.triu(Q, 1), z)
    exp_manual_on_z = float(z_energy @ probs_manual)

    ansatz = build_ansatz(qubo_to_ising(Q))
    probs_ansatz = Statevector(ansatz.assign_parameters([beta, gamma])).probabilities()
    exp_correct = float(energies @ probs_ansatz)

    print(f"[{label}] identical angles (gamma={gamma}, beta={beta}):")
    print(f"    manual circuit, QUBO expectation : {exp_manual_on_qubo:12.6f}")
    print(f"    manual circuit, Z-Hamiltonian    : {exp_manual_on_z:12.6f}")
    print(f"    QAOAAnsatz, QUBO expectation     : {exp_correct:12.6f}")
    return {"manual_on_qubo": exp_manual_on_qubo, "manual_on_z": exp_manual_on_z,
            "ansatz_on_qubo": exp_correct}


def probe_aer(ansatz, label):
    backend = AerSimulator()
    qc = ansatz.assign_parameters([0.37, 1.21])
    qc.measure_all()
    try:
        t0 = time.time()
        counts = backend.run(qc, shots=1024, seed_simulator=7).result().get_counts()
        elapsed = time.time() - t0
        print(f"[{label}] Aer: OK ({len(counts)} unique outcomes, {elapsed:.2f}s)")
        return {"ok": True, "unique": len(counts), "seconds": elapsed}
    except Exception as exc:  # noqa: BLE001 - we want the exact message
        print(f"[{label}] Aer: FAILED -> {exc}")
        return {"ok": False, "error": str(exc)}


def probe_penalty(Q, Q0, n, K, label):
    """Check that the penalised QUBO minimum is attained at a feasible portfolio."""
    pen = brute_force_energies(Q)
    bits = basis_bits(n)
    feasible = bits.sum(axis=1) == K
    best_all = float(pen.min())
    best_feas = float(pen[feasible].min())
    best_feas_q0 = float(brute_force_energies(Q0)[feasible].min())
    expected = best_feas_q0 - PENALTY * K * K
    ok = bool(np.isclose(best_all, best_feas, atol=1e-9)
              and np.isclose(best_feas, expected, atol=1e-9))
    print(f"[{label}] penalised min={best_all:.6f} feasible min={best_feas:.6f} "
          f"Q0 min - P*K^2={expected:.6f} -> {'OK' if ok else 'MISMATCH'}")
    return {"best_penalised": best_all, "best_feasible": best_feas,
            "expected_from_q0": expected, "ok": ok}


def solve_ansatz(Q, Q0, n, K, reference_F0, seed, shots=1024, maxiter=100):
    """Full optimise-and-sample loop with QAOAAnsatz."""
    H = qubo_to_ising(Q)
    ansatz = build_ansatz(H)
    rng = np.random.default_rng(seed)
    x0 = np.array([rng.uniform(0, np.pi), rng.uniform(0, 2 * np.pi)])
    n_evals = 0

    def objective(params):
        nonlocal n_evals
        n_evals += 1
        return float(Statevector(ansatz.assign_parameters(params)).expectation_value(H).real)

    t0 = time.time()
    res = minimize(objective, x0, method="COBYLA",
                   options={"maxiter": maxiter, "tol": 1e-3})
    t_opt = time.time() - t0

    qc = ansatz.assign_parameters(res.x)
    qc.measure_all()
    t0 = time.time()
    counts = AerSimulator().run(qc, shots=shots, seed_simulator=seed).result().get_counts()
    t_sample = time.time() - t0

    feasible = []
    for bitstring, c in counts.items():
        x = bitstring_to_x(bitstring, n)
        if x.sum() != K:
            continue
        feasible.append((QUBOBuilder.qubo_value(x, Q0), c, x))
    feasible.sort(key=lambda t: (t[0], -t[1]))
    best_F0, best_count, best_x = feasible[0]
    gap = (best_F0 - reference_F0) / (abs(reference_F0) + 1e-12)
    tol = 0.01
    mass_feas = sum(c for _, c, _ in feasible) / shots
    mass_opt = sum(c for e, c, _ in feasible
                   if abs(e - reference_F0) <= 1e-9) / shots
    mass_near = sum(c for e, c, _ in feasible
                    if (e - reference_F0) / (abs(reference_F0) + 1e-12) <= tol) / shots

    return {
        "seed": seed, "feasible": True, "F0": best_F0, "gap": gap,
        "x": best_x.tolist(), "n_evals": n_evals, "t_opt": t_opt,
        "t_sample": t_sample, "mass_feasible": mass_feas,
        "mass_optimal": mass_opt, "mass_near_optimal": mass_near,
        "final_objective": float(res.fun), "params": res.x.tolist(),
        "circuit_depth": ansatz.depth(),
    }


def timing_probe(Q, label, repeats=10):
    H = qubo_to_ising(Q)
    ansatz = build_ansatz(H)
    rng = np.random.default_rng(0)
    times = []
    for _ in range(repeats):
        params = [rng.uniform(0, np.pi), rng.uniform(0, 2 * np.pi)]
        t0 = time.time()
        Statevector(ansatz.assign_parameters(params)).expectation_value(H).real
        times.append(time.time() - t0)
    mean = float(np.mean(times))
    print(f"[{label}] one expectation: mean={mean:.3f}s "
          f"-> ~{mean * 100:.0f}s per seed at 100 COBYLA evaluations, "
          f"depth={ansatz.depth()}")
    return {"mean_seconds": mean, "depth": ansatz.depth()}


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rho_df = pd.read_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv")
    builder = QUBOBuilder(rho_df)
    exhaustive = ExhaustiveSolver()
    report = {"checks": {}, "runs": {}}

    print("=" * 78)
    print("CHECKS 1-3: mapping, ansatz expectation, Aer sampling (n=8)")
    print("=" * 78)
    n = 8
    K = K_MAIN[n]
    Q = builder.build_qubo(n, K)
    Q0 = builder.build_unpenalised_qubo(n, K)
    consistency = probe_objective_consistency(builder, n, K, f"n={n}")
    H, energies, max_err = probe_mapping(Q, f"n={n}")
    ansatz, exp_sv, exp_bf = probe_ansatz(H, energies, f"n={n}")
    aer = probe_aer(ansatz, f"n={n}")
    penalty = probe_penalty(Q, Q0, n, K, f"n={n}")
    report["checks"]["n8"] = {
        "objective_consistency": consistency,
        "mapping_max_error": max_err,
        "expectation_statevector": exp_sv,
        "expectation_bruteforce": exp_bf,
        "aer": aer,
        "penalty_consistency": penalty,
    }

    print()
    print("=" * 78)
    print("CHECK 4: manual circuit from the first run vs the QUBO objective")
    print("=" * 78)
    report["checks"]["manual_vs_qubo"] = probe_manual_vs_qubo(Q, energies, f"n={n}")

    print()
    print("=" * 78)
    print("CHECK 5: end-to-end QAOAAnsatz on n=8 (primary seeds)")
    print("=" * 78)
    # Reference objective: quantised unpenalised QUBO over the feasible set.
    q0_energies = brute_force_energies(Q0)
    feasible = basis_bits(n).sum(axis=1) == K
    exact_F0 = float(q0_energies[feasible].min())
    exact = exhaustive.solve(Q0, n, K)
    assert abs(QUBOBuilder.qubo_value(exact["x"], Q0) - exact_F0) < 1e-12
    runs = []
    for seed in (260813, 260814, 260815):
        out = solve_ansatz(Q, Q0, n, K, exact_F0, seed)
        print(f"  seed {seed}: F0={out['F0']:.6f} gap={out['gap']:.6f} "
              f"evals={out['n_evals']} t_opt={out['t_opt']:.1f}s "
              f"mass_opt={out['mass_optimal']:.3f} mass_near={out['mass_near_optimal']:.3f}")
        runs.append(out)
    report["runs"]["n8"] = {"exact_F0_quantised": exact_F0, "runs": runs}

    print()
    print("=" * 78)
    print("CHECK 6: cost per expectation at n=8 and n=16")
    print("=" * 78)
    report["checks"]["timing"] = {
        "n8": timing_probe(Q, "n=8"),
    }
    n16 = 16
    Q16 = builder.build_qubo(n16, K_MAIN[n16])
    report["checks"]["timing"]["n16"] = timing_probe(Q16, "n=16", repeats=5)
    report["checks"]["n16_objective_consistency"] = probe_objective_consistency(
        builder, n16, K_MAIN[n16], "n=16")

    out_path = RESULTS_DIR / "qaoa_probe.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nReport written to {out_path}")


if __name__ == "__main__":
    main()
