#!/usr/bin/env bash
# Gridded ERA5 analysis of the July 2021 event with CDO (Climate Data Operators).
# Run after cdo/download_era5_cds.py.  Install CDO: conda install -c conda-forge cdo
set -euo pipefail
cd "$(dirname "$0")/.."
IN=data/era5_tp_ahr_2021.nc
OUT=data/cdo
mkdir -p "$OUT"

# 1. metres -> millimetres, single precision
cdo -b F32 -setattribute,tp@units=mm -mulc,1000 "$IN" "$OUT/tp_mm.nc"

# 2. 48-h total for the core of the event (hours ending 13 Jul 01 UTC .. 15 Jul 00 UTC)
cdo -timsum -seldate,2021-07-13T01:00:00,2021-07-15T00:00:00 "$OUT/tp_mm.nc" "$OUT/tp_48h_total.nc"

# 3. largest hourly value and largest moving 24-h total in every grid cell
cdo timmax "$OUT/tp_mm.nc" "$OUT/tp_max_1h.nc"
cdo -timmax -runsum,24 "$OUT/tp_mm.nc" "$OUT/tp_max_24h.nc"

# 4. numbers for the README
echo "Max 48-h total in any cell of the box (mm):"
cdo -s -outputf,%8.1f -fldmax "$OUT/tp_48h_total.nc"
echo "Number of cells with a 48-h total above 100 mm:"
cdo -s -outputf,%8.0f -fldsum -gtc,100 "$OUT/tp_48h_total.nc"
echo "Mean 48-h total over an approximate Ahr catchment box, 6.5-7.3E 50.25-50.6N (mm):"
cdo -s -outputf,%8.1f -fldmean -sellonlatbox,6.5,7.3,50.25,50.6 "$OUT/tp_48h_total.nc"
echo "Max hourly value in the box (mm/h):"
cdo -s -outputf,%8.1f -fldmax "$OUT/tp_max_1h.nc"
