"""Reference copy of the manual QAOA circuit used in the first run.

WARNING: this implementation is kept for traceability only and must not be used
to produce reported results. It applies `rz(2*gamma*Q_ii)` and
`rzz(2*gamma*Q_ij)` directly, so the phase depends on the spin variables
z_i = 1 - 2 x_i rather than on the binary variables x_i. The optimised angles
therefore do not minimise x^T Q x. The manuscript implementation is
`qaoa_solver.QAOASolver`, built on Qiskit `QAOAAnsatz` with `flatten=True`.
"""

import numpy as np
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from scipy.optimize import minimize


class QAOASolverManual:
    def __init__(self):
        self.backend = AerSimulator()
    
    def build_circuit(self, Q, p, gammas, betas):
        n = Q.shape[0]
        qc = QuantumCircuit(n)
        # initial state |+>^n
        qc.h(range(n))
        # QAOA layers
        for layer in range(p):
            gamma = gammas[layer]
            beta = betas[layer]
            # cost Hamiltonian
            for i in range(n):
                if abs(Q[i,i]) > 1e-18:
                    qc.rz(2 * gamma * Q[i,i], i)
            for i in range(n):
                for j in range(i+1,n):
                    if abs(Q[i,j]) > 1e-18:
                        qc.rzz(2 * gamma * Q[i,j], i, j)
            # mixer
            for i in range(n):
                qc.rx(2 * beta, i)
        return qc
    
    def compute_expectation_statevector(self, Q, p, params):
        from qiskit.quantum_info import Statevector
        gammas = params[0:p]
        betas = params[p:2*p]
        qc = self.build_circuit(Q, p, gammas, betas)
        sv = Statevector.from_instruction(qc)
        # compute <x|sum Q_ij x_i x_j|x> in computational basis expectation
        exp = 0.0
        probs = sv.probabilities()
        n = Q.shape[0]
        for x in range(2**n):
            # convert x to bits
            bits = [(x >> (n-1-i)) & 1 for i in range(n)] if False else [(x >> i) & 1 for i in range(n)]
            # better order
            bits = [(x >> (n-1-k)) & 1 for k in range(n)]
            # compute energy
            E = 0.0
            xv = np.array(bits)
            E = float(xv.T @ Q @ xv)
            exp += E * probs[x]
        return exp
    
    def solve(self, Q, n, K, builder=None, p=1, seed=260813, shots=1024, maxiter=100):
        rng = np.random.default_rng(seed)
        init_point = []
        for _ in range(p):
            init_point.append(rng.uniform(0, 2*np.pi))
            init_point.append(rng.uniform(0, np.pi))
        init_point = np.array(init_point)
        
        def expectation(params):
            return self.compute_expectation_statevector(Q, p, params)
        
        res = minimize(expectation, init_point, method='COBYLA', options={'maxiter': maxiter, 'tol': 1e-3})
        opt_params = res.x
        gammas = opt_params[0:p]
        betas = opt_params[p:2*p]
        qc = self.build_circuit(Q, p, gammas, betas)
        qc.measure_all()
        job = self.backend.run(qc, shots=shots)
        counts = job.result().get_counts()
        best_F = float('inf')
        best_x = None
        for bitstring, c in counts.items():
            # try to parse - Qiskit measure_all gives little endian or big endian? check
            # usually cbit order; easier to try both
            bs = bitstring
            # try as-is reversed
            x = np.array([int(b) for b in bs[::-1][:n]]) if len(bs) >= n else None
            if x is None or len(x) != n:
                continue
            if x.sum() != K:
                continue
            if builder is not None:
                m = builder.portfolio_metrics(x, n, K)
                F0 = m['F0']
            else:
                F0 = float(x.T @ Q @ x)
            if F0 < best_F - 1e-12:
                best_F = F0
                best_x = x.copy()
        return {'x': best_x, 'F0': best_F, 'counts': counts}
