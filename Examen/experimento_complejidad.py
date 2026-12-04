#!/usr/bin/env python3
"""
Examen Parcial de Análisis y Diseño de Algoritmos B — ESCOM IPN
Parte 2. Uso de IA — Ejercicio 1.c

Experimento empírico para verificar la complejidad temporal O(n log n)
del algoritmo de Par de Puntos Más Cercanos con Divide y Vencerás:
  1. Conteo determinista exacto de operaciones elementales (sin ruido de SO).
  2. Medición de tiempo real de CPU (mediana de corridas independientes sin instrumentación).
  3. Evaluación de cocientes normalizados Ops/(n log2 n), T/(n log2 n), razones de
     duplicación T(2n)/T(n) y coeficiente de determinación R^2.
"""
from __future__ import annotations

from dataclasses import dataclass
import gc
import json
import math
import os
import random
import statistics
import sys
import time
from typing import Dict, List, Sequence, Tuple

DIR_ACTUAL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR_ACTUAL)

from par_mas_cercano import Punto, distancia_euclidiana, par_mas_cercano  # noqa: E402

TAMANIOS = [250, 500, 1_000, 2_000, 4_000, 8_000, 16_000, 32_000, 64_000, 128_000]
SEMILLA_BASE = 2026630182


@dataclass
class ContadorOperaciones:
    comparaciones_preorden_x: int = 0
    operaciones_caso_base: int = 0
    comparaciones_merge_y: int = 0
    comparaciones_filtro_franja: int = 0
    comparaciones_barrido_y: int = 0
    calculos_distancia_franja: int = 0

    @property
    def total(self) -> int:
        return (
            self.comparaciones_preorden_x
            + self.operaciones_caso_base
            + self.comparaciones_merge_y
            + self.comparaciones_filtro_franja
            + self.comparaciones_barrido_y
            + self.calculos_distancia_franja
        )


def _mergesort_por_x(pts: Sequence[Punto], cnt: ContadorOperaciones) -> List[Punto]:
    """Ordenamiento Merge Sort explícito por (x, y) para contabilizar sus comparaciones."""
    n = len(pts)
    if n <= 1:
        return list(pts)
    mitad = n // 2
    izq = _mergesort_por_x(pts[:mitad], cnt)
    der = _mergesort_por_x(pts[mitad:], cnt)

    fusion: List[Punto] = []
    i, j = 0, 0
    n_izq, n_der = len(izq), len(der)
    while i < n_izq and j < n_der:
        cnt.comparaciones_preorden_x += 1
        if (izq[i].x, izq[i].y) <= (der[j].x, der[j].y):
            fusion.append(izq[i])
            i += 1
        else:
            fusion.append(der[j])
            j += 1
    if i < n_izq:
        fusion.extend(izq[i:])
    if j < n_der:
        fusion.extend(der[j:])
    return fusion


def _recursivo_instrumentado(
    px: Sequence[Punto], cnt: ContadorOperaciones
) -> Tuple[float, Tuple[Punto, Punto], List[Punto]]:
    """Versión instrumentada de la recursión para contar cada operación elemental."""
    n = len(px)
    if n <= 3:
        mejor_dist = math.inf
        mejor_par = (px[0], px[1])
        for i in range(n):
            for j in range(i + 1, n):
                cnt.operaciones_caso_base += 1
                d = distancia_euclidiana(px[i], px[j])
                if d < mejor_dist:
                    mejor_dist = d
                    mejor_par = (px[i], px[j])
        # Ordenamiento por inserción por (y, x) para a lo sumo 3 elementos
        py = list(px)
        for i in range(1, n):
            clave = py[i]
            k = i - 1
            while k >= 0:
                cnt.operaciones_caso_base += 1
                if (py[k].y, py[k].x) > (clave.y, clave.x):
                    py[k + 1] = py[k]
                    k -= 1
                else:
                    break
            py[k + 1] = clave
        return mejor_dist, mejor_par, py

    mitad = n // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)

    d_izq, par_izq, py_izq = _recursivo_instrumentado(px[:mitad], cnt)
    d_der, par_der, py_der = _recursivo_instrumentado(px[mitad:], cnt)
    delta, mejor_par = (d_izq, par_izq) if d_izq <= d_der else (d_der, par_der)

    # Fusión lineal por (y, x)
    py: List[Punto] = []
    i, j = 0, 0
    n_izq, n_der = len(py_izq), len(py_der)
    while i < n_izq and j < n_der:
        cnt.comparaciones_merge_y += 1
        if (py_izq[i].y, py_izq[i].x) <= (py_der[j].y, py_der[j].x):
            py.append(py_izq[i])
            i += 1
        else:
            py.append(py_der[j])
            j += 1
    if i < n_izq:
        py.extend(py_izq[i:])
    if j < n_der:
        py.extend(py_der[j:])

    # Filtrado de franja
    franja: List[Punto] = []
    for p in py:
        cnt.comparaciones_filtro_franja += 1
        if abs(p.x - x_corte) < delta:
            franja.append(p)

    # Barrido de vecinos en la franja
    m = len(franja)
    for idx_i in range(m):
        pi = franja[idx_i]
        for idx_j in range(idx_i + 1, m):
            pj = franja[idx_j]
            cnt.comparaciones_barrido_y += 1
            if pj.y - pi.y >= delta:
                break
            cnt.calculos_distancia_franja += 1
            d = distancia_euclidiana(pi, pj)
            if d < delta:
                delta = d
                mejor_par = (pi, pj)

    return delta, mejor_par, py


