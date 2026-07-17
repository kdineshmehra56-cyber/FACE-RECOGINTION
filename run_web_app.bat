@echo off
title Face Recognition Attendance System - Web App
echo ===================================================
echo   Starting Face Recognition Attendance System (Web)
echo ===================================================
echo.

:: Check for Anaconda
set "CONDA_PATH=C:\Users\Dinesh Mehra\anaconda3"
if exist "%CONDA_PATH%\Scripts\activate.bat" (
    echo [INFO] Anaconda environment found. Activating...
    call "%CONDA_PATH%\Scripts\activate.bat"
) else (
    echo [WARNING] Anaconda path not found at %CONDA_PATH%. Using system Python...
)

echo.
echo [INFO] Installing/Verifying required dependencies...
python -m pip install flask opencv-python face_recognition pandas openpyxl numpy

echo.
echo [INFO] Starting Flask Server...
echo [INFO] Once started, open http://127.0.0.1:5000 in your browser.
echo.

:: Open the browser after a short delay
start "" "http://127.0.0.1:5000"

:: Run the Flask app
python app.py

pause
