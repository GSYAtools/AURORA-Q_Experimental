# AURORA-Q experiment: reproduction on DataSense CIC IIoT 2025

This directory contains the implementation of the AURORA-Q experimental
protocol frozen in Section 6 and Appendix A of `AURORA-Q.tex`: a risk compiler
over the DataSense CIC IIoT 2025 dataset, a constrained binary portfolio
objective, and a solver comparison (exhaustive enumeration, CP-SAT, greedy,
simulated annealing and gate-based QAOA at p = 1).

> **Warning — read before reporting anything.**
>
> - `results/superseded_2026-10-24/` contains the output of the first run. It is
>   kept for traceability only and **must not be reported**: that run minimised
>   a QUBO whose overlap, burden and penalty coefficients did not match the
>   manuscript (see `results/superseded_2026-10-24/NOTE.md`).
> - `results/superseded_2026-10-26/` contains the preliminary run of the current
>   campaign. It is also **invalid for reporting**: the raw applicability matrix
>   was truncated before the frozen control order was applied, so the nested
>   benchmark prefixes were wrong. The corrected run is the one in
>   `results/experiment_results.json`; `tests/test_control_order.py` guards the
>   permutation and truncation order.
> - `src/solvers/qaoa_solver_manual.py` is a retired reference implementation.
>   Its phases act on spin variables instead of binary variables, so it does not
>   optimise `x^T Q x`. It **must not** be used to produce results. The reported
>   QAOA solver is `src/solvers/qaoa_solver.py`.
> - `archive/` holds ad-hoc scripts from the first session. Nothing there is part
>   of the protocol.

## Table of contents

