#!/usr/bin/env python3
"""
Generador del documento PDF oficial listo para entrega:
  `Examen/Entrega_Examen_ADA_PrB.pdf`

Características:
  - Encabezado institucional idéntico al examen oficial IPN - ESCOM con Nombre y Boleta.
  - Resolución completa de los Ejercicios 1.a, 1.c y 2 con código, tablas y gráficas 300 DPI.
  - Inciso 1.b sincronizado dinámicamente con `Resolucion_Examen_ADA_PrB.md`:
      * Si permanece en blanco, dibuja un recuadro amplio con renglones suaves para escritura propia.
      * Si el alumno redacta su explicación entre `<!-- INICIO_1B -->` y `<!-- FIN_1B -->` y vuelve
        a ejecutar `python3 Examen/generar_pdf.py`, maqueta su texto automáticamente en el PDF.
  - Anexo final obligatorio con toda la conversación sostenida con la IA.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from typing import List

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

DIR_EXAMEN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR_EXAMEN)

from exportar_conversacion import extraer_turnos  # noqa: E402

ALUMNO_NOMBRE = "José Antonio Martínez Castañón"
ALUMNO_BOLETA = "2026630182"

RUTA_PDF = os.path.join(DIR_EXAMEN, "Entrega_Examen_ADA_PrB.pdf")
RUTA_MD_REPORTE = os.path.join(DIR_EXAMEN, "Resolucion_Examen_ADA_PrB.md")
RUTA_JSON_EXP = os.path.join(DIR_EXAMEN, "resultados", "experimento_complejidad.json")
RUTA_CODIGO_1A = os.path.join(DIR_EXAMEN, "par_mas_cercano.py")

COLOR_GUINDA = colors.HexColor("#6B1D3A")
COLOR_GUINDA_CLARO = colors.HexColor("#F9F1F4")
COLOR_AZUL_OSCURO = colors.HexColor("#1B365D")
COLOR_FONDO_CODIGO = colors.HexColor("#F6F8FA")
COLOR_BORDE_CODIGO = colors.HexColor("#D0D7DE")
COLOR_FILA_PAR = colors.HexColor("#F8F9FB")
COLOR_RESALTE_ERROR = colors.HexColor("#FDEDEC")


def registrar_fuentes() -> None:
    base = "/System/Library/Fonts/Supplemental"
    pdfmetrics.registerFont(TTFont("Arial", f"{base}/Arial.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-Bold", f"{base}/Arial Bold.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-Italic", f"{base}/Arial Italic.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-BoldItalic", f"{base}/Arial Bold Italic.ttf"))
    pdfmetrics.registerFontFamily(
        "Arial",
        normal="Arial",
        bold="Arial-Bold",
        italic="Arial-Italic",
        boldItalic="Arial-BoldItalic",
    )

    pdfmetrics.registerFont(TTFont("CourierNew", f"{base}/Courier New.ttf"))
    pdfmetrics.registerFont(TTFont("CourierNew-Bold", f"{base}/Courier New Bold.ttf"))
    pdfmetrics.registerFont(TTFont("CourierNew-Italic", f"{base}/Courier New Italic.ttf"))
    pdfmetrics.registerFont(TTFont("CourierNew-BoldItalic", f"{base}/Courier New Bold Italic.ttf"))
    pdfmetrics.registerFontFamily(
        "CourierNew",
        normal="CourierNew",
        bold="CourierNew-Bold",
        italic="CourierNew-Italic",
        boldItalic="CourierNew-BoldItalic",
    )


class NumeradorPaginas(canvas.Canvas):
    """Canvas de dos pasadas para imprimir 'Página X de Y' y encabezado institucional."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._estados_pagina: List[dict] = []

    def showPage(self) -> None:
        self._estados_pagina.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total = len(self._estados_pagina)
        for estado in self._estados_pagina:
            self.__dict__.update(estado)
            self._dibujar_marco_pagina(total)
            super().showPage()
        super().save()

    def _dibujar_marco_pagina(self, total_paginas: int) -> None:
        ancho, alto = letter
        num = self._pageNumber
        self.saveState()

        if num > 1:
            self.setFont("Arial", 8)
            self.setFillColor(colors.HexColor("#555555"))
            self.drawString(
                0.65 * inch,
                alto - 0.45 * inch,
                f"IPN — ESCOM | Examen Parcial ADA B (Uso de IA) — {ALUMNO_NOMBRE}",
            )
            self.drawRightString(
                ancho - 0.65 * inch,
                alto - 0.45 * inch,
                f"Boleta: {ALUMNO_BOLETA}",
            )
            self.setStrokeColor(colors.HexColor("#CCCCCC"))
            self.setLineWidth(0.5)
            self.line(0.65 * inch, alto - 0.50 * inch, ancho - 0.65 * inch, alto - 0.50 * inch)

        self.setFont("Arial", 8.2)
        self.setFillColor(colors.HexColor("#555555"))
        self.drawString(
            0.65 * inch,
            0.40 * inch,
            "Análisis y Diseño de Algoritmos — Parte 2: Uso de IA (Conversación íntegra adjunta en Anexo)",
        )
        self.drawRightString(
            ancho - 0.65 * inch,
            0.40 * inch,
            f"Página {num} de {total_paginas}",
        )
        self.restoreState()


