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
