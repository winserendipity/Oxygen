@echo off
rem Builds Oxygen.exe and, if Inno Setup is found, the installer.
cd /d "%~dp0"
if not exist .venv python -m venv .venv || goto :fail
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip || goto :fail
python -m pip install -r requirements.txt pyinstaller || goto :fail

rem 0 = put the browser inside the Playwright package so it gets bundled
set PLAYWRIGHT_BROWSERS_PATH=0
python -m playwright install chromium || goto :fail

pyinstaller --noconfirm --clean --windowed --name Oxygen --icon assets\oxygen.ico --collect-all playwright --collect-all webview ai_workspace_ui.py || goto :fail

set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (
  echo App built. Now open installer.iss in Inno Setup and press F9.
  pause
  exit /b 0
)
"%ISCC%" installer.iss || goto :fail
echo Done: installer\Oxygen-Setup-0.2.0.exe
pause
exit /b 0

:fail
echo Build failed. See the message above.
pause
exit /b 1
