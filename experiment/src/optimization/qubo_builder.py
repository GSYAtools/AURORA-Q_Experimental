import numpy as np
from .controls import CONTROL_ORDER, CONTROLS, K_MAIN, K_LOW, K_HIGH
from .mapping import get_normalized_m
from ..utils.config import PENALTY, OBJ_WEIGHTS_MAIN, OBJ_WEIGHTS_SENS1, OBJ_WEIGHTS_SENS2
from ..utils.mappings import RISK_SCENARIOS


class QUBOBuilder:
    def __init__(self, rho_df, impact_profile='neutral'):
        # Align risk weights with the frozen scenario order instead of relying
        # on the accidental row order of the CSV.
        scenario_ids = [scenario["id"] for scenario in RISK_SCENARIOS]
        rho = rho_df.set_index("risk_id")["rho"]
        missing = [rid for rid in scenario_ids if rid not in rho.index]
        if missing:
            raise ValueError(f"Missing risk identifiers in rho: {missing}")
        self.rho = rho.reindex(scenario_ids).to_numpy(dtype=float)
        if self.rho.shape != (len(scenario_ids),) or np.isnan(self.rho).any():
            raise ValueError("rho must contain one finite value per RISK_SCENARIOS entry")

        # Coverage benefit b_j for all 16 controls. get_normalized_m returns
        # columns in CONTROL_ORDER, so b and d share the same index as c_burden.
        M16 = get_normalized_m(n_controls=16)
        self.b = M16.T @ self.rho  # shape (16,)
        # build overlap d_jk
        self.d = np.zeros((16, 16))
        for j in range(16):
            for k in range(16):
                if j == k:
                    self.d[j,k] = 1.0
                    continue
                num = np.sum(self.rho * np.minimum(M16[:,j], M16[:,k]))
                den = np.sum(self.rho * np.maximum(M16[:,j], M16[:,k]))
                if den == 0:
                    self.d[j,k] = 0.0
                else:
                    self.d[j,k] = num / den
        # burden
        burden_map = {c['id']: c['burden'] for c in CONTROLS}
        self.c_burden = np.array([burden_map[cid] / 4.0 for cid in CONTROL_ORDER])
    
    def build_unpenalised_qubo(self, n, K, weights=OBJ_WEIGHTS_MAIN, precision=6):
        """Return the six-decimal unpenalised QUBO matrix Q0.

        Section 6.9 of the manuscript requires solver ranking, exact-optimum
        detection and the relative gap to be computed from the quantised
        unpenalised coefficients, so this matrix is the single reference for
        those quantities.

        The matrix is symmetric and the energy is read as x^T Q0 x, which counts
        every off-diagonal entry twice. Therefore each pair coefficient is
        halved with respect to the single-count form so that, for feasible
        portfolios,
            x^T Q0 x = -w1 B(x) + w2 D(x) + w3 C(x) = F0(x),
        with D(x) and C(x) as defined in Eqs. (portfolio-components) of the
        manuscript.
        """
        b_n = self.b[:n]
        c_n = self.c_burden[:n]
        d_n = self.d[:n, :n]
        Q = np.zeros((n, n), dtype=float)
        # Linear terms: coverage benefit (rewarded) and mean burden (penalised).
        w1, w2, w3 = weights
        for j in range(n):
            Q[j, j] += -w1 * b_n[j] + (w3 / K) * c_n[j]
        # Quadratic terms: mean pairwise overlap, D(x) = 2/(K(K-1)) * sum_{j<k}.
        # Symmetric storage doubles each pair, so the entry is w2/(K(K-1)).
        if K >= 2:
            pair_coeff = w2 / (K * (K - 1))
            for j in range(n):
                for k in range(j + 1, n):
                    Q[j, k] += pair_coeff * d_n[j, k]
                    Q[k, j] += pair_coeff * d_n[j, k]
        return np.round(Q, precision)

    def build_qubo(self, n, K, weights=OBJ_WEIGHTS_MAIN, precision=6):
        """Return the penalised QUBO matrix actually minimised by the solvers.

        Implements F_Q(x) = F_0(x) + P (sum_j x_j - K)^2. In symmetric x^T Q x
        form, the expanded penalty is P (1 - 2K) on the diagonal and P on every
        off-diagonal entry; the additive constant P K^2 is dropped because it
        does not change the argmin.
        """
        Q = self.build_unpenalised_qubo(n, K, weights=weights, precision=precision)
        for j in range(n):
            Q[j, j] += PENALTY * (1.0 - 2.0 * K)
        for j in range(n):
            for k in range(j + 1, n):
                Q[j, k] += PENALTY
                Q[k, j] += PENALTY
        return np.round(Q, precision)

    @staticmethod
    def qubo_value(x, Q):
        """Evaluate x^T Q x for a binary vector."""
        x = np.asarray(x, dtype=float)
        return float(x @ Q @ x)

    @staticmethod
    def penalty_energy(x, K, penalty=PENALTY):
        """Value of the cardinality penalty P (sum x - K)^2."""
        x = np.asarray(x, dtype=float)
        return float(penalty * (x.sum() - K) ** 2)
    
    def portfolio_metrics(self, x, n, K, weights=OBJ_WEIGHTS_MAIN):
        b_n = self.b[:n]
        c_n = self.c_burden[:n]
        d_n = self.d[:n, :n]
        x = np.array(x).astype(int)
        B = float(np.sum(b_n * x))
        Dsum = 0.0
        pairs = 0
        for j in range(n):
            if x[j] == 0:
                continue
            for kk in range(j+1, n):
                if x[kk] == 0:
                    continue
                Dsum += d_n[j, kk]
                pairs += 1
        if pairs == 0:
            D = 0.0
        else:
            D = Dsum / pairs
        C = float(np.sum(c_n * x) / K) if K > 0 else float(np.sum(c_n * x))
        w1, w2, w3 = weights
        F0 = -w1 * B + w2 * D + w3 * C
        TCI = B
        TGI = 1.0 - TCI
        return {'B': B, 'D': D, 'C': C, 'F0': F0, 'TCI': TCI, 'TGI': TGI, 'burden_mean': C}
