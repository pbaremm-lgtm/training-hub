@echo off
rem Installs the /hub-video command into Claude Code for this Windows user.
set "DEST=%USERPROFILE%\.claude\skills\hub-video"
mkdir "%DEST%" 2>nul
copy /y "%~dp0SKILL.md" "%DEST%\SKILL.md" >nul
rem Remember where this folder is, so the skill can find the tool.
echo %~dp0> "%DEST%\tool-path.txt"
echo Installed. Open Claude Code and type:  /hub-video
pause
