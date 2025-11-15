@echo off
REM Build script for Windows
REM Creates standalone .exe with Inno Setup installer

echo ==================================
echo AI-SDR Windows Build Script
echo ==================================
echo.

REM Version
set VERSION=1.2.0

REM Clean previous builds
echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
mkdir dist

REM Activate virtual environment if exists
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

REM Install PyInstaller
echo.
echo Installing build tools...
pip install pyinstaller pillow

REM Build with PyInstaller
echo.
echo Building with PyInstaller...
pyinstaller AI-SDR.spec --clean --noconfirm

REM Check if executable was created
if not exist "dist\AI-SDR\AI-SDR.exe" (
    echo Error: Executable not created
    exit /b 1
)

echo.
echo Executable created: dist\AI-SDR\AI-SDR.exe

REM Create installer with Inno Setup (if available)
echo.
echo Checking for Inno Setup...
set INNO_SETUP="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"

if exist %INNO_SETUP% (
    echo Creating installer with Inno Setup...
    %INNO_SETUP% build_scripts\installer.iss
    echo.
    echo Installer created: dist\AI-SDR-%VERSION%-Setup.exe
) else (
    echo Warning: Inno Setup not found. Skipping installer creation.
    echo Download from: https://jrsoftware.org/isdl.php
    echo.
    echo Standalone executable available in: dist\AI-SDR\
)

echo.
echo ==================================
echo Build Complete!
echo ==================================
echo.
echo Executable: dist\AI-SDR\AI-SDR.exe
if exist %INNO_SETUP% (
    echo Installer: dist\AI-SDR-%VERSION%-Setup.exe
)
echo.
echo To test the application:
echo   dist\AI-SDR\AI-SDR.exe
echo.

pause
