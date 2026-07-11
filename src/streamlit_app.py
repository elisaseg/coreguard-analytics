"""
streamlit_app.py
-----------------
Interfaz de chat simple para CoreGuard Analytics (Paso 6 del challenge:
"Implantación, interfaz y mantenimiento"). No busca ser un diseño
elaborado — solo una interfaz funcional donde el equipo de Riesgo,
Cumplimiento y Auditoría pueda conversar con el agente, ver el
historial de la sesión y dar retroalimentación por respuesta.

Ejecutar con:
    streamlit run streamlit_app.py
"""
import time
import os
import streamlit as st

# En Streamlit Community Cloud, las claves (GOOGLE_API_KEY, LLM_PROVIDER) se configuran
# en Settings > Secrets del dashboard, no como variables de entorno del sistema. Este
# bloque las copia a os.environ ANTES de importar agent.py, que es quien las lee con
# os.getenv() -- así el mismo código funciona igual en local (con `set`/`export`) y en
# Streamlit Cloud (con Secrets).
for _key in ("GOOGLE_API_KEY", "LLM_PROVIDER"):
    if _key in st.secrets:
        os.environ[_key] = st.secrets[_key]

from agent import build_agent
from logger import log_interaction, log_feedback

st.set_page_config(page_title="CoreGuard Analytics", page_icon="🔒", layout="centered")

st.title("🔒 CoreGuard Analytics")
st.caption(
    "Agente de IA para los equipos de Riesgo, Cumplimiento y Auditoría. "
    "Estás conversando con un agente de Inteligencia Artificial, no con una persona."
)


@st.cache_resource(show_spinner="Cargando el agente (índice RAG + herramientas)...")
def get_executor():
    return build_agent()


executor = get_executor()

if "messages" not in st.session_state:
    st.session_state.messages = []
if "feedback_given" not in st.session_state:
    st.session_state.feedback_given = set()

# Mostrar historial de la conversación
for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and i not in st.session_state.feedback_given:
            col1, col2, _ = st.columns([1, 1, 6])
            pregunta_asociada = st.session_state.messages[i - 1]["content"] if i > 0 else ""
            if col1.button("👍", key=f"up_{i}"):
                log_feedback(pregunta_asociada, msg["content"], "positivo")
                st.session_state.feedback_given.add(i)
                st.rerun()
            if col2.button("👎", key=f"down_{i}"):
                log_feedback(pregunta_asociada, msg["content"], "negativo")
                st.session_state.feedback_given.add(i)
                st.rerun()

# Entrada de nueva pregunta
pregunta = st.chat_input("Escribe tu pregunta sobre políticas, límites o transacciones...")

if pregunta:
    st.session_state.messages.append({"role": "user", "content": pregunta})
    with st.chat_message("user"):
        st.markdown(pregunta)

    with st.chat_message("assistant"):
        with st.spinner("Consultando políticas y datos..."):
            inicio = time.time()
            try:
                resultado = executor.invoke({"input": pregunta})
                respuesta = resultado["output"]
                error = None
            except Exception as e:
                respuesta = f"Ocurrió un error al procesar la pregunta: {e}"
                error = str(e)
            duracion = time.time() - inicio
            log_interaction(pregunta, respuesta, duracion, canal="streamlit", error=error)
            st.markdown(respuesta)
            st.caption(f"Tiempo de respuesta: {duracion:.1f}s")

    st.session_state.messages.append({"role": "assistant", "content": respuesta})
    st.rerun()

with st.sidebar:
    st.header("Acerca de CoreGuard")
    st.write(
        "Combina búsqueda semántica (RAG) sobre el manual de cumplimiento en PDF "
        "con análisis autónomo de datos (Pandas) sobre el CSV de transacciones."
    )
    st.write("**Ejemplos de preguntas:**")
    st.markdown(
        "- ¿Cuál es el límite de depósitos en UDIS para Nivel 1?\n"
        "- ¿Cuántas cuentas tienen alerta de fraude?\n"
        "- ¿Qué protocolo sigue ante 5 intentos fallidos de PIN?"
    )
    if st.button("Limpiar conversación"):
        st.session_state.messages = []
        st.session_state.feedback_given = set()
        st.rerun()
