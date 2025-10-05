#!/usr/bin/env python3
"""
Visualization script for Sea Level Anomaly (SLA) statistics from Copernicus Marine data.

This script creates various visualizations of mean SLA data over 5 years (2000, 2006, 2012, 2018, 2021)
from the mean_sla_5yr_points.nc file.

Author: GitHub Copilot
Date: October 2025
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')  # Set backend before importing pyplot
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from cartopy.mpl.gridliner import LONGITUDE_FORMATTER, LATITUDE_FORMATTER
import netCDF4 as nc
import os
from datetime import datetime

# Configuration
INPUT_FILE = 'mean_sla_5yr_points.nc'
OUTPUT_DIR = 'plots'
DPI = 300
FIGURE_SIZE = (12, 8)

def setup_output_directory():
    """Create output directory if it doesn't exist."""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created output directory: {OUTPUT_DIR}")

def load_data():
    """Load SLA data from NetCDF file."""
    print(f"Loading data from {INPUT_FILE}...")
    
    with nc.Dataset(INPUT_FILE, 'r') as dataset:
        # Load variables
        longitude = dataset.variables['longitude'][:]
        latitude = dataset.variables['latitude'][:]
        years = dataset.variables['year'][:]
        mean_sla = dataset.variables['mean_sla'][:]
        
        # Handle masked arrays properly
        if hasattr(mean_sla, 'mask'):
            mean_sla = np.ma.filled(mean_sla, np.nan)
        
        # Get attributes if available
        sla_units = getattr(dataset.variables['mean_sla'], 'units', 'm')
        sla_long_name = getattr(dataset.variables['mean_sla'], 'long_name', 'Mean Sea Level Anomaly')
        
        # Subsample for memory efficiency
        if len(longitude) > 100000:
            print(f"  Subsampling from {len(longitude)} points...")
            np.random.seed(42)
            indices = np.random.choice(len(longitude), 100000, replace=False)
            indices = np.sort(indices)
            longitude = longitude[indices]
            latitude = latitude[indices]
            mean_sla = mean_sla[indices, :]
            print(f"  Subsampled to {len(longitude)} points")
        
        print(f"Data loaded successfully:")
        print(f"  Points: {len(longitude)}")
        print(f"  Years: {years}")
        print(f"  SLA range: {np.nanmin(mean_sla):.3f} to {np.nanmax(mean_sla):.3f} {sla_units}")
        print(f"  Longitude range: {np.min(longitude):.2f} to {np.max(longitude):.2f}")
        print(f"  Latitude range: {np.min(latitude):.2f} to {np.max(latitude):.2f}")
        
    return longitude, latitude, years, mean_sla, sla_units, sla_long_name

def create_map_projection(lon_range, lat_range):
    """Create appropriate map projection based on data extent."""
    lon_center = np.mean(lon_range)
    lat_center = np.mean(lat_range)
    
    # Use PlateCarree for global/large regional data, Robinson for global
    lon_span = lon_range[1] - lon_range[0]
    lat_span = lat_range[1] - lat_range[0]
    
    if lon_span > 180 or lat_span > 90:
        # Global data - use Robinson projection
        proj = ccrs.Robinson(central_longitude=lon_center)
    else:
        # Regional data - use PlateCarree
        proj = ccrs.PlateCarree()
    
    return proj

