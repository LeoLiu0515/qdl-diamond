@echo off
rem Opens qdlmove with FAKE stages and one sample already set up ("Practice diamond (11/24)"),
rem to try the window without the setup. Double-click this file. No hardware is used.
rem Its samples are kept in the folder sim_samples, apart from the real ones.
rem Which Python: the PYEXE line below is the lab PC's conda environment. If that file is not there
rem (for example on a laptop), the "python" found on the PATH is used instead (it needs numpy, PyYAML,
rem pyserial and nidaqmx; see docs/qdlmove-cavity-navigator.md). You can also set PYEXE yourself.
if not defined PYEXE set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
if not exist "%PYEXE%" set PYEXE=python
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
set TOOLS=%CD%\tools
if not exist sim_samples mkdir sim_samples
cd sim_samples
"%PYEXE%" "%TOOLS%\run_qdlmove_sim_ready.py"
pause
