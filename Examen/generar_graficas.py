#!/usr/bin/env python3
"""
Generador de gráficas de alta resolución (300 DPI) para el Examen Parcial ADA B.
Se ejecuta con `/usr/bin/python3` (matplotlib + numpy) y produce en `Examen/graficas/`:
  1. 01_dataset_exprofeso.png          — Visualización geométrica del inciso 1.a
  2. 02_crecimiento_ops_y_tiempo.png   — Operaciones y tiempo vs ajuste O(n log n) (1.c)
  3. 03_cociente_normalizado.png       — Verificación asintótica Ops/(n log2 n) y T/(n log2 n) (1.c)
"""
from __future__ import annotations

import json
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

DIR_ACTUAL = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR_ACTUAL)

from par_mas_cercano import construir_dataset_exprofeso, fuerza_bruta, par_mas_cercano  # noqa: E402

RUTA_JSON = os.path.join(DIR_ACTUAL, "resultados", "experimento_complejidad.json")
DIR_GRAFICAS = os.path.join(DIR_ACTUAL, "graficas")
os.makedirs(DIR_GRAFICAS, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.size": 10.5,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
        "figure.dpi": 300,
    }
)

COLOR_GUINDA = "#6B1D3A"
COLOR_AZUL = "#1F618D"
COLOR_VERDE = "#148F77"
COLOR_NARANJA = "#D35400"
COLOR_GRIS = "#5D6D7E"


def grafica_dataset_exprofeso() -> str:
    dataset = construir_dataset_exprofeso()
    px = sorted(dataset, key=lambda p: (p.x, p.y))
    mitad = len(px) // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)
    d_izq, par_izq = fuerza_bruta(px[:mitad])
    d_der, par_der = fuerza_bruta(px[mitad:])
    delta = min(d_izq, d_der)
    dist_opt, (p_opt1, p_opt2) = par_mas_cercano(dataset)

    fig, ax = plt.subplots(figsize=(9.2, 5.4))

    # Sombreado de la franja vertical |x - x_corte| < delta
    ax.axvspan(
        x_corte - delta,
        x_corte + delta,
        color="#FADBD8",
        alpha=0.38,
        label=f"Franja vertical $|x - {x_corte:.2f}| < \\delta = {delta:.2f}$",
    )
    ax.axvline(
        x_corte,
        color=COLOR_GUINDA,
        linestyle="--",
        linewidth=1.8,
        label=f"Recta divisoria $x_{{\\mathrm{{corte}}}} = {x_corte:.2f}$",
    )

    # Pares mínimos locales de cada mitad (líneas punteadas de referencia)
    ax.plot(
        [par_izq[0].x, par_izq[1].x],
        [par_izq[0].y, par_izq[1].y],
        linestyle=":",
        linewidth=1.8,
        color=COLOR_AZUL,
        label=f"Mínimo mitad izq. ($\\delta_L = {d_izq:.2f}$)",
    )
    ax.plot(
        [par_der[0].x, par_der[1].x],
        [par_der[0].y, par_der[1].y],
        linestyle=":",
        linewidth=1.8,
        color=COLOR_VERDE,
        label=f"Mínimo mitad der. ($\\delta_R = {d_der:.2f}$)",
    )

    # Puntos mitad izquierda y mitad derecha
    izq_pts = px[:mitad]
    der_pts = px[mitad:]
    ax.scatter(
        [p.x for p in izq_pts],
        [p.y for p in izq_pts],
        s=62,
        color=COLOR_AZUL,
        zorder=4,
        label="Subconjunto izquierdo $P_L$ (8 puntos)",
    )
    ax.scatter(
        [p.x for p in der_pts],
        [p.y for p in der_pts],
        s=62,
        color=COLOR_VERDE,
        marker="s",
        zorder=4,
        label="Subconjunto derecho $P_R$ (8 puntos)",
    )

    # Resaltar el par óptimo global que cruza la frontera
    ax.plot(
        [p_opt1.x, p_opt2.x],
        [p_opt1.y, p_opt2.y],
        color="#C0392B",
        linewidth=2.8,
        zorder=5,
        label=f"Par más cercano global: {p_opt1.etiqueta}–{p_opt2.etiqueta} ($d = {dist_opt:.2f}$)",
    )
    ax.scatter(
        [p_opt1.x, p_opt2.x],
        [p_opt1.y, p_opt2.y],
        s=155,
        facecolors="none",
        edgecolors="#C0392B",
        linewidths=2.2,
        zorder=6,
    )

    # Etiquetas sin traslape
    desplazamientos = {
        "P08": (-42, -14),
        "P09": (8, 7),
        "P10": (8, -4),
        "P07": (-36, 6),
        "P14": (-38, -4),
        "P15": (8, -4),
    }
    for p in px:
        dx, dy = desplazamientos.get(p.etiqueta, (6, 5))
        peso = "bold" if p.etiqueta in {"P08", "P09"} else "normal"
        color_txt = "#922B21" if p.etiqueta in {"P08", "P09"} else "#1C2833"
        ax.annotate(
            f"{p.etiqueta}({p.x:.2f},{p.y:.2f})" if p.etiqueta in {"P08", "P09"} else p.etiqueta,
            (p.x, p.y),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.5,
            fontweight=peso,
            color=color_txt,
        )

    ax.set_title("Ejercicio 1.a — Dataset Diseñado Exprofeso (N = 16) y Par Más Cercano en la Franja")
    ax.set_xlabel("Coordenada X")
    ax.set_ylabel("Coordenada Y")
    ax.set_xlim(0.0, 20.0)
    ax.set_ylim(0.2, 13.3)
    ax.legend(loc="upper left", ncol=2, fontsize=8.2, framealpha=0.95)
    fig.tight_layout()

    ruta = os.path.join(DIR_GRAFICAS, "01_dataset_exprofeso.png")
    fig.savefig(ruta, dpi=300)
    plt.close(fig)
    return ruta


