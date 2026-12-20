@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title StockCast - Kurulum
cd /d "%~dp0"

set "ROOT=%~dp0"
if exist "%ROOT%requirements.txt" (
    set "PROJ=%ROOT%"
) else if exist "%ROOT%stockcast-forecast-mongodb\requirements.txt" (
    set "PROJ=%ROOT%stockcast-forecast-mongodb"
) else (
    echo [HATA] stockcast-forecast-mongodb klasoru bulunamadi.
    echo Zip dosyasini tamamen cikardiginizdan emin olun.
    goto :fail
)

echo ============================================================
echo   StockCast - CMP307 bagimlilik kurulumu
echo ============================================================
echo Proje: %PROJ%
echo.

echo [1/5] Python kontrol ediliyor...
set "PY_CMD="
python --version >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if not defined PY_CMD (
    py -3 --version >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py -3"
)
if not defined PY_CMD (
    echo [HATA] Python bulunamadi.
    echo Python 3.10 veya uzerini kurun: https://www.python.org/downloads/windows/
    echo Kurulumda "Add python.exe to PATH" secenegini isaretleyin.
    echo Sonra bu dosyayi tekrar calistirin.
    goto :fail
)
%PY_CMD% --version
%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 (
    echo [HATA] Python surumu en az 3.10 olmali.
    goto :fail
)

echo.
echo [2/5] Sanal ortam hazirlaniyor...
set "VPY=%PROJ%\.venv\Scripts\python.exe"
if exist "%VPY%" (
    "%VPY%" --version >nul 2>&1
    if errorlevel 1 (
        echo Mevcut .venv bozuk, yeniden olusturuluyor...
        rmdir /s /q "%PROJ%\.venv"
    )
)
if not exist "%VPY%" (
    %PY_CMD% -m venv "%PROJ%\.venv"
    if errorlevel 1 (
        echo [HATA] Sanal ortam olusturulamadi.
        goto :fail
    )
)
if not exist "%VPY%" (
    echo [HATA] .venv icinde python.exe bulunamadi.
    goto :fail
)

echo.
echo [3/5] pip ve requirements.txt yukleniyor...
"%VPY%" -m pip install --upgrade pip setuptools wheel --disable-pip-version-check
if errorlevel 1 (
    echo [HATA] pip guncellenemedi. Internet baglantisini kontrol edin.
    goto :fail
)
"%VPY%" -m pip install -r "%PROJ%\requirements.txt" --disable-pip-version-check
if errorlevel 1 (
    echo [HATA] Bagimliliklar yuklenemedi. Internet baglantisini kontrol edin.
    goto :fail
)

echo.
echo [4/5] Yuklenen paketler dogrulaniyor...
"%VPY%" -c "import pymongo, pandas, numpy, sklearn, joblib; print('  pymongo', pymongo.version); print('  pandas', pandas.__version__); print('  numpy', numpy.__version__); print('  scikit-learn', sklearn.__version__)"
if errorlevel 1 (
    echo [HATA] Paketler dogrulanamadi.
    goto :fail
)
if not exist "%PROJ%\.env" if exist "%PROJ%\.env.example" copy /y "%PROJ%\.env.example" "%PROJ%\.env" >nul

echo.
echo [5/5] MongoDB baglantisi kontrol ediliyor...
set "MONGO_OK=0"
"%VPY%" -c "from pymongo import MongoClient; MongoClient('mongodb://127.0.0.1:27017', serverSelectionTimeoutMS=1500).admin.command('ping')" >nul 2>&1
if not errorlevel 1 set "MONGO_OK=1"
if "!MONGO_OK!"=="0" (
    where docker >nul 2>&1
    if not errorlevel 1 (
        docker info >nul 2>&1
        if not errorlevel 1 (
            echo Docker bulundu, MongoDB container baslatiliyor...
            docker compose -f "%PROJ%\docker-compose.yml" up -d
            for /L %%i in (1,1,15) do (
                if "!MONGO_OK!"=="0" (
                    timeout /t 2 /nobreak >nul
                    "%VPY%" -c "from pymongo import MongoClient; MongoClient('mongodb://127.0.0.1:27017', serverSelectionTimeoutMS=1200).admin.command('ping')" >nul 2>&1
                    if not errorlevel 1 set "MONGO_OK=1"
                )
            )
        ) else (
            echo Docker kurulu ama Docker Desktop kapali gorunuyor.
        )
    )
)
if "!MONGO_OK!"=="1" (
    echo MongoDB baglantisi OK: 127.0.0.1:27017
    echo.
    echo ============================================================
    echo   KURULUM TAMAM
    echo ============================================================
) else (
    echo.
    echo UYARI: Python paketleri yuklendi, fakat MongoDB'ye baglanilamadi.
    echo Video/calistirma icin MongoDB 8.0'i baslatin:
    echo   - Docker Desktop varsa: docker compose up -d
    echo   - veya Windows servislerinde MongoDB calisiyor olsun
)

echo.
echo Sonraki adimlar - PowerShell acip proje klasorunde calistirin:
echo   .venv\Scripts\python.exe -m src.pipeline --seed-db --train
echo   .venv\Scripts\python.exe -m src.queries
echo   .venv\Scripts\python.exe -m src.benchmark
echo   .venv\Scripts\python.exe -m src.app
echo Sonra tarayicida: http://127.0.0.1:8061/
echo.
if not defined NO_PAUSE pause
exit /b 0

:fail
echo.
if not defined NO_PAUSE pause
exit /b 1
