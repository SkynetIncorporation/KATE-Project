"""Comparativo completo de estrategias de K.A.T.E.: fuerza bruta vs. voraz vs. backtracking.

Extiende scripts/graficar_fb_vs_voraz.py: agrega el backtracking con poda (branch & bound)
y su variante sin cota (solo poda por factibilidad, para aislar el efecto de la cota), y
calcula las estadísticas necesarias para el apartado de resultados del reporte final.

Barridos:
  1) Pequeño  (n = min-n .. max-n-fb): las 4 estrategias sobre las MISMAS instancias.
     La fuerza bruta es el oráculo de correctitud (óptimo exacto).
  2) Grande   (--ns-grandes): voraz y backtracking donde la fuerza bruta ya no es viable.
     El backtracking corre con tope de nodos (--limite-nodos); si lo alcanza, se marca
     optimo_garantizado = False y la brecha del voraz es solo una cota inferior.
  3) Memoria  (n pequeño, una semilla): pico de memoria con tracemalloc.

Salidas en --salida (por defecto resultados/):
  comparativo_estrategias.csv      datos crudos del barrido pequeño (una fila por instancia)
  comparativo_escalabilidad.csv    datos crudos del barrido grande
  resumen_por_n.csv                agregados por n (media, mediana, desv., mín, máx...)
  resumen_escalabilidad.csv        agregados por n del barrido grande
  memoria.csv                      pico de memoria por estrategia y n
  estadisticas_globales.json       métricas globales (correctitud, brecha, ajustes de crecimiento...)
  resumen_resultados.md            tablas listas para pegar en el reporte / página web
  comparativo_estrategias.png      figura 1 (6 paneles)
  comparativo_podas_memoria.png    figura 2 (4 paneles)

Uso (desde la raíz del repo):
    python scripts/comparar_estrategias.py
    python scripts/comparar_estrategias.py --max-n-fb 20 --semillas 10
    python scripts/comparar_estrategias.py --ns-grandes 20,30,50 --limite-nodos 20000
"""
import argparse
import csv
import json
import math
import os
import platform
import statistics
import sys
import time
import tracemalloc
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import kate_mcp  # noqa: E402
from benchmark import generar_instancia  # noqa: E402
from kate_mcp import (  # noqa: E402
    horario_backtracking,
    horario_backtracking_sin_cota,
    horario_fuerza_bruta,
    horario_voraz,
)

# clave: (nombre, función, color, marcador)
ESTRATEGIAS = {
    "fb": ("Fuerza bruta", horario_fuerza_bruta, "tab:red", "o"),
    "vz": ("Voraz", horario_voraz, "tab:blue", "s"),
    "bt": ("Backtracking (con cota)", horario_backtracking, "tab:green", "^"),
    "sc": ("Backtracking (solo factibilidad)", horario_backtracking_sin_cota, "tab:purple", "v"),
}
AJUSTE_DESDE_N = 8  # los n muy pequeños están dominados por el overhead fijo de Python
TOPE_REPETIR_S = 0.5  # si una corrida tarda más que esto, no se repite


# ---------------------------------------------------------------------------
# Medición
# ---------------------------------------------------------------------------

def _medir(funcion, clases, plan, repeticiones):
    """Devuelve (resultado, mediana de tiempos). Repite solo las corridas rápidas."""
    t0 = time.perf_counter()
    res = funcion(clases, plan=plan)
    tiempos = [time.perf_counter() - t0]
    if tiempos[0] < TOPE_REPETIR_S:
        for _ in range(repeticiones - 1):
            t0 = time.perf_counter()
            funcion(clases, plan=plan)
            tiempos.append(time.perf_counter() - t0)
    return res, statistics.median(tiempos)


def _brecha(optimo, valor):
    return (optimo - valor) / optimo * 100 if optimo > 0 else 0.0


def barrido_pequeno(min_n, max_n, semillas, plan, repeticiones):
    filas = []
    for n in range(min_n, max_n + 1):
        for semilla in range(semillas):
            clases = generar_instancia(n, semilla)
            r = {}
            t = {}
            for p, (_, funcion, _, _) in ESTRATEGIAS.items():
                r[p], t[p] = _medir(funcion, clases, plan, repeticiones)
            opt = r["fb"]["valor_total"]
            espacio = 2 ** n
            fila = {"n": n, "semilla": semilla, "espacio_2n": espacio}
            for p in ESTRATEGIAS:
                fila[f"t_{p}_s"] = t[p]
                fila[f"valor_{p}"] = r[p]["valor_total"]
                fila[f"creditos_{p}"] = r[p]["creditos_total"]
                fila[f"materias_{p}"] = r[p]["num_materias"]
                fila[f"horas_hueco_{p}"] = r[p]["horas_hueco"]
            fila.update({
                "evals_fb": r["fb"]["evaluaciones"],
                "evals_vz": r["vz"]["evaluaciones"],
                "nodos_bt": r["bt"]["nodos_explorados"],
                "nodos_sc": r["sc"]["nodos_explorados"],
                "podas_fact_bt": r["bt"]["podas_factibilidad"],
                "podas_cota_bt": r["bt"]["podas_cota"],
                "podas_fact_sc": r["sc"]["podas_factibilidad"],
                "optimo_garantizado_bt": r["bt"]["optimo_garantizado"],
                "optimo_garantizado_sc": r["sc"]["optimo_garantizado"],
                "brecha_vz_pct": _brecha(opt, r["vz"]["valor_total"]),
                "brecha_bt_pct": _brecha(opt, r["bt"]["valor_total"]),
                "brecha_sc_pct": _brecha(opt, r["sc"]["valor_total"]),
                "bt_coincide_fb": abs(r["bt"]["valor_total"] - opt) < 1e-6,
                "sc_coincide_fb": abs(r["sc"]["valor_total"] - opt) < 1e-6,
                "vz_es_optimo": abs(r["vz"]["valor_total"] - opt) < 1e-6,
                "frac_nodos_bt_pct": r["bt"]["nodos_explorados"] / espacio * 100,
                "frac_nodos_sc_pct": r["sc"]["nodos_explorados"] / espacio * 100,
                "speedup_bt_vs_fb": t["fb"] / t["bt"],
                "speedup_cota": t["sc"] / t["bt"],
                "reduccion_nodos_cota_pct": (1 - r["bt"]["nodos_explorados"]
                                             / r["sc"]["nodos_explorados"]) * 100,
            })
            filas.append(fila)
            print(f"[pequeño] n={n:>2} s={semilla} fb={t['fb']:.4f}s bt={t['bt']:.4f}s "
                  f"sc={t['sc']:.4f}s vz={t['vz']:.6f}s | nodos bt={fila['nodos_bt']} "
                  f"sc={fila['nodos_sc']} | brecha vz={fila['brecha_vz_pct']:.2f}% "
                  f"bt==fb:{fila['bt_coincide_fb']}")
    return filas


