# Flash-flood rainfall in ERA5: what a 31 km reanalysis sees and misses

A small, reproducible study of hourly precipitation during two deadly flash
floods, using ERA5 reanalysis at the grid cell over each event:

| Event | Dates | Reported rainfall |
|---|---|---|
| Ahr valley, western Germany | 13–15 July 2021 | 2-day totals above 150 mm over a large area (Ludwig et al., 2023) |
| Buner, Khyber Pakhtunkhwa, Pakistan | 14–16 August 2025 | about 150 mm in one hour during the 15 August cloudburst (UN OCHA rapid needs assessment; a humanitarian report, not a verified gauge record) |

The questions:

1. How much rain does ERA5 put in the event's grid cell over 1 to 48 hours?
2. How does that compare with what was reported on the ground?
3. How rare was each event in ERA5's own 1950–2025 climate (GEV fit to annual maxima)?

## Step 1: the events in ERA5

![ERA5 hourly precipitation and running totals](figures/fig1_event_hyetographs.png)

*Figure 1. Hourly ERA5 precipitation (bars) and accumulated depth (line) at the
event grid cell. Dashed: reported 48 h depth for the Ahr.*

![ERA5 depth-duration maxima vs reported values](figures/fig2_era5_vs_reported.png)

*Figure 2. Maximum ERA5 depth for 1–48 h windows during each event (open
symbols), reported values (filled; the arrow marks a lower bound), and the
Jennings (1950) world-record envelope.*

Maximum ERA5 totals in each event window (moving windows over hourly data):

| Event (ERA5 cell) | 1 h | 3 h | 6 h | 12 h | 24 h | 48 h |
|---|---|---|---|---|---|---|
| Ahr 2021 (50.5° N, 7.0° E) | 10.2 | 27.0 | 42.7 | 60.8 | 74.9 | 97.2 mm |
| Buner 2025 (34.5° N, 72.5° E) | 5.8 | 16.3 | 25.9 | 35.6 | 47.8 | 53.5 mm |

* **Ahr:** ERA5 reproduces a long, organised rain event. Its 48-h total of 97 mm
  is at most two-thirds of the more than 150 mm that fell over a large area.
* **Buner:** the cloudburst is almost invisible. ERA5's wettest hour is 5.8 mm,
  about 1/26 of the roughly 150 mm reported locally.

The gap is largest where the storm was smallest and shortest. A 31 km cell
averages a convective cell of a few kilometres over about 1,000 km², and
ERA5 parameterises convection instead of resolving it. This is the reason for
convection-permitting (km-scale) simulations such as ICON at 1–3 km: they can
reproduce the sub-hourly intensities that drive flash floods.

## Step 2: how rare was each event in ERA5's climate?

`run_climatology.py` downloads 76 years (1950–2025) of hourly ERA5 at each
cell and fits a generalised extreme value (GEV) distribution to the annual
maxima of 1, 3, 6, 12, 24 and 48-h totals. It reports return levels with 90%
bootstrap ranges, the return period of each event, and the event's rank in the
76-year record.

GEV return period (years) of the event maximum, and its rank among the 76
annual maxima (1 = largest):

| Duration | Ahr 2021 | | Buner 2025 | |
|---|---|---|---|---|
| | return period | rank | return period | rank |
| 1 h | 25 | 6 | ~1 | 73 |
| 3 h | 91 | 1 | ~1 | 68 |
| 6 h | 133 | 1 | ~1 | 67 |
| 12 h | 410* | 1 | ~1 | 72 |
| 24 h | 307* | 1 | ~1 | 74 |
| 48 h | 129 | 2† | ~1 | below all |

\* beyond three times the record length, an extrapolation.
† the only larger value is 2021's own annual maximum (97.4 mm), from a window
running a few hours past the event period.

![GEV return levels](figures/fig3_return_levels.png)

*Figure 3. GEV return-level curves with 90% bootstrap range, ERA5 annual
maxima (Weibull plotting positions) and the event, at the duration of the
reported value.*

![Annual maxima](figures/fig4_annual_maxima.png)

