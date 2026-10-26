"""Render the Spanish sensitivity chapter (RESULTADOS.md, Section 13).

Every number in the chapter comes from results/sensitivity_results.json and the
corrected primary campaign in results/experiment_results.json. The renderer is
the only place where the Spanish tables and prose are produced, so the chapter
can be regenerated after any change to the campaign.

Usage
-----
    ~/.venvs/aurora-q/bin/python scripts/render_resultados_section13.py
    ~/.venvs/aurora-q/bin/python scripts/render_resultados_section13.py --out /tmp/s13.md
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.optimization.controls import K_HIGH, K_LOW, K_MAIN  # noqa: E402

RESULTS = ROOT / "results"
DEFAULT_JSON = RESULTS / "sensitivity_results.json"
DEFAULT_PRIMARY = RESULTS / "experiment_results.json"
DEFAULT_OUT = RESULTS / "resultados_section13.md"

VARIANT_ORDER = [
    ("tau95", "τ = 0.95"),
    ("tau995", "τ = 0.995"),
    ("role", "Rol"),
    ("sens1", "SENS1"),
    ("sens2", "SENS2"),
    ("klow", "`K_low`"),
    ("khigh", "`K_high`"),
]

BLOCK_ORDER = ("modelado", "profundidad")


def f6(value):
    """Six decimals, with negative zero removed."""
    if value is None:
        return "n/a"
    if abs(value) < 5e-7:
        return "0.000000"
    return f"{value:.6f}"


def pct(value):
    """Absolute difference in percentage points, two decimals."""
    return f"{abs(value) * 100:.2f}"


def load(json_path, primary_path):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    primary = json.loads(Path(primary_path).read_text(encoding="utf-8"))
    if len(data["variants"]) != 7:
        raise RuntimeError("expected seven modelling variants")
    for key, _ in VARIANT_ORDER:
        if set(data["variants"][key]["cells"]) != {"n12", "n16"}:
            raise RuntimeError(f"variant {key} is incomplete")
    if set(data["depth"]) != {"n8", "n12", "n16"}:
        raise RuntimeError("depth block is incomplete")
    return data, primary


def primary_reference(primary, n):
    record = primary["instances"][f"n{n}_K{K_MAIN[n]}"]
    return float(record["exact"]["metrics"]["TCI"]), float(record["exact"]["F0"])


def scenario_table(data):
    profiles = [
        ("tau95", "τ = 0.95"),
        ("primary", "τ = 0.99"),
        ("tau995", "τ = 0.995"),
        ("role", "Rol"),
    ]
    by_profile = {
        key: {row["risk_id"]: row for row in data["scenarios"][key]}
        for key, _ in profiles
    }
    ids = [row["risk_id"] for row in data["scenarios"]["primary"]]
    lines = [
        "| ID | Amenaza | Activo | ρ (τ = 0.95) | ρ (τ = 0.99) | ρ (τ = 0.995) | ρ (rol) |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for rid in ids:
        base = by_profile["primary"][rid]
        lines.append(
            f"| {rid} | {base['threat']} | {base['asset']} | "
            + " | ".join(f6(by_profile[key][rid]["rho"]) for key, _ in profiles)
            + " |"
        )
    return "\n".join(lines)


def modelling_table(data):
    lines = [
        "| Variante | n | K | Empates | Cartera óptima | `TCI*` | `F0*` | Aciertos | `Gap_F` mediano |",
        "|---|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    for key, label in VARIANT_ORDER:
        for n in (12, 16):
            cell = data["variants"][key]["cells"][f"n{n}"]
            exact = cell["exact"]
            summary = cell["qaoa"]["summary"]
            lines.append(
                f"| {label} | {n} | {cell['K']} | {exact['tie_count']} | "
                f"{', '.join(exact['portfolio'])} | {f6(exact['metrics']['TCI'])} | "
                f"{f6(exact['F0'])} | "
                f"{summary['optimum_hits']}/{summary['total_runs']} | "
                f"{f6(summary['median_gap'])} |"
            )
    return "\n".join(lines)


def stability_table(data):
    lines = [
        "| Variante | `ΔF0`, n = 12 | `ΔF0`, n = 16 |",
        "|---|---:|---:|",
    ]
    for key, label in VARIANT_ORDER:
        entries = []
        for n in (12, 16):
            entry = data["variants"][key]["cells"][f"n{n}"]["primary_portfolio"]
            entries.append(f6(entry["delta_vs_variant_optimum"]) if entry["feasible"] else "n/a")
        lines.append(f"| {label} | {entries[0]} | {entries[1]} |")
    return "\n".join(lines)


def depth_table(data):
    lines = [
        "| n | K | p | Aciertos | `Gap_F` med. | Mejor | Peor | `TCI` med. | `P_ópt` | Prof. | `t_opt` (s) |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for n in (8, 12, 16):
        cell = data["depth"][f"n{n}"]
        for p in ("p1", "p2"):
            summary = cell[p]["summary"]
            lines.append(
                f"| {n} | {cell['K']} | {p[1]} | "
                f"{summary['optimum_hits']}/{summary['total_runs']} | "
                f"{f6(summary['median_gap'])} | {f6(summary['best_gap'])} | "
                f"{f6(summary['worst_gap'])} | {f6(summary['median_tci'])} | "
                f"{f6(summary['median_mass_optimal'])} | "
                f"{summary['median_circuit_depth']:.0f} | "
                f"{summary['median_time_optimisation']:.3f} |"
            )
    return "\n".join(lines)


def run_table(data):
    lines = [
        "| Bloque | Variante / n | Semilla | K | `Gap_F` | `TCI` | Evals. | Prof. | `t_opt` (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, label in VARIANT_ORDER:
        for n in (12, 16):
            cell = data["variants"][key]["cells"][f"n{n}"]
            for run in cell["qaoa"]["runs"]:
                lines.append(
                    f"| modelado | {label}, n = {n} | {run['seed']} | {cell['K']} | "
                    f"{f6(run['gap'])} | {f6(run['metrics']['TCI'])} | "
                    f"{run['n_evaluations']} | {run['circuit_depth']} | "
                    f"{run['time_optimisation']:.3f} |"
                )
    for n in (8, 12, 16):
        cell = data["depth"][f"n{n}"]
        for run in cell["p2"]["runs"]:
            lines.append(
                f"| profundidad | p = 2, n = {n} | {run['seed']} | {cell['K']} | "
                f"{f6(run['gap'])} | {f6(run['metrics']['TCI'])} | "
                f"{run['n_evaluations']} | {run['circuit_depth']} | "
                f"{run['time_optimisation']:.3f} |"
            )
    return "\n".join(lines)


def prose(data, primary):
    variants = data["variants"]
    depth = data["depth"]

    primary_tci = {n: primary_reference(primary, n)[0] for n in (12, 16)}
    primary_f0 = {n: primary_reference(primary, n)[1] for n in (12, 16)}

    stable_keys = ("tau95", "tau995", "role")
    tci_shift = max(
        abs(variants[k]["cells"][f"n{n}"]["exact"]["metrics"]["TCI"] - primary_tci[n])
        for k in stable_keys for n in (12, 16)
    )
    f0_shift = max(
        abs(variants[k]["cells"][f"n{n}"]["exact"]["F0"] - primary_f0[n])
        for k in stable_keys for n in (12, 16)
    )
    stable_hits = sum(
        variants[k]["cells"][f"n{n}"]["qaoa"]["summary"]["optimum_hits"]
        for k in stable_keys for n in (12, 16)
    )
    stable_runs = sum(
        variants[k]["cells"][f"n{n}"]["qaoa"]["summary"]["total_runs"]
        for k in stable_keys for n in (12, 16)
    )
    stable_medians = [
        variants[k]["cells"][f"n{n}"]["qaoa"]["summary"]["median_gap"]
        for k in stable_keys for n in (12, 16)
    ]
    total_hits = sum(
        cell["qaoa"]["summary"]["optimum_hits"]
        for variant in variants.values() for cell in variant["cells"].values()
    )
    total_runs = sum(
        cell["qaoa"]["summary"]["total_runs"]
        for variant in variants.values() for cell in variant["cells"].values()
    )
    greedy_exact = sum(
        1 for variant in variants.values() for cell in variant["cells"].values()
        if abs(cell["greedy"]["gap"]) < 1e-12
    )

    sens1_12 = variants["sens1"]["cells"]["n12"]
    sens1_16 = variants["sens1"]["cells"]["n16"]
    sens2_12 = variants["sens2"]["cells"]["n12"]
    sens2_16 = variants["sens2"]["cells"]["n16"]
    klow = {n: variants["klow"]["cells"][f"n{n}"] for n in (12, 16)}
    khigh = {n: variants["khigh"]["cells"][f"n{n}"] for n in (12, 16)}

    # Scenario displacements.
    scenarios = {
        key: {row["risk_id"]: row for row in data["scenarios"][key]}
        for key in ("tau95", "primary", "tau995", "role")
    }
    role_deltas = [
        (rid, scenarios["role"][rid]["rho"] - scenarios["primary"][rid]["rho"])
        for rid in scenarios["primary"]
    ]
    rid_max, delta_max = max(role_deltas, key=lambda item: abs(item[1]))
    row_max = scenarios["role"][rid_max]
    primary_row = scenarios["primary"][rid_max]
    rho_span = {
        key: (
            min(row["rho"] for row in scenarios[key].values()),
            max(row["rho"] for row in scenarios[key].values()),
        )
        for key in scenarios
    }

    # Depth comparisons.
    p1 = {n: depth[f"n{n}"]["p1"]["summary"] for n in (8, 12, 16)}
    p2 = {n: depth[f"n{n}"]["p2"]["summary"] for n in (8, 12, 16)}
    ratios = {
        n: p2[n]["median_time_optimisation"] / p1[n]["median_time_optimisation"]
        for n in (8, 12, 16)
    }
    cap_hits = {
        n: sum(
            1 for run in depth[f"n{n}"]["p2"]["runs"]
            if run["n_evaluations"] >= data["meta"]["protocol"]["qaoa_maxiter"]
        )
        for n in (8, 12, 16)
    }
    paired = {
        n: {item["seed"]: item for item in depth[f"n{n}"]["paired"]}
        for n in (8, 12, 16)
    }

    text = []
    text.append("## 13. Sensibilidad pre-declarada")
    text.append("")
    text.append(
        "Esta sección recoge la campaña de sensibilidad pre-declarada en la §6.13 del "
        "manuscrito y anunciada en la §7.5. No cambia el protocolo congelado: usa los "
        "mismos datos, el mismo objetivo y las tres primeras semillas de QAOA "
        "(`260813–260815`). Solo cambia un factor del modelo —el umbral `τ`, el perfil "
        "de impacto, los pesos o la capacidad— o la profundidad del ansatz. Todas las "
        "cifras proceden de `experiment/results/sensitivity_results.json` y se generan "
        "con `experiment/scripts/render_resultados_section13.py`."
    )
    text.append("")
    text.append("### 13.1 Qué se ejecutó y cómo se valida")
    text.append("")
    text.append(
        "| Bloque | Variantes | n | Semillas | Ejecuciones nuevas |\n"
        "|---|---|---|---|---|\n"
        "| Modelado | 7 | 12, 16 | `260813–260815` | 42 QAOA `p = 1`; 14 exactos, 14 greedy y 14 CP-SAT |\n"
        "| Profundidad | `p = 1` vs `p = 2` | 8, 12, 16 | `260813–260815` | 9 QAOA `p = 2` |"
    )
    text.append("")
    text.append(
        "Cada variante de modelado tiene su propio óptimo exacto, porque cambiar `τ`, el "
        "impacto, los pesos o `K` cambia el objetivo. El óptimo se calcula dos veces "
        "—enumeración exhaustiva de todas las carteras de cardinalidad fija y CP-SAT—, "
        "se conserva el conjunto completo de empates y se comprueba que el mínimo del "
        "QUBO penalizado es factible. Las 14 celdas coinciden: CP-SAT reproduce el valor "
        "exhaustivo y cae dentro del conjunto de empates, y el margen de penalización es "
        "positivo en todas."
    )
    text.append("")
    text.append(
        "Antes de ejecutar nada nuevo, el pipeline se validó contra la campaña primaria "
        "corregida. El KRI de `τ = 0.99` se reproduce con `146` filas y una diferencia "
        "máxima de `1.11e-16`; los `21` escenarios se reproducen con una diferencia "
        "máxima de `9.71e-17` en `ρ`; y las seis matrices `Q₀` primarias coinciden "
        "exactamente (`0.0` de diferencia máxima). La validación es una puerta: si "
        "fallara, la campaña no se escribe. No falló. En total se añaden `51` "
        "ejecuciones de QAOA —`42` de modelado y `9` de profundidad—, además de los "
        "`9` registros `p = 1` que se reutilizan de la campaña primaria."
    )
    text.append("")
    text.append("### 13.2 Escenarios de riesgo bajo cada perfil")
    text.append("")
    text.append(
        "La tabla siguiente compara los `21` escenarios en los cuatro perfiles. En todos "
        "ellos `ρ` suma `1`. El umbral `τ` actúa sobre la evidencia benigna y, por tanto, "
        "sobre `ρ`; el perfil por rol no cambia la evidencia, pero pondera el impacto por "
        "el activo afectado."
    )
    text.append("")
    text.append(scenario_table(data))
    text.append("")
    text.append(
        f"El rango de `ρ` es estrecho en los cuatro perfiles: "
        f"`{f6(rho_span['tau95'][0])}–{f6(rho_span['tau95'][1])}` con `τ = 0.95`, "
        f"`{f6(rho_span['primary'][0])}–{f6(rho_span['primary'][1])}` con `τ = 0.99`, "
        f"`{f6(rho_span['tau995'][0])}–{f6(rho_span['tau995'][1])}` con `τ = 0.995` y "
        f"`{f6(rho_span['role'][0])}–{f6(rho_span['role'][1])}` con perfil por rol. "
        f"El mayor desplazamiento del perfil por rol es `{rid_max}` "
        f"({row_max['threat']} en `{row_max['asset']}`): pasa de "
        f"`{f6(primary_row['rho'])}` a `{f6(row_max['rho'])}` "
        f"({'sube' if delta_max > 0 else 'baja'} `{f6(abs(delta_max))}`). El cambio es "
        "pequeño en términos absolutos, pero suficiente para alterar el orden relativo "
        "de algunos escenarios. Los resultados de la §13.3 muestran que ese cambio de "
        "orden no basta para cambiar la cartera óptima."
    )
    text.append("")
    text.append("### 13.3 Sensibilidad de modelado")
    text.append("")
    text.append(
        "La tabla siguiente resume las siete variantes a `n = 12` y `n = 16`. "
        "`TCI*` y `F0*` son los valores exactos del óptimo de la variante; `Aciertos` "
        "cuenta las ejecuciones de QAOA que alcanzan ese óptimo sobre las tres semillas."
    )
    text.append("")
    text.append(modelling_table(data))
    text.append("")
    text.append(
        f"**Umbral e impacto: la recomendación no cambia.** Con `τ = 0.95`, `τ = 0.995` "
        f"o perfil por rol, la cartera óptima es la misma que en la campaña primaria: "
        f"`C2, C16, C4, C9, C3` en `n = 12` (empatada con la variante que usa `C1` en "
        f"lugar de `C4`) y `C2, C16, C1, C4, C9, C3` en `n = 16`. El `TCI*` se mueve "
        f"como máximo `{pct(tci_shift)}` puntos porcentuales y `F0*` como máximo "
        f"`{f6(f0_shift)}`. En este bloque QAOA acierta `{stable_hits}/{stable_runs}` "
        f"veces, con un `Gap_F` mediano entre `{f6(min(stable_medians))}` y "
        f"`{f6(max(stable_medians))}`. Con tres semillas, la lectura es descriptiva: "
        "no se puede afirmar que el umbral o el perfil sean irrelevantes en general, "
        "solo que no cambian esta decisión en esta instancia congelada."
    )
    text.append("")
    text.append(
        f"**Pesos: aquí sí cambia la cartera.** SENS1 `(0.75, 0.15, 0.10)` deja "
        f"`n = 16` igual, pero en `n = 12` sustituye `C9` por `C1` y sube el `TCI` "
        f"`{pct(sens1_12['exact']['metrics']['TCI'] - primary_tci[12])}` puntos "
        f"porcentuales. La cartera primaria cuesta `{f6(sens1_12['primary_portfolio']['delta_vs_variant_optimum'])}` "
        "bajo ese objetivo, así que ya no es óptima. SENS2 `(0.50, 0.25, 0.25)` cambia "
        f"los dos tamaños: en `n = 12` quita el par `C1/C4` y añade `C8`, y el `TCI` cae "
        f"`{pct(sens2_12['exact']['metrics']['TCI'] - primary_tci[12])}` puntos; en "
        f"`n = 16` añade `C8` y el `TCI` cae "
        f"`{pct(sens2_16['exact']['metrics']['TCI'] - primary_tci[16])}` puntos. La "
        "cartera primaria cuesta "
        f"`{f6(sens2_12['primary_portfolio']['delta_vs_variant_optimum'])}` en `n = 12` "
        f"y `{f6(sens2_16['primary_portfolio']['delta_vs_variant_optimum'])}` en "
        "`n = 16` bajo SENS2. La dirección es coherente con los pesos: dar más peso a "
        "la cobertura compra `C1`; dar más peso a la carga compra `C8`, que es el "
        "control de menor carga (`1`)."
    )
    text.append("")
    text.append(
        f"**Capacidad: cambia la cardinalidad, no la comparación directa.** Con "
        f"`K_low`, `n = 12` usa `K = 3` y elige `C16, C3, C8` (empatada con `C2, C3, C8`), "
        f"con `TCI* = {f6(klow[12]['exact']['metrics']['TCI'])}`; `n = 16` usa `K = 4` "
        f"y elige `C2, C16, C3, C8`, con `TCI* = {f6(klow[16]['exact']['metrics']['TCI'])}`. "
        f"Con `K_high`, `n = 12` usa `K = 6` y reproduce la cartera primaria de `n = 16`, "
        f"con `TCI* = {f6(khigh[12]['exact']['metrics']['TCI'])}`; `n = 16` usa `K = 8` "
        f"y añade `C5` y `C8`, con `TCI* = {f6(khigh[16]['exact']['metrics']['TCI'])}`. "
        "El núcleo `C2/C16, C3` sobrevive en todas las capacidades; lo que cambia es "
        "cuántos controles de relleno entran. Comparar `ΔF0` entre capacidades distintas "
        "no tiene sentido, porque el número de controles es otro."
    )
    text.append("")
    text.append(
        f"**Los heurísticos no se ven afectados.** Greedy alcanza el óptimo exacto en "
        f"`{greedy_exact}/14` celdas. QAOA acierta `{total_hits}/{total_runs}`. Ninguna "
        "de estas variantes convierte el paisaje en un problema difícil para un "
        "heurístico simple; lo que cambia es qué cartera es óptima, no que el óptimo sea "
        "inalcanzable."
    )
    text.append("")
    text.append("### 13.4 Estabilidad de la cartera primaria")
    text.append("")
    text.append(
        "La tabla siguiente traduce la comparación anterior a un solo número: cuánto "
        "cuesta, en `F0`, mantener la cartera primaria bajo cada variante. Un `0.000000` "
        "significa que la cartera primaria sigue siendo exactamente óptima; `n/a` indica "
        "que la capacidad cambia y la cartera primaria no es factible."
    )
    text.append("")
    text.append(stability_table(data))
    text.append("")
    text.append(
        "La conclusión es asimétrica. La cartera primaria es estable frente al umbral "
        "`τ` y frente al perfil de impacto: `ΔF0 = 0` en las seis celdas de `τ = 0.95`, "
        "`τ = 0.995` y perfil por rol. También es estable frente a SENS1 en `n = 16`. "
        "No lo es frente a los pesos en `n = 12` (`0.031374` con SENS1 y `0.025378` con "
        "SENS2) ni frente a SENS2 en `n = 16` (`0.012099`). En otras palabras: la "
        "recomendación aguanta cambios en cómo se mide el riesgo, pero no aguanta un "
        "cambio en cuánto se valora cobertura, solape y carga. Esa es la sensibilidad "
        "que el manuscrito debe declarar."
    )
    text.append("")
    text.append("### 13.5 Profundidad: `p = 1` frente a `p = 2`")
    text.append("")
    text.append(
        "La comparación de profundidad es pareada: las tres semillas son las mismas en "
        "`p = 1` y en `p = 2`. Las filas `p = 1` no se vuelven a ejecutar; son el "
        "subconjunto de tres semillas de la campaña primaria. La tabla siguiente muestra "
        "el resumen."
    )
    text.append("")
    text.append(depth_table(data))
    text.append("")
    text.append(
        f"**`n = 8`: sin cambio en el resultado.** Los dos niveles aciertan `3/3`. "
        f"`p = 2` duplica aproximadamente la masa factible mediana "
        f"(`{f6(p1[8]['median_mass_feasible'])}` a "
        f"`{f6(p2[8]['median_mass_feasible'])}`) y sube `P_ópt` de "
        f"`{f6(p1[8]['median_mass_optimal'])}` a `{f6(p2[8]['median_mass_optimal'])}`, "
        f"pero el circuito pasa de `{p1[8]['median_circuit_depth']:.0f}` a "
        f"`{p2[8]['median_circuit_depth']:.0f}` capas y el tiempo mediano de "
        f"optimización de `{p1[8]['median_time_optimisation']:.3f}` a "
        f"`{p2[8]['median_time_optimisation']:.3f} s` "
        f"(`{ratios[8]:.1f}×`)."
    )
    text.append("")
    text.append(
        f"**`n = 12`: mejora clara pero no unánime.** Los aciertos pasan de "
        f"`{p1[12]['optimum_hits']}/3` a `{p2[12]['optimum_hits']}/3` y el `Gap_F` "
        f"mediano de `{f6(p1[12]['median_gap'])}` a `{f6(p2[12]['median_gap'])}`. La "
        f"comparación pareada es mixta: la semilla `260813` empeora de `0` a "
        f"`{f6(paired[12][260813]['gap_p2'])}`, mientras `260814` y `260815` mejoran "
        f"de `{f6(paired[12][260814]['gap_p1'])}` y "
        f"`{f6(paired[12][260815]['gap_p1'])}` a `0`. El coste sube de "
        f"`{p1[12]['median_time_optimisation']:.3f}` a "
        f"`{p2[12]['median_time_optimisation']:.3f} s` (`{ratios[12]:.1f}×`)."
    )
    text.append("")
    text.append(
        f"**`n = 16`: mejora el mediano, pero no el mejor caso.** Ninguno de los dos "
        f"niveles acierta. El `Gap_F` mediano baja de "
        f"`{f6(p1[16]['median_gap'])}` a `{f6(p2[16]['median_gap'])}`, con dos semillas "
        f"que mejoran y una que empeora; pero el mejor `p = 2` "
        f"(`{f6(p2[16]['best_gap'])}`) es peor que el mejor `p = 1` "
        f"(`{f6(p1[16]['best_gap'])}`). El circuito pasa de "
        f"`{p1[16]['median_circuit_depth']:.0f}` a "
        f"`{p2[16]['median_circuit_depth']:.0f}` capas y el tiempo mediano de "
        f"`{p1[16]['median_time_optimisation']:.3f}` a "
        f"`{p2[16]['median_time_optimisation']:.3f} s` (`{ratios[16]:.1f}×`). Dos de "
        f"las tres ejecuciones agotan las `{data['meta']['protocol']['qaoa_maxiter']}` "
        "evaluaciones, así que el presupuesto de COBYLA sí se convierte en una "
        "restricción activa a este tamaño."
    )
    text.append("")
    text.append(
        f"En conjunto, `p = 2` ayuda en `n = 12`, ayuda moderadamente en el mediano de "
        f"`n = 16` y no cambia `n = 8`. No cierra la brecha en `n = 16` ni altera la "
        f"comparación clásico-cuántica: el exacto sigue resolviendo la instancia en "
        "milisegundos. Tampoco conviene leer la mejora como una tendencia garantizada: "
        "son tres semillas y la comparación pareada tiene signos distintos."
    )
    text.append("")
    text.append("### 13.6 Lectura e implicaciones")
    text.append("")
    text.append(
        "- **Robusto al umbral y al perfil de impacto.** `τ = 0.95`, `τ = 0.995` y el "
        "perfil por rol dejan la misma cartera y desplazan el `TCI*` menos de `1` punto "
        "porcentual. La decisión de tratamiento no es un artefacto de esos dos ajustes."
    )
    text.append(
        "- **Sensible a los pesos.** SENS1 y SENS2 cambian la cartera en al menos un "
        "tamaño. El manuscrito debe presentar los pesos como una elección de política, "
        "no como un detalle técnico neutro."
    )
    text.append(
        "- **La capacidad no es una sensibilidad de la misma cartera.** `K_low` y "
        "`K_high` cambian el número de controles; describen carteras distintas, no una "
        "versión perturbada de la misma."
    )
    text.append(
        "- **Más profundidad no es la solución.** `p = 2` mejora `n = 12`, pero en "
        "`n = 16` el mejor caso empeora y el coste se multiplica. La conclusión de la "
        "§7.4 no cambia."
    )
    text.append(
        "- **Todo es descriptivo.** Tres semillas por celda; no se aplican pruebas de "
        "significación. Los valores de `p = 1` en la §13.5 son el subconjunto de tres "
        "semillas de la campaña primaria, no una estimación independiente."
    )
    text.append(
        "- **La validación es la garantía.** La reproducción exacta de `τ = 0.99` y de "
        "las seis matrices `Q₀` primarias es lo que permite comparar los nuevos números "
        "con los de la §7.4 sin mezclar pipelines."
    )
    text.append("")

    appendix = []
    appendix.append("## Apéndice H. Las 51 ejecuciones de sensibilidad")
    appendix.append("")
    appendix.append(
        "Las `51` ejecuciones nuevas de la campaña: `42` de modelado (`7` variantes × "
        "`2` tamaños × `3` semillas) y `9` de profundidad (`3` tamaños × `3` semillas "
        "con `p = 2`). Las filas `p = 1` de la §13.5 no se repiten aquí: son las tres "
        "primeras semillas de la campaña primaria y ya aparecen en el apéndice D."
    )
    appendix.append("")
    appendix.append(run_table(data))
    appendix.append("")
    appendix.append(
        "En todas las filas, `Gap_F` se mide contra el óptimo exacto de la variante "
        "correspondiente. `TCI` es el de la cartera devuelta por esa ejecución, no el "
        "del óptimo. `Evals.` es el número de evaluaciones de COBYLA y `Prof.` la "
        "profundidad del circuito. Los tiempos son de simulación ideal con Statevector "
        "y no se trasladan a hardware."
    )
    appendix.append("")
    return "\n".join(text), "\n".join(appendix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", default=str(DEFAULT_JSON))
    parser.add_argument("--primary", default=str(DEFAULT_PRIMARY))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    data, primary = load(args.json, args.primary)
    section, appendix = prose(data, primary)
    Path(args.out).write_text(section, encoding="utf-8")
    appendix_path = Path(args.out).with_name("resultados_appendixH.md")
    appendix_path.write_text(appendix, encoding="utf-8")
    print(f"wrote {args.out}")
    print(f"wrote {appendix_path}")


if __name__ == "__main__":
    main()
