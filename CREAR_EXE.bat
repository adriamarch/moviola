@echo off
title Moviola Pro - Creant l'aplicacio i l'installador
cd /d "%~dp0"
set "LOG=%~dp0build_log.txt"
echo Moviola build %DATE% %TIME% > "%LOG%"
echo [1/6] Buscant Python...
set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY python --version >nul 2>&1 && set "PY=python"
if not defined PY (
  echo Python no trobat. Instal.lant Python 3.12...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  echo Tanca aquesta finestra i torna a fer doble clic a CREAR_EXE.bat
  pause
  exit /b 1
)
echo [2/6] Preparant entorn...
if not exist .venv\Scripts\python.exe %PY% -m venv .venv >> "%LOG%" 2>&1
if not exist .venv\Scripts\python.exe goto :fail
set "VPY=%~dp0.venv\Scripts\python.exe"
echo [3/6] Instal.lant llibreries (PySide6 i Whisper pesen, pot trigar)...
"%VPY%" -m pip install -U pip >> "%LOG%" 2>&1
"%VPY%" -m pip install -r requirements-build.txt >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
echo [4/6] Passant les proves...
"%VPY%" tools\check_names.py >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
"%VPY%" -m unittest discover tests >> "%LOG%" 2>&1
if errorlevel 1 goto :fail
echo [5/6] Compilant Moviola (3-10 minuts, no tanquis la finestra)...
"%VPY%" -m PyInstaller --noconfirm --clean moviola_build.spec >> "%LOG%" 2>&1
if not exist "dist\Moviola\Moviola.exe" goto :fail
echo [6/6] Creant l'installador...
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC goto :noinno
for /f %%v in ('"%VPY%" tools\versio.py') do set "VER=%%v"
"%ISCC%" "/DAppVersion=%VER%" installer\moviola.iss >> "%LOG%" 2>&1
if not exist "release\Moviola-Installador-Windows.exe" goto :fail
echo.
echo ===== FET! Installador: release\Moviola-Installador-Windows.exe =====
echo ===== Aplicacio sense instal.lar: dist\Moviola\Moviola.exe =====
explorer /select,"%~dp0release\Moviola-Installador-Windows.exe"
pause
exit /b 0
:noinno
echo.
echo ===== Moviola ja funciona a dist\Moviola\Moviola.exe =====
echo Per crear tambe l'installador cal Inno Setup. Instal.la'l amb aquesta ordre i torna a fer doble clic:
echo     winget install -e --id JRSoftware.InnoSetup
pause
exit /b 0
:fail
echo.
echo ===== ERROR. Ultimes linies del registre: =====
powershell -NoProfile -Command "Get-Content -Tail 25 '%LOG%'"
pause
exit /b 1
