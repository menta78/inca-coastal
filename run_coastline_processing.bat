@echo off
REM Run coastline processing and visualization
REM INCA Coastal Project - December 2025

echo ============================================
echo INCA Coastal - Coastline Processing
echo ============================================
echo.

cd /d %~dp0

REM Activate conda environment and run processing
call D:\Programs\Miniforge3-25.3.1\condabin\conda.bat activate default

echo Running coastline processing...
python coastline\process_coastline.py
if errorlevel 1 (
    echo ERROR: Coastline processing failed!
    pause
    exit /b 1
)

echo.
echo Running coastline visualization...
python coastline\visualize_coastline.py
if errorlevel 1 (
    echo ERROR: Coastline visualization failed!
    pause
    exit /b 1
)

echo.
echo ============================================
echo Coastline processing complete!
echo Output: coastline\coastline_europe.nc
echo Plots: plots\coastline_*.png
echo ============================================
pause
