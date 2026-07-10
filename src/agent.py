"""
agent.py
--------
Etapa 2 del challenge: construcción del agente de IA.

CoreGuard Analytics combina dos herramientas (RAG sobre PDF + análisis
Pandas sobre CSV) usando un agente conversacional de LangChain, con
Gemma como modelo de lenguaje (servido localmente vía Ollama).

Para preguntas compuestas (ej. "¿alguna cuenta Nivel 1 superó el
límite de depósitos según la política?"), el agente decide de forma
autónoma consultar primero la normativa y luego cruzarla con los datos.
"""
import os
from langchain_ollama import ChatOllama
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate

from tools import build_compliance_tool, build_analytics_tool

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma2:9b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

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


def build_agent() -> AgentExecutor:
    llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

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
            resultado = executor.invoke({"input": pregunta})
            print(f"\nCoreGuard: {resultado['output']}\n")
        except Exception as e:
            print(f"\n[Error] {e}\n")


if __name__ == "__main__":
    main()
