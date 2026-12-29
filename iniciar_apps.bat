@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%~dp0apps\fornecedor\.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"

:menu
cls
echo ==========================
echo     TRACEFOOD - Apps
echo ==========================
echo 1. Fornecedores
echo 2. Loja - demonstracao
echo 3. Loja - SQL Server
echo 4. Consumidor e administracao - SQL Server
echo 5. Consumidor e administracao - demonstracao
echo 0. Sair
echo.
choice /c 123450 /n /m "Escolhe uma opcao: "
if errorlevel 6 goto end
if errorlevel 5 goto consulta_demo
if errorlevel 4 goto consulta_sql
if errorlevel 3 goto loja_sql
if errorlevel 2 goto loja_demo
if errorlevel 1 goto fornecedores

:fornecedores
"%PYTHON%" "%~dp0apps\fornecedor\main.py"
goto result

:loja_demo
"%PYTHON%" "%~dp0apps\loja\main.py" --demo
goto result

:loja_sql
"%PYTHON%" "%~dp0apps\loja\main.py"
goto result

:consulta_sql
"%PYTHON%" "%~dp0apps\administrador\main.py"
goto result

:consulta_demo
"%PYTHON%" "%~dp0apps\administrador\main.py" --demo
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
