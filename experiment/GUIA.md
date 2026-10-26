# AURORA-Q: guía de la implementación para humanos

**Cómo está construido el experimento, por qué está construido así y cómo tocarlo sin romperlo.**

Esta guía está pensada para que alguien que nunca ha visto este directorio pueda, en una tarde:

1. entender qué se está optimizando y por qué;
2. seguir el recorrido completo de un dato desde el CSV crudo hasta una fila del JSON de resultados;
3. saber qué hace cada archivo y por qué existe;
4. distinguir una decisión de diseño de un accidente histórico;
5. cambiar un parámetro sin invalidar el experimento.

No sustituye a `README.md` (la referencia normativa, en inglés) ni a `LEEME.md` (su espejo en español): los complementa. Aquí el orden es narrativo y el nivel de detalle es deliberadamente excesivo. Si algo de esta guía contradice al manuscrito o a `README.md`, manda el manuscrito; y si contradice al código, manda el código, porque esta guía se escribió leyendo el código y los resultados reales.

- **Versión descrita:** estado del directorio a 26 de octubre de 2026.
- **Resultados citados:** `results/experiment_results.json` y `results/qaoa_probe.json`, ambos de la ejecución corregida del 26 de octubre de 2026 (log en `results/run_2026-10-26.log`). La ejecución preliminar está en `results/superseded_2026-10-26/` y no se usa.
- **Regla de lectura:** la campaña primaria está congelada y ejecutada; las sensibilidades pre-declaradas están ejecutadas en la §13 de `experiment/RESULTADOS.md`.

---

## Índice

0. Cómo leer esta guía
1. El problema, en lenguaje llano
2. Los datos
3. El compilador de riesgo
4. Los controles y su orden congelado
5. De riesgo a QUBO
6. De QUBO a Ising
7. Los cinco solvers
8. El runner
9. Las tres verificaciones
10. Mapa archivo por archivo
11. Decisiones de diseño y trade-offs
12. Un caso completo: n = 6
13. Recetario
14. Malentendidos frecuentes (FAQ)
15. Glosario y estado del proyecto

---

## 0. Cómo leer esta guía

### 0.1 Tres lectores, tres recorridos

| Si eres… | Lee… | Puedes saltarte… |
|---|---|---|
| Revisor o lector del paper | 1, 5, 7, 11, 14 | 10, 13 |
| Alguien que va a ejecutar el código | 0.3, 2, 8, 9, 13 | 6, 11 |
| Alguien que va a modificar el código | todo, en orden | nada |
| Alguien con prisa | 0.4 y 12 | el resto |

### 0.2 Qué es y qué no es esta guía

**Es** una explicación de decisiones: por qué el QUBO se guarda simétrico, por qué el QAOA se construye con `QAOAAnsatz` y no a mano, por qué la annealing parece “rota” en n = 6, por qué hay dos solvers exactos, por qué n = 14 repite el óptimo de n = 12.

**No es** un tutorial de Qiskit, ni de OR-Tools, ni de teoría de QAOA. Cuando una decisión depende de una convención externa (el orden de bits de Qiskit, por ejemplo), se explica lo justo para que no te sorprenda.

### 0.3 Convenciones

- `monospace` = nombre real de archivo, función, variable o comando.
- `F0` es siempre el **valor cuantizado** a seis decimales, salvo que se diga “a precisión completa”.
- “Gap” es el gap **relativo** respecto al óptimo exacto: `(F − F*) / |F*|`. Un gap de `0.05` significa un 5 % por encima del óptimo. Ojo: cuando `F* ≈ 0` el gap relativo se dispara aunque la diferencia absoluta sea minúscula (esto ocurre en n = 6; ver §12.6).
- Los identificadores de código están en inglés; la prosa, en español.
- **Implementado** = existe y se ejecutó para producir los resultados citados. **Pendiente** = está en el manuscrito o en el plan, pero no en el código.

### 0.4 El recorrido en sesenta segundos

1. Dos CSV enormes (tráfico benigno y de ataque, ventanas de 1 segundo) se reducen a **21 escenarios de riesgo** R1–R21, cada uno con un peso `rho` que suma 1.
2. Cada escenario se “cubre” más o menos bien según qué **controles** de seguridad estén activos. Hay 16 controles con un coste (`burden`) de 1 a 4.
3. Elegir `K` controles es un problema combinatorio. Se escribe como un **QUBO**: una matriz `Q0` tal que `xᵀQ0x = F0(x)` para todo portafolio factible.
4. Para QAOA se añade una **penalización** de cardinalidad, `Q = Q0 + P(Σx − K)²`, y se convierte `Q` en un **Hamiltoniano de Ising** diagonal.
5. Se resuelven seis tamaños (`n = 6, 8, 10, 12, 14, 16`) con cinco métodos: enumeración exhaustiva, CP-SAT, greedy, simulated annealing y QAOA con `p = 1`.
6. Los dos exactos deben coincidir; si no, el runner **aborta**. Todos los solvers se puntúan sobre el mismo `Q0`.
7. El resultado se guarda en `results/experiment_results.json` tras cada tamaño, de modo que una interrupción no pierde lo ya hecho.

La figura del pipeline completo:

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

### 0.5 La regla de oro

Los hiperparámetros (`tau`, pesos, `P`, `K`, semillas, `p`, número de shots) están **congelados** en el protocolo (sección 6 y apéndice A del manuscrito). La regla operativa es:

> Si un resultado no te gusta, no cambies el parámetro: cambia el análisis o reporta el resultado tal cual.

Esto no es purismo. Un experimento computacional sólo es defendible si el espacio de decisiones se fijó antes de ver los números. El caso más incómodo es la temperatura inicial de SA (§7.5): está mal escalada para este orden de magnitud, y aun así **no se toca**; se reporta como propiedad del protocolo.

---

## 1. El problema, en lenguaje llano

### 1.1 La historia

Tienes una red IoT industrial con 38 dispositivos: routers y switches, un broker MQTT, sensores de vibración y temperatura, cámaras IP, regletas inteligentes. Tienes evidencia de tráfico real, benigno y malicioso, en ventanas de un segundo.

Quieres decidir **qué controles de seguridad implantar**. No puedes ponerlos todos: cada control tiene un coste operativo. Y no basta con elegir los que “cubren más”: si dos controles cubren exactamente los mismos escenarios, poner los dos es desperdiciar presupuesto. Además, un control caro que cubre poco puede no compensar.

Formalmente eliges un subconjunto de tamaño exactamente `K` de un catálogo de 16 controles, minimizando

```text
F0(x) = − w1 · B(x)  +  w2 · D(x)  +  w3 · C(x)
        └ cobertura ┘   └ solape ┘    └ carga ┘
```

donde:

- **B** (benefit) es la cobertura ponderada de riesgo que aportan los controles elegidos. Cuanto mayor, mejor; por eso lleva signo negativo.
- **D** (duplication) es el solape medio entre pares de controles elegidos. Cuanto mayor, más redundancia; por eso penaliza.
- **C** (cost) es la carga media de los controles elegidos. Cuanto mayor, más caro; por eso penaliza.

Minimizar `F0` es, por tanto, “mucha cobertura, poco solape, poca carga”. Los pesos son `(0.60, 0.25, 0.15)`: la cobertura manda, el solape importa, la carga desempata.

### 1.2 Por qué esto es un problema “cuántico” (y por qué da igual)

El número de portafolios factibles es `C(n, K)`: 15 para n = 6, 8 008 para n = 16. Es diminuto. Cualquier portátil enumera n = 16 en milisegundos, y de hecho el experimento lo hace para tener la referencia exacta.

El interés no es la dificultad computacional de este tamaño, sino **la formulación**: un problema de selección con restricción de cardinalidad se escribe como QUBO, y un QUBO se convierte en un Hamiltoniano de Ising que una QAOA puede, en principio, minimizar. El benchmark sirve para estudiar cómo se degrada QAOA al crecer `n`, no para batir un récord.

Conviene decirlo explícitamente porque es la fuente de muchos malentendidos: **aquí no se reclama ventaja cuántica**. A n = 16, CP-SAT tarda 17 ms y QAOA tarda 12,6 s *en un simulador sin ruido*. La comparación relevante es de calidad de solución y de escalado, no de tiempo.

### 1.3 Las tres capas del problema

| Capa | Pregunta | Dónde vive |
|---|---|---|
| Evidencia | ¿Qué riesgo hay y cuánto pesa cada escenario? | `src/risk_compiler/`, `data/processed/` |
| Formulación | ¿Cómo se convierte eso en una función de `x`? | `src/optimization/` |
| Resolución | ¿Quién encuentra el mínimo y con qué calidad? | `src/solvers/`, `scripts/run_experiment.py` |

Cada capa tiene su propio contrato. La evidencia produce un `rho` que suma 1. La formulación produce una matriz cuya energía es exactamente `F0` sobre el conjunto factible. La resolución produce vectores `x` que se puntúan **con la misma matriz** para todos.

### 1.4 Vocabulario mínimo

| Término | Significado operativo |
|---|---|
| Control | Una medida de seguridad del catálogo (p. ej. C2, firewall/ACL) |
| Portafolio | Vector binario `x ∈ {0,1}ⁿ`; `x_j = 1` si el control `j` está activo |
| Factible | Portafolio con exactamente `K` unos |
| Instancia | Par `(n, K)`; hay seis en el benchmark principal |
| `Q0` | Matriz simétrica del QUBO sin penalización; `xᵀQ0x = F0(x)` |
| `Q` | `Q0` más la penalización de cardinalidad; sólo la usa QAOA |
| Gap | `(F − F*) / abs(F*)`; 0 es óptimo |
| Semilla | Entero que fija la inicialización aleatoria de SA o QAOA |
| `rho` | Peso normalizado de cada escenario de riesgo; suma 1 |

### 1.5 Un detalle que confunde al principio: `F0` puede ser negativo

`F0` no es una probabilidad ni un riesgo absoluto: es una **función de coste** con pesos que suman 1 y signos elegidos para que “mejor” sea “más pequeño”. Un `F0` negativo significa que la cobertura compensa de sobra el solape y la carga. En la ejecución corregida los seis óptimos tienen `F0` negativo, pero el de n = 6 es casi cero (`−0.000495`): con sólo dos controles y ese reparto de riesgo, la cobertura obtenida apenas compensa el coste. Cerca de cero, el **gap relativo** se vuelve inestable y hay que acompañarlo siempre de la diferencia absoluta.

No hay nada roto: es la misma escala en los seis tamaños, y por eso se pueden comparar entre sí (con cuidado, porque `K` y `n` cambian).

---

## 2. Los datos

### 2.1 Los dos ficheros crudos

| Fichero | Tamaño | Filas | Contenido |
|---|---|---|---|
| `attack_samples_1sec.csv` | ≈ 724 MB | 90 391 | Ventanas de 1 s con tráfico malicioso etiquetado |
| `benign_samples_1sec.csv` | ≈ 93 MB | 136 800 | Ventanas de 1 s de operación normal |

Ambos tienen **38 dispositivos** y comparten exactamente los mismos 38 nombres. Esa intersección es la que permite comparar el comportamiento de un dispositivo consigo mismo en condiciones benignas y bajo ataque.

Cada fila es una ventana temporal de un segundo, no un paquete. El dataset es muy ancho (cientos de columnas); el experimento usa un puñado.

### 2.2 Qué columnas se usan de verdad

De la evidencia de ataque:

- `device_name` — el dispositivo.
- `label2` — la familia de amenaza. Siete valores: `recon`, `dos`, `ddos`, `mitm`, `malware`, `web`, `bruteforce`.
- Las features de los tres KRIs (abajo).

De la evidencia benigna: `device_name` y las mismas features, para calcular cuantiles por dispositivo.

Todo lo demás (MACs, timestamps, decenas de estadísticos) se ignora. No es una pérdida: el protocolo define los KRIs sobre un conjunto cerrado de features.

### 2.3 Las siete features de los KRIs

| Grupo | Features | Qué mide |
|---|---|---|
| Volumen (`V`) | `network_packets_all_count` | Cuánto tráfico |
| Estructura (`S`) | `network_ports_all_count`, `network_ips_all_count`, `network_protocols_all_count` | Diversidad de la conversación |
| Disrupción (`D`) | `network_fragmentation-score`, `network_tcp-flags-syn_count`, `network_tcp-flags-rst_count` | Comportamiento anómalo de bajo nivel |

Están declaradas en `src/utils/config.py` como `KRI_V_FEATURE`, `KRI_S_FEATURES` y `KRI_D_FEATURES`. Cambiarlas cambia todo el experimento aguas abajo; no son “detalles de implementación”.

### 2.4 De 38 dispositivos a 4 clases de activo

`src/utils/mappings.py` contiene el mapa congelado `DEVICE_TO_ASSET`:

| Clase de activo | Ejemplos | Nº de dispositivos |
|---|---|---|
| `core_infrastructure` | `ap`, `edge1`, `mqtt-broker`, `router`, `switch` | 5 |
| `industrial_sensors` | `vibration-sensor`, `gas-sensor`, `flame-sensor`, … | 14 |
| `cameras` | `blurams-camera`, `yi-camera`, `wisenet-camera`, … | 6 |
| `smart_plug_groups` | `plug-all-sensors`, `plug-mqtt`, … | 13 |

La agregación por clase es lo que hace manejable el problema: en lugar de 38 risk units, hay 4 clases × 7 amenazas. Y de esas 28 combinaciones sólo 21 tienen evidencia; el catálogo `RISK_SCENARIOS` contiene exactamente esas 21 (R1–R21).

### 2.5 Dónde se buscan los ficheros

`src/utils/config.py::raw_file(name)` busca primero en `data/raw/` y, si no está, en la raíz del paquete (`experiment/`). Es una concesión deliberada: permite el diseño “limpio” con los CSV en `data/raw/` y también una disposición plana con los ficheros en el primer nivel. En la copia reportada los cuatro ficheros (los dos `.tar.xz` y los dos CSV extraídos) están en `data/raw/`. Si los mueves, no hay que tocar código.

### 2.6 Hashes: lo que se puede y lo que no se puede verificar

El apéndice A del manuscrito publica hashes SHA-256 de los **archivos `.tar.xz` descargados**:

