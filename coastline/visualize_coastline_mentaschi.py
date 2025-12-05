#!/usr/bin/env python3
"""
Visualize European coastline with erosion/accretion changes from Mentaschi et al. 2018.

This script creates:
1. Coastline overview map
2. Scatter plots of changes for each year (2000, 2006, 2012 vs 2015)
3. Comparison plot showing all years

Author: INCA Coastal Project
Date: December 2025
"""

import xarray as xr
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
import os

# Configuration
INPUT_FILE = r"D:\src\git\inca-coastal\coastline\coastline_europe_mentaschi.nc"
OUTPUT_PATH = r"D:\src\git\inca-coastal\coastline\plots"

# Ensure output directory exists
os.makedirs(OUTPUT_PATH, exist_ok=True)


def plot_coastline_overview(ds, output_file):
    """Plot coastline overview."""
    print("  Plotting coastline overview...")
    
    lon = ds['lon'].values
    lat = ds['lat'].values
    
    fig, ax = plt.subplots(figsize=(14, 10))
    
    ax.scatter(lon, lat, s=0.1, alpha=0.5, c='darkblue')
    
    ax.set_xlabel('Longitude (°E)')
    ax.set_ylabel('Latitude (°N)')
    ax.set_title(f'European Coastline (Jian 2015 × Mentaschi 2018)\n{len(lon):,} points')
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-32, 36)
    ax.set_ylim(34, 64)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"    Saved to {output_file}")


def plot_change_scatter(ds, year, output_file):
    """Plot scatter of coastline erosion for a specific year."""
    print(f"  Plotting erosion for {year}...")
    
    lon = ds['lon'].values
    lat = ds['lat'].values
    erosion = ds[f'erosion{year}-2015'].values
    
    # Filter valid values
    valid = ~np.isnan(erosion)
    lon_v = lon[valid]
    lat_v = lat[valid]
    erosion_v = erosion[valid]
    
    # Create figure
    fig, ax = plt.subplots(figsize=(14, 10))
    
    # Color scale: red = erosion (positive), blue = accretion (negative)
    vmax = 100  # meters
    norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
    
    scatter = ax.scatter(lon_v, lat_v, s=0.5, c=erosion_v, cmap='RdBu', 
                         norm=norm, alpha=0.7)
    
    cbar = plt.colorbar(scatter, ax=ax, shrink=0.8, pad=0.02)
    cbar.set_label('Erosion (m)\n← Accretion | Erosion →')
    
    ax.set_xlabel('Longitude (°E)')
    ax.set_ylabel('Latitude (°N)')
    ax.set_title(f'Coastline Erosion: {year} → 2015\n'
                 f'{np.sum(valid):,} points | '
                 f'Mean: {np.nanmean(erosion_v):.1f} m | '
                 f'Std: {np.nanstd(erosion_v):.1f} m')
    ax.set_aspect('equal')
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-32, 36)
    ax.set_ylim(34, 64)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"    Saved to {output_file}")


def plot_change_comparison(ds, output_file):
    """Plot comparison of all years."""
    print("  Plotting erosion comparison...")
    
    lon = ds['lon'].values
    lat = ds['lat'].values
    
    years = [2000, 2006, 2012]
    
    # Create figure with GridSpec for proper colorbar placement
    fig = plt.figure(figsize=(22, 7))
    gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 0.05], wspace=0.3)
    
    axes = [fig.add_subplot(gs[0, i]) for i in range(3)]
    cbar_ax = fig.add_subplot(gs[0, 3])
    
    vmax = 100
    norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
    
    for i, year in enumerate(years):
        ax = axes[i]
        erosion = ds[f'erosion{year}-2015'].values
        
        valid = ~np.isnan(erosion)
        lon_v = lon[valid]
        lat_v = lat[valid]
        erosion_v = erosion[valid]
        
        scatter = ax.scatter(lon_v, lat_v, s=0.3, c=erosion_v, cmap='RdBu',
                            norm=norm, alpha=0.7)
        
        ax.set_title(f'{year} → 2015\n'
                    f'Mean: {np.nanmean(erosion_v):.1f} m, Std: {np.nanstd(erosion_v):.1f} m')
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlim(-32, 36)
        ax.set_ylim(34, 64)
        
        if i == 0:
            ax.set_ylabel('Latitude (°N)')
        ax.set_xlabel('Longitude (°E)')
    
    # Add colorbar in dedicated axis
    cbar = fig.colorbar(scatter, cax=cbar_ax)
    cbar.set_label('Erosion (m)\n← Accretion | Erosion →')
    
    fig.suptitle('European Coastline Erosion (Mentaschi et al. 2018)', fontsize=14)
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"    Saved to {output_file}")


