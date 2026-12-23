@echo off
rem One-time setup for the hub video tool.
cd /d "%~dp0"
echo Checking Python...
python --version || (echo Python is not installed. Install it from python.org and run this again. & pause & exit /b 1)
echo Installing the voice library...
python -m pip install --quiet edge-tts
echo Checking ffmpeg...
where ffmpeg >nul 2>nul || (echo ffmpeg is missing. Run:  winget install Gyan.FFmpeg   then open a new window and run this again. & pause & exit /b 1)
echo Checking the Google Drive folder...
if exist "G:\Shared drives\Claude Team Folders" (echo Found the team folders.) else (echo Could not find G:\Shared drives\Claude Team Folders. Open Google Drive for desktop. You can change the path in config.json.)
echo Checking GitHub...
where gh >nul 2>nul || (echo The GitHub tool is missing. Run:  winget install GitHub.cli   then:  gh auth login   ^(only needed to scan GitHub repos^))
gh auth status >nul 2>nul && (echo GitHub is logged in.) || (echo GitHub is not logged in. Run:  gh auth login   ^(only needed to scan GitHub repos^))
if not exist "config.local.json" (copy /y config.local.example.json config.local.json >nul & echo Made config.local.json. Add the team repos and the Video ideas link to it.)
echo.
echo Setup finished. Next: double-click scan.bat
pause