```text
attack_samples_1sec.csv.tar.xz
  bad2b718c3575c3b673255abf8dc2e18e9c16eba1e56a0f6fda91f97f5cf3c4c

benign_samples_1sec.csv.tar.xz
  1465fee335e433fdfaf92bba48088f83dfb6d529f786377cd547967bdabbbe44
```

En esta copia de trabajo **están tanto los archivos comprimidos como los CSV extraídos**, en `data/raw/`. La cadena “descarga → apéndice A” se puede cerrar: `check_env.py --hashes` devuelve `OK` para los dos `.tar.xz` y para los dos CSV. Si en el futuro se elimina un archivo comprimido, el script imprime `NOT AVAILABLE` para él y sigue verificando los CSV; nunca presenta como verificado un archivo ausente.

Lo que sí se verifica es el SHA-256 de los CSV extraídos que realmente consume el compilador:

```text
attack_samples_1sec.csv
  10beb6300276efb6ea61689663f45fa3944e835ec994259aa9cd4b169c98de18

benign_samples_1sec.csv
  32d75dd79a8a437b54c2f7112c8c1e9ffd9116f12516226c30e5714da0ae4db7
```

La lógica completa:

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

**Por qué importa:** un cambio en el CSV crudo invalida los `rho`, y con ellos todos los `Q0`, todos los óptimos y todas las tablas. El hash es el eslabón que convierte “creo que usé el mismo fichero” en “puedo demostrarlo”.

### 2.7 Lo que los datos no dicen

- No hay etiquetas de gravedad económica: la “importancia” de un activo es un supuesto del perfil de impacto, no un dato.
- No hay series temporales en el experimento: cada ventana es independiente y se agrega por cuantiles y medias.
- No hay modelado de dependencias entre amenazas: los 21 escenarios se tratan como pesos independientes que suman 1.
- No hay ruido de medición: los KRIs son frecuencias empíricas sobre ventanas.

Estas son elecciones del protocolo, no limitaciones accidentales, y conviene tenerlas presentes al interpretar los resultados.

---

## 3. El compilador de riesgo

**Objetivo:** convertir 227 191 ventanas de tráfico en 21 números (`rho`) que sumen 1.

**Archivos:** `src/risk_compiler/kri_calculator.py` (lógica), `scripts/run_risk_compiler.py` (script), `data/processed/*.csv` (salidas).

### 3.1 Los tres KRIs, en una frase cada uno

Para cada dispositivo `d` y cada feature, se calcula el cuantil `tau` del tráfico **benigno** de ese mismo dispositivo. Ese cuantil es el “listón de normalidad”.

- **KRI^V (volumen):** fracción de ventanas de ataque cuyo `network_packets_all_count` supera el listón. “¿Hay más tráfico del normal?”
- **KRI^S (estructura):** para cada ventana, se marca 1 si **alguna** de las tres features estructurales (puertos, IPs, protocolos) supera su listón; el KRI es la media de esas marcas. “¿La conversación es más diversa de lo normal?”
- **KRI^D (disrupción):** lo mismo con fragmentación, SYN y RST. “¿Hay señales de manipulación o de sondeo?”

Y se combinan en una sola cifra por dispositivo y amenaza:

```text
e_device = (KRI^V + KRI^S + KRI^D) / 3
```

El `max` sobre features dentro de `S` y `D` es deliberado: basta una señal estructural anómala para considerar la ventana sospechosa. Un `mean` diluiría el efecto de una sola feature muy discriminante.

### 3.2 Por qué cuantiles por dispositivo y no globales

Un sensor de temperatura y un router tienen volúmenes de tráfico incomparables. Comparar ambos contra un cuantil global haría que todos los sensores pareciesen “normales” y todos los routers “anómalos”. El cuantil **intra-dispositivo** responde a la pregunta correcta: “¿este dispositivo se comporta distinto de como se comporta él mismo en condiciones benignas?”.

### 3.3 De dispositivos a escenarios

`build_risk_scenarios()` recorre el catálogo congelado `RISK_SCENARIOS` (21 entradas con `id`, `threat`, `asset`, `devices`). Para cada escenario:

1. Filtra las filas de `kri_device_details` cuyo `asset` y `threat` coinciden.
2. Si hay filas, `evidence = mean(e_device)` sobre esos dispositivos.
3. Aplica el perfil de impacto: `risk_raw = evidence × impact[asset]`.
4. Normaliza: `rho = risk_raw / Σ risk_raw`.

Si un escenario no tiene evidencia, `evidence = 0` y contribuye con `rho = 0`; no se inventa un valor. Si **todos** fuesen cero, el código cae a una uniforme `1/21` para no dividir por cero, aunque ese caso no ocurre con estos datos.

### 3.4 El perfil de impacto

```python
if impact_profile == 'neutral':
    impact = {a: 1.0 for a in ASSET_CLASSES_ORDER}
elif impact_profile == 'role':
    impact = {
        'core_infrastructure': 1.0,
        'industrial_sensors': 0.75,
        'cameras': 0.75,
        'smart_plug_groups': 0.50,
    }
```

El run principal usa `neutral`: todas las clases pesan igual. El perfil `role` se ejecuta en la campaña de sensibilidad (§13), con los escenarios en `experiment/data/processed/risk_scenarios_tau99_role.csv`. El umbral y los pesos también se varían en esa campaña.

### 3.5 Los 21 escenarios y sus pesos reales

Estos son los `rho` del run principal (`tau = 0.99`, `neutral`), a seis decimales:

| ID | Amenaza | Activo | `rho` |
|---|---|---|---|
| R1 | Brute force | core_infrastructure | 0.036231 |
| R2 | DDoS | core_infrastructure | 0.060980 |
| R3 | DDoS | industrial_sensors | 0.065090 |
| R4 | DDoS | cameras | 0.057613 |
| R5 | DDoS | smart_plug_groups | 0.058533 |
| R6 | DoS | core_infrastructure | 0.064578 |
| R7 | DoS | industrial_sensors | 0.067586 |
| R8 | DoS | cameras | 0.059709 |
| R9 | DoS | smart_plug_groups | 0.064141 |
| R10 | Malware | core_infrastructure | 0.046022 |
| R11 | Malware | industrial_sensors | 0.040567 |
| R12 | Malware | cameras | 0.038004 |
| R13 | MITM | core_infrastructure | 0.020043 |
| R14 | MITM | industrial_sensors | 0.007168 |
| R15 | MITM | cameras | 0.027483 |
| R16 | MITM | smart_plug_groups | 0.027357 |
| R17 | Reconnaissance | core_infrastructure | 0.056873 |
| R18 | Reconnaissance | industrial_sensors | 0.060925 |
| R19 | Reconnaissance | cameras | 0.060014 |
| R20 | Reconnaissance | smart_plug_groups | 0.029265 |
| R21 | Web | core_infrastructure | 0.051819 |

Lectura rápida: el riesgo está bastante repartido. Los mayores son R7 (DoS en sensores, 0.0676) y R3 (DDoS en sensores, 0.0651). El menor con diferencia es R14 (MITM en sensores, 0.0072). No hay un escenario que domine, y eso es lo que hace interesante el compromiso cobertura/solape: ningún control “gana” por cubrir un único escenario crítico.

### 3.6 Recorrido del código

```text
run_risk_compiler.py
  ├─ raw_file("attack_samples_1sec.csv")  → ruta resuelta
  ├─ raw_file("benign_samples_1sec.csv")
  ├─ pd.read_csv(...)                     → 90 391 y 136 800 filas
  ├─ KRICalculator(benign, attack)
  │    ├─ compute_kri_for_tau(0.99)       → kri_device_details_tau99.csv
  │    └─ build_risk_scenarios(kri, 0.99, "neutral")
  │                                       → risk_scenarios_tau99_neutral.csv
  └─ print(head) y print(df)
```

Dos detalles que se agradecen al depurar:

- `compute_kri_for_tau` intersecta los dispositivos de ambos CSV (`set(...) & set(...)`). Si un dispositivo sólo aparece en ataque, se ignora silenciosamente: no hay listón benigno contra el que compararlo.
- `build_risk_scenarios` normaliza los nombres de amenaza con un diccionario porque el CSV trae `bruteforce`/`Brute Force` y el catálogo usa `Brute force`. Sin esa normalización, R1 tendría siempre evidencia cero.

### 3.7 Lo que este módulo no hace (todavía)

- No acepta `tau` ni `impact_profile` por línea de comandos: el script fija `0.99` y `neutral`. Las sensibilidades a `tau ∈ {0.95, 0.99, 0.995}`, al perfil `role`, a pesos alternativos, a `p = 2` y a `K_LOW/K_HIGH` se ejecutan con `experiment/scripts/run_sensitivity.py`.
- No guarda metadatos del proceso (versión del CSV, fecha, contadores por escenario). El hash y la fecha quedan en `experiment_results.json`, no en los CSV procesados.
- No valida que `rho` sume 1 más allá de la normalización; si un `risk_raw` fuese negativo (imposible con estos datos), la normalización sería incorrecta.

---

## 4. Los controles y su orden congelado

**Archivo:** `src/optimization/controls.py`.

### 4.1 El catálogo

| ID | Control | Burden |
|---|---|---|
| C1 | Network segmentation and isolation | 4 |
| C2 | Firewall and ACL filtering | 3 |
| C3 | Rate limiting and traffic shaping | 2 |
| C4 | Network intrusion detection/prevention | 4 |
| C5 | Anti-spoofing protection | 2 |
| C6 | Encrypted network communications | 3 |
| C7 | Strong device and service authentication | 3 |
| C8 | Brute-force protection and account lockout | 1 |
| C9 | Secure remote administration and disabling insecure services | 2 |
| C10 | Vulnerability and patch management | 3 |
| C11 | Secure software and firmware update | 4 |
| C12 | Malware protection / application allowlisting | 3 |
| C13 | MQTT broker hardening and topic-level access control | 2 |
| C14 | Web-service hardening and input validation | 2 |
| C15 | Device quarantine and containment | 3 |
| C16 | Security logging and continuous monitoring | 3 |

El `burden` es una escala ordinal de 1 a 4, no un coste monetario. Se normaliza dividiendo por 4 (`c_j = burden_j / 4`), de modo que `C(x)` queda en `[0.25, 1]` y es comparable con `B` y `D`, que también viven en `[0, 1]`. Sin esa normalización, los pesos `(0.60, 0.25, 0.15)` no significarían lo que dicen.

### 4.2 El orden congelado

```python
CONTROL_ORDER = ["C2", "C16", "C1", "C4", "C9", "C13",
                 "C3", "C7", "C5", "C10", "C8", "C14",
                 "C6", "C12", "C15", "C11"]
```

No es alfabético ni por identificador. Es el orden que fija el manuscrito: **familias de amenaza cubiertas en orden descendente, luego burden ascendente, luego id**. La idea es que un prefijo de tamaño `n` sea una selección razonable por sí misma, no un subconjunto arbitrario.

Consecuencia práctica: **n = 6 no son “seis controles cualesquiera”, son los seis primeros del orden congelado**: C2, C16, C1, C4, C9, C13. Y n = 8 añade C3 y C7; n = 10 añade C5 y C10; n = 12 añade C8 y C14; n = 14 añade C6 y C12; n = 16 añade C15 y C11.

Esto convierte el benchmark en una **secuencia anidada**: cada tamaño contiene al anterior. Es lo que permite comparar `F0` entre tamaños con sentido (“¿mejora si doy más presupuesto?”) y lo que explica que n = 14 repita el óptimo de n = 12: los dos controles nuevos (C6, C12) nunca se eligen porque no compensan.

### 4.3 Capacidades

| n | Controles disponibles | `K_LOW` | `K_MAIN` | `K_HIGH` |
|---|---|---|---|---|
| 6 | C2, C16, C1, C4, C9, C13 | 2 | **2** | 3 |
| 8 | + C3, C7 | 2 | **3** | 4 |
| 10 | + C5, C10 | 3 | **4** | 5 |
| 12 | + C8, C14 | 3 | **5** | 6 |
| 14 | + C6, C12 | 4 | **5** | 7 |
| 16 | + C15, C11 | 4 | **6** | 8 |

Sólo `K_MAIN` se ejecuta en el run principal. `K_LOW` y `K_HIGH` se ejecutan en la campaña de sensibilidad (§13), con los resultados en `experiment/results/sensitivity_results.json`. Nótese que `K_MAIN` crece de forma no monótona respecto a `n` (5 en n = 12 y n = 14; 6 en n = 16): es una decisión del protocolo, no un descuido.

### 4.4 Dos hechos que hay que ver en los datos

Al construir `Q0` con estos 16 controles aparecen dos coincidencias que condicionan los resultados:

1. **C2 y C16 son indistinguibles** en los escenarios considerados: misma cobertura (`b = 0.168186`), mismo burden (`c = 0.75`) y mismo solape con el resto. Sus filas en `Q0` son idénticas salvo la posición diagonal, y por eso existen **óptimos empatados**: en n = 6, `{C16, C13}` y `{C2, C13}` valen lo mismo. C1 y C4 comparten la cobertura de ambos (`b = 0.168186`) pero su burden es 4, así que su diagonal es `−0.025912` en lugar de `−0.044662`: cubren lo mismo y cuestan más. Por eso el óptimo pequeño no los elige.
2. **C13 tiene una cobertura minúscula** (`b = 0.007522`), la menor de los seis controles del prefijo n = 6. Aun así aparece en los óptimos pequeños porque su burden es bajo (2) y su solape con C2/C16/C1/C4 es pequeño (`d = 0.044724`). Es el ejemplo perfecto de “no es el que más cubre, es el que mejor complementa”.

Estos hechos no se programaron a propósito; emergen del catálogo y de la matriz de aplicabilidad. La guía los señala porque explican por qué el óptimo de n = 6 no es el que un humano elegiría a ojo.

### 4.5 Qué rompe si cambias el orden

`CONTROL_ORDER` define simultáneamente el índice de cada control en `x`, el orden de las columnas de la matriz de aplicabilidad y el prefijo de cada `n`. Cambiarlo:

- invalida todos los resultados guardados (los vectores `x` dejan de significar lo mismo);
- cambia qué controles entran en cada tamaño;
- puede romper la propiedad de anidamiento;
- no cambia `rho` ni los KRIs, pero sí todo lo demás.

