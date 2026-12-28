@echo off
setlocal
title Mirador - install
cd /d "%~dp0"
set "PATH=%SystemRoot%\System32;%PATH%"
if not exist "mirador.py" goto :zipped
if not exist "requirements.txt" goto :zipped
set "PY=python\tools\python.exe"
set "URL=https://api.nuget.org/v3-flatcontainer/python/3.13.17/python.3.13.17.nupkg"
set "SUM=dce409744b088f94c6e37ba41f8100c384c27e029e843237364c602d30d475e5"

echo This puts Python and two packages into the folder "python" next to this file.
echo Nothing is installed anywhere else on this PC. It needs the internet, about 30 MB.
echo.
if exist "%PY%" goto :packages

echo 1 of 3: downloading Python from nuget.org ...
curl.exe -fL --ssl-no-revoke --retry 3 -o python.zip "%URL%"
if errorlevel 1 goto :nodownload
certutil -hashfile python.zip SHA256 | findstr /i %SUM% >nul
if errorlevel 1 goto :wrongfile
if exist "python_new" rmdir /s /q "python_new"
mkdir "python_new"
echo 2 of 3: unpacking ...
tar.exe -xf python.zip -C "python_new"
if errorlevel 1 goto :nounpack
if not exist "python_new\tools\python.exe" goto :nounpack
if exist "python" rmdir /s /q "python"
move "python_new" "python" >nul
if errorlevel 1 goto :nounpack
del python.zip

:packages
echo 3 of 3: adding the MetaTrader 5 package from pypi.org ...
"%PY%" -I -m pip install --disable-pip-version-check --no-warn-script-location --no-deps --only-binary :all: --require-hashes -r requirements.txt
if errorlevel 1 goto :nopackages
"%PY%" -I -c "import MetaTrader5, numpy; print('MetaTrader 5 package', MetaTrader5.__version__)"
if errorlevel 1 goto :nopackages
echo.
echo DONE. Next: open MT5 and log in to your account, then double-click 2_CHECK.bat
echo.
pause
exit /b 0

:zipped
echo Please unpack the zip first: right-click the zip file, "Extract All...".
echo Then start 1_INSTALL.bat from the new folder.
goto :end
:nodownload
echo The download did not work. Check the internet connection and start this file again.
echo If the internet works, please report the lines above.
goto :end
:wrongfile
del python.zip
echo The downloaded file is not the expected one, so I deleted it. Start this file again.
echo If it happens twice, please report it.
goto :end
:nounpack
echo Unpacking did not work. Is another window of this program still open? Close it and start this file again.
goto :end
:nopackages
echo Adding the packages did not work. Check the internet connection and start this file again.
echo If it happens twice, delete the folder "python" next to this file and start again.
echo If the lines above speak of an "Application Control policy", Windows 11 blocks the files:
echo that is its Smart App Control, not the internet. Please report it then.
echo It needs a normal 64-bit Windows 10 or 11.
:end
echo.
pause
exit /b 1
