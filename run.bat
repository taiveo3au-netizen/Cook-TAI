@echo off
REM === Bep Nha - Recipe Manager - Windows launcher ===
cd /d "%~dp0"

if not exist .venv (
    echo [setup] Tao virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Khong tao duoc venv. Hay cai Python 3.10+ tu python.org.
        pause
        exit /b 1
    )
)

call .venv\Scripts\activate.bat

REM Kiem tra deps da cai chua. Neu da cai roi thi bo qua buoc nay (mo lai cuc nhanh).
python -c "import fastapi, uvicorn, sqlmodel, pydantic, httpx, openai, bs4, google.generativeai" >nul 2>&1
if errorlevel 1 (
    echo.
    echo ===============================================
    echo  [setup] Cai dependencies lan dau ^(can vai phut^)...
    echo  Don't worry neu thay khong co tien do trong 1-2 phut --
    echo  pip dang tai goi google-generativeai ~80MB.
    echo ===============================================
    echo.
    REM Khong dung --quiet de anh thay tien do.
    REM --no-cache-dir de tranh loi "Cache entry deserialization failed".
    python -m pip install --upgrade pip
    python -m pip install --no-cache-dir -r requirements.txt
    if errorlevel 1 (
        echo.
        echo === LOI CAI DEPENDENCIES ===
        echo Kiem tra ket noi internet, hoac chay tay:
        echo    .venv\Scripts\activate
        echo    pip install -r requirements.txt
        pause
        exit /b 1
    )
) else (
    echo [ok] Dependencies da co san, bo qua buoc cai dat.
)

if not exist .env (
    echo [setup] Tao .env tu .env.example...
    copy .env.example .env >nul
    echo.
    echo ===============================================
    echo  HAY MO file .env va dien API key cho Minimax
    echo  ^(hoac AI provider khac^), roi chay lai run.bat.
    echo ===============================================
    pause
    exit /b 0
)

echo.
echo ===============================================
echo  Bep Nha dang chay tai:
echo    http://localhost:8000
echo  Tu iPhone ^(cung Wi-Fi^), mo:
ipconfig | findstr /R /C:"IPv4"
echo    -^> http://^<IP-tren^>:8000
echo  Bam Ctrl+C de tat.
echo ===============================================
echo.

python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
