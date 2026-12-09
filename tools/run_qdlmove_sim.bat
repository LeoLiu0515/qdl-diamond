@echo off
rem Opens qdlmove with FAKE stages (no hardware). Double-click this file.
rem It uses the code in this folder only; it does not change anything installed.
rem Its samples are kept in the folder sim_samples, apart from the real ones.
rem If it says "python.exe not found", change the environment name on the next line.
set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
set TOOLS=%CD%\tools
if not exist sim_samples mkdir sim_samples
cd sim_samples
"%PYEXE%" "%TOOLS%\run_qdlmove_sim.py"
pause
