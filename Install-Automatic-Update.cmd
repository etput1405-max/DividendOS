@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_automatic_update.ps1"
set "DIVIDENDOS_EXIT=%ERRORLEVEL%"
echo.
if not "%DIVIDENDOS_EXIT%"=="0" (
  echo Automatic update setup failed. Review the error shown above.
)
pause
exit /b %DIVIDENDOS_EXIT%
