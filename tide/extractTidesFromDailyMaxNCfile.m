clear all
close all

%% INPUT DATA
pdata = '/Users/michalisvousdoukas/Documents/globalFES2022_daily_maxima.nc';

lon = ncread(pdata,'longitude');
lat = ncread(pdata,'latitude');
time = ncread(pdata,'time');       % days since 1980-01-01 (assumed)

% Convert to MATLAB datenum
sd = time + datenum('1980-01-01');

% Spatial subset
lonLim = [-50 42];
latLim = [26 71.9777];

iIN = find(lon > lonLim(1) & lon < lonLim(2) & ...
           lat > latLim(1) & lat < latLim(2));

% Quick check plot (optional)
figure
scatter(lon,lat,'.'); hold on
scatter(lon(iIN),lat(iIN),'r.')
title('Selected grid points')

%% YEARS OF INTEREST
yearss = [2000, 2006, 2012, 2018, 2021];

nPoint = numel(iIN);
nYear  = numel(yearss);

% Fixed lon/lat arrays for the subset of points
lonSub = lon(iIN);
latSub = lat(iIN);

%% PREALLOCATE ARRAYS FOR PERCENTILES
% Dimensions: (point, year)
meanPct   = NaN(nPoint, nYear);
pct90Pct  = NaN(nPoint, nYear);
pct99Pct  = NaN(nPoint, nYear);

%% MAIN LOOP
for iy = 1:nYear

    thisYear = yearss(iy);
    ycentral = datenum([num2str(thisYear) '/01/01']);

    % ±2 years window around central year
    yIN = find(sd > (ycentral - 2*365) & sd < (ycentral + 2*365));

    fprintf('Processing year %d, time indices %d:%d\n', ...
        thisYear, min(yIN), max(yIN));

    for ip = 1:nPoint

        gridIndex = iIN(ip);

        fprintf('%d: point %d of %d (global index %d)\n', ...
            thisYear, ip, nPoint, gridIndex);

        % Read sea level for this point and time window
        % Assumes variable 'elevation(time, point)'
        slev = ncread(pdata, 'elevation', ...
            [min(yIN) gridIndex], ...
            [1 + max(yIN) - min(yIN), 1]) / 100;   % convert to meters if cm

        % If you strictly want full coverage (no NaNs), keep this:
        if sum(isnan(slev)) == 0
            meanPct(ip, iy)  = nanmean(slev);
            pct90Pct(ip, iy) = prctile(slev, 90);
            pct99Pct(ip, iy) = prctile(slev, 99);
        else
            % If you prefer to allow partial NaNs, you could do:
            % meanPct(ip, iy)  = nanmean(slev);
            % pct90Pct(ip, iy) = prctile(slev, 90);
            % pct99Pct(ip, iy) = prctile(slev, 99);
            % and not have this "else".
            meanPct(ip, iy)  = NaN;
            pct90Pct(ip, iy) = NaN;
            pct99Pct(ip, iy) = NaN;
        end
    end
end

%% CREATE NETCDF OUTPUT
outFile = 'TidalPercentiles_FES2022_subset.nc';

% Delete if exists
if isfile(outFile)
    delete(outFile);
end

% Define dimensions
nccreate(outFile, 'point', 'Dimensions', {'point', nPoint});
% nccreate(outFile, 'year',  'Dimensions', {'year',  nYear});

% Define coordinate vars
nccreate(outFile, 'lon',  'Dimensions', {'point', nPoint}, ...
                          'Datatype', 'single');
nccreate(outFile, 'lat',  'Dimensions', {'point', nPoint}, ...
                          'Datatype', 'single');
nccreate(outFile, 'year', 'Dimensions', {'year',  nYear}, ...
                          'Datatype', 'int16');

% Define data vars: mean, 90th, 99th percentiles
% Dimensions: (point, year)
nccreate(outFile, 'mean',  ...
        'Dimensions', {'point', nPoint, 'year', nYear}, ...
        'Datatype', 'single');
nccreate(outFile, 'pct90', ...
        'Dimensions', {'point', nPoint, 'year', nYear}, ...
        'Datatype', 'single');
nccreate(outFile, 'pct99', ...
        'Dimensions', {'point', nPoint, 'year', nYear}, ...
        'Datatype', 'single');

% Optional: add attributes
ncwriteatt(outFile, 'lon',  'standard_name', 'longitude');
ncwriteatt(outFile, 'lon',  'units',         'degrees_east');
ncwriteatt(outFile, 'lat',  'standard_name', 'latitude');
ncwriteatt(outFile, 'lat',  'units',         'degrees_north');
ncwriteatt(outFile, 'year', 'standard_name', 'year');
ncwriteatt(outFile, 'mean', 'long_name',     'Mean daily max tidal elevation');
ncwriteatt(outFile, 'mean', 'units',         'm');
ncwriteatt(outFile, 'pct90','long_name',     '90th percentile tidal elevation');
ncwriteatt(outFile, 'pct90','units',         'm');
ncwriteatt(outFile, 'pct99','long_name',     '99th percentile tidal elevation');
ncwriteatt(outFile, 'pct99','units',         'm');

% Write data
ncwrite(outFile, 'lon',  single(lonSub));
ncwrite(outFile, 'lat',  single(latSub));
ncwrite(outFile, 'year', int16(yearss));

ncwrite(outFile, 'mean',  single(meanPct));
ncwrite(outFile, 'pct90', single(pct90Pct));
ncwrite(outFile, 'pct99', single(pct99Pct));

fprintf('NetCDF written: %s\n', outFile);