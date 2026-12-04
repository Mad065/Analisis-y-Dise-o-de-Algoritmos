#!/usr/bin/env python3
"""
Exporta de forma íntegra y legible toda la conversación sostenida con la IA
desde la bitácora oficial de la sesión (`transcript_full.jsonl`) hacia:
  - `Examen/Conversacion_IA.md` (archivo Markdown independiente listo para adjuntar)
  - `Examen/resultados/conversacion_turnos.json` (respaldo estructurado consumido por `generar_pdf.py`)
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List

DIR_EXAMEN = os.path.dirname(os.path.abspath(__file__))
RUTA_TRANSCRIPT_FULL = (
    "/Users/mad0/.gemini/antigravity-cli/brain/"
    "9c320af1-0946-4355-9f2b-231ccce5f88a/.system_generated/logs/transcript_full.jsonl"
)
RUTA_MD = os.path.join(DIR_EXAMEN, "Conversacion_IA.md")
RUTA_JSON = os.path.join(DIR_EXAMEN, "resultados", "conversacion_turnos.json")


def _limpiar_enlaces_markdown(texto: str) -> str:
    """Convierte enlaces [etiqueta](file:///...) a texto legible `[etiqueta]`."""
    return re.sub(r"\[([^\]]+)\]\((?:file|conversation)://[^)]+\)", r"`\1`", texto).strip()


def _extraer_solicitud_usuario(contenido: str) -> str:
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", contenido, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    return contenido.strip()


def _resumir_herramienta(tc: dict) -> str | None:
    nombre = tc.get("name", "")
    args = tc.get("args", {}) or {}

    def _descomillar(val: object) -> str:
        s = str(val)
        if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
            try:
                return json.loads(s)
            except Exception:
                return s.strip('"')
        return s

    if nombre == "read_file":
        ruta = os.path.basename(_descomillar(args.get("Path", "")))
        return f"Lectura de archivo: `{ruta}`"
    if nombre == "write_file":
        ruta = os.path.basename(_descomillar(args.get("Path", "")))
        return f"Creación de archivo: `{ruta}`"
    if nombre == "edit_file":
        ruta = os.path.basename(_descomillar(args.get("Path", "")))
        return f"Edición de archivo: `{ruta}`"
    if nombre == "run_command":
        cmd = _descomillar(args.get("CommandLine", ""))
        resumen = _descomillar(args.get("toolSummary", ""))
        cmd_corto = cmd if len(cmd) <= 85 else cmd[:82] + "..."
        return f"Ejecución en terminal ({resumen}): `{cmd_corto}`"
    return None


def extraer_turnos() -> List[Dict[str, object]]:
    """Extrae la secuencia cronológica completa de mensajes Usuario <-> IA."""
    if not os.path.exists(RUTA_TRANSCRIPT_FULL):
        if os.path.exists(RUTA_JSON):
            with open(RUTA_JSON, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return []

    eventos: List[dict] = []
    with open(RUTA_TRANSCRIPT_FULL, "r", encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if not linea:
                continue
            ev = json.loads(linea)
            si = ev.get("step_index")
            if isinstance(si, int):
                eventos = [e for e in eventos if e.get("step_index", -1) < si]
            eventos.append(ev)

    turnos: List[Dict[str, object]] = []

    for idx, ev in enumerate(eventos):
        tipo = ev.get("type")
        ts = ev.get("created_at", "")

        if tipo == "USER_INPUT":
            texto = _extraer_solicitud_usuario(ev.get("content", ""))
            turnos.append(
                {
                    "rol": "Alumno (José Antonio Martínez Castañón)",
                    "timestamp": ts,
                    "mensaje": texto,
                    "acciones": [],
                }
            )

        elif tipo == "PLANNER_RESPONSE":
            texto = _limpiar_enlaces_markdown(ev.get("content", "") or "")
            # Ignorar marcador interno de cierre automático si aparece
            texto = texto.replace("<!-- GOAL_COMPLETE -->", "").strip()
            tool_calls = ev.get("tool_calls", []) or []

            acciones: List[str] = []
            preguntas_formateadas: List[str] = []
            respuestas_usuario: str | None = None

            for tc in tool_calls:
                if tc.get("name") == "ask_question":
                    raw_q = tc.get("args", {}).get("questions", "[]")
                    try:
                        qs = json.loads(raw_q) if isinstance(raw_q, str) else raw_q
                        if isinstance(qs, str):
                            qs = json.loads(qs)
                    except Exception:
                        qs = []
                    for q_idx, q_obj in enumerate(qs, start=1):
                        opciones = "; ".join(q_obj.get("options", []))
                        preguntas_formateadas.append(
                            f"Pregunta {q_idx}: {q_obj.get('question', '')} [Opciones: {opciones}]"
                        )
                    # Buscar la respuesta inmediata del alumno en el siguiente evento GENERIC
                    if idx + 1 < len(eventos) and eventos[idx + 1].get("type") == "GENERIC":
                        raw_ans = eventos[idx + 1].get("content", "")
                        lineas_ans = [
                            ln.strip()
                            for ln in raw_ans.splitlines()
                            if re.match(r"^A\d+:", ln.strip())
                        ]
                        if lineas_ans:
                            respuestas_usuario = "\n".join(lineas_ans)
                else:
                    res = _resumir_herramienta(tc)
                    if res:
                        acciones.append(res)

            if preguntas_formateadas:
                bloque_q = "\n".join(f"- {p}" for p in preguntas_formateadas)
                texto = f"{texto}\n\n{bloque_q}".strip()

            if texto or acciones:
                # Si el último turno también es de la IA sin texto nuevo intermedio del usuario,
                # podemos consolidar acciones silenciosas con el mensaje previo o añadir turno limpio
                if not texto and turnos and turnos[-1]["rol"] == "Asistente IA":
                    turnos[-1]["acciones"].extend(acciones)
                else:
                    turnos.append(
                        {
                            "rol": "Asistente IA",
                            "timestamp": ts,
                            "mensaje": texto if texto else "(Ejecución de herramientas de verificación)",
                            "acciones": acciones,
                        }
                    )

            if respuestas_usuario:
                turnos.append(
                    {
                        "rol": "Alumno (José Antonio Martínez Castañón)",
                        "timestamp": eventos[idx + 1].get("created_at", ts),
                        "mensaje": respuestas_usuario,
                        "acciones": [],
                    }
                )

    os.makedirs(os.path.dirname(RUTA_JSON), exist_ok=True)
    with open(RUTA_JSON, "w", encoding="utf-8") as fh:
        json.dump(turnos, fh, indent=2, ensure_ascii=False)

    exportar_markdown(turnos)
    return turnos


def exportar_markdown(turnos: List[Dict[str, object]]) -> str:
    lineas: List[str] = [
        "# Anexo Obligatorio — Conversación Completa con la IA",
        "",
        "| Campo | Detalle |",
        "| :--- | :--- |",
        "| **Institución** | IPN — Escuela Superior de Cómputo (ESCOM) |",
        "| **Examen** | Examen Parcial de Análisis y Diseño de Algoritmos B — Parte 2: Uso de IA (10%) |",
        "| **Alumno** | José Antonio Martínez Castañón |",
        "| **Boleta** | `2026630182` |",
        "| **Asistente utilizado** | Antigravity (Google DeepMind) |",
        "",
        "> *Registro cronológico íntegro de la conversación sostenida con la IA (incluyendo prompts del alumno, preguntas de alineación, respuestas de la IA y bitácora de archivos/comandos ejecutados), adjunto en cumplimiento estricto de las instrucciones del examen.*",
        "",
        "---",
        "",
    ]

    for num, t in enumerate(turnos, start=1):
        rol = str(t["rol"])
        ts = str(t.get("timestamp", ""))
        mensaje = str(t.get("mensaje", "")).strip()
        acciones = list(t.get("acciones", []))

        icono = "👤" if rol.startswith("Alumno") else "🤖"
        lineas.append(f"### Intervención {num} — {icono} {rol}")
        if ts:
            lineas.append(f"*Marca de tiempo (UTC): `{ts}`*")
        lineas.append("")
        if mensaje:
            lineas.append(mensaje)
            lineas.append("")
        if acciones:
            lineas.append("**Acciones técnicas ejecutadas en este turno:**")
            for acc in acciones:
                lineas.append(f"- {acc}")
            lineas.append("")
        lineas.append("---")
        lineas.append("")

    with open(RUTA_MD, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lineas))
    return RUTA_MD


if __name__ == "__main__":
    t = extraer_turnos()
    print(f"Conversación exportada ({len(t)} intervenciones) en: {RUTA_MD}")
