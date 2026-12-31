@echo off
rem Uploads the project, logo and screenshots to GitHub. Run from the project folder.
cd /d "%~dp0"
for %%f in (assets\oxygen.png assets\oxygen.ico docs\screenshots\chat.png README.md ai_workspace.py ai_workspace_ui.py local_models.py previews.py access.py) do (
  if not exist "%%f" echo Missing: %%f && goto :fail
)
set "REPO=%TEMP%\oxygen-publish"
if exist "%REPO%" rmdir /s /q "%REPO%"
git clone https://github.com/winserendipity/Oxygen.git "%REPO%" || goto :fail
for %%f in (*.py README.md requirements.txt .gitignore build.bat installer.iss publish.bat) do copy /y "%%f" "%REPO%" >nul
xcopy /e /i /y assets "%REPO%\assets" >nul || goto :fail
xcopy /e /i /y docs "%REPO%\docs" >nul || goto :fail
cd /d "%REPO%"
git add -A
git status
echo.
echo Check the list above. Close this window to cancel, or
pause
git commit -m "Add logo, screenshots, installer and latest code" || goto :fail
git push || goto :fail
echo Uploaded.
pause
exit /b 0

:fail
echo Stopped. See the message above.
pause
exit /b 1
