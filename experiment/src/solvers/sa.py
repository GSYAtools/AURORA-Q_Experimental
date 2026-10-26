import numpy as np


class SASolver:
    def solve(self, Q, n, K, builder=None, seed=12345, T0=1.0, Tmin=1e-3, levels=200):
        rng = np.random.default_rng(seed)
        # init random feasible
        x = np.zeros(n, dtype=int)
        init_idx = rng.choice(n, size=K, replace=False)
        x[init_idx] = 1
        if builder is not None:
            best_F = builder.portfolio_metrics(x, n, K)['F0']
        else:
            best_F = float(x.T @ Q @ x)
        best_x = x.copy()
        # temperature schedule
        for l in range(levels):
            T = T0 * (Tmin / T0) ** (l / (levels - 1)) if levels > 1 else Tmin
            proposals = 10 * n
            for _ in range(proposals):
                # swap: pick one selected, one unselected
                sel = np.where(x == 1)[0]
                unsel = np.where(x == 0)[0]
                if len(sel) == 0 or len(unsel) == 0:
                    continue
                i = rng.choice(sel)
                j = rng.choice(unsel)
                x_new = x.copy()
                x_new[i] = 0
                x_new[j] = 1
                if builder is not None:
                    F_old = builder.portfolio_metrics(x, n, K)['F0']
                    F_new = builder.portfolio_metrics(x_new, n, K)['F0']
                else:
                    F_old = float(x.T @ Q @ x)
                    F_new = float(x_new.T @ Q @ x)
                dF = F_new - F_old
                if dF < 0 or rng.random() < np.exp(-dF / T):
                    x = x_new
                    if F_new < best_F - 1e-12:
                        best_F = F_new
                        best_x = x.copy()
        if builder is not None:
            m = builder.portfolio_metrics(best_x, n, K)
            return {'x': best_x, 'F0': m['F0'], 'best_F': best_F}
        else:
            return {'x': best_x, 'F0': float(best_x.T @ Q @ best_x)}
