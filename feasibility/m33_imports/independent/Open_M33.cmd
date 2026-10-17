@echo off
"%~dp0..\..\..\blender-5.2.1-windows-x64\blender.exe" --factory-startup --disable-autoexec "%~dp0M33.blend" --python "%~dp0..\..\m33_materials\collection_switcher.py"
