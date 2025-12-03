"""
Visualization script for tidal statistics (FES2022) using Cartopy.

This script creates maps showing the spatial distribution of tidal statistics
(mean, 90th and 99th percentiles of daily max tidal elevation) for different time periods.

Author: INCA Coastal Project
Date: December 2025
"""

import xarray as xr
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Set backend before importing pyplot
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER
import matplotlib.colors as mcolors
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_statistics_data(file_path: str) -> xr.Dataset:
    """
    Load the tidal statistics dataset.
    
    Parameters:
    -----------
    file_path : str
        Path to the statistics NetCDF file
        
    Returns:
    --------
    xr.Dataset
        Loaded statistics dataset
    """
    logger.info(f"Loading statistics data from: {file_path}")
    ds = xr.open_dataset(file_path)
    logger.info(f"Dataset loaded with {len(ds.year)} years and {len(ds.point)} points")
    return ds

def determine_projection_and_extent(lon, lat):
    """
    Determine appropriate map projection and extent based on coordinate ranges.
    
    Parameters:
    -----------
    lon, lat : array-like
        Coordinate arrays
        
    Returns:
    --------
    tuple
        (projection, extent)
    """
    lon_min, lon_max = float(np.nanmin(lon)), float(np.nanmax(lon))
    lat_min, lat_max = float(np.nanmin(lat)), float(np.nanmax(lat))
    
    logger.info(f"Coordinate ranges: Lon=[{lon_min:.2f}, {lon_max:.2f}], Lat=[{lat_min:.2f}, {lat_max:.2f}]")
    
    # Use PlateCarree for geographic coordinates
    logger.info("Using PlateCarree projection (geographic coordinates)")
    projection = ccrs.PlateCarree()
    # Add some padding to the extent
    padding_lon = (lon_max - lon_min) * 0.05
    padding_lat = (lat_max - lat_min) * 0.05
    extent = [lon_min - padding_lon, lon_max + padding_lon, 
              lat_min - padding_lat, lat_max + padding_lat]
    
    return projection, extent

def create_colormap_and_levels(data, stat_name):
    """
    Create appropriate colormap and contour levels for different statistics.
    
    Parameters:
    -----------
    data : array-like
        Data values for determining levels
    stat_name : str
        Name of the statistic (mean, pct90, pct99)
        
    Returns:
    --------
    tuple
        (colormap, levels, label, vmin, vmax)
    """
    # Remove NaN values for level calculation
    valid_data = data[~np.isnan(data)]
    
    if len(valid_data) == 0:
        logger.warning("No valid data found for colormap creation")
        return plt.cm.viridis, np.linspace(0, 1, 11), "Tidal Elevation (m)", 0, 1
    
    data_min = 0  # Fixed minimum
    data_max = 3  # Fixed maximum
    
    # Define colormaps and level strategies for different statistics
    if stat_name == 'mean':
        cmap = plt.cm.Blues
        levels = np.linspace(data_min, data_max, 15)
        label = "Mean Daily Max Tidal Elevation (m)"
    elif stat_name == 'pct90':
        cmap = plt.cm.Oranges
        levels = np.linspace(data_min, data_max, 15)
        label = "90th Percentile Tidal Elevation (m)"
    elif stat_name == 'pct99':
        cmap = plt.cm.plasma
        levels = np.linspace(data_min, data_max, 15)
        label = "99th Percentile Tidal Elevation (m)"
    else:
        cmap = plt.cm.viridis
        levels = np.linspace(data_min, data_max, 15)
        label = "Tidal Elevation (m)"
    
    logger.info(f"Created colormap for {stat_name}: {data_min:.3f} to {data_max:.3f} m")
    return cmap, levels, label, data_min, data_max

