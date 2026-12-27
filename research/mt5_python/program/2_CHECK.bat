@echo off
title Loma - check
cd /d "%~dp0"
if not exist "python\tools\python.exe" goto :first
"python\tools\python.exe" -I loma_mt5.py check
goto :end
:first
echo Please start 1_INSTALL.bat first.
:end
echo.
pause
