@echo off
chcp 65001 >nul
cd /d "%~dp0"
title S19 - Update Site

echo ==========================================
echo   S19  Shuang Duan Zhen Rong Ku
echo   One-click update
echo ==========================================
echo.
echo [1/2] Fetching data and rebuilding (1-3 min)...
echo.

python -X utf8 build_all.py
if errorlevel 1 goto FAIL

echo.
echo [2/2] Done. Output:
echo        deploy\      (web folder)
echo        deploy.zip   (archive)
echo.
echo This step only BUILDS, it does not publish.
start "" "%~dp0deploy"
pause
exit /b 0

:FAIL
echo.
echo [FAILED] Build stopped. The live site is untouched (still the old version).
echo          Copy the error above and send it to me.
pause
exit /b 1
