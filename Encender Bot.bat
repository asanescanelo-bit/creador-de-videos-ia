@echo off
title Bot de videos - no cierres esta ventana
set "BASE=%~dp0"
set "PYTHONPATH=%BASE%MoneyPrinterTurbo"
set "PYTHONUTF8=1"
cd /d "%BASE%MoneyPrinterTurbo"
echo.
echo   Encendiendo el bot de videos...
echo   Mientras esta ventana este abierta, se pueden pedir videos desde el celular.
echo   Para apagarlo, cierra esta ventana.
echo.
".venv\Scripts\python.exe" "%BASE%modo_facil\bot.py"
echo.
echo   El bot se detuvo.
pause
