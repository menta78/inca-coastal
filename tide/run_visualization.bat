@echo off
echo Running Tidal Statistics Visualization...
echo.

cd /d %~dp0

D:\Programs\Miniforge3-25.3.1\envs\default\python.exe visualize_tide_statistics.py

echo.
echo Done!
pause