def plot_yearly_maps(longitude, latitude, years, mean_sla, sla_units, sla_long_name):
    """Create individual maps for each year."""
    print("Creating yearly SLA maps...")
    
    # Determine data bounds
    lon_range = [np.min(longitude), np.max(longitude)]
    lat_range = [np.min(latitude), np.max(latitude)]
    
    # Create projection
    proj = create_map_projection(lon_range, lat_range)
    
    # Calculate colorbar limits (use 95th percentile to avoid outliers)
    valid_data = mean_sla[~np.isnan(mean_sla)]
    vmin = np.percentile(valid_data, 2.5)
    vmax = np.percentile(valid_data, 97.5)
    
    for i, year in enumerate(years):
        fig = plt.figure(figsize=FIGURE_SIZE, dpi=DPI)
        ax = plt.axes(projection=proj)
        
        # Add map features
        ax.add_feature(cfeature.COASTLINE, linewidth=0.5)
        ax.add_feature(cfeature.BORDERS, linewidth=0.3)
        ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.3)
        ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.3)
        
        # Plot data
        sla_data = mean_sla[:, i]
        valid_mask = ~np.isnan(sla_data)
        
        scatter = ax.scatter(longitude[valid_mask], latitude[valid_mask], 
                           c=sla_data[valid_mask], 
                           s=1, cmap='RdBu_r', vmin=vmin, vmax=vmax,
                           transform=ccrs.PlateCarree())
        
        # Add colorbar
        cbar = plt.colorbar(scatter, ax=ax, shrink=0.8, pad=0.02)
        cbar.set_label(f'{sla_long_name} ({sla_units})', fontsize=10)
        
        # Add gridlines
        gl = ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
        gl.xlabel_style = {'size': 8}
        gl.ylabel_style = {'size': 8}
        
        # Set extent
        margin = 5  # degrees
        ax.set_extent([lon_range[0]-margin, lon_range[1]+margin, 
                      lat_range[0]-margin, lat_range[1]+margin], 
                     ccrs.PlateCarree())
        
        # Add title
        plt.title(f'Mean Sea Level Anomaly - {year}', fontsize=14, fontweight='bold')
        
        # Save figure
        output_file = os.path.join(OUTPUT_DIR, f'sla_mean_{year}.png')
        plt.savefig(output_file, dpi=DPI, bbox_inches='tight')
        plt.close()
        
        print(f"  Saved: {output_file}")

def plot_comparison_map(longitude, latitude, years, mean_sla, sla_units, sla_long_name):
    """Create a multi-panel comparison map."""
    print("Creating comparison map...")
    
    # Determine data bounds
    lon_range = [np.min(longitude), np.max(longitude)]
    lat_range = [np.min(latitude), np.max(latitude)]
    
    # Create projection
    proj = create_map_projection(lon_range, lat_range)
    
    # Calculate colorbar limits
    vmin = np.nanpercentile(mean_sla, 2.5)
    vmax = np.nanpercentile(mean_sla, 97.5)
    
    # Create subplot layout
    n_years = len(years)
    cols = 3 if n_years > 3 else n_years
    rows = int(np.ceil(n_years / cols))
    
    fig = plt.figure(figsize=(4*cols, 3*rows), dpi=DPI)
    
    for i, year in enumerate(years):
        ax = plt.subplot(rows, cols, i+1, projection=proj)
        
        # Add map features
        ax.add_feature(cfeature.COASTLINE, linewidth=0.3)
        ax.add_feature(cfeature.BORDERS, linewidth=0.2)
        ax.add_feature(cfeature.OCEAN, color='lightblue', alpha=0.2)
        ax.add_feature(cfeature.LAND, color='lightgray', alpha=0.2)
        
        # Plot data
        sla_data = mean_sla[:, i]
        valid_mask = ~np.isnan(sla_data)
        
        scatter = ax.scatter(longitude[valid_mask], latitude[valid_mask], 
                           c=sla_data[valid_mask], 
                           s=0.5, cmap='RdBu_r', vmin=vmin, vmax=vmax,
                           transform=ccrs.PlateCarree())
        
        # Set extent
        margin = 5
        ax.set_extent([lon_range[0]-margin, lon_range[1]+margin, 
                      lat_range[0]-margin, lat_range[1]+margin], 
                     ccrs.PlateCarree())
        
        # Add title
        ax.set_title(f'{year}', fontsize=12, fontweight='bold')
        
        # Add gridlines for first and last plots
        if i == 0 or i == n_years - 1:
            gl = ax.gridlines(draw_labels=True, dms=True, x_inline=False, y_inline=False)
            gl.xlabel_style = {'size': 6}
            gl.ylabel_style = {'size': 6}
    
    # Add common colorbar
    fig.subplots_adjust(bottom=0.1, top=0.9, left=0.1, right=0.9)
    cbar_ax = fig.add_axes([0.2, 0.02, 0.6, 0.03])
    cbar = plt.colorbar(scatter, cax=cbar_ax, orientation='horizontal')
    cbar.set_label(f'{sla_long_name} ({sla_units})', fontsize=10)
    
    # Add main title
    fig.suptitle('Mean Sea Level Anomaly Comparison (2000-2021)', fontsize=16, fontweight='bold')
    
    # Save figure
    output_file = os.path.join(OUTPUT_DIR, 'sla_mean_comparison.png')
    plt.savefig(output_file, dpi=DPI, bbox_inches='tight')
    plt.close()
    
    print(f"  Saved: {output_file}")

