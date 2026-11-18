@echo off
setlocal DisableDelayedExpansion
set "PYTHONDONTWRITEBYTECODE=1"
set "FRELLED_FILE=%~dp0FRELLED_v6.0.0_dev.blend"
if not "%~1"=="" set "FRELLED_FILE=%~f1"
cd /d "%~dp0"
if not defined FRELLED_BLENDER if exist "%~dp0..\blender-5.2.1-windows-x64\blender.exe" set "FRELLED_BLENDER=%~dp0..\blender-5.2.1-windows-x64\blender.exe"
if not defined FRELLED_BLENDER if exist "%~dp0..\..\blender-5.2.1-windows-x64\blender.exe" set "FRELLED_BLENDER=%~dp0..\..\blender-5.2.1-windows-x64\blender.exe"
if not defined FRELLED_BLENDER for %%I in (blender.exe) do set "FRELLED_BLENDER=%%~$PATH:I"
if not defined FRELLED_BLENDER goto blender_missing
if not exist "%FRELLED_BLENDER%" goto blender_missing
if not exist "%FRELLED_FILE%" (
    echo FRELLED file not found: "%FRELLED_FILE%"
    pause
    exit /b 1
)
if "%FRELLED_ISOLATED%"=="1" goto isolated
start "FRELLED 6" "%FRELLED_BLENDER%" --start-console --enable-autoexec "%FRELLED_FILE%" --python "%~dp0viewer\launch_keymap.py"
exit /b %errorlevel%
:isolated
for %%I in ("%FRELLED_BLENDER%") do set "FRELLED_PYTHON=%%~dpI5.2\python\bin\python.exe"
"%FRELLED_PYTHON%" -I -B "%~dp0launch_profile.py" --blender "%FRELLED_BLENDER%" "%FRELLED_FILE%"
exit /b %errorlevel%
:blender_missing
echo Blender was not found. Set FRELLED_BLENDER to the full path of blender.exe.
pause
exit /b 1
