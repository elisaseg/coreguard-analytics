#!/bin/bash
# setup_oci.sh
# -------------
# Script de instalación para una VM de OCI Compute Always Free
# (Ubuntu 22.04, shape VM.Standard.E2.1.Micro -- 1 OCPU, 1GB RAM).
#
# Como esta máquina tiene poca RAM, el LLM usado en la nube es Gemini
# (API de Google, corre en los servidores de Google) en vez de
# Ollama+Gemma (que no cabría en 1GB). Los documentos (PDF y CSV) se
# descargan desde OCI Object Storage en vez de depender solo de la
# copia que viene en el repositorio de GitHub.
#
# Uso:
#   1. Conéctate por SSH a tu instancia OCI.
#   2. Clona el repo: git clone https://github.com/<tu_usuario>/coreguard-analytics.git
#   3. export GOOGLE_API_KEY=tu_api_key_de_gemini
#   4. cd coreguard-analytics/deploy && chmod +x setup_oci.sh && ./setup_oci.sh

set -e

# URLs públicas de los documentos en OCI Object Storage (ajusta si cambian)
PDF_URL="https://objectstorage.mx-queretaro-1.oraclecloud.com/n/axhf4v23jkhu/b/coreguard-documentos/o/docspoliticas_cumplimiento.pdf"
CSV_URL="https://objectstorage.mx-queretaro-1.oraclecloud.com/n/axhf4v23jkhu/b/coreguard-documentos/o/docstransacciones.csv"

if [ -z "$GOOGLE_API_KEY" ]; then
  echo "ADVERTENCIA: no configuraste GOOGLE_API_KEY. Ejecuta:"
  echo "  export GOOGLE_API_KEY=tu_api_key_de_gemini"
  echo "antes de correr este script (gratis en https://aistudio.google.com/apikey)."
  exit 1
fi

echo ">>> Actualizando paquetes del sistema..."
sudo apt-get update -y
sudo apt-get install -y python3-pip python3-venv git curl

echo ">>> Creando entorno virtual de Python..."
cd ..
python3 -m venv venv
source venv/bin/activate

echo ">>> Instalando dependencias de Python..."
pip install --upgrade pip
pip install -r requirements.txt

echo ">>> Descargando documentos desde OCI Object Storage..."
curl -fsSL "$PDF_URL" -o data/politicas_cumplimiento.pdf
curl -fsSL "$CSV_URL" -o data/transacciones.csv

echo ">>> Construyendo el índice vectorial (RAG) a partir del PDF..."
cd src
python3 ingest.py

echo ">>> Configurando variables de entorno para usar Gemini..."
export LLM_PROVIDER=gemini
echo "export LLM_PROVIDER=gemini" >> ~/.bashrc
echo "export GOOGLE_API_KEY=$GOOGLE_API_KEY" >> ~/.bashrc

echo ""
echo ">>> Instalación lista. Recuerda abrir el puerto en:"
echo "    - Reglas de seguridad de la Subred (Security List) en OCI: 8501 (Streamlit) u 8000 (API)"
echo "    - El firewall interno de la VM: sudo ufw allow 8501"
echo ""
echo ">>> Para levantar la interfaz de Streamlit en segundo plano:"
echo "    nohup venv/bin/streamlit run streamlit_app.py --server.port 8501 --server.address 0.0.0.0 > ../coreguard.log 2>&1 &"
echo ""
echo ">>> O para la API:"
echo "    nohup venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 > ../coreguard.log 2>&1 &"
echo ""
echo ">>> O usa el servicio systemd incluido en deploy/coreguard.service"
