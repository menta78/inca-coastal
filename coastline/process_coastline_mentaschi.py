#!/usr/bin/env python3
"""
Process coastline data combining Jian et al. 2025 and Mentaschi et al. 2018.

Approach:
1. Load Jian et al. 2025 GCL2015 as reference coastline
2. Load Mentaschi et al. 2018 transects (European, filtered for >500m transitions)
3. Find intersection points between transects and coastline
4. Extract land values for years 2000, 2006, 2012, 2015
5. Compute relative change = land[year] - land[2015]
6. Save coastline points with change values

Output: coastline_europe_mentaschi.nc
  - lon, lat: intersection point coordinates
  - land_2000, land_2006, land_2012, land_2015: land cross-shore length
  - erosion2000-2015, erosion2006-2015, erosion2012-2015: erosion (positive) or accretion (negative)

Author: INCA Coastal Project
Date: December 2025
"""

import geopandas as gpd
import numpy as np
import xarray as xr
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree
from pyproj import Transformer
import os

# Configuration
JIAN_DATA_PATH = r"C:\Users\utente\Dropbox\university\data\coastline\jian\13943679\GCL2015.shp"
MENTASCHI_TS_PATH = r"C:\Users\utente\Dropbox\university\data\mentaschi2018_erosionAccretion\globalCoastalMorphodynamicsTimeSeriesDb.nc"
MENTASCHI_STATIC_PATH = r"C:\Users\utente\Dropbox\university\data\mentaschi2018_erosionAccretion\globalCoastalMorphodynamicsDb.nc"
OUTPUT_PATH = r"D:\src\git\inca-coastal\coastline"

# European domain bounds
LON_MIN, LON_MAX = -31.0, 35.0
LAT_MIN, LAT_MAX = 35.0, 63.0  # Mentaschi limit

# Target years
TARGET_YEARS = [2000, 2006, 2012, 2015]
REFERENCE_YEAR = 2015

# Maximum allowed year-to-year transition (filter artifacts)
MAX_TRANSITION = 500.0  # meters

# Maximum allowed cumulative change (filter noisy transects)
MAX_CUMULATIVE = 500.0  # meters


def load_jian_coastline():
    """Load Jian et al. 2025 GCL2015 coastline for Europe."""
    print("Loading Jian et al. 2025 GCL2015 coastline...")
    
    gdf = gpd.read_file(JIAN_DATA_PATH)
    
    # Convert to WGS84 if needed
    if gdf.crs != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")
    
    # Filter for European domain
    europe = gdf.cx[LON_MIN:LON_MAX, LAT_MIN:LAT_MAX]
    print(f"  European coastline features: {len(europe):,}")
    
    return europe


def load_mentaschi_data():
    """Load Mentaschi et al. 2018 transect and time series data for Europe."""
    print("Loading Mentaschi et al. 2018 data...")
    
    # Load static data for transect geometry
    ds_static = xr.open_dataset(MENTASCHI_STATIC_PATH)
    lon = ds_static['lon'].values
    lat = ds_static['lat'].values
    lonland = ds_static['lonland'].values
    latland = ds_static['latland'].values
    lonsea = ds_static['lonsea'].values
    latsea = ds_static['latsea'].values
    static_ptid = ds_static['ptid'].values
    ds_static.close()
    
    # Load time series data
    ds_ts = xr.open_dataset(MENTASCHI_TS_PATH)
    ts_lon = ds_ts['firstlandlon'].values
    ts_lat = ds_ts['firstlandlat'].values
    ts_ptid = ds_ts['ptid'].values
    land = ds_ts['land'].values  # (32, n_transects)
    years = ds_ts.coords['year'].values
    qf = ds_ts['qualityflag'].values
    qf_outlier = ds_ts['qualityflagOutlier'].values
    qf_valid = ds_ts['qualityflagValidRatio'].values
    ds_ts.close()
    
    # Build ptid lookup for static data
    static_ptid_to_idx = {int(ptid): i for i, ptid in enumerate(static_ptid)}
    print(f"  Static transects: {len(lon):,}")
    print(f"  Time series transects: {len(ts_lon):,}")
    print(f"  Years: {years[0]:.0f} - {years[-1]:.0f}")
    
    return {
        'lon': lon,
        'lat': lat,
        'lonland': lonland,
        'latland': latland,
        'lonsea': lonsea,
        'latsea': latsea,
        'ts_lon': ts_lon,
        'ts_lat': ts_lat,
        'ts_ptid': ts_ptid,
        'static_ptid_to_idx': static_ptid_to_idx,
        'land': land,
        'years': years,
        'qf': qf,
        'qf_outlier': qf_outlier,
        'qf_valid': qf_valid,
    }


