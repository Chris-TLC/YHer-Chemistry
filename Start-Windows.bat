@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
for %%V in (3.14 3.13 3.12 3.11) do (
    py -%%V -c "import sys" >nul 2>&1
    if not errorlevel 1 (
        py -%%V -X utf8 deploy\start_trial.py
        goto finish
    )
)
python -c "import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,14))" >nul 2>&1
if errorlevel 1 (
    echo Please install Python 3.11-3.14 from https://www.python.org/downloads/ and enable Add Python to PATH.
    pause
    exit /b 1
)
python -X utf8 deploy\start_trial.py
:finish
if errorlevel 1 (
    pause
    exit /b 1
)
