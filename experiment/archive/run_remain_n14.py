import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import json
import time
import numpy as np
import pandas as pd
from src.utils.config import PROCESSED_DIR, RESULTS_DIR, OBJ_WEIGHTS_MAIN, QAOA_SEEDS, SA_SEEDS
from src.optimization.qubo_builder import QUBOBuilder
from src.optimization.controls import K_MAIN
from src.solvers.exhaustive import ExhaustiveSolver
from src.solvers.greedy import GreedySolver
from src.solvers.sa import SASolver
from src.solvers.qaoa_solver_manual import QAOASolverManual

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
rho_df = pd.read_csv(PROCESSED_DIR / 'risk_scenarios_tau99_neutral.csv')
builder = QUBOBuilder(rho_df)
exhaustive = ExhaustiveSolver()
greedy = GreedySolver()
sa_solver = SASolver()
qaoa_solver = QAOASolverManual()

partial = json.loads((RESULTS_DIR / 'experiment_results_partial.json').read_text())

n = 14
K = K_MAIN[n]
print('===', n, K)
Q = builder.build_qubo(n, K, weights=OBJ_WEIGHTS_MAIN)
res_ex = exhaustive.solve(Q,n,K,builder=builder)
m_ex = builder.portfolio_metrics(res_ex['x'],n,K)
key = f'n{n}_K{K}'
partial[key] = {'n':n,'K':K,'exact':{'x':res_ex['x'].tolist(),'F0':float(m_ex['F0']),'TCI':float(m_ex['TCI']),'TGI':float(m_ex['TGI'])}}
res_g = greedy.solve(Q,n,K,builder=builder)
m_g = builder.portfolio_metrics(res_g['x'],n,K)
gap_g = (m_g['F0']-m_ex['F0'])/(abs(m_ex['F0'])+1e-12)
partial[key]['greedy'] = {'x':res_g['x'].tolist(),'F0':float(m_g['F0']),'TCI':float(m_g['TCI']),'gap':float(gap_g)}
print('EX', m_ex['F0'], 'GR', gap_g)
sa_results=[]
for seed in SA_SEEDS:
    res_s = sa_solver.solve(Q,n,K,builder=builder,seed=seed)
    m_s = builder.portfolio_metrics(res_s['x'],n,K)
    gap_s = (m_s['F0']-m_ex['F0'])/(abs(m_ex['F0'])+1e-12)
    sa_results.append({'seed':int(seed),'F0':float(m_s['F0']),'TCI':float(m_s['TCI']),'gap':float(gap_s)})
gaps_sa = [r['gap'] for r in sa_results]
partial[key]['sa'] = {'results':sa_results,'median_gap':float(np.median(gaps_sa)),'best_gap':float(min(gaps_sa))}
print('SA med', np.median(gaps_sa))
qaoa_results=[]
for seed in QAOA_SEEDS:
    try:
        res_q = qaoa_solver.solve(Q,n,K,builder=builder,p=1,seed=seed,shots=1024,maxiter=80)
        if res_q['x'] is None:
            qaoa_results.append({'seed':int(seed),'feasible':False})
            continue
        m_q = builder.portfolio_metrics(res_q['x'],n,K)
        gap_q = (m_q['F0']-m_ex['F0'])/(abs(m_ex['F0'])+1e-12)
        qaoa_results.append({'seed':int(seed),'feasible':True,'F0':float(m_q['F0']),'TCI':float(m_q['TCI']),'gap':float(gap_q),'x':res_q['x'].tolist()})
        print('Q', seed, gap_q)
    except Exception as e:
        qaoa_results.append({'seed':int(seed),'feasible':False,'error':str(e)})
qf = [r for r in qaoa_results if r.get('feasible')]
if qf:
    print('QAOA med', np.median([r['gap'] for r in qf]), 'feas', len(qf))
partial[key]['qaoa'] = {'results':qaoa_results, 'seeds': qaoa_results, 'feasible': len(qf), 'total': len(qaoa_results), 'median_gap': float(np.median([r['gap'] for r in qf])) if qf else None, 'best_gap': float(min([r['gap'] for r in qf])) if qf else None}
with open(RESULTS_DIR / 'experiment_results_partial.json', 'w') as f:
    json.dump(partial, f, indent=2)
print('done')
