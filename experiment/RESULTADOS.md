# Resultados del experimento AURORA-Q

**Informe de análisis de la campaña primaria corregida**  
**26 de octubre de 2026**

> **Procedencia y alcance.** Todos los valores de este informe proceden de la campaña primaria corregida almacenada en `experiment/results/experiment_results.json`, de la evidencia de implementación de `experiment/results/qaoa_probe.json`, del registro `experiment/results/run_2026-10-26.log` y de los ficheros procesados de `experiment/data/processed/`. Las salidas de ejecuciones anteriores están archivadas en `experiment/results/superseded_2026-10-26/` y no se utilizan aquí. `AURORA-Q.tex` no se ha modificado.

Este documento no es la sección de resultados del artículo. Es un informe de análisis: muestra los resultados completos, los desglosa y explica por qué salen como salen. Incluye las 6 instancias, los 21 escenarios de riesgo, las 180 ejecuciones de recocido simulado (SA), las 60 ejecuciones de QAOA, las 51 ejecuciones de la campaña de sensibilidad, las matrices `Q₀` completas, la matriz de solape `d_jk` completa y las comprobaciones de validez.

**Convenios de lectura.** Se usa el punto como separador decimal y la coma para miles, para coincidir con los artefactos de datos. La notación `6.38e-7` significa `6.38 × 10⁻⁷`. Los valores de `F₀` se dan con 6 decimales; los componentes `B`, `D` y `C`, con 6 decimales cuando se tabulan. Las diferencias pequeñas se expresan como `|ΔF₀|`, nunca solo como porcentaje.

---

## 0. Resumen ejecutivo

### 0.1 Vista de pájaro

| n | K | Factibles | F₀* | TCI* | Óptimos | SA aciertos | QAOA aciertos | SA Gap med. | QAOA Gap med. | SA \|ΔF₀\| med. | QAOA \|ΔF₀\| med. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 6 | 2 | 15 | -0.000495 | 0.175708 | 2 | 13/30 | 10/10 | 104.220202 | 0.000000 | 0.051589 | 0.000000 |
| 8 | 3 | 56 | -0.027873 | 0.329069 | 2 | 0/30 | 10/10 | 0.469827 | 0.000000 | 0.013095 | 0.000000 |
| 10 | 4 | 210 | -0.082049 | 0.497256 | 1 | 0/30 | 7/10 | 0.087667 | 0.000000 | 0.007193 | 0.000000 |
| 12 | 5 | 792 | -0.146817 | 0.665442 | 2 | 0/30 | 6/10 | 0.036838 | 0.000000 | 0.005409 | 0.000000 |
| 14 | 5 | 2002 | -0.146817 | 0.665442 | 2 | 0/30 | 2/10 | 0.016326 | 0.039822 | 0.002397 | 0.005847 |
| 16 | 6 | 8008 | -0.223443 | 0.833628 | 1 | 0/30 | 0/10 | 0.051888 | 0.111480 | 0.011594 | 0.024909 |

La lectura rápida es inequívoca: la referencia exacta es sólida; QAOA encuentra el óptimo con fiabilidad hasta `n = 12` y colapsa en `n = 14–16`; SA solo acierta en `n = 6` y, para `n ≥ 8`, se queda cerca en valor absoluto pero lejos en la identidad de la cartera; y el modelo retribuye la redundancia de controles, lo que condiciona tanto los óptimos como los empates.

La campaña de sensibilidad pre-declarada (§13) añade un límite a esa lectura: la cartera óptima no cambia con `τ` ni con el perfil de impacto, pero sí con los pesos del objetivo, y `p = 2` no cierra la brecha en `n = 16`. La recomendación es, por tanto, robusta a cómo se mide el riesgo y frágil a cuánto se valoran cobertura, solape y carga.

### 0.2 Diez hallazgos

**1. El banco de pruebas está cerrado y la referencia es exacta.** Las seis instancias se resuelven por enumeración exhaustiva de todos los vectores binarios (`2⁶ = 64` a `2¹⁶ = 65,536`). CP-SAT reproduce el mismo portafolio y el mismo valor en las seis; la diferencia máxima de objetivo es `2.78e-17`. El mínimo del QUBO penalizado sobre todo el hipercubo es factible en las seis instancias, con un margen de `1.956–2.000` frente al mejor infactible. Todos los `Gap_F` de este informe se miden contra un óptimo demostrado, no contra el mejor resultado de un heurístico.

**2. Los óptimos tienen una estructura reconocible.** El núcleo estable es `C2, C16, C9, C3`. En `n = 6` el óptimo es `C2, C13` (empatado con `C16, C13`), porque `C13` añade poca cobertura pero casi no solapa. En `n = 8` entra `C9`; en `n = 10` están ya los dos gemelos `C2` y `C16`; en `n = 12` se añade `C1` o `C4`; en `n = 16` se añaden ambos. `n = 14` tiene exactamente el mismo óptimo que `n = 12`.

**3. Los empates son estructurales, no numéricos.** `C2` y `C16` tienen la misma matriz de aplicabilidad, el mismo `b_j`, el mismo `c_j` y la misma fila de `d_jk`; por eso `C2, C13` y `C16, C13` empatan exactamente en `n = 6`, y `C2, C9, C3` con `C16, C9, C3` en `n = 8`. Algo análogo ocurre con `C1` y `C4` en `n = 12` y `n = 14`. Los empates no son ruido de coma flotante: son simetrías del modelo congelado.

**4. El objetivo no maximiza cobertura.** En `n = 6`, la cartera de máxima cobertura es `C2, C16`, con `B = 0.336373`, pero su `F₀ = 0.160676`, muy por encima del óptimo `-0.000495`. El óptimo sacrifica cobertura para reducir solape y carga. En `n = 16`, en cambio, la cartera de máxima cobertura coincide con el óptimo. La relación entre `TCI` y calidad no es monótona.

**5. La cobertura es aditiva y eso crea una tensión de modelado.** `C1`, `C2`, `C4` y `C16` son aplicables a los 21 escenarios y tienen `b_j = 0.168186` cada uno. El modelo suma sus contribuciones a `B`; el solape `D` las penaliza, pero solo con peso `0.25`. A partir de `n = 10` el óptimo incluye a la vez `C2` y `C16`, dos controles idénticos en la matriz congelada. Es una propiedad del modelo, no un fallo de la ejecución, y limita la lectura literal del `TCI` como “riesgo cubierto”.

**6. SA solo acierta en `n = 6`, y lo hace de forma parcial.** Acierta en `13/30` ejecuciones: `7` terminan en `C16, C13` y `6` en `C2, C13`. Las `17` restantes se reparten entre `C2, C9` (`9`) y `C16, C9` (`8`), con `F₀ = 0.051094`. El `Gap_F` relativo es `104.220202` porque el denominador `|F₀*| = 0.000495` es casi cero; la diferencia absoluta es `0.051589`. Para `n ≥ 8` no hay ningún acierto, pero la diferencia absoluta mediana baja a `0.002397–0.013095`.

**7. QAOA se degrada de forma monótona.** Aciertos: `10/10`, `10/10`, `7/10`, `6/10`, `2/10`, `0/10`. La masa mediana en el óptimo cae de `0.058594` a `0` y la masa factible de `0.457520` a `0.129395`. En `n = 16`, las diez ejecuciones tienen `P_ópt = 0`: ninguna de las `1,024` muestras cae en una cartera óptima. Los aciertos que quedan hasta `n = 12` se explican por seleccionar la mejor de `1,024` muestras, no porque la distribución se concentre en el óptimo.

**8. La comparación estadística cambia de signo con `n`.** QAOA es mejor en `n = 6–12` (Holm significativo; `δ` entre `+0.550` y `+1.000`, donde el signo positivo indica que SA tiene gaps mayores). En `n = 14` no hay diferencia (`p = 0.960180`, `δ = +0.013`). En `n = 16` SA es mejor (`Holm = 0.000263827`, `δ = -0.803`). La significación no es lo mismo que la magnitud: en `n = 16` ambos métodos fallan el óptimo, pero SA queda más cerca.

**9. El coste lo domina la optimización, no el muestreo.** La campaña completa cuesta `0.0664 s` en exacto, `0.0853 s` en CP-SAT, `0.000423 s` en greedy, `32.343 s` en SA y `24.881 s` en QAOA. El coste por ejecución de QAOA crece `45.89×` de `n = 6` a `n = 16`; el de SA, `2.71×`. Entre el `96.5%` y el `99.4%` del tiempo de QAOA se va en optimización de parámetros y simulación del estado, no en el muestreo final.

**10. La implementación de QAOA está validada, pero el alcance es limitado.** El probe verifica el mapeo QUBO→Ising con error máximo `1.42e-14`, la expectativa del ansatz contra fuerza bruta con diferencia `2.22e-15`, la coherencia de la penalización y el muestreo con Aer. También confirma que el coste por evaluación crece `42.6×` de `n = 8` a `n = 16`. Nada de esto es evidencia de ventaja cuántica: es simulación clásica ideal, `p = 1`, `1,024` disparos y como máximo `16` cúbits. La campaña de sensibilidad (§13) no cambia esa conclusión: `p = 2` mejora `n = 12`, pero no cierra la brecha en `n = 16`.

### 0.3 La interpretación en una frase

La referencia exacta permite afirmar qué cartera es óptima; QAOA `p = 1` la encuentra hasta `n = 12` porque muestrea mucho, no porque aprenda a concentrarse en ella; SA se queda cerca en valor pero cambia controles; el modelo, al sumar coberturas idénticas, favorece carteras con redundancia que deben leerse con cautela; y las sensibilidades pre-declaradas muestran que la decisión es robusta al umbral y al perfil de impacto, pero sensible a los pesos del objetivo.

---

## 1. Glosario, fórmulas y convenios

### 1.1 Símbolos

| Símbolo | Significado |
|---|---|
| `n` | Número de controles disponibles en la instancia (6, 8, 10, 12, 14 o 16). |
| `K` | Número exacto de controles que debe contener la cartera. |
| `x` | Vector binario de longitud `n`; `x_j = 1` si se selecciona el control `j`. |
| `F₀(x)` | Objetivo primario (QUBO no penalizado, 6 decimales). Menor es mejor. |
| `F₀*` | Valor óptimo exacto de `F₀` para la instancia. |
| `Gap_F(x)` | Gap relativo: `(F₀(x) - F₀*) / \|F₀*\|`. |
| `\|ΔF₀(x)\|` | Diferencia absoluta: `\|F₀(x) - F₀*\|`. |
| `B(x)` | Cobertura ponderada; es exactamente el `TCI`. |
| `TCI` | Treatment Coverage Index; `TCI(x) = B(x)`. |
| `TGI` | Treatment Gap Index; `TGI(x) = 1 - TCI(x)`. |
| `D(x)` | Solape medio por pareja de controles seleccionados. |
| `C(x)` | Carga media de implementación, normalizada a `[0, 1]`. |
| `b_j` | Beneficio de cobertura del control `j`. |
| `d_jk` | Solape entre los controles `j` y `k`. |
| `c_j` | Carga normalizada del control `j` (`s_j / 4`). |
| `ρ_i` | Peso normalizado del escenario de riesgo `i`. |
| `τ` | Cuantil de referencia benigno usado por el compilador de riesgo (`0.99`). |
| `P_ópt` | Masa de probabilidad muestreada en carteras óptimas (incluye empates). |
| `P_fact` | Masa de probabilidad muestreada en carteras factibles (`Σx_j = K`). |
| `P_modal` | Masa de la cartera factible más frecuente en una ejecución. |
| `δ` | Delta de Cliff, tamaño de efecto de la comparación SA–QAOA. |

### 1.2 El objetivo

Para una cartera factible (`Σ_j x_j = K`):

```
F₀(x) = -0.60·B(x) + 0.25·D(x) + 0.15·C(x)
```

con

```
B(x) = Σ_j b_j·x_j
D(x) = (2 / (K·(K-1))) · Σ_{j<k} d_jk·x_j·x_k
C(x) = (1 / K) · Σ_j c_j·x_j
```

La cobertura pesa `0.60`, el solape `0.25` y la carga `0.15`. `F₀` es una puntuación de decisión: menor es mejor. No es una medida de reducción de riesgo observada.

`B` es la suma de los beneficios individuales de los controles seleccionados. `D` es la media de los solapes de todas las parejas seleccionadas; si `K = 2` hay una sola pareja, y si `K = 6` hay quince. `C` es la media de las cargas normalizadas; `s_j` va de `1` a `4`, de modo que `c_j = s_j / 4` va de `0.25` a `1.00`.

### 1.3 De la aplicabilidad a `b_j` y `d_jk`

La matriz cruda `A` tiene 21 filas (escenarios `R1–R21`) y 16 columnas (controles `C1–C16`). Cada fila se normaliza para que sus entradas sumen uno:

```
m_ij = A_ij / Σ_k A_ik
```

Así, `m_ij` es la cuota del espacio de tratamiento documentado que el control `j` representa para el escenario `i`. Esta normalización evita que un control aplicable a todo se interprete como si por sí solo cubriera todos los riesgos.

El beneficio y el solape se definen como:

```
b_j = Σ_i ρ_i·m_ij
d_jk = Σ_i ρ_i·min(m_ij, m_ik) / Σ_i ρ_i·max(m_ij, m_ik)
```

`d_jk` vale `1` cuando dos controles tienen la misma aplicabilidad normalizada en todos los escenarios, y `0` cuando no coinciden en ningún escenario con peso positivo. La diagonal `d_jj = 1` no entra en `D`.

La carga se normaliza con el máximo de la escala (`s_j = 4`):

```
c_j = s_j / 4
```

### 1.4 `TCI` y `TGI` no son el gap

`TCI = B` es una cobertura ponderada en `[0, 1]` porque `Σ_j b_j = 1`. `TGI = 1 - TCI` es su complemento. Ninguno de los dos es el gap respecto al óptimo. El gap respecto al óptimo es `Gap_F`, que se calcula con `F₀`, no con `TCI`.

Un `TCI` de `0.833628` no significa “83.36% del riesgo eliminado”. Significa que la cartera acumula esa fracción de la cobertura ponderada del modelo. La diferencia es importante: el `TCI` no incorpora solape ni carga, y por eso puede subir mientras `F₀` empeora.

### 1.5 `Gap_F`, `|ΔF₀|` y el problema de `n = 6`

```
Gap_F(x) = (F₀(x) - F₀*) / |F₀*|
```

En `n = 6`, `F₀* = -0.000495`. Una cartera con `F₀ = 0.051094` tiene `Gap_F = 104.220202`, aunque la diferencia absoluta sea solo `0.051589`. El porcentaje está dominado por un denominador casi nulo. Por eso todos los resultados de SA y QAOA se acompañan de `|ΔF₀|`, y las comparaciones entre tamaños se hacen con ambas cantidades.

### 1.6 Aciertos y empates

Un **acierto** es cualquier cartera factible cuyo `F₀` sea exactamente `F₀*`. Si hay varias carteras óptimas, todas cuentan. `P_ópt` suma la masa de todas ellas. Un **empate** es un conjunto de carteras con el mismo `F₀*`; no es un empate “aproximado” ni una diferencia de redondeo.

### 1.7 Convenios numéricos

- `F₀` se calcula con la matriz `Q₀` cuantizada a 6 decimales: `F₀(x) = xᵀQ₀x`.
- `B`, `D`, `C`, `TCI`, `TGI` y la carga se calculan en precisión completa a partir del modelo congelado.
- La diferencia máxima entre `F₀(Q₀)` y `F₀` en precisión completa es `8.36e-6` (apéndice G). No cambia ninguna identidad de cartera.
- La matriz `d_jk` es simétrica. Se contabilizan `120` parejas no ordenadas (`j < k`); si se cuentan las dos orientaciones, son `240` pares ordenados.
- Los porcentajes de masa de QAOA son frecuencias empíricas sobre `1,024` disparos, no probabilidades exactas.
- Los tiempos son de una sola máquina y de una sola campaña; no son comparaciones entre hardware.

---

## 2. Validez y procedencia

### 2.1 Qué se ejecutó

La campaña contiene seis instancias anidadas y tres tipos de evidencia:

| Bloque | Contenido | Volumen |
|---|---|---:|
| Referencia exacta | Enumeración exhaustiva, CP-SAT y greedy | 6 instancias |
| SA | 30 semillas congeladas por instancia | 180 ejecuciones |
| QAOA | 10 semillas congeladas por instancia | 60 ejecuciones |
| Sensibilidad | 7 variantes × (12,16) + p=2 × (8,12,16) | 51 ejecuciones |
| Probe QAOA | Mapeo, expectativa, Aer, penalización y coste | 1 informe |
| Datos de entrada | 21 escenarios, 146 pares dispositivo–escenario, 38 dispositivos | 1 campaña |

### 2.2 Parámetros congelados

| Parámetro | Valor |
|---|---|
| `τ` | `0.99` |
| Perfil de impacto | `neutral` (todos los activos con impacto `1.0`) |
| Pesos del objetivo | `(0.60, 0.25, 0.15)` para cobertura, solape y carga |
| Penalización `P` | `2.0` |
| Cuantización de `Q₀` | 6 decimales |
| `p` de QAOA | `1` |
| Disparos de QAOA | `1,024` |
| Iteraciones máximas de COBYLA | `100` |
| Semillas de QAOA | `260813–260822` |
| Semillas de SA | `261813–261842` |
| Tolerancia de casi-óptimo | `0.01` (1% de `Gap_F`) |

### 2.3 Entorno

| Elemento | Valor |
|---|---|
| Marca de tiempo | `2026-10-26T10:46:34+00:00` |
| Plataforma | `macOS-26.6-arm64-arm-64bit` |
| CPU | `arm64`, 10 núcleos lógicos |
| RAM | 16 GB |
| Python | `3.12.15` |
| Qiskit | `2.5.1` |
| Qiskit Aer | `0.17.2` |
| NumPy | `2.5.1` |
| pandas | `3.0.5` |
| SciPy | `1.18.0` |
| OR-Tools | `9.15.6755` |

Los tiempos de la sección 11 corresponden a este entorno. No se trasladan a otro hardware ni a un QPU.

### 2.4 Qué hace válida la comparación

1. **Misma matriz para todos.** SA, QAOA, CP-SAT, greedy y enumeración consumen la misma `Q₀` de 6 decimales.
2. **Referencia doble.** La enumeración exhaustiva y CP-SAT coinciden en las seis instancias; el estado de CP-SAT es `OPTIMAL`.
3. **Penalización comprobada.** El mínimo del QUBO penalizado es factible y coincide con `F₀* - P·K²` en las seis.
4. **Cuantización controlada.** La diferencia entre `F₀(Q₀)` y `F₀` de precisión completa es como máximo `8.36e-6`.
5. **Semillas congeladas.** No se seleccionan ejecuciones después de ver los resultados.
6. **Implementación de QAOA verificada.** El probe comprueba el mapeo, la expectativa, la penalización y el muestreo antes de interpretar la campaña.

---

## 3. Construcción del benchmark

### 3.1 Prefijos congelados

El orden de inclusión no es el orden numérico `C1, C2, ...`. Es un orden congelado que determina qué controles entran en cada prefijo:

`C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12, C15, C11`

Cada instancia usa los primeros `n` controles de esa lista. El orden se fijó antes de ver los resultados y no se reordena por conveniencia. Que los primeros controles sean de alta cobertura es una propiedad del catálogo, no una selección posterior.

| n | K | Controles del prefijo | Añadidos | Carteras factibles | 2ⁿ |
|---|---:|---:|---:|---:|---:|
| 6 | 2 | C2, C16, C1, C4, C9, C13 | C2, C16, C1, C4, C9, C13 | 15 | 64 |
| 8 | 3 | C2, C16, C1, C4, C9, C13, C3, C7 | C3, C7 | 56 | 256 |
| 10 | 4 | C2, C16, C1, C4, C9, C13, C3, C7, C5, C10 | C5, C10 | 210 | 1,024 |
| 12 | 5 | C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14 | C8, C14 | 792 | 4,096 |
| 14 | 5 | C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12 | C6, C12 | 2002 | 16,384 |
| 16 | 6 | C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12, C15, C11 | C15, C11 | 8008 | 65,536 |