Si necesitas reordenar por un motivo científico, es un **cambio de protocolo**: hay que reejecutar los seis tamaños, regenerar figuras y actualizar el manuscrito. No es un refactor.

**El error real que motivó la corrección de octubre de 2026.** Las columnas de `RAW_A` están en orden numérico C1…C16, no en el orden congelado. La primera implementación tomaba las primeras `n` columnas **antes** de reordenarlas, de modo que el prefijo de n = 6 era C1–C6 en lugar de C2, C16, C1, C4, C9, C13. El arreglo es explícito: `mapping.py` reordena primero y trunca después, comprueba la permutación con aserciones y `tests/test_control_order.py` verifica el prefijo y la alineación de `rho`. Cualquier cambio futuro del orden debe ejecutar ese test antes de relanzar la campaña.

---

## 5. De riesgo a QUBO

**Archivo:** `src/optimization/qubo_builder.py`. Es el corazón del experimento y el sitio donde un error sutil invalida todo sin que nada “falle”.

### 5.1 Las tres componentes

Con `M` la matriz de aplicabilidad normalizada por filas (21 × 16), `rho` el vector de pesos (21) y `x` el portafolio:

```text
B(x) = Σ_j b_j x_j                    con b = Mᵀ rho
D(x) = (2 / (K(K−1))) Σ_{j<k} d_jk x_j x_k
C(x) = (1/K) Σ_j c_j x_j              con c_j = burden_j / 4
F0(x) = −w1 B(x) + w2 D(x) + w3 C(x)
```

La matriz de aplicabilidad `A` es binaria salvo cuatro entradas de 0.2 para C13 en escenarios con broker. Se normaliza por filas para que cada escenario reparta su peso entre los controles que lo cubren:

```text
M[i, j] = A[i, j] / Σ_k A[i, k]
```

Así, `b_j = Σ_i rho_i M[i, j]` es “qué parte del riesgo total cubre el control `j`”, y `Σ_j b_j = 1` sobre los 16 controles. Para un prefijo de `n` controles, `Σ_j b_j ≤ 1`: la cobertura perdida es la de los controles que no están disponibles.

El solape `d_jk` es un Jaccard ponderado por riesgo:

```text
d_jk = Σ_i rho_i · min(M[i,j], M[i,k]) / Σ_i rho_i · max(M[i,j], M[i,k])
```

Vale 1 si dos controles cubren exactamente los mismos escenarios con la misma intensidad, y 0 si son disjuntos. `D(x)` es la media del solape sobre los pares **seleccionados**; por eso el denominador es `K(K−1)/2` pares y el factor 2 lo convierte en media.

### 5.2 La trampa de la simetría (el bug que hubo que arreglar)

Un QUBO se escribe a menudo como `Σ_j Q_jj x_j + Σ_{j<k} Q_jk x_j x_k`, contando cada par **una vez**. Pero la forma matricial `xᵀQx` cuenta cada par **dos veces**, porque `Q_jk` y `Q_kj` contribuyen ambos.

Si construyes `Q` con el coeficiente “de una vez” y luego evalúas `xᵀQx`, el término de solape se duplica y `F0` deja de coincidir. Éste fue exactamente el error de la primera implementación: la matriz era triangular y la energía no reproducía el objetivo.

La convención adoptada aquí es **simétrica con coeficientes de par divididos por 2**:

```text
Q0[j, j] = −w1 b_j + (w3 / K) c_j
Q0[j, k] = w2 / (K(K−1)) · d_jk        (j < k, y se copia a Q0[k, j])
```

El factor `1/2` está ausente a propósito: el `2` de `xᵀQx` y el `2` de la definición de `D` se cancelan. Con `K = 2`, el coeficiente de par es `w2 / 2 = 0.125`.

La invariante que debe cumplirse **siempre**, para todo portafolio factible:

```text
xᵀ Q0 x = F0(x)
```

salvo el error de cuantización a seis decimales. El código redondea `Q0` a 6 decimales (`np.round(Q, 6)`) y eso introduce hasta `≈ 6 × 10⁻⁶` de discrepancia en n = 16. El máximo observado es `3.43 × 10⁻⁶` en n = 8 y `5.97 × 10⁻⁶` en n = 16.

Si algún día un resultado “raro” aparece, lo primero que hay que comprobar es esta invariante. Es barata de testear y detecta el 90 % de los errores de formulación.

### 5.3 Ejemplo numérico con los datos reales (n = 6)

Coberturas y cargas de los seis primeros controles:

| j | Control | `b_j` | `c_j` | `Q0[j,j]` |
|---|---|---|---|---|
| 0 | C2 | 0.168186 | 0.75 | −0.044662 |
| 1 | C16 | 0.168186 | 0.75 | −0.044662 |
| 2 | C1 | 0.168186 | 1.00 | −0.025912 |
| 3 | C4 | 0.168186 | 1.00 | −0.025912 |
| 4 | C9 | 0.065717 | 0.50 | −0.001930 |
| 5 | C13 | 0.007522 | 0.50 | +0.032987 |

Comprobación a mano del primer elemento:

```text
Q0[0,0] = −0.60 × 0.168186 + (0.15 / 2) × 0.75
        = −0.100912 + 0.056250
        = −0.044662
```

Y del par C2–C13:

```text
d[0,5] = 0.044724
Q0[0,5] = 0.25 / (K(K−1)) × 0.044724
        = 0.25 / 2 × 0.044724
        = 0.005590
```

La matriz completa que se guarda en el JSON:

```text
[−0.044662,  0.125000,  0.125000,  0.125000,  0.048843,  0.005590]
[ 0.125000, −0.044662,  0.125000,  0.125000,  0.048843,  0.005590]
[ 0.125000,  0.125000, −0.025912,  0.125000,  0.048843,  0.005590]
[ 0.125000,  0.125000,  0.125000, −0.025912,  0.048843,  0.005590]
[ 0.048843,  0.048843,  0.048843,  0.048843, −0.001930,  0.005471]
[ 0.005590,  0.005590,  0.005590,  0.005590,  0.005471,  0.032987]
```

Observa las filas 0, 1, 2 y 3: las cuatro comparten los mismos off-diagonals y sólo cambian en la diagonal, porque C2, C16, C1 y C4 tienen la misma aplicabilidad. C2 y C16 además comparten burden, de modo que sus filas son idénticas salvo la posición del elemento diagonal. Eso confirma el empate C2/C16 del §4.4.

### 5.4 La penalización de cardinalidad

Los solvers exactos y greedy/SA pueden restringirse al conjunto factible por construcción. QAOA no: el circuito explora los `2ⁿ` estados y hay que **meter la restricción en la energía**. Para eso está `Q`:

```text
F_Q(x) = F0(x) + P (Σ_j x_j − K)²
```

Expandiendo el cuadrado en forma simétrica:

```text
(Σx − K)² = Σx + 2 Σ_{j<k} x_j x_k − 2K Σx + K²
```

de donde:

```text
Q[j, j] = Q0[j, j] + P (1 − 2K)
Q[j, k] = Q0[j, k] + P            (j < k, simétrico)
```

En un portafolio factible, `xᵀQx = F0(x) − P K²`: la penalización no cambia el argmin, sólo desplaza la energía una constante que depende de `K`. Con `P = 2` y `K = 2`:

```text
diagonal: + 2 × (1 − 4) = −6
pares:    + 2
```

Así, `xᵀQx = F0(x) − 8` en el conjunto factible. Para el óptimo de n = 6:

```text
−0.000495 − 8 = −8.000495
```

que es exactamente el “pen. min” que imprime `verify_exact.py`. Que el mínimo global de `xᵀQx` caiga en un punto factible (y no en uno con `Σx ≠ K`) es la segunda invariante que se verifica.

### 5.5 Por qué se puntúa con `Q0` y no con `Q`

Porque `Q` incluye una constante que depende de `K`, y porque el protocolo (sección 6.9) exige que **todos** los solvers se comparen sobre la misma función. Si unos se puntuasen con `Q` y otros con `Q0`, las diferencias de energía mezclarían calidad de la solución con la constante de penalización.

La regla operativa es simple:

| Uso | Matriz |
|---|---|
| Búsqueda exhaustiva, CP-SAT, greedy, SA | `Q0` |
| QAOA (necesita la restricción en el paisaje) | `Q` |
| Puntuación, gaps, tablas, figuras | `Q0` siempre |

Por eso el runner pasa `Q0` a cuatro solvers y `Q` sólo a QAOA, y luego **re-puntúa** la solución de QAOA con `Q0` (`unpenalised_value`). Sin esa re-puntuación, el gap de QAOA estaría desplazado en `P K²` y parecería absurdamente bueno.

### 5.6 El grafo de la construcción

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

### 5.7 Errores clásicos al tocar este módulo

| Síntoma | Causa probable |
|---|---|
| `xᵀQ0x` no coincide con `F0` | Matriz triangular, o coeficiente de par sin dividir por 2 |
| El óptimo cambia al reordenar controles | `CONTROL_ORDER` cambió y los `x` guardados ya no valen |
| `D` negativo | `d_jk` mal normalizado o `rho` con negativos |
| El óptimo de `Q` no es factible | Penalización demasiado pequeña (`P` menor que la ganancia máxima por violar cardinalidad) |
| Diferencias de 1e-5 entre `F0` y la energía | Cuantización a 6 decimales; es esperado, no es un bug |
| QAOA “mejora” al puntuar con `Q` | Falta re-puntuar con `Q0` |

---

## 6. De QUBO a Ising

**Función:** `qubo_to_ising(Q)` en `src/solvers/qaoa_solver.py`.

### 6.1 Por qué hace falta este paso

Un QUBO vive en variables binarias `x ∈ {0,1}`. Un circuito cuántico trabaja con Paulis. El puente estándar es sustituir cada variable por un espín:

```text
x_i = (1 − Z_i) / 2        ⇔        Z_i = 1 − 2 x_i
```

Con `Z_i` el autovalor de Pauli-Z en el estado computacional: `Z|0⟩ = +|0⟩`, `Z|1⟩ = −|1⟩`. Así `x = 0 → Z = +1` y `x = 1 → Z = −1`.

### 6.2 La expansión, término a término

Para un término lineal `Q_ii x_i`:

```text
Q_ii (1 − Z_i)/2  =  Q_ii/2  −  (Q_ii/2) Z_i
```

Para un par, recordando que la energía simétrica cuenta `2 Q_ij x_i x_j`:

```text
2 Q_ij x_i x_j = 2 Q_ij (1 − Z_i)(1 − Z_j)/4
               = Q_ij/2 − (Q_ij/2) Z_i − (Q_ij/2) Z_j + (Q_ij/2) Z_i Z_j
```

De ahí las cuatro acumulaciones del código:

```python
const        += Q[i, i] / 2          # término lineal
z_coeff[i]   -= Q[i, i] / 2
pair          = 2.0 * Q[i, j]        # ojo: Q simétrica
const        += pair / 4             # = Q_ij / 2
z_coeff[i]   -= pair / 4
z_coeff[j]   -= pair / 4
zz_coeff[(i, j)] = pair / 4
```

El Hamiltoniano resultante es **diagonal en la base computacional**: no tiene términos `X` ni `Y`, sólo `I`, `Z` y `ZZ`. Eso es una propiedad del QUBO, no una simplificación.

### 6.3 Un ejemplo de dos qubits, verificable a mano

Sea

```text
Q = [ −0.5   0.25 ]
    [  0.25  0.1  ]
```

La expansión da:

```text
const = −0.25 + 0.05 + 0.125 = −0.075
Z_0   = +0.25 − 0.125 = +0.125
Z_1   = −0.05 − 0.125 = −0.175
Z_0Z_1 = +0.125
```

Y la comprobación estado a estado:

| `x` | `Z = 1 − 2x` | `xᵀQx` | `⟨H⟩` |
|---|---|---|---|
| (0, 0) | (+1, +1) | 0.000 | 0.000 |
| (0, 1) | (+1, −1) | 0.100 | 0.100 |
| (1, 0) | (−1, +1) | −0.500 | −0.500 |
| (1, 1) | (−1, −1) | 0.100 | 0.100 |

Si te sale esto, la transformación está bien. Si los valores no coinciden, casi siempre es por (a) olvidar el término identidad, (b) no multiplicar por 2 el par, o (c) un desajuste de orden de bits.

### 6.4 El orden de bits de Qiskit (la fuente del 90 % de los bugs)

Qiskit escribe las etiquetas de Pauli como `q_{n−1} … q_0`: el qubit 0 es el **último** carácter de la cadena. Y al leer un `bitstring` medido, el bit 0 también está al final. Por eso el código hace dos reversiones coherentes:

```python
# construcción del Hamiltoniano
label[n - 1 - i] = "Z"

# lectura de un resultado medido
return np.array([int(bitstring[n - 1 - i]) for i in range(n)])
```

Si sólo haces una de las dos, la energía sigue siendo correcta **como número**, pero el vector `x` que reportas está invertido y el portafolio que señalas no es el que has medido. Es un error silencioso: no lanza excepción, sólo produce conclusiones equivocadas. La regla es: **construye y lee con la misma convención, y verifícala con un estado conocido** (`|100…0⟩` debe dar `x = [1, 0, …, 0]`).

### 6.5 Por qué la expectativa se calcula como un producto escalar

Como `H` es diagonal, para un estado `|ψ⟩ = Σ_s c_s |s⟩`:

```text
⟨ψ|H|ψ⟩ = Σ_s |c_s|² E_s
```

El código precalcula `energies[s] = x_sᵀ Q x_s` para los `2ⁿ` estados y evalúa:

```python
return float(energies @ state.probabilities())
```

Esto es **exacto**, no una aproximación: no hay muestreo en la optimización. El circuito sigue siendo el QAOA completo; lo que se evita es medir para estimar la expectativa. La diferencia práctica es enorme: en n = 16, una evaluación cuesta ≈ 0.05 s en vez de requerir miles de shots.

### 6.6 Qué papel juega la penalización aquí

En `Q`, la diagonal incluye `P(1 − 2K)` y cada par `+P`. Eso hace que los estados con `Σx ≠ K` tengan energías mucho más altas, y el óptimo del paisaje caiga (si `P` es suficientemente grande) en la región factible. `P = 2` es suficiente para estas instancias, y `verify_exact.py` lo comprueba explícitamente comparando el mínimo global con el mínimo restringido a `Σx = K`.

