import re
import json
from pathlib import Path

log_path = Path(r'D:\UCLM\GSyA\PAPERS\2026\JCRs\AURORA-Q\experiment\results\run_sync2.txt')
rawb = open(log_path, 'rb').read()
try:
    content = rawb.decode('utf-16le', errors='ignore')
except Exception as e:
    content = rawb.decode('utf-8', errors='ignore')

results = {}

sections = re.split(r'=== n=(\d+), K=(\d+) ===', content)
for i in range(1, len(sections), 3):
    n = int(sections[i])
    K = int(sections[i+1])
    section = sections[i+2]
    key = f'n{n}_K{K}'
    results[key] = {'n': n, 'K': K}
    
    m = re.search(r'EXACT: F0=([-\d\.]+), TCI=([-\d\.]+), x=(\[.+?\])', section)
    if m:
        results[key]['exact'] = {
            'F0': float(m.group(1)),
            'TCI': float(m.group(2)),
            'x': json.loads(m.group(3))
        }
    
    m = re.search(r'GREEDY: F0=([-\d\.]+), TCI=([-\d\.]+), gap=([-\d\.eE]+)', section)
    if m:
        results[key]['greedy'] = {
            'F0': float(m.group(1)),
            'TCI': float(m.group(2)),
            'gap': float(m.group(3))
        }
    
    m = re.search(r'SA: median_gap=([-\d\.eE]+), best_gap=([-\d\.eE]+)', section)
    if m:
        results[key]['sa'] = {
            'median_gap': float(m.group(1)),
            'best_gap': float(m.group(2))
        }
    
    m = re.search(r'QAOA: feasible=(\d+)/(\d+), median_gap=([-\d\.eE]+), best_gap=([-\d\.eE]+)', section)
    if m:
        results[key]['qaoa'] = {
            'feasible': int(m.group(1)),
            'total': int(m.group(2)),
            'median_gap': float(m.group(3)),
            'best_gap': float(m.group(4))
        }
        qaoa_seeds = []
        for sm in re.finditer(r'QAOA seed (\d+): ([^\n\r]+)', section):
            seed = int(sm.group(1))
            rest = sm.group(2)
            if 'no feasible' in rest or 'error' in rest.lower():
                qaoa_seeds.append({'seed': seed, 'feasible': False})
            else:
                sm2 = re.search(r'F0=([-\d\.]+), TCI=([-\d\.]+), gap=([-\d\.eE]+)', rest)
                if sm2:
                    qaoa_seeds.append({
                        'seed': seed,
                        'feasible': True,
                        'F0': float(sm2.group(1)),
                        'TCI': float(sm2.group(2)),
                        'gap': float(sm2.group(3))
                    })
        results[key]['qaoa']['seeds'] = qaoa_seeds

out_path = Path(r'D:\UCLM\GSyA\PAPERS\2026\JCRs\AURORA-Q\experiment\results\experiment_results_parsed.json')
with open(out_path, 'w') as f:
    json.dump(results, f, indent=2)

print(json.dumps(results))