def barrido_grande(ns, semillas, plan, repeticiones, max_n_sc, limite_nodos):
    """Voraz y backtracking donde la fuerza bruta ya no es viable."""
    filas = []
    anterior = kate_mcp.MAX_NODOS_BACKTRACKING
    kate_mcp.MAX_NODOS_BACKTRACKING = limite_nodos
    try:
        for n in ns:
            for semilla in range(semillas):
                clases = generar_instancia(n, semilla)
                vz, t_vz = _medir(horario_voraz, clases, plan, repeticiones)
                bt, t_bt = _medir(horario_backtracking, clases, plan, repeticiones)
                fila = {
                    "n": n, "semilla": semilla,
                    "t_vz_s": t_vz, "t_bt_s": t_bt,
                    "valor_vz": vz["valor_total"], "valor_bt": bt["valor_total"],
                    "nodos_bt": bt["nodos_explorados"],
                    "podas_fact_bt": bt["podas_factibilidad"],
                    "podas_cota_bt": bt["podas_cota"],
                    "optimo_garantizado_bt": bt["optimo_garantizado"],
                    "brecha_vz_vs_bt_pct": _brecha(bt["valor_total"], vz["valor_total"]),
                    "t_sc_s": None, "nodos_sc": None, "optimo_garantizado_sc": None,
                }
                if n <= max_n_sc:
                    sc, t_sc = _medir(horario_backtracking_sin_cota, clases, plan, repeticiones)
                    fila.update({"t_sc_s": t_sc, "nodos_sc": sc["nodos_explorados"],
                                 "optimo_garantizado_sc": sc["optimo_garantizado"]})
                filas.append(fila)
                print(f"[grande]  n={n:>4} s={semilla} bt={t_bt:.3f}s nodos={bt['nodos_explorados']} "
                      f"garantizado={bt['optimo_garantizado']} vz={t_vz:.5f}s "
                      f"brecha vz vs bt={fila['brecha_vz_vs_bt_pct']:.2f}%")
    finally:
        kate_mcp.MAX_NODOS_BACKTRACKING = anterior
    return filas


def barrido_memoria(ns, plan):
    filas = []
    for n in ns:
        clases = generar_instancia(n, 0)
        for p, (_, funcion, _, _) in ESTRATEGIAS.items():
            tracemalloc.start()
            funcion(clases, plan=plan)
            _, pico = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            filas.append({"n": n, "estrategia": p, "pico_kib": pico / 1024})
        print(f"[memoria] n={n} listo")
    return filas


# ---------------------------------------------------------------------------
# Estadística
# ---------------------------------------------------------------------------

def _desc(vals):
    vals = list(vals)
    if not vals:
        return {}
    q = statistics.quantiles(vals, n=4) if len(vals) >= 2 else [vals[0]] * 3
    return {
        "media": statistics.mean(vals), "mediana": statistics.median(vals),
        "desv": statistics.stdev(vals) if len(vals) > 1 else 0.0,
        "min": min(vals), "max": max(vals), "p25": q[0], "p75": q[2],
    }


def _pct(bools):
    bools = list(bools)
    return 100 * sum(bools) / len(bools) if bools else float("nan")


def serie(filas, campo, agg=statistics.median):
    """(ns, valores) agregando 'campo' por n; ignora n sin datos."""
    ns, ys = [], []
    for n in sorted({f["n"] for f in filas}):
        v = [f[campo] for f in filas if f["n"] == n and f[campo] is not None]
        if v:
            ns.append(n)
            ys.append(agg(v))
    return ns, ys


def _ajuste_exponencial(ns, ys):
    """Ajusta y ≈ c · b^n por regresión lineal sobre log(y). Devuelve base y R²."""
    pares = [(n, y) for n, y in zip(ns, ys) if y > 0 and n >= AJUSTE_DESDE_N]
    if len(pares) < 3:
        return None
    xs = [p[0] for p in pares]
    ly = [math.log(p[1]) for p in pares]
    try:
        reg = statistics.linear_regression(xs, ly)
        r = statistics.correlation(xs, ly)
    except statistics.StatisticsError:
        return None
    return {"base": math.exp(reg.slope), "r2": r * r}


