@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo   HTML Cleaner - Build EXE
echo ==========================================

where py >nul 2>nul
if %errorlevel%==0 (
    set "PY=py -3"
) else (
    where python >nul 2>nul
    if %errorlevel%==0 (
        set "PY=python"
    ) else (
        echo Python not found. Install Python 3 and enable "Add Python to PATH".
        pause
        exit /b 1
    )
)

echo Installing dependencies...
%PY% -m pip install --upgrade pip
%PY% -m pip install -r requirements.txt
if errorlevel 1 goto :fail

echo.
echo Building executable...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name "HTML-Cleaner" --collect-all customtkinter main.py
if errorlevel 1 goto :fail

echo.
echo Build complete.
echo EXE: %cd%\dist\HTML-Cleaner.exe
pause
exit /b 0

:fail
echo.
echo Build failed.
pause
exit /b 1
