"""
Script to process significant wave height (SWH) NetCDF files and compute 5-year statistics.

This script loads all NetCDF files from the specified directory, extracts SWH data
for unstructured mesh coordinates, and computes statistics (mean, max, 90th and 99th percentiles)
for 5-year periods around the years: 2000, 2006, 2012, 2018, 2021.

Author: INCA Coastal Project
Date: October 2025
"""

import xarray as xr
import numpy as np
import pandas as pd
from pathlib import Path
import glob
import logging
from typing import List, Dict

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_netcdf_files(data_dir: str) -> xr.Dataset:
    """
    Load all NetCDF files from the specified directory using xarray multifile.
    
    Parameters:
    -----------
    data_dir : str
        Path to directory containing NetCDF files
        
    Returns:
    --------
    xr.Dataset
        Combined dataset with all files
    """
    logger.info(f"Loading NetCDF files from: {data_dir}")
    
    # Find all NetCDF files
    nc_files = glob.glob(str(Path(data_dir) / "*.nc"))
    if not nc_files:
        raise FileNotFoundError(f"No NetCDF files found in {data_dir}")
    
    logger.info(f"Found {len(nc_files)} NetCDF files")
    
    # Load all files using xarray multifile
    try:
        ds = xr.open_mfdataset(
            nc_files,
            combine='by_coords',
            data_vars='minimal',
            coords='minimal',
            compat='override'
        )
        logger.info(f"Successfully loaded dataset with dimensions: {dict(ds.dims)}")
        return ds
    except Exception as e:
        logger.error(f"Error loading NetCDF files: {e}")
        raise

def get_year_ranges(center_years: List[int]) -> Dict[int, tuple]:
    """
    Get 5-year ranges around center years.
    
    Parameters:
    -----------
    center_years : List[int]
        List of center years for statistics
        
    Returns:
    --------
    Dict[int, tuple]
        Dictionary mapping center year to (start_year, end_year)
    """
    return {year: (year - 2, year + 2) for year in center_years}

def compute_statistics(ds: xr.Dataset, year_ranges: Dict[int, tuple], swh_var: str) -> xr.Dataset:
    """
    Compute statistics for each 5-year period.
    
    Parameters:
    -----------
    ds : xr.Dataset
        Input dataset with SWH data
    year_ranges : Dict[int, tuple]
        Dictionary mapping center year to year range
    swh_var : str
        Name of the SWH variable in the dataset
        
    Returns:
    --------
    xr.Dataset
        Dataset with computed statistics
    """
    logger.info("Computing statistics for 5-year periods")
    
    results = []
    
    for center_year, (start_year, end_year) in year_ranges.items():
        logger.info(f"Processing period {start_year}-{end_year} (center: {center_year})")
        
        # Select data for the 5-year period
        period_data = ds.sel(time=slice(f'{start_year}-01-01', f'{end_year}-12-31'))
        
        if period_data.time.size == 0:
            logger.warning(f"No data found for period {start_year}-{end_year}")
            continue
        
        # Compute statistics
        stats = {
            'mean': period_data[swh_var].mean(dim='time'),
            'max': period_data[swh_var].max(dim='time'),
            'p90': period_data[swh_var].quantile(0.90, dim='time').drop_vars('quantile', errors='ignore'),
            'p99': period_data[swh_var].quantile(0.99, dim='time').drop_vars('quantile', errors='ignore')
        }
        
        # Create dataset for this period
        period_stats = xr.Dataset(
            {stat_name: stat_data for stat_name, stat_data in stats.items()},
            coords={
                'x': period_data['x'],
                'y': period_data['y'],
                'year': center_year
            }
        )
        
        # Add year dimension
        period_stats = period_stats.expand_dims('year')
        results.append(period_stats)
        
        logger.info(f"Completed statistics for {center_year}")
    
    # Combine all periods
    if results:
        combined_stats = xr.concat(results, dim='year')
        logger.info("Successfully computed all statistics")
        return combined_stats
    else:
        raise ValueError("No statistics computed - check data availability")

def save_results(ds: xr.Dataset, output_file: str):
    """
    Save results to NetCDF file.
    
    Parameters:
    -----------
    ds : xr.Dataset
        Dataset with computed statistics
    output_file : str
        Output file path
    """
    logger.info(f"Saving results to: {output_file}")
    
    # Add metadata
    ds.attrs.update({
        'title': 'Significant Wave Height 5-Year Statistics',
        'description': 'Statistics (mean, max, 90th and 99th percentiles) computed for 5-year periods',
        'center_years': '2000, 2006, 2012, 2018, 2021',
        'created_by': 'INCA Coastal Project',
        'creation_date': pd.Timestamp.now().isoformat(),
        'coordinate_system': 'Unstructured mesh (x, y coordinates)'
    })
    
    # Add variable metadata
    ds['mean'].attrs.update({
        'long_name': 'Mean significant wave height',
        'units': 'm',
        'description': '5-year mean of significant wave height'
    })
    
    ds['max'].attrs.update({
        'long_name': 'Maximum significant wave height',
        'units': 'm',
        'description': '5-year maximum of significant wave height'
    })
    
    ds['p90'].attrs.update({
        'long_name': '90th percentile significant wave height',
        'units': 'm',
        'description': '5-year 90th percentile of significant wave height'
    })
    
    ds['p99'].attrs.update({
        'long_name': '99th percentile significant wave height',
        'units': 'm',
        'description': '5-year 99th percentile of significant wave height'
    })
    
    # Save to file
    ds.to_netcdf(output_file)
    logger.info("Results saved successfully")

def main():
    """
    Main function to execute the complete workflow.
    """
    # Configuration
    DATA_DIR = r"D:\DATA\contractJrcXGrazia_inca_coastal\swh"
    OUTPUT_FILE = "swh_5year_statistics.nc"
    CENTER_YEARS = [2000, 2006, 2012, 2018, 2021]
    
    try:
        # Load data
        dataset = load_netcdf_files(DATA_DIR)
        
        # Print dataset info
        logger.info("Dataset information:")
        logger.info(f"Dimensions: {dict(dataset.dims)}")
        logger.info(f"Data variables: {list(dataset.data_vars)}")
        logger.info(f"Coordinates: {list(dataset.coords)}")
        
        # Check if required variables exist
        # The significant wave height variable might be named differently
        swh_var = None
        if 'swh' in dataset.data_vars:
            swh_var = 'swh'
        elif 'WWM_1' in dataset.data_vars:
            swh_var = 'WWM_1'
        else:
            raise ValueError(f"SWH variable not found. Available variables: {list(dataset.data_vars)}")
        
        logger.info(f"Using SWH variable: {swh_var}")
        
        if 'x' not in dataset.data_vars or 'y' not in dataset.data_vars:
            raise ValueError("Coordinates 'x' and 'y' not found in dataset")
        
        # Get year ranges
        year_ranges = get_year_ranges(CENTER_YEARS)
        logger.info(f"Processing year ranges: {year_ranges}")
        
        # Compute statistics
        statistics = compute_statistics(dataset, year_ranges, swh_var)
        
        # Save results
        save_results(statistics, OUTPUT_FILE)
        
        # Print summary
        logger.info("\n" + "="*50)
        logger.info("PROCESSING COMPLETE")
        logger.info("="*50)
        logger.info(f"Input directory: {DATA_DIR}")
        logger.info(f"Output file: {OUTPUT_FILE}")
        logger.info(f"Processed years: {CENTER_YEARS}")
        logger.info(f"Output dimensions: {dict(statistics.dims)}")
        logger.info(f"Statistics computed: {list(statistics.data_vars)}")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise

if __name__ == "__main__":
    main()