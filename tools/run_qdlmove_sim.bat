@echo off
rem Opens qdlmove with FAKE stages (no hardware). Double-click this file.
rem It uses the code in this folder only; it does not change anything installed.
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
python tools\run_qdlmove_sim.py
pause
