@echo off
chcp 65001 > nul
title ModularOS v5.0 - Sistema Operacional
cls

py -3 -c "pass" >nul 2>nul
if %errorlevel% equ 0 (
    py -3 "%~dp0simulator.py" %*
    goto :eof
)

python -c "pass" >nul 2>nul
if %errorlevel% equ 0 (
    python "%~dp0simulator.py" %*
    goto :eof
)

node --version >nul 2>nul
if %errorlevel% equ 0 (
    node "%~dp0simulator.js" %*
    goto :eof
)

if exist "%~dp0SimuladorSO.exe" (
    "%~dp0SimuladorSO.exe" %*
    if %errorlevel% equ 0 goto :eof
)

echo.
echo [AVISO] Python 3 e Node.js nao foram encontrados neste computador.
echo Abrindo a versao Web offline no navegador (simulador_web.html)...
echo.
if exist "%~dp0simulador_web.html" (
    start "" "%~dp0simulador_web.html"
) else (
    echo [ERRO] Arquivo simulador_web.html nao encontrado na pasta.
)
pause