def create_single_map(ds, year, stat_name, projection, extent, output_dir):
    """
    Create a single map for a specific year and statistic.
    
    Parameters:
    -----------
    ds : xr.Dataset
        Statistics dataset
    year : int
        Year to plot
    stat_name : str
        Statistic to plot
    projection : cartopy projection
        Map projection
    extent : list
        Map extent [lon_min, lon_max, lat_min, lat_max]
    output_dir : str
        Output directory for saving figures
    """
    logger.info(f"Creating map for {stat_name} - year {year}")
    
    # Extract data for the specific year and statistic
    data = ds[stat_name].sel(year=year)
    lon = ds.lon.values
    lat = ds.lat.values
    
    # Create figure and axis
    fig = plt.figure(figsize=(12, 8))
    ax = plt.axes(projection=projection)
    
    # Set map extent
    ax.set_extent(extent, crs=projection)
    
    # Add map features
    ax.add_feature(cfeature.COASTLINE, linewidth=0.8)
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.5)
    ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.3)
    
    # Add gridlines
    gl = ax.gridlines(crs=projection, draw_labels=True, linewidth=0.5, 
                      color='gray', alpha=0.5, linestyle='--')
    gl.top_labels = False
    gl.right_labels = False
    gl.xformatter = LONGITUDE_FORMATTER
    gl.yformatter = LATITUDE_FORMATTER
    
    # Create colormap and levels
    cmap, levels, label, vmin, vmax = create_colormap_and_levels(data.values, stat_name)
    
    # Create scatter plot
    scatter = ax.scatter(lon, lat, c=data.values, cmap=cmap, 
                        s=1, alpha=0.8, transform=projection,
                        vmin=vmin, vmax=vmax)
    
    # Add colorbar
    cbar = plt.colorbar(scatter, ax=ax, orientation='vertical', 
                       fraction=0.046, pad=0.04, shrink=0.8)
    cbar.set_label(label, fontsize=12)
    
    # Set title
    plt.title(f'{label} - {year}\n5-year period: {year-2}-{year+2}', 
              fontsize=14, fontweight='bold')
    
    # Save figure
    output_path = Path(output_dir) / f'tide_{stat_name}_{year}.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                facecolor='white', edgecolor='none')
    logger.info(f"Saved map: {output_path}")
    
    plt.close()

def create_comparison_plot(ds, stat_name, projection, extent, output_dir):
    """
    Create a comparison plot showing all years for a single statistic.
    
    Parameters:
    -----------
    ds : xr.Dataset
        Statistics dataset
    stat_name : str
        Statistic to plot
    projection : cartopy projection
        Map projection
    extent : list
        Map extent
    output_dir : str
        Output directory for saving figures
    """
    logger.info(f"Creating comparison plot for {stat_name}")
    
    years = ds.year.values
    n_years = len(years)
    
    # Calculate subplot layout
    n_cols = min(3, n_years)
    n_rows = int(np.ceil(n_years / n_cols))
    
    # Create figure with subplots
    fig = plt.figure(figsize=(6 * n_cols, 5 * n_rows))
    
    # Get global colormap range for consistency
    all_data = ds[stat_name].values
    cmap, levels, label, vmin, vmax = create_colormap_and_levels(all_data, stat_name)
    
    lon = ds.lon.values
    lat = ds.lat.values
    
    for i, year in enumerate(years):
        ax = plt.subplot(n_rows, n_cols, i + 1, projection=projection)
        
        # Set map extent
        ax.set_extent(extent, crs=projection)
        
        # Add map features
        ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
        ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.3)
        ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.2)
        
        # Extract data
        data = ds[stat_name].sel(year=year)
        
        # Create scatter plot
        scatter = ax.scatter(lon, lat, c=data.values, cmap=cmap, 
                           s=0.5, alpha=0.8, transform=projection,
                           vmin=vmin, vmax=vmax)
        
        # Set title
        ax.set_title(f'{year}', fontsize=12, fontweight='bold')
        
        # Add gridlines for first subplot
        if i == 0:
            gl = ax.gridlines(crs=projection, draw_labels=True, linewidth=0.3, 
                             color='gray', alpha=0.5, linestyle='--')
            gl.top_labels = False
            gl.right_labels = False
    
    # Add shared colorbar
    fig.subplots_adjust(bottom=0.1, top=0.9, left=0.1, right=0.9)
    cbar_ax = fig.add_axes([0.92, 0.15, 0.02, 0.7])
    cbar = fig.colorbar(scatter, cax=cbar_ax, orientation='vertical')
    cbar.set_label(label, fontsize=12)
    
    # Set main title
    fig.suptitle(f'{label} - All Years Comparison', fontsize=16, fontweight='bold')
    
    # Save figure
    output_path = Path(output_dir) / f'tide_{stat_name}_comparison.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                facecolor='white', edgecolor='none')
    logger.info(f"Saved comparison plot: {output_path}")
    
    plt.close()

