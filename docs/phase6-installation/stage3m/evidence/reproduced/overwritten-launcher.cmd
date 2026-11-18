@echo off
rem FRELLED generated trusted-file launcher
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "FRELLED_ISOLATED=1"
set "FRELLED_PROFILE_DIR=C:\Users\rhysy\Documents\Codex\FRELLED 6\Beta Release Testing\m-9ikgbz9x\p"
set "FRELLED_LAUNCHER=%~dp0..\p\resources\extensions\frelled_h\frelled_stage3h\Open_FRELLED_v6.0.0_dev.cmd"
if not exist "%FRELLED_LAUNCHER%" set "FRELLED_LAUNCHER=C:\Users\rhysy\Documents\Codex\FRELLED 6\Beta Release Testing\m-9ikgbz9x\p\resources\extensions\frelled_h\frelled_stage3h\Open_FRELLED_v6.0.0_dev.cmd"
"%FRELLED_LAUNCHER%" "%~dp0Science.blend"
