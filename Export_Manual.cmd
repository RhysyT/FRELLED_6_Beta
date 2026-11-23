@echo off
setlocal DisableDelayedExpansion
set "FRELLED_EXPORT_PYTHON="
if defined FRELLED_BLENDER for %%I in ("%FRELLED_BLENDER%") do set "FRELLED_EXPORT_PYTHON=%%~dpI5.2\python\bin\python.exe"
if not defined FRELLED_EXPORT_PYTHON if exist "%~dp0..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe" set "FRELLED_EXPORT_PYTHON=%~dp0..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe"
if not defined FRELLED_EXPORT_PYTHON for %%I in (python.exe) do set "FRELLED_EXPORT_PYTHON=%%~$PATH:I"
if not defined FRELLED_EXPORT_PYTHON goto missing_python
"%FRELLED_EXPORT_PYTHON%" -I -B "%~dp0tools\export_manual.py" %*
set "FRELLED_EXPORT_RESULT=%errorlevel%"
if "%~1"=="" pause
exit /b %FRELLED_EXPORT_RESULT%
:missing_python
echo Python was not found. FRELLED_BLENDER can select the Blender executable whose Python should be used.
pause
exit /b 1
