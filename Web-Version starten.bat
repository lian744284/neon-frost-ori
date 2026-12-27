@echo off
cd /d "%~dp0"
set "PY="
if exist "runtime\python\python.exe" set "PY=runtime\python\python.exe"
if not defined PY if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY for /d %%D in (..\*) do if exist "%%D\.venv\Scripts\python.exe" set "PY=%%D\.venv\Scripts\python.exe"
if not defined PY set "PY=python"
if not exist "web\dist\index.html" "%PY%" web\build.py
"%PY%" web\serve.py --open %*
if errorlevel 1 pause
