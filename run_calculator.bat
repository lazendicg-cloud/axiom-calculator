@echo off
setlocal
cd /d "%~dp0"

where pythonw.exe >nul 2>nul
if not errorlevel 1 (
    start "" pythonw.exe "%~dp0axiom_calculator.py" %*
    exit /b 0
)

where python.exe >nul 2>nul
if not errorlevel 1 (
    start "" python.exe "%~dp0axiom_calculator.py" %*
    exit /b 0
)

echo Axiom needs Python 3.10 or newer with Tkinter, or use AxiomCalculator.exe.
echo Download Python from https://www.python.org/downloads/windows/
pause
exit /b 1
