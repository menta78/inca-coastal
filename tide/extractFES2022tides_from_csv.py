from __future__ import annotations
import pathlib
import pyfes
import numpy as np
from netCDF4 import Dataset

# =============================================================================
# CONFIGURATION SWITCHES
# =============================================================================
ENABLE_PLOTS = False  # Set to False to disable all plotting for faster processing
VERBOSE = False       # Set to False to reduce console output
# =============================================================================

# Load FES2022 handlers
handlers = pyfes.load_config(pathlib.Path().absolute() / '/media/DATA/fes2022b/ocean_tide.yaml')


# Load desired lon/lat from CSV file
import pandas as pd
csv_path = '/home/michalis/Dropbox/LoreJRC_Dataset/coastalPoints.csv'
df = pd.read_csv(csv_path, header=None, names=['lon', 'lat'])
# Expect columns: 'lon', 'lat' (adjust if needed)
ocean_lons = df['lon'].to_numpy()
ocean_lats = df['lat'].to_numpy()
# Convert longitudes to 0-360 for FES2022 model
fes_lons = np.where(ocean_lons < 0, ocean_lons + 360, ocean_lons)

# Get FES2022 model grid coordinates (non-extrapolated version)
print("Extracting FES2022 model grid coordinates...")
print(f"Available handlers: {list(handlers.keys())}")
# Access the tide handler to get grid coordinates
tide_handler = handlers['tide']
model_lons = np.array(tide_handler.lon())
model_lats = np.array(tide_handler.lat())

# Create 2D grid from 1D arrays
model_lon_grid, model_lat_grid = np.meshgrid(model_lons, model_lats)
model_lon_flat = model_lon_grid.flatten()
model_lat_flat = model_lat_grid.flatten()

print(f"FES2022 model grid has {len(model_lon_flat)} total points")
print(f"Your coastal points: {len(ocean_lons)} points")

# Find nearest neighbors for each coastal point
from scipy.spatial import cKDTree
print("Finding nearest model grid points to your coastal locations...")

# Create coordinate arrays for KDTree (convert to radians for proper distance calculation)
model_coords = np.column_stack((np.deg2rad(model_lon_flat), np.deg2rad(model_lat_flat)))
coastal_coords = np.column_stack((np.deg2rad(fes_lons), np.deg2rad(ocean_lats)))

# Build KDTree and find nearest neighbors
tree = cKDTree(model_coords)
distances, indices = tree.query(coastal_coords)

# Get unique model grid points (remove duplicates)
unique_indices = np.unique(indices)
unique_model_lons = model_lon_flat[unique_indices]
unique_model_lats = model_lat_flat[unique_indices]

print(f"Unique model grid points needed: {len(unique_indices)} points")
print(f"This reduces computation from {len(ocean_lons)} to {len(unique_indices)} points!")

# Create mapping from coastal points to unique model points
coastal_to_model_map = np.searchsorted(unique_indices, indices)

# Create control plot for nearest neighbor matching (1x1 degree area)
print("Creating control plot for nearest neighbor matching...")
# Choose a representative area (e.g., around the first coastal point)
ref_lon = ocean_lons[0]
ref_lat = ocean_lats[0]
plot_lon_min, plot_lon_max = ref_lon - 0.5, ref_lon + 0.5
plot_lat_min, plot_lat_max = ref_lat - 0.5, ref_lat + 0.5

# Find points in the control area
model_in_area = ((model_lon_flat >= plot_lon_min) & (model_lon_flat <= plot_lon_max) & 
                 (model_lat_flat >= plot_lat_min) & (model_lat_flat <= plot_lat_max))
coastal_in_area = ((ocean_lons >= plot_lon_min) & (ocean_lons <= plot_lon_max) & 
                   (ocean_lats >= plot_lat_min) & (ocean_lats <= plot_lat_max))
unique_in_area = ((unique_model_lons >= plot_lon_min) & (unique_model_lons <= plot_lon_max) & 
                  (unique_model_lats >= plot_lat_min) & (unique_model_lats <= plot_lat_max))

import matplotlib.pyplot as plt
plt.figure(figsize=(10, 8))
plt.scatter(model_lon_flat[model_in_area], model_lat_flat[model_in_area], 
           c='red', marker='o', s=30, alpha=0.6, label='Model grid points')
plt.scatter(ocean_lons[coastal_in_area], ocean_lats[coastal_in_area], 
           c='blue', marker='*', s=100, label='Your coastal points')
