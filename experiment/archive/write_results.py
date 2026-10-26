import json
import numpy as np
from pathlib import Path

r = Path(r'D:\UCLM\GSyA\PAPERS\2026\JCRs\AURORA-Q\experiment\results')
p = json.loads((r / 'experiment_results_partial.json').read_text())

# merge parsed
try:
    parsed = json.loads((r / 'experiment_results_parsed.json').read_text())
    for k, v in parsed.items():
        if k not in p:
            p[k] = v
        else:
            if 'qaoa' in v:
                if 'qaoa' not in p[k]:
                    p[k]['qaoa'] = v['qaoa']
                else:
                    pq = p[k]['qaoa']
                    vq = v['qaoa']
                    for kk in ['seeds', 'feasible', 'total', 'median_gap', 'best_gap']:
                        if kk not in pq and kk in vq:
                            pq[kk] = vq[kk]
                    p[k]['qaoa'] = pq
except Exception:
    pass

o = {}
for k in sorted(p.keys(), key=lambda x: int(x.split('_')[0][1:])):
    v = p[k]
    q = v.get('qaoa', {})
    qn = dict(q)
    if 'seeds' not in qn and 'results' in qn:
        qn['seeds'] = qn['results']
    if 'seeds' in qn:
        qf = [s for s in qn['seeds'] if s.get('feasible') and 'gap' in s]
        qn['feasible'] = len([s for s in qn['seeds'] if s.get('feasible')])
        qn['total'] = len(qn['seeds'])
        if qf and qn.get('median_gap') is None:
            qn['median_gap'] = float(np.median([s['gap'] for s in qf]))
        if qf and qn.get('best_gap') is None:
            qn['best_gap'] = float(min([s['gap'] for s in qf]))
    v2 = dict(v)
    v2['qaoa'] = qn
    o[k] = v2

(r / 'experiment_results.json').write_text(json.dumps(o, indent=2))
print(list(o.keys()))
