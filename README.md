# 🛡️ CoreGuard Analytics

**Agente híbrido de IA para los equipos de Riesgo, Cumplimiento y Auditoría de una Fintech.**

CoreGuard Analytics responde preguntas en lenguaje natural cruzando dos tipos de fuentes:

- 📄 **Documentos no estructurados (PDF)** — manuales de cumplimiento, límites regulatorios de depósitos en UDIS y protocolos de ciberseguridad — mediante **RAG (Retrieval-Augmented Generation)**.
- 📊 **Datos estructurados (CSV)** — transacciones, alertas de fraude, intentos fallidos de PIN — mediante **análisis autónomo con Pandas**.

Cuando una pregunta mezcla ambas fuentes (ej. *"¿alguna cuenta Nivel 1 superó el límite de depósitos según nuestra política?"*), el agente decide de forma autónoma consultar primero la normativa y luego cruzarla con los datos reales, entregando un diagnóstico y la acción a seguir.

---

## 🏗️ Arquitectura

```
                    ┌─────────────────────────────────┐
                    │   Usuario (lenguaje natural,     │
                    │   vía Streamlit, API o CLI)      │
                    └────────────────┬─────────────────┘
                                     │
                         ┌───────────▼────────────┐
                         │   Agente Orquestador    │
                         │  (LangChain ReAct Agent)│
                         │  LLM: Gemma (Ollama,    │
                         │  local) o Gemini (nube) │
                         └─────┬──────────────┬────┘
                               │              │
                 ┌─────────────▼───┐   ┌──────▼─────────────┐
                 │ Tool 1:         │   │ Tool 2:             │
                 │ consultar_      │   │ analizar_           │
                 │ politicas (RAG) │   │ transacciones       │
                 │                 │   │ (Pandas Agent)      │
                 │ PyPDFLoader →   │   │                     │
                 │ chunks → FAISS  │   │ pandas.DataFrame ←  │
                 │ (HF embeddings) │   │ transacciones.csv   │
                 └─────────┬───────┘   └──────────┬──────────┘
                           │                       │
                 ┌─────────▼───────┐    ┌──────────▼──────────┐
                 │ politicas_      │    │ transacciones.csv    │
                 │ cumplimiento.pdf│    │ (300 filas, 40       │
                 │                 │    │  cuentas simuladas)  │
                 └─────────────────┘    └──────────────────────┘
                               │
                     ┌─────────▼──────────┐
                     │ logs/               │
                     │ interacciones.jsonl │
                     │ (trazabilidad)       │
                     └─────────────────────┘
```

**Flujo de una consulta compuesta:**
1. El usuario pregunta en lenguaje natural (vía la interfaz de Streamlit, `POST /preguntar`, o CLI).
2. El agente (ReAct) razona qué herramienta necesita primero.
3. `consultar_politicas` busca el fragmento relevante del PDF (embeddings + FAISS) y responde citando la regla exacta, o indica explícitamente si no encuentra la información.
4. `analizar_transacciones` escribe y ejecuta código Pandas sobre el CSV para obtener el dato exacto.
5. El agente combina ambos resultados en un diagnóstico final con la acción recomendada.
6. Cada interacción (pregunta, respuesta, tiempo de respuesta) se registra en `logs/interacciones.jsonl` para trazabilidad y auditoría.

## 🛠️ Stack tecnológico

| Componente | Tecnología |
|---|---|
| Orquestador | LangChain (`create_react_agent` + `AgentExecutor`) |
| LLM (local) | Gemma 2 servido con **Ollama** — desarrollo local |
| LLM (nube) | **Gemini 2.0 Flash** (Google, API gratuita) — recomendado en VMs con poca RAM |
| Ingesta PDF | `PyPDFLoader` (pypdf) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (HuggingFace, local) |
| Vector store | FAISS |
| Análisis de datos | `create_pandas_dataframe_agent` (langchain-experimental) sobre Pandas |
| Interfaz | Streamlit (chat) + API FastAPI/Uvicorn |
| Trazabilidad | Logging propio en JSON Lines (`logs/interacciones.jsonl`) |
| Infraestructura | Oracle Cloud Infrastructure — OCI Compute (+ Object Storage) |

## 📂 Estructura del repositorio

