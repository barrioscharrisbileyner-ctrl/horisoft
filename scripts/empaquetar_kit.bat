@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
set "PYTHON=python"

if exist "%PROJECT_DIR%\.venv\Scripts\python.exe" set "PYTHON=%PROJECT_DIR%\.venv\Scripts\python.exe"

if "%~2" NEQ "" (
    echo Uso: %~nx0 [ruta-del-zip]
    exit /b 2
)

if "%~1" NEQ "" (
    "%PYTHON%" "%SCRIPT_DIR%empaquetar_kit.py" "%~1"
) else (
    "%PYTHON%" "%SCRIPT_DIR%empaquetar_kit.py" "%PROJECT_DIR%\..\horisoft-kit-entrega.zip"
)
exit /b %ERRORLEVEL%
