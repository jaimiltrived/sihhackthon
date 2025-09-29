@echo off
echo ============================
echo Building attendance.exe ...
echo ============================
python -m PyInstaller --onefile --noconsole attendance.py
echo.
echo Build finished!
echo Your exe is in the "dist" folder.
pause