Si `P` fuese menor que la máxima ganancia por violar la cardinalidad, el mínimo global podría ser infactible y QAOA “optimizaría” hacia estados no válidos. Ése es el motivo de que la verificación de penalización no sea opcional.

### 6.7 Lo que QAOA añade por su cuenta

`QAOAAnsatz` construye:

```text
|ψ(β, γ)⟩ = e^{−iβ H_M} e^{−iγ H_C} |+⟩^⊗n
```

con `H_C` el Ising que acabamos de construir y `H_M = Σ X_i` el mixer. Con `p = 1` hay exactamente **dos parámetros**: `β` (mezcla) y `γ` (coste). El optimizador sólo mueve esos dos números; el resto es estructura fija. Ésa es la razón de que QAOA con `p = 1` sea barato de optimizar pero limitado en expresividad: la calidad depende de que el óptimo quede bien representado por una sola capa.

---

## 7. Los cinco solvers

### 7.1 Panorama

| Solver | Archivo | Función en el experimento | Coste típico (n = 16) |
|---|---|---|---|
| Exhaustive | `src/solvers/exhaustive.py` | Referencia exacta nº 1 | 50 ms |
| CP-SAT | `src/solvers/ortools_solver.py` | Referencia exacta nº 2, independiente | 17 ms |
| Greedy | `src/solvers/greedy.py` | Línea base constructiva | 0.12 ms |
| SA | `src/solvers/sa.py` | Metaheurística clásica, 30 semillas | 7.8 s |
| QAOA | `src/solvers/qaoa_solver.py` | Método cuántico, 10 semillas | 15.9 s |

Los dos exactos no son redundantes: usan algoritmos distintos (enumeración vs programación entera) y convenciones de implementación distintas (energía directa vs variables auxiliares y escala entera). Si ambos coinciden, es muy improbable que un error de formulación haya pasado desapercibido.

### 7.2 Exhaustive

```python
for bits in itertools.product([0, 1], repeat=n):
    x = np.array(bits)
    if x.sum() != K:
        continue
    ...
    if F0 < best_F - 1e-12:
        best_F, best_x = F0, x.copy()
```

- Recorre los `2ⁿ` vectores y descarta los no factibles. Para n = 16 son 65 536 iteraciones, no `C(16,6) = 8 008`; el filtrado es más simple que generar combinaciones y el coste sigue siendo despreciable.
- `F0` se evalúa como `xᵀQ0x` (se le pasa `Q0`, sin builder).
- El desempate es implícito: al iterar en orden binario ascendente y actualizar sólo con mejora estricta (`−1e-12`), se queda con el **primer** mínimo, que es el lexicográficamente menor tomando `x_0` como bit más significativo.
- Devuelve además `feas_count`, que es `C(n,K)`: 15, 56, 210, 792, 2 002 y 8 008. Sirve de test de que la restricción está bien aplicada.

**Para qué sirve:** es la verdad de referencia. Si discrepa de CP-SAT, el runner aborta antes de ejecutar nada aproximado.

### 7.3 CP-SAT (OR-Tools)

Modelo:

```text
minimizar  Σ_i round(10⁶ Q_ii) x_i + Σ_{i<j} round(10⁶ · 2Q_ij) z_ij
sujeto a   Σ_i x_i = K
           z_ij ≤ x_i
           z_ij ≤ x_j
           z_ij ≥ x_i + x_j − 1
           x_i, z_ij ∈ {0,1}
```

Tres decisiones importantes:

1. **`z_ij` explícito.** CP-SAT es un solver lineal entero; los productos `x_i x_j` hay que linealizarlos. Las tres restricciones implementan `z_ij = x_i AND x_j` exactamente.
2. **Escala `10⁶`.** Los coeficientes son decimales de seis cifras; multiplicar por un millón los convierte en enteros sin pérdida (es la misma cuantización que ya tiene `Q0`). La energía devuelta se divide por `10⁶`.
3. **Desempate en dos fases.** Primero se minimiza el objetivo; después se añade `Σ objetivo = best_value` y se minimiza `Σ 2^{n−1−j} x_j`, que es el valor binario de `x` con `x_0` como bit más significativo. Así se obtiene el mismo portafolio lexicográfico que la enumeración, y `verify_exact.py` puede exigir igualdad de `x`, no sólo de `F0`.

Parámetros: `max_time_in_seconds = 60`, `num_search_workers = 1`, `random_seed = 0`. Un solo worker y semilla fija hacen el resultado determinista; con varios workers, CP-SAT puede devolver un óptimo distinto (aunque empatado) entre ejecuciones.

**Para qué sirve:** validación independiente. No se usa para “resolver mejor”, se usa para demostrar que la formulación es correcta.

### 7.4 Greedy

```text
x ← 0
repetir K veces:
    para cada j no seleccionado:
        ganancia_j = F0(x) − F0(x + e_j)
    elegir j con mayor ganancia  (empate: menor índice)
```

- Es **constructivo**: nunca quita un control, sólo añade.
- Evalúa con `Q0`, no con una aproximación lineal, así que cada paso es exacto *dado el prefijo actual*. El error viene de la miroía: una elección buena ahora puede bloquear una combinación mejor después.
- Empata por menor índice. En n = 6 elige C2 antes que C16 (filas idénticas en `Q0`) y luego C13, de modo que devuelve C2, C13; C16, C13 es el otro óptimo empatado. El valor es el mismo, así que su gap es 0.0 y no es un “empate perdido”.

Resultados de la ejecución corregida: **gap 0.0 en los seis tamaños**. La ruta devuelve C2, C13 en n = 6; C2, C9, C3 en n = 8; C2, C16, C9, C3 en n = 10; C2, C16, C1, C9, C3 en n = 12 y n = 14; y C2, C16, C1, C4, C9, C3 en n = 16. Todos son óptimos exactos o uno de los óptimos empatados. La miopía del criterio sigue siendo una limitación teórica —una elección temprana podría bloquear una combinación mejor— pero no se activa en estas seis instancias congeladas.

Hay un segundo efecto, más sutil: mientras el portafolio está incompleto, `C(x)` se divide por el `K` final, así que las evaluaciones intermedias no son directamente comparables con las finales. No se corrige porque el greedy es una línea base, no un método a optimizar, pero conviene saberlo antes de interpretar su gap como “dificultad del problema”.

### 7.5 Simulated annealing

Implementación:

```text
x ← K índices aleatorios
para nivel ℓ = 0 … 199:
    T ← 1.0 · (1e-3 / 1.0)^{ℓ/199}          # geométrica
    repetir 10n veces:
        i ← índice activo aleatorio
        j ← índice inactivo aleatorio
        proponer intercambio i → j
        aceptar si ΔF < 0 o con probabilidad exp(−ΔF / T)
    actualizar el mejor visto
```

- **Cardinalidad fija por construcción:** sólo propone intercambios, así que nunca sale del conjunto factible. No necesita penalización.
- 30 semillas (`261813 … 261842`), 200 niveles, `10n` propuestas por nivel (60 en n = 6, 160 en n = 16): 12 000–32 000 evaluaciones por semilla.
- La temperatura es geométrica de `T0 = 1.0` a `Tmin = 1e-3`.

**El problema de escala, sin adornos.** `T0 = 1.0` está fijado por el protocolo, pero `|F0|` es del orden de `10⁻²` a `2 × 10⁻¹`. Un cambio de energía típico es `ΔF ≈ 0.05`; a `T = 1`, `exp(−0.05/1) ≈ 0.95`, así que **casi cualquier movimiento se acepta** durante la mayor parte del enfriamiento. La cadena se comporta como un paseo aleatorio hasta que `T` baja mucho, y con sólo 200 niveles puede congelarse en un mínimo local mediocre.

Consecuencias medidas:

| n | Semillas que alcanzan el óptimo | Gap mediano | Diferencia absoluta mediana |
|---|---|---|---|
| 6 | 13/30 | 104.220202 | 0.051589 |
| 8 | 0/30 | 0.469827 | 0.013095 |
| 10 | 0/30 | 0.087667 | 0.007193 |
| 12 | 0/30 | 0.036838 | 0.005409 |
| 14 | 0/30 | 0.016326 | 0.002397 |
| 16 | 0/30 | 0.051888 | 0.011594 |

El “104.22” de n = 6 no significa que SA sea cien veces peor en términos útiles: `F* = −0.000495`, así que una diferencia absoluta de `0.051589` produce un gap relativo enorme. Las 13 semillas que aciertan devuelven un óptimo; las otras 17 se congelan en el mismo portafolio local, C2, C9, con `F0 = 0.051094`. Es el efecto de dividir por un óptimo casi nulo. En las tablas conviene reportar ambas cosas.

A partir de n = 8 ninguna semilla alcanza el óptimo ni entra en la tolerancia del 1 %, pero las diferencias absolutas siguen siendo pequeñas. El patrón no es monótono: el mejor resultado absoluto aparece en n = 14 y empeora en n = 16. Es exactamente lo que se espera de un schedule congelado que no está escalado al paisaje, no una propiedad de SA “en general”.

**Decisión:** no se reescala `T0`. Hacerlo sería un cambio post-hoc de un hiperparámetro congelado y invalidaría la comparación con el protocolo. Se reporta como propiedad del protocolo y se documenta la causa.

### 7.6 QAOA

Pipeline por semilla:

```text
Q  →  H = qubo_to_ising(Q)
   →  ansatz = QAOAAnsatz(H, reps=1, flatten=True).decompose()
   →  θ₀ ~ U(0,π) × U(0,2π)          (β, γ)
   →  COBYLA: min ⟨ψ(θ)|H|ψ(θ)⟩      (expectativa exacta por statevector)
   →  medir 1024 shots en Aer con seed_simulator = seed
   →  filtrar muestras con Σx = K
   →  elegir la mejor muestra por F0 (Q0), no la moda
   →  calcular masas de probabilidad
```

Detalles que importan:

- **`flatten=True` es obligatorio.** Sin él, Qiskit deja una instrucción opaca `QAOA`; `Statevector` y Aer intentan expandirla por exponenciación matricial exacta, lo que provoca `AerError: unknown instruction: QAOA` y, en n = 16, una exponencial de `65 536 × 65 536`. Con `flatten=True` y `decompose()` se obtiene un circuito de puertas reales.
- **Optimizador:** COBYLA, `maxiter = 100`, `tol = 1e-3`. En la práctica converge en 21–79 evaluaciones, no en 100.
- **Semilla doble:** la misma semilla inicializa los ángulos y el simulador de Aer. Eso hace la ejecución reproducible de extremo a extremo.
- **Selección:** se ordena por `(F0, −count, x)` y se toma el primero, es decir, la mejor energía muestreada (con desempate por frecuencia y luego lexicográfico). La **moda** se guarda aparte (`modal_x`, `modal_probability`) porque es una pregunta distinta: “¿cuál es el estado más probable?” no es “¿cuál es el mejor estado que he visto?”. En n = 6, semilla `260813`, la moda es `[0,0,0,0,1,1]` (C9, C13) con gap 85.85 y probabilidad 0.1797, mientras la mejor muestra es `[1,0,0,0,0,1]` (C2, C13) con gap 0. Separar ambas cosas evita conclusiones falsas.
- **Masas:** `mass_feasible` (Σx = K), `mass_optimal` (`|gap| ≤ 1e-9`) y `mass_near_optimal` (`gap ≤ 1 %`). Miden cuánta probabilidad del estado final cae en la región buena; son el equivalente a “confianza” del circuito.
- **Profundidad:** 30, 42, 54, 66, 78 y 90 para n = 6…16, que empíricamente sigue `6(n−1)`; los CX siguen `n(n−1)`. Son valores observados, no una fórmula garantizada.

Resultados de la ejecución corregida:

| n | Aciertos del óptimo | Gap mediano | Mejor gap | Peor gap | Masa óptima mediana | Masa factible mediana |
|---|---|---|---|---|---|---|
| 6 | 10/10 | 0.000000 | 0.000000 | 0.000000 | 0.058594 | 0.457520 |
| 8 | 10/10 | 0.000000 | 0.000000 | 0.000000 | 0.011719 | 0.295898 |
| 10 | 7/10 | 0.000000 | 0.000000 | 0.090056 | 0.001465 | 0.209473 |
| 12 | 6/10 | 0.000000 | 0.000000 | 0.073629 | 0.000977 | 0.175781 |
| 14 | 2/10 | 0.039822 | 0.000000 | 0.138029 | 0.000000 | 0.270020 |
| 16 | 0/10 | 0.111480 | 0.037464 | 0.202284 | 0.000000 | 0.129395 |

Lectura honesta: con `p = 1`, QAOA acierta siempre hasta n = 8, 7/10 en n = 10, 6/10 en n = 12, 2/10 en n = 14 y 0/10 en n = 16, aunque la mejor semilla de n = 16 se queda a un 3.75 %. La masa sobre estados factibles cae del 45.8 % al 12.9 %, y la masa sobre el óptimo se vuelve indistinguible de cero a partir de n = 14. **No se reclama ventaja**: se documenta la degradación.

### 7.7 Tiempos (referencia, sin ruido)

| n | Exacto | CP-SAT | Greedy | SA (30) | QAOA (10) |
|---|---|---|---|---|---|
| 6 | 0.087 ms | 3.024 ms | 0.031 ms | 2.874 s | 0.347 s |
| 8 | 0.199 ms | 2.631 ms | 0.039 ms | 3.876 s | 0.504 s |
| 10 | 1.221 ms | 12.951 ms | 0.061 ms | 4.980 s | 0.822 s |
| 12 | 3.136 ms | 30.637 ms | 0.080 ms | 5.886 s | 1.733 s |
| 14 | 11.506 ms | 19.093 ms | 0.095 ms | 6.931 s | 5.531 s |
| 16 | 50.299 ms | 16.990 ms | 0.118 ms | 7.796 s | 15.943 s |

Los tiempos de SA y QAOA son de pared e incluyen las 30/10 semillas; por run, SA va de 0.096 s (n = 6) a 0.260 s (n = 16) y QAOA de 0.035 s a 1.594 s. El coste medio por evaluación de QAOA crece de 1.27 ms (n = 8, profundidad 42) a 54.07 ms (n = 16, profundidad 90), coherente con el coste `O(2ⁿ)` del statevector.