def plot_change_histogram(ds, output_file):
    """Plot histogram of erosion for all years."""
    print("  Plotting erosion histograms...")
    
    years = [2000, 2006, 2012]
    colors = ['blue', 'green', 'orange']
    
    fig, ax = plt.subplots(figsize=(10, 6))
    
    for year, color in zip(years, colors):
        erosion = ds[f'erosion{year}-2015'].values
        valid = ~np.isnan(erosion)
        erosion_v = erosion[valid]
        
        # Clip for histogram
        erosion_clipped = np.clip(erosion_v, -200, 200)
        
        ax.hist(erosion_clipped, bins=100, alpha=0.5, label=f'{year}→2015', color=color)
    
    ax.set_xlabel('Erosion (m) [negative = accretion]')
    ax.set_ylabel('Count')
    ax.set_title('Distribution of Coastline Erosion')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.set_xlim(-200, 200)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"    Saved to {output_file}")


def plot_regional_detail(ds, output_file, region_name, lon_min, lon_max, lat_min, lat_max):
    """Plot detailed view of a region with erosion."""
    print(f"  Plotting {region_name} detail...")
    
    lon = ds['lon'].values
    lat = ds['lat'].values
    
    # Filter for region
    region_mask = (lon >= lon_min) & (lon <= lon_max) & (lat >= lat_min) & (lat <= lat_max)
    
    years = [2000, 2006, 2012]
    
    # Create figure with GridSpec for proper colorbar placement
    fig = plt.figure(figsize=(18, 6))
    gs = fig.add_gridspec(1, 4, width_ratios=[1, 1, 1, 0.05], wspace=0.25)
    
    axes = [fig.add_subplot(gs[0, i]) for i in range(3)]
    cbar_ax = fig.add_subplot(gs[0, 3])
    
    vmax = 50
    norm = mcolors.TwoSlopeNorm(vmin=-vmax, vcenter=0, vmax=vmax)
    
    scatter = None
    for i, year in enumerate(years):
        ax = axes[i]
        erosion = ds[f'erosion{year}-2015'].values
        
        valid = region_mask & ~np.isnan(erosion)
        lon_v = lon[valid]
        lat_v = lat[valid]
        erosion_v = erosion[valid]
        
        if len(lon_v) > 0:
            scatter = ax.scatter(lon_v, lat_v, s=2, c=erosion_v, cmap='RdBu',
                                norm=norm, alpha=0.8)
        
        ax.set_title(f'{year} → 2015')
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlim(lon_min, lon_max)
        ax.set_ylim(lat_min, lat_max)
        
        if i == 0:
            ax.set_ylabel('Latitude (°N)')
        ax.set_xlabel('Longitude (°E)')
    
    # Add colorbar in dedicated axis
    if scatter is not None:
        cbar = fig.colorbar(scatter, cax=cbar_ax)
        cbar.set_label('Erosion (m)')
    
    fig.suptitle(f'{region_name} - Coastline Erosion', fontsize=12)
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"    Saved to {output_file}")


