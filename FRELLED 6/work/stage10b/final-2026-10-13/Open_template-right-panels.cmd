@echo off
rem FRELLED generated trusted-file launcher
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "FRELLED_LAUNCHER=%~dp0..\..\..\Open_FRELLED_v6.0.0_dev.cmd"
if not exist "%FRELLED_LAUNCHER%" set "FRELLED_LAUNCHER=C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\Open_FRELLED_v6.0.0_dev.cmd"
"%FRELLED_LAUNCHER%" "%~dp0template-right-panels.blend"