def contar_operaciones(puntos: Sequence[Punto]) -> Tuple[float, ContadorOperaciones]:
    cnt = ContadorOperaciones()
    px = _mergesort_por_x(puntos, cnt)
    dist, _, _ = _recursivo_instrumentado(px, cnt)
    return dist, cnt


def medir_tiempo_ms(puntos: Sequence[Punto], repeticiones: int) -> float:
    """Mide la mediana del tiempo de ejecución en milisegundos sin sobrecarga de contadores."""
    # Calentamiento ligero
    par_mas_cercano(puntos)
    muestras: List[float] = []
    for _ in range(repeticiones):
        gc_estaba_activo = gc.isenabled()
        gc.disable()
        try:
            t0 = time.perf_counter()
            par_mas_cercano(puntos)
            t1 = time.perf_counter()
        finally:
            if gc_estaba_activo:
                gc.enable()
        muestras.append((t1 - t0) * 1000.0)
    return statistics.median(muestras)


def ajuste_lineal_r2(xs: Sequence[float], ys: Sequence[float]) -> Tuple[float, float, float]:
    """Ajusta y = a * x + b por mínimos cuadrados ordinarios y retorna (a, b, R^2)."""
    n = len(xs)
    media_x = sum(xs) / n
    media_y = sum(ys) / n
    num = sum((x - media_x) * (y - media_y) for x, y in zip(xs, ys))
    den = sum((x - media_x) ** 2 for x in xs)
    pendiente = num / den
    ordenada = media_y - pendiente * media_x
    ss_res = sum((y - (pendiente * x + ordenada)) ** 2 for x, y in zip(xs, ys))
    ss_tot = sum((y - media_y) ** 2 for y in ys)
    r2 = 1.0 - (ss_res / ss_tot if ss_tot > 0 else 0.0)
    return pendiente, ordenada, r2


