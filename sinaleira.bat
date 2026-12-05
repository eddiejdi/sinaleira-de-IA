@echo off
REM Sinaleira de IA - Windows Launcher
REM Instala dependências e executa a aplicação

echo.
echo 🚦 Sinaleira de IA
echo ==================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python não encontrado. Instale Python 3.8+ em https://python.org
    pause
    exit /b 1
)

REM Create venv if not exists
if not exist "venv" (
    echo 📦 Criando ambiente virtual...
    python -m venv venv
)

REM Activate venv
call venv\Scripts\activate.bat

REM Install dependencies
echo 📥 Instalando dependências...
pip install -r requirements.txt --quiet

REM Run GUI
echo.
echo 🚀 Iniciando Sinaleira de IA...
python sinaleira.py

pause