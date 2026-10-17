@echo off
cd /d "%~dp0"
set "FRELLED_BLENDER=%~dp0..\blender-5.2.1-windows-x64\blender.exe"
if not exist "%FRELLED_BLENDER%" set "FRELLED_BLENDER=C:\Users\rhysy\Documents\Codex\FRELLED 6\blender-5.2.1-windows-x64\blender.exe"
start "FRELLED 6" "%FRELLED_BLENDER%" --enable-autoexec "%~dp0FRELLED_v6.0.0_dev.blend"
