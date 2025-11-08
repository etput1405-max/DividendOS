@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0configure_api_keys.ps1"
set "DIVIDENDOS_EXIT=%ERRORLEVEL%"
if not "%DIVIDENDOS_EXIT%"=="0" (
  echo.
  echo DividendOS API key setup failed. Review the error shown above.
)
echo.
pause
exit /b %DIVIDENDOS_EXIT%