```
coreguard-analytics/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── politicas_cumplimiento.pdf      # Documento PDF (fuente RAG)
│   ├── transacciones.csv               # Datos estructurados (fuente Pandas)
│   ├── generar_pdf_politicas.py        # Script que generó el PDF
│   └── generar_csv_transacciones.py    # Script que generó el CSV simulado
├── src/
│   ├── ingest.py         # Etapa 1: procesamiento del PDF -> índice FAISS
│   ├── tools.py          # Definición de las 2 tools (RAG + Pandas)
│   ├── agent.py          # Etapa 2: agente ReAct (CLI incluida, soporta Ollama y Gemini)
│   ├── app.py            # Etapa 3: API FastAPI para exponer el agente
│   ├── streamlit_app.py  # Interfaz de chat simple (Streamlit)
│   └── logger.py         # Registro de ejecución: logs en logs/interacciones.jsonl
├── logs/                 # (generado en tiempo de ejecución, no versionado)
│   └── interacciones.jsonl
├── deploy/
│   ├── setup_oci.sh          # Script de instalación en OCI Compute
│   └── coreguard.service     # Servicio systemd para correr 24/7
└── docs/
    └── CoreGuard_Colab.ipynb # Notebook para prototipar en Google Colab
```

## ▶️ Ejecución local

> **Nota:** este proyecto requiere **Python 3.11** (LangChain aún no es 100% compatible con versiones más nuevas como 3.13/3.14). Si tu compu tiene una versión distinta instalada, puedes tener ambas a la vez usando `py -3.11` (Windows) al crear el entorno virtual.

```bash
git clone https://github.com/<tu_usuario>/coreguard-analytics.git
cd coreguard-analytics

py -3.11 -m venv venv                 # Windows. En Mac/Linux: python3.11 -m venv venv
venv\Scripts\activate.bat             # Windows (cmd). En Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

# 1. Instalar Ollama (https://ollama.com/download) y descargar Gemma
ollama pull gemma2:2b

# 2. Levantar Ollama (si tu GPU da problemas -0xc0000005 o similar-, fuerza modo CPU)
set OLLAMA_LLM_LIBRARY=cpu
set OLLAMA_KEEP_ALIVE=-1
ollama serve

# 3. En otra terminal: construir el índice RAG a partir del PDF
cd src
python ingest.py

# 4a. Probar el agente por consola (CLI)
python agent.py

# 4b. O levantar la interfaz de chat (Streamlit) -- recomendada para demos
streamlit run streamlit_app.py

# 4c. O levantar la API
uvicorn app:app --host 0.0.0.0 --port 8000
```

> **Nota sobre velocidad:** en modo CPU, cada pregunta puede tardar 1-3 minutos dependiendo de tu hardware. Si tu GPU es compatible con Ollama sin errores, puedes omitir las variables `OLLAMA_LLM_LIBRARY` y `OLLAMA_KEEP_ALIVE` para usar aceleración por GPU y obtener respuestas más rápidas.

### Usando Gemini en vez de Ollama (recomendado para VMs con poca RAM)

En instancias de nube muy pequeñas (ej. OCI Compute Always Free, 1GB de RAM), correr Ollama+Gemma localmente no es viable. El proyecto soporta usar **Gemini** (Google) en su lugar, que corre en los servidores de Google, no en la VM:

```bash
export LLM_PROVIDER=gemini
export GOOGLE_API_KEY=tu_api_key_aqui   # gratis en https://aistudio.google.com/apikey
python agent.py
```
(En Windows cmd: `set LLM_PROVIDER=gemini` y `set GOOGLE_API_KEY=...`)

Probar la API:
```bash
curl -X POST http://localhost:8000/preguntar \
  -H "Content-Type: application/json" \
  -d '{"pregunta": "¿Cuántas cuentas tienen una alerta de fraude activa?"}'
```

## 💬 Ejemplos de preguntas y respuestas

**Pregunta:** *"¿Cuál es el límite mensual de depósitos en UDIS para una cuenta Nivel 1?"*
> **CoreGuard:** Según el manual de cumplimiento (Paso 3: Límites Regulatorios de Depósito en UDIS), el límite mensual de depósitos en UDIS para una cuenta Nivel 1 es de 3,000 UDIS.

**Pregunta:** *"¿Cuál es el protocolo a seguir si se detecta una alerta de fraude confirmada?"*
> **CoreGuard:** El protocolo a seguir ante una alerta de fraude confirmada es congelar temporalmente la cuenta, notificar al usuario, documentar el caso y, si se confirma el fraude, bloquear la cuenta e informar a la UIF si el monto supera las 50,000 UDIS acumuladas en el mes.

**Pregunta:** *"¿Cuál es el protocolo ante intentos fallidos de PIN?"*
> **CoreGuard:** El protocolo ante intentos fallidos de PIN establece que después de 3 intentos consecutivos en un lapso de 15 minutos, el sistema bloqueará temporalmente la tarjeta o cuenta (estado = 'BLOQUEO_TEMPORAL'), notificará al titular por push y SMS, y solicitará verificación de identidad para desbloquearla. Si se registran 5 intentos fallidos o más en 24 horas, el estado escalará a 'BLOQUEO_DEFINITIVO' y el caso será turnado al equipo de Ciberseguridad.