plt.scatter(unique_model_lons[unique_in_area], unique_model_lats[unique_in_area], 
           c='green', marker='o', s=80, alpha=0.8, label='Selected model points')
plt.xlim(plot_lon_min, plot_lon_max)
plt.ylim(plot_lat_min, plot_lat_max)
plt.xlabel('Longitude')
plt.ylabel('Latitude')
plt.title(f'Nearest Neighbor Matching Control Plot\n({plot_lon_min:.1f}°-{plot_lon_max:.1f}°E, {plot_lat_min:.1f}°-{plot_lat_max:.1f}°N)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig('/media/DATA/nearest_neighbor_control.png', dpi=200, bbox_inches='tight')
print('Nearest neighbor control plot saved to: /media/DATA/nearest_neighbor_control.png')
plt.close()

# Plot coastal points on a global map
if ENABLE_PLOTS:
    import matplotlib
    matplotlib.use('Agg')  # Non-interactive backend
    import matplotlib.pyplot as plt
    import cartopy.crs as ccrs
    plt.figure(figsize=(12, 6))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.stock_img()
    ax.coastlines( )
    plt.scatter(ocean_lons, ocean_lats, s=10, c='red', alpha=0.7, transform=ccrs.PlateCarree(), label='Coastal Points')
    plt.title('Coastal Points Overlayed on Global Map')
    plt.legend()
    plt.tight_layout()
    plt.savefig('/media/DATA/coastal_points_map.png', dpi=200)
    print('Global coastal points map saved to: /media/DATA/coastal_points_map.png')
else:
    print("Skipping global coastal points map (ENABLE_PLOTS=False)")
#input('Press Enter to continue to tidal extraction...')

# Define time range for extraction (daily maxima) - full period
date_start = np.datetime64('1980-01-01T00:00:00')
date_end = np.datetime64('2100-01-01T00:00:00')  # Full period
# Create hourly dates for extraction (we'll compute daily maxima from these)
hourly_dates = np.arange(date_start, date_end, np.timedelta64(1, 'h'))
# Create daily dates for final output
daily_dates = np.arange(date_start, date_end, np.timedelta64(1, 'D'))
print(f"Processing {len(hourly_dates)} hourly time points to extract {len(daily_dates)} daily maxima")

# Full extraction with optimized approach
n_points = len(ocean_lons)
n_daily_times = len(daily_dates)
n_hourly_times = len(hourly_dates)
n_unique_points = len(unique_indices)

print(f"\n=== FULL EXTRACTION MODE (Daily Maxima) ===")
print(f"Total coastal points: {n_points}")
print(f"Unique model points needed: {n_unique_points}")
print(f"Hourly time points for processing: {n_hourly_times}")
print(f"Daily time points for output: {n_daily_times}")
print(f"Efficiency gain: {((n_points - n_unique_points) / n_points * 100):.1f}% reduction in computations")
print(f"Data reduction: {(24 * n_daily_times / n_hourly_times * 100):.1f}% size reduction by using daily maxima")

# Calculate optimal chunk sizes for NetCDF performance
# Rule of thumb: chunk size should be 1MB to 4MB for optimal I/O
target_chunk_size_mb = 2  # Target 2MB chunks
bytes_per_float32 = 4
points_per_chunk = min(1000, max(100, int(target_chunk_size_mb * 1024 * 1024 / (n_daily_times * bytes_per_float32))))
time_per_chunk = min(365, max(30, int(target_chunk_size_mb * 1024 * 1024 / (n_points * bytes_per_float32))))

print(f"\nOptimized chunking: ({points_per_chunk}, {time_per_chunk}) for ~{target_chunk_size_mb}MB chunks")

# Create NetCDF file and dimensions
import time
print(f"\nCreating NetCDF file: /media/DATA/globalFES2022_daily_maxima.nc")
with Dataset('/media/DATA/globalFES2022_daily_maxima.nc', 'w', format='NETCDF4') as nc:
    # Create dimensions and variables
    nc.createDimension('point', n_points)
    nc.createDimension('time', n_daily_times)
    
    # Coordinate variables
    lon_var = nc.createVariable('longitude', 'f4', ('point',))
    lat_var = nc.createVariable('latitude', 'f4', ('point',))
    time_var = nc.createVariable('time', 'f8', ('time',))
    
    # Data variable with optimized compression and chunking
    elev_var = nc.createVariable('elevation', 'f4', ('point', 'time'), 
                                zlib=True, complevel=4, shuffle=True, fletcher32=True,
                                chunksizes=(points_per_chunk, time_per_chunk))
    
    # Set coordinate data
    lon_var[:] = ocean_lons
    lat_var[:] = ocean_lats
    time_var.units = f'days since {date_start}'
    time_var.calendar = 'standard'
    time_var[:] = ((daily_dates - date_start) / np.timedelta64(1, 'D')).astype(np.float64)
    
    # Add metadata
    nc.title = 'FES2022 Daily Maximum Tidal Predictions for Coastal Points'
    nc.institution = 'Extracted using pyfes'
    nc.source = 'FES2022 tidal model'
    nc.history = f'Created on {time.strftime("%Y-%m-%d %H:%M:%S")} - Daily maxima from hourly data'
    nc.processing_note = 'Daily maxima computed from hourly FES2022 tidal predictions'
    
    elev_var.long_name = 'Daily maximum sea surface height above mean sea level'
    elev_var.units = 'meters'
    elev_var.standard_name = 'sea_surface_height_above_mean_sea_level'
    elev_var.cell_methods = 'time: maximum (interval: 1 day)'
    
    # Extract time series for unique model grid points
    print(f"\nExtracting hourly time series for {n_unique_points} unique model points...")
    print(f"Computing daily maxima from {n_hourly_times} hourly values to {n_daily_times} daily values")
    unique_daily_maxima = np.zeros((n_unique_points, n_daily_times), dtype=np.float32)
    
    start_time = time.time()
    for idx in range(n_unique_points):
        model_lon = unique_model_lons[idx]
        model_lat = unique_model_lats[idx]
        
        # Create coordinate arrays for hourly extraction
        lons_arr = np.full(hourly_dates.shape, model_lon)
        lats_arr = np.full(hourly_dates.shape, model_lat)
        
        # Extract tidal components (only astronomical tide available)
        tide, lp, _ = pyfes.evaluate_tide(handlers['tide'], hourly_dates, lons_arr, lats_arr, num_threads=8)
        
        # Combine components
        hourly_elev = tide + lp
        
        # Compute daily maxima
        # Reshape hourly data to (n_days, 24) and take max along hour axis
        n_full_days = len(hourly_elev) // 24
        if n_full_days * 24 == len(hourly_elev):
            # Perfect fit - all data fits into complete days
            daily_data = hourly_elev.reshape(n_full_days, 24)
            daily_maxima = np.max(daily_data, axis=1)
        else:
            # Handle partial last day
            full_days_data = hourly_elev[:n_full_days * 24].reshape(n_full_days, 24)
            daily_maxima = np.max(full_days_data, axis=1)
            # Add partial day if exists
            if len(hourly_elev) > n_full_days * 24:
                last_day_max = np.max(hourly_elev[n_full_days * 24:])
                daily_maxima = np.append(daily_maxima, last_day_max)
        
        # Store daily maxima (truncate or pad to match expected daily_dates length)
        if len(daily_maxima) >= n_daily_times:
            unique_daily_maxima[idx, :] = daily_maxima[:n_daily_times].astype(np.float32)
        else:
            unique_daily_maxima[idx, :len(daily_maxima)] = daily_maxima.astype(np.float32)
            unique_daily_maxima[idx, len(daily_maxima):] = np.nan  # Fill missing with NaN
        
        # Plot first time series for quality check
        if idx == 0:
            print(f"\nQuality check: First extracted time series")
            print(f"Location: {model_lon:.4f}°E, {model_lat:.4f}°N")
            
            if ENABLE_PLOTS:
                # Create quality check plot showing both hourly and daily maxima
                plt.figure(figsize=(15, 10))
                
                # Plot first 30 days of hourly data
                n_plot_hours = min(24*30, len(hourly_elev))  # 30 days
                n_plot_days = min(30, len(daily_maxima))     # 30 days
                
                # Subplot 1: Hourly data (first 7 days for detail)
                plt.subplot(3, 1, 1)
                n_detail_hours = min(24*7, len(hourly_elev))
                plt.plot(hourly_dates[:n_detail_hours], hourly_elev[:n_detail_hours], 'b-', linewidth=0.8, label='Hourly Elevation')
                plt.plot(hourly_dates[:n_detail_hours], tide[:n_detail_hours], 'r-', alpha=0.7, linewidth=0.6, label='Tidal Component')
                plt.plot(hourly_dates[:n_detail_hours], lp[:n_detail_hours], 'g-', alpha=0.7, linewidth=0.6, label='Long Period Component')
                plt.ylabel('Elevation (m)')
                plt.title(f'Quality Check - Hourly Data (First 7 Days)\nLocation: {model_lon:.4f}°E, {model_lat:.4f}°N')
                plt.legend()
                plt.grid(True, alpha=0.3)
                
                # Subplot 2: Hourly vs Daily Maxima (30 days)
                plt.subplot(3, 1, 2)
                plt.plot(hourly_dates[:n_plot_hours], hourly_elev[:n_plot_hours], 'b-', alpha=0.5, linewidth=0.5, label='Hourly Elevation')
                plt.plot(daily_dates[:n_plot_days], daily_maxima[:n_plot_days], 'ro-', markersize=4, linewidth=1.5, label='Daily Maxima')
                plt.ylabel('Elevation (m)')
                plt.title('Hourly Data vs Daily Maxima (First 30 Days)')
                plt.legend()
                plt.grid(True, alpha=0.3)
                
                # Subplot 3: Full time series of daily maxima (1 year)
                plt.subplot(3, 1, 3)
                n_year_days = min(365, len(daily_maxima))
                plt.plot(daily_dates[:n_year_days], daily_maxima[:n_year_days], 'r-', linewidth=1, label='Daily Maxima')
                plt.xlabel('Time')
                plt.ylabel('Elevation (m)')
                plt.title('Daily Maxima Overview (First Year)')
                plt.legend()
                plt.grid(True, alpha=0.3)
                
                plt.tight_layout()
                plt.savefig('/media/DATA/quality_check_daily_maxima.png', dpi=200, bbox_inches='tight')
                plt.close()
                print(f"  Quality check plot saved to: /media/DATA/quality_check_daily_maxima.png")
            
            print(f"  Hourly data - Mean: {np.mean(hourly_elev):.3f} m, Range: {np.min(hourly_elev):.3f} to {np.max(hourly_elev):.3f} m")
            print(f"  Daily maxima - Mean: {np.mean(daily_maxima):.3f} m, Range: {np.min(daily_maxima):.3f} to {np.max(daily_maxima):.3f} m")
        
        # Progress reporting
        if VERBOSE and (idx % 1000 == 0 or idx == n_unique_points - 1):
            elapsed = time.time() - start_time
            progress = (idx + 1) / n_unique_points * 100
            eta = elapsed / (idx + 1) * (n_unique_points - idx - 1) if idx > 0 else 0
            print(f"  Progress: {idx+1:6d}/{n_unique_points} ({progress:5.1f}%) - "
                  f"Elapsed: {elapsed:6.1f}s - ETA: {eta:6.1f}s")
    
    # Map unique daily maxima back to all coastal points
    print(f"\nMapping daily maxima to {n_points} coastal points...")
    for coastal_idx in range(n_points):
        model_idx = coastal_to_model_map[coastal_idx]
        elev_var[coastal_idx, :] = unique_daily_maxima[model_idx, :]
        
        if coastal_idx % 10000 == 0 or coastal_idx == n_points - 1:
            nc.sync()  # Flush to disk
            if VERBOSE:
                progress = (coastal_idx + 1) / n_points * 100
                print(f"  Progress: {coastal_idx+1:6d}/{n_points} ({progress:5.1f}%) - Data flushed to disk")
    
    total_time = time.time() - start_time
    print(f"\n=== EXTRACTION COMPLETED ===")
    print(f"Total processing time: {total_time:.1f} seconds ({total_time/60:.1f} minutes)")
    print(f"Average time per unique point: {total_time/n_unique_points:.3f} seconds")
    print(f"Efficiency gains:")
    print(f"  Spatial: Processed {n_points} locations using only {n_unique_points} model evaluations")
    print(f"  Temporal: Reduced from {n_hourly_times} hourly to {n_daily_times} daily values")
    print(f"  Overall data reduction: {(n_hourly_times * n_points) / (n_daily_times * n_points):.1f}x smaller output file")
    print(f"Output file: /media/DATA/globalFES2022_daily_maxima.nc")
    print(f"File contains {n_points} coastal points × {n_daily_times} daily maxima")
    print(f"Chunking: {points_per_chunk} points × {time_per_chunk} days per chunk for optimal I/O")
    
    # Final file size estimate
    estimated_size_gb = (n_points * n_daily_times * 4) / (1024**3)  # 4 bytes per float32
    print(f"Estimated output file size: {estimated_size_gb:.2f} GB")
