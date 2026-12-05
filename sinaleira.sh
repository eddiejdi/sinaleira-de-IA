#!/bin/bash
# Sinaleira de IA - Linux/macOS Launcher
# Instala dependências e executa a aplicação

echo ""
echo "🚦 Sinaleira de IA"
echo "=================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 não encontrado. Instale Python 3.8+"
    exit 1
fi

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "📦 Criando ambiente virtual..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "📥 Instalando dependências..."
pip install -r requirements.txt --quiet

# Run GUI
echo ""
echo "🚀 Iniciando Sinaleira de IA..."
python3 sinaleira.py