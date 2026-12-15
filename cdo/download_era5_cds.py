"""Download gridded ERA5 hourly total precipitation for the Ahr event box from
the Copernicus Climate Data Store (free account and API key needed:
https://cds.climate.copernicus.eu/how-to-api).

    pip install cdsapi
    python cdo/download_era5_cds.py

ERA5 'tp' is in metres; each hourly value is the accumulation over the hour
ending at the time stamp.
"""
import cdsapi

request = {
    "product_type": ["reanalysis"],
    "variable": ["total_precipitation"],
    "year": ["2021"],
    "month": ["07"],
    "day": ["12", "13", "14", "15", "16"],
    "time": [f"{h:02d}:00" for h in range(24)],
    "data_format": "netcdf",
    "download_format": "unarchived",
    "area": [52.0, 5.0, 49.0, 9.0],  # North, West, South, East (western Germany, Belgium)
}

cdsapi.Client().retrieve("reanalysis-era5-single-levels", request,
                         "data/era5_tp_ahr_2021.nc")
print("saved data/era5_tp_ahr_2021.nc")
