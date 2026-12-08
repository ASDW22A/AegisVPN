@echo off
cd /d "%~dp0"
set PY=python
where python >nul 2>nul || set PY=py
if not exist client\nodes.json %PY% server\gen_nodes.py --dry-run
start "" http://127.0.0.1:8750
%PY% client\aegis.py
pause
