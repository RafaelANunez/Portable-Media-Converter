@echo off
title Launching Media Studio Pro
echo Starting application...

:: Using pythonw.exe prevents the console window from staying open
start "" pythonw "portable_converter.py"

exit