### 7.8 Lo que las tablas no dicen

- No hay intervalos de confianza: 30 y 10 semillas son pocas para inferencia formal.
- No hay comparación con un solver comercial de QUBO; CP-SAT es la referencia exacta, no un competidor.
- Los gaps relativos no son comparables entre tamaños cuando `|F*|` se acerca a cero (n = 6 es el caso patológico, con `|F*| = 0.000495`).
- Los tiempos dependen del hardware y del estado de la máquina; sirven para órdenes de magnitud.

---

## 8. El runner

**Archivo:** `scripts/run_experiment.py` (276 líneas). Es el único punto de entrada del experimento principal.

### 8.1 Constantes de ejecución

| Constante | Valor | Comentario |
|---|---|---|
| `TAU` | 0.99 | Debe coincidir con el nombre del CSV procesado |
| `IMPACT_PROFILE` | `"neutral"` | Idem |
| `QAOA_SHOTS` | 1024 | Congelado |
| `QAOA_MAXITER` | 100 | Tope de COBYLA |
| `PENALTY` | 2.0 | Importado de `config.py` |
| `BENCHMARK_SIZES` | `[6, 8, 10, 12, 14, 16]` | De `controls.py` |
| `NEAR_OPT_TOL` | 0.01 | 1 % para “casi óptimo” |

### 8.2 Flujo

1. Carga `risk_scenarios_tau99_neutral.csv` y construye un único `QUBOBuilder`. El builder se reutiliza para los seis tamaños: `b`, `d` y `c` se calculan una vez para los 16 controles y luego se recortan con `[:n]`.
2. Inicializa el diccionario `output` con `meta` (incluido `collect_environment()`) e `instances = {}`.
3. Para cada `n`:
   1. construye `Q0` y `Q`;
   2. ejecuta exhaustive y CP-SAT sobre `Q0`;
   3. **puerta exacta:** si `|CP-SAT − exhaustive| > 1e-9`, lanza `RuntimeError` y aborta el run;
   4. puntúa y ejecuta greedy, SA (30 semillas) y QAOA (10 semillas);
   5. escribe el registro de la instancia y **persiste el JSON completo**.
4. Imprime un resumen por solver y termina.

### 8.3 La puerta exacta

```python
if abs(cp["energy"] - exact_F0) > 1e-9:
    raise RuntimeError(
        f"exact references disagree at n={n}: "
        f"exhaustive={exact_F0}, or-tools={cp['energy']}"
    )
```

Es la decisión de diseño más importante del runner: **no se permite interpretar resultados aproximados si las dos referencias exactas no coinciden**. Un fallo aquí significa que la formulación, la cuantización o el modelo CP-SAT están mal, y cualquier comparación posterior sería ruido.

Nótese que la tolerancia es `1e-9`, muy por debajo de la cuantización (`1e-6`), porque ambos solvers leen exactamente la misma matriz `Q0` ya redondeada. No debería haber diferencia alguna; `1e-9` absorbe sólo errores de coma flotante.

### 8.4 Puntuación uniforme

```python
def quantised_F0(x, Q0):
    return QUBOBuilder.qubo_value(x, Q0)      # xᵀQ0x
```

Todos los `F0`, `gap` y `metrics` reportados pasan por aquí o por `builder.portfolio_metrics`. Esto garantiza que una diferencia entre solvers no se deba a haber usado funciones distintas.

`gap(value, reference) = (value − reference) / (|reference| + 1e-12)`. El `1e-12` evita la división por cero; no cambia nada en estos datos.

### 8.5 Persistencia: lo que sí y lo que no

El JSON se reescribe **después de cada tamaño**:

```python
out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
```

Ventaja: si el proceso muere durante n = 16, las instancias 6–14 están en disco.

Matiz importante: **no hay reanudación**. Al volver a lanzar, `output` se inicializa vacío y el primer guardado (n = 6) **sobrescribe** el fichero, borrando las instancias mayores que hubiera. Es decir, la persistencia protege contra una interrupción, pero no permite continuar donde se dejó. Si necesitas reanudar de verdad, hay que añadir carga del JSON existente y saltar las claves ya presentes; hoy no está implementado.

### 8.6 Metadatos

`collect_environment()` guarda:

```text
timestamp_utc, platform, machine, processor, cpu_count, ram_gb,
python_version, packages{qiskit, qiskit_aer, numpy, pandas, scipy, ortools}
```

Se recoge **antes** de resolver y se escribe con el primer guardado. La filosofía es que el entorno se registre solo, no que se rellene a mano después. Si `psutil` falta, los campos de RAM/CPU quedan en `null` en lugar de romper el run.

### 8.7 Orden de solvers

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

El orden no es casual: los exactos primero (fijan la referencia), luego los aproximados de más barato a más caro (greedy, SA, QAOA), y la escritura al final de cada instancia.

**Matiz sobre la puerta:** el diagrama dice “Same F0 and same x?”, pero el runner sólo compara `F0` (`|CP-SAT − exhaustive| < 1e-9`). La igualdad de `x` la comprueba `verify_exact.py`, que es donde tiene sentido exigirla. Si quieres que el runner también aborte por discrepancia de vector, es un cambio de una línea, pero no está hoy.

### 8.8 Secuencia detallada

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

### 8.9 Lo que el runner no hace

- No ejecuta sensibilidades (`tau`, `role`, pesos alternativos, `p = 2`, `K_LOW/K_HIGH`).
- No genera figuras ni tablas de análisis: las tablas del manuscrito se generan con `scripts/render_results_section75.py` (Inglés, §7.5) y las del informe español con `scripts/render_resultados_section13.py` (§13). Las figuras son un trabajo aparte.
- No valida el esquema del JSON contra un JSON Schema formal.
- No comprueba los hashes de los CSV; eso es responsabilidad de `check_env.py --hashes`.
- No reanuda ejecuciones interrumpidas (§8.5).

---

## 9. Las tres verificaciones

Antes de creer un resultado, se ejecutan tres scripts en orden. Ninguno es decorativo: cada uno cubre una clase distinta de error.

### 9.1 `check_env.py` — ¿el stack es el congelado?

Comprueba Python 3.12.x y las versiones exactas:

| Paquete | Versión exigida |
|---|---|
| `qiskit` | 2.5.1 |
| `qiskit_aer` | 0.17.2 |
| `numpy` | 2.5.1 |
| `pandas` | 3.0.5 |
| `scipy` | 1.18.0 |
| `ortools` | 9.15.6755 |
| `matplotlib` | 3.11.1 |

Si algo no coincide, imprime `EXPECTED …` y devuelve código de salida 1. Con `--hashes`, además verifica los SHA-256 (§2.6). En la copia reportada los cuatro ficheros están presentes y coinciden; si faltase un `.tar.xz`, imprimiría `NOT AVAILABLE` para él y **no fallaría** por ello, pero sí falla si un CSV extraído cambió.

Después imprime el bloque de metadatos de ejecución, que es el mismo que acabará en el JSON.

### 9.2 `verify_exact.py` — ¿las dos referencias coinciden y la penalización es sana?

Para cada `n`, comprueba tres cosas:

1. `|F0(exhaustive) − F0(CP-SAT)| < 1e-9`;
2. que ambos devuelvan el mismo `x` (gracias al desempate lexicográfico común);
3. que el mínimo de `xᵀQx` sobre los `2ⁿ` vectores sea factible y valga `min xᵀQ0x − P K²`.

Salida esperada:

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

La tercera comprobación es la que protege a QAOA: si el mínimo penalizado fuese infactible, el circuito estaría optimizando hacia estados prohibidos y todas sus métricas serían basura.

### 9.3 `qaoa_ansatz_probe.py` — ¿el circuito implementa el QUBO?

Seis comprobaciones, con los valores realmente obtenidos:

| Comprobación | Qué mide | Resultado |
|---|---|---|
| Consistencia del objetivo (n = 8) | `max abs(xᵀQ0x − F0)` en portafolios factibles | `3.43 × 10⁻⁶` (cuantización) |
| Mapeo a Ising (n = 8) | `max abs(xᵀQx − ⟨H⟩)` sobre los `2ⁿ` estados | `1.42 × 10⁻¹⁴` |
| Expectativa del ansatz | `⟨H⟩` del circuito frente a fuerza bruta | `−3.046694878106` vs `−3.046694878106` |
| Muestreo Aer | que el circuito aplanado se puede ejecutar | 172 estados únicos, 5.0 ms |
| Penalización | mínimo penalizado vs factible | ambos `−18.027873` |
| Circuito manual retirado | manual vs ansatz sobre el mismo QUBO | `−2.036014` vs `−4.668514` |

Las dos últimas filas merecen explicación.

**Penalización:** en n = 8, `min xᵀQx = −18.027873` y coincide con el mínimo restringido a `Σx = 3`. Eso confirma que `P = 2` basta para que el paisaje no premie violar la cardinalidad.

**Circuito manual:** el solver retirado da `−2.036014` donde el correcto da `−4.668514`. La razón está en su docstring: aplica `rz(2γQ_ii)` y `rzz(2γQ_ij)` directamente, de modo que la fase depende de `z_i = 1 − 2x_i` en lugar de `x_i`. Sobre las variables espín da `19.705409`, que es un objetivo distinto. No es un bug de sintaxis: es un error de modelado, y por eso el archivo se conserva con una advertencia y no se importa desde ningún script activo.

Además, el probe mide el coste por expectativa: 1.27 ms en n = 8 y 54.07 ms en n = 16, con profundidades 42 y 90. Es la evidencia de que la vectorización de la expectativa hace viable n = 16.

### 9.4 La secuencia completa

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

### 9.5 Lo que estas verificaciones no prueban

- **No prueban corrección física del hardware**: todo es simulación sin ruido.
- **No prueban que el modelo de riesgo sea el “correcto”**: sólo que es consistente con el protocolo.
- **No cierran la cadena de custodia de los datos**: en esta copia los `.tar.xz` y los CSV están presentes y sus hashes coinciden, pero la verificación depende de que esos ficheros se conserven (§2.6).
- **No validan el esquema del JSON**: un campo podría faltar y los scripts de análisis fallarían después.
- **No estiman incertidumbre estadística**: 30 y 10 semillas no dan intervalos fiables.
- **No comprueban que `P = 2` sea suficiente para todos los tamaños**: sí lo hacen para los seis del benchmark, que es lo relevante aquí.

---

## 10. Mapa archivo por archivo

### 10.1 Árbol

```text
experiment/
├── requirements-frozen.txt            stack exacto
├── README.md                          documentación normativa (EN)
├── LEEME.md                           documentación normativa (ES)
├── GUIA.md                            este documento
├── data/
│   ├── raw/                           .tar.xz originales + CSV extraídos
│   └── processed/
│       ├── kri_device_details_tau99.csv
│       └── risk_scenarios_tau99_neutral.csv
├── results/
│   ├── experiment_results.json        resultados corregidos (autoritativos)
│   ├── qaoa_probe.json                evidencia del circuito
│   ├── run_2026-10-26.log             log de la campaña corregida
│   ├── superseded_2026-10-24/         resultados invalidados + NOTE.md
│   └── superseded_2026-10-26/         ejecución previa al arreglo — no usar
├── scripts/
│   ├── check_env.py
│   ├── make_fig2_benchmark.py
│   ├── run_risk_compiler.py
│   ├── run_experiment.py
│   ├── verify_exact.py
│   └── qaoa_ansatz_probe.py
├── src/
│   ├── optimization/{controls,mapping,qubo_builder}.py
│   ├── risk_compiler/kri_calculator.py
│   ├── solvers/{exhaustive,ortools_solver,greedy,sa,qaoa_solver,qaoa_solver_manual}.py
│   └── utils/{config,environment,mappings}.py
├── tests/
│   └── test_control_order.py          regresión del prefijo congelado
├── archive/                           scripts ad-hoc y docs antiguos
└── notebooks/                         (vacío)
```

### 10.2 `scripts/`

| Archivo | Líneas | Para qué | Si lo borras… |
|---|---|---|---|
| `check_env.py` | 126 | Valida versiones y hashes | Pierdes la garantía de reproducibilidad del stack |
| `make_fig2_benchmark.py` | 315 | Genera `../Fig2_AURORAQ_Benchmark.pdf` | No puedes regenerar la figura metodológica |
| `run_risk_compiler.py` | 29 | CSV crudos → `data/processed/` | No puedes regenerar `rho` |
| `run_experiment.py` | 276 | Orquesta los seis tamaños | No hay resultados |
| `verify_exact.py` | 85 | Tres invariantes exactas | No detectas errores de formulación |
| `qaoa_ansatz_probe.py` | 389 | Evidencia del circuito | Pierdes la trazabilidad de por qué `QAOAAnsatz` |

`check_env.py` es el único que no importa nada del proyecto salvo `config` y `environment`: se puede ejecutar incluso si el resto está roto, que es justo lo que quieres de un chequeo de entorno.

`qaoa_ansatz_probe.py` es el más largo y el más “de laboratorio”: contiene funciones auxiliares (`basis_bits`, `brute_force_energies`, `manual_circuit`, `timing_probe`) que no se usan en producción. Su valor es que documenta **cómo se decidió** usar `QAOAAnsatz` y qué se comparó. Si algún día se cuestiona la implementación cuántica, este script es la respuesta.

### 10.3 `src/optimization/`

| Archivo | Líneas | Contenido | Depende de |
|---|---|---|---|
| `controls.py` | 30 | Catálogo, orden congelado, capacidades | — |
| `mapping.py` | 88 | `RAW_A` 21×16, reordenación al orden congelado y normalización por filas | `controls` |
| `qubo_builder.py` | 130 | `Q0`, `Q`, métricas, invariantes, alineación de `rho` | `controls`, `mapping`, `config` |

`mapping.py` es el sitio donde vive la matriz de aplicabilidad. Sus cuatro `0.2` para C13 son la única concesión a un valor no binario, y están comentados en el propio archivo (“C13 has 0.2 only for infrastructure scenarios with broker”). Si alguien “limpia” esos valores a 1, cambia el óptimo de n = 6.

**Lección del 26 de octubre de 2026:** las columnas de `RAW_A` siguen el orden numérico C1…C16, no el orden congelado. `mapping.py` debe **reordenarlas primero y truncar después**; hacerlo al revés produce prefijos equivocados (n = 6 habría sido C1–C6). El archivo contiene aserciones y `tests/test_control_order.py` comprueba la permutación, el prefijo y la alineación de `rho`.

