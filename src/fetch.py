"""Download ERA5 hourly precipitation at a point from the Open-Meteo historical API.

Open-Meteo serves ERA5 (0.25 deg, hourly) without an API key. The request is
snapped to the nearest ERA5 grid cell; the returned cell centre is recorded.
Long records are fetched in chunks with retries, because the free API limits
how much data can be requested per minute.
"""
from __future__ import annotations

import time
from pathlib import Path

import pandas as pd
import requests

API = "https://archive-api.open-meteo.com/v1/archive"


def fetch_chunk(lat: float, lon: float, start: str, end: str,
                max_retries: int = 6) -> tuple[pd.DataFrame, dict]:
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": start, "end_date": end,
        "hourly": "precipitation", "models": "era5", "timezone": "UTC",
    }
    wait = 30
    for attempt in range(max_retries):
        r = requests.get(API, params=params, timeout=120)
        if r.status_code == 429:  # rate limited: back off and retry
            print(f"    rate limited, waiting {wait} s ...")
            time.sleep(wait)
            wait = min(wait * 2, 300)
            continue
        r.raise_for_status()
        js = r.json()
        df = pd.DataFrame({
            "time_utc": pd.to_datetime(js["hourly"]["time"]),
            "precip_mm": js["hourly"]["precipitation"],
        })
        meta = {"cell_lat": js["latitude"], "cell_lon": js["longitude"],
                "elevation_m": js.get("elevation")}
        return df, meta
    raise RuntimeError("Open-Meteo kept rate-limiting; try again later.")


def fetch_point_series(lat: float, lon: float, first_year: int, last_year: int,
                       cache: Path, chunk_years: int = 5,
                       pause_s: float = 15) -> pd.DataFrame:
    """Hourly ERA5 precipitation for whole years, cached as CSV."""
    if cache.exists():
        df = pd.read_csv(cache, parse_dates=["time_utc"])
        print(f"  using cached {cache.name} ({len(df):,} hours)")
        return df
    parts, meta = [], None
    for y0 in range(first_year, last_year + 1, chunk_years):
        y1 = min(y0 + chunk_years - 1, last_year)
        print(f"  downloading {y0}-{y1} ...")
        df, meta = fetch_chunk(lat, lon, f"{y0}-01-01", f"{y1}-12-31")
        parts.append(df)
        time.sleep(pause_s)
    out = pd.concat(parts, ignore_index=True)
    out["precip_mm"] = out["precip_mm"].astype(float)
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(cache, index=False)
    print(f"  ERA5 cell {meta['cell_lat']}N {meta['cell_lon']}E, "
          f"{len(out):,} hours saved to {cache}")
    return out