La anidación es estricta en variables: la instancia `n = 8` contiene los mismos ocho controles que el prefijo de ocho de la instancia `n = 16`. También es estricta en la matriz de aplicabilidad. No lo es en los coeficientes de `Q₀` cuando cambia `K`, porque la carga y el solape se normalizan por `K`: el bloque de `Q₀` de `n = 12` y `n = 14` coincide porque ambas tienen `K = 5`; el de `n = 6` no coincide con el de `n = 8` porque `K` cambia de `2` a `3`. La función `F₀` sí es comparable entre tamaños para carteras factibles, porque `B`, `D` y `C` no dependen de `n` salvo por los controles disponibles.

### 3.2 Tamaño del espacio

| `n` | `K` | `2ⁿ` vectores | Carteras factibles | Fracción factible |
|---:|---:|---:|---:|---:|
| 6 | 2 | 64 | 15 | 23.44% |
| 8 | 3 | 256 | 56 | 21.88% |
| 10 | 4 | 1,024 | 210 | 20.51% |
| 12 | 5 | 4,096 | 792 | 19.34% |
| 14 | 5 | 16,384 | 2,002 | 12.22% |
| 16 | 6 | 65,536 | 8,008 | 12.22% |

La fracción factible baja porque `K` crece más despacio que `n`. El espacio factible se multiplica por `533.9` entre `n = 6` y `n = 16` (`15` a `8,008`), mientras que el número de cúbits solo sube de `6` a `16`. Esa asimetría es la que hace que QAOA tenga cada vez más difícil concentrar masa en una sola cartera.

### 3.3 El QUBO y la penalización

La matriz no penalizada `Q₀` codifica `F₀` para carteras factibles:

```
Q₀[j,j] = -0.60·b_j + (0.15 / K)·c_j
Q₀[j,k] = 0.25 / (K·(K-1)) · d_jk     (j ≠ k)
F₀(x) = xᵀQ₀x
```

El QUBO penalizado añade `P·(Σx - K)²` con `P = 2.0`. En forma matricial se suman `P·(1 - 2K)` a la diagonal y `P` a cada entrada fuera de la diagonal; la constante aditiva `P·K²` se omite porque no cambia el argmin.

El mínimo del QUBO penalizado sobre los `2ⁿ` vectores es factible en las seis instancias. El mejor vector infactible queda entre `1.956` y `2.000` por encima del mejor factible (apéndice G), así que la penalización es suficiente, aunque no holgada: un cambio de `P` o una cartera con un beneficio marginal mayor que `2` podrían romper la separación. Con los datos congelados no ocurre.

---

## 4. De DataSense a riesgo: los 21 escenarios

### 4.1 Datos de partida

El fichero de ataque contiene `90,391` ventanas de un segundo. El fichero benigno contiene `136,800` ventanas, `3,600` por cada uno de los `38` nombres de dispositivo. Tras agregar por clase de activo y familia de amenaza quedan `21` escenarios no vacíos, que cubren todas las ventanas de ataque. La tabla completa es:

| Esc. | Amenaza | Activo | Disp. | Ventanas | KRI^V | KRI^S | KRI^D | E | ρ | % de ρ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | Brute force | core_infrastructure | 5 | 1,868 | 0.3657 | 0.4516 | 0.5288 | 0.4487 | 0.036231 | 3.62% |
| R2 | DDoS | core_infrastructure | 5 | 3,686 | 0.8411 | 0.8013 | 0.6232 | 0.7552 | 0.060980 | 6.10% |
| R3 | DDoS | industrial_sensors | 14 | 9,463 | 0.8671 | 0.8497 | 0.7015 | 0.8061 | 0.065090 | 6.51% |
| R4 | DDoS | cameras | 6 | 4,234 | 0.7657 | 0.7672 | 0.6076 | 0.7135 | 0.057613 | 5.76% |
| R5 | DDoS | smart_plug_groups | 8 | 673 | 0.7978 | 0.7804 | 0.5964 | 0.7249 | 0.058533 | 5.85% |
| R6 | DoS | core_infrastructure | 5 | 4,359 | 0.9334 | 0.8002 | 0.6657 | 0.7998 | 0.064578 | 6.46% |
| R7 | DoS | industrial_sensors | 14 | 8,595 | 0.9635 | 0.7793 | 0.7682 | 0.8370 | 0.067586 | 6.76% |
| R8 | DoS | cameras | 6 | 4,179 | 0.8459 | 0.7090 | 0.6635 | 0.7395 | 0.059709 | 5.97% |
| R9 | DoS | smart_plug_groups | 9 | 1,287 | 0.9328 | 0.7544 | 0.6958 | 0.7944 | 0.064141 | 6.41% |
| R10 | Malware | core_infrastructure | 4 | 5,996 | 0.5601 | 0.6111 | 0.5386 | 0.5700 | 0.046022 | 4.60% |
| R11 | Malware | industrial_sensors | 3 | 927 | 0.4332 | 0.5637 | 0.5102 | 0.5024 | 0.040567 | 4.06% |
| R12 | Malware | cameras | 2 | 618 | 0.4366 | 0.5239 | 0.4515 | 0.4707 | 0.038004 | 3.80% |
| R13 | MITM | core_infrastructure | 5 | 4,008 | 0.7013 | 0.0426 | 0.0007 | 0.2482 | 0.020043 | 2.00% |
| R14 | MITM | industrial_sensors | 14 | 3,334 | 0.2529 | 0.0114 | 0.0021 | 0.0888 | 0.007168 | 0.72% |
| R15 | MITM | cameras | 6 | 659 | 0.8682 | 0.1472 | 0.0057 | 0.3404 | 0.027483 | 2.75% |
| R16 | MITM | smart_plug_groups | 1 | 61 | 0.9836 | 0.0328 | 0.0000 | 0.3388 | 0.027357 | 2.74% |
| R17 | Reconnaissance | core_infrastructure | 5 | 4,926 | 0.6205 | 0.7403 | 0.7522 | 0.7043 | 0.056873 | 5.69% |
| R18 | Reconnaissance | industrial_sensors | 14 | 14,392 | 0.7224 | 0.7674 | 0.7738 | 0.7545 | 0.060925 | 6.09% |
| R19 | Reconnaissance | cameras | 6 | 6,084 | 0.7171 | 0.7540 | 0.7587 | 0.7432 | 0.060014 | 6.00% |
| R20 | Reconnaissance | smart_plug_groups | 13 | 8,246 | 0.3620 | 0.3640 | 0.3614 | 0.3624 | 0.029265 | 2.93% |
| R21 | Web | core_infrastructure | 1 | 2,796 | 0.4878 | 0.8215 | 0.6159 | 0.6418 | 0.051819 | 5.18% |

Los valores `KRI^V`, `KRI^S` y `KRI^D` son las medias por dispositivo de las tres componentes del KRI, calculadas con el umbral benigno `τ = 0.99`. `E_i` es la evidencia agregada y `ρ_i` el peso normalizado. La suma de `ρ_i` es `0.9999999999999989`, es decir, uno salvo error de coma flotante. La suma de ventanas es exactamente `90,391`.

### 4.2 Agregación por amenaza

| Amenaza | Esc. | Disp. | Ventanas | % ventanas | Σρ | % de ρ |
|---|---:|---:|---:|---:|---:|---:|
| Brute force | 1 | 5 | 1,868 | 2.07% | 0.036231 | 3.62% |
| DDoS | 4 | 33 | 18,056 | 19.98% | 0.242215 | 24.22% |
| DoS | 4 | 34 | 18,420 | 20.38% | 0.256014 | 25.60% |
| Malware | 3 | 9 | 7,541 | 8.34% | 0.124593 | 12.46% |
| MITM | 4 | 26 | 8,062 | 8.92% | 0.082051 | 8.21% |
| Reconnaissance | 4 | 38 | 33,648 | 37.22% | 0.207077 | 20.71% |
| Web | 1 | 1 | 2,796 | 3.09% | 0.051819 | 5.18% |
| Total | 21 | 146 | 90,391 | 100.00% | 1.000000 | 100.00% |

La lectura por amenaza revela que el peso no es proporcional al número de ventanas:

- **DoS y DDoS** suman `49.82%` del peso, con `20.38%` y `19.98%` de las ventanas. Su evidencia es alta y consistente en las cuatro clases de activo.
- **Reconnaissance** aporta el `37.22%` de las ventanas, pero solo el `20.71%` del peso. La evidencia es moderada y se reparte entre cuatro escenarios; el peso no premia el volumen bruto.
- **Malware** pesa `12.46%` con el `8.34%` de las ventanas. Sus KRI son más bajos, sobre todo en sensores y cámaras.
- **MITM** pesa `8.21%`, aunque su `KRI^V` es alto en varias clases. La razón se ve en la tabla: `KRI^S` y `KRI^D` son casi cero. Las ventanas MITM rara vez superan el percentil benigno en las features de superficie y disrupción.
- **Web** y **Brute force** son minoritarios: `5.18%` y `3.62%`.

El escenario de mayor peso es `R7` (DoS en sensores industriales) con `ρ = 0.067586` (`6.76%`). El menor es `R14` (MITM en sensores) con `ρ = 0.007168` (`0.72%`). Ningún escenario supera el `6.8%`, así que el objetivo no está dominado por una sola observación.

### 4.3 La anomalía MITM

Las cuatro filas MITM (`R13–R16`) tienen `KRI^V` entre `0.2529` y `0.9836`, pero `KRI^S` entre `0.0114` y `0.1472` y `KRI^D` entre `0.0000` y `0.0057`. No es que MITM sea intrínsecamente poco grave: es que las features de superficie y disrupción del KRI congelado no se activan en esas ventanas. La consecuencia es que `E_i` baja y `ρ_i` también. Cualquier lectura de “MITM importa poco” sería un artefacto de la definición del KRI, no una conclusión del experimento.

### 4.4 Qué entra y qué no entra en el modelo

Solo estos 21 valores de `ρ_i` entran en la capa de optimización. No entran el número de ventanas, el número de dispositivos ni la criticidad del activo (el perfil es neutral). Tampoco entra el histórico de incidentes ni el coste monetario. El modelo es, por tanto, una agregación de evidencia de detección ponderada por escenario, no un modelo económico de riesgo.

---

## 5. Modelo de portafolio: beneficios, cargas y solape

### 5.1 Beneficio y carga por control

| ID | Control | s_j | c_j | b_j | Esc. con A > 0 | % de Σb |
|---|---:|---:|---:|---:|---:|---:|
| C2 | Firewall and ACL filtering | 3 | 0.7500 | 0.168186 | 21 | 16.82% |
| C16 | Security logging and continuous monitoring | 3 | 0.7500 | 0.168186 | 21 | 16.82% |
| C1 | Network segmentation and isolation | 4 | 1.0000 | 0.168186 | 21 | 16.82% |
| C4 | Network intrusion detection/prevention | 4 | 1.0000 | 0.168186 | 21 | 16.82% |
| C9 | Secure remote administration and disabling insecure services | 2 | 0.5000 | 0.065717 | 9 | 6.57% |
| C13 | MQTT broker hardening and topic-level access control | 2 | 0.5000 | 0.007522 | 4 | 0.75% |
| C3 | Rate limiting and traffic shaping | 2 | 0.5000 | 0.095166 | 9 | 9.52% |
| C7 | Strong device and service authentication | 3 | 0.7500 | 0.022617 | 6 | 2.26% |
| C5 | Anti-spoofing protection | 2 | 0.5000 | 0.051763 | 8 | 5.18% |
| C10 | Vulnerability and patch management | 3 | 0.7500 | 0.020321 | 4 | 2.03% |
| C8 | Brute-force protection and account lockout | 1 | 0.2500 | 0.004418 | 1 | 0.44% |
| C14 | Web-service hardening and input validation | 2 | 0.5000 | 0.006477 | 1 | 0.65% |
| C6 | Encrypted network communications | 3 | 0.7500 | 0.011722 | 4 | 1.17% |
| C12 | Malware protection / application allowlisting | 3 | 0.7500 | 0.013844 | 3 | 1.38% |
| C15 | Device quarantine and containment | 3 | 0.7500 | 0.013844 | 3 | 1.38% |
| C11 | Secure software and firmware update | 4 | 1.0000 | 0.013844 | 3 | 1.38% |

Cuatro controles (`C1`, `C2`, `C4`, `C16`) tienen exactamente `b_j = 0.168186` porque son aplicables a los 21 escenarios. Juntos suman `67.27%` de `Σb_j = 1`. Les siguen `C3` (`0.095166`, aplicable a nueve escenarios de fuerza bruta, DDoS y DoS), `C9` (`0.065717`, nueve escenarios de fuerza bruta, malware, reconocimiento y web) y `C5` (`0.051763`, ocho escenarios de DDoS y MITM). Los demás aportan menos del `2.3%` cada uno.

La carga no sigue el mismo orden. `C1` y `C4` tienen `s_j = 4` (`c_j = 1.00`), mientras que `C2` y `C16` tienen `s_j = 3` (`c_j = 0.75`). Por eso `C2` y `C16` dominan a `C1` y `C4`: misma cobertura, menor carga. `C3` y `C9` tienen `s_j = 2` (`c_j = 0.50`), y `C8` es el más barato (`s_j = 1`, `c_j = 0.25`).

### 5.2 Estructura de `Q₀`

| n | K | nnz | Densidad | Rango | Cond. | mín \|λ\| | λ<0 / λ>0 | Diagonal | Fuera de diagonal |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 2 | 36/36 | 100.00% | 6 | 13.1084 | 2.794202e-02 | 4/2 | -0.044662 – 0.032987 | 0.005471 – 0.125000 |
| 8 | 3 | 64/64 | 100.00% | 8 | 5.3214 | 1.974664e-02 | 5/3 | -0.063412 – 0.023930 | 0.001177 – 0.041667 |
| 10 | 4 | 92/100 | 92.00% | 10 | 10.1190 | 9.251879e-03 | 6/4 | -0.072787 – 0.015932 | 0.000000 – 0.020833 |
| 12 | 5 | 124/144 | 86.11% | 12 | 26.7611 | 3.397174e-03 | 7/5 | -0.078412 – 0.011114 | 0.000000 – 0.012500 |
| 14 | 5 | 150/196 | 76.53% | 14 | 47.6327 | 1.908605e-03 | 7/7 | -0.078412 – 0.015467 | 0.000000 – 0.012500 |
| 16 | 6 | 182/256 | 71.09% | 16 | 79.8702 | 1.133026e-03 | 7/9 | -0.082162 – 0.016694 | 0.000000 – 0.008333 |

Todas las matrices son de rango completo. La densidad baja del `100%` en `n = 6` y `n = 8` al `71.09%` en `n = 16`, porque los controles que entran al final no son aplicables a todos los escenarios y dejan pares con `d_jk = 0`. El número de ceros fuera de la diagonal crece de `0` a `74` (pares ordenados) al pasar de `n = 8` a `n = 16`.

El número de condición crece de `13.1084` a `79.8702`. No crece porque los coeficientes exploten: el mayor autovalor positivo cae de `0.366275` a `0.018059` entre `n = 6` y `n = 12`, y luego sube solo hasta `0.033576` en `n = 16`. Crece porque el mínimo autovalor absoluto se comprime de `0.027942` a `0.001133` (`24.7×` menos). El espectro se acerca a cero y la matriz se vuelve más difícil de resolver numéricamente, aunque sigue siendo tratable a estas escalas.

`Q₀` es indefinida en todas las instancias: en `n = 16` tiene `7` autovalores negativos y `9` positivos. Esto es relevante para QAOA: el Hamiltoniano de coste no es convexo ni trivial de aproximar, y el ansatz de `p = 1` tiene que representar una función con signos mixtos.

### 5.3 El solape `d_jk`

| Intervalo | Parejas | % de 120 |
|---|---:|---:|
| d = 0 | 37 | 30.83% |
| 0 < d ≤ 0.01 | 0 | 0.00% |
| 0.01 < d ≤ 0.05 | 18 | 15.00% |
| 0.05 < d ≤ 0.10 | 20 | 16.67% |
| 0.10 < d ≤ 0.25 | 16 | 13.33% |
| 0.25 < d ≤ 0.50 | 12 | 10.00% |
| 0.50 < d < 1 | 8 | 6.67% |
| d = 1 | 9 | 7.50% |
| Total | 120 | 100.00% |

De las `120` parejas no ordenadas, `37` tienen `d_jk = 0` (`30.8%`), la mediana es `0.069694`, la media `0.189298` y el máximo `1`. La distribución es bimodal: muchas parejas no se solapan en absoluto y unas pocas son redundantes al máximo.

| # | Pareja | d_jk |
|---|---:|---:|
| 1 | C2, C16 | 1.000000 |
| 2 | C2, C1 | 1.000000 |
| 3 | C2, C4 | 1.000000 |
| 4 | C16, C1 | 1.000000 |
| 5 | C16, C4 | 1.000000 |
| 6 | C1, C4 | 1.000000 |
| 7 | C12, C15 | 1.000000 |
| 8 | C12, C11 | 1.000000 |
| 9 | C15, C11 | 1.000000 |
| 10 | C10, C12 | 0.681246 |
| 11 | C10, C15 | 0.681246 |
| 12 | C10, C11 | 0.681246 |
| 13 | C2, C3 | 0.565836 |
| 14 | C16, C3 | 0.565836 |
| 15 | C1, C3 | 0.565836 |

Los nueve pares con `d_jk = 1` son estructurales:

- Los seis pares entre `C1`, `C2`, `C4` y `C16`: los cuatro tienen la misma columna de aplicabilidad en los 21 escenarios.
- Los tres pares entre `C11`, `C12` y `C15`: los tres tienen la misma columna en los escenarios de malware.

El siguiente valor es `0.681246`, para `C10` con `C11`, `C12` o `C15`. No hay ningún valor entre `0` y `0.026271`; el solape positivo más pequeño ya es apreciable.

### 5.4 La tensión entre cobertura aditiva y solape

`B` suma `b_j` sin descontar duplicados. `D` penaliza el solape, pero con peso `0.25` y dividido por el número de parejas. En `n = 6`, seleccionar `C2` y `C16` da `B = 0.336373`, exactamente `2·b_j`, y `D = 1`, con `F₀ = 0.160676`: la cobertura extra no compensa el solape. En `n = 10`, en cambio, el óptimo incluye ambos gemelos. La diferencia es que con `K = 4` hay sitio para dos controles complementarios (`C9` y `C3`) que reducen el solape medio, y la cobertura adicional de `C16` pesa más que el par redundante.

Esta es una propiedad del modelo, no un error de la campaña. Pero tiene una consecuencia interpretativa: a partir de `n = 10`, el `TCI` óptimo incluye cobertura contabilizada dos veces por controles que la matriz congelada no distingue. Un `TCI` de `0.497256` en `n = 10` no significa que se cubra el `49.73%` del riesgo de forma independiente; parte de esa cifra es redundancia retribuida.

---

## 6. Óptimos exactos

### 6.1 Tabla de referencia

| n | K | Factibles | F₀* | TCI* | TGI* | D* | C* | Todas las carteras óptimas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 2 | 15 | -0.000495 | 0.175708 | 0.824292 | 0.044724 | 0.625000 | C2, C13 / C16, C13 |
| 8 | 3 | 56 | -0.027873 | 0.329069 | 0.670931 | 0.328272 | 0.583333 | C2, C9, C3 / C16, C9, C3 |
| 10 | 4 | 210 | -0.082049 | 0.497256 | 0.502744 | 0.490232 | 0.625000 | C2, C16, C9, C3 |
| 12 | 5 | 792 | -0.146817 | 0.665442 | 0.334558 | 0.589797 | 0.700000 | C2, C16, C1, C9, C3 / C2, C16, C4, C9, C3 |
| 14 | 5 | 2002 | -0.146817 | 0.665442 | 0.334558 | 0.589797 | 0.700000 | C2, C16, C1, C9, C3 / C2, C16, C4, C9, C3 |
| 16 | 6 | 8008 | -0.223443 | 0.833628 | 0.166372 | 0.656970 | 0.750000 | C2, C16, C1, C4, C9, C3 |