def create_statistics_overview(ds, projection, extent, output_dir):
    """
    Create an overview plot showing all statistics for a reference year.
    
    Parameters:
    -----------
    ds : xr.Dataset
        Statistics dataset
    projection : cartopy projection
        Map projection
    extent : list
        Map extent
    output_dir : str
        Output directory for saving figures
    """
    logger.info("Creating statistics overview plot")
    
    # Use the middle year as reference
    ref_year = ds.year.values[len(ds.year.values) // 2]
    stats = ['mean', 'pct90', 'pct99']
    
    lon = ds.lon.values
    lat = ds.lat.values
    
    # Create figure with 1x3 subplots (only 3 statistics for tide)
    fig = plt.figure(figsize=(18, 6))
    
    for i, stat in enumerate(stats):
        ax = plt.subplot(1, 3, i + 1, projection=projection)
        
        # Set map extent
        ax.set_extent(extent, crs=projection)
        
        # Add map features
        ax.add_feature(cfeature.COASTLINE, linewidth=0.8)
        ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.5)
        ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.3)
        
        # Add gridlines
        gl = ax.gridlines(crs=projection, draw_labels=True, linewidth=0.5, 
                         color='gray', alpha=0.5, linestyle='--')
        gl.top_labels = False
        gl.right_labels = False
        
        # Extract data
        data = ds[stat].sel(year=ref_year)
        
        # Create colormap and levels
        cmap, levels, label, vmin, vmax = create_colormap_and_levels(data.values, stat)
        
        # Create scatter plot
        scatter = ax.scatter(lon, lat, c=data.values, cmap=cmap, 
                           s=1, alpha=0.8, transform=projection,
                           vmin=vmin, vmax=vmax)
        
        # Add colorbar
        cbar = plt.colorbar(scatter, ax=ax, orientation='vertical', 
                           fraction=0.046, pad=0.04, shrink=0.8)
        cbar.set_label(label, fontsize=10)
        
        # Set title
        ax.set_title(label, fontsize=12, fontweight='bold')
    
    # Set main title
    fig.suptitle(f'Tidal Statistics Overview (FES2022) - {ref_year}\n5-year period: {ref_year-2}-{ref_year+2}', 
                 fontsize=16, fontweight='bold')
    
    plt.tight_layout()
    
    # Save figure
    output_path = Path(output_dir) / f'tide_statistics_overview_{ref_year}.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', 
                facecolor='white', edgecolor='none')
    logger.info(f"Saved overview plot: {output_path}")
    
    plt.close()

def main():
    """
    Main function to create all visualizations.
    """
    # Configuration
    INPUT_FILE = "TidalPercentiles_FES2022_subset.nc"
    OUTPUT_DIR = "plots"
    
    try:
        # Create output directory
        Path(OUTPUT_DIR).mkdir(exist_ok=True)
        logger.info(f"Output directory: {OUTPUT_DIR}")
        
        # Load data
        ds = load_statistics_data(INPUT_FILE)
        
        # Determine projection and extent
        projection, extent = determine_projection_and_extent(ds.lon.values, ds.lat.values)
        
        # Create individual maps for each year and statistic
        stats = ['mean', 'pct90', 'pct99']
        years = ds.year.values
        
        logger.info("Creating individual maps...")
        for stat in stats:
            for year in years:
                create_single_map(ds, year, stat, projection, extent, OUTPUT_DIR)
        
        # Create comparison plots for each statistic
        logger.info("Creating comparison plots...")
        for stat in stats:
            create_comparison_plot(ds, stat, projection, extent, OUTPUT_DIR)
        
        # Create statistics overview
        logger.info("Creating statistics overview...")
        create_statistics_overview(ds, projection, extent, OUTPUT_DIR)
        
        # Print summary
        logger.info("\n" + "="*50)
        logger.info("VISUALIZATION COMPLETE")
        logger.info("="*50)
        logger.info(f"Output directory: {OUTPUT_DIR}")
        logger.info(f"Individual maps: {len(stats) * len(years)} files")
        logger.info(f"Comparison plots: {len(stats)} files")
        logger.info("Statistics overview: 1 file")
        logger.info(f"Total plots created: {len(stats) * len(years) + len(stats) + 1}")
        
    except Exception as e:
        logger.error(f"Error in visualization: {e}")
        raise

if __name__ == "__main__":
    main()