def filter_european_transects(data):
    """Filter transects for European domain and exclude artifacts."""
    print("Filtering European transects...")
    
    lon = data['ts_lon']
    lat = data['ts_lat']
    land = data['land']
    years = data['years']
    qf = data['qf']
    qf_outlier = data['qf_outlier']
    qf_valid = data['qf_valid']
    
    # European mask
    eu_mask = (lon >= LON_MIN) & (lon <= LON_MAX) & (lat >= LAT_MIN) & (lat <= LAT_MAX)
    print(f"  European transects: {np.sum(eu_mask):,}")
    
    # Good quality mask
    good_quality = (qf == 1) & (qf_outlier == 1) & (qf_valid == 1)
    
    # Find year indices for cumulative check
    idx_2000 = np.where(years == 2000)[0][0]
    idx_2006 = np.where(years == 2006)[0][0]
    idx_2012 = np.where(years == 2012)[0][0]
    idx_2015 = np.where(years == 2015)[0][0]
    target_indices = [idx_2000, idx_2006, idx_2012, idx_2015]
    
    # Filter out transects with >500m transitions or >500m cumulative change
    n_transects = land.shape[1]
    exclude_transition = np.zeros(n_transects, dtype=bool)
    exclude_cumulative = np.zeros(n_transects, dtype=bool)
    
    for t in range(n_transects):
        if not eu_mask[t]:
            continue
        
        ts = land[:, t]
        gq = good_quality[:, t]
        
        # Check for transitions > 500m
        for i in range(31):
            if gq[i] and gq[i+1]:
                diff = abs(ts[i+1] - ts[i])
                if diff > MAX_TRANSITION:
                    exclude_transition[t] = True
                    break
        
        # Check for cumulative change > 500m between any pair of target years
        for i, idx_i in enumerate(target_indices):
            for idx_j in target_indices[i+1:]:
                if gq[idx_i] and gq[idx_j]:
                    cumulative = abs(ts[idx_j] - ts[idx_i])
                    if cumulative > MAX_CUMULATIVE:
                        exclude_cumulative[t] = True
                        break
            if exclude_cumulative[t]:
                break
    
    exclude_mask = exclude_transition | exclude_cumulative
    clean_mask = eu_mask & ~exclude_mask
    print(f"  Excluded for >500m transitions: {np.sum(exclude_transition & eu_mask):,}")
    print(f"  Excluded for >500m cumulative change: {np.sum(exclude_cumulative & eu_mask & ~exclude_transition):,}")
    print(f"  Total excluded: {np.sum(exclude_mask & eu_mask):,}")
    print(f"  Remaining transects: {np.sum(clean_mask):,}")
    
    return clean_mask, good_quality


