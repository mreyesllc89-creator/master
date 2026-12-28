@echo off
title Mirador - check
cd /d "%~dp0"
if not exist "python\tools\python.exe" goto :first
"python\tools\python.exe" -I mirador.py check
goto :end
:first
echo Please start 1_INSTALL.bat first.
:end
echo.
pause
