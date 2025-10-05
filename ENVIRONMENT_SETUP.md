# INCA Coastal Project - Environment Setup

This document provides instructions for setting up the conda environment for the INCA Coastal project.

## Prerequisites

- Conda or Miniconda/Miniforge installed on your system
- Git (for cloning the repository)

## Environment Setup

### Method 1: Using environment.yml file (Recommended)

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd inca-coastal
   ```

2. Create the environment from the YAML file:
   ```bash
   conda env create -f environment.yml
   ```

3. Activate the environment:
   ```bash
   conda activate inca-coastal
   ```

### Method 2: Manual creation

If you prefer to create the environment manually or need to customize it:

1. Create a new conda environment:
   ```bash
   conda create -n inca-coastal python=3.13 numpy scipy matplotlib xarray netcdf4 -y
   ```

2. Activate the environment:
   ```bash
   conda activate inca-coastal
   ```

## Environment Details

- **Environment Name:** inca-coastal
- **Python Version:** 3.13.7
- **Primary Packages:**
  - numpy: Scientific computing with arrays
  - scipy: Scientific computing algorithms
  - matplotlib: Plotting and visualization
  - xarray: N-dimensional labeled arrays
  - netcdf4: NetCDF file format support
  - cartopy: Cartographic projections and geospatial data processing

## Development Environment Configuration

### Environment Paths (System-specific)
- **Environment Path**: `D:\Programs\Miniforge3-25.3.1\envs\inca-coastal`
- **Activation Command**: `call D:\Programs\Miniforge3-25.3.1\Scripts\activate.bat inca-coastal`
- **Direct Python Path**: `D:\Programs\Miniforge3-25.3.1\envs\inca-coastal\python.exe`

### Quick Setup Scripts
To activate the environment quickly, you can use:
```batch
activate_env.bat
```

This batch file automatically activates the conda environment and provides a ready-to-use command prompt.

## Updating the Environment

To update the environment.yml file with current packages:

```bash
conda activate inca-coastal
conda env export > environment.yml
```

To update an existing environment from the YAML file:

```bash
conda env update -f environment.yml --prune
```

## Removing the Environment

If you need to remove the environment:

```bash
conda env remove -n inca-coastal
```

## Troubleshooting

### Conda not found
If you get a "conda not found" error, you may need to:

1. Initialize conda for your shell:
   ```bash
   conda init
   ```

2. Restart your terminal/shell

3. Or use the full path to conda (Windows example):
   ```powershell
   D:\Programs\Miniforge3-25.3.1\Scripts\conda.exe create -n inca-coastal ...
   ```

### Environment activation issues
- Make sure conda is properly initialized in your shell
- Try restarting your terminal after conda initialization
- On Windows, you might need to use `activate` instead of `conda activate`

## Additional Notes

- This environment is specifically configured for coastal data analysis and modeling
- All packages are installed from conda-forge channel for better compatibility
- The environment includes all necessary dependencies for working with NetCDF files and scientific data processing

## Project Structure

### Main Scripts
- **SWH Processing**: Scripts located in `swh/` directory for significant wave height analysis
- **SLA Analysis**: Scripts located in `rsl/` directory for sea level anomaly processing

### Quick Run Scripts
- `run_sla_visualization.bat` - Execute SLA visualization with proper environment activation
- `activate_env.bat` - Quick environment activation

### Data Processing
- SWH data: Processed and visualized through scripts in `swh/` directory
- SLA data: Copernicus Marine data analysis through scripts in `rsl/` directory
- All outputs saved to `plots/` directory with appropriate subdirectories