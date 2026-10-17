@echo off
setlocal DisableDelayedExpansion
call "%~dp0FRELLED 6\Open_FRELLED_v6.0.0_dev.cmd" %*
exit /b %errorlevel%