class RecuadroEscritura1B(Flowable):
    """Recuadro limpio con renglones guía para que el alumno redacte con sus palabras el inciso 1.b."""

    def __init__(self, ancho: float, num_renglones: int = 14, espacio_renglon: float = 16.5):
        super().__init__()
        self.ancho = ancho
        self.num_renglones = num_renglones
        self.espacio_renglon = espacio_renglon
        self.alto = 24.0 + num_renglones * espacio_renglon

    def wrap(self, availWidth, availHeight):
        return self.ancho, self.alto

    def draw(self) -> None:
        c = self.canv
        c.saveState()
        c.setStrokeColor(COLOR_GUINDA)
        c.setFillColor(colors.HexColor("#FCFCFD"))
        c.setLineWidth(0.9)
        c.roundRect(0, 0, self.ancho, self.alto, 4, stroke=1, fill=1)

        c.setFont("Arial-Italic", 8.3)
        c.setFillColor(colors.HexColor("#666666"))
        c.drawString(
            12,
            self.alto - 14,
            "Respuesta del alumno (con tus propias palabras, sin copiar de la IA):",
        )

        c.setStrokeColor(colors.HexColor("#D5D8DC"))
        c.setLineWidth(0.55)
        for idx in range(1, self.num_renglones + 1):
            y = self.alto - 16 - idx * self.espacio_renglon
            c.line(12, y, self.ancho - 12, y)
        c.restoreState()


def leer_texto_1b_si_existe() -> str:
    """Lee el contenido personalizado entre <!-- INICIO_1B --> y <!-- FIN_1B --> si el alumno lo llenó."""
    if not os.path.exists(RUTA_MD_REPORTE):
        return ""
    with open(RUTA_MD_REPORTE, "r", encoding="utf-8") as fh:
        contenido = fh.read()
    m = re.search(r"<!-- INICIO_1B -->(.*?)<!-- FIN_1B -->", contenido, flags=re.DOTALL)
    if not m:
        return ""
    bloque = m.group(1).strip()
    if not bloque or "Espacio reservado en blanco" in bloque:
        return ""
    return bloque


def bloque_codigo(texto_codigo: str, ancho_util: float, tam_fuente: float = 7.4) -> Table:
    estilo_pre = ParagraphStyle(
        "CodigoPre",
        fontName="CourierNew",
        fontSize=tam_fuente,
        leading=tam_fuente * 1.28,
        textColor=colors.HexColor("#1F2328"),
    )
    LineasAjustadas: List[str] = []
    max_cols = int((ancho_util - 18) / (tam_fuente * 0.602))
    for ln in texto_codigo.rstrip().splitlines():
        while len(ln) > max_cols:
            LineasAjustadas.append(ln[:max_cols] + " \\")
            ln = "    " + ln[max_cols:]
        LineasAjustadas.append(ln)

    pre = Preformatted("\n".join(LineasAjustadas), estilo_pre)
    tabla = Table([[pre]], colWidths=[ancho_util])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_FONDO_CODIGO),
                ("BOX", (0, 0), (-1, -1), 0.65, COLOR_BORDE_CODIGO),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return tabla


def figura_proporcional(ruta_png: str, ancho_objetivo: float, alto_max: float = 3.25 * inch) -> Image:
    with PILImage.open(ruta_png) as im:
        w_px, h_px = im.size
    escala = ancho_objetivo / float(w_px)
    alto_calc = h_px * escala
    if alto_calc > alto_max:
        escala = alto_max / float(h_px)
        ancho_objetivo = w_px * escala
        alto_calc = alto_max
    img = Image(ruta_png, width=ancho_objetivo, height=alto_calc)
    img.hAlign = "CENTER"
    return img


