import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import time
import numpy as np
import pandas as pd

from src.utils.config import PROCESSED_DIR
from src.optimization.qubo_builder import QUBOBuilder
from src.optimization.controls import K_MAIN
from src.solvers.exhaustive import ExhaustiveSolver
from src.solvers.greedy import GreedySolver

rho_df = pd.read_csv(PROCESSED_DIR / "risk_scenarios_tau99_neutral.csv")
builder = QUBOBuilder(rho_df)
exhaustive = ExhaustiveSolver()
greedy = GreedySolver()

for n in [6, 8]:
    K = K_MAIN[n]
    print(f"\n=== n={n}, K={K} ===")
    Q = builder.build_qubo(n, K)
    t0 = time.time()
    res_ex = exhaustive.solve(Q, n, K, builder=builder)
    print(f"EXACT: {time.time()-t0:.2f}s, F0={builder.portfolio_metrics(res_ex['x'],n,K)['F0']:.6f}, x={res_ex['x'].tolist()}")
    t0 = time.time()
    res_g = greedy.solve(Q, n, K, builder=builder)
    print(f"GREEDY: {time.time()-t0:.3f}s, F0={builder.portfolio_metrics(res_g['x'],n,K)['F0']:.6f}, x={res_g['x'].tolist()}")
