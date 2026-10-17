@echo off
"%~dp0..\..\blender-5.2.1-windows-x64\blender.exe" --factory-startup --disable-autoexec "%~dp0M33_Eevee_5.2.1.blend" --python "%~dp0collection_switcher.py"
