"""Map of the ERA5 48-h precipitation total produced by cdo_event_analysis.sh.

    python cdo/plot_48h_map.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.plots import TEXT  # noqa: E402  (also applies the shared style)

ds = xr.open_dataset(ROOT / "data" / "cdo" / "tp_48h_total.nc")
da = ds["tp"].squeeze(drop=True)
lat = "latitude" if "latitude" in da.dims else "lat"
lon = "longitude" if "longitude" in da.dims else "lon"

fig, ax = plt.subplots(figsize=(6.4, 4.6))
# sequential single-hue scale: light = little rain, dark = a lot
pcm = da.plot.pcolormesh(ax=ax, x=lon, y=lat, cmap="Blues", vmin=0,
                         add_colorbar=False)
cb = fig.colorbar(pcm, ax=ax, label="48-h total (mm)")
ax.plot(6.88, 50.51, marker="^", ms=8, color="#f47230", mec="white", mew=1.2)
ax.annotate("Ahr valley", (6.88, 50.51), xytext=(6, 6), textcoords="offset points",
            color=TEXT, fontsize=9)
ax.set_title("ERA5 48-h precipitation, 13-14 July 2021", loc="left", fontsize=10)
ax.set_xlabel("Longitude (°E)")
ax.set_ylabel("Latitude (°N)")
ax.grid(False)
fig.tight_layout()
out = ROOT / "figures" / "fig5_era5_48h_map.png"
fig.savefig(out)
print(f"saved {out}")