def _ajuste_potencia(ns, ys, desde=1):
    """Ajusta y ≈ c · n^k por regresión log-log. Devuelve exponente k y R²."""
    pares = [(n, y) for n, y in zip(ns, ys) if y > 0 and n >= desde]
    if len(pares) < 3:
        return None
    lx = [math.log(p[0]) for p in pares]
    ly = [math.log(p[1]) for p in pares]
    try:
        reg = statistics.linear_regression(lx, ly)
        r = statistics.correlation(lx, ly)
    except statistics.StatisticsError:
        return None
    return {"exponente": reg.slope, "r2": r * r}


def resumen_por_n(comp):
    filas = []
    for n in sorted({f["n"] for f in comp}):
        g = [f for f in comp if f["n"] == n]
        fila = {"n": n, "instancias": len(g), "espacio_2n": 2 ** n}
        for p in ESTRATEGIAS:
            d = _desc(f[f"t_{p}_s"] for f in g)
            for k in ("media", "mediana", "desv", "min", "max"):
                fila[f"t_{p}_{k}_s"] = d[k]
        for campo in ("evals_fb", "evals_vz", "nodos_bt", "nodos_sc", "podas_fact_bt",
                      "podas_cota_bt", "podas_fact_sc", "frac_nodos_bt_pct",
                      "frac_nodos_sc_pct", "speedup_bt_vs_fb", "speedup_cota",
                      "reduccion_nodos_cota_pct"):
            vals = [f[campo] for f in g]
            fila[f"{campo}_media"] = statistics.mean(vals)
            fila[f"{campo}_mediana"] = statistics.median(vals)
        for p in ("vz", "bt", "sc"):
            d = _desc(f[f"brecha_{p}_pct"] for f in g)
            fila[f"brecha_{p}_media_pct"] = d["media"]
            fila[f"brecha_{p}_mediana_pct"] = d["mediana"]
            fila[f"brecha_{p}_desv_pct"] = d["desv"]
            fila[f"brecha_{p}_max_pct"] = d["max"]
        fila["pct_vz_optimo"] = _pct(f["vz_es_optimo"] for f in g)
        fila["pct_bt_coincide_fb"] = _pct(f["bt_coincide_fb"] for f in g)
        fila["pct_sc_coincide_fb"] = _pct(f["sc_coincide_fb"] for f in g)
        filas.append(fila)
    return filas


def resumen_grande(grande):
    filas = []
    for n in sorted({f["n"] for f in grande}):
        g = [f for f in grande if f["n"] == n]
        fila = {
            "n": n, "instancias": len(g),
            "t_vz_mediana_s": statistics.median(f["t_vz_s"] for f in g),
            "t_bt_mediana_s": statistics.median(f["t_bt_s"] for f in g),
            "t_bt_max_s": max(f["t_bt_s"] for f in g),
            "nodos_bt_mediana": statistics.median(f["nodos_bt"] for f in g),
            "podas_fact_bt_mediana": statistics.median(f["podas_fact_bt"] for f in g),
            "podas_cota_bt_mediana": statistics.median(f["podas_cota_bt"] for f in g),
            "pct_optimo_garantizado_bt": _pct(f["optimo_garantizado_bt"] for f in g),
            "brecha_vz_vs_bt_media_pct": statistics.mean(f["brecha_vz_vs_bt_pct"] for f in g),
            "brecha_vz_vs_bt_max_pct": max(f["brecha_vz_vs_bt_pct"] for f in g),
            "t_sc_mediana_s": None, "nodos_sc_mediana": None, "pct_optimo_garantizado_sc": None,
        }
        sc = [f for f in g if f["t_sc_s"] is not None]
        if sc:
            fila["t_sc_mediana_s"] = statistics.median(f["t_sc_s"] for f in sc)
            fila["nodos_sc_mediana"] = statistics.median(f["nodos_sc"] for f in sc)
            fila["pct_optimo_garantizado_sc"] = _pct(f["optimo_garantizado_sc"] for f in sc)
        filas.append(fila)
    return filas


