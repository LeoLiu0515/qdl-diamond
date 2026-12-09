@echo off
rem Opens qdlmove with FAKE stages and one sample already set up ("Practice diamond (11/24)"),
rem to try the window without the setup. Double-click this file. No hardware is used.
rem Its samples are kept in the folder sim_samples, apart from the real ones.
rem If it says "python.exe not found", change the environment name on the next line.
set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
set TOOLS=%CD%\tools
if not exist sim_samples mkdir sim_samples
cd sim_samples
"%PYEXE%" "%TOOLS%\run_qdlmove_sim_ready.py"
pause
