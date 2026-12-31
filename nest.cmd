@echo off
rem Starts ./nest with the shell that comes with Git, from cmd or PowerShell.
setlocal
for /f "delims=" %%i in ('git --exec-path') do set "core=%%i"
"%core%/../../../bin/sh.exe" "%~dp0nest" %*
exit /b %errorlevel%
