@echo off
title Instalar el creador de videos
rem Con "Instalar.bat -Comprobar" solo revisa que falta, sin instalar nada.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0modo_facil\instalar.ps1" %*
echo.
pause
