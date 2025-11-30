@echo off
REM Script to run SSH statistics visualization with the inca-coastal conda environment
REM 
REM This script runs the Python script to create maps and plots of the sea surface height statistics.

echo Starting SSH statistics visualization...
echo.

REM Run the visualization script with the default conda environment Python
echo Running SSH visualization script...
D:\Programs\Miniforge3-25.3.1\envs\default\python.exe visualize_ssh_statistics.py

REM Check if script completed successfully
if errorlevel 1 (
    echo ERROR: Visualization script execution failed
    pause
    exit /b 1
)

echo.
echo Visualization completed successfully!
echo Check the 'plots' directory for generated maps and figures.
echo.
pause
