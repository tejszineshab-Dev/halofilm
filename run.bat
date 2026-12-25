@echo off
setlocal
if not exist .venv\Scripts\python.exe (
    echo HALOFILM is not installed. Run install.bat first.
    exit /b 1
)
.venv\Scripts\python.exe main.py
