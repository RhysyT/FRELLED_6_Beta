@echo off
setlocal DisableDelayedExpansion
if defined FRELLED_BLENDER (
    for %%I in ("%FRELLED_BLENDER%") do set "FRELLED_PREVIEW_PYTHON=%%~dpI5.2\python\bin\python.exe"
) else (
    set "FRELLED_PREVIEW_PYTHON=%~dp0..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe"
)
"%FRELLED_PREVIEW_PYTHON%" -B "%~dp0tools\preview_particle_precision.py" --launch %*
