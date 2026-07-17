@echo off
title Face Recognition Attendance System - GUI App
echo ===================================================
echo   Starting Face Recognition Attendance System (GUI)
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
python -m pip install opencv-python face_recognition pandas openpyxl numpy

echo.
echo [INFO] Starting Tkinter GUI Application...
python main.py

pause
