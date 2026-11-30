@echo off
rem Double-click on Windows: installs on first run (FFmpeg, Python libs, the skill), then starts Cine Studio and opens it.
setlocal
cd /d "%~dp0"
set "VENV=%USERPROFILE%\.cine\venv"
set "DEST=%USERPROFILE%\.claude\skills\cinematic-editor"
set "PROJ=%USERPROFILE%\CineProjects\Studio"
set "PYTHONUTF8=1"
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links"

if not exist "%VENV%\Scripts\python.exe" goto install
if not exist "%DEST%\scripts\studio.py" goto install
where ffmpeg >nul 2>nul || goto install
goto run

:install
echo First run: installing (a few minutes, once)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
  echo.
  echo Install stopped - see the message above.
  pause
  exit /b 1
)
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links"

:run
rem Always refresh the installed copy from this download, so a newer download takes effect immediately
if /I not "%~dp0"=="%DEST%\" robocopy "%~dp0." "%DEST%" /MIR /XD __pycache__ styles /NFL /NDL /NJH /NJS /NP >nul
curl -s http://localhost:8765/api/state >nul 2>nul && (
  start "" http://localhost:8765/
  exit /b 0
)
echo.
echo Cine Studio is starting at http://localhost:8765/
echo Your uploads are stored in %PROJ%\media
echo Keep this window open while you work. Close it to stop.
echo.
"%VENV%\Scripts\python.exe" "%DEST%\scripts\studio.py" --project "%PROJ%" --port 8765
pause
