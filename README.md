# INCA Coastal - Significant Wave Height Analysis

A comprehensive toolkit for processing and visualizing significant wave height (SWH) data from coastal ocean models. This project provides automated workflows for computing multi-year statistics and generating publication-quality maps using Python scientific computing tools.

## 🌊 Project Overview

This toolkit processes NetCDF files containing significant wave height data on unstructured meshes and computes 5-year statistics (mean, maximum, 90th and 99th percentiles) for specified time periods. The results are visualized as professional cartographic maps using Cartopy.

## 📋 Features

- **Automated data processing** of multiple NetCDF files using xarray and dask
- **Statistical analysis** with 5-year moving windows around target years
- **Professional visualization** with cartographic projections and map features
- **Configurable time periods** and statistics
- **Publication-ready outputs** at 300 DPI resolution
- **Complete documentation** and environment setup

## 🛠️ Requirements

- **Python 3.13+**
- **Conda/Miniconda/Miniforge** for environment management
- **Required packages**: numpy, scipy, matplotlib, xarray, netcdf4, dask, cartopy

## 🚀 Quick Start

### 1. Environment Setup

Create the conda environment from the provided specification:

```bash
conda env create -f environment.yml
conda activate inca-coastal
```

For detailed setup instructions, see [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md).

### 2. Data Processing

Process NetCDF files and compute statistics:

```bash
# Windows
run_swh_processing.bat

# Or manually
python process_swh_statistics.py
```

### 3. Visualization

Generate maps and plots:

```bash
# Windows
run_visualization.bat

# Or manually
python visualize_swh_statistics.py
```

## 📁 Repository Structure

```
├── environment.yml              # Conda environment specification
├── ENVIRONMENT_SETUP.md         # Detailed setup instructions
├── process_swh_statistics.py    # Main data processing script
├── visualize_swh_statistics.py  # Visualization script
├── run_swh_processing.bat       # Windows batch file for processing
├── run_visualization.bat        # Windows batch file for visualization
└── README.md                    # This file
```

## 📊 Data Processing

The processing script (`process_swh_statistics.py`) performs the following operations:

1. **Loads multiple NetCDF files** using xarray's multifile capabilities
2. **Extracts 5-year periods** around target years (2000, 2006, 2012, 2018, 2021)
3. **Computes statistics** for each period:
   - Mean significant wave height
   - Maximum significant wave height
   - 90th percentile
   - 99th percentile
4. **Saves results** to a single NetCDF file with proper metadata

### Input Data Format

- **Coordinates**: `x`, `y` (unstructured mesh nodes)
- **Variables**: Significant wave height (automatically detects `swh` or `WWM_1`)
- **Dimensions**: `(node, time)`

### Output Format

- **File**: `swh_5year_statistics.nc`
- **Dimensions**: `(year, node)`
- **Variables**: `mean`, `max`, `p90`, `p99`
- **Coordinates**: `x`, `y`, `year`

## 🗺️ Visualization

The visualization script (`visualize_swh_statistics.py`) creates:

- **Individual maps** for each statistic and year (20 files)
- **Comparison plots** showing all years for each statistic (4 files)
- **Statistics overview** showing all statistics for a reference year (1 file)

### Features

- **Automatic projection detection** based on coordinate ranges
- **Professional cartographic elements** (coastlines, borders, gridlines)
- **Appropriate colormaps** for different statistics
- **High-resolution output** (300 DPI) suitable for publications

## ⚙️ Configuration

### Processing Configuration

Edit `process_swh_statistics.py` to modify:

- **Data directory**: `DATA_DIR` variable
- **Target years**: `CENTER_YEARS` list
- **Output filename**: `OUTPUT_FILE` variable

### Visualization Configuration

Edit `visualize_swh_statistics.py` to modify:

- **Input file**: `INPUT_FILE` variable
- **Output directory**: `OUTPUT_DIR` variable
- **Plot parameters**: colormaps, figure sizes, resolution

## 📈 Example Results

### Processing Output
- **Input**: 312 NetCDF files, 51,926 mesh nodes, 75,944 time steps
- **Output**: Statistics for 5 time periods covering years 2000-2021
- **File size**: ~7MB compressed NetCDF

### Visualization Output
- **Coverage**: European and North African coasts (-13.42° to 36.20° E, 29.40° to 71.73° N)
- **Statistics ranges**:
  - Mean SWH: 0.000 to 3.465 m
  - Maximum SWH: 0.000 to 15.566 m
  - 90th percentile: 0.000 to 5.992 m
  - 99th percentile: 0.000 to 9.849 m

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## 📄 License

This project is developed as part of the INCA Coastal research initiative.

## 🏷️ Citation

If you use this toolkit in your research, please cite:

```
INCA Coastal Project (2025). Significant Wave Height Analysis Toolkit. 
Retrieved from https://github.com/[username]/inca-coastal
```

## 📞 Contact

For questions or support, please open an issue in this repository.

---

**Generated**: October 2025  
**Version**: 1.0.0  
**Maintainer**: INCA Coastal Project