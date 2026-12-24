@echo off
rem Builds the web and Windows versions into the dist folder. Close the app first.
python "%~dp0desktop\build.py"
pause
