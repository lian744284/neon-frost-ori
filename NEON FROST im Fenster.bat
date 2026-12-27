@echo off
cd /d "%~dp0"
if exist "runtime\python\python.exe" (set "PY=runtime\python\python.exe") else (set "PY=.venv\Scripts\python.exe")
start "NEON FROST" /min "%PY%" main.py --window %*
