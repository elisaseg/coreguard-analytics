#!/bin/bash
# setup_oci.sh
# -------------
# Script de instalación para una VM de OCI Compute (Ubuntu 22.04, shape
# gratuita VM.Standard.E2.1.Micro o VM.Standard.A1.Flex).
#
# Uso:
#   1. Conéctate por SSH a tu instancia OCI.
#   2. Clona el repo: git clone https://github.com/<tu_usuario>/coreguard-analytics.git
#   3. cd coreguard-analytics/deploy && chmod +x setup_oci.sh && ./setup_oci.sh

set -e

echo ">>> Actualizando paquetes del sistema..."
sudo apt-get update -y
sudo apt-get install -y python3-pip python3-venv git curl

echo ">>> Instalando Ollama (para servir Gemma localmente)..."
curl -fsSL https://ollama.com/install.sh | sh

echo ">>> Descargando el modelo Gemma..."
ollama pull gemma2:9b

echo ">>> Creando entorno virtual de Python..."
cd ..
python3 -m venv venv
source venv/bin/activate

echo ">>> Instalando dependencias de Python..."
pip install --upgrade pip
pip install -r requirements.txt

echo ">>> Construyendo el índice vectorial (RAG) a partir del PDF..."
cd src
python3 ingest.py

echo ">>> Levantando la API con Uvicorn en el puerto 8000..."
echo ">>> Recuerda abrir el puerto 8000 en:"
echo "    - Reglas de seguridad de la Subred (Security List / NSG) en OCI"
echo "    - El firewall interno de la VM (sudo iptables o ufw)"
echo ""
echo ">>> Para dejarlo corriendo en segundo plano usa:"
echo "    nohup venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 > ../coreguard.log 2>&1 &"
echo ""
echo ">>> O usa el servicio systemd incluido en deploy/coreguard.service"
