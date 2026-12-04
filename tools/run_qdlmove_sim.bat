@echo off
rem Opens qdlmove with FAKE stages (no hardware). Double-click this file.
rem It uses the code in this folder only; it does not change anything installed.
rem If it says "python.exe not found", change the environment name on the next line.
set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
"%PYEXE%" tools\run_qdlmove_sim.py
pause
