# Experimento AURORA-Q: reproducción con DataSense CIC IIoT 2025

Este directorio contiene la implementación del protocolo experimental congelado
en la Sección 6 y el Apéndice A de `AURORA-Q.tex`: un compilador de riesgos sobre
el dataset DataSense CIC IIoT 2025, un objetivo de portafolio binario con
restricción de cardinalidad y una comparación de resolutores (enumeración
exhaustiva, CP-SAT, voraz, recocido simulado y QAOA de puertas con p = 1).

> **Aviso — leer antes de reportar cualquier resultado.**
>
> - `results/superseded_2026-10-24/` contiene la salida de la primera ejecución.
>   Se conserva solo por trazabilidad y **no debe reportarse**: aquella ejecución
>   minimizaba un QUBO cuyos coeficientes de solapamiento, carga y penalización no
>   coincidían con el manuscrito (véase
>   `results/superseded_2026-10-24/NOTE.md`).
> - `results/superseded_2026-10-26/` contiene la ejecución preliminar de la
>   campaña actual y tampoco es válida: la matriz de aplicabilidad se truncaba
>   antes de aplicar el orden congelado de controles, de modo que los prefijos
>   anidados eran incorrectos. La ejecución corregida es la de
>   `results/experiment_results.json`; `tests/test_control_order.py` comprueba la
>   permutación y el orden de truncado.
> - `src/solvers/qaoa_solver_manual.py` es una implementación de referencia
>   retirada. Sus fases actúan sobre variables de espín en lugar de variables
>   binarias, por lo que no optimiza `x^T Q x`. **No debe usarse** para producir
>   resultados. El resolutor QAOA reportado es `src/solvers/qaoa_solver.py`.
> - `archive/` guarda scripts ad-hoc de la primera sesión. Nada de ahí forma parte
>   del protocolo.

## Índice

