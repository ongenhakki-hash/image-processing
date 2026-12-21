@echo off
chcp 65001 >nul
cd /d "%~dp0"
:menu
cls
echo ================================================
echo              AKILLI KAVSAK
echo ================================================
echo  1 - 4 kollu kavsak simulasyonu (AKILLI isik)
echo  2 - Ayni kavsak, SABIT sureli isik
echo  3 - Sabit ve akilli isigi karsilastir (2-5 dk surer)
echo  4 - Gercek trafik videosunda arac sayma
echo  5 - Bilgisayar kamerasi ile canli deneme
echo  6 - Kendi videom / kameram icin serit ciz (bolge_sec)
echo  --- Ders teknikleri denemeleri ---
echo  7 - Simulasyon, MOG2 arka plan cikarma ile (duran araclari unutur)
echo  8 - Gece videosu, histogram esitleme YOK
echo  9 - Gece videosu, histogram esitleme VAR
echo  0 - Cikis
echo.
echo  Pencere acilinca:  Q = kapat   P = duraklat   M = mod degistir
echo ================================================
set /p secim=Seciminiz: 
if "%secim%"=="1" python kavsak.py
if "%secim%"=="2" python kavsak.py --sabit
if "%secim%"=="3" python kavsak.py --karsilastir && start "" karsilastirma.png
if "%secim%"=="4" python kavsak.py --video videolar/otoyol.avi
if "%secim%"=="5" python kavsak.py --kamera 0
if "%secim%"=="6" goto bolge
if "%secim%"=="7" python kavsak.py --yontem mog2
if "%secim%"=="8" python kavsak.py --video videolar/otoyol.avi --karanlik
if "%secim%"=="9" python kavsak.py --video videolar/otoyol.avi --karanlik --hist
if "%secim%"=="0" exit /b
pause
goto menu

:bolge
set /p vid=Video dosyasinin yolu (or. videolar/benim.mp4, kamera icin 0): 
set "vid=%vid:"=%"
python bolge_sec.py "%vid%"
echo Simdi calistirmak icin:  python kavsak.py --video "%vid%"   (kamera icin: python kavsak.py --kamera 0)
pause
goto menu
