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
"%PHASE4_BLENDER%" --disable-autoexec --python-exit-code 1 --python "%~dp0phase4_vector_demo.py" -- %*
