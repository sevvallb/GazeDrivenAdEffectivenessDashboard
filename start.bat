@echo off
chcp 65001 >nul 2>&1
REM ============================================================
REM Gaze-Driven Ad Effectiveness Dashboard - Baslatma Scripti
REM Windows icin - Frontend ve Backend ayni anda baslatilir
REM ============================================================

set "PROJECT_DIR=%~dp0"

echo.
echo ============================================
echo   Gaze Dashboard Baslatiliyor
echo ============================================
echo.

REM Frontend (Angular) - yeni pencerede baslat
echo   Frontend baslatiliyor (http://localhost:4200)...
start "Gaze Frontend" cmd /c "cd /d "%PROJECT_DIR%gaze-hmi" && npm start"

REM Kisa bekleme
timeout /t 3 /nobreak >nul

REM Backend (FastAPI) - yeni pencerede baslat
echo   Backend baslatiliyor (http://localhost:8000)...
start "Gaze Backend" cmd /c "cd /d "%PROJECT_DIR%gaze-backend" && uvicorn main:app --reload"

echo.
echo   Her iki servis de baslatildi!
echo   Frontend: http://localhost:4200
echo   Backend:  http://localhost:8000
echo.
echo   Durdurmak icin acilan CMD pencerelerini kapatin.
echo.
pause
