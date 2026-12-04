#!/usr/bin/env python3
"""
Examen Parcial de Análisis y Diseño de Algoritmos B — ESCOM IPN
Parte 2. Uso de IA — Ejercicio 2

Verificación computacional y comparativa entre el Algoritmo Voraz y
Programación Dinámica para el problema del cambio de monedas con
denominaciones D = {1, 5, 12, 25} y monto objetivo C = 15.
"""
from __future__ import annotations

import math
from typing import Dict, List, Tuple


def cambio_voraz(monedas: List[int], monto: int) -> Tuple[int, List[int]]:
    """Estrategia voraz: elige repetidamente la mayor denominación <= restante."""
    restante = monto
    seleccion: List[int] = []
    for m in sorted(monedas, reverse=True):
        while restante >= m:
            seleccion.append(m)
            restante -= m
    if restante != 0:
        raise ValueError(f"No es posible cubrir el monto {monto}")
    return len(seleccion), seleccion


def cambio_programacion_dinamica(
    monedas: List[int], monto: int
) -> Tuple[int, List[int], List[int], List[int]]:
    """
    Solución exacta mediante Programación Dinámica (bottom-up) en O(C * |D|).
    Retorna (min_monedas, lista_monedas_optimas, tabla_dp, primera_moneda).
    """
    dp = [math.inf] * (monto + 1)
    eleccion = [0] * (monto + 1)
    dp[0] = 0

    for c in range(1, monto + 1):
        for m in sorted(monedas):
            if m <= c and dp[c - m] + 1 < dp[c]:
                dp[c] = dp[c - m] + 1
                eleccion[c] = m

    if math.isinf(dp[monto]):
        raise ValueError(f"No existe combinación para el monto {monto}")

    reconstruccion: List[int] = []
    actual = monto
    while actual > 0:
        m = eleccion[actual]
        reconstruccion.append(m)
        actual -= m
    reconstruccion.sort(reverse=True)
    return int(dp[monto]), reconstruccion, [int(x) for x in dp], eleccion


def main() -> None:
    denominaciones = [1, 5, 12, 25]
    objetivo = 15

    n_voraz, sol_voraz = cambio_voraz(denominaciones, objetivo)
    n_opt, sol_opt, dp, eleccion = cambio_programacion_dinamica(denominaciones, objetivo)

    print("=" * 74)
    print("  EJERCICIO 2 — AUDITORÍA DE LA RESPUESTA DE LA IA (CAMBIO DE MONEDAS)")
    print(f"  Sistema monetario D = {denominaciones}, Monto objetivo C = {objetivo}")
    print("=" * 74)
    print(f"  - Solución Voraz (afirmada por la IA como 'óptima') : {sol_voraz} -> {n_voraz} monedas")
    print(f"  - Solución Óptima Real (Programación Dinámica)      : {sol_opt} -> {n_opt} monedas")
    print(f"  - Exceso de monedas del algoritmo voraz en C = 15   : +{n_voraz - n_opt} moneda")
    print("-" * 74)
    print("  Tabla completa de Programación Dinámica dp[0..15] vs. Voraz:")
    print(f"  {'c':>3} | {'dp[c] (Óptimo)':>14} | {'Combinación Óptima':<20} | {'Voraz':>6} | {'Combinación Voraz':<20} | {'¿Voraz = Óptimo?'}")
    print("  " + "-" * 88)
    for c in range(0, 25):
        v_cnt, v_sol = cambio_voraz(denominaciones, c)
        o_cnt, o_sol, _, _ = cambio_programacion_dinamica(denominaciones, c)
        estado = "Sí" if v_cnt == o_cnt else "NO (Contraejemplo)"
        if c <= 18 or v_cnt != o_cnt:
            print(
                f"  {c:3d} | {o_cnt:14d} | {str(o_sol):<20} | {v_cnt:6d} | {str(v_sol):<20} | {estado}"
            )
    print("=" * 74)


if __name__ == "__main__":
    main()