def print_statistics(ds):
    """Print comprehensive statistics for erosion variables and save to CSV."""
    print()
    print("=" * 60)
    print("Erosion Statistics")
    print("=" * 60)
    
    # Collect statistics for CSV
    stats_rows = []
    
    for year in [2000, 2006, 2012]:
        erosion = ds[f'erosion{year}-2015'].values
        valid = ~np.isnan(erosion)
        erosion_v = erosion[valid]
        
        # Compute statistics
        mean = np.mean(erosion_v)
        std = np.std(erosion_v)
        min_val = np.min(erosion_v)
        max_val = np.max(erosion_v)
        median = np.median(erosion_v)
        q1 = np.percentile(erosion_v, 25)
        q3 = np.percentile(erosion_v, 75)
        iqr = q3 - q1
        
        print(f"\nErosion {year} → 2015:")
        print(f"  Valid points:    {np.sum(valid):,}")
        print(f"  Min (accretion): {min_val:.2f} m")
        print(f"  Q1 (25%):        {q1:.2f} m")
        print(f"  Median:          {median:.2f} m")
        print(f"  Q3 (75%):        {q3:.2f} m")
        print(f"  Max (erosion):   {max_val:.2f} m")
        print(f"  IQR:             {iqr:.2f} m")
        print(f"  Mean:            {mean:.2f} m")
        print(f"  Std:             {std:.2f} m")
        
        stats_rows.append({
            'period': f'{year}-2015',
            'valid_points': int(np.sum(valid)),
            'min': min_val,
            'q1': q1,
            'median': median,
            'q3': q3,
            'max': max_val,
            'iqr': iqr,
            'mean': mean,
            'std': std
        })
    
    # Save to CSV
    csv_file = os.path.join(OUTPUT_PATH, "erosion_statistics.csv")
    with open(csv_file, 'w') as f:
        f.write("period,valid_points,min,q1,median,q3,max,iqr,mean,std\n")
        for row in stats_rows:
            f.write(f"{row['period']},{row['valid_points']},{row['min']:.2f},{row['q1']:.2f},"
                    f"{row['median']:.2f},{row['q3']:.2f},{row['max']:.2f},{row['iqr']:.2f},"
                    f"{row['mean']:.2f},{row['std']:.2f}\n")
    print(f"\n  Statistics saved to {csv_file}")


def main():
    print("=" * 60)
    print("Visualizing Coastline with Mentaschi Changes")
    print("=" * 60)
    print()
    
    # Load data
    print("Loading data...")
    ds = xr.open_dataset(INPUT_FILE)
    print(f"  Points: {len(ds['lon']):,}")
    
    # Print statistics
    print_statistics(ds)
    print()
    
    # Plot coastline overview
    print("Creating plots...")
    plot_coastline_overview(ds, os.path.join(OUTPUT_PATH, "coastline_overview.png"))
    
    # Plot individual year erosion
    for year in [2000, 2006, 2012]:
        plot_change_scatter(ds, year, os.path.join(OUTPUT_PATH, f"coastline_erosion_{year}.png"))
    
    # Plot comparison
    plot_change_comparison(ds, os.path.join(OUTPUT_PATH, "coastline_change_comparison.png"))
    
    # Plot histogram
    plot_change_histogram(ds, os.path.join(OUTPUT_PATH, "coastline_change_histogram.png"))
    
    # Plot regional details
    print()
    print("Creating regional detail plots...")
    
    # Netherlands
    plot_regional_detail(ds, os.path.join(OUTPUT_PATH, "coastline_change_netherlands.png"),
                        "Netherlands/Belgium", 2.5, 7.0, 51.0, 54.0)
    
    # Po Delta
    plot_regional_detail(ds, os.path.join(OUTPUT_PATH, "coastline_change_po_delta.png"),
                        "Po Delta (Italy)", 11.5, 13.0, 44.5, 45.5)
    
    # Wadden Sea
    plot_regional_detail(ds, os.path.join(OUTPUT_PATH, "coastline_change_wadden.png"),
                        "Wadden Sea (Germany)", 6.0, 10.0, 53.0, 56.0)
    
    # Galicia
    plot_regional_detail(ds, os.path.join(OUTPUT_PATH, "coastline_change_galicia.png"),
                        "Galicia (Spain)", -10.0, -7.0, 41.5, 44.0)
    
    ds.close()
    
    print()
    print("=" * 60)
    print("Visualization complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
