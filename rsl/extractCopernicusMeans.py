
import os
import copernicusmarine
import xarray as xr
import numpy as np
import pandas as pd
import glob

# Set Copernicus Marine credentials
os.environ["COPERNICUSMARINE_USERNAME"] = "vousdoukas@gmail.com"
os.environ["COPERNICUSMARINE_PASSWORD"] = "Malakies!975"

# Step 1: Download one month to get valid grid points
print("Downloading one month to get valid grid points...")
copernicusmarine.subset(
    dataset_id="c3s_obs-sl_glo_phy-ssh_my_twosat-l4-duacs-0.25deg_P1M-m",
    variables=["sla"],
    start_datetime="2018-01-01T00:00:00",
    end_datetime="2018-01-31T23:59:59",
)
# Find the most recent .nc file (assume it's the downloaded one)
nc_files = glob.glob("*.nc")
nc_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
nc_file = nc_files[0] if nc_files else None
if nc_file is None:
    raise RuntimeError("No NetCDF file found for sample month download.")
os.rename(nc_file, "sla_sample.nc")
ds_sample = xr.open_dataset("sla_sample.nc")
lons = ds_sample['longitude'].values
lats = ds_sample['latitude'].values

# Find valid (non-NaN) grid points
sla_sample = ds_sample['sla'].isel(time=0)
valid_mask = ~np.isnan(sla_sample.values)
valid_indices = np.argwhere(valid_mask)

# Process all points
testing = False  # Set to False for full processing
if testing:
    print("TESTING MODE: Processing only first 100 points")
    valid_indices = valid_indices[:100]

years = [2000, 2006, 2012, 2018, 2021]
window = 2.5  # years before and after

# Initialize the output file
final_output = "mean_sla_5yr_points.nc"
print("Initializing output file...")

# Create initial dataset
ds_out = xr.Dataset(
    {
        'mean_sla': (['point', 'year'], np.full((len(valid_indices), len(years)), np.nan),
                     {'long_name': 'Mean Sea Level Anomaly',
                      'units': 'meters',
                      'description': f'Mean SLA for {window}-year windows around reference years'}),
    },
    coords={
        'point': np.arange(len(valid_indices)),
        'year': years,
        'latitude': ('point', np.full(len(valid_indices), np.nan)),
        'longitude': ('point', np.full(len(valid_indices), np.nan))
    }
)

# Save the initial empty file
ds_out.to_netcdf(final_output, engine='h5netcdf')
ds_out.close()
print("Empty output file created successfully.")

# Function to get tile boundaries for a point
def get_tile_bounds(lat, lon, tile_size=2.0):
    min_lat = np.floor(lat / tile_size) * tile_size
    min_lon = np.floor(lon / tile_size) * tile_size
    return min_lat, min_lon, min_lat + tile_size, min_lon + tile_size

# Group points into tiles
tile_dict = {}
for idx, (ilat, ilon) in enumerate(valid_indices):
    lat = lats[ilat]
    lon = lons[ilon]
    tile_bounds = get_tile_bounds(lat, lon)
    if tile_bounds not in tile_dict:
        tile_dict[tile_bounds] = []
    tile_dict[tile_bounds].append((idx, lat, lon, ilat, ilon))

# Process each tile
for tile_idx, (tile_bounds, points) in enumerate(tile_dict.items()):
    min_lat, min_lon, max_lat, max_lon = tile_bounds
    print(f"\nProcessing tile {tile_idx+1}/{len(tile_dict)}: ")
    print(f"Bounds: lat [{min_lat}, {max_lat}], lon [{min_lon}, {max_lon}]")
    print(f"Contains {len(points)} points")
    
    print(f"\nDownloading data for tile {tile_idx+1}/{len(tile_dict)}...")
    # Download data for the entire tile
    copernicusmarine.subset(
        dataset_id="c3s_obs-sl_glo_phy-ssh_my_twosat-l4-duacs-0.25deg_P1M-m",
        variables=["sla"],
        start_datetime="1998-01-01T00:00:00",
        end_datetime="2023-12-31T00:00:00",
        minimum_longitude=min_lon,
        maximum_longitude=max_lon,
        minimum_latitude=min_lat,
        maximum_latitude=max_lat
    )
    print("Download completed.")
    
    # Find the most recent .nc file
    nc_files = glob.glob("*.nc")
    nc_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    nc_file = nc_files[0] if nc_files else None
    if nc_file is None:
        print(f"No NetCDF file found for tile {tile_idx}")
        continue
        
    # Open the tile dataset
    ds_tile = xr.open_dataset(nc_file)
    time = pd.to_datetime(ds_tile['time'].values)
    
    # Process each point in the tile and collect results
    tile_mean_sla = []
    tile_points = []
    tile_lats = []
    tile_lons = []
    
    for idx, lat, lon, ilat, ilon in points:
        print(f"Processing point {idx+1}/{valid_indices.shape[0]}: lat={lat}, lon={lon}")
        
        # Find the nearest point in the dataset
        point_data = ds_tile['sla'].sel(longitude=lon, latitude=lat, method='nearest')
        
        # Calculate mean SLA for each year window
        mean_sla = []
        for year in years:
            start = pd.Timestamp(f"{year-window}")
            end = pd.Timestamp(f"{year+window}")
            mask = (time >= start) & (time < end)
            mean = point_data.sel(time=mask).mean().values.item()
            mean_sla.append(mean)
        
        # Collect results for this point
        tile_mean_sla.append(mean_sla)
        tile_points.append(idx)
        tile_lats.append(lat)
        tile_lons.append(lon)
    
    ds_tile.close()
    # Delete temporary NetCDF file
    try:
        os.remove(nc_file)
    except:
        pass
        
    # Write this tile's results to the file
    ds_update = xr.Dataset()
    ds_update['mean_sla'] = xr.DataArray(
        data=np.array(tile_mean_sla),
        dims=['point', 'year'],
        coords={'point': tile_points, 'year': years}
    )
    ds_update['latitude'] = xr.DataArray(
        data=np.array(tile_lats),
        dims=['point'],
        coords={'point': tile_points}
    )
    ds_update['longitude'] = xr.DataArray(
        data=np.array(tile_lons),
        dims=['point'],
        coords={'point': tile_points}
    )
    
    print("\nWriting tile results to output file...")
    # Read current file
    ds_out = xr.open_dataset(final_output)
    
    # Update with new data
    ds_out['mean_sla'].loc[{'point': tile_points}] = ds_update['mean_sla']
    ds_out['latitude'].loc[{'point': tile_points}] = ds_update['latitude']
    ds_out['longitude'].loc[{'point': tile_points}] = ds_update['longitude']
    
    # Save updated file
    tmp_file = final_output + '.tmp'
    ds_out.to_netcdf(tmp_file)
    ds_out.close()
    
    # Safely replace old file with new one
    if os.path.exists(final_output):
        os.remove(final_output)
    os.rename(tmp_file, final_output)
    print(f"Tile {tile_idx+1}/{len(tile_dict)} completed successfully.")


print(f"Processing completed. Results saved to {final_output}")