1. [Descripción general](#1-descripción-general)
2. [Requisitos y entorno](#2-requisitos-y-entorno)
3. [Estructura del repositorio](#3-estructura-del-repositorio)
4. [Datos e instancias procesadas](#4-datos-e-instancias-procesadas)
5. [Configuración congelada](#5-configuración-congelada)
6. [Objetivo y convenciones del QUBO](#6-objetivo-y-convenciones-del-qubo)
7. [Resolutores](#7-resolutores)
8. [Comprobaciones de reproducibilidad](#8-comprobaciones-de-reproducibilidad)
9. [Ejecución del pipeline](#9-ejecución-del-pipeline)
10. [Esquema de salida](#10-esquema-de-salida)
11. [Limitaciones conocidas](#11-limitaciones-conocidas)
12. [Cita](#12-cita)

> All Mermaid diagrams use English labels so that both documents share the same
> source. They render natively on GitHub and GitLab; VS Code requires the
> *Markdown Preview Mermaid Support* extension.

---

## 1. Descripción general

AURORA-Q selecciona un portafolio de controles de seguridad para un banco de
pruebas IIoT. El pipeline tiene cuatro etapas:

1. **Compilación de riesgos.** Los indicadores clave de riesgo (KRI) por
   dispositivo se comparan con cuantiles benignos específicos del dispositivo en
   un umbral `tau`, se agregan en los 21 escenarios de riesgo R1–R21 y se
   normalizan en factores de riesgo `rho_i` que suman 1.
2. **Objetivo de portafolio.** La cobertura, el solapamiento por pares y la carga
   media de implementación se combinan en `F0(x)`, con una restricción exacta de
   cardinalidad (exactamente `K` controles de los primeros `n`).
3. **Construcción del QUBO.** `F0` se escribe como forma cuadrática simétrica
   `Q0`, y la restricción de cardinalidad se añade como penalización
   `P (sum x - K)^2` para obtener la matriz `Q` que minimiza el circuito cuántico.
4. **Comparación de resolutores.** La enumeración exhaustiva y OR-Tools CP-SAT
   proporcionan el óptimo exacto en todas las tallas; el voraz y el recocido
   simulado aportan heurísticas clásicas; QAOA (p = 1) se simula con Qiskit Aer,
   usando el valor esperado del vector de estado para optimizar los ángulos y
   muestreo con shots para la evaluación final.

Las tallas del benchmark son `n en {6, 8, 10, 12, 14, 16}` con capacidades
`K en {2, 3, 4, 5, 5, 6}`. El óptimo está establecido para las seis tallas
(hasta n = 16), de modo que cada gap se mide contra un valor exacto demostrado.

No se reclama ventaja cuántica: las ejecuciones cuánticas son simulaciones sin
ruido y sirven para comprobar la corrección de la formulación y la calidad de las
soluciones.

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

## 2. Requisitos y entorno

El entorno de referencia es el fijado en la Sección 6.13 del manuscrito:

| Paquete | Versión |
|---|---|
| Python | 3.12.15 |
| `qiskit` | 2.5.1 |
| `qiskit-aer` | 0.17.2 |
| `numpy` | 2.5.1 |
| `pandas` | 3.0.5 |
| `scipy` | 1.18.0 |
| `ortools` | 9.15.6755 |
| `matplotlib` | 3.11.1 |

`requirements-frozen.txt` es el `pip freeze` exacto de ese entorno, incluidas las
dependencias transitivas.

### Creación del entorno

Sirve cualquier instalación de Python 3.12. En macOS con Homebrew:

```bash
brew install python@3.12
/opt/homebrew/bin/python3.12 -m venv ~/.venvs/aurora-q
~/.venvs/aurora-q/bin/pip install -r requirements-frozen.txt
~/.venvs/aurora-q/bin/python scripts/check_env.py
```

Con `pyenv` o `conda`, crear un entorno 3.12 e instalar el mismo fichero:

```bash
pyenv install 3.12.15
pyenv virtualenv 3.12.15 aurora-q
pyenv activate aurora-q
pip install -r requirements-frozen.txt
python scripts/check_env.py
```

El entorno virtual se mantiene deliberadamente **fuera** del directorio del
proyecto. Este puede vivir en una carpeta sincronizada en la nube, y varios miles
de ficheros pequeños dentro de un entorno virtual provocan sincronizaciones
lentas o conflictivas. Los CSV crudos de DataSense sí se guardan en el proyecto
porque son entradas.

### Verificación del entorno

`scripts/check_env.py` imprime la versión de Python, cada paquete fijado y los
metadatos de ejecución que se registran con los resultados (plataforma, número de
CPUs, RAM, versiones exactas). Termina con estado 1 si alguna versión fijada
difiere.

`scripts/check_env.py --hashes` verifica además las entradas crudas; véase
[§4](#4-datos-e-instancias-procesadas) para saber qué cubren los hashes.

---

## 3. Estructura del repositorio

```text
experiment/
├── README.md                     # Documentación en inglés (misma estructura)
├── LEEME.md                      # Este archivo (español)
├── requirements-frozen.txt       # pip freeze exacto del entorno de referencia
│
├── scripts/
│   ├── check_env.py              # Verificación estricta de versiones y hashes
│   ├── run_risk_compiler.py      # Regenera data/processed desde los CSV crudos
│   ├── run_experiment.py         # Experimento principal (escribe experiment_results.json)
│   ├── verify_exact.py           # Exhaustivo vs CP-SAT vs mínimo penalizado
│   ├── qaoa_ansatz_probe.py      # Evidencia de mapeo/expectativa/Aer/tiempos de QAOA
│   ├── make_fig2_benchmark.py    # Genera ../Fig2_AURORAQ_Benchmark.pdf
│   └── make_results_plots.py     # Genera results/plots/*.pdf listos para LaTeX desde los JSON congelados
│
├── src/
│   ├── optimization/
│   │   ├── controls.py           # 16 controles, orden congelado, K_main/K_low/K_high
│   │   ├── mapping.py            # Matriz de aplicabilidad A (R1–R21 × C1–C16)
│   │   └── qubo_builder.py       # Q0, Q, métricas de portafolio (F0, TCI, TGI)
│   ├── risk_compiler/
│   │   └── kri_calculator.py     # KRIs, cuantiles tau, R1–R21, normalización de rho
│   ├── solvers/
│   │   ├── exhaustive.py         # Enumeración de los C(n,K) portafolios
│   │   ├── ortools_solver.py     # Referencia exacta CP-SAT (linealización z_ij)
│   │   ├── greedy.py             # Selección incremental voraz
│   │   ├── sa.py                 # Recocido simulado (vecindario de intercambio)
│   │   ├── qaoa_solver.py        # QAOA p=1 con QAOAAnsatz (resolutor reportado)
│   │   └── qaoa_solver_manual.py # Copia de referencia RETIRADA — no usar
│   └── utils/
│       ├── config.py             # Rutas, hashes, pesos, semillas, valores de K
│       ├── environment.py        # Metadatos de ejecución para los resultados
│       └── mappings.py           # Mapa dispositivo→activo y catálogo R1–R21
│
├── data/
│   ├── raw/                      # Archivos .tar.xz originales y CSV extraídos
│   └── processed/
│       ├── kri_device_details_tau99.csv
│       └── risk_scenarios_tau99_neutral.csv
│
├── results/
│   ├── experiment_results.json   # Salida primaria corregida (autoritativa)
│   ├── qaoa_probe.json           # Evidencia de la implementación de QAOA
│   ├── run_2026-10-26.log        # Log de consola de la campaña corregida
│   ├── plots/                    # Ocho PDF en inglés para LaTeX (6 resultados + marco + grafo Q0)
│   ├── superseded_2026-10-24/    # Primera ejecución — solo trazabilidad, no reportar
│   └── superseded_2026-10-26/    # Ejecución previa a la corrección — no reportar
│
├── tests/
│   └── test_control_order.py     # Regresión del prefijo congelado
│
└── archive/                      # Scripts ad-hoc, logs y docs antiguos
```

---

## 4. Datos e instancias procesadas

### Entradas crudas

Los dos ficheros crudos son las muestras procesadas a 1 segundo de DataSense CIC
IIoT 2025:

- `attack_samples_1sec.csv` (unos 724 MB)
- `benign_samples_1sec.csv` (unos 93 MB)

Los resuelve `src/utils/config.py::raw_file`, que busca primero en `data/raw/` y
después en la raíz del paquete. Así se admiten tanto una disposición ordenada en
`data/raw/` como una disposición plana con los ficheros en `experiment/`. En la
copia reportada los cuatro ficheros (los dos comprimidos y los dos CSV extraídos)
están bajo `data/raw/`.

### Alcance de los hashes (importante)

Los SHA-256 publicados en el Apéndice A identifican los **archivos descargados**
`attack_samples_1sec.csv.tar.xz` y `benign_samples_1sec.csv.tar.xz`:

```text
attack_samples_1sec.csv.tar.xz
  bad2b718c3575c3b673255abf8dc2e18e9c16eba1e56a0f6fda91f97f5cf3c4c

benign_samples_1sec.csv.tar.xz
  1465fee335e433fdfaf92bba48088f83dfb6d529f786377cd547967bdabbbe44
```

En esta copia de trabajo están tanto los archivos comprimidos originales como
los CSV extraídos, bajo `data/raw/`. El SHA-256 de los ficheros extraídos que
consume realmente el compilador se registra por separado en
`src/utils/config.py`:

```text
attack_samples_1sec.csv
  10beb6300276efb6ea61689663f45fa3944e835ec994259aa9cd4b169c98de18

benign_samples_1sec.csv
  32d75dd79a8a437b54c2f7112c8c1e9ffd9116f12516226c30e5714da0ae4db7
```

En la ejecución reportada, `check_env.py --hashes` devuelve `OK` para los dos
archivos comprimidos y para los dos CSV extraídos. Si se elimina un archivo
comprimido, el script imprime `NOT AVAILABLE` para él y sigue verificando los
CSV; nunca presenta como verificado un archivo que no está presente.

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

### Instancias procesadas

`scripts/run_risk_compiler.py` regenera ambos ficheros procesados a partir de los
CSV crudos:

| Fichero | Granularidad | Columnas |
|---|---|---|
| `data/processed/kri_device_details_tau99.csv` | una fila por par (dispositivo, amenaza) | `device_name`, `threat`, `asset`, `kri_v`, `kri_s`, `kri_d`, `e_device`, `n_windows` |
| `data/processed/risk_scenarios_tau99_neutral.csv` | una fila por escenario R1–R21 | `risk_id`, `threat`, `asset`, `evidence`, `impact`, `risk_raw`, `devices`, `rho` |

Definiciones de los KRI (Sección 5 del manuscrito):

- `KRI^V` es la fracción de ventanas de ataque cuyo número de paquetes supera el
  cuantil `tau` benigno específico del dispositivo para
  `network_packets_all_count`.
- `KRI^S` promedia, sobre las ventanas de ataque, el indicador de que **al menos
  una** característica estructural (`ports`, `ips`, `protocols`) supera su
  cuantil `tau` benigno.
- `KRI^D` es análogo para las características disruptivas
  (`fragmentation-score`, `syn_count`, `rst_count`).
- `e_device = (KRI^V + KRI^S + KRI^D) / 3`.

Los escenarios se agregan por (clase de activo, familia de amenaza) usando el
catálogo congelado de `src/utils/mappings.py`. El perfil de impacto es `neutral`
(todas las clases de activo con peso 1.0) en la ejecución primaria, y `rho` es
`risk_raw` normalizado para sumar 1.

La convención de nombres para el análisis de sensibilidad es
`risk_scenarios_tau{95,99,995}_{neutral,role}.csv`. Los ficheros ya existen
en `data/processed/` para la campaña ejecutada: `tau95_neutral`, `tau995_neutral`,
`tau99_role`. `run_risk_compiler.py` escribe la instancia primaria (`tau = 0.99`,
`neutral`); la campaña de sensibilidad genera el resto con `scripts/run_sensitivity.py`.
Los resultados de sensibilidad aparecen en `results/sensitivity_results.json` y
en las secciones §13 (`experiment/RESULTADOS.md`) y §7.5 (`RESULTS.md`).

---

## 5. Configuración congelada

Todos los valores proceden de la Sección 6 y el Apéndice A y no deben ajustarse
después de ver los resultados.

| Elemento | Valor | Dónde |
|---|---|---|
| Umbral de riesgo | `tau = 0.99` | `run_risk_compiler.py`, artículo §6 |
| Perfil de impacto | `neutral` (todo 1.0) | `run_risk_compiler.py` |
| Pesos del objetivo | `(w1, w2, w3) = (0.60, 0.25, 0.15)` | `OBJ_WEIGHTS_MAIN` |
| Pesos sensibilidad 1 | `(0.75, 0.15, 0.10)` (cobertura dominante) | `OBJ_WEIGHTS_SENS1` (ejecutados) |
| Pesos sensibilidad 2 | `(0.50, 0.25, 0.25)` (equilibrado) | `OBJ_WEIGHTS_SENS2` (ejecutados) |
| Penalización | `P = 2.0` | `PENALTY` |
| Precisión de coeficientes | 6 decimales | `QUBO_PRECISION` |
| Capacidades | `K_main = {6:2, 8:3, 10:4, 12:5, 14:5, 16:6}` | `K_MAIN` |
| Variantes de capacidad baja/alta | `K_LOW`, `K_HIGH` | `controls.py` |
| Controles | 16, orden `C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12, C15, C11` | `CONTROL_ORDER` |
| Profundidad QAOA | `p = 1` | artículo §6 |
| Shots QAOA | 1.024 | artículo §6 |
| Optimizador QAOA | COBYLA, `maxiter = 100`, `tol = 1e-3` | `qaoa_solver.py` |
| Semillas QAOA | `260813 … 260822` (10 semillas) | `QAOA_SEEDS` |
| Semillas SA | `261813 … 261842` (30 semillas) | `SA_SEEDS` |
| Tolerancia casi-óptima | 1 % de gap relativo | `NEAR_OPT_TOL` |

Un benchmark de talla `n` usa las primeras `n` entradas de `CONTROL_ORDER`; los
controles fuera de ese prefijo se fijan a cero. Por eso n = 6 no es "seis
controles cualesquiera", sino los seis primeros del orden congelado.

---

## 6. Objetivo y convenciones del QUBO

Para un vector binario `x` y un benchmark de talla `n` con capacidad `K`:

```text
B(x) = sum_j b_j x_j
D(x) = (2 / (K(K-1))) * sum_{j<k} d_jk x_j x_k
C(x) = (1 / K) * sum_j c_j x_j
F0(x) = -w1 B(x) + w2 D(x) + w3 C(x)
```

`b_j` es el beneficio de cobertura del control `j` (`M^T rho`, con `M` la matriz
de aplicabilidad normalizada por filas), `d_jk` es el solapamiento ponderado tipo
Jaccard, `c_j = burden_j / 4`, y `TCI = B`, `TGI = 1 - B`, `burden_mean = C`.

### Matriz sin penalizar `Q0`

`QUBOBuilder.build_unpenalised_qubo(n, K)` devuelve la matriz simétrica que se usa
para todo lo que se reporta:

```text
Q0[j, j] = -w1 b_j + (w3 / K) c_j
Q0[j, k] = w2 / (K (K - 1)) * d_jk      (j < k, simétrica)
```

Como la energía se lee como `x^T Q0 x`, cada entrada fuera de la diagonal se
cuenta dos veces. Por eso el coeficiente de par se divide por dos respecto a la
forma de conteo único de `D(x)`. Para todo portafolio factible,

```text
x^T Q0 x = F0(x)
```

salvo la cuantización a seis decimales de los coeficientes (error máximo
observado `2.5e-06` en n = 8 y `6.0e-06` en n = 16). Esta invariante es lo
primero que hay que comprobar si se modifica el código; la primera implementación
la incumplía.

### Matriz penalizada `Q`

`QUBOBuilder.build_qubo(n, K)` añade la penalización de cardinalidad:

```text
F_Q(x) = F0(x) + P (sum_j x_j - K)^2
Q[j, j] = Q0[j, j] + P (1 - 2K)
Q[j, k] = Q0[j, k] + P              (j < k, simétrica)
```

La constante aditiva `P K^2` se omite porque no cambia el argmin. En
consecuencia, sobre el conjunto factible,

```text
x^T Q x = F0(x) - P K^2
```

y el mínimo de `x^T Q x` sobre los `2^n` vectores debe alcanzarse en un portafolio
factible. `verify_exact.py` comprueba exactamente esto.

### Mapeo a Ising y linealización CP-SAT

Ambos siguen la misma convención simétrica:

- **QAOA:** `x_i = (1 - Z_i) / 2`, conservando el término identidad para que
  `<x|H|x> = x^T Q x`. Un par `(i, j)` contribuye `2 Q_ij x_i x_j`, de ahí el
  factor 2 en `qubo_to_ising`. Las etiquetas de Qiskit son `q_{n-1}...q_0`, así
  que el qubit `i` ocupa la posición `n-1-i` de la etiqueta y el bit `i` del
  índice del estado base.
- **CP-SAT:** cada par recibe una auxiliar `z_ij` con `z_ij = x_i x_j` y
  coeficiente `2 Q_ij`, y todos los coeficientes se multiplican por `10^6` para
  obtener un objetivo entero.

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

## 7. Resolutores

Todos los resolutores se evalúan sobre `Q0`. `Q` se usa solo donde la restricción
de cardinalidad debe estar representada en el paisaje de energía (QAOA).

| Resolutor | Fichero | Qué hace | Qué registra |
|---|---|---|---|
| Exhaustivo | `exhaustive.py` | Enumera los `C(n,K)` portafolios factibles | `x`, `F0`, número de factibles, tiempo |
| OR-Tools CP-SAT | `ortools_solver.py` | Modelo entero exacto con `z_ij`, `sum x = K`, escala `10^6` | `x`, `F0`, estado, optimalidad demostrada, tiempo |
| Voraz | `greedy.py` | `K` selecciones incrementales minimizando `x^T Q0 x` | `x`, `F0`, gap, métricas, tiempo |
| Recocido simulado | `sa.py` | Metropolis de intercambio simple sobre portafolios de talla fija, `T0 = 1`, `Tmin = 1e-3`, 200 niveles, `10n` propuestas por nivel, 30 semillas | por semilla `x`, `F0`, gap, métricas; mediana/mejor/peor/IQR del gap |
| QAOA (p = 1) | `qaoa_solver.py` | `QAOAAnsatz(cost_operator=H, reps=1, flatten=True)`, COBYLA sobre la expectativa del vector de estado, muestreo Aer con 1.024 shots, 10 semillas | por semilla `x`, `F0`, gap, masas, portafolio modal, parámetros, evaluaciones, profundidad, `counts_top` |

Ambos resolutores exactos usan el mismo desempate determinista: entre los
portafolios óptimos, el vector de bits lexicográficamente menor (`x_0` como bit
más significativo). `verify_exact.py` confirma que devuelven el mismo `x` en las
seis tallas.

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

**Nota sobre la escala de temperatura congelada del SA.** El protocolo fija
`T0 = 1.0` y `Tmin = 1e-3` en las mismas unidades que `F0`, pero `|F0|` es del
orden de `1e-2` a `2e-1`. La programación es por tanto muy caliente respecto al
paisaje de energía, y una ejecución puede congelarse en un óptimo local malo. En
n = 6 la mediana del gap relativo sobre las 30 semillas es 104.22 porque
`|F0*|` es solo 0.000495; la mediana de la diferencia absoluta es 0.051589 y 13
de las 30 semillas alcanzan el óptimo. La programación **no** se reescala aquí,
porque sería un cambio post-hoc de un hiperparámetro congelado. El comportamiento
se reporta como propiedad del protocolo.

### Notas de implementación de QAOA

- `flatten=True` es obligatorio. La representación perezosa por defecto mantiene
  una única instrucción opaca `QAOA`; `Statevector` y Aer intentan entonces
  expandirla mediante exponenciación matricial exacta, lo que produce
  `AerError: unknown instruction: QAOA` en Aer y bloquea de hecho la simulación
  con vector de estado en n = 16 (una exponencial de matrices de
  65.536 × 65.536).
- Como el Hamiltoniano de coste es diagonal, la expectativa se calcula de forma
  exacta como el producto escalar entre las probabilidades del vector de estado y
  el vector precalculado de energías penalizadas. El circuito sigue siendo el
  circuito QAOA completo; solo la lectura está vectorizada. En n = 16 una
  evaluación tarda unos 0,05 s.
- Las métricas por semilla incluyen la masa de probabilidad sobre portafolios
  factibles, sobre óptimos (`|gap| <= 1e-9`) y sobre casi-óptimos (`gap <= 1 %`),
  además del portafolio modal y su probabilidad.

### Resolutor manual retirado

`src/solvers/qaoa_solver_manual.py` aplica `rz(2*gamma*Q_ii)` y
`rzz(2*gamma*Q_ij)` directamente, de modo que su fase depende de las variables de
espín `z_i = 1 - 2 x_i` y no de las variables binarias `x_i`. Por tanto no
implementa `exp(-i gamma x^T Q x)`. El fichero se conserva por trazabilidad y su
docstring avisa; ningún script activo lo importa.

---

## 8. Comprobaciones de reproducibilidad

Ejecutar desde `experiment/` antes de fiarse de cualquier resultado.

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

### 8.1 Entorno

```bash
~/.venvs/aurora-q/bin/python scripts/check_env.py
```

Se espera `OK` en Python 3.12.x y en los siete paquetes fijados, seguido del
bloque de metadatos de ejecución. Estado de salida 0.

### 8.2 Referencias exactas y consistencia de la penalización

```bash
~/.venvs/aurora-q/bin/python scripts/verify_exact.py
```

Salida esperada (los valores son el `F0` cuantizado):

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

Esto demuestra tres cosas a la vez: los dos resolutores exactos coinciden,
devuelven el mismo portafolio, y el mínimo penalizado es factible e igual a
`min x^T Q0 x - P K^2`.

### 8.3 Evidencia de la implementación de QAOA

```bash
~/.venvs/aurora-q/bin/python scripts/qaoa_ansatz_probe.py
```

El script comprueba e imprime:

- `max |x^T Q0 x - F0(x)|` sobre portafolios factibles aleatorios (solo
  cuantización);
- `max |x^T Q x - <x|H|x>|` sobre los `2^n` estados base (esperado `~1e-14`);
- `<H>` del ansatz frente a enumeración por fuerza bruta (esperado `~1e-15`);
- muestreo con Aer del circuito aplanado;
- el mínimo penalizado frente al mínimo factible;
- el circuito manual retirado frente al mismo objetivo QUBO con ángulos iguales;
- ejecuciones extremo a extremo en n = 8 con las semillas primarias y el coste
  por evaluación en n = 8 y n = 16.

El informe se escribe en `results/qaoa_probe.json`.

### 8.4 Óptimos esperados

Métricas a precisión completa de los portafolios óptimos (el `F0` cuantizado
difiere como máximo en `6e-6`):

| n | K | F0 (cuantizado) | TCI | TGI | Carga media | Todos los portafolios óptimos |
|---|---|---|---|---|---|---|
| 6 | 2 | −0.000495 | 0.175708 | 0.824292 | 0.625 | C2, C13; C16, C13 |
| 8 | 3 | −0.027873 | 0.329069 | 0.670931 | 0.583 | C2, C9, C3; C16, C9, C3 |
| 10 | 4 | −0.082049 | 0.497256 | 0.502744 | 0.625 | C2, C16, C9, C3 |
| 12 | 5 | −0.146817 | 0.665442 | 0.334558 | 0.700 | C2, C16, C1, C9, C3; C2, C16, C4, C9, C3 |
| 14 | 5 | −0.146817 | 0.665442 | 0.334558 | 0.700 | C2, C16, C1, C9, C3; C2, C16, C4, C9, C3 |
| 16 | 6 | −0.223443 | 0.833628 | 0.166372 | 0.750 | C2, C16, C1, C4, C9, C3 |

n = 14 tiene el mismo óptimo que n = 12 porque los dos controles adicionales
(C6 y C12) nunca se seleccionan y `K` sigue siendo cinco. En n = 16 la capacidad
sube a seis y el óptimo añade C1, lo que eleva el TCI exactamente en
`b_C1 = 0.168186`.

---

## 9. Ejecución del pipeline

Desde el directorio `experiment/`:

```bash
# 0. Verificar el entorno congelado
~/.venvs/aurora-q/bin/python scripts/check_env.py --hashes

# 1. Regenerar las instancias procesadas (solo si cambian los CSV crudos)
~/.venvs/aurora-q/bin/python scripts/run_risk_compiler.py

# 2. Ejecutar las seis tallas del benchmark (añadir --plots para generar las figuras al final)
~/.venvs/aurora-q/bin/python scripts/run_experiment.py

# 3. Verificar las referencias exactas tras cualquier cambio en el objetivo
~/.venvs/aurora-q/bin/python scripts/verify_exact.py

# 4. Generar las figuras comparativas de forma independiente desde los JSON congelados
~/.venvs/aurora-q/bin/python scripts/make_results_plots.py
```

`make_results_plots.py` lee únicamente `results/experiment_results.json` y
`results/sensitivity_results.json` (imprime rutas y hashes SHA-256) y escribe
ocho figuras independientes en inglés, listas para LaTeX, en `results/plots/`,
como PDF vectorial (`pdf.fonttype = 42`, `bbox_inches = 'tight'`): seis
comparativas (~6.6 × 4.0 in; más alto el panel de sensibilidad),
`07_auroraq_framework.pdf` (esquema de la Sección 3) y
`08_qubo_coupling_graph.pdf` (grafo clásico de acoplamiento de $Q_0$ para
$n=16$, construido solo desde la matriz congelada, no un embedding QPU). No
ejecuta ningún solver. Las figuras de QAOA se etiquetan como simulación clásica
ideal (Qiskit Aer/statevector), no QPU. Por defecto usa `--latex-clean` (sin títulos ni
pies: van en el `\caption` de LaTeX); `--with-chrome` añade el modo anotado y
`--format pdf,png` (o `--png-preview`) añade PNG de revisión a ≥ 300 dpi.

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

`run_experiment.py` escribe `results/experiment_results.json` después de cada
talla, de modo que una ejecución interrumpida conserva las instancias
terminadas. La ejecución completa tarda unos minutos en la máquina de
referencia (QAOA en n = 16 tarda unos 0,05 s por evaluación y unos segundos por
semilla).

El runner cubre por ahora solo las seis instancias primarias. Las ejecuciones de
sensibilidad (umbrales y perfiles de impacto, variantes de pesos, `p = 2`,
`K_LOW`/`K_HIGH`) ejecutadas con `scripts/run_sensitivity.py`; resultados en
`results/sensitivity_results.json`. Los scripts de análisis se centran en
renderizar las secciones de resultados.

---

## 10. Esquema de salida

`results/experiment_results.json` tiene dos claves de primer nivel.

### `meta`

`tau`, `impact_profile`, `objective_weights`, `penalty`, `objective`, `qaoa_p`,
`qaoa_shots`, `qaoa_maxiter`, `qaoa_seeds`, `sa_seeds`,
`near_optimal_tolerance`, y un objeto `environment` con `timestamp_utc`,
`platform`, `machine`, `processor`, `cpu_count`, `ram_gb`, `python_version` y
las versiones exactas de `packages`.

### `instances`

Con claves `n{n}_K{K}`, una entrada por talla:

```text
{
  "n": int,
  "K": int,
  "qubo_unpenalised": [[...]],        // Q0 usado para puntuar a todos los resolutores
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

`metrics` es el diccionario de `portfolio_metrics` (`B`, `D`, `C`, `F0`, `TCI`,
`TGI`, `burden_mean`) calculado a precisión completa. `F0` y `gap` a nivel de
resolutor se refieren siempre al `Q0` cuantizado, como exige el protocolo.

`results/qaoa_probe.json` guarda la evidencia de §8.3 (error de mapeo, comparación
de expectativas, resultado de Aer, consistencia de la penalización, tiempos y
comparación con el circuito manual).

Todo lo que hay en `results/superseded_2026-10-24/` o
`results/superseded_2026-10-26/` no es válido para reportar. Solo es
autoritativo `results/experiment_results.json` de la ejecución corregida.

---

## 11. Limitaciones conocidas

- **La corrección del orden de controles invalidó la ejecución preliminar.** La
  primera ejecución de la campaña actual truncaba `RAW_A` antes de aplicar el
  orden congelado, así que su instancia n = 6 era C1–C6 en lugar de
  C2, C16, C1, C4, C9, C13. Solo se reporta la ejecución corregida.
  `tests/test_control_order.py` comprueba la permutación, el prefijo y la
  alineación de `rho` con los identificadores de escenario.
- **Los hashes de los archivos comprimidos están verificados en esta copia.**
  Tanto los `.tar.xz` como los CSV extraídos están en `data/raw/` y coinciden con
  los SHA-256 registrados. Una copia que solo contenga los CSV puede verificar
  estos últimos, pero no los archivos comprimidos.
- **n = 14 duplica n = 12.** El portafolio óptimo usa los mismos cinco controles
  e ignora por completo los dos controles adicionales disponibles. Es un
  resultado legítimo y debe reportarse como tal, no eliminarse en silencio.
- **Sin hardware ni modelo de ruido.** QAOA se ejecuta en el simulador de vector
  de estado de Aer sin ruido (para la lectura de la optimización) y en el
  muestreo de Aer (para la evaluación). No se reclama ventaja cuántica.
- **La programación congelada del SA no está escalada a `F0`.** `T0 = 1.0` está
  dos órdenes de magnitud por encima del cambio típico del objetivo (`|F0|` es
  `1e-2` a `2e-1`), así que la cadena de recocido es efectivamente aleatoria al
  principio y puede terminar en un óptimo local malo. La ejecución primaria lo
  muestra en n = 6: 13 de las 30 semillas alcanzan el óptimo y las otras 17 se
  detienen en el mismo portafolio local, con una mediana del gap relativo de
  104.22 pero una mediana de la diferencia absoluta de solo 0.051589. La
  programación se mantiene exactamente como está congelada y el efecto se reporta
  en lugar de corregirse.
- **Empates en el óptimo exacto.** Algunas instancias admiten más de un
  portafolio óptimo. Ambos resolutores exactos devuelven el lexicográficamente
  menor; QAOA se puntúa por `F0`, no por coincidir con ese vector concreto.
- **Memoria del vector de estado en n = 16.** El estado tiene 65.536 amplitudes,
  lo que es viable en la máquina de referencia pero marca el techo práctico de
  este enfoque.
- **Sensibilidades ejecutadas.** `run_sensitivity.py` ejecuta `tau ∈ {0.95, 0.99, 0.995}`, el perfil `role`, pesos `MAIN`/`SENS1`/`SENS2`, `K_LOW`/`MAIN`/`K_HIGH` y QAOA `p = 2`. Los resultados están en `results/sensitivity_results.json`, en `../RESULTS.md` §7.5 y en `RESULTADOS.md` §13. 796-  La campaña primaria y sus figuras están completas; no deben inferirse
  resultados de sensibilidad a partir del JSON primario.
- **El fragmento de resultados del manuscrito está en la raíz del proyecto.**
  `../RESULTS.md` contiene el texto y las tablas corregidas de la Sección 7. La
  figura metodológica se genera con `scripts/make_fig2_benchmark.py` en
  `../Fig2_AURORAQ_Benchmark.pdf`.
- **El fichero de resultados se sobrescribe.** `experiment_results.json` se
  reemplaza en cada ejecución. Conviene conservar una copia de cualquier conjunto
  de resultados que se vaya a reportar.
- **Sin repositorio git.** La copia de trabajo se sincroniza mediante una carpeta
  en la nube, así que los cambios no están versionados con git.

---

## 12. Cita

Si se utiliza este código o los resultados que produce, se ruega citar el
artículo AURORA-Q según se indica en `AURORA-Q.tex`. El protocolo experimental
corresponde a la Sección 6 y al Apéndice A; los parámetros congelados se
reproducen en [§5](#5-configuración-congelada).