*Figure 4. ERA5 annual maxima at the reported duration; the dot marks the
event, which need not be that year's maximum.*

* **Ahr:** in ERA5's own climate the event is the largest 3–48 h total in
  76 years, with return periods of roughly 100–400 years. ERA5 captures that
  the event was exceptional, but not how much rain fell.
* **Buner:** ERA5 sees an ordinary day. Its 1 h maximum of 5.8 mm is smaller
  than 72 of the 76 annual maxima, and its 48 h total is smaller than all of
  them, including 2025's own (96.9 mm, from a different monsoon storm). At
  this scale the cloudburst is missing from the reanalysis, not just damped.

Read the return periods with care. Beyond about three times the record length
(~230 years) a GEV return period is an extrapolation, not an estimate, and the
CSV flags it (`reliable = False`). A return period computed from ERA5 also says
how rare the event is *in ERA5*. That is not the same as how rare the
observed rainfall was.

## Step 3 (optional): gridded ERA5 and CDO

`cdo/` downloads the full ERA5 grid over western Germany and Belgium from the
Copernicus Climate Data Store. It then uses CDO to compute the 48-h event
total, the largest hourly value and the largest moving 24-h total in every
cell, and draws a map. This shows whether the Ahr cell used above sits under
the core of the rain field.

## How to run

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q             # 4 checks on synthetic data
python run_events.py            # step 1, offline, uses data/events/*.csv
python run_climatology.py       # step 2, needs internet, a few minutes
# step 3: needs a free CDS account and API key, plus CDO
pip install cdsapi && python cdo/download_era5_cds.py
bash cdo/cdo_event_analysis.sh && python cdo/plot_48h_map.py
```

## Methods in brief

* **Data:** ERA5 hourly total precipitation (Hersbach et al., 2020), 0.25°
  grid, accessed as point series through the Open-Meteo historical API
  (`models=era5`); the request snaps to the nearest grid cell.
* **Durations:** moving D-hour sums of the hourly series, so a 24-h window can
  start at any hour, not only at midnight.
* **Extremes:** calendar-year block maxima, a GEV fitted by maximum likelihood
  (`scipy.stats.genextreme`, shape c = −ξ) and a non-parametric bootstrap for
  uncertainty. Years with fewer than 8,000 valid hours are dropped.
* **Checks:** unit tests recover known GEV parameters from synthetic samples,
  and return level and return period are confirmed to be inverses. The CDO
  moving 24-h maximum matches an independent xarray calculation exactly.

## Limitations

* One grid cell per event. The heaviest rain may have fallen in a
  neighbouring cell (step 3 checks this for the Ahr).
* The reported values differ in kind: an area statement for the Ahr and a
  single unverified figure for Buner. They show the scale of the gap and are
  not a validation.
* ERA5 precipitation is a model forecast field, constrained only indirectly by
  observations, and less reliable before the satellite era.
* Rainfall alone does not make a flash flood. Antecedent soil moisture,
  terrain and channel debris also mattered in both events. The next step would
  be to add soil moisture and run a coupled hydrological model.

## References

* Hersbach, H. et al. (2020). The ERA5 global reanalysis. *Q. J. R. Meteorol. Soc.* 146, 1999–2049.
* Mohr, S. et al. (2023). A multi-disciplinary analysis of the exceptional flood event of July 2021 in central Europe – Part 1: Event description and analysis. *Nat. Hazards Earth Syst. Sci.* 23, 525–551.
* Ludwig, P. et al. (2023). A multi-disciplinary analysis of the exceptional flood event of July 2021 in central Europe – Part 2: Historical context and relation to climate change. *Nat. Hazards Earth Syst. Sci.* 23, 1287–1311.
* UN OCHA / ReliefWeb (2025). Rapid needs assessment report, monsoon flood, August 2025 (Khyber Pakhtunkhwa).

Data: Copernicus Climate Change Service ERA5, via Open-Meteo (CC BY 4.0).
Code: MIT licence. Author: Mohib Abbasi, LUT University.
