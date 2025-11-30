@echo off
REM Script to run SSH statistics processing
REM 
REM This script runs the Python script to process sea surface height NetCDF files 
REM and compute 5-year statistics.

echo Starting SSH statistics processing...
echo.

REM Activate conda and run
echo Activating conda environment and running script...
call D:\Programs\Miniforge3-25.3.1\condabin\conda.bat activate default
python process_ssh_statistics.py

REM Check if script completed successfully
if errorlevel 1 (
    echo ERROR: Script execution failed
    pause
    exit /b 1
)

echo.
echo Processing completed successfully!
echo Output file: ssh_5year_statistics.nc
echo.
pause