def find_transect_coastline_intersections(coastline_gdf, mentaschi_data, clean_mask):
    """Find intersections between Mentaschi transects and Jian coastline."""
    print("Finding transect-coastline intersections...")
    
    # Get transect endpoints from static data
    lonland = mentaschi_data['lonland']
    latland = mentaschi_data['latland']
    lonsea = mentaschi_data['lonsea']
    latsea = mentaschi_data['latsea']
    
    # Get ptid mapping
    ts_ptid = mentaschi_data['ts_ptid']
    static_ptid_to_idx = mentaschi_data['static_ptid_to_idx']
    
    # Build spatial index for coastline
    print("  Building spatial index for coastline...")
    coastline_geoms = list(coastline_gdf.geometry)
    tree = STRtree(coastline_geoms)
    
    # Find intersections
    intersections = []
    ts_indices = []
    
    # Get indices of clean transects
    clean_indices = np.where(clean_mask)[0]
    print(f"  Processing {len(clean_indices):,} transects...")
    
    n_matched = 0
    n_intersected = 0
    
    for count, ts_idx in enumerate(clean_indices):
        if count % 50000 == 0:
            print(f"    {count:,}/{len(clean_indices):,} processed, {n_intersected:,} intersections found")
        
        # Find matching static transect using ptid
        ptid = int(ts_ptid[ts_idx])
        if ptid not in static_ptid_to_idx:
            continue
        
        static_idx = static_ptid_to_idx[ptid]
        n_matched += 1
        
        # Create transect line
        x1, y1 = lonsea[static_idx], latsea[static_idx]
        x2, y2 = lonland[static_idx], latland[static_idx]
        
        if np.isnan(x1) or np.isnan(y1) or np.isnan(x2) or np.isnan(y2):
            continue
        
        transect_line = LineString([(x1, y1), (x2, y2)])
        
        # Query spatial index
        candidates = tree.query(transect_line)
        
        for geom_idx in candidates:
            geom = coastline_geoms[geom_idx]
            if transect_line.intersects(geom):
                intersection = transect_line.intersection(geom)
                
                # Get intersection point(s)
                if intersection.geom_type == 'Point':
                    intersections.append((intersection.x, intersection.y))
                    ts_indices.append(ts_idx)
                    n_intersected += 1
                    break  # Take first intersection
                elif intersection.geom_type == 'MultiPoint':
                    # Take the first point
                    pt = intersection.geoms[0]
                    intersections.append((pt.x, pt.y))
                    ts_indices.append(ts_idx)
                    n_intersected += 1
                    break
    
    print(f"  Matched to static: {n_matched:,}")
    print(f"  Intersections found: {len(intersections):,}")
    
    return intersections, ts_indices


def extract_land_values(mentaschi_data, ts_indices, good_quality):
    """Extract land values for target years."""
    print("Extracting land values for target years...")
    
    land = mentaschi_data['land']
    years = mentaschi_data['years']
    
    # Find year indices
    year_indices = {}
    for year in TARGET_YEARS:
        idx = np.where(years == year)[0]
        if len(idx) > 0:
            year_indices[year] = idx[0]
            print(f"  Year {year}: index {idx[0]}")
        else:
            print(f"  Year {year}: NOT FOUND")
    
    # Extract values
    n_points = len(ts_indices)
    land_values = {year: np.full(n_points, np.nan) for year in TARGET_YEARS}
    
    for i, ts_idx in enumerate(ts_indices):
        for year in TARGET_YEARS:
            if year in year_indices:
                yr_idx = year_indices[year]
                if good_quality[yr_idx, ts_idx]:
                    land_values[year][i] = land[yr_idx, ts_idx]
    
    # Compute erosion relative to 2015 (positive = land loss, negative = land gain)
    erosion = {}
    for year in TARGET_YEARS:
        if year != REFERENCE_YEAR:
            # erosion = land_2015 - land_year (positive when land was lost by 2015)
            erosion[year] = land_values[REFERENCE_YEAR] - land_values[year]
    
    # Report statistics
    for year in TARGET_YEARS:
        valid = ~np.isnan(land_values[year])
        print(f"  {year}: {np.sum(valid):,} valid values")
    
    return land_values, erosion


