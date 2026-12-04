#!/usr/bin/env python3
"""
Examen Parcial de Análisis y Diseño de Algoritmos B — ESCOM IPN
Parte 2. Uso de IA — Ejercicio 1.a

Problema del Par de Puntos Más Cercanos en 2D mediante Divide y Vencerás.
Mantiene el orden por coordenada Y a través de la recursión (estilo Merge)
y reporta el par más cercano junto con su distancia euclidiana exacta.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Punto:
    """Punto en el plano euclidiano 2D con etiqueta opcional de identificación."""

    x: float
    y: float
    etiqueta: str = ""

    def __repr__(self) -> str:
        if self.etiqueta:
            return f"{self.etiqueta}({self.x:.2f}, {self.y:.2f})"
        return f"({self.x:.4f}, {self.y:.4f})"


ParPuntos = Tuple[Punto, Punto]
ResultadoPar = Tuple[float, ParPuntos]


def distancia_euclidiana(a: Punto, b: Punto) -> float:
    """Calcula la distancia euclidiana d(a, b) = sqrt((ax - bx)^2 + (ay - by)^2)."""
    return math.hypot(a.x - b.x, a.y - b.y)


def fuerza_bruta(puntos: Sequence[Punto]) -> ResultadoPar:
    """
    Resuelve el par más cercano por evaluación exhaustiva O(n^2).
    Se emplea en el caso base (n <= 3) y como oráculo de verificación.
    """
    n = len(puntos)
    if n < 2:
        raise ValueError("Se requieren al menos 2 puntos para calcular un par más cercano.")

    mejor_dist = math.inf
    mejor_par: Optional[ParPuntos] = None

    for i in range(n):
        pi = puntos[i]
        for j in range(i + 1, n):
            pj = puntos[j]
            d = distancia_euclidiana(pi, pj)
            if d < mejor_dist:
                mejor_dist = d
                mejor_par = (pi, pj)

    assert mejor_par is not None
    return mejor_dist, mejor_par


def _fusionar_por_y(izq: List[Punto], der: List[Punto]) -> List[Punto]:
    """Fusiona en tiempo lineal O(n) dos listas previamente ordenadas por (y, x)."""
    resultado: List[Punto] = []
    i, j = 0, 0
    n_izq, n_der = len(izq), len(der)

    while i < n_izq and j < n_der:
        if (izq[i].y, izq[i].x) <= (der[j].y, der[j].x):
            resultado.append(izq[i])
            i += 1
        else:
            resultado.append(der[j])
            j += 1

    if i < n_izq:
        resultado.extend(izq[i:])
    if j < n_der:
        resultado.extend(der[j:])

    return resultado


def _recursivo_par_cercano(px: Sequence[Punto]) -> Tuple[float, ParPuntos, List[Punto]]:
    """
    Núcleo recursivo Divide y Vencerás sobre un subarreglo preordenado por (x, y).
    Retorna (distancia_minima, mejor_par, lista_ordenada_por_y).
    """
    n = len(px)

    # 1. Caso base: n <= 3 puntos se resuelve directamente en O(1)
    if n <= 3:
        mejor_dist, mejor_par = fuerza_bruta(px)
        py = sorted(px, key=lambda p: (p.y, p.x))
        return mejor_dist, mejor_par, py

    # 2. Dividir: partición equilibrada en dos mitades y recta vertical de corte
    mitad = n // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)

    # 3. Conquistar: resolver recursivamente mitad izquierda y mitad derecha
    dist_izq, par_izq, py_izq = _recursivo_par_cercano(px[:mitad])
    dist_der, par_der, py_der = _recursivo_par_cercano(px[mitad:])

    if dist_izq <= dist_der:
        delta, mejor_par = dist_izq, par_izq
    else:
        delta, mejor_par = dist_der, par_der

    # 4. Combinar:
    # 4a. Mantener el orden por Y mediante fusión lineal O(n)
    py = _fusionar_por_y(py_izq, py_der)

    # 4b. Filtrar candidatos dentro de la franja vertical |x - x_corte| < delta
    #     (conservan automáticamente el orden creciente por coordenada Y)
    franja = [p for p in py if abs(p.x - x_corte) < delta]

    # 4c. Barrido geométrico de la franja: a lo sumo 7 vecinos por punto con dy < delta
    m = len(franja)
    for i in range(m):
        pi = franja[i]
        for j in range(i + 1, m):
            pj = franja[j]
            if pj.y - pi.y >= delta:
                break
            d = distancia_euclidiana(pi, pj)
            if d < delta:
                delta = d
                mejor_par = (pi, pj)

    return delta, mejor_par, py


def par_mas_cercano(puntos: Sequence[Punto]) -> ResultadoPar:
    """
    Algoritmo principal Divide y Vencerás O(n log n) para hallar el par más cercano.

    Parámetros:
        puntos: Secuencia de al menos 2 objetos Punto.

    Retorna:
        Tupla (distancia_minima, (punto_1, punto_2)).
    """
    if len(puntos) < 2:
        raise ValueError("Se requieren al menos 2 puntos.")

    # Preprocesamiento único: ordenar por (x, y) en O(n log n)
    px = sorted(puntos, key=lambda p: (p.x, p.y))
    distancia, par, _ = _recursivo_par_cercano(px)
    return distancia, par


def construir_dataset_exprofeso() -> List[Punto]:
    """
    Construye un dataset de prueba de N = 16 puntos diseñado exprofeso para validar
    exhaustivamente todas las etapas del algoritmo Divide y Vencerás:

    - Mitad izquierda (x <= 9.85): su par más cercano interno es (P01, P02) con d_L = 2.50.
    - Mitad derecha  (x >= 10.25): su par más cercano interno es (P14, P15) con d_R = 2.00.
    - Recta divisoria principal: x_corte = (9.85 + 10.25) / 2 = 10.05, delta = min(2.50, 2.00) = 2.00.
    - Puntos distractores dentro de la franja [8.05, 12.05]: P07(9.65, 1.50), P11(11.20, 3.80)
      y P10(10.40, 10.20), que entran en la franja por coordenada X pero se descartan rápido
      por la condición geométrica dy >= delta.
    - Par óptimo global CRUZANDO la frontera central: P08(9.85, 7.10) en la mitad izquierda y
      P09(10.25, 7.40) en la mitad derecha, formando un triángulo rectángulo 3-4-5 escalado por 0.1:
      dx = 0.40, dy = 0.30 => d(P08, P09) = sqrt(0.40^2 + 0.30^2) = 0.500000.
    - Los puntos se entregan desordenados para verificar también el preordenamiento inicial por X.
    """
    puntos_orden_logico = [
        Punto(1.00, 2.00, "P01"),
        Punto(1.00, 4.50, "P02"),   # Par local izquierdo con P01 (d = 2.50)
        Punto(3.20, 8.50, "P03"),
        Punto(4.80, 1.20, "P04"),
        Punto(6.10, 6.40, "P05"),
        Punto(7.50, 9.80, "P06"),
        Punto(9.65, 1.50, "P07"),   # Distractor en franja (y baja)
        Punto(9.85, 7.10, "P08"),   # Mitad izq. del par óptimo global
        Punto(10.25, 7.40, "P09"),  # Mitad der. del par óptimo global (d = 0.50 con P08)
        Punto(10.40, 10.20, "P10"), # Distractor en franja (y alta)
        Punto(11.20, 3.80, "P11"),  # Distractor en franja (y media)
        Punto(12.80, 8.90, "P12"),
        Punto(14.50, 2.10, "P13"),
        Punto(16.00, 6.00, "P14"),
        Punto(16.00, 8.00, "P15"),  # Par local derecho con P14 (d = 2.00)
        Punto(18.50, 4.20, "P16"),
    ]
    # Permutación determinista para exigir que el preordenamiento por X actúe realmente
    permutacion = [11, 3, 14, 0, 8, 5, 15, 2, 10, 7, 13, 1, 9, 4, 12, 6]
    return [puntos_orden_logico[idx] for idx in permutacion]


def main() -> None:
    dataset = construir_dataset_exprofeso()

    print("=" * 72)
    print("  PAR DE PUNTOS MÁS CERCANOS — DIVIDE Y VENCERÁS O(n log n)")
    print("  Dataset de prueba diseñado exprofeso (N = 16 puntos)")
    print("=" * 72)
    print("\nPuntos de entrada (en orden desordenado de llegada):")
    for idx, p in enumerate(dataset, start=1):
        print(f"  {idx:2d}. {p.etiqueta}: ({p.x:6.2f}, {p.y:6.2f})")

    # Análisis de mitades por separado para mostrar el diseño exprofeso
    px = sorted(dataset, key=lambda p: (p.x, p.y))
    mitad = len(px) // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)
    d_izq, par_izq = fuerza_bruta(px[:mitad])
    d_der, par_der = fuerza_bruta(px[mitad:])

    dist_dyv, par_dyv = par_mas_cercano(dataset)
    dist_fb, par_fb = fuerza_bruta(dataset)

    p_a, p_b = par_dyv
    etiquetas_dyv = {p_a.etiqueta, p_b.etiqueta}
    etiquetas_fb = {par_fb[0].etiqueta, par_fb[1].etiqueta}

    print("\nDiagnóstico estructural de la partición principal:")
    print(f"  - Recta divisoria central     : x = {x_corte:.2f}")
    print(f"  - Mínimo solo mitad izquierda : d_L = {d_izq:.6f} entre {par_izq[0]} y {par_izq[1]}")
    print(f"  - Mínimo solo mitad derecha   : d_R = {d_der:.6f} entre {par_der[0]} y {par_der[1]}")
    print(f"  - Cota inicial de franja      : delta = min(d_L, d_R) = {min(d_izq, d_der):.6f}")

    print("\nResultado reportado por Divide y Vencerás:")
    print(f"  - Par más cercano encontrado  : {p_a}  <-->  {p_b}")
    print(f"  - Diferencias de coordenadas  : dx = {abs(p_b.x - p_a.x):.4f}, dy = {abs(p_b.y - p_a.y):.4f}")
    print(f"  - Distancia euclidiana mínima : {dist_dyv:.6f}")

    print("\nVerificación cruzada contra Fuerza Bruta O(n^2):")
    print(f"  - Distancia Fuerza Bruta      : {dist_fb:.6f} ({par_fb[0]} y {par_fb[1]})")
    coincide = math.isclose(dist_dyv, dist_fb, rel_tol=1e-12) and etiquetas_dyv == etiquetas_fb
    print(f"  - Validación de exactitud     : {'EXITOSA (coincidencia exacta)' if coincide else 'ERROR'}")
    print("=" * 72)


if __name__ == "__main__":
    main()
