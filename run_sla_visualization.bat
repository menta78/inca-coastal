@echo off
REM Script to run SLA visualization with the inca-coastal conda environment
REM 
REM This script activates the conda environment and runs the Python script
REM to visualize sea level anomaly data from mean_sla_5yr_points.nc

echo Starting SLA visualization...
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

REM Change to RSL directory
cd /d "%~dp0rsl"

REM Run the Python script
echo Running SLA visualization script...
python visualize_sla_statistics.py

REM Check if script completed successfully
if errorlevel 1 (
    echo ERROR: Script execution failed
    pause
    exit /b 1
)

echo.
echo Visualization completed successfully!
echo Output plots saved in: plots/sla/
echo.
pause