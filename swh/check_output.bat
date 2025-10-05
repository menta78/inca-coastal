@echo off
call D:\Programs\Miniforge3-25.3.1\Scripts\activate.bat inca-coastal
python -c "import xarray as xr; import numpy as np; ds=xr.open_dataset('swh_5year_statistics.nc'); print('Dataset info:'); print(ds); print('\nYears:', ds.year.values); print('\nSample statistics for year 2000:'); print('Mean range:', np.nanmin(ds.mean.sel(year=2000)).values, 'to', np.nanmax(ds.mean.sel(year=2000)).values); print('Max range:', np.nanmin(ds.max.sel(year=2000)).values, 'to', np.nanmax(ds.max.sel(year=2000)).values)"
pause