**Pregunta:** *"Agrupa las transacciones por account_id, filtra solo cuentas de Nivel 1, suma el amount_udis de cada una, y dime cuáles cuentas individuales superaron 3000 UDIS"*
> **CoreGuard:** Las cuentas que superaron los 3000 UDIS son: ACC-1002, ACC-1005, ACC-1006, ACC-1007, ACC-1009, ACC-1013, ACC-1016, ACC-1017, ACC-1018, ACC-1019, ACC-1020, ACC-1023, ACC-1025, ACC-1031 y ACC-1035. Se recomienda revisar estas cuentas para verificar el origen de los fondos y asegurar el cumplimiento con las políticas internas.

**Pregunta:** *"¿Cuántas cuentas tienen una alerta de fraude activa?"*
> **CoreGuard:** Hay 16 cuentas con una alerta de fraude activa. Se recomienda revisar las transacciones de estas cuentas para determinar la naturaleza del fraude y tomar medidas correctivas según el protocolo establecido en el manual de cumplimiento.

## ☁️ Despliegue en OCI (Compute + Object Storage)

Este proyecto usa dos servicios del ecosistema de OCI (cumpliendo el requisito de "al menos un servicio de OCI"):

- **OCI Compute** (`VM.Standard.E2.1.Micro`, Always Free, sin necesidad de actualizar la cuenta) — aquí corre la API/interfaz del agente.
- **OCI Object Storage** — aquí se guardan el PDF y el CSV originales.

> **Sobre el LLM en la nube:** la VM gratuita `E2.1.Micro` tiene solo 1GB de RAM, insuficiente para correr Ollama+Gemma. Por eso, para el despliegue en OCI se usa **Gemini** (`LLM_PROVIDER=gemini`), que corre en los servidores de Google — la VM de Oracle solo necesita fuerza para el índice RAG y la API, que sí caben en 1GB.

### Pasos

1. Sube `politicas_cumplimiento.pdf` y `transacciones.csv` a un bucket de **OCI Object Storage** (Storage → Buckets → Create Bucket → Upload).
2. Crea una instancia **Compute** gratuita: shape `VM.Standard.E2.1.Micro`, imagen Ubuntu 22.04.
3. Abre el puerto **8501** (Streamlit) o **8000** (API) en la lista de seguridad de la subred (Security List / Network Security Group).
4. Conéctate por SSH y clona el repositorio.
5. Configura las variables de entorno para usar Gemini:
   ```bash
   export LLM_PROVIDER=gemini
   export GOOGLE_API_KEY=tu_api_key_aqui
   ```
6. Ejecuta el script de instalación:
   ```bash
   cd coreguard-analytics/deploy
   chmod +x setup_oci.sh
   ./setup_oci.sh
   ```
7. Levanta la interfaz de Streamlit (más fácil de mostrar en un video/captura de evidencia):
   ```bash
   cd ../src
   nohup venv/bin/streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 > ../coreguard.log 2>&1 &
   ```
8. Verifica el acceso público en `http://<IP_PUBLICA_OCI>:8501`
8. Verifica el acceso público en `http://<IP_PUBLICA_OCI>:8501`

> 📸 **Captura de la aplicación funcionando en OCI:** *(agregar aquí el screenshot o video una vez desplegado — requisito del Paso 8 del challenge: "Registrar ejecución del proyecto")*

## 📋 Registro de ejecución (trazabilidad)

Cada interacción con el agente (CLI, API o Streamlit) queda registrada en `logs/interacciones.jsonl`, un archivo con un objeto JSON por línea que incluye: timestamp, canal, pregunta, respuesta, tiempo de respuesta y errores (si los hubo). También se registra el feedback (👍/👎) dado desde la interfaz de Streamlit. Esto permite auditar qué se preguntó, verificar tiempos de respuesta y detectar preguntas mal resueltas con el tiempo.

## 🧪 Prototipado rápido en Google Colab

Ver [`docs/CoreGuard_Colab.ipynb`](docs/CoreGuard_Colab.ipynb): instala Ollama dentro de Colab, construye el índice RAG y prueba el agente con las preguntas de ejemplo, sin necesidad de configurar nada localmente.

## 📌 Notas de diseño

- Se priorizó la **funcionalidad del agente** sobre el diseño visual: la interfaz de Streamlit es simple y funcional (chat + historial + feedback), sin buscar un diseño elaborado; la API sigue disponible para integraciones o pruebas con `curl`.
- El PDF y el CSV son **datos simulados** generados con los scripts en `data/`, pensados para representar un caso realista de Fintech sin exponer información sensible real.
- `allow_dangerous_code=True` en el agente Pandas es un requisito de la librería `langchain-experimental`: el código generado se ejecuta en el entorno aislado del servidor, nunca en el cliente.

## 📜 Licencia

Proyecto educativo desarrollado para el challenge de becas de Alura/Oracle One LATAM.
