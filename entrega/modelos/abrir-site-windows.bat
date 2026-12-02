@echo off
cd /d "%~dp0site"
where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instale em https://www.python.org/downloads/ e tente de novo.
  pause
  exit /b 1
)
echo Abrindo o Ranking dos Docentes em http://localhost:8000
echo Para encerrar, feche esta janela.
start "" "http://localhost:8000"
python -m http.server 8000 --bind 127.0.0.1
