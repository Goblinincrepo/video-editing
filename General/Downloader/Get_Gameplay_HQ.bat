@echo off
setlocal
echo Goblin Inc - 1920x1080 only - native frame rate - video only
set "cliproot=%~dp0"
powershell.exe -NoProfile -Command "& ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $env:cliproot 'Download.ps1')))) -Root $env:cliproot"
if errorlevel 1 (echo Check the error above. & pause & exit /b 1)
pause
