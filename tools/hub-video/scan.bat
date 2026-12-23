@echo off
rem Looks through the team Drive folders and approved GitHub repos for teaching material that is not on the hub yet.
rem Usage: scan.bat            (all teams)      scan.bat Avner        (one team)
cd /d "%~dp0"
if "%~1"=="" (python scan.py) else (python scan.py --team "%~1")
echo.
echo The list is also saved in .local\candidates.md
pause
