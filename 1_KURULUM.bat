@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ================================================
echo   AKILLI KAVSAK - Kurulum (sadece 1 kez yapilir)
echo ================================================
python --version >nul 2>&1
if errorlevel 1 (
  echo.
  echo HATA: Python bulunamadi!
  echo python.org/downloads adresinden Python'u indir ve kur.
  echo Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu ISARETLE.
  echo Sonra bu dosyaya tekrar cift tikla.
  pause
  exit /b
)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo.
echo Kurulum bitti. Simdi 2_BASLAT.bat dosyasina cift tikla.
pause
