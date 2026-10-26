"""QAOA solver based on Qiskit's `QAOAAnsatz`.

This is the implementation described in Sections 6.8 and 6.13 of the
manuscript: the QUBO is converted into a diagonal Ising cost Hamiltonian, the
circuit is built with the QAOA ansatz from the Qiskit circuit library, the
expectation value is minimised with COBYLA on the noiseless statevector, and the
optimised circuit is finally sampled with Qiskit Aer.

Implementation notes
--------------------
* The binary-to-spin transformation uses x_i = (1 - Z_i) / 2 and keeps the
  identity term, so that <x|H|x> = x^T Q x for every basis state.
* The ansatz is built with ``flatten=True``. The default lazy representation
  keeps a single opaque ``QAOA`` instruction; Statevector and Aer then try to
  expand it through exact matrix exponentiation, which is intractable beyond a
  few qubits (it hangs already at n = 16).
* Because H is diagonal in the computational basis, the expectation value is
  obtained as the dot product between the statevector probabilities and the
  precomputed vector of penalised energies. This is exact and makes the n = 16
  benchmark run in seconds instead of hours.
"""

import time

import numpy as np
from qiskit.circuit.library import QAOAAnsatz
from qiskit.quantum_info import SparsePauliOp, Statevector
from qiskit_aer import AerSimulator
from scipy.optimize import minimize


def qubo_to_ising(Q):
    """Return the diagonal Ising Hamiltonian whose expectation is x^T Q x.

    Qiskit writes Pauli labels as q_{n-1}...q_0, so qubit i occupies position
    n-1-i of the label string and bit i of the basis-state index.
    """
    Q = np.asarray(Q, dtype=float)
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
    for (i, j), coeff in zz_coeff.items():
        label = ["I"] * n
        label[n - 1 - i] = "Z"
        label[n - 1 - j] = "Z"
        paulis.append("".join(label))
        coeffs.append(float(coeff))
    return SparsePauliOp(paulis, coeffs)


def penalised_energies(Q):
    """Vector with the penalised energy x^T Q x of all 2^n basis states."""
    n = Q.shape[0]
    idx = np.arange(2 ** n, dtype=np.int64)
    bits = ((idx[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
    return np.einsum("si,ij,sj->s", bits, Q, bits)


def bitstring_to_x(bitstring, n):
    """Qiskit prints q_{n-1}...q_0, so qubit i is at position n-1-i."""
    return np.array([int(bitstring[n - 1 - i]) for i in range(n)], dtype=int)


class QAOASolver:
    """p-level QAOA with statevector optimisation and Aer sampling."""

    def __init__(self, shots=1024, maxiter=100, tol=1e-3, p=1):
        self.shots = shots
        self.maxiter = maxiter
        self.tol = tol
        self.p = p
        self.backend = AerSimulator()

    def build_circuit(self, hamiltonian):
        """Flat, parameterised QAOA circuit with parameters [beta, gamma]."""
        ansatz = QAOAAnsatz(cost_operator=hamiltonian, reps=self.p, flatten=True)
        return ansatz.decompose()

    def solve(self, Q, Q0, n, K, seed, reference_F0=None, optimal_tolerance=1e-9):
        """Run one independent QAOA initialisation.

        Parameters
        ----------
        Q : (n, n) array
            Penalised QUBO actually minimised by the quantum circuit.
        Q0 : (n, n) array
            Six-decimal unpenalised QUBO used for ranking and gap evaluation.
        n, K : int
            Benchmark size and implementation capacity.
        seed : int
            Seed for the initial angles and for the Aer sampling.
        reference_F0 : float, optional
            Optimal unpenalised objective F0 of the instance, used to compute
            the gap and the probability masses.
        optimal_tolerance : float
            Absolute tolerance used to decide whether a sampled portfolio is
            optimal (the protocol treats exact ties as optimal).

        Returns
        -------
        dict with the sampled portfolio, its metrics, the probability masses and
        the optimisation metadata required by Section 6.12.
        """
        start = time.time()
        hamiltonian = qubo_to_ising(Q)
        circuit = self.build_circuit(hamiltonian)
        energies = penalised_energies(Q)

        rng = np.random.default_rng(seed)
        initial = np.concatenate([
            rng.uniform(0.0, np.pi, size=self.p),
            rng.uniform(0.0, 2.0 * np.pi, size=self.p),
        ])

        evaluations = 0

        def objective(params):
            nonlocal evaluations
            evaluations += 1
            state = Statevector(circuit.assign_parameters(params))
            return float(energies @ state.probabilities())

        options = {"maxiter": self.maxiter, "tol": self.tol}
        result = minimize(objective, initial, method="COBYLA", options=options)
        t_opt = time.time() - start

        optimised = circuit.assign_parameters(result.x)
        measured = optimised.copy()
        measured.measure_all()
        t0 = time.time()
        counts = self.backend.run(
            measured, shots=self.shots, seed_simulator=seed
        ).result().get_counts()
        t_sample = time.time() - t0

        feasible = []
        for bitstring, count in counts.items():
            x = bitstring_to_x(bitstring, n)
            if x.sum() != K:
                continue
            feasible.append((x, count))

        record = {
            "seed": seed,
            "p": self.p,
            "params": [float(v) for v in result.x],
            "objective": float(result.fun),
            "n_evaluations": evaluations,
            "circuit_depth": circuit.depth(),
            "circuit_ops": {k: int(v) for k, v in circuit.count_ops().items()},
            "shots": self.shots,
            "time_optimisation": t_opt,
            "time_sampling": t_sample,
            "time_total": time.time() - start,
            "counts_top": dict(sorted(counts.items(), key=lambda kv: -kv[1])[:32]),
        }

        if not feasible:
            record.update({"feasible_run": False, "x": None, "F0": None, "gap": None})
            return record

        # Energies are evaluated on the six-decimal unpenalised QUBO, which is
        # the objective used for ranking (Section 6.9).
        if reference_F0 is None:
            raise ValueError("reference_F0 is required to report the gap")

        def unpenalised_value(x):
            # Ranking uses the six-decimal unpenalised QUBO (Section 6.9).
            return float(x @ Q0 @ x)

        scored = [(unpenalised_value(x), count, x) for x, count in feasible]
        scored.sort(key=lambda item: (item[0], -item[1], item[2].tolist()))
        best_value, _, best_x = scored[0]

        modal_value, modal_count, modal_x = max(
            scored, key=lambda item: (item[1], -item[0], [-v for v in item[2]])
        )

        def gap_of(value):
            return (value - reference_F0) / (abs(reference_F0) + 1e-12)

        mass_feasible = sum(count for _, count in feasible) / self.shots
        mass_optimal = sum(
            count for value, count, _ in scored if abs(value - reference_F0) <= optimal_tolerance
        ) / self.shots
        mass_near = sum(
            count for value, count, _ in scored if gap_of(value) <= 0.01
        ) / self.shots

        record.update({
            "feasible_run": True,
            "x": best_x.tolist(),
            "F0": best_value,
            "gap": gap_of(best_value),
            "modal_x": modal_x.tolist(),
            "modal_F0": modal_value,
            "modal_gap": gap_of(modal_value),
            "modal_probability": modal_count / self.shots,
            "mass_feasible": mass_feasible,
            "mass_optimal": mass_optimal,
            "mass_near_optimal": mass_near,
        })
        return record
