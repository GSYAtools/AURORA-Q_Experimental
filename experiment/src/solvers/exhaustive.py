import itertools
import numpy as np


class ExhaustiveSolver:
    def solve(self, Q, n, K, builder=None):
        best_F = float('inf')
        best_x = None
        best_pen = float('inf')
        count_feas = 0
        for bits in itertools.product([0,1], repeat=n):
            x = np.array(bits)
            if x.sum() != K:
                continue
            count_feas += 1
            # compute F0
            if builder is not None:
                m = builder.portfolio_metrics(x, n, K)
                F0 = m['F0']
                pen = F0  # feasible
            else:
                # compute from Q
                pen = float(x.T @ Q @ x)
                F0 = pen
            if F0 < best_F - 1e-12:
                best_F = F0
                best_x = x.copy()
                best_pen = pen
        return {'x': best_x, 'F0': best_F, 'feas_count': count_feas}