`qubo_builder.py` calcula `b`, `d` y `c` en el constructor, para los 16 controles, y luego los recorta. Es una decisión de eficiencia y de consistencia: los valores de un control no dependen del tamaño del prefijo. Además reindexa `rho` por `RISK_SCENARIOS` y rechaza identificadores ausentes o valores no finitos, para que el orden de las filas del CSV no pueda alterar los pesos en silencio.

### 10.4 `src/risk_compiler/`

Un solo archivo, `kri_calculator.py` (120 líneas), con dos métodos públicos:

- `compute_kri_for_tau(tau)` → DataFrame por (dispositivo, amenaza) con `kri_v`, `kri_s`, `kri_d`, `e_device`, `n_windows`.
- `build_risk_scenarios(kri_df, tau, impact_profile)` → DataFrame por R1–R21 con `evidence`, `impact`, `risk_raw`, `rho`.

No hay clases auxiliares ni caching. El CSV de 724 MB se carga entero en memoria (≈ 8 columnas útiles, pero `read_csv` parsea todo). Es aceptable en la máquina de referencia; en una con menos RAM habría que usar `usecols`.

### 10.5 `src/solvers/`

| Archivo | Líneas | Clase | Notas |
|---|---|---|---|
| `exhaustive.py` | 29 | `ExhaustiveSolver` | `2ⁿ` con filtro, desempate implícito |
| `ortools_solver.py` | 95 | `OrtoolsSolver` | `z_ij`, escala `10⁶`, dos fases |
| `greedy.py` | 41 | `GreedySolver` | `K` pasos, empate por índice |
| `sa.py` | 47 | `SASolver` | swaps, geométrica, 200 niveles |
| `qaoa_solver.py` | 227 | `QAOASolver` | `QAOAAnsatz`, COBYLA, Aer |
| `qaoa_solver_manual.py` | 104 | `QAOASolverManual` | **retirado**, advertencia en docstring |

Los cinco primeros comparten interfaz informal: `solve(Q, n, K, ...)` devuelve un dict con `x` y `F0` (y cada uno añade lo suyo). No hay clase base ni `Protocol`; es Python de script, no una librería. La ventaja es que se lee de un vistazo; el coste es que un cambio de firma hay que buscarlo en el runner.

`qaoa_solver_manual.py` no se importa desde ningún sitio activo. Se conserva porque:
1. documenta el error de modelado que motivó la reescritura;
2. el probe lo compara explícitamente;
3. borrarlo haría incomprensible el `NOTE.md` de los resultados invalidados.

### 10.6 `src/utils/`

| Archivo | Líneas | Contenido |
|---|---|---|
| `config.py` | 50 | Rutas, hashes, features de KRI, pesos, `P`, semillas, tolerancia |
| `environment.py` | 57 | `collect_environment()` |
| `mappings.py` | 70 | 38 dispositivos → 4 activos; 21 escenarios |

`config.py` es el “panel de control” congelado. Merece la pena conocer sus claves:

| Clave | Valor | Se usa en |
|---|---|---|
| `ROOT`, `DATA_DIR`, `RAW_DIR`, `PROCESSED_DIR`, `RESULTS_DIR` | rutas | todo |
| `raw_file(name)` | resuelve `data/raw/` y raíz | risk compiler, check_env |
| `HASH_ATTACK`, `HASH_BENIGN` | hashes de `.tar.xz` | check_env |
| `HASH_ATTACK_CSV`, `HASH_BENIGN_CSV` | hashes de los CSV | check_env |
| `KRI_V_FEATURE`, `KRI_S_FEATURES`, `KRI_D_FEATURES` | 7 features | kri_calculator |
| `QUBO_PRECISION` | 6 | (documental; el builder usa `precision=6`) |
| `PENALTY` | 2.0 | qubo_builder |
| `OBJ_WEIGHTS_MAIN` | (0.60, 0.25, 0.15) | runner, builder |
| `OBJ_WEIGHTS_SENS1`, `OBJ_WEIGHTS_SENS2` | (0.75, 0.15, 0.10), (0.50, 0.25, 0.25) | Ejecutados en §13 |
| `QAOA_SEEDS` | 260813–260822 | runner |
| `SA_SEEDS` | 261813–261842 | runner |
| `NEAR_OPT_TOL` | 0.01 | runner, QAOA |

### 10.7 `archive/`

Scripts del primer intento, cuando la formulación era triangular y el QAOA era manual, más una copia de seguridad de `GUIA.md`, `README.md` y `LEEME.md` anterior al arreglo del orden de controles (`archive/docs_pre_control_order_fix_2026-10-26/`). No se ejecutan ni se importan. Su función es arqueológica: si alguien encuentra una tabla antigua, aquí está el código o el documento que la produjo.

`results/superseded_2026-10-24/NOTE.md` explica por qué esos resultados no valen. Es el complemento documental de `archive/`.

### 10.8 `results/`

| Ruta | Estado | Contenido |
|---|---|---|
| `experiment_results.json` | **válido** | 6 instancias + `meta` de la ejecución corregida |
| `qaoa_probe.json` | **válido** | Evidencia de la implementación de QAOA corregida |
| `run_2026-10-26.log` | **válido** | Log de consola de la campaña corregida |
| `superseded_2026-10-24/` | **inválido** | Resultados del primer intento + `NOTE.md` |
| `superseded_2026-10-26/` | **inválido** | Ejecución previa al arreglo del orden de controles |

`experiment_results.json` es el único artefacto que consumen los análisis. Contiene `qubo_unpenalised` de cada instancia, lo que permite re-puntuar soluciones sin reconstruir el builder (útil para auditar).

### 10.9 `data/`

`data/raw/` contiene los dos `.tar.xz` originales y los dos CSV extraídos; `check_env.py --hashes` verifica los cuatro. `data/processed/` contiene los ficheros primarios con `tau99` y los generados por la campaña de sensibilidad (`tau95`, `tau995`, `tau99_role` y sus `kri_device_details_*`). Los resultados se separan en `results/experiment_results.json` (primario) y `results/sensitivity_results.json` (sensibilidades).

### 10.10 `requirements-frozen.txt` y el entorno

El `venv` **no** vive dentro de Google Drive: está en `~/.venvs/aurora-q`. La razón es práctica: sincronizar decenas de miles de ficheros pequeños de un entorno virtual por una carpeta en la nube es lento y propenso a corrupción. Los comandos de la guía asumen esa ruta; si usas otra, sustitúyela.

`requirements-frozen.txt` fija versiones exactas, no rangos. Es lo que hace que `check_env.py` pueda exigir igualdad estricta.

### 10.11 Restos de repositorios accidentales

Hubo un subdirectorio `AURORA-Q_Experimental/` con un repositorio git creado por accidente o por una herramienta, con un único commit inicial cuyo contenido era sólo `.gitattributes`. **Nunca formó parte del pipeline** y ya no está en esta copia. Si reaparece, se puede ignorar; antes de borrarlo, confirma que no contiene trabajo tuyo.

---

## 11. Decisiones de diseño y trade-offs

Esta sección es el “por qué” del código. Cada fila es una decisión que alguien podría cuestionar, con la alternativa que se descartó y el precio que se paga.

| # | Decisión | Alternativa descartada | Por qué | Consecuencia |
|---|---|---|---|---|
| 1 | QAOA con `QAOAAnsatz` de Qiskit | Circuito manual con `rz`/`rzz` | El manual fasea variables espín, no binarias (§9.3) | Dependes de la API de Qiskit; a cambio, el circuito es correcto y auditable |
| 2 | `flatten=True` + `.decompose()` | Ansatz perezoso por defecto | La instrucción opaca `QAOA` rompe Aer y explota en n = 16 | Circuito más profundo en el JSON, pero ejecutable |
| 3 | Expectativa como `energies @ probabilities` | Estimar midiendo en cada evaluación | `H` es diagonal; el producto escalar es exacto | Optimización 100–1000× más rápida; el circuito sigue siendo QAOA |
| 4 | Puntuar todo con `Q0` | Puntuar con `Q` (penalizado) | El protocolo exige una función común; `Q` añade `−PK²` | QAOA se re-puntúa; sin ello su gap sería falso |
| 5 | Matriz simétrica con pares a la mitad | Triángulo superior con pares completos | `xᵀQx` cuenta cada par dos veces | `xᵀQ0x = F0` exacto; si lo cambias, se duplica el solape |
| 6 | Cuantizar a 6 decimales | Dejar `float64` completo | Fija la matriz que se reporta y hace CP-SAT entero | Error de hasta `6 × 10⁻⁶`; aceptado y medido |
| 7 | CP-SAT con `z_ij` y escala `10⁶` | Usar un solver cuadrático nativo | OR-Tools es lineal entero; la linearización es explícita | Modelo más grande, pero verificable y determinista |
| 8 | Desempate lexicográfico en dos fases | Dejar que cada solver elija su óptimo | Permite exigir igualdad de `x`, no sólo de `F0` | Dos pasadas de CP-SAT; coste despreciable |
| 9 | Prefijos del orden congelado | Muestrear subconjuntos aleatorios de 16 | El benchmark es una secuencia anidada | n = 14 repite n = 12; hay que reportarlo, no ocultarlo |
| 10 | Dos solvers exactos | Sólo enumeración | Validación independiente de la formulación | Duplica el código exacto; el runner aborta si discrepan |
| 11 | `T0 = 1.0` sin reescalar | Ajustar `T0` al orden de `F0` | Reescalar sería tuning post-hoc | SA parece mala en n = 6; se documenta la causa |
| 12 | 10 semillas QAOA / 30 SA | 1 semilla o 100 | Cubre variabilidad sin disparar el coste | Sin intervalos de confianza formales |
| 13 | Un único JSON sobrescrito | Un fichero por ejecución | Simplicidad y un solo artefacto que analizar | Un run nuevo borra el anterior; hay que copiarlo |
| 14 | `venv` fuera de Google Drive | `.venv` dentro del proyecto | La sincronización de miles de ficheros es frágil | Ruta absoluta `~/.venvs/aurora-q` en todos los comandos |
| 15 | Archivar en vez de borrar | Eliminar el primer intento | Trazabilidad de por qué se reescribió | `archive/` y `superseded_…/` permanecen |
| 16 | Simulación sin ruido | Modelo de ruido o hardware | El protocolo no incluye ruido | No se puede hablar de rendimiento real |
| 17 | Perfil `neutral` como primario | Perfil `role` por criticidad | Es el que fija el protocolo | La sensibilidad de impacto se ejecuta en §13 |

### 11.1 Las tres decisiones que más consecuencias tienen

**1. La convención simétrica.** Es la diferencia entre un experimento válido y uno que puntúa dos veces el solape. Si sólo recuerdas una cosa de esta guía, que sea la invariante `xᵀQ0x = F0` y su comprobación barata.

**2. Puntuar con `Q0`.** QAOA optimiza `Q` porque necesita la restricción en el paisaje, pero se evalúa con `Q0` porque el ranking debe ser común. Mezclar ambas produce comparaciones con un desplazamiento constante de `P K²` (8, 18, 32, 50, 50 y 72 para los seis tamaños). Es un error fácil de cometer y difícil de detectar a ojo.

**3. No reescalar SA.** Es la decisión más discutible del proyecto desde un punto de vista de ingeniería, y la más defendible desde un punto de vista de protocolo. Si se reescalara `T0`, SA mejoraría y la comparación con QAOA cambiaría; pero ya no sería el experimento preregistrado. La guía documenta el efecto para que nadie lo interprete como “SA es intrinsicamente peor”.

### 11.2 Deuda técnica consciente

| Deuda | Impacto | Cuándo pagarla |
|---|---|---|
| `run_risk_compiler.py` sin argumentos | No se pueden lanzar sensibilidades de `tau`/`impact` | Fase 1 |
| `int(tau*100)` colisiona para 0.995 | Nombre de fichero ambiguo (`tau99`) | Al parameterizar |
| Sin reanudación del JSON primario | Un corte tardío obliga a repetir todo | Resuelto; `run_sensitivity.py` tiene `--resume` |
| `get_normalized_m(n_controls=16)` fijo | Añadir un control exige tocar el builder | Si cambia el catálogo |
| Sin `metrics.py` | Las métricas se recalculan en cada script | Fase 1 |
| Sin análisis/figuras | Los números no se convierten en tablas del paper | Fase 3 |

---

## 12. Un caso completo: n = 6

Esta sección sigue una instancia de principio a fin con los números reales. Sirve como test de lectura: si entiendes cada paso, entiendes el experimento.

### 12.1 Punto de partida

`n = 6`, `K = 2`. Controles disponibles: C2, C16, C1, C4, C9, C13 (los seis primeros del orden congelado). Portafolios factibles: `C(6,2) = 15`. Pesos: `(0.60, 0.25, 0.15)`. Penalización: `P = 2`.

### 12.2 Construcción de `Q0`

Los valores que entran:

```text
b = [0.168186, 0.168186, 0.168186, 0.168186, 0.065717, 0.007522]
c = [0.75,      0.75,      1.00,      1.00,      0.50,      0.50]
```

La diagonal (con `w3 / K = 0.15 / 2 = 0.075`):

```text
Q0[0,0] = −0.60 × 0.168186 + 0.075 × 0.75 = −0.044662   (C2)
Q0[1,1] = −0.60 × 0.168186 + 0.075 × 0.75 = −0.044662   (C16)
Q0[2,2] = −0.60 × 0.168186 + 0.075 × 1.00 = −0.025912   (C1)
Q0[3,3] = −0.60 × 0.168186 + 0.075 × 1.00 = −0.025912   (C4)
Q0[4,4] = −0.60 × 0.065717 + 0.075 × 0.50 = −0.001930   (C9)
Q0[5,5] = −0.60 × 0.007522 + 0.075 × 0.50 = +0.032987   (C13)
```

Los pares usan `0.25 / (K(K−1)) = 0.25 / 2 = 0.125` veces el solape. Por ejemplo `d[C2, C13] = 0.044724`, luego `Q0[0,5] = 0.005590`; `d[C2, C16] = 1.0`, luego `Q0[0,1] = 0.125`.

