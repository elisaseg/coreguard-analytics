"""
app.py
------
Etapa 3 del challenge: exposición del agente como servicio web,
listo para desplegarse en una VM de OCI Compute.

Expone un único endpoint POST /preguntar que recibe una pregunta en
lenguaje natural y devuelve la respuesta generada por CoreGuard Analytics.
No se prioriza la interfaz visual (como sugiere el challenge): esto es
una API mínima, fácil de probar con curl, Postman o una landing simple.
"""
import time
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from agent import build_agent
from logger import log_interaction

app = FastAPI(
    title="CoreGuard Analytics API",
    description="Agente de IA para Riesgo, Cumplimiento y Auditoría (RAG + Análisis de datos)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# El agente se construye una sola vez al arrancar el servicio
# (carga el índice FAISS y prepara las tools).
_executor = None


def get_executor():
    global _executor
    if _executor is None:
        _executor = build_agent()
    return _executor


class Pregunta(BaseModel):
    pregunta: str


@app.get("/")
def home():
    return {
        "servicio": "CoreGuard Analytics",
        "estado": "activo",
        "uso": "POST /preguntar con {'pregunta': '...'}",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/preguntar")
def preguntar(payload: Pregunta):
    executor = get_executor()
    inicio = time.time()
    try:
        resultado = executor.invoke({"input": payload.pregunta})
        duracion = time.time() - inicio
        log_interaction(payload.pregunta, resultado["output"], duracion, canal="api")
        return {"pregunta": payload.pregunta, "respuesta": resultado["output"]}
    except Exception as e:
        duracion = time.time() - inicio
        log_interaction(payload.pregunta, "", duracion, canal="api", error=str(e))
        raise


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=False)