def plot_time_series_statistics(longitude, latitude, years, mean_sla, sla_units):
    """Create time series plots of SLA statistics."""
    print("Creating time series statistics...")
    
    # Calculate statistics for each year
    stats = {}
    for i, year in enumerate(years):
        sla_data = mean_sla[:, i]
        valid_data = sla_data[~np.isnan(sla_data)]
        
        stats[year] = {
            'mean': np.mean(valid_data),
            'std': np.std(valid_data),
            'min': np.min(valid_data),
            'max': np.max(valid_data),
            'p25': np.percentile(valid_data, 25),
            'p75': np.percentile(valid_data, 75),
            'count': len(valid_data)
        }
    
    # Create time series plot
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), dpi=DPI)
    
    # Plot 1: Mean and std
    ax1 = axes[0, 0]
    means = [stats[year]['mean'] for year in years]
    stds = [stats[year]['std'] for year in years]
    
    ax1.plot(years, means, 'o-', label='Mean', linewidth=2, markersize=6)
    ax1.fill_between(years, np.array(means) - np.array(stds), 
                     np.array(means) + np.array(stds), alpha=0.3, label='±1 std')
    ax1.set_ylabel(f'Mean SLA ({sla_units})')
    ax1.set_title('Mean SLA Over Time')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # Plot 2: Min/Max range
    ax2 = axes[0, 1]
    mins = [stats[year]['min'] for year in years]
    maxs = [stats[year]['max'] for year in years]
    
    ax2.plot(years, mins, 'o-', label='Minimum', color='blue')
    ax2.plot(years, maxs, 'o-', label='Maximum', color='red')
    ax2.fill_between(years, mins, maxs, alpha=0.2, color='gray')
    ax2.set_ylabel(f'SLA Range ({sla_units})')
    ax2.set_title('SLA Range Over Time')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Plot 3: Percentiles
    ax3 = axes[1, 0]
    p25s = [stats[year]['p25'] for year in years]
    p75s = [stats[year]['p75'] for year in years]
    
    ax3.plot(years, means, 'o-', label='Median (Mean)', linewidth=2)
    ax3.fill_between(years, p25s, p75s, alpha=0.3, label='25th-75th percentile')
    ax3.set_ylabel(f'SLA ({sla_units})')
    ax3.set_xlabel('Year')
    ax3.set_title('SLA Percentiles Over Time')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Plot 4: Data availability
    ax4 = axes[1, 1]
    counts = [stats[year]['count'] for year in years]
    ax4.bar(years, counts, alpha=0.7, color='green')
    ax4.set_ylabel('Number of Valid Points')
    ax4.set_xlabel('Year')
    ax4.set_title('Data Availability')
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    # Save figure
    output_file = os.path.join(OUTPUT_DIR, 'sla_time_series_statistics.png')
    plt.savefig(output_file, dpi=DPI, bbox_inches='tight')
    plt.close()
    
    print(f"  Saved: {output_file}")
    
    return stats

def print_summary_statistics(stats, sla_units):
    """Print summary statistics to console."""
    print("\n" + "="*60)
    print("SUMMARY STATISTICS")
    print("="*60)
    
    print(f"{'Year':<6} {'Mean':<8} {'Std':<8} {'Min':<8} {'Max':<8} {'Points':<8}")
    print("-" * 50)
    
    for year in sorted(stats.keys()):
        s = stats[year]
        print(f"{year:<6} {s['mean']:<8.3f} {s['std']:<8.3f} {s['min']:<8.3f} {s['max']:<8.3f} {s['count']:<8}")
    
    print(f"\nUnits: {sla_units}")
    print("="*60)

def main():
    """Main function to run all visualizations."""
    print("Starting SLA visualization script...")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Setup
    setup_output_directory()
    
    # Load data
    longitude, latitude, years, mean_sla, sla_units, sla_long_name = load_data()
    
    # Create visualizations
    plot_yearly_maps(longitude, latitude, years, mean_sla, sla_units, sla_long_name)
    plot_comparison_map(longitude, latitude, years, mean_sla, sla_units, sla_long_name)
    stats = plot_time_series_statistics(longitude, latitude, years, mean_sla, sla_units)
    
    # Print summary
    print_summary_statistics(stats, sla_units)
    
    print(f"\nAll visualizations completed successfully!")
    print(f"Output directory: {os.path.abspath(OUTPUT_DIR)}")

if __name__ == "__main__":
    main()