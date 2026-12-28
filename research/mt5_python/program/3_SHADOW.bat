@echo off
title Mirador - SHADOW MODE, no orders - keep this window open
cd /d "%~dp0"
if not exist "python\tools\python.exe" goto :first
"python\tools\python.exe" -I mirador.py shadow
goto :end
:first
echo Please start 1_INSTALL.bat first.
:end
echo.
pause