def save_to_netcdf(intersections, land_values, erosion, output_file):
    """Save coastline data to NetCDF."""
    print(f"Saving to {output_file}...")
    
    n_points = len(intersections)
    
    # Extract coordinates
    lon = np.array([p[0] for p in intersections])
    lat = np.array([p[1] for p in intersections])
    
    # Create dataset
    data_vars = {
        'lon': (['point'], lon),
        'lat': (['point'], lat),
    }
    
    # Add land values
    for year in TARGET_YEARS:
        data_vars[f'land_{year}'] = (['point'], land_values[year])
    
    # Add erosion variables
    for year in [2000, 2006, 2012]:
        data_vars[f'erosion{year}-{REFERENCE_YEAR}'] = (['point'], erosion[year])
    
    ds = xr.Dataset(
        data_vars,
        coords={'point': np.arange(n_points)},
        attrs={
            'title': 'European Coastline with Erosion/Accretion Changes',
            'coastline_source': 'Jian et al. 2025 - GCL2015',
            'erosion_source': 'Mentaschi et al. 2018 - Global Coastal Morphodynamics',
            'reference_year': REFERENCE_YEAR,
            'domain': f'Europe (lon: {LON_MIN} to {LON_MAX}, lat: {LAT_MIN} to {LAT_MAX})',
            'filtering': f'Excluded transects with year-to-year transitions > {MAX_TRANSITION}m or cumulative change > {MAX_CUMULATIVE}m',
            'created': '2025-12',
        }
    )
    
    # Add variable attributes
    ds['lon'].attrs = {'long_name': 'Longitude', 'units': 'degrees_east'}
    ds['lat'].attrs = {'long_name': 'Latitude', 'units': 'degrees_north'}
    
    for year in TARGET_YEARS:
        ds[f'land_{year}'].attrs = {
            'long_name': f'Land cross-shore length in {year}',
            'units': 'meters',
            'source': 'Mentaschi et al. 2018',
        }
    
    for year in [2000, 2006, 2012]:
        ds[f'erosion{year}-{REFERENCE_YEAR}'].attrs = {
            'long_name': f'Coastline erosion from {year} to {REFERENCE_YEAR}',
            'units': 'meters',
            'positive': 'erosion (land loss)',
            'negative': 'accretion (land gain)',
        }
    
    ds.to_netcdf(output_file)
    print(f"  Saved {n_points:,} coastline points")
    
    return ds


def main():
    print("=" * 60)
    print("Processing Coastline: Jian 2025 + Mentaschi 2018")
    print("=" * 60)
    print()
    
    # Load data
    coastline_gdf = load_jian_coastline()
    mentaschi_data = load_mentaschi_data()
    print()
    
    # Filter transects
    clean_mask, good_quality = filter_european_transects(mentaschi_data)
    print()
    
    # Find intersections
    intersections, ts_indices = find_transect_coastline_intersections(
        coastline_gdf, mentaschi_data, clean_mask
    )
    print()
    
    if len(intersections) == 0:
        print("ERROR: No intersections found!")
        return
    
    # Extract land values
    land_values, erosion = extract_land_values(mentaschi_data, ts_indices, good_quality)
    print()

    # Save to NetCDF
    output_file = os.path.join(OUTPUT_PATH, "coastline_europe_mentaschi.nc")
    ds = save_to_netcdf(intersections, land_values, erosion, output_file)    # Print summary statistics
    print()
    print("=" * 60)
    print("Summary Statistics")
    print("=" * 60)
    for year in [2000, 2006, 2012]:
        eros = erosion[year]
        valid = ~np.isnan(eros)
        if np.sum(valid) > 0:
            print(f"\nErosion {year} -> {REFERENCE_YEAR}:")
            print(f"  Valid points: {np.sum(valid):,}")
            print(f"  Mean: {np.nanmean(eros):.2f} m")
            print(f"  Std:  {np.nanstd(eros):.2f} m")
            print(f"  Max erosion:  {np.nanmax(eros):.1f} m")
            print(f"  Max accretion: {np.nanmin(eros):.1f} m")
    
    print()
    print("=" * 60)
    print("Processing complete!")
    print("=" * 60)
    
    return ds


if __name__ == "__main__":
    main()
