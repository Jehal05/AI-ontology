@echo off
rem Starts the API. The first run needs the internet to install packages.
rem Later runs work offline.
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python environment...
    py -3.11 -m venv .venv
    if errorlevel 1 (
        echo.
        echo Python 3.11 was not found. Install it from python.org, then run this again.
        pause
        exit /b 1
    )
)

fc /b requirements-dev.txt ".venv\installed-dev.txt" >nul 2>&1 && fc /b requirements.txt ".venv\installed.txt" >nul 2>&1
if errorlevel 1 (
    echo Installing packages...
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-dev.txt
    if errorlevel 1 (
        echo.
        echo The packages could not be installed. Check the internet connection.
        pause
        exit /b 1
    )
    copy /y requirements.txt ".venv\installed.txt" >nul
    copy /y requirements-dev.txt ".venv\installed-dev.txt" >nul
)

".venv\Scripts\python.exe" -m app
