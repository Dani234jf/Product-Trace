```bat
@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0apps\fornecedor\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

:menu
cls
echo ==========================
echo       TRACEFOOD
echo ==========================
echo 1. Fornecedores
echo 2. Loja
echo 3. Consumidor e administracao
echo 0. Sair
echo.

choice /c 1230 /n /m "Escolhe uma opcao: "

if errorlevel 4 goto end
if errorlevel 3 goto consulta
if errorlevel 2 goto loja
if errorlevel 1 goto fornecedores

:fornecedores
"%PYTHON%" -m apps.fornecedor.main
goto result

:loja
"%PYTHON%" -m apps.loja.main
goto result

:consulta
"%PYTHON%" -m apps.administrador.main
goto result

:result
if errorlevel 1 (
    echo.
    echo A aplicacao terminou com um erro.
    pause
)
goto menu

:end
endlocal
```