#!/usr/bin/env python3
"""
Pruebas unitarias automatizadas para `par_mas_cercano.py`.
Valida exactitud frente a fuerza bruta O(n^2) en el dataset diseñado exprofeso,
casos degenerados (colineales, duplicados, negativos, impares) y nubes aleatorias.
"""
from __future__ import annotations

import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from par_mas_cercano import (  # noqa: E402
    Punto,
    construir_dataset_exprofeso,
    fuerza_bruta,
    par_mas_cercano,
)


class TestParMasCercano(unittest.TestCase):
    def test_dataset_exprofeso_cruza_frontera(self) -> None:
        dataset = construir_dataset_exprofeso()
        dist, (p1, p2) = par_mas_cercano(dataset)
        dist_fb, (fb1, fb2) = fuerza_bruta(dataset)

        self.assertAlmostEqual(dist, 0.5, places=12)
        self.assertAlmostEqual(dist, dist_fb, places=12)
        self.assertEqual({p1.etiqueta, p2.etiqueta}, {"P08", "P09"})
        self.assertEqual({p1.etiqueta, p2.etiqueta}, {fb1.etiqueta, fb2.etiqueta})

    def test_dos_y_tres_puntos_caso_base(self) -> None:
        p2 = [Punto(-3.0, -4.0, "A"), Punto(0.0, 0.0, "B")]
        dist, _ = par_mas_cercano(p2)
        self.assertAlmostEqual(dist, 5.0, places=12)

        p3 = [Punto(0.0, 0.0), Punto(10.0, 10.0), Punto(1.0, 1.0)]
        dist3, _ = par_mas_cercano(p3)
        self.assertAlmostEqual(dist3, math.sqrt(2.0), places=12)

    def test_puntos_colineales_misma_x_y_misma_y(self) -> None:
        verticales = [Punto(5.0, y, f"V{i}") for i, y in enumerate([10.0, 3.0, 7.2, 3.15, -2.0, 20.0])]
        d_v, _ = par_mas_cercano(verticales)
        d_v_fb, _ = fuerza_bruta(verticales)
        self.assertAlmostEqual(d_v, 0.15, places=12)
        self.assertAlmostEqual(d_v, d_v_fb, places=12)

        horizontales = [Punto(x, -4.0, f"H{i}") for i, x in enumerate([8.0, -1.5, 2.0, 2.08, 15.0, 0.0])]
        d_h, _ = par_mas_cercano(horizontales)
        d_h_fb, _ = fuerza_bruta(horizontales)
        self.assertAlmostEqual(d_h, 0.08, places=12)
        self.assertAlmostEqual(d_h, d_h_fb, places=12)

    def test_puntos_coincidentes_distancia_cero(self) -> None:
        pts = [
            Punto(4.2, -1.3, "A"),
            Punto(9.0, 8.1, "B"),
            Punto(-2.5, 7.7, "C"),
            Punto(4.2, -1.3, "D"),
            Punto(0.0, 0.0, "E"),
        ]
        dist, (p1, p2) = par_mas_cercano(pts)
        self.assertAlmostEqual(dist, 0.0, places=12)
        self.assertEqual({p1.etiqueta, p2.etiqueta}, {"A", "D"})

    def test_nubes_aleatorias_vs_fuerza_bruta(self) -> None:
        rng = random.Random(20261204)
        for n in (7, 16, 33, 64, 125, 300):
            pts = [Punto(rng.uniform(-1000.0, 1000.0), rng.uniform(-1000.0, 1000.0), f"P{i}") for i in range(n)]
            d_dyv, _ = par_mas_cercano(pts)
            d_fb, _ = fuerza_bruta(pts)
            self.assertAlmostEqual(d_dyv, d_fb, places=11, msg=f"Discrepancia en n={n}")

    def test_error_menos_de_dos_puntos(self) -> None:
        with self.assertRaises(ValueError):
            par_mas_cercano([Punto(0.0, 0.0)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
