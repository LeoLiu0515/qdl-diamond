@echo off
rem Opens qdlmove with the REAL stages. Close any other qdlmove first (one serial port, one program).
rem It uses the code in this folder only; it does not change anything installed.
rem If it says "python.exe not found", change the environment name on the next line.
set PYEXE=%USERPROFILE%\anaconda3\envs\qdldiamond\python.exe
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
"%PYEXE%" -m qdlutils.applications.qdlmove.main
pause
