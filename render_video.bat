@echo off
title GeoStory Auto Renderer (1080p @ 30fps)
cd /d "%~dp0"

if not exist "input\script.txt" (
    echo ERROR: input\script.txt not found!
    echo Please create input\script.txt with your narration script and run again.
    pause
    exit /b 1
)

echo Starting GeoStory Auto Pipeline (1080p @ 30fps)...
echo This window will stay open and resume automatically if interrupted.
echo.
python auto_produce.py
if errorlevel 1 (
    echo.
    echo ERROR: Render stopped. Re-run render_video.bat to resume from the last saved frame.
    pause
    exit /b 1
)

echo.
echo DONE! Opening output folder...
start "" "%~dp0output"
pause