def estadisticas_globales(comp, grande, res_grande, mem, args, plan):
    g = {}
    ns = sorted({f["n"] for f in comp})
    nmax = ns[-1]
    g["entorno"] = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "python": platform.python_version(), "sistema": platform.platform(),
        "cpus": os.cpu_count(),
    }
    g["parametros"] = {**{k: v for k, v in vars(args).items() if k != "mostrar"},
                       "plan": [{k: v for k, v in r.items() if not callable(v)} for r in plan]}
    g["barrido_pequeno"] = {"instancias": len(comp), "n_min": ns[0], "n_max": nmax,
                            "semillas_por_n": len(comp) // len(ns)}

    g["correctitud"] = {
        "total_instancias": len(comp),
        "bt_igual_optimo": sum(f["bt_coincide_fb"] for f in comp),
        "sc_igual_optimo": sum(f["sc_coincide_fb"] for f in comp),
        "bt_optimo_garantizado": sum(f["optimo_garantizado_bt"] for f in comp),
    }

    brechas = [f["brecha_vz_pct"] for f in comp]
    peor = max(comp, key=lambda f: f["brecha_vz_pct"])
    g["voraz_vs_optimo"] = {
        **_desc(brechas), "pct_instancias_optimas": _pct(f["vz_es_optimo"] for f in comp),
        "peor_n": peor["n"], "peor_semilla": peor["semilla"],
        "peor_brecha_pct": peor["brecha_vz_pct"],
        "brecha_media_n_max_pct": statistics.mean(
            f["brecha_vz_pct"] for f in comp if f["n"] == nmax),
    }

    # Ajustes de crecimiento (sobre medianas por n, n >= AJUSTE_DESDE_N)
    ajustes = {"desde_n": AJUSTE_DESDE_N}
    for p in ESTRATEGIAS:
        n_, t_ = serie(comp, f"t_{p}_s")
        ajustes[f"tiempo_{p}"] = _ajuste_exponencial(n_, t_)
    for etiqueta, campo in (("evals_fb", "evals_fb"), ("nodos_bt", "nodos_bt"),
                            ("nodos_sc", "nodos_sc")):
        n_, v_ = serie(comp, campo)
        ajustes[etiqueta] = _ajuste_exponencial(n_, v_)
    n_, t_ = serie(comp, "t_vz_s")
    ajustes["tiempo_vz_potencia"] = _ajuste_potencia(n_, t_, desde=AJUSTE_DESDE_N)
    g["ajustes_crecimiento"] = ajustes

    gm = [f for f in comp if f["n"] == nmax]
    med = statistics.median
    fact = statistics.mean(f["podas_fact_bt"] for f in gm)
    cota = statistics.mean(f["podas_cota_bt"] for f in gm)
    g["en_n_max"] = {
        "n": nmax, "instancias": len(gm),
        "t_fb_mediana_s": med(f["t_fb_s"] for f in gm),
        "t_vz_mediana_s": med(f["t_vz_s"] for f in gm),
        "t_bt_mediana_s": med(f["t_bt_s"] for f in gm),
        "t_sc_mediana_s": med(f["t_sc_s"] for f in gm),
        "speedup_bt_vs_fb_mediana": med(f["speedup_bt_vs_fb"] for f in gm),
        "speedup_cota_mediana": med(f["speedup_cota"] for f in gm),
        "nodos_bt_mediana": med(f["nodos_bt"] for f in gm),
        "nodos_sc_mediana": med(f["nodos_sc"] for f in gm),
        "frac_espacio_bt_mediana_pct": med(f["frac_nodos_bt_pct"] for f in gm),
        "frac_espacio_sc_mediana_pct": med(f["frac_nodos_sc_pct"] for f in gm),
        "reduccion_nodos_por_cota_mediana_pct": med(f["reduccion_nodos_cota_pct"] for f in gm),
        "podas_factibilidad_media": fact, "podas_cota_media": cota,
        "share_podas_cota_pct": cota / (fact + cota) * 100 if fact + cota else 0.0,
    }

    if res_grande:
        garantizados = [f["n"] for f in res_grande if f["pct_optimo_garantizado_bt"] == 100]
        g["escalabilidad_bt"] = {
            "limite_nodos": args.limite_nodos,
            "n_max_optimo_garantizado_100pct": max(garantizados) if garantizados else None,
            "ajuste_tiempo_vz_potencia": _ajuste_potencia(
                [f["n"] for f in res_grande], [f["t_vz_mediana_s"] for f in res_grande], desde=50),
        }
    if mem:
        g["memoria_pico_kib"] = {
            p: {str(f["n"]): round(f["pico_kib"], 1) for f in mem if f["estrategia"] == p}
            for p in ESTRATEGIAS
        }
    return g


# ---------------------------------------------------------------------------
# Salida: CSV / JSON / Markdown
# ---------------------------------------------------------------------------

def guardar_csv(filas, ruta):
    if not filas:
        return
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


def _t(s):
    if s is None:
        return "—"
    if s >= 1:
        return f"{s:.2f} s"
    if s >= 1e-3:
        return f"{s * 1e3:.2f} ms"
    return f"{s * 1e6:.1f} µs"


def _num(x, dec=0):
    if x is None:
        return "—"
    return f"{x:,.{dec}f}"


def _tabla(encabezados, filas):
    out = ["| " + " | ".join(encabezados) + " |",
           "|" + "|".join("---:" if i else "---" for i, _ in enumerate(encabezados)) + "|"]
    out += ["| " + " | ".join(str(c) for c in fila) + " |" for fila in filas]
    return "\n".join(out)


def escribir_markdown(ruta, por_n, res_grande, mem, glob):
    L = []
    c, v, e = glob["correctitud"], glob["voraz_vs_optimo"], glob["en_n_max"]
    bp = glob["barrido_pequeno"]
    L.append("# Resultados — comparativo de estrategias de K.A.T.E.\n")
    L.append(f"Generado el {glob['entorno']['fecha']} · Python {glob['entorno']['python']} · "
             f"{glob['entorno']['sistema']} · {glob['entorno']['cpus']} CPUs.\n")
    L.append(f"Barrido pequeño: n = {bp['n_min']}..{bp['n_max']}, {bp['semillas_por_n']} semillas por n "
             f"({bp['instancias']} instancias). Tiempos = mediana de "
             f"{glob['parametros']['repeticiones']} repeticiones (corridas rápidas).\n")

    L.append("## 1. Correctitud (contra el óptimo de fuerza bruta)\n")
    L.append(_tabla(["Estrategia", "Instancias con valor óptimo", "Óptimo garantizado"], [
        ["Fuerza bruta", f"{c['total_instancias']}/{c['total_instancias']} (oráculo)", "sí"],
        ["Backtracking con cota", f"{c['bt_igual_optimo']}/{c['total_instancias']}",
         f"{c['bt_optimo_garantizado']}/{c['total_instancias']}"],
        ["Backtracking sin cota", f"{c['sc_igual_optimo']}/{c['total_instancias']}", "—"],
        ["Voraz", f"{round(v['pct_instancias_optimas'] * c['total_instancias'] / 100)}/"
                  f"{c['total_instancias']} ({v['pct_instancias_optimas']:.1f}%)", "no"],
    ]))

    L.append("\n## 2. Tiempo de ejecución por n (mediana)\n")
    L.append(_tabla(["n", "Fuerza bruta", "Voraz", "Backtracking", "BT sin cota",
                     "Aceleración BT vs FB", "Aceleración cota (BT sin cota / BT)"], [
        [f["n"], _t(f["t_fb_mediana_s"]), _t(f["t_vz_mediana_s"]), _t(f["t_bt_mediana_s"]),
         _t(f["t_sc_mediana_s"]), f"{f['speedup_bt_vs_fb_mediana']:.1f}×",
         f"{f['speedup_cota_mediana']:.2f}×"] for f in por_n]))

    L.append("\n## 3. Dispersión del tiempo (media ± desv. [mín – máx])\n")
    L.append(_tabla(["n", "Fuerza bruta", "Voraz", "Backtracking"], [
        [f["n"]] + [f"{_t(f[f't_{p}_media_s'])} ± {_t(f[f't_{p}_desv_s'])} "
                    f"[{_t(f[f't_{p}_min_s'])} – {_t(f[f't_{p}_max_s'])}]"
                    for p in ("fb", "vz", "bt")] for f in por_n]))

    L.append("\n## 4. Trabajo realizado (mediana) y efecto de la poda\n")
    L.append("Fuerza bruta evalúa 2ⁿ subconjuntos; backtracking cuenta nodos visitados del árbol.\n")
    L.append(_tabla(["n", "FB (2ⁿ)", "BT nodos", "BT sin cota nodos", "% espacio BT",
                     "% espacio BT sin cota", "Nodos ahorrados por la cota",
                     "Podas factib. (BT)", "Podas por cota (BT)"], [
        [f["n"], _num(f["evals_fb_mediana"]), _num(f["nodos_bt_mediana"]),
         _num(f["nodos_sc_mediana"]), f"{f['frac_nodos_bt_pct_mediana']:.3f}%",
         f"{f['frac_nodos_sc_pct_mediana']:.3f}%", f"{f['reduccion_nodos_cota_pct_mediana']:.1f}%",
         _num(f["podas_fact_bt_mediana"]), _num(f["podas_cota_bt_mediana"])] for f in por_n]))

    L.append("\n## 5. Calidad del voraz (brecha respecto al óptimo)\n")
    L.append("Brecha = (óptimo − voraz) / óptimo × 100. Backtracking tiene brecha 0 en todas las "
             "instancias si la tabla 1 muestra 100%.\n")
    L.append(_tabla(["n", "Brecha media", "Mediana", "Desv.", "Máxima", "% instancias óptimas"], [
        [f["n"], f"{f['brecha_vz_media_pct']:.2f}%", f"{f['brecha_vz_mediana_pct']:.2f}%",
         f"{f['brecha_vz_desv_pct']:.2f}", f"{f['brecha_vz_max_pct']:.2f}%",
         f"{f['pct_vz_optimo']:.0f}%"] for f in por_n]))
    L.append(f"\nGlobal: brecha media {v['media']:.2f}% · mediana {v['mediana']:.2f}% · "
             f"desv. {v['desv']:.2f} · máxima {v['max']:.2f}% (n={v['peor_n']}, "
             f"semilla {v['peor_semilla']}) · el voraz es óptimo en "
             f"{v['pct_instancias_optimas']:.1f}% de las instancias.\n")

    L.append("## 6. Ajustes de crecimiento empírico\n")
    aj = glob["ajustes_crecimiento"]

    def fila_exp(nombre, clave, teorico):
        a = aj.get(clave)
        return [nombre, f"{a['base']:.3f}ⁿ" if a else "—", f"{a['r2']:.4f}" if a else "—", teorico]

    L.append(f"Regresión de log(y) contra n sobre las medianas (n ≥ {aj['desde_n']}): y ≈ c·bⁿ.\n")
    L.append(_tabla(["Medida", "Base b ajustada", "R²", "Teórico"], [
        fila_exp("Tiempo fuerza bruta", "tiempo_fb", "2ⁿ"),
        fila_exp("Evaluaciones fuerza bruta", "evals_fb", "2ⁿ"),
        fila_exp("Tiempo backtracking", "tiempo_bt", "≤ 2ⁿ (peor caso)"),
        fila_exp("Nodos backtracking", "nodos_bt", "≤ 2ⁿ (peor caso)"),
        fila_exp("Tiempo backtracking sin cota", "tiempo_sc", "≤ 2ⁿ"),
        fila_exp("Nodos backtracking sin cota", "nodos_sc", "≤ 2ⁿ"),
    ]))
    pv = aj.get("tiempo_vz_potencia")
    if pv:
        L.append(f"\nVoraz (tiempo ≈ c·n^k, n ≥ {aj['desde_n']}): k = {pv['exponente']:.2f}, "
                 f"R² = {pv['r2']:.4f} (teórico ≈ n log n).\n")

    L.append(f"\n## 7. Escalabilidad más allá de la fuerza bruta (tope de {glob['parametros']['limite_nodos']:,} nodos)\n")
    if res_grande:
        L.append(_tabla(["n", "Voraz", "Backtracking", "Nodos BT", "BT con óptimo garantizado",
                         "BT sin cota", "Brecha voraz vs BT (media / máx)"], [
            [f["n"], _t(f["t_vz_mediana_s"]), _t(f["t_bt_mediana_s"]),
             _num(f["nodos_bt_mediana"]), f"{f['pct_optimo_garantizado_bt']:.0f}%",
             (f"{_t(f['t_sc_mediana_s'])} ({f['pct_optimo_garantizado_sc']:.0f}% garant.)"
              if f["t_sc_mediana_s"] is not None else "—"),
             f"{f['brecha_vz_vs_bt_media_pct']:.2f}% / {f['brecha_vz_vs_bt_max_pct']:.2f}%"]
            for f in res_grande]))
        L.append("\nCuando el backtracking no termina (óptimo no garantizado), devuelve su mejor "
                 "horario encontrado: la brecha del voraz es entonces solo una cota inferior de la real.\n")

    if mem:
        L.append("## 8. Memoria (pico con tracemalloc, KiB)\n")
        ns_m = sorted({f["n"] for f in mem})
        L.append(_tabla(["n"] + [ESTRATEGIAS[p][0] for p in ESTRATEGIAS], [
            [n] + [f"{next(f['pico_kib'] for f in mem if f['n'] == n and f['estrategia'] == p):.1f}"
                   for p in ESTRATEGIAS] for n in ns_m]))

    L.append("\n## Lectura rápida (n máximo del barrido pequeño)\n")
    L.append(f"- n = {e['n']}: fuerza bruta {_t(e['t_fb_mediana_s'])}, backtracking "
             f"{_t(e['t_bt_mediana_s'])} ({e['speedup_bt_vs_fb_mediana']:.1f}× más rápido), "
             f"voraz {_t(e['t_vz_mediana_s'])}.")
    L.append(f"- El backtracking visita {e['frac_espacio_bt_mediana_pct']:.3f}% del espacio 2ⁿ "
             f"({e['frac_espacio_sc_mediana_pct']:.3f}% sin cota); la cota ahorra "
             f"{e['reduccion_nodos_por_cota_mediana_pct']:.1f}% de los nodos restantes.")
    L.append(f"- De las ramas podadas por BT, {e['share_podas_cota_pct']:.1f}% fueron por cota y el resto "
             "por factibilidad (traslapes / créditos).")
    ruta.write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Gráficas
# ---------------------------------------------------------------------------

def graficar(comp, grande, res_grande, mem, carpeta, mostrar):
    import matplotlib
    if not mostrar:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # ---- Figura 1 ----------------------------------------------------------
    fig, ax = plt.subplots(2, 3, figsize=(19, 10))
    (a, b, c), (d, e, f) = ax

    # A) Tiempo
    for p, (nombre, _, color, marca) in ESTRATEGIAS.items():
        ns, med = serie(comp, f"t_{p}_s")
        _, lo = serie(comp, f"t_{p}_s", min)
        _, hi = serie(comp, f"t_{p}_s", max)
        a.plot(ns, med, marker=marca, color=color, label=nombre)
        a.fill_between(ns, lo, hi, color=color, alpha=0.12)
    ns, t_fb = serie(comp, "t_fb_s")
    k = t_fb[-1] / 2 ** ns[-1]
    a.plot(ns, [k * 2 ** n for n in ns], "--", color="gray", label="c · 2ⁿ (referencia)")
    a.set_yscale("log")
    a.set_xlabel("n (secciones candidatas)")
    a.set_ylabel("Tiempo (s, escala log)")
    a.set_title("A) Tiempo de ejecución (mediana, banda mín–máx)")
    a.grid(True, which="both", alpha=0.3)
    a.legend(fontsize=8)

    # B) Trabajo
    trabajo = {"fb": "evals_fb", "vz": "evals_vz", "bt": "nodos_bt", "sc": "nodos_sc"}
    for p, campo in trabajo.items():
        nombre, _, color, marca = ESTRATEGIAS[p]
        ns, med = serie(comp, campo)
        b.plot(ns, med, marker=marca, color=color, label=nombre)
    b.set_yscale("log")
    b.set_xlabel("n (secciones candidatas)")
    b.set_ylabel("Evaluaciones / nodos (escala log)")
    b.set_title("B) Trabajo realizado")
    b.grid(True, which="both", alpha=0.3)
    b.legend(fontsize=8)

    # C) Fracción del espacio explorado
    for p, campo in (("bt", "frac_nodos_bt_pct"), ("sc", "frac_nodos_sc_pct")):
        nombre, _, color, marca = ESTRATEGIAS[p]
        ns, med = serie(comp, campo)
        c.plot(ns, med, marker=marca, color=color, label=nombre)
    c.axhline(100, color="tab:red", ls="--", label="Fuerza bruta (100%)")
    c.set_yscale("log")
    c.set_xlabel("n (secciones candidatas)")
    c.set_ylabel("% del espacio 2ⁿ visitado (escala log)")
    c.set_title("C) Efecto de la poda sobre el espacio de búsqueda")
    c.grid(True, which="both", alpha=0.3)
    c.legend(fontsize=8)

    # D) Calidad
    ns, g_prom = serie(comp, "brecha_vz_pct", statistics.mean)
    _, g_max = serie(comp, "brecha_vz_pct", max)
    d.bar(ns, g_prom, color="tab:orange", label="Voraz: brecha media")
    d.plot(ns, g_max, "k^--", label="Voraz: brecha máxima")
    d.axhline(0, color="tab:green", lw=2, label="Backtracking / FB: 0%")
    d.set_xlabel("n (secciones candidatas)")
    d.set_ylabel("(óptimo − valor) / óptimo  [%]")
    d.set_title("D) Calidad respecto al óptimo")
    d.grid(True, axis="y", alpha=0.3)
    d2 = d.twinx()
    _, pct_opt = serie(comp, "vz_es_optimo", lambda v: 100 * sum(v) / len(v))
    d2.plot(ns, pct_opt, "d:", color="tab:blue", label="% instancias donde voraz es óptimo")
    d2.set_ylim(0, 105)
    d2.set_ylabel("% instancias óptimas (voraz)")
    h1, l1 = d.get_legend_handles_labels()
    h2, l2 = d2.get_legend_handles_labels()
    d.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper right")

    # E) Aceleraciones
    for campo, etiqueta, color in (("speedup_bt_vs_fb", "BT vs fuerza bruta", "tab:green"),
                                   ("speedup_cota", "Efecto de la cota (BT sin cota / BT)", "tab:purple")):
        ns, med = serie(comp, campo)
        e.plot(ns, med, "o-", color=color, label=etiqueta)
    e.axhline(1, color="gray", ls="--")
    e.set_yscale("log")
    e.set_xlabel("n (secciones candidatas)")
    e.set_ylabel("Aceleración (× , mediana, escala log)")
    e.set_title("E) Aceleración del backtracking")
    e.grid(True, which="both", alpha=0.3)
    e.legend(fontsize=8)

    # F) Escalabilidad grande
    if res_grande:
        ns_g = [r["n"] for r in res_grande]
        f.plot(ns_g, [r["t_vz_mediana_s"] for r in res_grande], "s-", color="tab:blue", label="Voraz")
        f.plot(ns_g, [r["t_bt_mediana_s"] for r in res_grande], "^-", color="tab:green",
               label="Backtracking")
        sc = [(r["n"], r["t_sc_mediana_s"]) for r in res_grande if r["t_sc_mediana_s"] is not None]
        if sc:
            f.plot(*zip(*sc), "v-", color="tab:purple", label="BT sin cota")
        cortados = [(r["n"], r["t_bt_mediana_s"]) for r in res_grande
                    if r["pct_optimo_garantizado_bt"] < 100]
        if cortados:
            f.plot(*zip(*cortados), "x", color="black", ms=10, mew=2,
                   label="BT alcanzó el tope de nodos")
    f.set_xscale("log")
    f.set_yscale("log")
    f.set_xlabel("n (escala log)")
    f.set_ylabel("Tiempo (s, escala log)")
    f.set_title("F) Más allá de la fuerza bruta")
    f.grid(True, which="both", alpha=0.3)
    f.legend(fontsize=8)

    fig.suptitle("K.A.T.E. — Fuerza bruta vs. voraz vs. backtracking", fontsize=15)
    fig.tight_layout()
    ruta1 = carpeta / "comparativo_estrategias.png"
    fig.savefig(ruta1, dpi=150)
    print(f"Gráfica guardada en {ruta1}")

    # ---- Figura 2 ----------------------------------------------------------
    fig2, ax2 = plt.subplots(2, 2, figsize=(14, 10))
    (a, b), (c, d) = ax2

    # A) Reparto de podas
    ns, fact = serie(comp, "podas_fact_bt", statistics.mean)
    _, cota = serie(comp, "podas_cota_bt", statistics.mean)
    sh_cota = [co / (fa + co) * 100 if fa + co else 0 for fa, co in zip(fact, cota)]
    a.bar(ns, [100 - s for s in sh_cota], color="tab:orange", label="Por factibilidad (traslape / créditos)")
    a.bar(ns, sh_cota, bottom=[100 - s for s in sh_cota], color="tab:green", label="Por cota (branch & bound)")
    a.set_xlabel("n (secciones candidatas)")
    a.set_ylabel("% de ramas podadas")
    a.set_title("A) ¿Qué poda más? (backtracking con cota)")
    a.legend(fontsize=8, loc="lower right")

    # B) Nodos en barrido grande
    if res_grande:
        ns_g = [r["n"] for r in res_grande]
        b.plot(ns_g, [r["nodos_bt_mediana"] for r in res_grande], "^-", color="tab:green", label="BT (con cota)")
        sc = [(r["n"], r["nodos_sc_mediana"]) for r in res_grande if r["nodos_sc_mediana"] is not None]
        if sc:
            b.plot(*zip(*sc), "v-", color="tab:purple", label="BT sin cota")
        b.set_xscale("log")
        b.set_yscale("log")
        b2 = b.twinx()
        b2.plot(ns_g, [r["pct_optimo_garantizado_bt"] for r in res_grande], "o:", color="gray",
                label="% con óptimo garantizado")
        b2.set_ylim(-5, 105)
        b2.set_ylabel("% de instancias con óptimo garantizado")
        h1, l1 = b.get_legend_handles_labels()
        h2, l2 = b2.get_legend_handles_labels()
        b.legend(h1 + h2, l1 + l2, fontsize=8, loc="center left")
    b.set_xlabel("n (escala log)")
    b.set_ylabel("Nodos explorados (mediana, escala log)")
    b.set_title("B) Nodos del backtracking al crecer n")
    b.grid(True, which="both", alpha=0.3)

    # C) Brecha del voraz vs BT en barrido grande
    if res_grande:
        ns_g = [r["n"] for r in res_grande]
        c.plot(ns_g, [r["brecha_vz_vs_bt_media_pct"] for r in res_grande], "o-", color="tab:orange",
               label="Brecha media")
        c.plot(ns_g, [r["brecha_vz_vs_bt_max_pct"] for r in res_grande], "k^--", label="Brecha máxima")
        c.set_xscale("log")
    c.set_xlabel("n (escala log)")
    c.set_ylabel("(BT − voraz) / BT  [%]")
    c.set_title("C) Brecha del voraz vs. mejor horario de BT (cota inferior si no terminó)")
    c.grid(True, alpha=0.3)
    c.legend(fontsize=8)

    # D) Memoria
    for p, (nombre, _, color, marca) in ESTRATEGIAS.items():
        pts = [(r["n"], r["pico_kib"]) for r in mem if r["estrategia"] == p]
        if pts:
            d.plot(*zip(*pts), marker=marca, color=color, label=nombre)
    d.set_xlabel("n (secciones candidatas)")
    d.set_ylabel("Pico de memoria (KiB)")
    d.set_title("D) Memoria (tracemalloc, una semilla)")
    d.grid(True, alpha=0.3)
    d.legend(fontsize=8)

    fig2.suptitle("K.A.T.E. — Podas, escalabilidad y memoria", fontsize=15)
    fig2.tight_layout()
    ruta2 = carpeta / "comparativo_podas_memoria.png"
    fig2.savefig(ruta2, dpi=150)
    print(f"Gráfica guardada en {ruta2}")
    if mostrar:
        plt.show()


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--min-n", type=int, default=4)
    p.add_argument("--max-n-fb", type=int, default=18,
                   help="n máxima del barrido pequeño (2^n; máx. %d)" % kate_mcp.MAX_N_FUERZA_BRUTA)
    p.add_argument("--semillas", type=int, default=10, help="semillas por n (barrido pequeño)")
    p.add_argument("--repeticiones", type=int, default=3,
                   help="repeticiones por medición de tiempo (se usa la mediana)")
    p.add_argument("--ns-grandes", default="20,25,30,40,50,75,100",
                   help="lista de n separada por comas para el barrido grande ('' para omitirlo)")
    p.add_argument("--semillas-grandes", type=int, default=5)
    p.add_argument("--limite-nodos", type=int, default=50_000,
                   help="tope de nodos del backtracking en el barrido grande")
    p.add_argument("--max-n-sc", type=int, default=30,
                   help="n máxima donde también se corre el backtracking sin cota (barrido grande)")
    p.add_argument("--max-creditos", type=int, default=24)
    p.add_argument("--sin-memoria", action="store_true", help="omitir el barrido de memoria")
    p.add_argument("--salida", default=str(RAIZ / "resultados"))
    p.add_argument("--mostrar", action="store_true")
    a = p.parse_args()

    if a.max_n_fb > kate_mcp.MAX_N_FUERZA_BRUTA:
        p.error(f"--max-n-fb no puede pasar de {kate_mcp.MAX_N_FUERZA_BRUTA}")

    plan = kate_mcp.validar_restricciones(
        [{"tipo": "max_creditos", "dureza": "dura", "creditos": a.max_creditos}]
    )
    carpeta = Path(a.salida)
    carpeta.mkdir(parents=True, exist_ok=True)

    comp = barrido_pequeno(a.min_n, a.max_n_fb, a.semillas, plan, a.repeticiones)
    ns_grandes = [int(x) for x in a.ns_grandes.split(",") if x.strip()]
    grande = (barrido_grande(ns_grandes, a.semillas_grandes, plan, a.repeticiones,
                             a.max_n_sc, a.limite_nodos) if ns_grandes else [])
    mem = [] if a.sin_memoria else barrido_memoria(
        [n for n in (6, 8, 10, 12, 14, 16) if a.min_n <= n <= a.max_n_fb], plan)

    por_n = resumen_por_n(comp)
    res_grande = resumen_grande(grande) if grande else []
    glob = estadisticas_globales(comp, grande, res_grande, mem, a, plan)

    guardar_csv(comp, carpeta / "comparativo_estrategias.csv")
    guardar_csv(grande, carpeta / "comparativo_escalabilidad.csv")
    guardar_csv(por_n, carpeta / "resumen_por_n.csv")
    guardar_csv(res_grande, carpeta / "resumen_escalabilidad.csv")
    guardar_csv(mem, carpeta / "memoria.csv")
    (carpeta / "estadisticas_globales.json").write_text(
        json.dumps(glob, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    escribir_markdown(carpeta / "resumen_resultados.md", por_n, res_grande, mem, glob)
    graficar(comp, grande, res_grande, mem, carpeta, a.mostrar)
    print(f"\nListo. Archivos en {carpeta}")
