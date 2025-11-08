@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_data_update.ps1"
set "DIVIDENDOS_EXIT=%ERRORLEVEL%"
echo.
if not "%DIVIDENDOS_EXIT%"=="0" (
  echo DividendOS data update failed. Review data\private\logs.
) else (
  echo DividendOS data update finished.
)
pause
exit /b %DIVIDENDOS_EXIT%