### 12.3 Referencia exacta

La enumeración de los 15 factibles encuentra el mínimo en

```text
x* = [0, 1, 0, 0, 0, 1]        →  {C16, C13}   (empatado con {C2, C13})
F0 = −0.000495 (Q0 cuantizada); −0.000494 a precisión completa
B  = 0.175708     TCI = 0.175708     TGI = 0.824292
D  = 0.044724
C  = 0.625
```

Comprobación de la descomposición a precisión completa:

```text
−0.60 × 0.175708 = −0.105425
+0.25 × 0.044724 = +0.011181
+0.15 × 0.625000 = +0.093750
                   ─────────
                   −0.000494  ✓
```

La `Q0` guardada está redondeada a seis decimales y da `xᵀQ0x = −0.000495`; la diferencia de `10⁻⁶` es el error de cuantización documentado en §5.2. El óptimo es casi cero, y esa es la causa de que los gaps relativos de n = 6 sean tan grandes.

### 12.4 Segunda referencia

CP-SAT, con el mismo `Q0` y la restricción `Σx = 2`, devuelve el mismo valor (`status = OPTIMAL`, `proven_optimal = True`, 3.024 ms) y el mismo óptimo salvo el desempate entre C2 y C16. La puerta exacta se satisface y el run continúa.

### 12.5 Greedy: un empate que parece un acierto

Greedy construye desde cero. Primer paso: C2 y C16 tienen exactamente la misma ganancia (sus filas son idénticas, y con `x` vacío sólo cuenta la diagonal). El desempate por menor índice elige **C2**. Segundo paso: añade **C13**. Resultado:

```text
x = [1, 0, 0, 0, 0, 1]        →  {C2, C13}
F0 = −0.000495                 gap = 0.0
```

No es “el óptimo” en el sentido de coincidir con `x*`, es **un** óptimo empatado. El JSON lo marca con `gap = 0.0`, que es correcto: la función objetivo no distingue. Si en un análisis se compara “¿acertó el portafolio?”, hay que decidir si se compara `x` o `F0`; el protocolo compara `F0`.

### 12.6 SA: el gap del 10 422 %

30 semillas: 13 alcanzan el óptimo y 17 se quedan en el mismo portafolio local, `{C2, C9}`, con `F0 = 0.051094`. La mediana es `0.051094`, y el gap relativo:

```text
(0.051094 − (−0.000495)) / 0.000495 = 104.2202
```

De ahí el “104.22” (10 422 %) que parece catastrófico. En términos absolutos la diferencia es `0.051589`, y el óptimo es casi cero. Es un artefacto de la normalización relativa, no una medida de “cuánto peor” en un sentido útil. El IQR es también `104.2202` porque los 30 runs sólo toman dos valores: óptimo o el mismo mínimo local.

La causa es la temperatura: con `T0 = 1.0` y `ΔF ≈ 0.052`, la probabilidad de aceptar un empeoramiento es `exp(−0.052) ≈ 0.95`; la cadena deambula hasta que el enfriamiento la congela. Que 13 semillas acierten demuestra que el óptimo es alcanzable; que 17 no lo hagan demuestra que el schedule no lo busca de forma fiable.

### 12.7 QAOA: diez semillas, diez aciertos

Con `p = 1`, dos parámetros y 1 024 shots, las diez semillas encuentran el óptimo. Un ejemplo, semilla `260813`:

```text
β, γ            = 2.022, 6.006
evaluaciones    = 28
profundidad     = 30
masa factible   = 0.4883
masa óptima     = 0.0771
mejor muestra   = [1,0,0,0,0,1]   F0 = −0.000495   gap = 0
moda            = [0,0,0,0,1,1]   F0 = +0.041999   gap = 85.846464
prob. de la moda= 0.1797
```

Detalle pedagógico: la **moda** es un portafolio malo (`{C9, C13}`, gap 85.85) con un 18.0 % de probabilidad, mientras la mejor muestra es óptima con sólo un 7.7 % de masa. Si se reportara “lo que QAOA elige”, se concluiría lo contrario de lo que muestran los datos. Por eso el solver guarda ambas cosas y el análisis usa la mejor muestra para el gap, y la masa para la confianza.

Las diez semillas:

| Semilla | Gap | Masa óptima | Masa factible | Evaluaciones |
|---|---|---|---|---|
| 260813 | 0.0000 | 0.0771 | 0.4883 | 28 |
| 260814 | 0.0000 | 0.0303 | 0.2285 | 28 |
| 260815 | 0.0000 | 0.0879 | 0.5215 | 46 |
| 260816 | 0.0000 | 0.0576 | 0.4268 | 37 |
| 260817 | 0.0000 | 0.0303 | 0.2178 | 22 |
| 260818 | 0.0000 | 0.0596 | 0.4248 | 41 |
| 260819 | 0.0000 | 0.0732 | 0.5039 | 29 |
| 260820 | 0.0000 | 0.0869 | 0.4971 | 54 |
| 260821 | 0.0000 | 0.0576 | 0.4893 | 67 |
| 260822 | 0.0000 | 0.0479 | 0.2324 | 36 |

La dispersión de masas (3 %–9 %) y de evaluaciones (22–67) muestra que el paisaje de dos parámetros tiene mesetas y óptimos locales: dos semillas pueden converger a ángulos parecidos con distinto número de evaluaciones. Es normal en COBYLA.

### 12.8 Lo que se guarda

El registro de la instancia contiene:

```text
n, K, qubo_unpenalised (6×6),
exact   {x, F0, metrics, feasible_count = 15, time},
ortools {x, F0, status, proven_optimal, time},
greedy  {x, F0, gap, metrics, time},
sa      {runs[30], summary{count, median, best, worst, iqr}, time},
qaoa    {runs[10], summary{…, hit rates, masses}, time}
```

Y el `meta` global con `tau`, perfil, pesos, penalización, `p`, shots, semillas y entorno.

### 12.9 Las tres lecciones de n = 6

1. **Hay óptimos múltiples.** C1, C2, C4 y C16 comparten cobertura; C2 y C16 comparten además burden, por eso el óptimo de n = 6 empata sólo entre `{C2, C13}` y `{C16, C13}`. El desempate decide cuál se reporta. Comparar vectores sin tenerlo en cuenta produce “fallos” falsos.
2. **El gap relativo engaña cerca de cero.** En n = 6, `F0* = −0.000495`: hay que reportar siempre el gap y la diferencia absoluta.
3. **La moda no es la respuesta.** En QAOA, “estado más probable” y “mejor estado observado” son preguntas distintas.

---

## 13. Recetario

### 13.1 Reproducir todo desde cero

```bash
cd experiment

# 0. Entorno
~/.venvs/aurora-q/bin/python scripts/check_env.py
~/.venvs/aurora-q/bin/python scripts/check_env.py --hashes

# 1. Regenerar instancias (sólo si los CSV cambiaron o no existen)
~/.venvs/aurora-q/bin/python scripts/run_risk_compiler.py

# 2. Verificar la formulación antes de gastar tiempo
~/.venvs/aurora-q/bin/python scripts/verify_exact.py
~/.venvs/aurora-q/bin/python scripts/qaoa_ansatz_probe.py

# 3. Experimento principal (unos minutos)
~/.venvs/aurora-q/bin/python scripts/run_experiment.py

# 4. Comprobar el resultado
~/.venvs/aurora-q/bin/python scripts/verify_exact.py
```

Antes del paso 3, copia el JSON actual si quieres conservarlo: el runner lo sobrescribe.

### 13.2 Ejecutar un solo tamaño

`run_experiment.py` importa `BENCHMARK_SIZES`, pero puedes sustituir el atributo del módulo antes de llamar a `main()` y redirigir la salida para no sobrescribir el JSON primario. Receta verificada:

```bash
~/.venvs/aurora-q/bin/python - <<'PY'
import pathlib, sys
sys.path.insert(0, 'scripts')
import run_experiment

run_experiment.BENCHMARK_SIZES = [8]          # sólo n = 8
run_experiment.RESULTS_DIR = pathlib.Path('results/tmp')   # no toca el principal
run_experiment.main()
PY
```

Salida esperada (n = 8): `EXACT F0=-0.027873`, `GREEDY gap=0.0`, SA 0/30 aciertos (mediana del gap 0.469827), QAOA 10/10.

Funciona porque `main()` lee `BENCHMARK_SIZES` y `RESULTS_DIR` como globales del módulo. El mensaje final imprime la ruta “oficial” de forma literal, así que ignóralo: el fichero real es el que hayas puesto en `RESULTS_DIR`.

Si prefieres no escribir un script, edita temporalmente `BENCHMARK_SIZES` en `controls.py` y restaura después. En ese caso **sí** se reconstruye el JSON primario con un solo tamaño.

No hay todavía un flag `--sizes`; añadirlo es parte del trabajo pendiente de la Fase 1.

### 13.3 Cambiar `tau` (hoy requiere parchear)

El compilador no acepta argumentos. El parche mínimo:

```python
# scripts/run_risk_compiler.py
import argparse
...
ap = argparse.ArgumentParser()
ap.add_argument("--tau", type=float, default=0.99)
ap.add_argument("--impact", default="neutral")
args = ap.parse_args()
tau, impact = args.tau, args.impact
tag = "995" if abs(tau - 0.995) < 1e-9 else str(int(round(tau * 100)))
kri_df = calc.compute_kri_for_tau(tau=tau)
kri_df.to_csv(PROCESSED_DIR / f"kri_device_details_tau{tag}.csv", index=False)
risk_df = calc.build_risk_scenarios(kri_df, tau=tau, impact_profile=impact)
risk_df.to_csv(PROCESSED_DIR / f"risk_scenarios_tau{tag}_{impact}.csv", index=False)
```

**Trampa:** `int(0.995 * 100) = 99`, que colisiona con `0.99`. Por eso el `tag` especial. En el runner, `TAU` y el nombre del fichero se construyen con `int(TAU * 100)`, así que también hay que ajustarlo allí.

Después hay que decidir si el nuevo `tau` es una **sensibilidad** (no toca el run primario) o un **cambio de protocolo** (invalida todo). Es lo primero: todas las sensibilidades usan `results/sensitivity_results.json` y no modifican `results/experiment_results.json`.

### 13.4 Cambiar los pesos

Los pesos viven en `config.py`:

```python
OBJ_WEIGHTS_MAIN  = (0.60, 0.25, 0.15)
OBJ_WEIGHTS_SENS1 = (0.75, 0.15, 0.10)
OBJ_WEIGHTS_SENS2 = (0.50, 0.25, 0.25)
```

`build_unpenalised_qubo(n, K, weights=...)` acepta el argumento, pero el runner primario siempre usa el de por defecto (`MAIN`). Para las sensibilidades se usa `run_sensitivity.py`, que construye un QUBO propio para cada variante.

1. construir `Q0` con los pesos alternativos;
2. reejecutar **todos** los solvers (los óptimos cambian);
3. guardar en un JSON distinto, con `objective_weights` actualizado en `meta`.

No reutilices los `x` del run principal: un portafolio óptimo con unos pesos no lo es con otros.

### 13.5 Cambiar `K`

`K_MAIN` está en `controls.py`. Cambiarlo cambia `Q0` (la carga se divide por `K`, el coeficiente de par también) y por tanto **cambia la función objetivo**, no sólo la restricción. Dos instancias con distinto `K` no son comparables directamente.

Si lo que quieres es estudiar el efecto de la capacidad, usa `K_LOW`/`K_HIGH` como sensibilidad y reporta cada `K` por separado. La campaña de sensibilidad los ejecuta con sus propios óptimos exactos (ver §13).

### 13.6 Añadir un control

Requiere cuatro cambios coordinados:

1. **Catálogo:** añadir la entrada en `CONTROLS` con `id`, `name`, `burden`.
2. **Matriz:** añadir una columna a **las 21 filas** de `RAW_A`.
3. **Orden:** insertar el id en `CONTROL_ORDER` (y decidir en qué posición; afecta a los prefijos).
4. **Dimensiones:** `qubo_builder.py` llama a `get_normalized_m(n_controls=16)` y construye `c_burden` sobre `CONTROL_ORDER`. Hay que sustituir el `16` por `len(CONTROL_ORDER)` o el recorte fallará.

Y después: reejecutar todo, regenerar figuras, actualizar el manuscrito. Un control nuevo es un **nuevo experimento**, no una ampliación incremental.

### 13.7 Depurar un desajuste de la invariante

Síntomas: `xᵀQ0x ≠ F0`, o los solvers discrepan, o CP-SAT y exhaustive no coinciden.

Checklist, en orden:

1. ¿La matriz es simétrica? `np.allclose(Q0, Q0.T)`.
2. ¿El coeficiente de par está dividido por 2? Comprueba un par conocido: n = 6, C2–C16 debería ser `0.125`.
3. ¿Se está evaluando con `xᵀQx` y no con `Σ_{j≤k}`?
4. ¿Se pasó `Q0` (no `Q`) a los solvers exactos?
5. ¿Se re-puntuó QAOA con `Q0`?
6. ¿El error es del orden de `1e-6`? Entonces es cuantización, no bug.
7. ¿Se cambió `CONTROL_ORDER` sin reejecutar? Los `x` guardados ya no valen.

### 13.8 Depurar QAOA

| Error | Causa | Solución |
|---|---|---|
| `AerError: unknown instruction: QAOA` | Falta `flatten=True` o `.decompose()` | Ambas cosas, en ese orden |
| El run se cuelga en n = 16 | Ansatz perezoso → exponencial 65 536² | `flatten=True` |
| `SparsePauliOp` con longitud incorrecta | Etiqueta de Pauli mal construida | Revisa `label[n-1-i]` |
| Energías desplazadas | Falta el término identidad | `const += Q_ii/2` y `pair/4` |
| `x` invertido | Una sola reversión de bits | Revisa `bitstring_to_x` |
| COBYLA no mejora | `maxiter`/`tol` o inicialización | Con `p=1` y 100 iteraciones debería converger; mira `n_evaluations` |

### 13.9 Errores frecuentes de ejecución

