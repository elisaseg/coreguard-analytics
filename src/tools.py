"""
tools.py
--------
Define las dos "herramientas" (Tools) que el agente CoreGuard Analytics
puede invocar de forma autónoma:

1. consultar_politicas: búsqueda semántica (RAG) sobre el PDF de
   cumplimiento/seguridad.
2. analizar_transacciones: ejecución de código Pandas en tiempo real
   sobre el CSV de transacciones.
"""
import os
import pandas as pd
from langchain.tools import Tool
from langchain_experimental.agents.agent_toolkits import create_pandas_dataframe_agent
from langchain_experimental.agents.agent_toolkits.pandas.base import AgentType

from ingest import load_vectorstore

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "transacciones.csv")


def build_compliance_tool(llm):
    """Tool de RAG: busca en el manual de cumplimiento (PDF)."""
    vectorstore = load_vectorstore()
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

    def _consultar_politicas(pregunta: str) -> str:
        docs = retriever.invoke(pregunta)
        contexto = "\n\n---\n\n".join(d.page_content for d in docs)
        prompt = (
            "Eres un asistente de cumplimiento normativo de una Fintech. "
            "Responde la pregunta usando SOLO la información del contexto. "
            "Si el contexto no contiene la respuesta, dilo explícitamente.\n\n"
            f"Contexto:\n{contexto}\n\n"
            f"Pregunta: {pregunta}\n\n"
            "Respuesta (cita el paso/artículo/nivel exacto si aplica):"
        )
        respuesta = llm.invoke(prompt)
        return respuesta.content if hasattr(respuesta, "content") else str(respuesta)

    return Tool(
        name="consultar_politicas",
        func=_consultar_politicas,
        description=(
            "Úsala para responder preguntas sobre POLÍTICAS, NORMATIVA, LÍMITES REGULATORIOS "
            "(por ejemplo límites de depósito en UDIS por nivel de cuenta), protocolos de "
            "seguridad ante intentos fallidos de PIN, protocolo ante fraude, o privacidad de "
            "datos. Recibe una pregunta en texto y devuelve la respuesta basada en el manual "
            "de cumplimiento en PDF."
        ),
    )


def build_analytics_tool(llm):
    """Tool de análisis: agente Pandas sobre el CSV de transacciones."""
    df = pd.read_csv(CSV_PATH)

    pandas_agent = create_pandas_dataframe_agent(
        llm,
        df,
        verbose=True,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        allow_dangerous_code=True,  # requerido por la librería; el entorno de ejecución está aislado
    )

    def _analizar_transacciones(pregunta: str) -> str:
        resultado = pandas_agent.invoke({"input": pregunta})
        return resultado["output"] if isinstance(resultado, dict) else str(resultado)

    return Tool(
        name="analizar_transacciones",
        func=_analizar_transacciones,
        description=(
            "Úsala para responder preguntas sobre DATOS TRANSACCIONALES: montos depositados, "
            "alertas de fraude (fraud_alert), intentos fallidos de PIN (failed_pin_attempts), "
            "estado de cuenta (account_status), nivel de cuenta (account_level) o cualquier "
            "cálculo/filtro sobre el CSV de transacciones. Recibe una pregunta en texto y "
            "ejecuta código Pandas para responderla con datos exactos."
        ),
    )
