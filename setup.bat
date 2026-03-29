@echo off
chcp 65001 >nul 2>&1
REM ============================================================
REM Gaze-Driven Ad Effectiveness Dashboard - Kurulum Scripti
REM Windows icin
REM ============================================================

set "PROJECT_DIR=%~dp0"

echo.
echo ============================================
echo   Gaze Dashboard - Kurulum Basliyor
echo ============================================
echo.

REM ----- 1. Python kontrolu -----
echo [1/4] Python kontrol ediliyor...
where python >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    python --version
    echo    Python bulundu.
) else (
    where python3 >nul 2>&1
    if %ERRORLEVEL% EQU 0 (
        python3 --version
        echo    Python3 bulundu.
    ) else (
        echo    Python bulunamadi!
        echo    Lutfen https://www.python.org/downloads/ adresinden Python yukleyin.
        echo    ONEMLI: Kurulum sirasinda "Add Python to PATH" kutusunu isaretleyin!
        pause
        exit /b 1
    )
)

REM ----- 2. Node.js / npm kontrolu -----
echo.
echo [2/4] Node.js ve npm kontrol ediliyor...
where node >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    node -v
    npm -v
    echo    Node.js ve npm bulundu.
) else (
    echo    Node.js bulunamadi!
    echo    Lutfen https://nodejs.org/ adresinden LTS surumunu indirip yukleyin.
    echo    Kurulduktan sonra bu scripti tekrar calistirin.
    pause
    exit /b 1
)

REM ----- 3. Backend bagimliliklari -----
echo.
echo [3/4] Backend bagimliliklari yukleniyor...
cd /d "%PROJECT_DIR%gaze-backend"

if not exist ".env" (
    if exist ".env_exp" (
        echo    .env dosyasi bulunamadi, .env_exp dosyasindan kopyalaniyor...
        copy .env_exp .env >nul
        echo    .env dosyasi olusturuldu. Lutfen MongoDB URL, API key vb. bilgileri guncelleyin.
    )
)

pip install -r requirements.txt
if %ERRORLEVEL% NEQ 0 (
    pip3 install -r requirements.txt
)
echo    Backend bagimliliklari yuklendi.

REM ----- 4. Frontend bagimliliklari -----
echo.
echo [4/4] Frontend bagimliliklari yukleniyor...
cd /d "%PROJECT_DIR%gaze-hmi"
call npm install
echo    Frontend bagimliliklari yuklendi.

REM ----- Tamamlandi -----
echo.
echo ============================================
echo   Kurulum tamamlandi!
echo ============================================
echo.
echo   Projeyi baslatmak icin: start.bat
echo.
pause
