@echo off
setlocal EnableDelayedExpansion
title GeoStory Portable Installer (1080p @ 30fps)
cd /d "%~dp0"

echo ========================================================
echo   GeoStory Studio - Portable Windows Installer
echo ========================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [1/5] Installing Python 3...
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    echo Please close and re-run install.bat after Python finishes installing.
    pause
    exit /b 1
) else (
    echo [1/5] Python found.
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [2/5] Installing FFmpeg...
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
) else (
    echo [2/5] FFmpeg found.
)

where node >nul 2>&1
if errorlevel 1 (
    echo [3/5] Installing Node.js LTS...
    winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
) else (
    echo [3/5] Node.js found.
)

echo [4/5] Installing Python and Node packages...
python -m pip install --upgrade pip -q
python -m pip install -r setup\requirements.txt edge-tts -q
pushd setup
call npm install --no-audit --no-fund
popd

echo [5/5] Preparing Natural Earth geodata...
node engine\geo\make_geojson.js
if errorlevel 1 (
    echo ERROR: Failed to build geodata.
    pause
    exit /b 1
)

echo.
echo Checking for existing Chrome/Chromium...
set "FOUND_CHROME="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "FOUND_CHROME=1"
if exist "%LOCALAPPDATA%\ms-playwright" set "FOUND_CHROME=1"
if not defined FOUND_CHROME (
    echo Installing Playwright Chromium (one-time)...
    pushd setup
    call npx playwright install chromium
    popd
) else (
    echo Existing browser found - skipping Chromium download.
)

if not exist "input" mkdir "input"
if not exist "output" mkdir "output"

echo.
echo ========================================================
echo   READY!
echo   1. Paste your script into: input\script.txt
echo   2. (Optional) Edit voice/speed/quality in: config.json
echo   3. Double-click: render_video.bat
echo ========================================================
pause
