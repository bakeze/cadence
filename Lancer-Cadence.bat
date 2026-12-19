@echo off
setlocal
cd /d "%~dp0"
title Cadence - Lanceur
chcp 65001 >nul

rem Ce fichier ne fait que trouver un Python pour executer launcher.py :
rem c'est launcher.py qui verifie FFmpeg, demarre Cadence et YouTube Automate
rem puis ouvre la page de choix. Il n'a besoin que de la bibliotheque standard.

set "PYEXE="
set "PYARGS="

if exist ".venv\Scripts\python.exe" (
  set "PYEXE=%CD%\.venv\Scripts\python.exe"
  goto run
)

if exist "%USERPROFILE%\anaconda3\python.exe" (
  set "PYEXE=%USERPROFILE%\anaconda3\python.exe"
  goto run
)

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
  set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
  goto run
)

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
  set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  goto run
)

where py >nul 2>nul
if not errorlevel 1 (
  set "PYEXE=py"
  goto run
)

where python >nul 2>nul
if not errorlevel 1 (
  set "PYEXE=python"
  goto run
)

echo.
echo [ERREUR] Python 3.11 ou 3.12 est introuvable.
echo Installez Python 3.11 puis relancez ce fichier.
echo https://www.python.org/downloads/
echo.
pause
exit /b 1

:run
"%PYEXE%" %PYARGS% launcher.py
if errorlevel 1 (
  echo.
  echo Le lanceur s'est arrete avec une erreur.
  pause
)
