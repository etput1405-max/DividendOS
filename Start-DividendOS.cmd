@echo off
setlocal
set "DIVIDENDOS_LAUNCHER=%~dp0start_app.ps1"
if not exist "%DIVIDENDOS_LAUNCHER%" (
  echo.
  echo ERROR: DividendOS cannot find start_app.ps1.
  echo.
  echo Do not run this file directly inside the ZIP preview.
  echo 1. Close this window.
  echo 2. Right-click the DividendOS ZIP and select "Extract All".
  echo 3. Open the extracted DividendOS folder.
  echo 4. Double-click Start-DividendOS.cmd again.
  echo.
  if not defined DIVIDENDOS_NO_PAUSE pause
  exit /b 2
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%DIVIDENDOS_LAUNCHER%" %*
set "DIVIDENDOS_EXIT=%ERRORLEVEL%"
if not "%DIVIDENDOS_EXIT%"=="0" (
  echo.
  echo DividendOS failed to start. Review the error shown above.
  pause
)
exit /b %DIVIDENDOS_EXIT%
