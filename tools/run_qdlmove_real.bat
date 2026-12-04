@echo off
rem Opens qdlmove with the REAL stages, using the code in this folder.
rem It does not change anything installed. Close any other qdlmove first
rem (two programs cannot use the same serial port).
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
python -m qdlutils.applications.qdlmove.main
pause
