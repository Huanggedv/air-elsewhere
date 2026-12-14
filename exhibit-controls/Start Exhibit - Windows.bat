@echo off
setlocal
cd /d "%~dp0"
echo Open Google Chrome at http://127.0.0.1:8769/
echo Keep this window open while using the exhibit.
where py >nul 2>&1
if not errorlevel 1 (
    py -3 -c "import sys" >nul 2>&1
    if not errorlevel 1 goto launcher
)
python -c "import sys; sys.exit(sys.version_info[0] != 3)" >nul 2>&1
if errorlevel 1 (
    echo Python 3 is required. Install it from https://www.python.org/downloads/
    pause
    exit /b 1
)
python serve.py --no-open
goto finished

:launcher
py -3 serve.py --no-open

:finished
if errorlevel 1 pause
