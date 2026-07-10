"""
logger.py
---------
Módulo de trazabilidad (Paso 8 del challenge: "Registrar ejecución del
proyecto"). Cada interacción con el agente (pregunta, respuesta, canal,
tiempo de respuesta y errores) se guarda en un archivo JSON Lines, lo
que permite auditar qué se preguntó, qué se respondió y detectar
problemas de calidad o rendimiento con el tiempo.

Un archivo JSON Lines (.jsonl) guarda un objeto JSON por línea, lo que
lo hace fácil de leer, filtrar o cargar en Pandas para análisis
posterior (ej. tasa de errores, tiempo de respuesta promedio, preguntas
más frecuentes).
"""
import json
import os
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOG_DIR, "interacciones.jsonl")


def log_interaction(pregunta: str, respuesta: str, tiempo_respuesta_seg: float,
                     canal: str = "cli", error: str | None = None) -> None:
    """Agrega una línea al log de interacciones."""
    os.makedirs(LOG_DIR, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "canal": canal,  # "cli", "api" o "streamlit"
        "pregunta": pregunta,
        "respuesta": respuesta,
        "tiempo_respuesta_seg": round(tiempo_respuesta_seg, 2),
        "error": error,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log_feedback(pregunta: str, respuesta: str, feedback: str, canal: str = "streamlit") -> None:
    """Registra retroalimentación (positiva/negativa) del usuario sobre una respuesta."""
    os.makedirs(LOG_DIR, exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tipo": "feedback",
        "canal": canal,
        "pregunta": pregunta,
        "respuesta": respuesta,
        "feedback": feedback,  # "positivo" o "negativo"
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
