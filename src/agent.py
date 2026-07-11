"""
agent.py
--------
Etapa 2 del challenge: construcción del agente de IA.

CoreGuard Analytics combina dos herramientas (RAG sobre PDF + análisis
Pandas sobre CSV) usando un agente conversacional de LangChain.

Soporta dos "motores" de LLM, elegibles con la variable de entorno LLM_PROVIDER:
- "ollama" (default): Gemma servido localmente con Ollama. Ideal para desarrollo
  local con suficiente RAM/GPU.
- "gemini": Gemini de Google vía API (gratis, sin tarjeta de crédito). Ideal para
  desplegar en instancias de nube con poca RAM (ej. OCI Compute Always Free,
  1 GB de RAM), ya que el modelo corre en los servidores de Google, no en la VM.

Para preguntas compuestas (ej. "¿alguna cuenta Nivel 1 superó el
límite de depósitos según la política?"), el agente decide de forma
autónoma consultar primero la normativa y luego cruzarla con los datos.
"""
import os
import time
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate

from tools import build_compliance_tool, build_analytics_tool
from logger import log_interaction

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

# Config para Ollama (uso local)
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma2:9b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# Config para Gemini (uso recomendado en la nube, VMs con poca RAM)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

REACT_PROMPT = PromptTemplate.from_template(
    """Eres CoreGuard Analytics, un agente de IA interno de una Fintech que ayuda a los
equipos de Riesgo, Cumplimiento y Auditoría. Tienes acceso a las siguientes herramientas:

{tools}

Usa SIEMPRE este formato:

Question: la pregunta del usuario
Thought: razona qué necesitas hacer. Si la pregunta mezcla normativa y datos,
    primero consulta la normativa y luego los datos (o viceversa).
Action: el nombre de la herramienta a usar, una de [{tool_names}]
Action Input: la entrada para la herramienta
Observation: el resultado de la herramienta
... (repite Thought/Action/Action Input/Observation cuantas veces sea necesario)
Thought: ya tengo suficiente información para responder
Final Answer: la respuesta final, clara, en español, citando la regla y el dato exacto,
    y proponiendo la acción a seguir cuando aplique.

Comienza.

Question: {input}
{agent_scratchpad}"""
)


def build_llm():
    """Construye el modelo de lenguaje según LLM_PROVIDER."""
    if LLM_PROVIDER == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        if not GOOGLE_API_KEY:
            raise ValueError(
                "Falta configurar la variable de entorno GOOGLE_API_KEY. "
                "Obtén una gratis en https://aistudio.google.com/apikey"
            )
        return ChatGoogleGenerativeAI(
            model=GEMINI_MODEL,
            google_api_key=GOOGLE_API_KEY,
            temperature=0,
        )
    else:
        from langchain_ollama import ChatOllama
        return ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)


def build_agent() -> AgentExecutor:
    llm = build_llm()

    tools = [
        build_compliance_tool(llm),
        build_analytics_tool(llm),
    ]

    agent = create_react_agent(llm, tools, REACT_PROMPT)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=6,
    )
    return executor


def main():
    print("=" * 70)
    print(" CoreGuard Analytics — Agente de Riesgo, Cumplimiento y Auditoría")
    print(f" Motor de LLM: {LLM_PROVIDER}")
    print("=" * 70)
    print("Escribe tu pregunta (o 'salir' para terminar).\n")

    executor = build_agent()

    while True:
        pregunta = input("Tú: ").strip()
        if pregunta.lower() in {"salir", "exit", "quit"}:
            print("Hasta luego 👋")
            break
        if not pregunta:
            continue
        try:
            inicio = time.time()
            resultado = executor.invoke({"input": pregunta})
            duracion = time.time() - inicio
            print(f"\nCoreGuard: {resultado['output']}\n")
            log_interaction(pregunta, resultado["output"], duracion, canal="cli")
        except Exception as e:
            print(f"\n[Error] {e}\n")
            log_interaction(pregunta, "", 0.0, canal="cli", error=str(e))


if __name__ == "__main__":
    main()