`F₀*` se calcula con `Q₀` a 6 decimales. `TCI* = B*`, `TGI* = 1 - TCI*`, `D*` es el solape medio y `Burden* = C*`. La columna de carteras lista **todas** las que alcanzan `F₀*`; no hay empates ocultos.

Los incrementos de cobertura son regulares a partir de `n = 8`: cada slot adicional aporta aproximadamente `0.168186`, el `b_j` de un control aplicable a todos los escenarios. `TCI*` pasa de `0.175708` (`n = 6`) a `0.329069` (`n = 8`), `0.497256` (`n = 10`) y `0.665442` (`n = 12`). La diferencia `n = 8 → n = 10` es `0.168187`; `n = 10 → n = 12`, `0.168186`; `n = 14 → n = 16`, `0.168186`. `n = 6` es la excepción porque el óptimo prefiere `C13` a un control de cobertura alta.

### 6.2 Composición de los óptimos

| `n` | Cartera óptima | `B*` | `D*` | `C*` | Lectura |
|---:|---|---:|---:|---:|---|
| 6 | `C2, C13` / `C16, C13` | 0.175708 | 0.044724 | 0.625000 | Evita el solape de `C9`; `C13` aporta poco pero casi no solapa. |
| 8 | `C2, C9, C3` / `C16, C9, C3` | 0.329069 | 0.328272 | 0.583333 | Entra `C9`; el solape sube pero la cobertura compensa. |
| 10 | `C2, C16, C9, C3` | 0.497256 | 0.490232 | 0.625000 | Entran los dos gemelos; `K = 4` deja sitio a `C9` y `C3`. |
| 12 | `C2, C16, C1, C9, C3` / `C2, C16, C4, C9, C3` | 0.665442 | 0.589797 | 0.700000 | El quinto slot es `C1` o `C4`, indistinguibles. |
| 14 | igual que `n = 12` | 0.665442 | 0.589797 | 0.700000 | `C6` y `C12` no mejoran la cartera. |
| 16 | `C2, C16, C1, C4, C9, C3` | 0.833628 | 0.656970 | 0.750000 | Se añade el otro gemelo de carga alta; máxima cobertura. |

La lectura estructural es clara. `C2` y `C16` son el mismo control a efectos de cobertura, pero con carga `0.75`; `C1` y `C4` son el mismo control con carga `1.00`. El modelo prefiere a los dos primeros. Cuando `K` obliga a más controles, acepta a los dos segundos porque no hay alternativa con `b_j` comparable. En `n = 16`, la cartera óptima es también la de máxima cobertura: con seis slots, ya no hay que sacrificar cobertura para controlar el solape.

### 6.3 Por qué `n = 6` es casi cero

La tabla completa de las `15` carteras factibles de `n = 6` permite ver el paisaje:

| F₀ | Cartera | B | D | C | TCI |
|---|---:|---:|---:|---:|---:|
| -0.000495 | C16, C13 | 0.175708 | 0.044724 | 0.625000 | 0.175708 |
| -0.000495 | C2, C13 | 0.175708 | 0.044724 | 0.625000 | 0.175708 |
| 0.018255 | C1, C13 | 0.175708 | 0.044724 | 0.750000 | 0.175708 |
| 0.018255 | C4, C13 | 0.175708 | 0.044724 | 0.750000 | 0.175708 |
| 0.041999 | C9, C13 | 0.073239 | 0.043768 | 0.500000 | 0.073239 |
| 0.051094 | C16, C9 | 0.233904 | 0.390741 | 0.625000 | 0.233904 |
| 0.051094 | C2, C9 | 0.233904 | 0.390741 | 0.625000 | 0.233904 |
| 0.069844 | C1, C9 | 0.233904 | 0.390741 | 0.750000 | 0.233904 |
| 0.069844 | C4, C9 | 0.233904 | 0.390741 | 0.750000 | 0.233904 |
| 0.160676 | C2, C16 | 0.336373 | 1.000000 | 0.750000 | 0.336373 |
| 0.179426 | C16, C1 | 0.336373 | 1.000000 | 0.875000 | 0.336373 |
| 0.179426 | C16, C4 | 0.336373 | 1.000000 | 0.875000 | 0.336373 |
| 0.179426 | C2, C1 | 0.336373 | 1.000000 | 0.875000 | 0.336373 |
| 0.179426 | C2, C4 | 0.336373 | 1.000000 | 0.875000 | 0.336373 |
| 0.198176 | C1, C4 | 0.336373 | 1.000000 | 1.000000 | 0.336373 |

El óptimo `C2, C13` tiene `B = 0.175708`, `D = 0.044724` y `C = 0.625000`. La cartera `C2, C9`, que es el mínimo local de SA, tiene `B = 0.233904`, `D = 0.390741` y `C = 0.625000`. Gana `0.058195` de cobertura, pero paga `0.346018` de solape. Con los pesos del objetivo, el balance es claramente peor: `+0.051589` de `F₀`.

La cartera `C2, C16` es la de máxima cobertura (`B = 0.336373`), pero su `D = 1` y su `C = 0.75` la llevan a `F₀ = 0.160676`. Es el ejemplo más claro de que el objetivo no es un maximizador de cobertura. La cartera `C1, C13` tiene los mismos `B` y `D` que el óptimo, pero `C = 0.75` en lugar de `0.625`; paga `0.018750` por la carga extra. La cartera `C9, C13` renuncia a demasiada cobertura (`B = 0.073239`) y queda en `0.041999`.

### 6.4 Por qué `n = 12` y `n = 14` son idénticos

`n = 14` añade `C6` y `C12` al prefijo, pero mantiene `K = 5`. Ninguno de los dos entra en el óptimo: `C6` tiene `b = 0.011722` y `C12` tiene `b = 0.013844`, muy por debajo de `C1`/`C4` (`0.168186`) y de `C9` (`0.065717`). La instancia `n = 14` es, en la práctica, la misma decisión de cinco controles con dos opciones adicionales que no se usan. Eso explica que `F₀*`, `TCI*`, `TGI*` y la carga sean idénticos a `n = 12`, y que las carteras óptimas también lo sean.

No es una fila duplicada: es una saturación del problema de cinco controles. Si `K` hubiera subido a `6` en `n = 14`, el resultado habría sido distinto. La comparación `n = 12` vs `n = 14` sirve para separar el efecto de “más controles disponibles” del efecto de “más controles obligatorios”: con `K` fijo, añadir opciones no cambia el óptimo si las opciones nuevas son dominadas.

---

## 7. Métodos exactos: exhaustivo, CP-SAT y greedy

### 7.1 Tiempos y acuerdo

| n | F₀ exhaustivo | t (ms) | F₀ CP-SAT | t (ms) | Estado | \|ΔF₀\| CP-SAT | F₀ greedy | t (ms) | Gap greedy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | -0.000495 | 0.087 | -0.000495 | 3.024 | OPTIMAL | 2.39e-18 | -0.000495 | 0.031 | 0.000000 |
| 8 | -0.027873 | 0.199 | -0.027873 | 2.631 | OPTIMAL | 3.47e-18 | -0.027873 | 0.039 | 0.000000 |
| 10 | -0.082049 | 1.221 | -0.082049 | 12.951 | OPTIMAL | 1.39e-17 | -0.082049 | 0.061 | 0.000000 |
| 12 | -0.146817 | 3.136 | -0.146817 | 30.637 | OPTIMAL | 0 | -0.146817 | 0.080 | 0.000000 |
| 14 | -0.146817 | 11.506 | -0.146817 | 19.093 | OPTIMAL | 0 | -0.146817 | 0.095 | 0.000000 |
| 16 | -0.223443 | 50.299 | -0.223443 | 16.990 | OPTIMAL | 2.78e-17 | -0.223443 | 0.118 | 0.000000 |

La enumeración exhaustiva es la referencia. CP-SAT devuelve el mismo vector `x` en las seis instancias y el mismo valor con diferencia máxima `2.78e-17`; su estado es `OPTIMAL` en todas. El greedy también devuelve una cartera óptima en las seis, con `Gap_F = 0` exacto. La diferencia entre métodos es de tiempo, no de resultado.

El tiempo exhaustivo crece de `0.087 ms` a `50.299 ms`, consistente con el paso de `64` a `65,536` vectores. CP-SAT no es monótono (`3.024`, `2.631`, `12.951`, `30.637`, `19.093`, `16.990 ms`) porque el coste de construir el modelo pesa en las instancias pequeñas y la búsqueda pesa en las intermedias; en `n = 16` el solver demuestra optimalidad antes que en `n = 14`. El greedy es el más rápido en todas (`0.031–0.118 ms`), como corresponde a una construcción de `K` pasos.

### 7.2 Por qué el greedy acierta aquí

El greedy construye la cartera de una en una: en cada paso evalúa la ganancia marginal de añadir cada control y elige la mejor, con desempate por la posición menor en el orden congelado. En estas instancias la primera elección es `C2`, el primero del orden congelado entre los gemelos de menor carga; la segunda suele ser `C9` o `C13`, y las siguientes `C3`, `C1`/`C4`. La estructura de bloque del catálogo hace que la ganancia marginal temprana sea estable y que el greedy no necesite deshacer una elección.

Esto no demuestra que el greedy sea exacto en general. En un paisaje donde un control de cobertura media sea necesario para habilitar a otro, o donde el solape haga que una elección temprana bloquee una combinación mejor, el greedy puede fallar. Aquí acierta porque el problema tiene una estructura de cobertura casi aditiva y un núcleo de controles dominantes.

### 7.3 La penalización no esconde infactibles

| n | Mín. penalizado | F₀* − 2K² | \|diff\| | Mejor infactible | Margen | Argmin factible |
|---|---:|---:|---:|---:|---:|---:|
| 6 | -8.000495 | -8.000495 | 1.78e-15 | -6.044662 | 1.955833 | sí |
| 8 | -18.027873 | -18.027873 | 0 | -16.048359 | 1.979514 | sí |
| 10 | -32.082049 | -32.082049 | 7.11e-15 | -30.095105 | 1.986944 | sí |
| 12 | -50.146817 | -50.146817 | 0 | -48.152397 | 1.994420 | sí |
| 14 | -50.146817 | -50.146817 | 0 | -48.152397 | 1.994420 | sí |
| 16 | -72.223443 | -72.223443 | 1.42e-14 | -70.223031 | 2.000412 | sí |

El mínimo penalizado es factible en las seis instancias y coincide con `F₀* - 2K²` dentro de `1.8e-15`. El mejor vector infactible queda entre `1.956` y `2.000` por encima. El margen es positivo, así que la penalización `P = 2` separa correctamente. No es un margen enorme: si una cartera infactible con `K+1` controles ganara más de `2` en `F₀`, la penalización no bastaría. Con los datos congelados no ocurre, pero el resultado depende de `P` y del paisaje.

---

## 8. Recocido simulado (SA)

### 8.1 Protocolo

SA se ejecuta con `30` semillas congeladas (`261813–261842`) por instancia, `200` niveles de temperatura, `T₀ = 1`, `T_min = 1e-3`, `10n` propuestas por nivel, inicialización aleatoria factible y vecindario de intercambio (saca un control seleccionado y mete uno no seleccionado). El vecindario preserva `Σx = K`, así que todas las carteras visitadas son factibles. Se devuelve la mejor cartera encontrada, no la última.

El schedule es geométrico y no se reescala a la magnitud de `F₀`. Con `T₀ = 1` y valores de `F₀` entre `-0.0005` y `-0.223`, las primeras etapas aceptan muchas subidas; al final, `T_min = 1e-3` hace la cadena casi codiciosa. El schedule se mantuvo tal como estaba especificado; no se ajustó después de ver los resultados.

### 8.2 Resultados agregados

