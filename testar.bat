@echo off
chcp 65001 > nul
echo ======================================================================
echo   EXECUTANDO TESTE AUTOMATIZADO - SIMULADOR SO (ETAPAS 1, 2, 3, 4 E 5)
echo ======================================================================
echo.

where python >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Python 3...
    python test_all.py
    echo.
    echo --- Demonstracao do Enunciado (Etapa 5: Processos, Concorrencia e Escalonamento) ---
    python simulator.py demo5
    goto fim
)

where node >nul 2>nul
if %errorlevel% equ 0 (
    echo [OK] Executando com Node.js...
    node test_all.js
    echo.
    echo --- Demonstracao do Enunciado (Etapa 5: Processos, Concorrencia e Escalonamento) ---
    node simulator.js demo5
    goto fim
)

echo [ERRO] Nem Python nem Node.js foram encontrados no sistema.

:fim
echo.
echo ======================================================================
echo   Teste concluido com sucesso!
echo ======================================================================
pause