def ejecutar_experimento() -> Dict[str, object]:
    registros: List[Dict[str, object]] = []

    print("=" * 98)
    print("  EXPERIMENTO EMPÍRICO DE COMPLEJIDAD — PAR DE PUNTOS MÁS CERCANOS O(n log n)")
    print("=" * 98)
    encabezado = (
        f"{'n':>8} | {'n log2 n':>12} | {'Operaciones':>13} | "
        f"{'Ops/(n log2 n)':>14} | {'Tiempo (ms)':>11} | {'us/(n log2 n)':>13} | {'R_ops':>6} | {'R_teo':>6}"
    )
    print(encabezado)
    print("-" * len(encabezado))

    ops_prev: float | None = None
    t_prev: float | None = None
    n_prev: int | None = None

    for n in TAMANIOS:
        rng = random.Random(SEMILLA_BASE + n)
        puntos = [
            Punto(rng.uniform(0.0, 100_000.0), rng.uniform(0.0, 100_000.0))
            for _ in range(n)
        ]

        dist_inst, cnt = contar_operaciones(puntos)
        repeticiones = 9 if n <= 4_000 else (7 if n <= 32_000 else 5)
        tiempo_ms = medir_tiempo_ms(puntos, repeticiones=repeticiones)

        # Verificación rápida de consistencia de distancia
        dist_pura, _ = par_mas_cercano(puntos)
        assert math.isclose(dist_inst, dist_pura, rel_tol=1e-12)

        n_log2_n = n * math.log2(n)
        n_log2_sq = n * (math.log2(n) ** 2)
        ops_tot = cnt.total

        cociente_ops_nlogn = ops_tot / n_log2_n
        cociente_ops_n = ops_tot / n
        cociente_ops_nlog2 = ops_tot / n_log2_sq
        us_por_nlogn = (tiempo_ms * 1000.0) / n_log2_n

        razon_ops = (ops_tot / ops_prev) if ops_prev is not None else None
        razon_tiempo = (tiempo_ms / t_prev) if t_prev is not None else None
        razon_teorica = (
            2.0 * (1.0 + 1.0 / math.log2(n_prev)) if n_prev is not None else None
        )

        fila = {
            "n": n,
            "n_log2_n": round(n_log2_n, 2),
            "operaciones_totales": ops_tot,
            "desglose_operaciones": {
                "preorden_x": cnt.comparaciones_preorden_x,
                "caso_base": cnt.operaciones_caso_base,
                "merge_y": cnt.comparaciones_merge_y,
                "filtro_franja": cnt.comparaciones_filtro_franja,
                "barrido_y": cnt.comparaciones_barrido_y,
                "distancias_franja": cnt.calculos_distancia_franja,
            },
            "tiempo_ms": round(tiempo_ms, 4),
            "repeticiones": repeticiones,
            "ops_sobre_n": round(cociente_ops_n, 4),
            "ops_sobre_nlogn": round(cociente_ops_nlogn, 4),
            "ops_sobre_nlog2n": round(cociente_ops_nlog2, 4),
            "us_sobre_nlogn": round(us_por_nlogn, 6),
            "razon_duplicacion_ops": round(razon_ops, 4) if razon_ops is not None else None,
            "razon_duplicacion_tiempo": round(razon_tiempo, 4) if razon_tiempo is not None else None,
            "razon_duplicacion_teorica": round(razon_teorica, 4) if razon_teorica is not None else None,
            "distancia_minima": round(dist_inst, 6),
        }
        registros.append(fila)

        str_rops = f"{razon_ops:6.3f}" if razon_ops is not None else "   —  "
        str_rteo = f"{razon_teorica:6.3f}" if razon_teorica is not None else "   —  "
        print(
            f"{n:8,d} | {n_log2_n:12,.1f} | {ops_tot:13,d} | "
            f"{cociente_ops_nlogn:14.4f} | {tiempo_ms:11.3f} | {us_por_nlogn:13.5f} | {str_rops} | {str_rteo}"
        )

        ops_prev = float(ops_tot)
        t_prev = tiempo_ms
        n_prev = n

    xs = [float(r["n_log2_n"]) for r in registros]
    ys_ops = [float(r["operaciones_totales"]) for r in registros]
    ys_t = [float(r["tiempo_ms"]) for r in registros]

    a_ops, b_ops, r2_ops = ajuste_lineal_r2(xs, ys_ops)
    a_t, b_t, r2_t = ajuste_lineal_r2(xs, ys_t)

    resumen = {
        "semilla_base": SEMILLA_BASE,
        "python_version": sys.version.split()[0],
        "regresion_ops_vs_nlogn": {
            "pendiente_c": round(a_ops, 6),
            "ordenada": round(b_ops, 2),
            "r2": round(r2_ops, 8),
        },
        "regresion_tiempo_ms_vs_nlogn": {
            "pendiente_ms_por_nlogn": round(a_t, 8),
            "ordenada_ms": round(b_t, 4),
            "r2": round(r2_t, 8),
        },
        "mediciones": registros,
    }

    print("-" * len(encabezado))
    print(
        f"Ajuste lineal Operaciones ≈ {a_ops:.4f} · (n log2 n) + ({b_ops:.1f})  -->  R^2 = {r2_ops:.7f}"
    )
    print(
        f"Ajuste lineal Tiempo (ms) ≈ {a_t:.6f} · (n log2 n) + ({b_t:.3f})  -->  R^2 = {r2_t:.6f}"
    )
    print("=" * 98)

    dir_res = os.path.join(DIR_ACTUAL, "resultados")
    os.makedirs(dir_res, exist_ok=True)
    ruta_json = os.path.join(dir_res, "experimento_complejidad.json")
    with open(ruta_json, "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, indent=2, ensure_ascii=False)
    print(f"\nResultados guardados en: {ruta_json}")
    return resumen


if __name__ == "__main__":
    ejecutar_experimento()
