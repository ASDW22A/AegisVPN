@echo off
cd /d "%~dp0"
if exist "%~dp0AegisVPN.exe" (
  start "" "%~dp0AegisVPN.exe"
  exit /b
)
set PY=python
where python >nul 2>nul || set PY=py
%PY% AegisVPN.py
pause
