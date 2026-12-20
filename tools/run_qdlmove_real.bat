@echo off
rem Opens qdlmove with the REAL stages. Close any other qdlmove first (one serial port, one program).
rem It uses the code in this folder only; it does not change anything installed.
rem Everyone's samples are kept in the folder cavity_samples, in this folder. Do not delete it.
rem Which Python: the PYEXE line below is the lab PC's conda environment. If that file is not there
rem (for example on a laptop), the "python" found on the PATH is used instead (it needs numpy, PyYAML,
rem pyserial and nidaqmx; see docs/qdlmove-cavity-navigator.md). You can also set PYEXE yourself.
if not defined PYEXE set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
if not exist "%PYEXE%" set PYEXE=python
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
"%PYEXE%" -m qdlutils.applications.qdlmove.main
pause