| n | Aciertos | Gap med. | IQR Gap | Mejor | Peor | \|ΔF₀\| med. | IQR \|ΔF₀\| | TCI med. | Carga med. | t total (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 13/30 | 104.220202 | 104.220202 | 0.000000 | 104.220202 | 0.051589 | 0.051589 | 0.233904 | 0.625000 | 2.874 |
| 8 | 0/30 | 0.469827 | 0.344599 | 0.297528 | 0.642127 | 0.013095 | 0.009605 | 0.278422 | 0.625000 | 3.876 |
| 10 | 0/30 | 0.087667 | 0.070092 | 0.087667 | 0.157759 | 0.007193 | 0.005751 | 0.439060 | 0.625000 | 4.980 |
| 12 | 0/30 | 0.036838 | 0.041024 | 0.016326 | 0.057350 | 0.005409 | 0.006023 | 0.605173 | 0.675000 | 5.886 |
| 14 | 0/30 | 0.016326 | 0.041024 | 0.016326 | 0.057350 | 0.002397 | 0.006023 | 0.604143 | 0.650000 | 6.931 |
| 16 | 0/30 | 0.051888 | 0.022632 | 0.029256 | 0.075084 | 0.011594 | 0.005057 | 0.774389 | 0.750000 | 7.796 |

Aciertos: `13/30` en `n = 6`, `0/30` en `n = 8–16`. El `Gap_F` mediano es `104.220202` en `n = 6` por el denominador casi nulo, pero la diferencia absoluta mediana es `0.051589`. Para `n ≥ 8`, el gap mediano baja de `0.469827` (`n = 8`) a `0.087667` (`n = 10`), `0.036838` (`n = 12`), `0.016326` (`n = 14`) y vuelve a subir a `0.051888` (`n = 16`). La diferencia absoluta mediana sigue un patrón parecido, con un mínimo de `0.002397` en `n = 14`.

La `TCI` mediana sigue la forma del óptimo, pero queda por debajo en `n ≥ 8`: `0.278422` vs `0.329069` en `n = 8`, `0.439060` vs `0.497256` en `n = 10`, `0.605173` vs `0.665442` en `n = 12`, `0.604143` vs `0.665442` en `n = 14` y `0.774389` vs `0.833628` en `n = 16`. En `n = 6` ocurre lo contrario: la `TCI` mediana de las ejecuciones (`0.233904`) es mayor que la del óptimo (`0.175708`), porque las que fallan compran cobertura extra a cambio de mucho más solape. `TCI` solo no ordena carteras; hay que leer `D` y `C`.

### 8.3 Atractores por tamaño

| n | Cartera atractora | Veces | F₀ | Gap_F | \|ΔF₀\| | ΔB | ΔD | ΔC | TCI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | C2, C9 | 9 | 0.051094 | 104.220202 | 0.051589 | 0.058195 | 0.346018 | 0.000000 | 0.233904 |
| 6 | C16, C9 | 8 | 0.051094 | 104.220202 | 0.051589 | 0.058195 | 0.346018 | 0.000000 | 0.233904 |
| 6 | C16, C13 | 7 | -0.000495 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.175708 |
| 6 | C2, C13 | 6 | -0.000495 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.175708 |
| 8 | C16, C13, C3 | 12 | -0.019580 | 0.297528 | 0.008293 | -0.058195 | -0.106487 | 0.000000 | 0.270874 |
| 8 | C16, C3, C7 | 8 | -0.009975 | 0.642127 | 0.017898 | -0.043100 | -0.081843 | 0.083333 | 0.285969 |
| 8 | C2, C3, C7 | 7 | -0.009975 | 0.642127 | 0.017898 | -0.043100 | -0.081843 | 0.083333 | 0.285969 |
| 8 | C2, C13, C3 | 3 | -0.019580 | 0.297528 | 0.008293 | -0.058195 | -0.106487 | 0.000000 | 0.270874 |
| 10 | C2, C16, C13, C3 | 17 | -0.074856 | 0.087667 | 0.007193 | -0.058195 | -0.110913 | 0.000000 | 0.439060 |
| 10 | C2, C16, C3, C10 | 13 | -0.069105 | 0.157759 | 0.012944 | -0.045396 | -0.094679 | 0.062500 | 0.451860 |
| 12 | C2, C16, C4, C3, C8 | 8 | -0.144420 | 0.016326 | 0.002397 | -0.061299 | -0.107522 | -0.050000 | 0.604143 |
| 12 | C2, C16, C1, C3, C14 | 8 | -0.138397 | 0.057350 | 0.008420 | -0.059240 | -0.108492 | 0.000000 | 0.606202 |
| 12 | C2, C16, C1, C3, C8 | 7 | -0.144420 | 0.016326 | 0.002397 | -0.061299 | -0.107522 | -0.050000 | 0.604143 |
| 12 | C2, C16, C4, C3, C14 | 7 | -0.138397 | 0.057350 | 0.008420 | -0.059240 | -0.108492 | 0.000000 | 0.606202 |
| 14 | C2, C16, C4, C3, C14 | 10 | -0.138397 | 0.057350 | 0.008420 | -0.059240 | -0.108492 | 0.000000 | 0.606202 |
| 14 | C2, C16, C4, C3, C8 | 9 | -0.144420 | 0.016326 | 0.002397 | -0.061299 | -0.107522 | -0.050000 | 0.604143 |
| 14 | C2, C16, C1, C3, C8 | 7 | -0.144420 | 0.016326 | 0.002397 | -0.061299 | -0.107522 | -0.050000 | 0.604143 |
| 14 | C2, C16, C1, C3, C14 | 4 | -0.138397 | 0.057350 | 0.008420 | -0.059240 | -0.108492 | 0.000000 | 0.606202 |
| 16 | C2, C16, C1, C4, C3, C14 | 17 | -0.211849 | 0.051888 | 0.011594 | -0.059240 | -0.095810 | 0.000000 | 0.774389 |
| 16 | C2, C16, C1, C4, C3, C8 | 12 | -0.216906 | 0.029256 | 0.006537 | -0.061299 | -0.095980 | -0.041667 | 0.772329 |
| 16 | C2, C16, C1, C4, C3, C6 | 1 | -0.206666 | 0.075084 | 0.016777 | -0.053996 | -0.087495 | 0.041667 | 0.779633 |

La tabla muestra las carteras únicas a las que converge SA, con su frecuencia, su `F₀`, su gap y las diferencias de componentes respecto al óptimo. Es el resultado más informativo de SA, porque revela que el método no falla de forma aleatoria: cae en un conjunto pequeño de atractores.

- **`n = 6`.** Cuatro atractores: dos óptimos (`C16, C13` y `C2, C13`, `13` ejecuciones) y dos mínimos locales (`C2, C9` y `C16, C9`, `17` ejecuciones). Los mínimos locales tienen `ΔB = +0.058195`, `ΔD = +0.346018`, `ΔC = 0` y `ΔF₀ = +0.051589`. El fallo es casi todo solape.
- **`n = 8`.** Dos atractores: `C16/C2, C13, C3` (`15` ejecuciones) y `C16/C2, C3, C7` (`15`). Los gaps son `0.297528` y `0.642127`; las diferencias absolutas, `0.008293` y `0.017898`. SA sustituye `C9` por `C13` o `C7`, perdiendo cobertura (`ΔB` negativo) y reduciendo solape.
- **`n = 10`.** Dos atractores: `C2, C16, C13, C3` (`17`) y `C2, C16, C3, C10` (`13`). El primero cambia `C9` por `C13`; el segundo, `C9` por `C10`. Los gaps son `0.087667` y `0.157759`.
- **`n = 12`.** Cuatro atractores, todos con `C2, C16, C3` y una combinación de `C1`/`C4` y `C8`/`C14`. Los gaps son `0.016326` y `0.057350`. La diferencia entre ellos es solo qué control de relleno entra; el núcleo es el mismo.
- **`n = 14`.** Los mismos cuatro atractores que `n = 12`, con recuentos distintos (`10/9/7/4`). La instancia añade `C6` y `C12`, pero SA tampoco los elige.
- **`n = 16`.** Tres atractores: `C2, C16, C1, C4, C3, C14` (`17`), `C2, C16, C1, C4, C3, C8` (`12`) y `C2, C16, C1, C4, C3, C6` (`1`). Ninguno incluye `C9`. El mejor (`C8`) queda a `0.029256` de gap relativo (`0.006537` absoluto); el peor (`C6`), a `0.075084`.

### 8.4 La paradoja de `TCI`

En `n = 6`, las carteras que fallan tienen más `TCI` que el óptimo. En `n ≥ 8`, tienen menos. No hay contradicción: `TCI` mide solo cobertura. En `n = 6`, el óptimo renuncia a `C9` para evitar su solape con `C2`; las carteras que fallan se quedan con `C9`, suben `B` y suben mucho `D`. En `n ≥ 8`, el óptimo ya ha incorporado `C9` y `C3`, y las carteras de SA sustituyen un control de cobertura por otro de menor carga/solape; bajan `B` y también `D`. El resultado neto es un `F₀` peor, pero la `TCI` no lo refleja.

### 8.5 El efecto del schedule congelado

La combinación de `T₀ = 1`, `T_min = 1e-3` y `200` niveles hace que la cadena pase de una exploración muy permisiva a un descenso casi greedy. En `n = 6`, donde las diferencias de `F₀` son del orden de `0.05`, la temperatura inicial es alta en relación con el paisaje y la cadena puede aceptar casi cualquier intercambio; cuando se enfría, ya está en la cuenca de `C2, C9` o `C16, C9`. En `n = 16`, las diferencias son mayores (`0.005–0.010` entre atractores), pero la cadena sigue sin encontrar la combinación exacta porque el óptimo requiere un intercambio específico (`C9` en lugar de `C8`/`C14`) que no se visita en la fase de alta temperatura.

No se probó otro schedule. Lo que se puede decir es que el schedule especificado produce estos atractores; no que SA sea incapaz de encontrar el óptimo con cualquier configuración.

---

## 9. QAOA

### 9.1 Protocolo

QAOA se ejecuta con `QAOAAnsatz` de Qiskit, `p = 1`, sobre el QUBO penalizado convertido a Ising. El ansatz usa el operador de coste y un mixer `X`; los dos parámetros (`γ`, `θ`) se optimizan con COBYLA, con un máximo de `100` iteraciones. La evaluación se hace con Statevector y el muestreo final con Aer, `1,024` disparos y `10` semillas congeladas (`260813–260822`). La profundidad del circuito va de `30` a `90`.

La selección de la cartera devuelta es la mejor cartera factible entre las `1,024` muestras, no la moda. La moda se registra por separado. Esta distinción es esencial para interpretar los aciertos.

### 9.2 Calidad de la solución

| n | Aciertos | Casi-ópt. | Gap med. | IQR Gap | Mejor | Peor | \|ΔF₀\| med. | TCI med. | Evals med. | Evals máx. | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 10/10 | 10/10 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.175708 | 36.5 | 67 | 30 |
| 8 | 10/10 | 10/10 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.329069 | 29.0 | 79 | 42 |
| 10 | 7/10 | 7/10 | 0.000000 | 0.030722 | 0.000000 | 0.090056 | 0.000000 | 0.497256 | 26.0 | 65 | 54 |
| 12 | 6/10 | 6/10 | 0.000000 | 0.034625 | 0.000000 | 0.073629 | 0.000000 | 0.665442 | 32.0 | 71 | 66 |
| 14 | 2/10 | 2/10 | 0.039822 | 0.032106 | 0.000000 | 0.138029 | 0.005847 | 0.560740 | 39.0 | 65 | 78 |
| 16 | 0/10 | 0/10 | 0.111480 | 0.067515 | 0.037464 | 0.202284 | 0.024909 | 0.686373 | 24.5 | 65 | 90 |

Las `60` ejecuciones devuelven al menos una cartera factible. Los aciertos caen de `10/10` (`n = 6`, `n = 8`) a `7/10`, `6/10`, `2/10` y `0/10`. El gap mediano es cero hasta `n = 12`, sube a `0.039822` en `n = 14` y a `0.111480` en `n = 16`. La `TCI` mediana coincide con la exacta hasta `n = 12`, baja a `0.560740` en `n = 14` y a `0.686373` en `n = 16`.

La tasa de casi-óptimos es igual a la de óptimos en todas las instancias: ninguna ejecución no óptima queda dentro del `1%` de `Gap_F`. Por eso no se duplica la columna.

### 9.3 Muestreo: dónde está la masa

| n | P_ópt med. | P_fact med. | Gap modal med. | P_modal med. | Carteras óptimas | Aciertos esperados |
|---|---:|---:|---:|---:|---:|---:|
| 6 | 0.058594 | 0.457520 | 85.846464 | 0.166016 | 2 | 10.000 |
| 8 | 0.011719 | 0.295898 | 1.096455 | 0.014648 | 2 | 9.975 |
| 10 | 0.001465 | 0.209473 | 0.297511 | 0.004883 | 1 | 5.803 |
| 12 | 0.000977 | 0.175781 | 0.251725 | 0.002930 | 2 | 4.112 |
| 14 | 0.000000 | 0.270020 | 0.320263 | 0.001953 | 2 | 1.265 |
| 16 | 0.000000 | 0.129395 | 0.531259 | 0.001953 | 1 | 0.000 |

La tabla separa la mejor muestra de la muestra típica. En `n = 6`, la cartera factible modal tiene un gap de `85.846464` y una probabilidad de `0.166016`, mientras que la masa óptima es `0.058594`. En `n = 16`, la modal tiene un gap de `0.531259`, la masa óptima es `0` y la masa factible es `0.129395` (unas `132` muestras de `1,024`). La distribución se concentra en carteras factibles que no son óptimas.

La masa óptima mediana cae de `0.058594` a `0` y la factible de `0.457520` a `0.129395`. La masa factible no baja de forma monótona: en `n = 14` sube a `0.270020`, por encima de `n = 12` (`0.175781`). El ansatz aprende a quedarse en el subespacio factible, pero no a distinguir la cartera óptima dentro de él.

### 9.4 Los aciertos se explican por el muestreo, no por la concentración

Si se toma la `P_ópt` observada de cada ejecución como si fuera la probabilidad verdadera, la probabilidad de ver al menos una muestra óptima en `1,024` disparos es `1 - (1 - P_ópt)^1024`. Sumando por ejecución:

| `n` | Aciertos observados | Aciertos esperados por esa cuenta | `P_ópt` mediana | Carteras óptimas |
|---:|---:|---:|---:|---:|
| 6 | 10/10 | 10.000 | 0.058594 | 2 |
| 8 | 10/10 | 9.975 | 0.011719 | 2 |
| 10 | 7/10 | 5.803 | 0.001465 | 1 |
| 12 | 6/10 | 4.112 | 0.000977 | 2 |
| 14 | 2/10 | 1.265 | 0 | 2 |
| 16 | 0/10 | 0.000 | 0 | 1 |

La cuenta es descriptiva, no un test: `P_ópt` se estima con las mismas `1,024` muestras que se usan para seleccionar la mejor, así que hay circularidad. Aun así, el orden de magnitud coincide y muestra el mecanismo: el acierto es un evento de “mejor de muchas muestras”, no una concentración aprendida.

De hecho, tomando la masa óptima mediana, la masa por cartera óptima es **menor** que la de una distribución uniforme sobre las carteras factibles en `n = 6–12`:

- `n = 6`: `0.058594 / 2 = 0.029297` por cartera óptima, frente a `1/15 = 0.066667` uniforme; ratio `0.44`.
- `n = 8`: `0.011719 / 2 = 0.005859` frente a `1/56 = 0.017857`; ratio `0.33`.
- `n = 10`: `0.001465` frente a `1/210 = 0.004762`; ratio `0.31`.
- `n = 12`: `0.000977 / 2 = 0.000488` frente a `1/792 = 0.001263`; ratio `0.39`.

En `n = 14` la mediana es `0`, pero las dos ejecuciones con masa no nula dan `0.000977 / 2 = 0.000488` por cartera óptima, también por debajo de `1/2,002 = 0.000499` (ratio `0.98`). En `n = 16` la masa es `0` en las diez ejecuciones.

Es decir: el ansatz no está “señalando” el óptimo; está repartiendo masa por el espacio factible y, en algunos tamaños, evita el óptimo más de lo que lo haría el azar uniforme. El acierto aparece porque `1,024` muestras sobre `15` o `56` carteras factibles es mucho muestreo. Cuando el espacio factible crece a `2,002` o `8,008`, ese muestreo deja de bastar.

### 9.5 El caso `n = 14`: la mediana engaña

En `n = 14`, la `P_ópt` mediana es `0`, pero dos ejecuciones (semillas `260819` y `260820`) tienen `P_ópt = 0.000977` y aciertan. Las otras ocho tienen `P_ópt = 0` y fallan. La distribución de `P_ópt` es bimodal, no centrada en cero: la mediana oculta que hay dos ejecuciones con una muestra óptima. Esto explica que la tasa de acierto sea `2/10` y no `0/10`, y que el gap mediano sea `0.039822` pese a que la mayoría de las ejecuciones no se acerque al óptimo.

En `n = 16` no hay ninguna ejecución con `P_ópt > 0`: las diez tienen `0/1,024`. La cota superior empírica por ejecución es `3/1,024 ≈ 0.00293` (regla de tres), pero el dato observado es cero en todas.

### 9.6 Profundidad, evaluaciones y presupuesto

La profundidad crece de `30` a `90`, un factor `3`, mientras que el número de carteras factibles crece `533.9×`. El número mediano de evaluaciones de COBYLA se mantiene entre `24.5` y `39`, y el máximo observado es `79`; nunca se agota el límite de `100`. El límite activo no es el presupuesto de evaluaciones, sino la geometría del ansatz y la concentración de la masa.

El coste por evaluación crece con `n`: el probe mide `1.269 ms` en `n = 8` y `54.07 ms` en `n = 16` (`42.6×`). Ese crecimiento, junto con el número de evaluaciones, explica el aumento del tiempo total de QAOA.

---

## 10. Comparación estadística SA–QAOA

### 10.1 Método pre-declarado

Se comparan las distribuciones de `Gap_F` de SA (`30` ejecuciones) y QAOA (`10` ejecuciones) en cada tamaño con la prueba bilateral de Mann–Whitney. Los seis valores `p` se corrigen con el procedimiento de Holm. El tamaño de efecto es el delta de Cliff:

```
δ = P(Gap_SA > Gap_QAOA) - P(Gap_SA < Gap_QAOA)
```

Un `δ` positivo significa que SA tiende a tener gaps mayores (peor); uno negativo, que SA tiende a tener gaps menores (mejor). No se ejecutó ninguna prueba adicional.

### 10.2 Resultados

| n | U | p | Holm | δ | SA > QAOA | SA < QAOA | Empates | Gap SA med. | Gap QAOA med. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | 235.0 | 2.05922045e-03 | 6.17766134e-03 | +0.567 | 170 | 0 | 130 | 104.220202 | 0.000000 |
| 8 | 300.0 | 6.37998016e-07 | 3.82798810e-06 | +1.000 | 300 | 0 | 0 | 0.469827 | 0.000000 |
| 10 | 274.5 | 3.27964622e-05 | 1.63982311e-04 | +0.830 | 266 | 17 | 17 | 0.087667 | 0.000000 |
| 12 | 232.5 | 6.33938405e-03 | 1.26787681e-02 | +0.550 | 225 | 60 | 15 | 0.036838 | 0.000000 |
| 14 | 152.0 | 9.60179732e-01 | 9.60179732e-01 | +0.013 | 144 | 140 | 16 | 0.016326 | 0.039822 |
| 16 | 29.5 | 6.59566308e-05 | 2.63826523e-04 | -0.803 | 21 | 262 | 17 | 0.051888 | 0.111480 |

La tabla incluye los recuentos de parejas `SA > QAOA`, `SA < QAOA` y empates, porque el delta se calcula a partir de ellos y porque los empates son muchos en algunos tamaños.

- **`n = 6`.** `U = 235`, `p = 0.00205922`, Holm `0.00617766`, `δ = +0.567`. QAOA es mejor. Hay `130` empates de `300` parejas, porque `10` ejecuciones de QAOA tienen gap `0` y `13` de SA también.
- **`n = 8`.** `U = 300`, `p = 6.37998e-7`, Holm `3.82799e-6`, `δ = +1.000`. QAOA es mejor en todas las parejas: sus `10` ejecuciones tienen gap `0` y las `30` de SA, no.
- **`n = 10`.** `U = 274.5`, `p = 3.27965e-5`, Holm `0.000163982`, `δ = +0.830`. QAOA es mejor; hay `17` empates, todos entre las `17` ejecuciones de SA con gap `0.087667` y la única ejecución de QAOA con ese mismo gap.
- **`n = 12`.** `U = 232.5`, `p = 0.00633938`, Holm `0.0126788`, `δ = +0.550`. QAOA es mejor, con un efecto grande pero menor que en `n = 8`.
- **`n = 14`.** `U = 152`, `p = 0.960180`, Holm `0.960180`, `δ = +0.013`. No hay evidencia de diferencia. Las distribuciones se solapan casi por completo.
- **`n = 16`.** `U = 29.5`, `p = 6.59566e-5`, Holm `0.000263827`, `δ = -0.803`. SA es mejor: `262` de `300` parejas tienen `Gap_SA < Gap_QAOA`.

### 10.3 Cómo leer la tabla

**El signo es la clave.** Un `δ` positivo no significa “SA mejor”; significa “SA con gaps mayores”. En `n = 6–12`, QAOA gana. En `n = 16`, SA gana. En `n = 14`, empate estadístico.

**La significación no es la magnitud.** En `n = 12`, el Holm es `0.0126788` y el `δ` es `+0.550`, pero la diferencia mediana es `0.036838` vs `0` en `Gap_F`; en `n = 16`, el Holm es `0.000263827` y el `δ` es `-0.803`, pero ambos métodos fallan el óptimo. La prueba dice qué distribución tiende a ser menor, no si la diferencia es relevante para una decisión.

**Los tamaños son desiguales.** SA tiene `30` ejecuciones y QAOA `10`. Mann–Whitney maneja tamaños desiguales, pero la potencia y la precisión del `δ` no son simétricas. Los empates se corrigen con el método asintótico de SciPy, que es el que se usó.

**`n = 6` y `n = 8` son degenerados.** Las `10` ejecuciones de QAOA tienen gap exactamente `0`. La prueba compara SA contra una constante; el `p` es válido, pero no describe una diferencia entre dos distribuciones. El protocolo ya lo advertía. Las comparaciones sustantivas son `n = 10`, `n = 12` y `n = 16`.

**El test es sobre `Gap_F`, no sobre `|ΔF₀|`.** En `n = 6`, el denominador casi nulo infla el gap. Una prueba sobre `|ΔF₀|` podría dar otro resultado, pero no estaba pre-declarada y no se ejecutó. No se debe inferir.

**No hay ajuste por otras variables.** No se comparan `TCI`, carga, identidad de cartera ni tiempos con pruebas. Las diferencias de `TCI` y de cartera se describen, no se testan.

---

## 11. Huella computacional

### 11.1 Tiempos por instancia

| n | Exhaustivo (ms) | CP-SAT (ms) | Greedy (ms) |
|---|---:|---:|---:|
| 6 | 0.087 | 3.024 | 0.031 |
| 8 | 0.199 | 2.631 | 0.039 |
| 10 | 1.221 | 12.951 | 0.061 |
| 12 | 3.136 | 30.637 | 0.080 |
| 14 | 11.506 | 19.093 | 0.095 |
| 16 | 50.299 | 16.990 | 0.118 |
| Total | 66.449 | 85.326 | 0.423 |

| n | SA total (s) | SA / ejec. (s) | QAOA total (s) | QAOA / ejec. (s) | QAOA/SA |
|---|---:|---:|---:|---:|---:|
| 6 | 2.874 | 0.096 | 0.347 | 0.035 | 0.36 |
| 8 | 3.876 | 0.129 | 0.504 | 0.050 | 0.39 |
| 10 | 4.980 | 0.166 | 0.822 | 0.082 | 0.50 |
| 12 | 5.886 | 0.196 | 1.733 | 0.173 | 0.88 |
| 14 | 6.931 | 0.231 | 5.531 | 0.553 | 2.39 |
| 16 | 7.796 | 0.260 | 15.943 | 1.594 | 6.14 |
| Total | 32.343 | — | 24.881 | — | — |

Totales de la campaña: exacto `0.0664 s`, CP-SAT `0.0853 s`, greedy `0.000423 s`, SA `32.343 s`, QAOA `24.881 s`. El exacto es tres órdenes de magnitud más barato que SA o QAOA porque `n ≤ 16` y `2ⁿ ≤ 65,536`; el CP-SAT también es barato, aunque su tiempo no sea monótono.

### 11.2 Escalado

- **Exhaustivo:** `0.087 → 50.299 ms`, factor `578.0`. Crece con `2ⁿ`, como se espera.
- **SA por ejecución:** `0.096 → 0.260 s`, factor `2.71`. Crece aproximadamente con `n`, porque hay `200` niveles y `10n` propuestas por nivel.
- **QAOA por ejecución:** `0.035 → 1.594 s`, factor `45.89`. Crece mucho más rápido porque la evaluación del estado y el número de evaluaciones de COBYLA aumentan con `n`; el probe mide `42.6×` en el coste por evaluación entre `n = 8` y `n = 16`.

### 11.3 Optimización frente a muestreo en QAOA

| `n` | `t_opt` mediano (s) | `t_muestreo` mediano (s) | `t_opt / (t_opt + t_muestreo)` |
|---:|---:|---:|---:|
| 6 | 0.032742 | 0.000836 | 97.51% |
| 8 | 0.039650 | 0.001233 | 96.98% |
| 10 | 0.063251 | 0.002311 | 96.48% |
| 12 | 0.154417 | 0.003313 | 97.90% |
| 14 | 0.542658 | 0.005916 | 98.92% |
| 16 | 1.200606 | 0.006760 | 99.44% |

El muestreo final de `1,024` disparos es barato: entre `0.0008` y `0.0068 s`. Casi todo el tiempo se va en optimizar los dos parámetros y evaluar el estado. En `n = 16`, el muestreo es el `0.56%` del tiempo. Cualquier discusión sobre el coste de QAOA en este experimento es, sobre todo, una discusión sobre el coste de la optimización clásica de parámetros y de la simulación del estado, no sobre el número de disparos.

### 11.4 Lo que los tiempos no dicen

No son tiempos de QPU. No incluyen ruido, transpilación a un hardware real, corrección de errores ni colas. No demuestran ventaja cuántica. A `n ≤ 16`, la enumeración exacta en un portátil es más rápida que ambos heurísticos, lo que fija el listón de comparación: cualquier afirmación de ventaja tendría que superar un exacto de `50 ms` en el caso mayor.

---

## 12. Evidencia de implementación de QAOA

### 12.1 Qué comprueba el probe

El probe (`scripts/qaoa_ansatz_probe.py`, resultados en `qaoa_probe.json`) verifica que el circuito de QAOA representa el QUBO que se dice que representa. No es una prueba de rendimiento; es una prueba de validez.

| Comprobación | n = 8 | n = 16 | Lectura |
|---|---:|---:|---:|
| Error máximo de mapeo QUBO→Ising | 1.42e-14 | — | Coincide con el épsilon de máquina |
| Máx. \|QUBO − F₀\| | 3.43e-06 | 5.97e-06 | Cuantización a 6 decimales |
| Expectativa Statevector | -3.046694878105814 | — | Fuerza bruta: -3.046694878105816 |
| Aer: cadenas únicas | 172 | — | 0.00498 s |
| Mín. penalizado | -18.027873 | — | Igual al mínimo factible |
| Coste por evaluación | 1.269 ms | 54.070 ms | Factor 42.6× |
| Profundidad del circuito | 42 | 90 | — |

### 12.2 Lectura de cada comprobación

- **Mapeo QUBO→Ising.** El error máximo entre `<x|H|x>` y `xᵀQ₀x` sobre todos los estados de la base es `1.42e-14` en `n = 8`. Es el orden del épsilon de máquina, no un error de formulación.
- **Consistencia del objetivo.** La diferencia máxima entre la energía del QUBO y `F₀` es `3.43e-6` en `n = 8` y `5.97e-6` en `n = 16`. Es la cuantización a 6 decimales, no un error del mapeo.
- **Expectativa.** Statevector y fuerza bruta dan `-3.046694878105814` y `-3.046694878105816`; la diferencia es `2.22e-15`. El ansatz y la enumeración del Hamiltoniano coinciden.
- **Aer.** El muestreo devuelve `172` cadenas únicas en `0.00498 s`; el backend funciona y produce diversidad.
- **Penalización.** El mínimo penalizado es `-18.027873`, igual al mínimo factible y a `F₀* - 2K²`. La penalización no esconde una solución infactible mejor.
- **Coste por evaluación.** `1.269 ms` en `n = 8` (profundidad `42`) y `54.07 ms` en `n = 16` (profundidad `90`). El factor `42.6×` es la causa principal del crecimiento del tiempo de QAOA.
- **Ejecuciones de prueba.** Tres semillas en `n = 8` (`260813–260815`) alcanzan el óptimo, con `40`, `80` y `25` evaluaciones y `P_ópt` de `0.023438`, `0.011719` y `0.005859`, respectivamente. Son coherencias con la campaña principal, no ejecuciones independientes: las semillas están dentro del conjunto principal.

### 12.3 Una implementación alternativa descartada

El probe también comparó una implementación manual alternativa del circuito. No reproducía el Hamiltoniano del QUBO y se descartó; no se usa en ningún resultado de este informe. La campaña principal usa `QAOAAnsatz` con el mapeo verificado.

---

## 13. Sensibilidad pre-declarada

Esta sección recoge la campaña de sensibilidad pre-declarada en la §6.13 del manuscrito y anunciada en la §7.5. No cambia el protocolo congelado: usa los mismos datos, el mismo objetivo y las tres primeras semillas de QAOA (`260813–260815`). Solo cambia un factor del modelo —el umbral `τ`, el perfil de impacto, los pesos o la capacidad— o la profundidad del ansatz. Todas las cifras proceden de `experiment/results/sensitivity_results.json` y se generan con `experiment/scripts/render_resultados_section13.py`.

### 13.1 Qué se ejecutó y cómo se valida

| Bloque | Variantes | n | Semillas | Ejecuciones nuevas |
|---|---|---|---|---|
| Modelado | 7 | 12, 16 | `260813–260815` | 42 QAOA `p = 1`; 14 exactos, 14 greedy y 14 CP-SAT |
| Profundidad | `p = 1` vs `p = 2` | 8, 12, 16 | `260813–260815` | 9 QAOA `p = 2` |

Cada variante de modelado tiene su propio óptimo exacto, porque cambiar `τ`, el impacto, los pesos o `K` cambia el objetivo. El óptimo se calcula dos veces —enumeración exhaustiva de todas las carteras de cardinalidad fija y CP-SAT—, se conserva el conjunto completo de empates y se comprueba que el mínimo del QUBO penalizado es factible. Las 14 celdas coinciden: CP-SAT reproduce el valor exhaustivo y cae dentro del conjunto de empates, y el margen de penalización es positivo en todas.

Antes de ejecutar nada nuevo, el pipeline se validó contra la campaña primaria corregida. El KRI de `τ = 0.99` se reproduce con `146` filas y una diferencia máxima de `1.11e-16`; los `21` escenarios se reproducen con una diferencia máxima de `9.71e-17` en `ρ`; y las seis matrices `Q₀` primarias coinciden exactamente (`0.0` de diferencia máxima). La validación es una puerta: si fallara, la campaña no se escribe. No falló. En total se añaden `51` ejecuciones de QAOA —`42` de modelado y `9` de profundidad—, además de los `9` registros `p = 1` que se reutilizan de la campaña primaria.

### 13.2 Escenarios de riesgo bajo cada perfil

La tabla siguiente compara los `21` escenarios en los cuatro perfiles. En todos ellos `ρ` suma `1`. El umbral `τ` actúa sobre la evidencia benigna y, por tanto, sobre `ρ`; el perfil por rol no cambia la evidencia, pero pondera el impacto por el activo afectado.

| ID | Amenaza | Activo | ρ (τ = 0.95) | ρ (τ = 0.99) | ρ (τ = 0.995) | ρ (rol) |
|---|---|---|---:|---:|---:|---:|
| R1 | Brute force | core_infrastructure | 0.040127 | 0.036231 | 0.036058 | 0.045902 |
| R2 | DDoS | core_infrastructure | 0.057785 | 0.060980 | 0.061473 | 0.077257 |
| R3 | DDoS | industrial_sensors | 0.061224 | 0.065090 | 0.065784 | 0.061848 |
| R4 | DDoS | cameras | 0.054338 | 0.057613 | 0.058197 | 0.054744 |
| R5 | DDoS | smart_plug_groups | 0.055385 | 0.058533 | 0.059173 | 0.037078 |
| R6 | DoS | core_infrastructure | 0.061611 | 0.064578 | 0.065196 | 0.081815 |
| R7 | DoS | industrial_sensors | 0.063710 | 0.067586 | 0.068325 | 0.064219 |
| R8 | DoS | cameras | 0.056643 | 0.059709 | 0.060000 | 0.056735 |
| R9 | DoS | smart_plug_groups | 0.062634 | 0.064141 | 0.064678 | 0.040631 |
| R10 | Malware | core_infrastructure | 0.049262 | 0.046022 | 0.045096 | 0.058306 |
| R11 | Malware | industrial_sensors | 0.039883 | 0.040567 | 0.041010 | 0.038546 |
| R12 | Malware | cameras | 0.036896 | 0.038004 | 0.037086 | 0.036112 |
| R13 | MITM | core_infrastructure | 0.025439 | 0.020043 | 0.019373 | 0.025393 |
| R14 | MITM | industrial_sensors | 0.007820 | 0.007168 | 0.007214 | 0.006811 |
| R15 | MITM | cameras | 0.030461 | 0.027483 | 0.026489 | 0.026114 |
| R16 | MITM | smart_plug_groups | 0.038088 | 0.027357 | 0.027656 | 0.017330 |
| R17 | Reconnaissance | core_infrastructure | 0.056866 | 0.056873 | 0.055690 | 0.072054 |
| R18 | Reconnaissance | industrial_sensors | 0.057747 | 0.060925 | 0.061486 | 0.057891 |
| R19 | Reconnaissance | cameras | 0.057783 | 0.060014 | 0.059020 | 0.057025 |
| R20 | Reconnaissance | smart_plug_groups | 0.028564 | 0.029265 | 0.029504 | 0.018538 |
| R21 | Web | core_infrastructure | 0.057734 | 0.051819 | 0.051491 | 0.065651 |

El rango de `ρ` es estrecho en los cuatro perfiles: `0.007820–0.063710` con `τ = 0.95`, `0.007168–0.067586` con `τ = 0.99`, `0.007214–0.068325` con `τ = 0.995` y `0.006811–0.081815` con perfil por rol. El mayor desplazamiento del perfil por rol es `R9` (DoS en `smart_plug_groups`): pasa de `0.064141` a `0.040631` (baja `0.023510`). El cambio es pequeño en términos absolutos, pero suficiente para alterar el orden relativo de algunos escenarios. Los resultados de la §13.3 muestran que ese cambio de orden no basta para cambiar la cartera óptima.

### 13.3 Sensibilidad de modelado

La tabla siguiente resume las siete variantes a `n = 12` y `n = 16`. `TCI*` y `F0*` son los valores exactos del óptimo de la variante; `Aciertos` cuenta las ejecuciones de QAOA que alcanzan ese óptimo sobre las tres semillas.

| Variante | n | K | Empates | Cartera óptima | `TCI*` | `F0*` | Aciertos | `Gap_F` mediano |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| τ = 0.95 | 12 | 5 | 2 | C2, C16, C4, C9, C3 | 0.657031 | -0.142758 | 0/3 | 0.035157 |
| τ = 0.95 | 16 | 6 | 1 | C2, C16, C1, C4, C9, C3 | 0.823702 | -0.218388 | 0/3 | 0.098293 |
| τ = 0.995 | 12 | 5 | 2 | C2, C16, C4, C9, C3 | 0.666246 | -0.147225 | 1/3 | 0.050942 |
| τ = 0.995 | 16 | 6 | 1 | C2, C16, C1, C4, C9, C3 | 0.834592 | -0.223950 | 0/3 | 0.099330 |
| Rol | 12 | 5 | 2 | C2, C16, C4, C9, C3 | 0.659012 | -0.141863 | 1/3 | 0.017961 |
| Rol | 16 | 6 | 1 | C2, C16, C1, C4, C9, C3 | 0.825068 | -0.217368 | 0/3 | 0.094388 |
| SENS1 | 12 | 5 | 1 | C2, C16, C1, C4, C3 | 0.767911 | -0.371982 | 2/3 | 0.000000 |
| SENS1 | 16 | 6 | 1 | C2, C16, C1, C4, C9, C3 | 0.833628 | -0.451676 | 0/3 | 0.167213 |
| SENS2 | 12 | 5 | 1 | C2, C16, C9, C3, C8 | 0.501674 | -0.035651 | 1/3 | 0.322459 |
| SENS2 | 16 | 6 | 2 | C2, C16, C4, C9, C3, C8 | 0.669861 | -0.077178 | 0/3 | 0.306460 |
| `K_low` | 12 | 3 | 2 | C16, C3, C8 | 0.267770 | -0.032450 | 1/3 | 0.020555 |
| `K_low` | 16 | 4 | 1 | C2, C16, C3, C8 | 0.435957 | -0.084259 | 0/3 | 0.046820 |
| `K_high` | 12 | 6 | 1 | C2, C16, C1, C4, C9, C3 | 0.833628 | -0.223443 | 2/3 | 0.000000 |
| `K_high` | 16 | 8 | 1 | C2, C16, C1, C4, C9, C3, C5, C8 | 0.889810 | -0.331182 | 0/3 | 0.066779 |

**Umbral e impacto: la recomendación no cambia.** Con `τ = 0.95`, `τ = 0.995` o perfil por rol, la cartera óptima es la misma que en la campaña primaria: `C2, C16, C4, C9, C3` en `n = 12` (empatada con la variante que usa `C1` en lugar de `C4`) y `C2, C16, C1, C4, C9, C3` en `n = 16`. El `TCI*` se mueve como máximo `0.99` puntos porcentuales y `F0*` como máximo `0.006075`. En este bloque QAOA acierta `2/18` veces, con un `Gap_F` mediano entre `0.017961` y `0.099330`. Con tres semillas, la lectura es descriptiva: no se puede afirmar que el umbral o el perfil sean irrelevantes en general, solo que no cambian esta decisión en esta instancia congelada.

**Pesos: aquí sí cambia la cartera.** SENS1 `(0.75, 0.15, 0.10)` deja `n = 16` igual, pero en `n = 12` sustituye `C9` por `C1` y sube el `TCI` `10.25` puntos porcentuales. La cartera primaria cuesta `0.031374` bajo ese objetivo, así que ya no es óptima. SENS2 `(0.50, 0.25, 0.25)` cambia los dos tamaños: en `n = 12` quita el par `C1/C4` y añade `C8`, y el `TCI` cae `16.38` puntos; en `n = 16` añade `C8` y el `TCI` cae `16.38` puntos. La cartera primaria cuesta `0.025378` en `n = 12` y `0.012099` en `n = 16` bajo SENS2. La dirección es coherente con los pesos: dar más peso a la cobertura compra `C1`; dar más peso a la carga compra `C8`, que es el control de menor carga (`1`).

**Capacidad: cambia la cardinalidad, no la comparación directa.** Con `K_low`, `n = 12` usa `K = 3` y elige `C16, C3, C8` (empatada con `C2, C3, C8`), con `TCI* = 0.267770`; `n = 16` usa `K = 4` y elige `C2, C16, C3, C8`, con `TCI* = 0.435957`. Con `K_high`, `n = 12` usa `K = 6` y reproduce la cartera primaria de `n = 16`, con `TCI* = 0.833628`; `n = 16` usa `K = 8` y añade `C5` y `C8`, con `TCI* = 0.889810`. El núcleo `C2/C16, C3` sobrevive en todas las capacidades; lo que cambia es cuántos controles de relleno entran. Comparar `ΔF0` entre capacidades distintas no tiene sentido, porque el número de controles es otro.

**Los heurísticos no se ven afectados.** Greedy alcanza el óptimo exacto en `14/14` celdas. QAOA acierta `8/42`. Ninguna de estas variantes convierte el paisaje en un problema difícil para un heurístico simple; lo que cambia es qué cartera es óptima, no que el óptimo sea inalcanzable.

### 13.4 Estabilidad de la cartera primaria

La tabla siguiente traduce la comparación anterior a un solo número: cuánto cuesta, en `F0`, mantener la cartera primaria bajo cada variante. Un `0.000000` significa que la cartera primaria sigue siendo exactamente óptima; `n/a` indica que la capacidad cambia y la cartera primaria no es factible.

| Variante | `ΔF0`, n = 12 | `ΔF0`, n = 16 |
|---|---:|---:|
| τ = 0.95 | 0.000000 | 0.000000 |
| τ = 0.995 | 0.000000 | 0.000000 |
| Rol | 0.000000 | 0.000000 |
| SENS1 | 0.031374 | 0.000000 |
| SENS2 | 0.025378 | 0.012099 |
| `K_low` | n/a | n/a |
| `K_high` | n/a | n/a |

La conclusión es asimétrica. La cartera primaria es estable frente al umbral `τ` y frente al perfil de impacto: `ΔF0 = 0` en las seis celdas de `τ = 0.95`, `τ = 0.995` y perfil por rol. También es estable frente a SENS1 en `n = 16`. No lo es frente a los pesos en `n = 12` (`0.031374` con SENS1 y `0.025378` con SENS2) ni frente a SENS2 en `n = 16` (`0.012099`). En otras palabras: la recomendación aguanta cambios en cómo se mide el riesgo, pero no aguanta un cambio en cuánto se valora cobertura, solape y carga. Esa es la sensibilidad que el manuscrito debe declarar.

### 13.5 Profundidad: `p = 1` frente a `p = 2`

La comparación de profundidad es pareada: las tres semillas son las mismas en `p = 1` y en `p = 2`. Las filas `p = 1` no se vuelven a ejecutar; son el subconjunto de tres semillas de la campaña primaria. La tabla siguiente muestra el resumen.

| n | K | p | Aciertos | `Gap_F` med. | Mejor | Peor | `TCI` med. | `P_ópt` | Prof. | `t_opt` (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 8 | 3 | 1 | 3/3 | 0.000000 | 0.000000 | 0.000000 | 0.329069 | 0.011719 | 42 | 0.046 |
| 8 | 3 | 2 | 3/3 | 0.000000 | 0.000000 | 0.000000 | 0.329069 | 0.019531 | 68 | 0.231 |
| 12 | 5 | 1 | 1/3 | 0.040860 | 0.000000 | 0.073629 | 0.651488 | 0.000000 | 66 | 0.157 |
| 12 | 5 | 2 | 2/3 | 0.000000 | 0.000000 | 0.038783 | 0.665442 | 0.000977 | 104 | 0.668 |
| 16 | 6 | 1 | 0/3 | 0.148239 | 0.073146 | 0.202284 | 0.663209 | 0.000000 | 90 | 1.146 |
| 16 | 6 | 2 | 0/3 | 0.117148 | 0.112669 | 0.141795 | 0.677164 | 0.000000 | 140 | 8.947 |

**`n = 8`: sin cambio en el resultado.** Los dos niveles aciertan `3/3`. `p = 2` duplica aproximadamente la masa factible mediana (`0.325195` a `0.523438`) y sube `P_ópt` de `0.011719` a `0.019531`, pero el circuito pasa de `42` a `68` capas y el tiempo mediano de optimización de `0.046` a `0.231 s` (`5.0×`).

**`n = 12`: mejora clara pero no unánime.** Los aciertos pasan de `1/3` a `2/3` y el `Gap_F` mediano de `0.040860` a `0.000000`. La comparación pareada es mixta: la semilla `260813` empeora de `0` a `0.038783`, mientras `260814` y `260815` mejoran de `0.073629` y `0.040860` a `0`. El coste sube de `0.157` a `0.668 s` (`4.3×`).

**`n = 16`: mejora el mediano, pero no el mejor caso.** Ninguno de los dos niveles acierta. El `Gap_F` mediano baja de `0.148239` a `0.117148`, con dos semillas que mejoran y una que empeora; pero el mejor `p = 2` (`0.112669`) es peor que el mejor `p = 1` (`0.073146`). El circuito pasa de `90` a `140` capas y el tiempo mediano de `1.146` a `8.947 s` (`7.8×`). Dos de las tres ejecuciones agotan las `100` evaluaciones, así que el presupuesto de COBYLA sí se convierte en una restricción activa a este tamaño.

En conjunto, `p = 2` ayuda en `n = 12`, ayuda moderadamente en el mediano de `n = 16` y no cambia `n = 8`. No cierra la brecha en `n = 16` ni altera la comparación clásico-cuántica: el exacto sigue resolviendo la instancia en milisegundos. Tampoco conviene leer la mejora como una tendencia garantizada: son tres semillas y la comparación pareada tiene signos distintos.

### 13.6 Lectura e implicaciones

- **Robusto al umbral y al perfil de impacto.** `τ = 0.95`, `τ = 0.995` y el perfil por rol dejan la misma cartera y desplazan el `TCI*` menos de `1` punto porcentual. La decisión de tratamiento no es un artefacto de esos dos ajustes.
- **Sensible a los pesos.** SENS1 y SENS2 cambian la cartera en al menos un tamaño. El manuscrito debe presentar los pesos como una elección de política, no como un detalle técnico neutro.
- **La capacidad no es una sensibilidad de la misma cartera.** `K_low` y `K_high` cambian el número de controles; describen carteras distintas, no una versión perturbada de la misma.
- **Más profundidad no es la solución.** `p = 2` mejora `n = 12`, pero en `n = 16` el mejor caso empeora y el coste se multiplica. La conclusión de la §7.4 no cambia.
- **Todo es descriptivo.** Tres semillas por celda; no se aplican pruebas de significación. Los valores de `p = 1` en la §13.5 son el subconjunto de tres semillas de la campaña primaria, no una estimación independiente.
- **La validación es la garantía.** La reproducción exacta de `τ = 0.99` y de las seis matrices `Q₀` primarias es lo que permite comparar los nuevos números con los de la §7.4 sin mezclar pipelines.

## 14. Interpretación global

### 14.1 Lo que la evidencia sostiene

1. **La referencia exacta es fiable.** Dos métodos independientes coinciden, la penalización es factible y la cuantización no cambia carteras.
2. **QAOA `p = 1` es eficaz hasta `n = 12` en este entorno.** Encuentra el óptimo con `10/10`, `10/10`, `7/10` y `6/10`. Pero lo hace por selección de la mejor de `1,024` muestras, no porque la distribución se concentre en el óptimo.
3. **QAOA falla en `n = 14–16`.** En `n = 16`, ninguna de las `10` ejecuciones ve una muestra óptima. La profundidad crece `3×` y el espacio factible `534×`; el ansatz no compensa.
4. **SA es competitivo en valor absoluto, no en identidad.** Para `n ≥ 8`, sus carteras quedan a `0.0024–0.0131` de `F₀*`, pero sustituyen controles (`C9` por `C8`, `C13` o `C14`) y cambian la decisión.
5. **El paisaje es plano cerca del óptimo.** Las diferencias entre carteras near-óptimas son pequeñas en `F₀` pero grandes en qué control se implementa. `F₀` solo no basta para decidir.
6. **El modelo tiene una tensión de redundancia.** La cobertura aditiva y los gemelos `C1/C2/C4/C16` hacen que el óptimo pueda incluir varios controles idénticos. Es una propiedad del modelo congelado, visible en los datos, no un fallo de los solvers.

### 14.2 Lo que es específico de este paisaje

El éxito del greedy y la estructura de los óptimos no son universales. Dependen de que:

- cuatro controles sean aplicables a todos los escenarios y concentren `67.27%` de `b`;
- el solape tenga una distribución bimodal, con `37` pares a cero y `9` a uno;
- el óptimo de `n = 6` esté casi a cero, lo que hace que el gap relativo sea extremo;
- `K` cambie de `2` a `6`, no de forma continua;
- `n = 12` y `n = 14` compartan `K = 5`, lo que produce la saturación.

Cambiar el orden de inclusión, los pesos o el perfil de impacto puede cambiar qué control es “de relleno”. Los resultados no son una propiedad abstracta de AURORA-Q; son una propiedad de esta instancia congelada.

### 14.3 Lo que no se puede concluir

- **No hay ventaja cuántica.** Todo es simulación clásica de un circuito de `6–16` cúbits; el exacto es más rápido.
- **No hay superioridad general de QAOA.** QAOA gana en `n = 6–12`, pero pierde en `n = 16` y no se probó `p = 2`, ruido ni hardware.
- **No hay superioridad general de SA.** SA gana en `n = 16`, pero falla en `n = 6–12` y su schedule no se optimizó.
- **Robustez parcial a `τ`, impacto y pesos.** La campaña de sensibilidad (§13) demuestra que la cartera óptima es robusta a `τ = 0.95/0.995` y al perfil por rol, pero sensible a los pesos `(0.75,0.15,0.10)` y `(0.50,0.25,0.25)`. Las variaciones en capacidad (`K_low/K_high`) definen carteras distintas por cardinalidad.
- **No hay causalidad.** `F₀` es una puntuación de decisión; no mide reducción de incidentes.
- **No hay generalización más allá de `n = 16`.** El crecimiento exponencial del espacio factible no se estudió.

### 14.4 Lectura práctica por capacidad

Si se usa el modelo como herramienta de decisión, la cartera exacta por `K` es:

- **`K = 2`:** `C2, C13` o `C16, C13`. No elegir `C2, C9` solo porque tiene más `TCI`; el solape lo penaliza.
- **`K = 3`:** `C2, C9, C3` o `C16, C9, C3`. `C9` ya compensa su solape.
- **`K = 4`:** `C2, C16, C9, C3`. Es la primera cartera con los dos gemelos de baja carga.
- **`K = 5`:** `C2, C16, C9, C3` más `C1` o `C4`. Son indistinguibles en cobertura; `C1` y `C4` solo se diferencian por el identificador.
- **`K = 6`:** `C2, C16, C1, C4, C9, C3`. Es la de máxima cobertura y coincide con el óptimo.

La advertencia es que `C1`, `C2`, `C4` y `C16` tienen la misma aplicabilidad en la matriz congelada. La cartera de `K = 6` incluye los cuatro; operativamente, eso es defensa en profundidad, pero el modelo lo puntúa como cuatro contribuciones de cobertura. Si se quiere evitar la doble contabilidad, hay que cambiar el modelo (por ejemplo, agrupar controles equivalentes o descontar duplicados en `B`), no el solver. Este informe no hace ese cambio; solo lo señala.

---

## 15. Limitaciones y amenazas a la validez

### 15.1 Datos y modelo

- **Un solo conjunto de datos.** El benchmark procede de un testbed con `38` dispositivos y `21` escenarios no vacíos. No es una muestra de organizaciones reales.
- **Un solo `τ` y un solo perfil de impacto.** `τ = 0.99` y perfil neutral eran los valores primarios. La campaña de sensibilidad (§13) cubre `τ = 0.95/0.995`, perfil por rol, pesos alternativos, `K_LOW/K_HIGH` y `p = 2` y no cambia esa afirmación en lo sustancial, sino que la matiza: la sensibilidad es real a los pesos, no al umbral o al perfil de impacto.
- **KRI sensible a la definición.** Las componentes `S` y `D` casi no se activan en MITM; el peso bajo de MITM es un artefacto de las features, no una conclusión de riesgo.
- **Cobertura aditiva.** `B` suma `b_j` sin descontar duplicados; `D` solo penaliza el solape con peso `0.25`. Los gemelos `C1/C2/C4/C16` y `C11/C12/C15` son el caso extremo.
- **Carga lineal.** `C` es la media de `c_j`; no modela costes fijos, dependencias ni economías de escala.
- **`TCI` no es reducción de riesgo.** Es una cuota de cobertura ponderada; no debe interpretarse como porcentaje de riesgo eliminado.

### 15.2 Optimización

- **Tamaño pequeño.** `n ≤ 16`, `2ⁿ ≤ 65,536`. No se estudia el escalado más allá.
- **SA con schedule fijo.** `T₀ = 1`, `T_min = 1e-3`, `200` niveles, `10n` propuestas. No se optimizó; los resultados son de este schedule, no de SA en general.
- **QAOA `p = 1`.** Un solo nivel; COBYLA; `1,024` disparos; `10` semillas. La sensibilidad añade `p = 2` en las tres instancias con tres semillas (§13.5): ayuda en `n = 12`, pero no cierra la brecha en `n = 16`. No se han explorado otros optimizadores ni más disparos.
- **Simulación ideal.** Aer con Statevector, sin ruido, sin transpilación, sin QPU. Los tiempos no son de hardware real.
- **Selección de la mejor muestra.** QAOA devuelve la mejor de `1,024`, no la moda. Los aciertos no implican que la distribución esté concentrada.
- **Presupuesto de COBYLA.** Nunca se agotaron las `100` iteraciones; el límite no es el presupuesto, pero no se exploró si más iteraciones habrían ayudado.

### 15.3 Estadística

- **Test sobre `Gap_F`.** No se testó `|ΔF₀|`, `TCI`, carga ni identidad de cartera. En `n = 6`, el gap es inestable.
- **Tamaños desiguales.** `30` vs `10`; los empates son frecuentes.
- **Distribuciones degeneradas.** En `n = 6` y `n = 8`, QAOA tiene gap `0` en todas las ejecuciones; el `p` compara contra una constante.
- **Sin ajuste por variables adicionales.** No hay modelo mixto ni covariables; el diseño es de comparación directa por tamaño.
- **Multiplicidad.** Holm corrige las seis comparaciones; no se hicieron otras.

### 15.4 Validez externa

- **Un entorno.** Los tiempos son de un Apple arm64 con 10 núcleos y 16 GB; no se trasladan.
- **Una versión de software.** Qiskit `2.5.1`, Aer `0.17.2`, NumPy `2.5.1`, pandas `3.0.5`, SciPy `1.18.0`, OR-Tools `9.15.6755`.
- **Una campaña.** Los resultados son de la campaña corregida; no hay repetición independiente del experimento completo.
- **Sin QPU.** Cualquier afirmación sobre comportamiento en hardware real queda fuera de alcance.

---

## 16. Reproducibilidad

### 16.1 Comandos

Desde `experiment/`:

```
~/.venvs/aurora-q/bin/python scripts/run_risk_compiler.py
~/.venvs/aurora-q/bin/python scripts/run_experiment.py
~/.venvs/aurora-q/bin/python scripts/verify_exact.py
~/.venvs/aurora-q/bin/python scripts/qaoa_ansatz_probe.py
~/.venvs/aurora-q/bin/python tests/test_control_order.py
```

Para regenerar la sensibilidad:

```
~/.venvs/aurora-q/bin/python scripts/run_sensitivity.py
~/.venvs/aurora-q/bin/python scripts/render_results_section75.py --apply ../../RESULTS.md
~/.venvs/aurora-q/bin/python scripts/verify_results_section75.py
~/.venvs/aurora-q/bin/python scripts/render_resultados_section13.py
```

`run_experiment.py` escribe `results/experiment_results.json` después de cada instancia; el fichero final contiene las seis. `verify_exact.py` comprueba la referencia exacta y la penalización. `qaoa_ansatz_probe.py` escribe `results/qaoa_probe.json`. `tests/test_control_order.py` comprueba el orden congelado y la alineación de `ρ`; se ejecutó y terminó con `control-order checks passed`.

### 16.2 Artefactos y hashes

| Artefacto | SHA-256 | Bytes |
|---|---:|---:|
| `AURORA-Q.tex` | d5f866e80d315ed7ffb4d6caa85a92d4a02f0ca59eb765ed6e99a76f3c7f351a | 121,231 |
| `experiment/results/experiment_results.json` | 8f25f3a62979ba207c2196a13550f35a385c27e6a8e3a2663089b6eb30b96d92 | 313,096 |
| `experiment/results/sensitivity_results.json` | 4749743d737850f4b12ae65d1e0a0a6a6b198be3d429a776d766af7b6a5eb950 | 367,572 |
| `experiment/results/qaoa_probe.json` | c482004ca2947cfa68b36f672555071451ffc622654d972448e17506c2f79717 | 3,335 |
| `experiment/results/run_2026-10-26.log` | 38984e6ce41ba5791e3d816a92ccbbbd5f1f98bea8db15c8fd38d52731a119a9 | 3,266 |
| `experiment/results/sensitivity_2026-10-26.log` | 2fe5bb1e8aeb7d0baaa9323b4303e7f9184721157240131e735eda626c394d3d | 6,002 |
| `experiment/data/processed/risk_scenarios_tau99_neutral.csv` | 6e56c2c74573a10a85c2b636223f4622c7a8471c87385d5219f7e12ae6e824d9 | 2,023 |
| `experiment/data/processed/kri_device_details_tau99.csv` | c48c04d748299e9caf5373e0facc8fa7c4a862f8c65cdddb567d2a842d6f6e70 | 16,644 |

`AURORA-Q.tex` conserva el hash `d5f866e80d315ed7ffb4d6caa85a92d4a02f0ca59eb765ed6e99a76f3c7f351a`; no se ha modificado.

### 16.3 Semillas y parámetros

- SA: `261813–261842` (30 semillas), `T₀ = 1`, `T_min = 1e-3`, `200` niveles, `10n` propuestas por nivel.
- QAOA: `260813–260822` (10 semillas), `p = 1`, `1,024` disparos, COBYLA con máximo `100` iteraciones.
- Instancias: prefijos de `C2, C16, C1, C4, C9, C13, C3, C7, C5, C10, C8, C14, C6, C12, C15, C11` con `K = 2, 3, 4, 5, 5, 6`.
- Objetivo: pesos `(0.60, 0.25, 0.15)`, penalización `P = 2`, `Q₀` a 6 decimales.

### 16.4 Dónde mirar cada cosa

| Valores por ejecución de SA y QAOA | `experiment/results/experiment_results.json` |
| Valores por ejecución de sensibilidad | `experiment/results/sensitivity_results.json` |
| Escenarios primaria (τ = 0.99) | `experiment/data/processed/risk_scenarios_tau99_neutral.csv` |
| Escenarios sensibilidad (τ = 0.95 / 0.995 / rol) | `experiment/data/processed/risk_scenarios_tau95_neutral.csv`, `experiment/data/processed/risk_scenarios_tau995_neutral.csv`, `experiment/data/processed/risk_scenarios_tau99_role.csv` |
| KRI detalle | `experiment/data/processed/kri_device_details_tau99.csv`, `experiment/data/processed/kri_device_details_tau95.csv`, `experiment/data/processed/kri_device_details_tau995.csv` |
| Traza primaria / sensibilidad | `experiment/results/run_2026-10-26.log`, `experiment/results/sensitivity_2026-10-26.log` |
| Evidencia del probe | `experiment/results/qaoa_probe.json` |
| Definiciones de `b`, `d`, `Q₀` | `experiment/src/optimization/qubo_builder.py` |
| Orden congelado y matriz `A` | `experiment/src/optimization/mapping.py` |
| Catálogo de controles | `experiment/src/optimization/controls.py` |

---

## Apéndice A. Catálogo de controles

| ID | Control | s_j | c_j | b_j | Esc. con A > 0 | % de Σb |
|---|---:|---:|---:|---:|---:|---:|
| C2 | Firewall and ACL filtering | 3 | 0.7500 | 0.168186 | 21 | 16.82% |
| C16 | Security logging and continuous monitoring | 3 | 0.7500 | 0.168186 | 21 | 16.82% |
| C1 | Network segmentation and isolation | 4 | 1.0000 | 0.168186 | 21 | 16.82% |
| C4 | Network intrusion detection/prevention | 4 | 1.0000 | 0.168186 | 21 | 16.82% |
| C9 | Secure remote administration and disabling insecure services | 2 | 0.5000 | 0.065717 | 9 | 6.57% |
| C13 | MQTT broker hardening and topic-level access control | 2 | 0.5000 | 0.007522 | 4 | 0.75% |
| C3 | Rate limiting and traffic shaping | 2 | 0.5000 | 0.095166 | 9 | 9.52% |
| C7 | Strong device and service authentication | 3 | 0.7500 | 0.022617 | 6 | 2.26% |
| C5 | Anti-spoofing protection | 2 | 0.5000 | 0.051763 | 8 | 5.18% |
| C10 | Vulnerability and patch management | 3 | 0.7500 | 0.020321 | 4 | 2.03% |
| C8 | Brute-force protection and account lockout | 1 | 0.2500 | 0.004418 | 1 | 0.44% |
| C14 | Web-service hardening and input validation | 2 | 0.5000 | 0.006477 | 1 | 0.65% |
| C6 | Encrypted network communications | 3 | 0.7500 | 0.011722 | 4 | 1.17% |
| C12 | Malware protection / application allowlisting | 3 | 0.7500 | 0.013844 | 3 | 1.38% |
| C15 | Device quarantine and containment | 3 | 0.7500 | 0.013844 | 3 | 1.38% |
| C11 | Secure software and firmware update | 4 | 1.0000 | 0.013844 | 3 | 1.38% |

---

## Apéndice B. Matriz de aplicabilidad cruda

Las columnas siguen el orden congelado de inclusión, no el orden numérico `C1, …, C16`; las filas son los 21 escenarios. El valor `0.2` de `C13` en `R1`, `R2`, `R6` y `R17` representa aplicabilidad parcial: el broker MQTT solo cubre una fracción documentada del espacio de esos escenarios de infraestructura. El resto de entradas son binarias (`1` aplicable, `0` no aplicable).

| Escenario | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 | C8 | C14 | C6 | C12 | C15 | C11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 · Brute force / core | 1 | 1 | 1 | 1 | 1 | 0.2 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| R2 · DDoS / core | 1 | 1 | 1 | 1 | 0 | 0.2 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R3 · DDoS / sensores | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R4 · DDoS / cámaras | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R5 · DDoS / enchufes | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R6 · DoS / core | 1 | 1 | 1 | 1 | 0 | 0.2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R7 · DoS / sensores | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R8 · DoS / cámaras | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R9 · DoS / enchufes | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R10 · Malware / core | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| R11 · Malware / sensores | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| R12 · Malware / cámaras | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 1 |
| R13 · MITM / core | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| R14 · MITM / sensores | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| R15 · MITM / cámaras | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| R16 · MITM / enchufes | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| R17 · Reconnaissance / core | 1 | 1 | 1 | 1 | 1 | 0.2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R18 · Reconnaissance / sensores | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R19 · Reconnaissance / cámaras | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R20 · Reconnaissance / enchufes | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| R21 · Web / core | 1 | 1 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 0 |

---

## Apéndice C. Las 180 ejecuciones de SA

**`n = 6`, `K = 2`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261814 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261815 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261816 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261817 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261818 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261819 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261820 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261821 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261822 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261823 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261824 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261825 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261826 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261827 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261828 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261829 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261830 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261831 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261832 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261833 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261834 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261835 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261836 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261837 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261838 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.175708 | 0.625000 |
| 261839 | C16, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261840 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261841 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |
| 261842 | C2, C9 | 0.051094 | 104.220202 | 0.051589 | 0.233904 | 0.625000 |

**`n = 8`, `K = 3`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261814 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261815 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261816 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261817 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261818 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261819 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261820 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261821 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261822 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261823 | C2, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261824 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261825 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261826 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261827 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261828 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261829 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261830 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261831 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261832 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261833 | C2, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261834 | C2, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261835 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261836 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261837 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261838 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261839 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |
| 261840 | C2, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261841 | C16, C3, C7 | -0.009975 | 0.642127 | 0.017898 | 0.285969 | 0.666667 |
| 261842 | C16, C13, C3 | -0.019580 | 0.297528 | 0.008293 | 0.270874 | 0.583333 |

**`n = 10`, `K = 4`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261814 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261815 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261816 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261817 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261818 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261819 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261820 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261821 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261822 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261823 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261824 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261825 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261826 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261827 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261828 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261829 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261830 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261831 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261832 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261833 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261834 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261835 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261836 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261837 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261838 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261839 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261840 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |
| 261841 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.439060 | 0.625000 |
| 261842 | C2, C16, C3, C10 | -0.069105 | 0.157759 | 0.012944 | 0.451860 | 0.687500 |

**`n = 12`, `K = 5`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261814 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261815 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261816 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261817 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261818 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261819 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261820 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261821 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261822 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261823 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261824 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261825 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261826 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261827 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261828 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261829 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261830 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261831 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261832 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261833 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261834 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261835 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261836 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261837 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261838 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261839 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261840 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261841 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261842 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |

**`n = 14`, `K = 5`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261814 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261815 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261816 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261817 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261818 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261819 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261820 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261821 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261822 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261823 | C2, C16, C1, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261824 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261825 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261826 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261827 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261828 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261829 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261830 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261831 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261832 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261833 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261834 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261835 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261836 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261837 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261838 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261839 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |
| 261840 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261841 | C2, C16, C4, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.604143 | 0.650000 |
| 261842 | C2, C16, C4, C3, C14 | -0.138397 | 0.057350 | 0.008420 | 0.606202 | 0.700000 |

**`n = 16`, `K = 6`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | TCI | Carga |
|---|---:|---:|---:|---:|---:|---:|
| 261813 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261814 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261815 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261816 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261817 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261818 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261819 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261820 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261821 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261822 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261823 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261824 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261825 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261826 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261827 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261828 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261829 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261830 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261831 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261832 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261833 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261834 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261835 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261836 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261837 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261838 | C2, C16, C1, C4, C3, C8 | -0.216906 | 0.029256 | 0.006537 | 0.772329 | 0.708333 |
| 261839 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261840 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |
| 261841 | C2, C16, C1, C4, C3, C6 | -0.206666 | 0.075084 | 0.016777 | 0.779633 | 0.791667 |
| 261842 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.774389 | 0.750000 |

---

## Apéndice D. Las 60 ejecuciones de QAOA

**`n = 6`, `K = 2`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.488281 | 0.077148 | 85.846464 | 0.179688 | 0.0322 | 0.0017 | 0.0339 | 28 | 30 |
| 260814 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.228516 | 0.030273 | 85.846464 | 0.020508 | 0.0252 | 0.0010 | 0.0262 | 28 | 30 |
| 260815 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.521484 | 0.087891 | 85.846464 | 0.203125 | 0.0389 | 0.0009 | 0.0398 | 46 | 30 |
| 260816 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.426758 | 0.057617 | 85.846464 | 0.186523 | 0.0349 | 0.0009 | 0.0357 | 37 | 30 |
| 260817 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.217773 | 0.030273 | 104.220202 | 0.022461 | 0.0186 | 0.0008 | 0.0194 | 22 | 30 |
| 260818 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.424805 | 0.059570 | 85.846464 | 0.152344 | 0.0333 | 0.0008 | 0.0341 | 41 | 30 |
| 260819 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.503906 | 0.073242 | 85.846464 | 0.208984 | 0.0237 | 0.0008 | 0.0245 | 29 | 30 |
| 260820 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.497070 | 0.086914 | 37.878788 | 0.048828 | 0.0440 | 0.0007 | 0.0447 | 54 | 30 |
| 260821 | C16, C13 | -0.000495 | 0.000000 | 0.000000 | 0.489258 | 0.057617 | 85.846464 | 0.218750 | 0.0557 | 0.0007 | 0.0564 | 67 | 30 |
| 260822 | C2, C13 | -0.000495 | 0.000000 | 0.000000 | 0.232422 | 0.047852 | 85.846464 | 0.039062 | 0.0293 | 0.0007 | 0.0300 | 36 | 30 |

**`n = 8`, `K = 3`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.454102 | 0.023438 | 0.823521 | 0.015625 | 0.0458 | 0.0013 | 0.0471 | 36 | 42 |
| 260814 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.325195 | 0.011719 | 0.810892 | 0.010742 | 0.1019 | 0.0013 | 0.1031 | 79 | 42 |
| 260815 | C2, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.233398 | 0.005859 | 1.505220 | 0.010742 | 0.0355 | 0.0012 | 0.0367 | 25 | 42 |
| 260816 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.442383 | 0.013672 | 1.812614 | 0.015625 | 0.0431 | 0.0012 | 0.0443 | 30 | 42 |
| 260817 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.210938 | 0.005859 | 1.090589 | 0.009766 | 0.0298 | 0.0012 | 0.0310 | 21 | 42 |
| 260818 | C2, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.249023 | 0.003906 | 2.717756 | 0.014648 | 0.0876 | 0.0012 | 0.0889 | 68 | 42 |
| 260819 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.487305 | 0.018555 | 0.375058 | 0.015625 | 0.0362 | 0.0013 | 0.0375 | 28 | 42 |
| 260820 | C16, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.529297 | 0.013672 | 1.102321 | 0.020508 | 0.0432 | 0.0012 | 0.0443 | 34 | 42 |
| 260821 | C2, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.266602 | 0.011719 | 2.717756 | 0.014648 | 0.0340 | 0.0012 | 0.0353 | 24 | 42 |
| 260822 | C2, C9, C3 | -0.027873 | 0.000000 | 0.000000 | 0.182617 | 0.005859 | 0.375058 | 0.006836 | 0.0295 | 0.0012 | 0.0307 | 23 | 42 |

**`n = 10`, `K = 4`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C2, C16, C13, C3 | -0.074856 | 0.087667 | 0.007193 | 0.200195 | 0.000000 | 0.319577 | 0.004883 | 0.1197 | 0.0026 | 0.1224 | 51 | 54 |
| 260814 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.207031 | 0.001953 | 0.802447 | 0.004883 | 0.0531 | 0.0024 | 0.0555 | 22 | 54 |
| 260815 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.211914 | 0.001953 | 0.090056 | 0.003906 | 0.0640 | 0.0024 | 0.0664 | 27 | 54 |
| 260816 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.532227 | 0.002930 | 0.132555 | 0.006836 | 0.0725 | 0.0023 | 0.0748 | 30 | 54 |
| 260817 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.190430 | 0.000977 | 0.288925 | 0.003906 | 0.0528 | 0.0023 | 0.0551 | 22 | 54 |
| 260818 | C16, C9, C3, C5 | -0.074660 | 0.090056 | 0.007389 | 0.178711 | 0.000000 | 0.869688 | 0.004883 | 0.0946 | 0.0023 | 0.0969 | 40 | 54 |
| 260819 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.534180 | 0.001953 | 0.155224 | 0.006836 | 0.0593 | 0.0021 | 0.0614 | 25 | 54 |
| 260820 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.533203 | 0.004883 | 0.466550 | 0.006836 | 0.0625 | 0.0021 | 0.0647 | 25 | 54 |
| 260821 | C2, C16, C9, C5 | -0.078688 | 0.040963 | 0.003361 | 0.218750 | 0.000000 | 0.254104 | 0.003906 | 0.1529 | 0.0022 | 0.1551 | 65 | 54 |
| 260822 | C2, C16, C9, C3 | -0.082049 | 0.000000 | 0.000000 | 0.202148 | 0.000977 | 0.306098 | 0.003906 | 0.0549 | 0.0024 | 0.0573 | 23 | 54 |

**`n = 12`, `K = 5`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C2, C16, C1, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.152344 | 0.000977 | 0.065599 | 0.001953 | 0.1565 | 0.0033 | 0.1598 | 30 | 66 |
| 260814 | C2, C16, C4, C3, C5 | -0.136007 | 0.073629 | 0.010810 | 0.168945 | 0.000000 | 0.116771 | 0.002930 | 0.1122 | 0.0033 | 0.1155 | 24 | 66 |
| 260815 | C2, C16, C9, C3, C8 | -0.140818 | 0.040860 | 0.005999 | 0.146484 | 0.000000 | 0.494282 | 0.002930 | 0.2372 | 0.0035 | 0.2407 | 46 | 66 |
| 260816 | C2, C16, C4, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.516602 | 0.000977 | 0.721136 | 0.004883 | 0.1523 | 0.0034 | 0.1557 | 32 | 66 |
| 260817 | C2, C16, C1, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.182617 | 0.000977 | 0.040860 | 0.002930 | 0.1072 | 0.0032 | 0.1104 | 22 | 66 |
| 260818 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.141602 | 0.000000 | 0.266495 | 0.001953 | 0.1644 | 0.0039 | 0.1683 | 36 | 66 |
| 260819 | C2, C16, C1, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.522461 | 0.000977 | 0.236955 | 0.004883 | 0.1591 | 0.0033 | 0.1624 | 35 | 66 |
| 260820 | C2, C16, C4, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.498047 | 0.002930 | 0.333463 | 0.003906 | 0.1508 | 0.0030 | 0.1538 | 32 | 66 |
| 260821 | C2, C16, C1, C9, C5 | -0.140838 | 0.040724 | 0.005979 | 0.129883 | 0.000000 | 0.215261 | 0.002930 | 0.3356 | 0.0035 | 0.3391 | 71 | 66 |
| 260822 | C2, C16, C4, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.184570 | 0.000977 | 0.364665 | 0.002930 | 0.1053 | 0.0032 | 0.1085 | 23 | 66 |

**`n = 14`, `K = 5`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C2, C16, C9, C3, C5 | -0.141123 | 0.038783 | 0.005694 | 0.398438 | 0.000000 | 0.101473 | 0.001953 | 0.6175 | 0.0059 | 0.6233 | 43 | 78 |
| 260814 | C2, C16, C9, C3, C8 | -0.140818 | 0.040860 | 0.005999 | 0.105469 | 0.000000 | 0.398503 | 0.001953 | 0.3169 | 0.0061 | 0.3230 | 24 | 78 |
| 260815 | C2, C16, C1, C4, C8 | -0.141175 | 0.038429 | 0.005642 | 0.421875 | 0.000000 | 0.346336 | 0.002930 | 0.7536 | 0.0060 | 0.7596 | 55 | 78 |
| 260816 | C2, C16, C1, C5, C8 | -0.138895 | 0.053958 | 0.007922 | 0.419922 | 0.000000 | 0.384240 | 0.002930 | 0.4678 | 0.0058 | 0.4736 | 35 | 78 |
| 260817 | C2, C16, C1, C10, C8 | -0.126552 | 0.138029 | 0.020265 | 0.080078 | 0.000000 | 1.234149 | 0.001953 | 0.4552 | 0.0059 | 0.4611 | 34 | 78 |
| 260818 | C2, C16, C4, C5, C8 | -0.138895 | 0.053958 | 0.007922 | 0.141602 | 0.000000 | 0.089867 | 0.001953 | 0.2959 | 0.0068 | 0.3027 | 21 | 78 |
| 260819 | C2, C16, C4, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.420898 | 0.000977 | 0.286036 | 0.002930 | 0.6882 | 0.0059 | 0.6941 | 51 | 78 |
| 260820 | C2, C16, C4, C9, C3 | -0.146817 | 0.000000 | 0.000000 | 0.433594 | 0.000977 | 0.144990 | 0.002930 | 0.6312 | 0.0058 | 0.6370 | 47 | 78 |
| 260821 | C2, C16, C1, C3, C8 | -0.144420 | 0.016326 | 0.002397 | 0.137695 | 0.000000 | 0.353440 | 0.001953 | 0.3333 | 0.0059 | 0.3392 | 24 | 78 |
| 260822 | C16, C4, C9, C3, C5 | -0.133623 | 0.089867 | 0.013194 | 0.101562 | 0.000000 | 0.294189 | 0.001953 | 0.8868 | 0.0063 | 0.8931 | 65 | 78 |

**`n = 16`, `K = 6`**

| Semilla | Cartera | F₀ | Gap_F | \|ΔF₀\| | P_fact | P_ópt | Gap modal | P_modal | t_opt (s) | t_samp (s) | t total (s) | Evals | Prof. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 260813 | C2, C16, C1, C4, C3, C12 | -0.207099 | 0.073146 | 0.016344 | 0.116211 | 0.000000 | 0.073146 | 0.000977 | 1.0042 | 0.0096 | 1.0138 | 21 | 90 |
| 260814 | C2, C1, C4, C3, C5, C6 | -0.178244 | 0.202284 | 0.045199 | 0.061523 | 0.000000 | 0.579754 | 0.001953 | 1.1455 | 0.0067 | 1.1522 | 24 | 90 |
| 260815 | C2, C16, C1, C3, C8, C14 | -0.190320 | 0.148239 | 0.033123 | 0.258789 | 0.000000 | 0.505104 | 0.001953 | 2.5216 | 0.0065 | 2.5281 | 53 | 90 |
| 260816 | C2, C16, C1, C4, C3, C7 | -0.208233 | 0.068071 | 0.015210 | 0.367188 | 0.000000 | 0.557413 | 0.001953 | 1.6238 | 0.0068 | 1.6306 | 34 | 90 |
| 260817 | C2, C16, C1, C4, C13, C8 | -0.198498 | 0.111639 | 0.024945 | 0.083008 | 0.000000 | 1.123177 | 0.001953 | 1.2230 | 0.0065 | 1.2295 | 24 | 90 |
| 260818 | C2, C16, C1, C9, C3, C15 | -0.195401 | 0.125500 | 0.028042 | 0.130859 | 0.000000 | 0.125500 | 0.000977 | 1.0850 | 0.0071 | 1.0921 | 23 | 90 |
| 260819 | C2, C16, C1, C4, C3, C14 | -0.211849 | 0.051888 | 0.011594 | 0.403320 | 0.000000 | 0.117148 | 0.001953 | 2.0296 | 0.0070 | 2.0365 | 43 | 90 |
| 260820 | C2, C16, C1, C9, C3, C7 | -0.198569 | 0.111321 | 0.024874 | 0.169922 | 0.000000 | 0.769328 | 0.001953 | 1.1782 | 0.0072 | 1.1854 | 25 | 90 |
| 260821 | C16, C1, C4, C9, C3, C6 | -0.192018 | 0.140640 | 0.031425 | 0.127930 | 0.000000 | 0.845142 | 0.001953 | 1.0358 | 0.0066 | 1.0424 | 22 | 90 |
| 260822 | C2, C16, C1, C4, C9, C5 | -0.215072 | 0.037464 | 0.008371 | 0.089844 | 0.000000 | 0.488782 | 0.001953 | 2.9994 | 0.0068 | 3.0062 | 65 | 90 |

---

## Apéndice E. Matrices `Q₀` completas

`n = 6`, `K = 2`: nnz `36/36`, rango `6`, condición `13.1084`, autovalores negativos/positivos `4/2`.

|  | C2 | C16 | C1 | C4 | C9 | C13 |
|---|---:|---:|---:|---:|---:|---:|
| C2 | -0.044662 | 0.125000 | 0.125000 | 0.125000 | 0.048843 | 0.005590 |
| C16 | 0.125000 | -0.044662 | 0.125000 | 0.125000 | 0.048843 | 0.005590 |
| C1 | 0.125000 | 0.125000 | -0.025912 | 0.125000 | 0.048843 | 0.005590 |
| C4 | 0.125000 | 0.125000 | 0.125000 | -0.025912 | 0.048843 | 0.005590 |
| C9 | 0.048843 | 0.048843 | 0.048843 | 0.048843 | -0.001930 | 0.005471 |
| C13 | 0.005590 | 0.005590 | 0.005590 | 0.005590 | 0.005471 | 0.032987 |

`n = 8`, `K = 3`: nnz `64/64`, rango `8`, condición `5.3214`, autovalores negativos/positivos `5/3`.

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | -0.063412 | 0.041667 | 0.041667 | 0.041667 | 0.016281 | 0.001863 | 0.023576 | 0.005603 |
| C16 | 0.041667 | -0.063412 | 0.041667 | 0.041667 | 0.016281 | 0.001863 | 0.023576 | 0.005603 |
| C1 | 0.041667 | 0.041667 | -0.050912 | 0.041667 | 0.016281 | 0.001863 | 0.023576 | 0.005603 |
| C4 | 0.041667 | 0.041667 | 0.041667 | -0.050912 | 0.016281 | 0.001863 | 0.023576 | 0.005603 |
| C9 | 0.016281 | 0.016281 | 0.016281 | 0.016281 | -0.014430 | 0.001824 | 0.001177 | 0.005863 |
| C13 | 0.001863 | 0.001863 | 0.001863 | 0.001863 | 0.001824 | 0.020487 | 0.002283 | 0.001259 |
| C3 | 0.023576 | 0.023576 | 0.023576 | 0.023576 | 0.001177 | 0.002283 | -0.032099 | 0.001624 |
| C7 | 0.005603 | 0.005603 | 0.005603 | 0.005603 | 0.005863 | 0.001259 | 0.001624 | 0.023930 |

`n = 10`, `K = 4`: nnz `92/100`, rango `10`, condición `10.1190`, autovalores negativos/positivos `6/4`.

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | -0.072787 | 0.020833 | 0.020833 | 0.020833 | 0.008140 | 0.000932 | 0.011788 | 0.002802 | 0.006412 | 0.002517 |
| C16 | 0.020833 | -0.072787 | 0.020833 | 0.020833 | 0.008140 | 0.000932 | 0.011788 | 0.002802 | 0.006412 | 0.002517 |
| C1 | 0.020833 | 0.020833 | -0.063412 | 0.020833 | 0.008140 | 0.000932 | 0.011788 | 0.002802 | 0.006412 | 0.002517 |
| C4 | 0.020833 | 0.020833 | 0.020833 | -0.063412 | 0.008140 | 0.000932 | 0.011788 | 0.002802 | 0.006412 | 0.002517 |
| C9 | 0.008140 | 0.008140 | 0.008140 | 0.008140 | -0.020680 | 0.000912 | 0.000588 | 0.002931 | 0.000000 | 0.006442 |
| C13 | 0.000932 | 0.000932 | 0.000932 | 0.000932 | 0.000912 | 0.014237 | 0.001142 | 0.000629 | 0.000715 | 0.000000 |
| C3 | 0.011788 | 0.011788 | 0.011788 | 0.011788 | 0.000588 | 0.001142 | -0.038349 | 0.000812 | 0.007804 | 0.000000 |
| C7 | 0.002802 | 0.002802 | 0.002802 | 0.002802 | 0.002931 | 0.000629 | 0.000812 | 0.014555 | 0.003897 | 0.003701 |
| C5 | 0.006412 | 0.006412 | 0.006412 | 0.006412 | 0.000000 | 0.000715 | 0.007804 | 0.003897 | -0.012308 | 0.000000 |
| C10 | 0.002517 | 0.002517 | 0.002517 | 0.002517 | 0.006442 | 0.000000 | 0.000000 | 0.003701 | 0.000000 | 0.015932 |

`n = 12`, `K = 5`: nnz `124/144`, rango `12`, condición `26.7611`, autovalores negativos/positivos `7/5`.

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 | C8 | C14 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | -0.078412 | 0.012500 | 0.012500 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 |
| C16 | 0.012500 | -0.078412 | 0.012500 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 |
| C1 | 0.012500 | 0.012500 | -0.070912 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 |
| C4 | 0.012500 | 0.012500 | 0.012500 | -0.070912 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 |
| C9 | 0.004884 | 0.004884 | 0.004884 | 0.004884 | -0.024430 | 0.000547 | 0.000353 | 0.001759 | 0.000000 | 0.003865 | 0.000840 | 0.001232 |
| C13 | 0.000559 | 0.000559 | 0.000559 | 0.000559 | 0.000547 | 0.010487 | 0.000685 | 0.000378 | 0.000429 | 0.000000 | 0.000999 | 0.000000 |
| C3 | 0.007073 | 0.007073 | 0.007073 | 0.007073 | 0.000353 | 0.000685 | -0.042099 | 0.000487 | 0.004683 | 0.000000 | 0.000580 | 0.000000 |
| C7 | 0.001681 | 0.001681 | 0.001681 | 0.001681 | 0.001759 | 0.000378 | 0.000487 | 0.008930 | 0.002338 | 0.002221 | 0.002442 | 0.003580 |
| C5 | 0.003847 | 0.003847 | 0.003847 | 0.003847 | 0.000000 | 0.000429 | 0.004683 | 0.002338 | -0.016058 | 0.000000 | 0.000000 | 0.000000 |
| C10 | 0.001510 | 0.001510 | 0.001510 | 0.001510 | 0.003865 | 0.000000 | 0.000000 | 0.002221 | 0.000000 | 0.010307 | 0.000000 | 0.003984 |
| C8 | 0.000328 | 0.000328 | 0.000328 | 0.000328 | 0.000840 | 0.000999 | 0.000580 | 0.002442 | 0.000000 | 0.000000 | 0.004849 | 0.000000 |
| C14 | 0.000481 | 0.000481 | 0.000481 | 0.000481 | 0.001232 | 0.000000 | 0.000000 | 0.003580 | 0.000000 | 0.003984 | 0.000000 | 0.011114 |

`n = 14`, `K = 5`: nnz `150/196`, rango `14`, condición `47.6327`, autovalores negativos/positivos `7/7`.

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 | C8 | C14 | C6 | C12 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | -0.078412 | 0.012500 | 0.012500 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 | 0.000871 | 0.001029 |
| C16 | 0.012500 | -0.078412 | 0.012500 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 | 0.000871 | 0.001029 |
| C1 | 0.012500 | 0.012500 | -0.070912 | 0.012500 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 | 0.000871 | 0.001029 |
| C4 | 0.012500 | 0.012500 | 0.012500 | -0.070912 | 0.004884 | 0.000559 | 0.007073 | 0.001681 | 0.003847 | 0.001510 | 0.000328 | 0.000481 | 0.000871 | 0.001029 |
| C9 | 0.004884 | 0.004884 | 0.004884 | 0.004884 | -0.024430 | 0.000547 | 0.000353 | 0.001759 | 0.000000 | 0.003865 | 0.000840 | 0.001232 | 0.000000 | 0.002633 |
| C13 | 0.000559 | 0.000559 | 0.000559 | 0.000559 | 0.000547 | 0.010487 | 0.000685 | 0.000378 | 0.000429 | 0.000000 | 0.000999 | 0.000000 | 0.000000 | 0.000000 |
| C3 | 0.007073 | 0.007073 | 0.007073 | 0.007073 | 0.000353 | 0.000685 | -0.042099 | 0.000487 | 0.004683 | 0.000000 | 0.000580 | 0.000000 | 0.000000 | 0.000000 |
| C7 | 0.001681 | 0.001681 | 0.001681 | 0.001681 | 0.001759 | 0.000378 | 0.000487 | 0.008930 | 0.002338 | 0.002221 | 0.002442 | 0.003580 | 0.006478 | 0.000000 |
| C5 | 0.003847 | 0.003847 | 0.003847 | 0.003847 | 0.000000 | 0.000429 | 0.004683 | 0.002338 | -0.016058 | 0.000000 | 0.000000 | 0.000000 | 0.002831 | 0.000000 |
| C10 | 0.001510 | 0.001510 | 0.001510 | 0.001510 | 0.003865 | 0.000000 | 0.000000 | 0.002221 | 0.000000 | 0.010307 | 0.000000 | 0.003984 | 0.000000 | 0.008516 |
| C8 | 0.000328 | 0.000328 | 0.000328 | 0.000328 | 0.000840 | 0.000999 | 0.000580 | 0.002442 | 0.000000 | 0.000000 | 0.004849 | 0.000000 | 0.000000 | 0.000000 |
| C14 | 0.000481 | 0.000481 | 0.000481 | 0.000481 | 0.001232 | 0.000000 | 0.000000 | 0.003580 | 0.000000 | 0.003984 | 0.000000 | 0.011114 | 0.000000 | 0.000000 |
| C6 | 0.000871 | 0.000871 | 0.000871 | 0.000871 | 0.000000 | 0.000000 | 0.000000 | 0.006478 | 0.002831 | 0.000000 | 0.000000 | 0.000000 | 0.015467 | 0.000000 |
| C12 | 0.001029 | 0.001029 | 0.001029 | 0.001029 | 0.002633 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.008516 | 0.000000 | 0.000000 | 0.000000 | 0.014194 |

`n = 16`, `K = 6`: nnz `182/256`, rango `16`, condición `79.8702`, autovalores negativos/positivos `7/9`.

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 | C8 | C14 | C6 | C12 | C15 | C11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | -0.082162 | 0.008333 | 0.008333 | 0.008333 | 0.003256 | 0.000373 | 0.004715 | 0.001121 | 0.002565 | 0.001007 | 0.000219 | 0.000321 | 0.000581 | 0.000686 | 0.000686 | 0.000686 |
| C16 | 0.008333 | -0.082162 | 0.008333 | 0.008333 | 0.003256 | 0.000373 | 0.004715 | 0.001121 | 0.002565 | 0.001007 | 0.000219 | 0.000321 | 0.000581 | 0.000686 | 0.000686 | 0.000686 |
| C1 | 0.008333 | 0.008333 | -0.075912 | 0.008333 | 0.003256 | 0.000373 | 0.004715 | 0.001121 | 0.002565 | 0.001007 | 0.000219 | 0.000321 | 0.000581 | 0.000686 | 0.000686 | 0.000686 |
| C4 | 0.008333 | 0.008333 | 0.008333 | -0.075912 | 0.003256 | 0.000373 | 0.004715 | 0.001121 | 0.002565 | 0.001007 | 0.000219 | 0.000321 | 0.000581 | 0.000686 | 0.000686 | 0.000686 |
| C9 | 0.003256 | 0.003256 | 0.003256 | 0.003256 | -0.026930 | 0.000365 | 0.000235 | 0.001173 | 0.000000 | 0.002577 | 0.000560 | 0.000821 | 0.000000 | 0.001755 | 0.001755 | 0.001755 |
| C13 | 0.000373 | 0.000373 | 0.000373 | 0.000373 | 0.000365 | 0.007987 | 0.000457 | 0.000252 | 0.000286 | 0.000000 | 0.000666 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C3 | 0.004715 | 0.004715 | 0.004715 | 0.004715 | 0.000235 | 0.000457 | -0.044599 | 0.000325 | 0.003122 | 0.000000 | 0.000387 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C7 | 0.001121 | 0.001121 | 0.001121 | 0.001121 | 0.001173 | 0.000252 | 0.000325 | 0.005180 | 0.001559 | 0.001480 | 0.001628 | 0.002387 | 0.004319 | 0.000000 | 0.000000 | 0.000000 |
| C5 | 0.002565 | 0.002565 | 0.002565 | 0.002565 | 0.000000 | 0.000286 | 0.003122 | 0.001559 | -0.018558 | 0.000000 | 0.000000 | 0.000000 | 0.001887 | 0.000000 | 0.000000 | 0.000000 |
| C10 | 0.001007 | 0.001007 | 0.001007 | 0.001007 | 0.002577 | 0.000000 | 0.000000 | 0.001480 | 0.000000 | 0.006557 | 0.000000 | 0.002656 | 0.000000 | 0.005677 | 0.005677 | 0.005677 |
| C8 | 0.000219 | 0.000219 | 0.000219 | 0.000219 | 0.000560 | 0.000666 | 0.000387 | 0.001628 | 0.000000 | 0.000000 | 0.003599 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C14 | 0.000321 | 0.000321 | 0.000321 | 0.000321 | 0.000821 | 0.000000 | 0.000000 | 0.002387 | 0.000000 | 0.002656 | 0.000000 | 0.008614 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C6 | 0.000581 | 0.000581 | 0.000581 | 0.000581 | 0.000000 | 0.000000 | 0.000000 | 0.004319 | 0.001887 | 0.000000 | 0.000000 | 0.000000 | 0.011717 | 0.000000 | 0.000000 | 0.000000 |
| C12 | 0.000686 | 0.000686 | 0.000686 | 0.000686 | 0.001755 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.005677 | 0.000000 | 0.000000 | 0.000000 | 0.010444 | 0.008333 | 0.008333 |
| C15 | 0.000686 | 0.000686 | 0.000686 | 0.000686 | 0.001755 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.005677 | 0.000000 | 0.000000 | 0.000000 | 0.008333 | 0.010444 | 0.008333 |
| C11 | 0.000686 | 0.000686 | 0.000686 | 0.000686 | 0.001755 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.005677 | 0.000000 | 0.000000 | 0.000000 | 0.008333 | 0.008333 | 0.016694 |

---

## Apéndice F. Matriz `d_jk` completa

|  | C2 | C16 | C1 | C4 | C9 | C13 | C3 | C7 | C5 | C10 | C8 | C14 | C6 | C12 | C15 | C11 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C2 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.390741 | 0.044724 | 0.565836 | 0.134478 | 0.307771 | 0.120825 | 0.026271 | 0.038513 | 0.069694 | 0.082311 | 0.082311 | 0.082311 |
| C16 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.390741 | 0.044724 | 0.565836 | 0.134478 | 0.307771 | 0.120825 | 0.026271 | 0.038513 | 0.069694 | 0.082311 | 0.082311 | 0.082311 |
| C1 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.390741 | 0.044724 | 0.565836 | 0.134478 | 0.307771 | 0.120825 | 0.026271 | 0.038513 | 0.069694 | 0.082311 | 0.082311 | 0.082311 |
| C4 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 0.390741 | 0.044724 | 0.565836 | 0.134478 | 0.307771 | 0.120825 | 0.026271 | 0.038513 | 0.069694 | 0.082311 | 0.082311 | 0.082311 |
| C9 | 0.390741 | 0.390741 | 0.390741 | 0.390741 | 1.000000 | 0.043768 | 0.028239 | 0.140702 | 0.000000 | 0.309219 | 0.067233 | 0.098565 | 0.000000 | 0.210654 | 0.210654 | 0.210654 |
| C13 | 0.044724 | 0.044724 | 0.044724 | 0.044724 | 0.043768 | 1.000000 | 0.054796 | 0.030205 | 0.034319 | 0.000000 | 0.079922 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C3 | 0.565836 | 0.565836 | 0.565836 | 0.565836 | 0.028239 | 0.054796 | 1.000000 | 0.038975 | 0.374613 | 0.000000 | 0.046428 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C7 | 0.134478 | 0.134478 | 0.134478 | 0.134478 | 0.140702 | 0.030205 | 0.038975 | 1.000000 | 0.187069 | 0.177653 | 0.195353 | 0.286392 | 0.518255 | 0.000000 | 0.000000 | 0.000000 |
| C5 | 0.307771 | 0.307771 | 0.307771 | 0.307771 | 0.000000 | 0.034319 | 0.374613 | 0.187069 | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 0.226446 | 0.000000 | 0.000000 | 0.000000 |
| C10 | 0.120825 | 0.120825 | 0.120825 | 0.120825 | 0.309219 | 0.000000 | 0.000000 | 0.177653 | 0.000000 | 1.000000 | 0.000000 | 0.318754 | 0.000000 | 0.681246 | 0.681246 | 0.681246 |
| C8 | 0.026271 | 0.026271 | 0.026271 | 0.026271 | 0.067233 | 0.079922 | 0.046428 | 0.195353 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C14 | 0.038513 | 0.038513 | 0.038513 | 0.038513 | 0.098565 | 0.000000 | 0.000000 | 0.286392 | 0.000000 | 0.318754 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| C6 | 0.069694 | 0.069694 | 0.069694 | 0.069694 | 0.000000 | 0.000000 | 0.000000 | 0.518255 | 0.226446 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | 0.000000 | 0.000000 |
| C12 | 0.082311 | 0.082311 | 0.082311 | 0.082311 | 0.210654 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.681246 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 |
| C15 | 0.082311 | 0.082311 | 0.082311 | 0.082311 | 0.210654 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.681246 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 |
| C11 | 0.082311 | 0.082311 | 0.082311 | 0.082311 | 0.210654 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 0.681246 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 1.000000 | 1.000000 |

---

## Apéndice G. Comprobaciones de validez

**G.1 Referencia exacta y penalización**

| n | F₀ exhaustivo | F₀ CP-SAT | \|diff\| | Mismo x | Mín. penalizado | Esperado | \|diff\| | Mejor infactible | Margen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 6 | -0.000495 | -0.000495 | 2.39e-18 | sí | -8.000495 | -8.000495 | 1.78e-15 | -6.044662 | 1.955833 |
| 8 | -0.027873 | -0.027873 | 3.47e-18 | sí | -18.027873 | -18.027873 | 0 | -16.048359 | 1.979514 |
| 10 | -0.082049 | -0.082049 | 1.39e-17 | sí | -32.082049 | -32.082049 | 7.11e-15 | -30.095105 | 1.986944 |
| 12 | -0.146817 | -0.146817 | 0 | sí | -50.146817 | -50.146817 | 0 | -48.152397 | 1.994420 |
| 14 | -0.146817 | -0.146817 | 0 | sí | -50.146817 | -50.146817 | 0 | -48.152397 | 1.994420 |
| 16 | -0.223443 | -0.223443 | 2.78e-17 | sí | -72.223443 | -72.223443 | 1.42e-14 | -70.223031 | 2.000412 |

**G.2 Cuantización de `F₀`**

| n | F₀(Q₀) | F₀ precisión completa | \|diff\| |
|---|---:|---:|---:|
| 6 | -0.000495 | -0.000494 | 1.01e-06 |
| 8 | -0.027873 | -0.027874 | 7.19e-07 |
| 10 | -0.082049 | -0.082045 | 3.54e-06 |
| 12 | -0.146817 | -0.146816 | 9.55e-07 |
| 14 | -0.146817 | -0.146816 | 9.55e-07 |
| 16 | -0.223443 | -0.223435 | 8.36e-06 |

**G.3 Probe de QAOA y regresión**

| Comprobación | Resultado |
|---|---|
| Mapeo QUBO→Ising (n = 8) | error máx. 1.42e-14 |
| Expectativa vs fuerza bruta | \|diff\| 2.22e-15 |
| Penalización (n = 8) | mínimo penalizado factible |
| Aer (n = 8) | 172 cadenas únicas, 0.00498 s |
| Coste por evaluación | 1.269 ms → 54.070 ms |
| Regresión de orden congelado | `control-order checks passed` |

La diferencia máxima de objetivo entre la enumeración exhaustiva y CP-SAT es `2.78e-17`; el margen mínimo del mejor infactible frente al mejor factible es `1.956`. Todos los mínimos penalizados son factibles y coinciden con `F₀* − 2K²` dentro de `1.8e-15`. La diferencia máxima entre `F₀(Q₀)` y `F₀` en precisión completa es `8.36e-6` y no cambia ninguna cartera óptima.

---

## Apéndice H. Las 51 ejecuciones de sensibilidad

Las `51` ejecuciones nuevas de la campaña: `42` de modelado (`7` variantes × `2` tamaños × `3` semillas) y `9` de profundidad (`3` tamaños × `3` semillas con `p = 2`). Las filas `p = 1` de la §13.5 no se repiten aquí: son las tres primeras semillas de la campaña primaria y ya aparecen en el apéndice D.

| Bloque | Variante / n | Semilla | K | `Gap_F` | `TCI` | Evals. | Prof. | `t_opt` (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| modelado | τ = 0.95, n = 12 | 260813 | 5 | 0.035157 | 0.618236 | 27 | 66 | 0.164 |
| modelado | τ = 0.95, n = 12 | 260814 | 5 | 0.071246 | 0.643517 | 24 | 66 | 0.113 |
| modelado | τ = 0.95, n = 12 | 260815 | 5 | 0.015313 | 0.596055 | 22 | 66 | 0.104 |
| modelado | τ = 0.95, n = 16 | 260813 | 6 | 0.073672 | 0.771837 | 23 | 90 | 1.082 |
| modelado | τ = 0.95, n = 16 | 260814 | 6 | 0.098293 | 0.664248 | 22 | 90 | 1.036 |
| modelado | τ = 0.95, n = 16 | 260815 | 6 | 0.112035 | 0.648410 | 22 | 90 | 1.032 |
| modelado | τ = 0.995, n = 12 | 260813 | 5 | 0.000000 | 0.666246 | 27 | 66 | 0.128 |
| modelado | τ = 0.995, n = 12 | 260814 | 5 | 0.073004 | 0.652987 | 24 | 66 | 0.113 |
| modelado | τ = 0.995, n = 12 | 260815 | 5 | 0.050942 | 0.666246 | 39 | 66 | 0.187 |
| modelado | τ = 0.995, n = 16 | 260813 | 6 | 0.072789 | 0.783047 | 23 | 90 | 1.101 |
| modelado | τ = 0.995, n = 16 | 260814 | 6 | 0.099330 | 0.672683 | 23 | 90 | 1.081 |
| modelado | τ = 0.995, n = 16 | 260815 | 6 | 0.114110 | 0.657384 | 21 | 90 | 0.989 |
| modelado | Rol, n = 12 | 260813 | 5 | 0.000000 | 0.659012 | 28 | 66 | 0.131 |
| modelado | Rol, n = 12 | 260814 | 5 | 0.080253 | 0.638766 | 24 | 66 | 0.114 |
| modelado | Rol, n = 12 | 260815 | 5 | 0.017961 | 0.595485 | 21 | 66 | 0.098 |
| modelado | Rol, n = 16 | 260813 | 6 | 0.075618 | 0.770716 | 22 | 90 | 1.031 |
| modelado | Rol, n = 16 | 260814 | 6 | 0.094388 | 0.667219 | 23 | 90 | 1.087 |
| modelado | Rol, n = 16 | 260815 | 6 | 0.359667 | 0.470487 | 28 | 90 | 1.321 |
| modelado | SENS1, n = 12 | 260813 | 5 | 0.000000 | 0.767911 | 26 | 66 | 0.125 |
| modelado | SENS1, n = 12 | 260814 | 5 | 0.000000 | 0.767911 | 30 | 66 | 0.144 |
| modelado | SENS1, n = 12 | 260815 | 5 | 0.084343 | 0.665442 | 55 | 66 | 0.271 |
| modelado | SENS1, n = 16 | 260813 | 6 | 0.067424 | 0.781755 | 21 | 90 | 0.986 |
| modelado | SENS1, n = 16 | 260814 | 6 | 0.167213 | 0.671920 | 25 | 90 | 1.172 |
| modelado | SENS1, n = 16 | 260815 | 6 | 0.184756 | 0.655906 | 25 | 90 | 1.199 |
| modelado | SENS2, n = 12 | 260813 | 5 | 0.000000 | 0.501674 | 72 | 66 | 0.356 |
| modelado | SENS2, n = 12 | 260814 | 5 | 0.535076 | 0.461375 | 23 | 66 | 0.110 |
| modelado | SENS2, n = 12 | 260815 | 5 | 0.322459 | 0.504778 | 27 | 66 | 0.133 |
| modelado | SENS2, n = 16 | 260813 | 6 | 0.351499 | 0.657965 | 24 | 90 | 1.138 |
| modelado | SENS2, n = 16 | 260814 | 6 | 0.306460 | 0.508152 | 24 | 90 | 1.130 |
| modelado | SENS2, n = 16 | 260815 | 6 | 0.096984 | 0.655906 | 21 | 90 | 0.996 |
| modelado | `K_low`, n = 12 | 260813 | 3 | 0.000000 | 0.267770 | 38 | 66 | 0.190 |
| modelado | `K_low`, n = 12 | 260814 | 3 | 0.020555 | 0.224368 | 37 | 66 | 0.185 |
| modelado | `K_low`, n = 12 | 260815 | 3 | 0.020555 | 0.224368 | 27 | 66 | 0.140 |
| modelado | `K_low`, n = 16 | 260813 | 4 | 0.030893 | 0.392554 | 37 | 90 | 1.732 |
| modelado | `K_low`, n = 16 | 260814 | 4 | 0.222860 | 0.439060 | 22 | 90 | 1.038 |
| modelado | `K_low`, n = 16 | 260815 | 4 | 0.046820 | 0.406508 | 23 | 90 | 1.078 |
| modelado | `K_high`, n = 12 | 260813 | 6 | 0.000000 | 0.833628 | 30 | 66 | 0.143 |
| modelado | `K_high`, n = 12 | 260814 | 6 | 0.037464 | 0.790226 | 50 | 66 | 0.265 |
| modelado | `K_high`, n = 12 | 260815 | 6 | 0.000000 | 0.833628 | 35 | 66 | 0.179 |
| modelado | `K_high`, n = 16 | 260813 | 8 | 0.065888 | 0.865671 | 25 | 90 | 1.178 |
| modelado | `K_high`, n = 16 | 260814 | 8 | 0.078395 | 0.854994 | 22 | 90 | 1.036 |
| modelado | `K_high`, n = 16 | 260815 | 8 | 0.066779 | 0.830570 | 49 | 90 | 2.271 |
| profundidad | p = 2, n = 8 | 260813 | 3 | 0.000000 | 0.329069 | 100 | 68 | 0.239 |
| profundidad | p = 2, n = 8 | 260814 | 3 | 0.000000 | 0.329069 | 51 | 68 | 0.119 |
| profundidad | p = 2, n = 8 | 260815 | 3 | 0.000000 | 0.329069 | 100 | 68 | 0.231 |
| profundidad | p = 2, n = 12 | 260813 | 5 | 0.038783 | 0.549019 | 68 | 104 | 0.668 |
| profundidad | p = 2, n = 12 | 260814 | 5 | 0.000000 | 0.665442 | 100 | 104 | 0.961 |
| profundidad | p = 2, n = 12 | 260815 | 5 | 0.000000 | 0.665442 | 53 | 104 | 0.493 |
| profundidad | p = 2, n = 16 | 260813 | 6 | 0.141795 | 0.659010 | 100 | 140 | 9.014 |
| profundidad | p = 2, n = 16 | 260814 | 6 | 0.112669 | 0.677164 | 100 | 140 | 8.947 |
| profundidad | p = 2, n = 16 | 260815 | 6 | 0.117148 | 0.758784 | 61 | 140 | 5.481 |

En todas las filas, `Gap_F` se mide contra el óptimo exacto de la variante correspondiente. `TCI` es el de la cartera devuelta por esa ejecución, no el del óptimo. `Evals.` es el número de evaluaciones de COBYLA y `Prof.` la profundidad del circuito. Los tiempos son de simulación ideal con Statevector y no se trasladan a hardware.
