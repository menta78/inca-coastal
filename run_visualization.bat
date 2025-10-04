@echo off
REM Script to run SWH statistics visualization with the inca-coastal conda environment
REM 
REM This script activates the conda environment and runs the Python script
REM to create maps and plots of the significant wave height statistics.

echo Starting SWH statistics visualization...
echo.

REM Activate the conda environment
echo Activating inca-coastal conda environment...
call D:\Programs\Miniforge3-25.3.1\Scripts\activate.bat inca-coastal

REM Check if activation was successful
if errorlevel 1 (
    echo ERROR: Failed to activate conda environment
    pause
    exit /b 1
)

echo Environment activated successfully.
echo.

REM Run the visualization script
echo Running SWH visualization script...
python visualize_swh_statistics.py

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