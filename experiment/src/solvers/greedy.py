import numpy as np


class GreedySolver:
    def solve(self, Q, n, K, builder=None):
        x = np.zeros(n, dtype=int)
        current_F = float('inf')
        # start empty
        if builder is not None:
            current_m = builder.portfolio_metrics(x, n, K)
            current_F = current_m['F0']
        else:
            current_F = float(x.T @ Q @ x)
        for step in range(K):
            best_gain = -float('inf')
            best_j = -1
            for j in range(n):
                if x[j] == 1:
                    continue
                x_cand = x.copy()
                x_cand[j] = 1
                if builder is not None:
                    m_cand = builder.portfolio_metrics(x_cand, n, K)
                    Fcand = m_cand['F0']
                else:
                    Fcand = float(x_cand.T @ Q @ x_cand)
                gain = current_F - Fcand  # improvement
                if best_j == -1 or gain > best_gain + 1e-12 or (abs(gain - best_gain) < 1e-12 and j < best_j):
                    best_gain = gain
                    best_j = j
            if best_j >= 0:
                x[best_j] = 1
                if builder is not None:
                    current_F = builder.portfolio_metrics(x, n, K)['F0']
                else:
                    current_F = float(x.T @ Q @ x)
        if builder is not None:
            m = builder.portfolio_metrics(x, n, K)
            return {'x': x, 'F0': m['F0']}
        else:
            return {'x': x, 'F0': float(x.T @ Q @ x)}