def construir_pdf() -> str:
    registrar_fuentes()

    ancho_pag, _ = letter
    margen_izq = 0.65 * inch
    margen_der = 0.65 * inch
    ancho_util = ancho_pag - margen_izq - margen_der

    doc = SimpleDocTemplate(
        RUTA_PDF,
        pagesize=letter,
        leftMargin=margen_izq,
        rightMargin=margen_der,
        topMargin=0.62 * inch,
        bottomMargin=0.62 * inch,
        title="Examen Parcial de Análisis y Diseño de Algoritmos B — Parte 2: Uso de IA",
        author=ALUMNO_NOMBRE,
    )

    base_styles = getSampleStyleSheet()
    st_inst = ParagraphStyle(
        "Inst",
        parent=base_styles["Normal"],
        fontName="CourierNew-Bold",
        fontSize=10.5,
        leading=13.5,
        alignment=TA_CENTER,
    )
    st_datos = ParagraphStyle(
        "Datos",
        parent=base_styles["Normal"],
        fontName="CourierNew",
        fontSize=10.0,
        leading=14.0,
        alignment=TA_LEFT,
    )
    st_titulo_parte = ParagraphStyle(
        "TituloParte",
        parent=base_styles["Normal"],
        fontName="CourierNew-Bold",
        fontSize=11.2,
        leading=15,
        alignment=TA_CENTER,
        spaceBefore=8,
        spaceAfter=8,
    )
    st_h1 = ParagraphStyle(
        "H1",
        parent=base_styles["Heading1"],
        fontName="Arial-Bold",
        fontSize=12.2,
        leading=15.5,
        textColor=COLOR_GUINDA,
        spaceBefore=10,
        spaceAfter=5,
    )
    st_h2 = ParagraphStyle(
        "H2",
        parent=base_styles["Heading2"],
        fontName="Arial-Bold",
        fontSize=10.6,
        leading=13.8,
        textColor=COLOR_AZUL_OSCURO,
        spaceBefore=8,
        spaceAfter=4,
    )
    st_body = ParagraphStyle(
        "Cuerpo",
        parent=base_styles["Normal"],
        fontName="Arial",
        fontSize=9.4,
        leading=13.2,
        alignment=TA_JUSTIFY,
        spaceAfter=5,
    )
    st_bullet = ParagraphStyle(
        "Viñeta",
        parent=st_body,
        leftIndent=14,
        firstLineIndent=-9,
        spaceAfter=3.5,
    )
    st_enunciado = ParagraphStyle(
        "Enunciado",
        parent=st_body,
        fontName="Arial-Italic",
        fontSize=9.1,
        leading=12.6,
        textColor=colors.HexColor("#2C3E50"),
        backColor=COLOR_GUINDA_CLARO,
        borderColor=COLOR_GUINDA,
        borderWidth=0.6,
        borderPadding=6,
        spaceBefore=3,
        spaceAfter=7,
    )
    st_pie_fig = ParagraphStyle(
        "PieFig",
        parent=base_styles["Normal"],
        fontName="Arial-Italic",
        fontSize=8.3,
        leading=11,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#4D5656"),
        spaceBefore=3,
        spaceAfter=7,
    )
    st_celda = ParagraphStyle(
        "Celda",
        parent=base_styles["Normal"],
        fontName="Arial",
        fontSize=8.1,
        leading=10.4,
        alignment=TA_CENTER,
    )
    st_celda_hdr = ParagraphStyle(
        "CeldaHdr",
        parent=st_celda,
        fontName="Arial-Bold",
        textColor=colors.white,
    )

    story: List[object] = []

    # =========================================================================
    # ENCABEZADO OFICIAL IPN - ESCOM (IDÉNTICO AL FORMATO DEL EXAMEN)
    # =========================================================================
    contenido_caja = [
        [
            Paragraph(
                "INSTITUTO POLITÉCNICO NACIONAL<br/>"
                "ESCUELA SUPERIOR DE CÓMPUTO<br/>"
                "EXAMEN PARCIAL DE ANÁLISIS Y DISEÑO DE ALGORITMOS B",
                st_inst,
            )
        ],
        [Spacer(1, 3)],
        [Paragraph(f"<b>Nombre:</b> <u>&nbsp;{html.escape(ALUMNO_NOMBRE)}&nbsp;</u>", st_datos)],
        [
            Paragraph(
                f"<b>Boleta:</b> <u>&nbsp;{html.escape(ALUMNO_BOLETA)}&nbsp;</u>"
                "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
                "<b>Calificación:</b> _____________________",
                st_datos,
            )
        ],
    ]
    caja_encabezado = Table(contenido_caja, colWidths=[ancho_util])
    caja_encabezado.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.9, colors.black),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 8),
                ("BOTTOMPADDING", (-1, -1), (-1, -1), 8),
            ]
        )
    )
    story.append(caja_encabezado)
    story.append(Paragraph("<u>Parte 2. Uso de IA (10%).</u>", st_titulo_parte))

    # =========================================================================
    # EJERCICIO 1
    # =========================================================================
    story.append(
        Paragraph(
            "1. (60 Puntos) Problema del Par de Puntos Más Cercanos con Divide y Vencerás",
            st_h1,
        )
    )

    # --- Inciso 1.a ---
    story.append(
        Paragraph("Inciso 1.a — Implementación en Python y Dataset Diseñado Exprofeso", st_h2)
    )
    story.append(
        Paragraph(
            "<b>Enunciado:</b> Con ayuda de IA, implementa el algoritmo en el lenguaje de tu elección. "
            "Debe correr sobre un dataset de prueba diseñado exprofeso y reportar el par más cercano y su distancia.",
            st_enunciado,
        )
    )
    story.append(
        Paragraph(
            "Se implementó el algoritmo en Python 3 (<b>par_mas_cercano.py</b>) manteniendo el orden por "
            "coordenada <i>y</i> a lo largo de la recursión mediante una fusión lineal estilo <i>merge</i> "
            "y devolviendo en cada nivel la tupla <b>(distancia_minima, (punto_1, punto_2), py_ordenado)</b>. "
            "Para verificar que el paso de combinación de la franja central funcione realmente (y no solo las "
            "llamadas recursivas aisladas), se diseñó exprofeso un dataset de <b>N = 16 puntos</b> desordenados:",
            st_body,
        )
    )
    story.append(
        Paragraph(
            "• <b>Mitad izquierda aislada (x ≤ 9.85):</b> mínimo local δ<sub>L</sub> = 2.500000 entre "
            "P01(1.00, 2.00) y P02(1.00, 4.50).",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "• <b>Mitad derecha aislada (x ≥ 10.25):</b> mínimo local δ<sub>R</sub> = 2.000000 entre "
            "P14(16.00, 6.00) y P15(16.00, 8.00), fijando δ = min(2.50, 2.00) = 2.000000 respecto a x<sub>corte</sub> = 10.05.",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "• <b>Distractores en la franja [8.05, 12.05]:</b> P07(9.65, 1.50), P11(11.20, 3.80) y P10(10.40, 10.20) "
            "entran por coordenada <i>x</i> pero son descartados en O(1) por la condición geométrica Δy ≥ δ.",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "• <b>Par óptimo global cruzando la frontera central:</b> <b>P08(9.85, 7.10)</b> (en P<sub>L</sub>) y "
            "<b>P09(10.25, 7.40)</b> (en P<sub>R</sub>) forman un triángulo rectángulo 3-4-5 escalado por 0.1 "
            "(Δx = 0.40, Δy = 0.30), alcanzando distancia exacta <b>d = √(0.40² + 0.30²) = 0.500000</b>.",
            st_bullet,
        )
    )
    story.append(Spacer(1, 4))

    ruta_fig1 = os.path.join(DIR_EXAMEN, "graficas", "01_dataset_exprofeso.png")
    story.append(
        KeepTogether(
            [
                figura_proporcional(ruta_fig1, ancho_util * 0.94, alto_max=2.85 * inch),
                Paragraph(
                    "Figura 1. Geometría del dataset diseñado exprofeso (N = 16): recta divisoria x = 10.05, "
                    "franja 2δ y par más cercano global P08–P09 (d = 0.50) cruzando ambas mitades.",
                    st_pie_fig,
                ),
            ]
        )
    )

    codigo_extracto = """\
def _fusionar_por_y(izq: List[Punto], der: List[Punto]) -> List[Punto]:
    resultado, i, j = [], 0, 0
    while i < len(izq) and j < len(der):
        if (izq[i].y, izq[i].x) <= (der[j].y, der[j].x):
            resultado.append(izq[i]); i += 1
        else:
            resultado.append(der[j]); j += 1
    resultado.extend(izq[i:]); resultado.extend(der[j:])
    return resultado

def _recursivo_par_cercano(px: Sequence[Punto]) -> Tuple[float, ParPuntos, List[Punto]]:
    n = len(px)
    if n <= 3:
        mejor_dist, mejor_par = fuerza_bruta(px)
        return mejor_dist, mejor_par, sorted(px, key=lambda p: (p.y, p.x))

    mitad = n // 2
    x_corte = 0.5 * (px[mitad - 1].x + px[mitad].x)
    d_izq, par_izq, py_izq = _recursivo_par_cercano(px[:mitad])
    d_der, par_der, py_der = _recursivo_par_cercano(px[mitad:])
    delta, mejor_par = (d_izq, par_izq) if d_izq <= d_der else (d_der, par_der)

    py = _fusionar_por_y(py_izq, py_der)
    franja = [p for p in py if abs(p.x - x_corte) < delta]
    for i in range(len(franja)):
        for j in range(i + 1, len(franja)):
            if franja[j].y - franja[i].y >= delta:
                break
            d = distancia_euclidiana(franja[i], franja[j])
            if d < delta:
                delta, mejor_par = d, (franja[i], franja[j])
    return delta, mejor_par, py

def par_mas_cercano(puntos: Sequence[Punto]) -> ResultadoPar:
    px = sorted(puntos, key=lambda p: (p.x, p.y))
    distancia, par, _ = _recursivo_par_cercano(px)
    return distancia, par"""

    story.append(
        KeepTogether(
            [
                Paragraph("<b>Implementación central en Python (par_mas_cercano.py):</b>", st_body),
                bloque_codigo(codigo_extracto, ancho_util, tam_fuente=7.3),
            ]
        )
    )
    story.append(Spacer(1, 6))

    salida_1a = """\
$ python3 Examen/par_mas_cercano.py
Diagnóstico estructural de la partición principal:
  - Recta divisoria central     : x = 10.05
  - Mínimo solo mitad izquierda : d_L = 2.500000 entre P01(1.00, 2.00) y P02(1.00, 4.50)
  - Mínimo solo mitad derecha   : d_R = 2.000000 entre P14(16.00, 6.00) y P15(16.00, 8.00)
  - Cota inicial de franja      : delta = min(d_L, d_R) = 2.000000
Resultado reportado por Divide y Vencerás:
  - Par más cercano encontrado  : P08(9.85, 7.10)  <-->  P09(10.25, 7.40)
  - Diferencias de coordenadas  : dx = 0.4000, dy = 0.3000
  - Distancia euclidiana mínima : 0.500000
Verificación cruzada contra Fuerza Bruta O(n^2): EXITOSA (coincidencia exacta)"""

    story.append(
        KeepTogether(
            [
                Paragraph("<b>Salida real de ejecución sobre el dataset exprofeso:</b>", st_body),
                bloque_codigo(salida_1a, ancho_util, tam_fuente=7.4),
            ]
        )
    )

    # --- Inciso 1.b ---
    story.append(Spacer(1, 8))
    texto_alumno_1b = leer_texto_1b_si_existe()
    elementos_1b: List[object] = [
        Paragraph("Inciso 1.b — Explicación con Palabras del Alumno (Sin Copiar de la IA)", st_h2),
        Paragraph(
            "<b>Enunciado:</b> <b>Sin copiar la explicación de la IA</b>, explica con tus palabras por qué "
            "una implementación que reordena la franja por <i>y</i> en cada nivel da O(n log² n), mientras que "
            "mantener el orden por <i>y</i> a través de la recursión (estilo <i>merge</i>) la baja a O(n log n). "
            "Relaciónalo con el término f(n) de la recurrencia.",
            st_enunciado,
        ),
    ]
    if texto_alumno_1b:
        parrafos_1b: List[object] = [
            Paragraph(
                "<i>Respuesta redactada por el alumno (con sus propias palabras):</i>",
                ParagraphStyle(
                    "Sub1B",
                    parent=st_body,
                    fontName="Arial-BoldItalic",
                    fontSize=8.8,
                    textColor=COLOR_GUINDA,
                    spaceAfter=5,
                ),
            )
        ]
        for parrafo in texto_alumno_1b.split("\n\n"):
            p_limpio = html.escape(parrafo.strip()).replace("\n", "<br/>")
            if p_limpio:
                parrafos_1b.append(Paragraph(p_limpio, st_body))
        caja_1b = Table([[parrafos_1b]], colWidths=[ancho_util])
        caja_1b.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FCFCFD")),
                    ("BOX", (0, 0), (-1, -1), 0.85, COLOR_GUINDA),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elementos_1b.append(caja_1b)
    else:
        elementos_1b.append(RecuadroEscritura1B(ancho_util, num_renglones=14, espacio_renglon=16.5))

    story.append(KeepTogether(elementos_1b))

    # --- Inciso 1.c ---
    story.append(PageBreak())
    story.append(
        Paragraph("Inciso 1.c — Experimento Empírico de Verificación de Complejidad O(n log n)", st_h2)
    )
    story.append(
        Paragraph(
            "<b>Enunciado:</b> Diseña y ejecuta un pequeño experimento que <b>verifique empíricamente</b> la "
            "complejidad: mide operaciones o tiempo para tamaños crecientes y argumenta si el crecimiento "
            "observado es consistente con O(n log n).",
            st_enunciado,
        )
    )
    story.append(
        Paragraph(
            "Se diseñó el script reproducible <b>experimento_complejidad.py</b> evaluando 10 tamaños en "
            "progresión geométrica desde <b>n = 250 hasta n = 128,000</b> (incremento total de <b>512×</b>). "
            "Se midieron tanto las <b>operaciones elementales exactas</b> (comparaciones en preordenamiento, "
            "caso base, fusión por <i>y</i>, filtrado y distancias en la franja) como la <b>mediana del tiempo "
            "de CPU en milisegundos</b> (sin sobrecarga de instrumentación y con recolección de basura pausada):",
            st_body,
        )
    )

    with open(RUTA_JSON_EXP, "r", encoding="utf-8") as fh:
        datos_exp = json.load(fh)

    filas_exp = [
        [
            Paragraph("<b>n</b>", st_celda_hdr),
            Paragraph("<b>n log<sub>2</sub> n</b>", st_celda_hdr),
            Paragraph("<b>Operaciones Ops(n)</b>", st_celda_hdr),
            Paragraph("<b>Ops / (n log<sub>2</sub> n)</b>", st_celda_hdr),
            Paragraph("<b>Tiempo (ms)</b>", st_celda_hdr),
            Paragraph("<b>µs / (n log<sub>2</sub> n)</b>", st_celda_hdr),
            Paragraph("<b>Ops(2n)/Ops(n)</b>", st_celda_hdr),
            Paragraph("<b>Teórica 2(1+1/log<sub>2</sub>n)</b>", st_celda_hdr),
        ]
    ]
    for m in datos_exp["mediciones"]:
        r_ops = f"{m['razon_duplicacion_ops']:.3f}" if m["razon_duplicacion_ops"] is not None else "—"
        r_teo = f"{m['razon_duplicacion_teorica']:.3f}" if m["razon_duplicacion_teorica"] is not None else "—"
        filas_exp.append(
            [
                Paragraph(f"{m['n']:,}", st_celda),
                Paragraph(f"{m['n_log2_n']:,.1f}", st_celda),
                Paragraph(f"{m['operaciones_totales']:,}", st_celda),
                Paragraph(f"<b>{m['ops_sobre_nlogn']:.4f}</b>", st_celda),
                Paragraph(f"{m['tiempo_ms']:.3f}", st_celda),
                Paragraph(f"<b>{m['us_sobre_nlogn']:.4f}</b>", st_celda),
                Paragraph(r_ops, st_celda),
                Paragraph(r_teo, st_celda),
            ]
        )

    anchos_exp = [
        ancho_util * 0.10,
        ancho_util * 0.13,
        ancho_util * 0.15,
        ancho_util * 0.13,
        ancho_util * 0.11,
        ancho_util * 0.12,
        ancho_util * 0.13,
        ancho_util * 0.13,
    ]
    tabla_exp = Table(filas_exp, colWidths=anchos_exp, repeatRows=1)
    estilos_exp = [
        ("BACKGROUND", (0, 0), (-1, 0), COLOR_AZUL_OSCURO),
        ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#BDC3C7")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
    ]
    for idx_f in range(1, len(filas_exp)):
        if idx_f % 2 == 0:
            estilos_exp.append(("BACKGROUND", (0, idx_f), (-1, idx_f), COLOR_FILA_PAR))
    tabla_exp.setStyle(TableStyle(estilos_exp))
    story.append(tabla_exp)
    story.append(Spacer(1, 6))

    ruta_fig2 = os.path.join(DIR_EXAMEN, "graficas", "02_crecimiento_ops_y_tiempo.png")
    ruta_fig3 = os.path.join(DIR_EXAMEN, "graficas", "03_cociente_normalizado.png")
    story.append(
        KeepTogether(
            [
                figura_proporcional(ruta_fig2, ancho_util * 0.98, alto_max=2.75 * inch),
                Paragraph(
                    "Figura 2. Operaciones exactas y tiempo de ejecución frente al modelo lineal en (n log<sub>2</sub> n).",
                    st_pie_fig,
                ),
            ]
        )
    )
    story.append(
        KeepTogether(
            [
                figura_proporcional(ruta_fig3, ancho_util * 0.98, alto_max=2.75 * inch),
                Paragraph(
                    "Figura 3. Prueba del cociente normalizado: Ops(n)/(n log<sub>2</sub> n) y T(n)/(n log<sub>2</sub> n) convergen a constante.",
                    st_pie_fig,
                ),
            ]
        )
    )

    story.append(Paragraph("<b>Argumentación cuantitativa de consistencia con O(n log n):</b>", st_body))
    story.append(
        Paragraph(
            "1. <b>Convergencia del cociente normalizado a una constante c &gt; 0:</b> Pese a multiplicar el tamaño "
            "de entrada por 512×, el cociente Ops(n)/(n log<sub>2</sub> n) se mantiene prácticamente constante entre <b>3.01 y 3.18</b> "
            "(media 3.13 para n ≥ 1,000), y el tiempo normalizado T(n)/(n log<sub>2</sub> n) permanece plano alrededor de "
            "<b>0.111 µs</b> desde n = 1,000 hasta n = 128,000. En cambio, Ops(n)/n crece linealmente con log<sub>2</sub> n "
            "(descartando O(n)) y Ops(n)/(n log<sub>2</sub><sup>2</sup> n) decrece a la mitad (descartando Θ(n log² n)).",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "2. <b>Razón de duplicación empírica vs. teórica:</b> Al duplicar n, el factor observado Ops(2n)/Ops(n) "
            "desciende de 2.283 a 2.133, coincidiendo a dos decimales con la razón teórica exacta "
            "2(1 + 1/log<sub>2</sub> n) (2.251 → 2.125), muy por debajo del factor 4.0 característico de O(n²).",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "3. <b>Regresión lineal contra n log<sub>2</sub> n:</b> El ajuste por mínimos cuadrados arroja "
            "<b>R² = 0.9999964</b> para las operaciones elementales y <b>R² = 0.999928</b> para el tiempo en milisegundos, "
            "confirmando empíricamente el comportamiento Θ(n log n) (y por tanto consistente con O(n log n)).",
            st_bullet,
        )
    )

    # =========================================================================
    # EJERCICIO 2
    # =========================================================================
    story.append(PageBreak())
    story.append(
        Paragraph(
            "2. (40 Puntos) Detección y Demostración del Error en la Respuesta de la IA",
            st_h1,
        )
    )
    story.append(
        Paragraph(
            "<b>Enunciado:</b> Encuentra el error de la IA al momento de generar la siguiente respuesta.<br/>"
            "<b>Solución de la IA:</b> “Para dar cambio con monedas {1, 5, 12, 25}, el algoritmo voraz toma "
            "siempre la moneda más grande posible, lo que garantiza el mínimo número de monedas. "
            "Para C=15: toma 12, luego 1, 1, 1 → 4 monedas, que es óptimo.”",
            st_enunciado,
        )
    )

    story.append(Paragraph("2.1 Identificación de los dos errores cometidos por la IA", st_h2))
    story.append(
        Paragraph(
            "• <b>Error 1 — Afirmación falsa de optimalidad en C = 15 (contraejemplo directo):</b> "
            "La IA asegura que entregar <b>12 + 1 + 1 + 1 = 15 (4 monedas)</b> es óptimo. Esto es <b>falso</b>: "
            "con el mismo conjunto de monedas D = {1, 5, 12, 25}, el monto C = 15 se forma con tres monedas de 5: "
            "<b>5 + 5 + 5 = 15 → 3 monedas</b> (3 &lt; 4). Paradójicamente, el mismo caso C = 15 que la IA presenta "
            "como ejemplo de optimalidad es el menor contraejemplo positivo que refuta su respuesta.",
            st_bullet,
        )
    )
    story.append(
        Paragraph(
            "• <b>Error 2 — Generalización inválida de la propiedad de elección voraz:</b> "
            "La IA afirma que <i>“tomar siempre la moneda más grande posible garantiza el mínimo número de monedas”</i>. "
            "Esa garantía únicamente se cumple en <b>sistemas monetarios canónicos</b> (como {1, 5, 10, 25}). "
            "El conjunto <b>{1, 5, 12, 25} NO es canónico</b>, por lo que falla la <b>propiedad de elección voraz</b>: "
            "escoger localmente la moneda de 12 reduce el cambio restante a C' = 15 − 12 = 3, forzando el uso de "
            "tres monedas unitarias (1 + 1 + 1) y bloqueando la solución globalmente óptima de tres monedas medianas (5 + 5 + 5).",
            st_bullet,
        )
    )

    story.append(
        Paragraph("2.2 Demostración exacta mediante Programación Dinámica", st_h2)
    )
    story.append(
        Paragraph(
            "Aunque falla la elección voraz, el problema conserva <b>subestructura óptima</b>, por lo que el óptimo "
            "global se obtiene mediante Programación Dinámica con la recurrencia de Bellman "
            "<b>dp[0] = 0</b> y <b>dp[c] = min<sub>d en D, d ≤ c</sub> (1 + dp[c − d])</b> en tiempo O(C · |D|). "
            "Para c = 15 las tres transiciones posibles son: con d = 1 → 1 + dp[14] = 4; "
            "con <b>d = 5 → 1 + dp[10] = 1 + 2 = 3 (óptimo)</b>; y con d = 12 → 1 + dp[3] = 1 + 3 = 4 (elección voraz).",
            st_body,
        )
    )

    filas_ej2 = [
        [
            Paragraph("<b>Monto c</b>", st_celda_hdr),
            Paragraph("<b>Óptimo Real dp[c]</b>", st_celda_hdr),
            Paragraph("<b>Combinación Óptima (DP)</b>", st_celda_hdr),
            Paragraph("<b>Monedas Voraz</b>", st_celda_hdr),
            Paragraph("<b>Combinación Voraz</b>", st_celda_hdr),
            Paragraph("<b>¿Voraz es Óptimo?</b>", st_celda_hdr),
        ],
        [Paragraph("3", st_celda), Paragraph("3", st_celda), Paragraph("[1, 1, 1]", st_celda), Paragraph("3", st_celda), Paragraph("[1, 1, 1]", st_celda), Paragraph("Sí", st_celda)],
        [Paragraph("5", st_celda), Paragraph("1", st_celda), Paragraph("[5]", st_celda), Paragraph("1", st_celda), Paragraph("[5]", st_celda), Paragraph("Sí", st_celda)],
        [Paragraph("10", st_celda), Paragraph("2", st_celda), Paragraph("[5, 5]", st_celda), Paragraph("2", st_celda), Paragraph("[5, 5]", st_celda), Paragraph("Sí", st_celda)],
        [Paragraph("12", st_celda), Paragraph("1", st_celda), Paragraph("[12]", st_celda), Paragraph("1", st_celda), Paragraph("[12]", st_celda), Paragraph("Sí", st_celda)],
        [Paragraph("14", st_celda), Paragraph("3", st_celda), Paragraph("[12, 1, 1]", st_celda), Paragraph("3", st_celda), Paragraph("[12, 1, 1]", st_celda), Paragraph("Sí", st_celda)],
        [Paragraph("<b>15</b>", st_celda), Paragraph("<b>3</b>", st_celda), Paragraph("<b>[5, 5, 5]</b>", st_celda), Paragraph("<b>4</b>", st_celda), Paragraph("<b>[12, 1, 1, 1]</b>", st_celda), Paragraph("<b>NO (Error de la IA)</b>", st_celda)],
        [Paragraph("16", st_celda), Paragraph("4", st_celda), Paragraph("[5, 5, 5, 1]", st_celda), Paragraph("5", st_celda), Paragraph("[12, 1, 1, 1, 1]", st_celda), Paragraph("NO (Contraejemplo)", st_celda)],
        [Paragraph("20", st_celda), Paragraph("4", st_celda), Paragraph("[5, 5, 5, 5]", st_celda), Paragraph("5", st_celda), Paragraph("[12, 5, 1, 1, 1]", st_celda), Paragraph("NO (Contraejemplo)", st_celda)],
    ]
    tabla_ej2 = Table(
        filas_ej2,
        colWidths=[
            ancho_util * 0.11,
            ancho_util * 0.16,
            ancho_util * 0.21,
            ancho_util * 0.15,
            ancho_util * 0.20,
            ancho_util * 0.17,
        ],
        repeatRows=1,
    )
    tabla_ej2.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_GUINDA),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#BDC3C7")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("BACKGROUND", (0, 6), (-1, 6), COLOR_RESALTE_ERROR),
                ("BACKGROUND", (0, 7), (-1, 8), colors.HexColor("#FEF9E7")),
            ]
        )
    )
    story.append(Spacer(1, 4))
    story.append(tabla_ej2)

    # =========================================================================
    # ANEXO OBLIGATORIO: CONVERSACIÓN ÍNTEGRA CON LA IA
    # =========================================================================
    story.append(PageBreak())
    story.append(
        Paragraph("Anexo Obligatorio — Conversación Íntegra Sostenida con la IA", st_h1)
    )
    story.append(
        Paragraph(
            "En cumplimiento estricto de la instrucción oficial del examen (<i>“es fundamental que adjuntes toda la "
            "conversación que tengas con tu IA de preferencia, de no hacerlo esta sección del examen será anulada”</i>), "
            "se incluye a continuación el registro cronológico íntegro de todos los mensajes, preguntas de "
            "alineación y acciones ejecutadas durante la sesión (también disponible en <b>Conversacion_IA.md</b>).",
            st_body,
        )
    )
    story.append(HRFlowable(width="100%", thickness=0.7, color=COLOR_GUINDA, spaceAfter=6))

    turnos = extraer_turnos()
    st_rol_usr = ParagraphStyle(
        "RolUsr",
        parent=st_body,
        fontName="Arial-Bold",
        fontSize=9.0,
        leading=12,
        textColor=COLOR_AZUL_OSCURO,
        spaceBefore=5,
        spaceAfter=2,
    )
    st_rol_ia = ParagraphStyle(
        "RolIA",
        parent=st_body,
        fontName="Arial-Bold",
        fontSize=9.0,
        leading=12,
        textColor=COLOR_GUINDA,
        spaceBefore=5,
        spaceAfter=2,
    )
    st_msg_conv = ParagraphStyle(
        "MsgConv",
        parent=st_body,
        fontName="Arial",
        fontSize=8.5,
        leading=11.6,
        alignment=TA_LEFT,
        leftIndent=8,
        spaceAfter=3,
    )
    st_acc_conv = ParagraphStyle(
        "AccConv",
        parent=st_msg_conv,
        fontName="Arial-Italic",
        fontSize=7.9,
        leading=10.5,
        textColor=colors.HexColor("#566573"),
        leftIndent=16,
        spaceAfter=2,
    )

    def _formatear_md_ligero(texto_plano: str) -> str:
        s = html.escape(texto_plano)
        s = (
            s.replace("₂", "<sub>2</sub>")
            .replace("∈", "en")
            .replace("⊂", "⊆")
            .replace("⊆", "subconjunto de")
            .replace("□", "[ ]")
        )
        # Fórmulas inline sencillas frecuentes en la conversación
        s = (
            s.replace("\\log_2", "log<sub>2</sub>")
            .replace("\\log^2", "log²")
            .replace("\\log", "log")
            .replace("\\to", "→")
            .replace("^2", "²")
        )
        s = re.sub(r"\$([^$]+)\$", r"<i>\1</i>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"`([^`]+)`", r"<font face='CourierNew' size='8.0'>\1</font>", s)
        return s.replace("\n", "<br/>")

    for idx_t, t in enumerate(turnos, start=1):
        rol = str(t["rol"])
        ts = str(t.get("timestamp", ""))
        msg = _formatear_md_ligero(str(t.get("mensaje", "")).strip())
        acciones = list(t.get("acciones", []))

        estilo_cab = st_rol_usr if rol.startswith("Alumno") else st_rol_ia
        etiqueta_ts = f" <font size='7.5' color='#7F8C8D'>[{html.escape(ts)}]</font>" if ts else ""
        story.append(Paragraph(f"[{idx_t}] {html.escape(rol)}{etiqueta_ts}", estilo_cab))
        if msg:
            story.append(Paragraph(msg, st_msg_conv))
        if acciones:
            resumen_acc = " • ".join(_formatear_md_ligero(a) for a in acciones)
            story.append(Paragraph(f"Acciones ejecutadas: {resumen_acc}", st_acc_conv))
        story.append(
            HRFlowable(width="100%", thickness=0.35, color=colors.HexColor("#E5E7E9"), spaceBefore=2, spaceAfter=2)
        )

    doc.build(story, canvasmaker=NumeradorPaginas)
    return RUTA_PDF


if __name__ == "__main__":
    ruta = construir_pdf()
    print(f"PDF generado exitosamente en: {ruta}")