1. [Overview](#1-overview)
2. [Requirements and environment](#2-requirements-and-environment)
3. [Repository layout](#3-repository-layout)
4. [Data and processed instances](#4-data-and-processed-instances)
5. [Frozen configuration](#5-frozen-configuration)
6. [Objective and QUBO conventions](#6-objective-and-qubo-conventions)
7. [Solvers](#7-solvers)
8. [Reproducibility checks](#8-reproducibility-checks)
9. [Running the pipeline](#9-running-the-pipeline)
10. [Output schema](#10-output-schema)
11. [Known limitations](#11-known-limitations)
12. [Citation](#12-citation)

> All Mermaid diagrams use English labels so that both documents share the same
> source. They render natively on GitHub and GitLab; VS Code requires the
> *Markdown Preview Mermaid Support* extension.

---

## 1. Overview

AURORA-Q selects a portfolio of security controls for an IIoT testbed. The
pipeline has four stages:

1. **Risk compilation.** Per-device key risk indicators (KRIs) are compared with
   device-specific benign quantiles at a threshold `tau`, aggregated into the 21
   risk scenarios R1–R21, and normalised into risk factors `rho_i` that sum to 1.
2. **Portfolio objective.** Coverage benefit, pairwise overlap and mean
   implementation burden are combined into `F0(x)`, with an exact cardinality
   constraint (exactly `K` controls out of the first `n`).
3. **QUBO construction.** `F0` is written as a symmetric quadratic form `Q0`, and
   the cardinality constraint is added as a penalty `P (sum x - K)^2` to obtain
   the matrix `Q` that the quantum circuit minimises.
4. **Solver comparison.** Exhaustive enumeration and OR-Tools CP-SAT provide the
   exact optimum for every benchmark size; greedy and simulated annealing provide
   classical heuristics; QAOA (p = 1) is simulated with Qiskit Aer, using
   statevector expectation values for the angle optimisation and shot-based
   sampling for the final evaluation.

Benchmark sizes are `n in {6, 8, 10, 12, 14, 16}` with capacities
`K in {2, 3, 4, 5, 5, 6}`. The optimum is established for all six sizes (up to
n = 16), so every gap is measured against a proven exact value.

No quantum advantage is claimed: the quantum runs are noiseless simulations and
serve to test formulation correctness and solution quality.

End-to-end pipeline.

```mermaid
flowchart LR
  subgraph EV["Empirical evidence"]
    A["attack_samples_1sec.csv"]
    B["benign_samples_1sec.csv"]
  end
  subgraph RC["Risk compiler"]
    C["KRIs per device and threat"]
    D["Scenarios R1-R21"]
    E["rho normalised, sum 1"]
    C --> D
    D --> E
  end
  subgraph QF["Portfolio formulation"]
    F["Q0: F0 = -w1 B + w2 D + w3 C"]
    G["Q = Q0 + P (sum x - K)^2"]
    H["Ising Hamiltonian H"]
    F --> G
    G --> H
  end
  subgraph SO["Solvers"]
    I["Exhaustive"]
    J["CP-SAT"]
    K["Greedy"]
    L["Simulated annealing"]
    M["QAOA p=1"]
  end
  A --> C
  B --> C
  E --> F
  F --> I
  F --> J
  F --> K
  F --> L
  G --> M
  H --> M
  I --> N["results/experiment_results.json"]
  J --> N
  K --> N
  L --> N
  M --> N
```

---

## 2. Requirements and environment

The reference environment is the one fixed in Section 6.13 of the manuscript:

| Package | Version |
|---|---|
| Python | 3.12.15 |
| `qiskit` | 2.5.1 |
| `qiskit-aer` | 0.17.2 |
| `numpy` | 2.5.1 |
| `pandas` | 3.0.5 |
| `scipy` | 1.18.0 |
| `ortools` | 9.15.6755 |
| `matplotlib` | 3.11.1 |

`requirements-frozen.txt` is the exact `pip freeze` of that environment,
including transitive dependencies.

### Creating the environment

Any Python 3.12 installation works. On macOS with Homebrew:

```bash
brew install python@3.12
/opt/homebrew/bin/python3.12 -m venv ~/.venvs/aurora-q
~/.venvs/aurora-q/bin/pip install -r requirements-frozen.txt
~/.venvs/aurora-q/bin/python scripts/check_env.py
```

With `pyenv` or `conda`, create a 3.12 environment and install the same file:

```bash
pyenv install 3.12.15
pyenv virtualenv 3.12.15 aurora-q
pyenv activate aurora-q
pip install -r requirements-frozen.txt
python scripts/check_env.py
```

The virtual environment is deliberately kept **outside** the project directory.
The project may live in a synchronised cloud folder, and several thousand small
files inside a virtual environment cause slow or conflicting synchronisation.
The raw DataSense CSVs are stored in the project because they are inputs.

### Environment verification

`scripts/check_env.py` prints the Python version, every pinned package and the
execution metadata recorded with the results (platform, CPU count, RAM, exact
package versions). It exits with status 1 if any pinned version differs.

`scripts/check_env.py --hashes` additionally verifies the raw inputs; see
[§4](#4-data-and-processed-instances) for what the hashes cover.

---

## 3. Repository layout

```text
experiment/
├── README.md                     # This file (English)
├── LEEME.md                      # Spanish documentation (same structure)
├── requirements-frozen.txt       # Exact pip freeze of the reference stack
│
├── scripts/
│   ├── check_env.py              # Strict version + hash verification
│   ├── run_risk_compiler.py      # Regenerates data/processed from raw CSVs
│   ├── run_experiment.py         # Main experiment (writes experiment_results.json)
│   ├── verify_exact.py           # Exhaustive vs CP-SAT vs penalised minimum
│   ├── qaoa_ansatz_probe.py      # QAOA mapping/expectation/Aer/timing evidence
│   ├── make_fig2_benchmark.py    # Generates ../Fig2_AURORAQ_Benchmark.pdf
│   └── make_results_plots.py     # Generates results/plots/*.pdf (LaTeX-ready) from frozen JSONs
│
├── src/
│   ├── optimization/
│   │   ├── controls.py           # 16 controls, frozen order, K_main/K_low/K_high
│   │   ├── mapping.py            # Raw applicability matrix A (R1–R21 × C1–C16)
│   │   └── qubo_builder.py       # Q0, Q, portfolio metrics (F0, TCI, TGI)
│   ├── risk_compiler/
│   │   └── kri_calculator.py     # KRIs, tau-quantiles, R1–R21, rho normalisation
│   ├── solvers/
│   │   ├── exhaustive.py         # Enumeration of C(n,K) portfolios
│   │   ├── ortools_solver.py     # CP-SAT exact reference (z_ij linearisation)
│   │   ├── greedy.py             # Greedy incremental selection
│   │   ├── sa.py                 # Simulated annealing (swap neighbourhood)
│   │   ├── qaoa_solver.py        # QAOA p=1 with QAOAAnsatz (reported solver)
│   │   └── qaoa_solver_manual.py # RETIRED reference copy — do not use
│   └── utils/
│       ├── config.py             # Paths, hashes, weights, seeds, K values
│       ├── environment.py        # Execution metadata for result files
│       └── mappings.py           # Device→asset map and R1–R21 scenario catalogue
│
├── data/
│   ├── raw/                      # Original .tar.xz archives and extracted CSVs
│   └── processed/
│       ├── kri_device_details_tau99.csv
│       └── risk_scenarios_tau99_neutral.csv
│
├── results/
│   ├── experiment_results.json   # Corrected primary output (authoritative)
│   ├── qaoa_probe.json           # QAOA implementation evidence
│   ├── run_2026-10-26.log        # Console log of the corrected campaign
│   ├── plots/                    # Eight LaTeX-ready PDFs (6 results + framework + Q0 graph)
│   ├── superseded_2026-10-24/    # First run — traceability only, do not report
│   └── superseded_2026-10-26/    # Pre-control-order-fix run — do not report
│
├── tests/
│   └── test_control_order.py     # Regression check for the frozen prefix
│
└── archive/                      # Retired ad-hoc scripts and old docs/logs
```

---

## 4. Data and processed instances

### Raw inputs

The two raw files are the 1-second processed DataSense CIC IIoT 2025 samples:

- `attack_samples_1sec.csv` (about 724 MB)
- `benign_samples_1sec.csv` (about 93 MB)

They are resolved by `src/utils/config.py::raw_file`, which looks in
`data/raw/` first and then in the package root. This supports both a tidy
`data/raw/` layout and a flat layout with the files at `experiment/`. In the
reported copy all four files (the two archives and the two extracted CSVs) sit
under `data/raw/`.

### Hash semantics (important)

The SHA-256 values published in Appendix A identify the **downloaded archives**
`attack_samples_1sec.csv.tar.xz` and `benign_samples_1sec.csv.tar.xz`:

```text
attack_samples_1sec.csv.tar.xz
  bad2b718c3575c3b673255abf8dc2e18e9c16eba1e56a0f6fda91f97f5cf3c4c

benign_samples_1sec.csv.tar.xz
  1465fee335e433fdfaf92bba48088f83dfb6d529f786377cd547967bdabbbe44
```

Both the original archives and the extracted CSV files are present under
`data/raw/`. The SHA-256 of the extracted files consumed by the risk compiler is
recorded separately in `src/utils/config.py`:

```text
attack_samples_1sec.csv
  10beb6300276efb6ea61689663f45fa3944e835ec994259aa9cd4b169c98de18

benign_samples_1sec.csv
  32d75dd79a8a437b54c2f7112c8c1e9ffd9116f12516226c30e5714da0ae4db7
```

On the reported run, `check_env.py --hashes` returns `OK` for both archives and
both extracted CSVs. If an archive is removed, the script prints `NOT AVAILABLE`
for it and continues to verify the extracted CSVs; it never reports an archive as
verified when the file is absent.

Hash verification logic.

```mermaid
flowchart TD
  A["Raw input file"] --> B{"Which file?"}
  B -->|"archive"| C{"Archive present?"}
  C -->|"yes"| D["SHA-256 vs Appendix A"]
  D -->|"match"| E["OK"]
  D -->|"differ"| F["HASH MISMATCH"]
  C -->|"no"| G["NOT AVAILABLE"]
  B -->|"extracted CSV"| H["SHA-256 vs recorded value"]
  H -->|"match"| I["OK"]
  H -->|"differ"| J["CHANGED"]
```

### Processed instances

`scripts/run_risk_compiler.py` regenerates both processed files from the raw
CSVs:

| File | Granularity | Columns |
|---|---|---|
| `data/processed/kri_device_details_tau99.csv` | one row per (device, threat) pair | `device_name`, `threat`, `asset`, `kri_v`, `kri_s`, `kri_d`, `e_device`, `n_windows` |
| `data/processed/risk_scenarios_tau99_neutral.csv` | one row per scenario R1–R21 | `risk_id`, `threat`, `asset`, `evidence`, `impact`, `risk_raw`, `devices`, `rho` |

KRI definitions (Section 5 of the manuscript):

- `KRI^V` is the fraction of attack windows whose packet count exceeds the
  device-specific benign `tau`-quantile of `network_packets_all_count`.
- `KRI^S` averages, over attack windows, the indicator that **at least one**
  structural feature (`ports`, `ips`, `protocols`) exceeds its benign
  `tau`-quantile.
- `KRI^D` is analogous for the disruptive features (`fragmentation-score`,
  `syn_count`, `rst_count`).
- `e_device = (KRI^V + KRI^S + KRI^D) / 3`.

Scenarios are aggregated by (asset class, threat family) using the frozen
catalogue in `src/utils/mappings.py`. The impact profile is `neutral` (all asset
classes weight 1.0) for the primary run, and `rho` is `risk_raw` normalised to
sum to 1.

The file naming convention planned for the sensitivity analysis is
`risk_scenarios_tau{99,95,995}_{neutral,role}.csv`. **The compiler is not yet
parameterised from the command line**; `run_risk_compiler.py` currently writes
only the primary instance (`tau = 0.99`, `neutral`). Sensitivity runs are part
of the pending work listed in [§11](#11-known-limitations).

---

## 5. Frozen configuration

All values below come from Section 6 and Appendix A and must not be tuned after
seeing results.

| Item | Value | Where |
|---|---|---|
| Risk threshold | `tau = 0.99` | `run_risk_compiler.py`, paper §6 |
| Impact profile | `neutral` (all 1.0) | `run_risk_compiler.py` |
| Objective weights | `(w1, w2, w3) = (0.60, 0.25, 0.15)` | `OBJ_WEIGHTS_MAIN` |
| Sensitivity weights 1 | `(0.75, 0.15, 0.10)` (coverage dominant) | `OBJ_WEIGHTS_SENS1` |
| Sensitivity weights 2 | `(0.50, 0.25, 0.25)` (balanced) | `OBJ_WEIGHTS_SENS2` |
| Penalty | `P = 2.0` | `PENALTY` |
| Coefficient precision | 6 decimals | `QUBO_PRECISION` |
| Capacities | `K_main = {6:2, 8:3, 10:4, 12:5, 14:5, 16:6}` | `K_MAIN` |
| Low/high capacity variants | `K_LOW`, `K_HIGH` | `controls.py` |
| Controls | 16, order `C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12, C15, C11` | `CONTROL_ORDER` |
| QAOA depth | `p = 1` | paper §6 |
| QAOA shots | 1,024 | paper §6 |
| QAOA optimiser | COBYLA, `maxiter = 100`, `tol = 1e-3` | `qaoa_solver.py` |
| QAOA seeds | `260813 … 260822` (10 seeds) | `QAOA_SEEDS` |
| SA seeds | `261813 … 261842` (30 seeds) | `SA_SEEDS` |
| Near-optimal tolerance | 1 % relative gap | `NEAR_OPT_TOL` |

A benchmark of size `n` uses the first `n` entries of `CONTROL_ORDER`; controls
outside that prefix are fixed to zero. This is why n = 6 is not "six arbitrary
controls" but the first six controls of the frozen order.

---

## 6. Objective and QUBO conventions

For a binary vector `x` and a benchmark of size `n` with capacity `K`:

```text
B(x) = sum_j b_j x_j
D(x) = (2 / (K(K-1))) * sum_{j<k} d_jk x_j x_k
C(x) = (1 / K) * sum_j c_j x_j
F0(x) = -w1 B(x) + w2 D(x) + w3 C(x)
```

`b_j` is the coverage benefit of control `j` (`M^T rho`, with `M` the row-normalised
applicability matrix), `d_jk` is the weighted Jaccard-style overlap,
`c_j = burden_j / 4`, and `TCI = B`, `TGI = 1 - B`, `burden_mean = C`.

### Unpenalised matrix `Q0`

`QUBOBuilder.build_unpenalised_qubo(n, K)` returns the symmetric matrix used for
everything that is reported:

```text
Q0[j, j] = -w1 b_j + (w3 / K) c_j
Q0[j, k] = w2 / (K (K - 1)) * d_jk      (j < k, mirrored)
```

Because the energy is read as `x^T Q0 x`, every off-diagonal entry is counted
twice. The pair coefficient is therefore halved relative to the single-count
form of `D(x)`. For every feasible portfolio,

```text
x^T Q0 x = F0(x)
```

up to the six-decimal coefficient quantisation (observed maximum error
`2.5e-06` at n = 8 and `6.0e-06` at n = 16). This invariant is the first thing to
check if the code is modified; it was violated by the first implementation.

### Penalised matrix `Q`

`QUBOBuilder.build_qubo(n, K)` adds the cardinality penalty:

```text
F_Q(x) = F0(x) + P (sum_j x_j - K)^2
Q[j, j] = Q0[j, j] + P (1 - 2K)
Q[j, k] = Q0[j, k] + P              (j < k, mirrored)
```

The additive constant `P K^2` is dropped because it does not change the argmin.
Consequently, on the feasible set,

```text
x^T Q x = F0(x) - P K^2
```

and the minimum of `x^T Q x` over all `2^n` vectors must be attained at a
feasible portfolio. `verify_exact.py` checks exactly this.

### Ising mapping and CP-SAT linearisation

Both follow the same symmetric convention:

- **QAOA:** `x_i = (1 - Z_i) / 2`, keeping the identity term so that
  `<x|H|x> = x^T Q x`. A pair `(i, j)` contributes `2 Q_ij x_i x_j`, hence the
  factor 2 in `qubo_to_ising`. Qiskit labels are `q_{n-1}...q_0`, so qubit `i`
  is at position `n-1-i` of the label and bit `i` of the basis-state index.
- **CP-SAT:** each pair gets an auxiliary `z_ij` with `z_ij = x_i x_j` and
  coefficient `2 Q_ij`, and all coefficients are multiplied by `10^6` to obtain
  an integer objective.

QUBO construction and mappings.

```mermaid
flowchart TD
  A["Applicability matrix A, 21 x 16"] --> M["Row-normalised M"]
  R["Risk factors rho, sum 1"] --> B["Coverage b_j = M^T rho"]
  R --> O["Overlap d_jk, weighted Jaccard"]
  M --> B
  M --> O
  Q0["Q0: F0 = -w1 B + w2 D + w3 C"]
  M --> Q0
  B --> Q0
  O --> Q0
  C["Burdens c_j = burden_j / 4"] --> Q0
  Q0 --> INV["Invariant: x^T Q0 x = F0 on the feasible set"]
  Q0 --> PEN["Add P (sum x - K)^2"]
  PEN --> Q["Q: x^T Q x = F0 - P K^2 on the feasible set"]
  Q --> ISO["Ising: x_i = (1 - Z_i) / 2, pair term 2 Q_ij"]
  Q --> CPS["CP-SAT: z_ij = x_i x_j, coefficient 2 Q_ij, scale 10^6"]
```

---

## 7. Solvers

Every solver is evaluated on `Q0`. `Q` is used only where the cardinality
constraint must be represented in the energy landscape (QAOA).

| Solver | File | What it does | What is recorded |
|---|---|---|---|
| Exhaustive | `exhaustive.py` | Enumerates all `C(n,K)` feasible portfolios | `x`, `F0`, number of feasible portfolios, time |
| OR-Tools CP-SAT | `ortools_solver.py` | Exact integer model with `z_ij`, `sum x = K`, `10^6` scaling | `x`, `F0`, status, proven optimality, time |
| Greedy | `greedy.py` | `K` incremental selections minimising `x^T Q0 x` | `x`, `F0`, gap, metrics, time |
| Simulated annealing | `sa.py` | Single-swap Metropolis on fixed-size portfolios, `T0 = 1`, `Tmin = 1e-3`, 200 levels, `10n` proposals per level, 30 seeds | per-seed `x`, `F0`, gap, metrics; median/best/worst/IQR gap |
| QAOA (p = 1) | `qaoa_solver.py` | `QAOAAnsatz(cost_operator=H, reps=1, flatten=True)`, COBYLA on the statevector expectation, Aer sampling with 1,024 shots, 10 seeds | per-seed `x`, `F0`, gap, masses, modal portfolio, params, evaluations, depth, `counts_top` |

Both exact solvers use the same deterministic tie-break: among optimal
portfolios, the lexicographically smallest bit vector (`x_0` most significant).
`verify_exact.py` confirms that they return the same `x` for all six sizes.

Solver evaluation order.

```mermaid
flowchart TD
  S["Instance n, K"] --> Q0["Q0, quantised unpenalised"]
  Q0 --> EX["Exhaustive enumeration"]
  Q0 --> CP["CP-SAT model"]
  EX --> GATE{"Same F0 and same x?"}
  CP --> GATE
  GATE -->|"no"| ABORT["Abort: exact references disagree"]
  GATE -->|"yes"| REF["Reference F0 and optimal x"]
  Q0 --> GR["Greedy: K incremental steps"]
  Q0 --> SA["SA: 30 seeds, fixed-cardinality swaps"]
  Q0 --> Q["Q = Q0 + penalty"]
  Q --> QA["QAOA p=1: 10 seeds, 1024 shots"]
  REF --> SCORE["Score every solver on Q0"]
  GR --> SCORE
  SA --> SCORE
  QA --> SCORE
  SCORE --> JSON["results/experiment_results.json"]
```

**Note on the frozen SA temperature scale.** The protocol fixes `T0 = 1.0` and
`Tmin = 1e-3` in the same units as `F0`, but `|F0|` is of order `1e-2` to `2e-1`.
The schedule is therefore very hot relative to the energy landscape, and a run
can freeze in a poor local optimum. At n = 6 the median relative gap over the
30 seeds is 104.22 because `|F0*|` is only 0.000495; the corresponding median
absolute difference is 0.051589, and 13 of the 30 seeds reach the optimum. The
schedule is **not** rescaled here, because that would be a post-hoc change to a
frozen hyperparameter. The behaviour is reported as a property of the protocol.

### QAOA implementation notes

- `flatten=True` is mandatory. The default lazy representation keeps a single
  opaque `QAOA` instruction; `Statevector` and Aer then expand it through exact
  matrix exponentiation, which raises `AerError: unknown instruction: QAOA` in
  Aer and effectively hangs the statevector simulation at n = 16
  (a 65,536 × 65,536 matrix exponential).
- Because the cost Hamiltonian is diagonal, the expectation is computed exactly
  as the dot product between the statevector probabilities and the precomputed
  vector of penalised energies. The circuit is still the full QAOA circuit; only
  the read-out is vectorised. At n = 16 one evaluation takes about 0.05 s.
- Per-seed metrics include the probability mass on feasible portfolios, on
  optimal portfolios (`|gap| <= 1e-9`) and on near-optimal portfolios
  (`gap <= 1 %`), plus the modal portfolio and its probability.

### Retired manual solver

`src/solvers/qaoa_solver_manual.py` applies `rz(2*gamma*Q_ii)` and
`rzz(2*gamma*Q_ij)` directly, so its phase depends on the spin variables
`z_i = 1 - 2 x_i` rather than on the binary variables `x_i`. It therefore does
not implement `exp(-i gamma x^T Q x)`. The file is retained for traceability and
raises a warning in its docstring; it is not imported by any active script.

---

## 8. Reproducibility checks

Run these from `experiment/` before trusting any result.

Verification sequence.

```mermaid
flowchart TD
  START["Start from experiment/"] --> ENV["check_env.py"]
  ENV -->|"exit 0"| HASH["check_env.py --hashes"]
  ENV -->|"exit 1"| STOP1["Fix the environment"]
  HASH -->|"OK or NOT AVAILABLE"| EXACT["verify_exact.py"]
  HASH -->|"CHANGED"| STOP2["Raw CSV changed: regenerate the instances"]
  EXACT -->|"ALL CHECKS PASSED"| PROBE["qaoa_ansatz_probe.py"]
  EXACT -->|"CHECKS FAILED"| STOP3["Do not run: the objective is inconsistent"]
  PROBE --> RUN["run_experiment.py"]
  RUN --> OUT["experiment_results.json"]
```

### 8.1 Environment

```bash
~/.venvs/aurora-q/bin/python scripts/check_env.py
```

Expected: `OK` on Python 3.12.x and on all seven pinned packages, followed by
the execution metadata block. Exit status 0.

### 8.2 Exact references and penalty consistency

```bash
~/.venvs/aurora-q/bin/python scripts/verify_exact.py
```

Expected output (values are the quantised `F0`):

```text
  n  K  exhaustive F0   or-tools F0    |diff|  same x   pen. min  feasible
  6  2      -0.000495     -0.000495   2.4e-18    True    -8.0005      True
  8  3      -0.027873     -0.027873   3.5e-18    True   -18.0279      True
 10  4      -0.082049     -0.082049   1.4e-17    True   -32.0820      True
 12  5      -0.146817     -0.146817   0.0e+00    True   -50.1468      True
 14  5      -0.146817     -0.146817   0.0e+00    True   -50.1468      True
 16  6      -0.223443     -0.223443   2.8e-17    True   -72.2234      True

ALL CHECKS PASSED
```

This proves three things at once: the two exact solvers agree, they return the
same portfolio, and the penalised minimum is feasible and equals
`min x^T Q0 x - P K^2`.

### 8.3 QAOA implementation evidence

```bash
~/.venvs/aurora-q/bin/python scripts/qaoa_ansatz_probe.py
```

The script checks and prints:

- `max |x^T Q0 x - F0(x)|` over random feasible portfolios (quantisation only);
- `max |x^T Q x - <x|H|x>|` over all `2^n` basis states (expected `~1e-14`);
- `<H>` from the ansatz against brute-force enumeration (expected `~1e-15`);
- Aer sampling of the flattened circuit;
- the penalised minimum against the feasible minimum;
- the retired manual circuit against the same QUBO objective at equal angles;
- end-to-end n = 8 runs on the primary seeds and the per-evaluation cost at
  n = 8 and n = 16.

The report is written to `results/qaoa_probe.json`.

### 8.4 Expected optima

Full-precision metrics of the optimal portfolios (the quantised `F0` differs by
at most `6e-6`):

| n | K | F0 (quantised) | TCI | TGI | Mean burden | All optimal portfolios |
|---|---|---|---|---|---|---|
| 6 | 2 | −0.000495 | 0.175708 | 0.824292 | 0.625 | C2, C13; C16, C13 |
| 8 | 3 | −0.027873 | 0.329069 | 0.670931 | 0.583 | C2, C9, C3; C16, C9, C3 |
| 10 | 4 | −0.082049 | 0.497256 | 0.502744 | 0.625 | C2, C16, C9, C3 |
| 12 | 5 | −0.146817 | 0.665442 | 0.334558 | 0.700 | C2, C16, C1, C9, C3; C2, C16, C4, C9, C3 |
| 14 | 5 | −0.146817 | 0.665442 | 0.334558 | 0.700 | C2, C16, C1, C9, C3; C2, C16, C4, C9, C3 |
| 16 | 6 | −0.223443 | 0.833628 | 0.166372 | 0.750 | C2, C16, C1, C4, C9, C3 |

n = 14 has the same optimum as n = 12 because the two additional controls
(C6 and C12) are never selected and `K` remains five. At n = 16 the capacity
rises to six and the optimum adds C1, which raises TCI by exactly
`b_C1 = 0.168186`.

---

## 9. Running the pipeline

From the `experiment/` directory:

```bash
# 0. Verify the frozen environment
~/.venvs/aurora-q/bin/python scripts/check_env.py --hashes

# 1. Regenerate the processed instances (only if the raw CSVs changed)
~/.venvs/aurora-q/bin/python scripts/run_risk_compiler.py

# 2. Run the six benchmark sizes (add --plots to generate the figures at the end)
~/.venvs/aurora-q/bin/python scripts/run_experiment.py

# 3. Verify the exact references after any change to the objective
~/.venvs/aurora-q/bin/python scripts/verify_exact.py

# 4. Generate the comparative figures independently from the frozen JSONs
~/.venvs/aurora-q/bin/python scripts/make_results_plots.py
```

`make_results_plots.py` reads only `results/experiment_results.json` and
`results/sensitivity_results.json` (printing their paths and SHA-256 hashes) and
writes eight independent, English-only, LaTeX-ready vector PDFs into
`results/plots/`, with `pdf.fonttype = 42` and `bbox_inches = 'tight'`: six
comparative plots (~6.6 × 4.0 in, taller for the two-panel sensitivity figure),
`07_auroraq_framework.pdf` (Section 3 pipeline overview) and
`08_qubo_coupling_graph.pdf` (Section 6.2/6.4 classical $Q_0$ coupling graph
for $n=16$, built strictly from the frozen unpenalised matrix, not a QPU
embedding). It never runs a solver. QAOA plots are labelled as noiseless
classical simulation (Qiskit Aer/statevector), not QPU. By default the figures are `--latex-clean` (no titles, subtitles or
footers; those belong in the LaTeX `\caption`); use `--with-chrome` for the
annotated review layout and `--format pdf,png` (or `--png-preview`) for extra
300-dpi PNG previews.

Per-instance execution sequence.

```mermaid
sequenceDiagram
  autonumber
  participant R as run_experiment.py
  participant B as QUBOBuilder
  participant E as Exact solvers
  participant G as Greedy
  participant S as Simulated annealing
  participant Q as QAOA
  participant J as Results JSON
  R->>B: build Q0 and Q for n, K
  B-->>R: Q0, Q
  R->>E: exhaustive and CP-SAT on Q0
  E-->>R: reference F0 and optimal x
  alt References disagree
    Note over R: Abort the run
  else References agree
    R->>G: greedy on Q0
    G-->>R: portfolio and gap
    loop 30 SA seeds
      R->>S: solve Q0 with seed
      S-->>R: portfolio and gap
    end
    loop 10 QAOA seeds
      R->>Q: solve Q with reference F0
      Q-->>R: samples, gap, probability masses
    end
    R->>J: write the instance record
  end
```

`run_experiment.py` writes `results/experiment_results.json` after each
benchmark size, so an interrupted run keeps the finished instances. The full
run takes a few minutes on the reference machine. At n = 16, one QAOA seed takes
about 1.6 s of wall-clock time (about 1.2 s in statevector optimisation and
0.007 s in sampling).

The runner currently covers the six primary instances only. Sensitivity runs
(thresholds and impact profiles, weight variants, `p = 2`, `K_LOW`/`K_HIGH`) are
not implemented yet; see [§11](#11-known-limitations). The methodological
benchmark schematic is generated separately by
`scripts/make_fig2_benchmark.py`.

---

## 10. Output schema

`results/experiment_results.json` has two top-level keys.

### `meta`

`tau`, `impact_profile`, `objective_weights`, `penalty`, `objective`,
`qaoa_p`, `qaoa_shots`, `qaoa_maxiter`, `qaoa_seeds`, `sa_seeds`,
`near_optimal_tolerance`, and an `environment` object with `timestamp_utc`,
`platform`, `machine`, `processor`, `cpu_count`, `ram_gb`, `python_version` and
the exact `packages` versions.

### `instances`

Keyed by `n{n}_K{K}`, one entry per benchmark size:

```text
{
  "n": int,
  "K": int,
  "qubo_unpenalised": [[...]],        // Q0 used to score every solver
  "exact":   {"x", "F0", "metrics", "feasible_count", "time"},
  "ortools": {"x", "F0", "status", "proven_optimal", "time"},
  "greedy":  {"x", "F0", "gap", "metrics", "time"},
  "sa": {
    "runs": [{"seed", "x", "F0", "gap", "metrics"}],
    "summary": {"count", "median_gap", "best_gap", "worst_gap", "iqr_gap"},
    "time": float
  },
  "qaoa": {
    "runs": [{
      "seed", "feasible_run", "x", "F0", "gap", "metrics",
      "modal_x", "modal_F0", "modal_gap", "modal_probability",
      "mass_feasible", "mass_optimal", "mass_near_optimal",
      "params", "objective", "n_evaluations",
      "circuit_depth", "circuit_ops", "counts_top",
      "time_optimisation", "time_sampling"
    }],
    "summary": {
      "count", "median_gap", "best_gap", "worst_gap", "iqr_gap",
      "feasible_runs", "total_runs",
      "optimum_hit_rate", "near_optimal_hit_rate",
      "median_mass_optimal", "median_mass_feasible"
    },
    "time": float
  }
}
```

`metrics` is the `portfolio_metrics` dictionary (`B`, `D`, `C`, `F0`, `TCI`,
`TGI`, `burden_mean`) computed at full precision. `F0` and `gap` at the solver
level always refer to the quantised `Q0`, as required by the protocol.

`results/qaoa_probe.json` stores the evidence of §8.3 (mapping error, expectation
comparison, Aer result, penalty consistency, timing, manual-circuit comparison).

Anything under `results/superseded_2026-10-24/` or
`results/superseded_2026-10-26/` is invalid for reporting. Only
`results/experiment_results.json` from the corrected run is authoritative.

---

## 11. Known limitations

- **The control-order correction invalidated the preliminary run.** The first
  execution of the current campaign truncated `RAW_A` before applying the frozen
  inclusion order, so its `n=6` instance was C1–C6 rather than
  C2, C16, C1, C4, C9, C13. The corrected run is the only one reported.
  `tests/test_control_order.py` checks the permutation, the prefix and the
  alignment of `rho` with the scenario identifiers.
- **Archive hashes are verified in the current copy.** Both `.tar.xz` archives
  and both extracted CSVs are present under `data/raw/` and match the recorded
  SHA-256 values. A copy that contains only the extracted CSVs can still verify
  the latter, but cannot re-verify the archives.
- **n = 14 duplicates n = 12.** The optimal portfolio uses the same five
  controls and completely ignores the two extra available controls. It is a
  legitimate result and should be reported as such, not silently dropped.
- **No hardware and no noise model.** QAOA runs on the noiseless Aer statevector
  simulator (for optimisation read-out) and Aer sampling (for evaluation). No
  quantum advantage is claimed.
- **The frozen SA schedule is not scaled to `F0`.** `T0 = 1.0` is two orders of
  magnitude above the typical objective change (`|F0|` is `1e-2` to `2e-1`), so
  the annealing chain is effectively random at the start and can end in a poor
  local optimum. The primary run shows this clearly at n = 6: 13 of 30 seeds
  reach the optimum, while the other 17 stop at the same local portfolio, with
  a median relative gap of 104.22 but a median absolute difference of only
  0.051589. The schedule is kept exactly as frozen and the effect is reported
  rather than corrected.
- **Exact optimum ties.** Some instances admit more than one optimal portfolio.
  Both exact solvers return the lexicographically smallest one; QAOA is scored on
  `F0`, not on matching that particular vector.
- **Statevector memory at n = 16.** The state has 65,536 amplitudes, which is
  fine on the reference machine but is the practical ceiling of this approach.
- **Sensitivity analyses are pending.** `run_risk_compiler.py` is not yet
  parameterised for `tau in {0.95, 0.99, 0.995}` or the `role` impact profile;
  `p = 2`, weight variants and `K_LOW`/`K_HIGH` are not run yet. The primary
  campaign and its figures are complete; sensitivity results must not be
  inferred from the primary JSON.
- **The manuscript results fragment is maintained at the project root.**
  `../RESULTS.md` contains the corrected Section 7 text and tables. The
  methodological benchmark schematic is generated by
  `scripts/make_fig2_benchmark.py` into `../Fig2_AURORAQ_Benchmark.pdf`.
- **Results file is overwritten.** `experiment_results.json` is replaced on each
  run. Keep a copy of any result set that is going to be reported.
- **No git repository.** The working copy is synchronised through a cloud folder,
  so changes are not version-controlled by git.

---

## 12. Citation

If you use this code or the results it produces, please cite the AURORA-Q paper
as specified in `AURORA-Q.tex`. The experimental protocol corresponds to Section
6 and Appendix A; the frozen parameters are reproduced in
[§5](#5-frozen-configuration).