| Síntoma | Causa | Solución |
|---|---|---|
| `python: command not found` | No existe el venv en esa ruta | `ls ~/.venvs/aurora-q/bin/python` |
| `ModuleNotFoundError: src` | Ejecutaste desde fuera de `experiment/` | `cd experiment` o usa la ruta absoluta |
| `FileNotFoundError: risk_scenarios_tau99_neutral.csv` | No se generaron las instancias | Ejecuta `run_risk_compiler.py` |
| `FileNotFoundError: attack_samples_1sec.csv` | CSV movidos | Colócalos en `experiment/` o `data/raw/` |
| El JSON queda a medias | Run interrumpido | Está persistido por instancia; no se reanuda solo (§8.5) |
| Los resultados cambian entre runs | Semillas o versiones distintas | `check_env.py` y compara `meta` |

### 13.10 Dónde poner código nuevo

| Tipo | Sitio | Regla |
|---|---|---|
| Métricas y agregaciones | `src/analysis/metrics.py` | Funciones puras, sin I/O |
| Scripts de análisis | `scripts/render_results_section75.py`, `scripts/render_resultados_section13.py` | Generan las secciones de resultados desde los JSON |
| Figuras | `scripts/make_fig2_benchmark.py` (Fig2); `scripts/make_figures.py` (pendiente) | Sólo consumen tablas/JSON |
| Sensibilidades | `scripts/run_sensitivity.py` | Escriben `results/sensitivity_results.json`, nunca el primario |
| Experimentos ad-hoc | `archive/` | Nunca importados por el pipeline |

La regla general: **el pipeline primario no se toca para analizar**. Si un análisis necesita reconstruir `Q0`, que lo haga desde `qubo_unpenalised` del JSON o desde el builder, pero que no altere `run_experiment.py`.

---

## 14. Malentendidos frecuentes (FAQ)

**¿“SA” es simulated annealing o annealing cuántico?**
Simulated annealing clásico: swaps de cardinalidad fija con aceptación de Metropolis. No hay qubits, ni túnel, ni Hamiltonianos. En el manuscrito aparece como línea base clásica.

**¿Por qué `F0` es negativo y por qué en n = 6 está casi en cero?**
Porque es una función de coste con pesos que suman 1 y signos elegidos para que “mejor” sea “más pequeño”. En los seis óptimos es negativo: la cobertura compensa solape y carga. En n = 6 vale `−0.000495`, casi cero: con dos controles y ese reparto de riesgo, la cobertura apenas compensa. No es un error de signo.

**¿Por qué el gap de SA en n = 6 es 10 422 %?**
Porque el óptimo es `−0.000495`, casi cero, y el gap es relativo. La mediana de la diferencia absoluta es `0.051589`; 17 de las 30 semillas se quedan en el mismo mínimo local, `{C2, C9}`. Reporta ambas cifras.

**¿Por qué greedy acierta en los seis tamaños?**
Porque en estas instancias congeladas la elección miope coincide con el óptimo global en todos los prefijos. No es una garantía teórica: un paisaje con intercambios necesarios podría romperlo. El resultado corregido es gap 0.0 en n = 6, 8, 10, 12, 14 y 16.

**¿Por qué QAOA no encuentra el óptimo a n = 16?**
Con `p = 1` la familia de estados es demasiado rica en simetrías y demasiado pobre en expresividad: la masa sobre el óptimo mediana es 0 y no se muestrea. La mejor semilla se queda a un 3.75 % (`Gap_F = 0.037464`). La campaña de sensibilidad prueba `p = 2` en `n = 8,12,16`: sube los aciertos en `n = 12`, pero en `n = 16` el mejor caso empeora y el coste crece (`×7.8`); no cierra la brecha con el óptimo exacto.

**¿Por qué la moda de QAOA no es el óptimo?**
Porque “estado más probable” y “mejor estado” son preguntas distintas. En n = 6, semilla `260813`, la moda tiene un 18.0 % de masa y un gap de 85.85; el óptimo tiene un 7.7 %. Se guardan ambas y se reporta el gap de la mejor muestra.

**¿Por qué 1 024 shots?**
Es el valor congelado del protocolo. Da una resolución de `1/1024 ≈ 0.001` en probabilidad, suficiente para estimar masas del orden de `10⁻³` e insuficiente para las del orden de `10⁻⁴`. En n = 12 la mediana de `mass_optimal` es todavía `0.000977 ≈ 1/1024`; a partir de n = 14 cae a cero, porque la masa existe pero queda por debajo de la resolución del muestreo.

**¿Por qué 10 semillas para QAOA y 30 para SA?**
Porque el coste por semilla de QAOA crece rápido con `n`: en n = 16 es unas 6 veces el de SA (1.59 s frente a 0.26 s), y el total de QAOA duplica el de SA (15.9 s frente a 7.8 s). Con 30 semillas de QAOA el run tardaría todavía más sólo en el tamaño grande. 10 bastan para ver la tendencia (100 % → 100 % → 70 % → 60 % → 20 % → 0 %); 30 dan una distribución más estable para SA. No es una elección estadísticamente óptima, es un compromiso de coste.

**¿Por qué n = 14 repite el óptimo de n = 12?**
Porque los dos controles nuevos (C6, C12) nunca se eligen: no compensan su burden. El resultado es legítimo y debe reportarse como tal; eliminarlo del benchmark sería sesgar la serie.

**¿Por qué hay portafolios óptimos empatados?**
Porque C2 y C16 son indistinguibles en estos escenarios: misma cobertura, mismo burden y mismo solape. Cualquier combinación que intercambie uno por otro da la misma `F0`. C1 y C4 comparten la cobertura (`b = 0.168186`), pero su burden 4 los hace más caros y rompen el empate con C2/C16. En n = 6 hay dos óptimos, `{C2, C13}` y `{C16, C13}`; en n = 12 y n = 14 hay dos; en n = 8 hay dos; en n = 10 y n = 16 el óptimo es único. Los solvers desempatan de forma lexicográfica; el análisis debe comparar `F0`, no vectores.

**¿Por qué dos solvers exactos si la enumeración ya es exacta?**
Para validar la formulación de forma independiente. Si ambos coinciden, es muy improbable que un error de modelado haya pasado desapercibido. CP-SAT además documenta la linealización que usaría un solver industrial.

**¿Por qué puntuar QAOA con `Q0` si optimiza `Q`?**
Porque `Q` incluye `−PK²`, una constante que depende de `K`. Puntuar con `Q` haría que QAOA pareciese mejor o peor sólo por el tamaño de la instancia. El protocolo exige una función común.

**¿Hay ventaja cuántica?**
No se reclama. A n = 16, CP-SAT tarda 17 ms y QAOA 15.9 s en un simulador sin ruido (1.59 s por semilla). El interés es el escalado de la calidad con `p = 1`, no la velocidad.

**¿Por qué no se verifica el hash del `.tar.xz`?**
En esta copia sí se verifica: los dos archivos comprimidos y los dos CSV están en `data/raw/` y `check_env.py --hashes` devuelve `OK` para los cuatro. Si se elimina un `.tar.xz`, el script imprime `NOT AVAILABLE` para él en lugar de fingir una verificación.

**¿Se puede reanudar un run interrumpido?**
No. El JSON se guarda tras cada tamaño, pero un run nuevo empieza vacío y el primer guardado borra lo anterior. La persistencia protege contra un corte, no permite continuar.

**¿Por qué el JSON se sobrescribe?**
Para tener un único artefacto que analizar y evitar decenas de ficheros con nombres ambiguos. El precio es que hay que copiarlo antes de reejecutar.

**¿Por qué el `venv` está fuera del proyecto?**
Porque Google Drive sincroniza mal decenas de miles de ficheros pequeños. Un entorno corrupto por sincronización es un fallo difícil de diagnosticar.

**¿Puedo cambiar `T0` para que SA funcione mejor?**
Puedes, pero ya no sería este experimento. El protocolo lo congela; cambiarlo exige declararlo como nuevo experimento y reejecutar todo, incluida la comparación con QAOA.

---

## 15. Glosario y estado del proyecto

### 15.1 Glosario

| Término | Definición |
|---|---|
| **Activo (asset class)** | Agrupación de dispositivos: core_infrastructure, industrial_sensors, cameras, smart_plug_groups |
| **Benchmark** | Los seis pares `(n, K)`: (6,2), (8,3), (10,4), (12,5), (14,5), (16,6) |
| **Burden** | Coste ordinal de un control, 1–4; se normaliza a `[0.25, 1]` |
| **Control** | Medida de seguridad del catálogo de 16 |
| **CP-SAT** | Solver de programación entera de OR-Tools; aquí, referencia exacta nº 2 |
| **Factible** | Portafolio con exactamente `K` controles activos |
| **Gap** | `(F − F*)/abs(F*)`; 0 = óptimo |
| **Ising** | Representación del QUBO en Paulis Z, diagonal en la base computacional |
| **KRI** | Key Risk Indicator: V (volumen), S (estructura), D (disrupción) |
| **Instancia** | Un par `(n, K)` con su `Q0`, su óptimo y sus ejecuciones |
| **`p`** | Profundidad de QAOA; aquí `p = 1` (dos parámetros) |
| **Penalización `P`** | Peso de `(Σx − K)²`; aquí `P = 2` |
| **Portafolio** | Vector binario `x` de controles activos |
| **`Q0`** | QUBO sin penalización; `xᵀQ0x = F0` en el conjunto factible |
| **`Q`** | `Q0` + penalización; sólo QAOA la usa para buscar |
| **`rho`** | Peso normalizado de cada escenario de riesgo; suma 1 |
| **Semilla** | Entero que fija la aleatoriedad de SA o QAOA |
| **Solape (`d`)** | Jaccard ponderado por riesgo entre dos controles |
| **TCI / TGI** | Threat Coverage Index (`B`) / Threat Gap Index (`1 − B`) |

### 15.2 Qué está implementado y qué no

| Bloque | Estado | Evidencia |
|---|---|---|
| Compilador de riesgo (`tau = 0.99`, `neutral`) | Implementado | `data/processed/*.csv` |
| QUBO `Q0` y `Q`, invariantes | Implementado | `verify_exact.py` |
| Ising y QAOA con `QAOAAnsatz` | Implementado | `qaoa_ansatz_probe.py` |
| Cinco solvers y runner | Implementado | `experiment_results.json` |
| Metadatos de entorno | Implementado | `meta.environment` |
| Verificación exacta y de penalización | Implementado | `ALL CHECKS PASSED` |
| Sensibilidad de `tau` (0.95, 0.995) | Ejecutado | `results/sensitivity_results.json` §13 |
| Perfil de impacto `role` | Ejecutado | `results/sensitivity_results.json` §13 |
| Pesos alternativos (`SENS1`, `SENS2`) | Ejecutado | `results/sensitivity_results.json` §13 |
| `p = 2` en n = 8/12/16 | Ejecutado | `results/sensitivity_results.json` §13 |
| `K_LOW` / `K_HIGH` | Ejecutado | `results/sensitivity_results.json` §13 |
| `src/analysis/metrics.py` | **Pendiente** | — |
| `scripts/analyze_results.py` | **Pendiente** | — |
| `scripts/make_figures.py` | **Pendiente** (sólo queda Fig1) | — |
| `Fig2_AURORAQ_Benchmark.pdf` | **Generado** | `scripts/make_fig2_benchmark.py` |
| Sección 7 del manuscrito | **Borrador en `../RESULTS.md`** | 7 bloques LaTeX validados |
| `Fig1_AURORAQ_Workflow.pdf` | **Ausente en esta copia** | — |

### 15.3 Hoja de ruta

**Fase 1 — Cerrar el compilador y las métricas.**
Parametrizar `run_risk_compiler.py` (`--tau`, `--impact`, nombres sin colisión), crear `src/analysis/metrics.py` con agregaciones reutilizables y un esquema JSON canónico y reanudable.

**Fase 2 — Campaña de sensibilidad.**
Ejecutada con `scripts/run_sensitivity.py`. Resultados en `results/sensitivity_results.json`, secciones en `../../RESULTS.md` (§7.5) y `experiment/RESULTADOS.md` (§13). Las secciones se regeneran con `scripts/render_results_section75.py` y `scripts/render_resultados_section13.py`. `tau ∈ {0.95, 0.99, 0.995}`, perfiles `{neutral, role}`, pesos `{MAIN, SENS1, SENS2}`, `K ∈ {LOW, MAIN, HIGH}`, QAOA `p = 2` en n = 8/12/16 con las tres primeras semillas. Cada campaña escribe su propio JSON, nunca el primario.

**Fase 3 — Análisis.**
`analyze_results.py`: tablas de óptimos, gaps por solver, tasas de acierto, masas, tiempos; intervalos por semilla; exportación a CSV/LaTeX.

**Fase 4 — Figuras y manuscrito.**
`make_figures.py` para las figuras que falten; `Fig2_AURORAQ_Benchmark.pdf` ya se genera con `scripts/make_fig2_benchmark.py`. Integrar en Overleaf el borrador de §7 de `../RESULTS.md` y resolver la ausencia de `Fig1_AURORAQ_Workflow.pdf`.

### 15.4 Cinco reglas para ampliar esto sin romperlo

1. **No cambies un hiperparámetro congelado para mejorar un resultado.** Si necesitas otro valor, es un experimento nuevo.
2. **Comprueba la invariante antes de interpretar.** `xᵀQ0x = F0` en el conjunto factible; si falla, todo lo demás es ruido.
3. **Un JSON por campaña.** El primario no se mezcla con sensibilidades.
4. **Los análisis leen, no recalculan.** Si un script de figuras reconstruye el experimento, algo está mal.
5. **Documenta lo que sale mal.** El caso de `T0`, el empate C2/C16 y el n = 14 duplicado son resultados, no vergüenzas: se reportan.

### 15.5 Cierre

El experimento es pequeño, pero tiene tres propiedades que lo hacen defendible: una formulación con invariantes comprobables, dos referencias exactas independientes y una separación estricta entre lo que se congela antes de ver los datos y lo que se analiza después.

La mayor parte de esta guía trata de errores que **no** se ven a simple vista: una matriz triangular, un factor 2 de más, un orden de bits invertido, una moda confundida con un óptimo. El código actual los evita o los detecta; si tocas algo, empieza por ejecutar `verify_exact.py`, porque es el test más barato con mayor poder de detección.

Y si sólo te llevas una frase: **`Q0` es la verdad, `Q` es el truco para que QAOA respete la cardinalidad, y todo lo que se reporta se mide con `Q0`.**


