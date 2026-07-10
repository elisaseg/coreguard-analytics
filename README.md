# 🛡️ CoreGuard Analytics

**Agente híbrido de IA para los equipos de Riesgo, Cumplimiento y Auditoría de una Fintech.**

CoreGuard Analytics responde preguntas en lenguaje natural cruzando dos tipos de fuentes:

- 📄 **Documentos no estructurados (PDF)** — manuales de cumplimiento, límites regulatorios de depósitos en UDIS y protocolos de ciberseguridad — mediante **RAG (Retrieval-Augmented Generation)**.
- 📊 **Datos estructurados (CSV)** — transacciones, alertas de fraude, intentos fallidos de PIN — mediante **análisis autónomo con Pandas**.

Cuando una pregunta mezcla ambas fuentes (ej. *"¿alguna cuenta Nivel 1 superó el límite de depósitos según nuestra política?"*), el agente decide de forma autónoma consultar primero la normativa y luego cruzarla con los datos reales, entregando un diagnóstico y la acción a seguir.

---

## 🏗️ Arquitectura

```
                        ┌─────────────────────────┐
                        │   Usuario (lenguaje      │
                        │   natural, vía API/CLI)  │
                        └────────────┬─────────────┘
                                     │
                         ┌───────────▼────────────┐
                         │   Agente Orquestador    │
                         │  (LangChain ReAct Agent)│
                         │      LLM: Gemma         │
                         │    (servido con Ollama) │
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
```

**Flujo de una consulta compuesta:**
1. El usuario pregunta en lenguaje natural (vía `POST /preguntar` o CLI).
2. El agente (ReAct) razona qué herramienta necesita primero.
3. `consultar_politicas` busca el fragmento relevante del PDF (embeddings + FAISS) y responde citando la regla exacta.
4. `analizar_transacciones` escribe y ejecuta código Pandas sobre el CSV para obtener el dato exacto.
5. El agente combina ambos resultados en un diagnóstico final con la acción recomendada.

## 🛠️ Stack tecnológico

| Componente | Tecnología |
|---|---|
| Orquestador | LangChain (`create_react_agent` + `AgentExecutor`) |
| LLM | Gemma 2 (9B) servido localmente con **Ollama** |
| Ingesta PDF | `PyPDFLoader` (pypdf) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` (HuggingFace, local) |
| Vector store | FAISS |
| Análisis de datos | `create_pandas_dataframe_agent` (langchain-experimental) sobre Pandas |
| API | FastAPI + Uvicorn |
| Infraestructura | Oracle Cloud Infrastructure (OCI Compute) |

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
│   ├── ingest.py     # Etapa 1: procesamiento del PDF -> índice FAISS
│   ├── tools.py       # Definición de las 2 tools (RAG + Pandas)
│   ├── agent.py       # Etapa 2: agente ReAct (CLI incluida)
│   └── app.py         # Etapa 3: API FastAPI para exponer el agente
├── deploy/
│   ├── setup_oci.sh          # Script de instalación en OCI Compute
│   └── coreguard.service     # Servicio systemd para correr 24/7
└── docs/
    └── CoreGuard_Colab.ipynb # Notebook para prototipar en Google Colab
```

## ▶️ Ejecución local

> **Nota:** este proyecto requiere **Python 3.11** (no 3.13/3.14) por compatibilidad con LangChain. Si tienes una versión más nueva instalada, puedes tener ambas a la vez usando `py -3.11` en vez de `python` al crear el entorno virtual.

```bash
git clone https://github.com/<tu_usuario>/coreguard-analytics.git
cd coreguard-analytics

py -3.11 -m venv venv
venv\Scripts\activate.bat        # En Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

# 1. Instalar Ollama (https://ollama.com/download) y descargar Gemma
ollama pull gemma2:2b

# 2. Levantar Ollama en modo CPU (recomendado si tu GPU da problemas)
set OLLAMA_LLM_LIBRARY=cpu
set OLLAMA_KEEP_ALIVE=-1
ollama serve

# 3. En otra terminal: construir el índice RAG a partir del PDF
cd src
python ingest.py

# 4a. Probar el agente por consola (CLI)
python agent.py

# 4b. O levantar la API
uvicorn app:app --host 0.0.0.0 --port 8000
```

> **Nota sobre velocidad:** en modo CPU, cada pregunta puede tardar 1-3 minutos dependiendo de tu hardware. Si tu GPU es compatible con Ollama sin errores, puedes omitir las variables `OLLAMA_LLM_LIBRARY` y `OLLAMA_KEEP_ALIVE` para usar aceleración por GPU y obtener respuestas más rápidas.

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

## ☁️ Despliegue en OCI Compute

1. Crea una instancia gratuita (Always Free) en OCI: shape `VM.Standard.A1.Flex` o `VM.Standard.E2.1.Micro`, imagen Ubuntu 22.04.
2. Abre el puerto **8000** en la lista de seguridad de la subred (Security List / Network Security Group).
3. Conéctate por SSH y clona el repositorio.
4. Ejecuta el script de instalación:
   ```bash
   cd coreguard-analytics/deploy
   chmod +x setup_oci.sh
   ./setup_oci.sh
   ```
5. Para que el servicio quede corriendo permanentemente, instala el servicio `systemd` incluido:
   ```bash
   sudo cp coreguard.service /etc/systemd/system/coreguard.service
   sudo systemctl daemon-reload
   sudo systemctl enable --now coreguard
   ```
6. Verifica el acceso público: `http://<IP_PUBLICA_OCI>:8000`

> 📸 **Captura de la aplicación funcionando en OCI:** *(agregar aquí el screenshot o la URL pública una vez desplegado)*

## 🧪 Prototipado rápido en Google Colab

Ver [`docs/CoreGuard_Colab.ipynb`](docs/CoreGuard_Colab.ipynb): instala Ollama dentro de Colab, construye el índice RAG y prueba el agente con las preguntas de ejemplo, sin necesidad de configurar nada localmente.

## 📌 Notas de diseño

- Se priorizó la **funcionalidad del agente** sobre la interfaz visual: la API expone un único endpoint simple, fácil de probar con `curl`.
- El PDF y el CSV son **datos simulados** generados con los scripts en `data/`, pensados para representar un caso realista de Fintech sin exponer información sensible real.
- `allow_dangerous_code=True` en el agente Pandas es un requisito de la librería `langchain-experimental`: el código generado se ejecuta en el entorno aislado del servidor, nunca en el cliente.

## 📜 Licencia

Proyecto educativo desarrollado para el challenge de becas de Alura/Oracle One LATAM.
