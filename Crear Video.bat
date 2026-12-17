@echo off
title Creador de Videos - no cierres esta ventana
set "BASE=%~dp0"
set "PYTHONPATH=%BASE%MoneyPrinterTurbo"
set "PUERTO=8510"
cd /d "%BASE%MoneyPrinterTurbo"

rem Si ya esta abierto, solo muestra la pagina.
netstat -ano | findstr /c:"127.0.0.1:%PUERTO% " | findstr /i "LISTEN" >nul
if not errorlevel 1 (
    start "" "http://127.0.0.1:%PUERTO%"
    exit /b 0
)

echo.
echo   Abriendo el Creador de Videos...
echo   Se abrira solo en tu navegador en unos segundos.
echo.
echo   NO cierres esta ventana mientras lo uses.
echo   Para terminar, cierra esta ventana.
echo.
".venv\Scripts\python.exe" -m streamlit run "%BASE%modo_facil\pantalla.py" --server.address=127.0.0.1 --server.port=%PUERTO% --browser.serverAddress=127.0.0.1 --browser.gatherUsageStats=False --client.toolbarMode=minimal --logger.hideWelcomeMessage=True --server.showEmailPrompt=False
echo.
echo   El programa se detuvo. Avisa a quien administra el bot si no lo cerraste tu.
pause
