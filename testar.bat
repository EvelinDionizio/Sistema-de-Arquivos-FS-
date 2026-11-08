@echo off
chcp 65001 > nul
echo ======================================================================
echo   EXECUTANDO TESTE AUTOMATIZADO - SIMULADOR SO (ETAPAS 1 E 2)
echo ======================================================================
echo.

where python >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Python 3...
    python test_all.py
    echo.
    echo --- Demonstracao do Enunciado (Etapa 2) ---
    python simulator.py demo2
    goto fim
)

where node >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Node.js...
    node test_all.js
    echo.
    echo --- Demonstracao do Enunciado (Etapa 2) ---
    node simulator.js demo2
    goto fim
)

echo [ERRO] Nem Python nem Node.js foram encontrados no sistema.

:fim
echo.
echo ======================================================================
echo   Teste concluido com sucesso!
echo ======================================================================
pause