def grafica_crecimiento_ops_y_tiempo(datos: dict) -> str:
    mediciones = datos["mediciones"]
    ns = np.array([m["n"] for m in mediciones], dtype=float)
    nlogn = np.array([m["n_log2_n"] for m in mediciones], dtype=float)
    ops = np.array([m["operaciones_totales"] for m in mediciones], dtype=float)
    tiempos = np.array([m["tiempo_ms"] for m in mediciones], dtype=float)

    reg_ops = datos["regresion_ops_vs_nlogn"]
    reg_t = datos["regresion_tiempo_ms_vs_nlogn"]

    ops_fit = reg_ops["pendiente_c"] * nlogn + reg_ops["ordenada"]
    t_fit = reg_t["pendiente_ms_por_nlogn"] * nlogn + reg_t["ordenada_ms"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7))

    # Panel A: Operaciones vs n
    ax1.plot(
        ns,
        ops / 1e6,
        marker="o",
        linewidth=2.2,
        color=COLOR_GUINDA,
        label="Operaciones medidas",
    )
    ax1.plot(
        ns,
        ops_fit / 1e6,
        linestyle="--",
        linewidth=1.9,
        color=COLOR_AZUL,
        label=f"Modelo $c \\cdot n \\log_2 n + b$ ($R^2 = {reg_ops['r2']:.6f}$)",
    )
    ax1.set_title("Conteo Exacto de Operaciones vs. Tamaño n")
    ax1.set_xlabel("Número de puntos (n)")
    ax1.set_ylabel("Operaciones elementales (millones)")
    ax1.legend(loc="upper left", fontsize=8.8)

    # Panel B: Tiempo en ms vs n
    ax2.plot(
        ns,
        tiempos,
        marker="s",
        linewidth=2.2,
        color=COLOR_VERDE,
        label="Tiempo medido (mediana, ms)",
    )
    ax2.plot(
        ns,
        t_fit,
        linestyle="--",
        linewidth=1.9,
        color=COLOR_NARANJA,
        label=f"Ajuste $\\alpha \\cdot n \\log_2 n + \\beta$ ($R^2 = {reg_t['r2']:.5f}$)",
    )
    ax2.set_title("Tiempo de Ejecución vs. Tamaño n")
    ax2.set_xlabel("Número de puntos (n)")
    ax2.set_ylabel("Tiempo de ejecución (ms)")
    ax2.legend(loc="upper left", fontsize=8.8)

    fig.suptitle(
        "Ejercicio 1.c — Crecimiento Empírico de Operaciones y Tiempo frente a O(n log n)",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    fig.tight_layout()

    ruta = os.path.join(DIR_GRAFICAS, "02_crecimiento_ops_y_tiempo.png")
    fig.savefig(ruta, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return ruta


def grafica_cociente_normalizado(datos: dict) -> str:
    mediciones = datos["mediciones"]
    ns = np.array([m["n"] for m in mediciones], dtype=float)
    ops_n = np.array([m["ops_sobre_n"] for m in mediciones], dtype=float)
    ops_nlogn = np.array([m["ops_sobre_nlogn"] for m in mediciones], dtype=float)
    ops_nlog2n = np.array([m["ops_sobre_nlog2n"] for m in mediciones], dtype=float)
    us_nlogn = np.array([m["us_sobre_nlogn"] for m in mediciones], dtype=float)

    # Normalizar cada cociente de operaciones respecto a su primer valor (índice base = 1.0 en n=250)
    # para comparar en una misma escala adimensional qué cota permanece horizontal.
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7))

    ax1.plot(
        ns,
        ops_n / ops_n[0],
        marker="^",
        linestyle=":",
        linewidth=1.9,
        color=COLOR_NARANJA,
        label="$\\mathrm{Ops}(n) / n$ (crece $\\propto \\log_2 n \\Rightarrow \\omega(n)$)",
    )
    ax1.plot(
        ns,
        ops_nlogn / ops_nlogn[0],
        marker="o",
        linewidth=2.5,
        color=COLOR_GUINDA,
        label="$\\mathrm{Ops}(n) / (n \\log_2 n)$ (constante $\\Rightarrow \\Theta(n \\log n)$)",
    )
    ax1.plot(
        ns,
        ops_nlog2n / ops_nlog2n[0],
        marker="v",
        linestyle="--",
        linewidth=1.9,
        color=COLOR_AZUL,
        label="$\\mathrm{Ops}(n) / (n \\log_2^2 n)$ (decrece $\\Rightarrow o(n \\log^2 n)$)",
    )
    ax1.axhline(1.0, color=COLOR_GRIS, linestyle="-.", linewidth=1.1, alpha=0.7)
    ax1.set_xscale("log", base=2)
    ax1.set_title("Prueba del Cociente (Índice en n = 250)", fontsize=11)
    ax1.set_xlabel("Tamaño de entrada n (escala log2)")
    ax1.set_ylabel("Cociente relativo (valor en n=250 = 1.0)")
    ax1.legend(loc="upper left", fontsize=8.3)

    # Panel derecho: cocientes absolutos Ops/(n log2 n) y Tiempo/(n log2 n) para n >= 1000
    c_media_ops = float(np.mean(ops_nlogn[2:]))
    c_media_us = float(np.mean(us_nlogn[2:]))

    ax2.plot(
        ns,
        ops_nlogn,
        marker="o",
        linewidth=2.3,
        color=COLOR_GUINDA,
        label=f"$\\mathrm{{Ops}}(n)/(n \\log_2 n)$ (media $n\\geq 10^3$: {c_media_ops:.2f})",
    )
    ax2.axhline(c_media_ops, color=COLOR_GUINDA, linestyle="--", alpha=0.55)
    ax2.set_xscale("log", base=2)
    ax2.set_ylim(0.0, max(ops_nlogn) * 1.35)
    ax2.set_xlabel("Tamaño de entrada n (escala log2)")
    ax2.set_ylabel("Operaciones por unidad de (n log2 n)", color=COLOR_GUINDA)
    ax2.tick_params(axis="y", labelcolor=COLOR_GUINDA)

    ax2_t = ax2.twinx()
    ax2_t.grid(False)
    ax2_t.plot(
        ns,
        us_nlogn,
        marker="s",
        linewidth=2.1,
        linestyle="-.",
        color=COLOR_VERDE,
        label=f"$T(n)/(n \\log_2 n)$ [$\\mu$s] (media $n\\geq 10^3$: {c_media_us:.3f})",
    )
    ax2_t.set_ylim(0.0, max(us_nlogn) * 1.45)
    ax2_t.set_ylabel("Tiempo normalizado [µs / (n log2 n)]", color=COLOR_VERDE)
    ax2_t.tick_params(axis="y", labelcolor=COLOR_VERDE)

    lineas1, etiq1 = ax2.get_legend_handles_labels()
    lineas2, etiq2 = ax2_t.get_legend_handles_labels()
    ax2.legend(lineas1 + lineas2, etiq1 + etiq2, loc="lower right", fontsize=8.1)
    ax2.set_title("Convergencia a Constante Asintótica c > 0", fontsize=11)

    fig.suptitle(
        "Ejercicio 1.c — Verificación Empírica mediante Cocientes Normalizados",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout(w_pad=2.6)

    ruta = os.path.join(DIR_GRAFICAS, "03_cociente_normalizado.png")
    fig.savefig(ruta, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return ruta


def main() -> None:
    if not os.path.exists(RUTA_JSON):
        raise FileNotFoundError(
            f"No existe {RUTA_JSON}. Ejecuta primero `experimento_complejidad.py`."
        )
    with open(RUTA_JSON, "r", encoding="utf-8") as fh:
        datos = json.load(fh)

    r1 = grafica_dataset_exprofeso()
    r2 = grafica_crecimiento_ops_y_tiempo(datos)
    r3 = grafica_cociente_normalizado(datos)
    print("Gráficas generadas exitosamente:")
    for r in (r1, r2, r3):
        print(f"  - {r}")


if __name__ == "__main__":
    main()
