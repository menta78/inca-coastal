@echo off
REM Script to run SWH statistics processing with the inca-coastal conda environment
REM 
REM This script activates the conda environment and runs the Python script
REM to process significant wave height NetCDF files and compute 5-year statistics.

echo Starting SWH statistics processing...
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

REM Run the Python script
echo Running SWH statistics processing script...
python process_swh_statistics.py

REM Check if script completed successfully
if errorlevel 1 (
    echo ERROR: Script execution failed
    pause
    exit /b 1
)

echo.
echo Processing completed successfully!
echo Output file: swh_5year_statistics.nc
echo.
pause