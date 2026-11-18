@echo off
setlocal DisableDelayedExpansion
set "FRELLED_ISOLATED=1"
call "%~dp0Open_FRELLED.cmd" %*
exit /b %errorlevel%
