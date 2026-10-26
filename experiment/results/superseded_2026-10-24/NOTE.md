# Superseded results (first run, 2026-10-24)

These files are the output of the first execution of the pipeline on Windows
(prior session). They are kept for traceability only. **They must not be
reported in the manuscript.**

Reason: the `QUBOBuilder` used in that run did not reproduce the equations of
the paper.

| Term | Paper | First run | Effect on `x^T Q x` |
|---|---|---|---|
| Overlap `D(x)` | `w2 * D(x)` | `2 * w2 * D(x)` | overlap weight doubled |
| Burden `C(x)` | `w3 * C(x)` | `K * w3 * C(x)` | burden weight multiplied by K |
| Penalty | `P * (sum x - K)^2` | `2P * S^2 + ...` | not the declared penalty; minimum still feasible but the energy landscape differed |

As a result, the portfolios reported in this folder are the minimisers of a
different objective than `F0` in Eq. (portfolio-objective), even though the
reported `F0`, `TCI` and `TGI` values were computed with the correct
`portfolio_metrics` function. The exact optima, the gaps and the QAOA
comparison are therefore not valid.

Two additional problems were confirmed on 2026-10-25:

1. The manual QAOA circuit (`Rx`/`Rz`/`RZZ`) applied its phases to the spin
   variables `z_i = 1 - 2 x_i` instead of the binary variables `x_i`, so the
   angle optimisation did not target the QUBO objective at all.
2. The QAOA `AerError: unknown instruction: QAOA` reported earlier was caused by
   the lazy (non-flattened) `QAOAAnsatz` representation, not by an
   incompatibility between Qiskit and Aer. With `flatten=True` the circuit is
   sampled normally (see `scripts/qaoa_ansatz_probe.py`).

Files:

- `experiment_results.json`, `experiment_results_partial.json`,
  `experiment_results_parsed.json`: consolidated/parsed outputs (n = 6...14).
- `run_sync.txt`, `run_sync2.txt`, `run_err.txt`, `started.txt`: UTF-16LE logs
  of the Windows execution.
