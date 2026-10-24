@echo off
setlocal
for %%I in ("%~dp0..") do set "PHASE4_REPO=%%~fI"
set "PHASE4_BLENDER=%PHASE4_REPO%\..\blender-5.2.1-windows-x64\blender.exe"
if defined FRELLED_BLENDER set "PHASE4_BLENDER=%FRELLED_BLENDER%"
if not defined FRELLED_WORK_DIR set "FRELLED_WORK_DIR=%TEMP%\FRELLED-phase4"
set "BLENDER_USER_CONFIG=%FRELLED_WORK_DIR%\config"
if not exist "%BLENDER_USER_CONFIG%" mkdir "%BLENDER_USER_CONFIG%"
if not exist "%PHASE4_BLENDER%" (
  echo Blender not found. Set FRELLED_BLENDER to its full path.
  pause
  exit /b 1
)
set "PHASE4_MODE=%~1"
if not defined PHASE4_MODE set "PHASE4_MODE=gpu_splats"
set "PHASE4_COUNT=%~2"
if not defined PHASE4_COUNT set "PHASE4_COUNT=100000"
if not exist "%FRELLED_WORK_DIR%\phase4-particles\frame-%PHASE4_COUNT%-7.npy" (
  "%PHASE4_BLENDER%" --background --factory-startup --disable-autoexec --python-exit-code 1 --python "%~dp0phase4_feasibility.py" -- --prepare
  if errorlevel 1 exit /b 1
)
"%PHASE4_BLENDER%" --disable-autoexec --python "%~dp0phase4_feasibility.py" -- --demo "%PHASE4_MODE%" "%PHASE4_COUNT%"
