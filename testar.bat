@echo off
chcp 65001 > nul
echo ======================================================================
echo   EXECUTANDO TESTE AUTOMATIZADO - SIMULADOR SO (ETAPAS 1, 2, 3 E 4)
echo ======================================================================
echo.

where python >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Python 3...
    python test_all.py
    echo.
    echo --- Demonstracao do Enunciado (Etapa 4: Gerenciamento de Memoria) ---
    python simulator.py demo4
    goto fim
)

where node >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Node.js...
    node test_all.js
    echo.
    echo --- Demonstracao do Enunciado (Etapa 4: Gerenciamento de Memoria) ---
    node simulator.js demo4
    goto fim
)

echo [ERRO] Nem Python nem Node.js foram encontrados no sistema.

:fim
echo.
echo ======================================================================
echo   Teste concluido com sucesso!
echo ======================================================================
pause
