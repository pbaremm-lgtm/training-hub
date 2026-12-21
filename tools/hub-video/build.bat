@echo off
rem Builds one video from a lesson file.
rem Usage: build.bat lessons\my-lesson.json            (build and review)
rem        build.bat lessons\my-lesson.json --add-to-hub   (also list it on the hub)
cd /d "%~dp0"
if "%~1"=="" (echo Drag a lesson file onto this file, or type:  build.bat lessons\my-lesson.json & pause & exit /b 1)
python build.py %*
echo.
pause
