@echo off
cd /d "%~dp0"
if exist "runtime\python\python.exe" (set "PY=runtime\python\python.exe") else (set "PY=.venv\Scripts\python.exe")
"%PY%" main.py %*
echo.
echo Spiel beendet. Bei einem Fehler steht oben der Grund (und in crash.log).
pause
