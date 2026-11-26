@echo off
echo =====================================================================
echo  FixNear - Local Problem Reporting and Complaint Tracking Platform
echo  Starting Backend and Frontend servers...
echo =====================================================================

:: Start Backend in a new window
if exist "%~dp0backend\venv\Scripts\python.exe" (
    start "FixNear Backend API (Port 5000)" cmd /k "cd /d %~dp0backend && .\venv\Scripts\python.exe app.py"
) else (
    start "FixNear Backend API (Port 5000)" cmd /k "cd /d %~dp0backend && python app.py"
)

:: Start Frontend in a new window
start "FixNear Frontend (Port 5173)" cmd /k "cd /d %~dp0frontend && npm.cmd run dev"

echo.
echo Waiting 4 seconds for servers to initialize...
timeout /t 4 /nobreak >nul

echo Opening browser at http://localhost:5173 ...
start http://localhost:5173

echo.
echo FixNear is now running!
echo - Frontend: http://localhost:5173
echo - Backend:  http://127.0.0.1:5000/api
echo =====================================================================
