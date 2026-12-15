"""Step 2 (needs internet, a few minutes): download 1950-2025 hourly ERA5 at
each event's grid cell, fit GEV distributions to annual maxima for 1-48 h
durations, and estimate how rare each event is in ERA5's own climate.

    python run_climatology.py            # default 1950-2025, 300 bootstrap samples
    python run_climatology.py --n-boot 1000
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.extremes import (DURATIONS_H, RETURN_PERIODS, annual_maxima,
                          bootstrap_return_levels, empirical_rank, event_maxima,
                          fit_gev, return_level, return_period)
from src.fetch import fetch_point_series
from src.plots import annual_max_series, return_level_plot

ap = argparse.ArgumentParser()
ap.add_argument("--first-year", type=int, default=1950)
ap.add_argument("--last-year", type=int, default=2025)
ap.add_argument("--n-boot", type=int, default=300)
args = ap.parse_args()

ROOT = Path(__file__).parent
events = json.loads((ROOT / "events.json").read_text())
T_curve = np.logspace(np.log10(1.1), np.log10(500), 80)

summary, rl_rows, rl_panels, am_panels = [], [], [], []
for key, ev in events.items():
    print(f"\n{ev['title']}")
    df = fetch_point_series(ev["request_lat"], ev["request_lon"], args.first_year,
                            args.last_year, ROOT / "data" / "climatology" / f"{key}.csv")
    am = annual_maxima(df)
    s = df.set_index("time_utc")["precip_mm"]
    ev_s = s.loc[ev["event_start"]:f"{ev['event_end']} 23:00"]
    ev_max = event_maxima(ev_s)
    ev_year = pd.Timestamp(ev["event_start"]).year

    for d in DURATIONS_H:
        params = fit_gev(am[d].values)
        boot = bootstrap_return_levels(am[d].values, RETURN_PERIODS, n_boot=args.n_boot)
        rl = return_level(params, RETURN_PERIODS)
        T_ev = return_period(params, ev_max[d])
        rank, n = empirical_rank(am[d].values, ev_max[d])
        summary.append({"event": key, "duration_h": d,
                        "event_max_mm": round(ev_max[d], 1),
                        "gev_return_period_yr": round(T_ev, 0) if np.isfinite(T_ev) else "beyond fitted tail",
                        "rank_in_annual_maxima": f"{rank} of {n}" if rank <= n else f"below all {n}",
                        # beyond ~3x the record length a GEV return period is
                        # an extrapolation, not an estimate
                        "reliable": bool(np.isfinite(T_ev) and T_ev <= 3 * n),
                        "gev_xi": round(-params[0], 3), "gev_loc": round(params[1], 2),
                        "gev_scale": round(params[2], 2)})
        for T, v, lo, hi in zip(RETURN_PERIODS, rl, np.nanpercentile(boot, 5, axis=0),
                                np.nanpercentile(boot, 95, axis=0)):
            rl_rows.append({"event": key, "duration_h": d, "return_period_yr": T,
                            "return_level_mm": round(v, 1), "p05_mm": round(lo, 1),
                            "p95_mm": round(hi, 1)})
        print(f"  {d:>2} h: event {ev_max[d]:6.1f} mm | GEV return period "
              f"{T_ev:,.0f} yr | rank " + (f"{rank}/{n}" if rank <= n else f"below all {n}"))

    # figures use the duration at which local rainfall was reported
    d = ev["reported"]["duration_h"]
    params = fit_gev(am[d].values)
    boot_c = bootstrap_return_levels(am[d].values, T_curve, n_boot=args.n_boot)
    years = f"{am.index.min()}-{am.index.max()}"
    rl_panels.append({"title": f"{ev['title'].split(',')[0]}: {d}-h totals at the ERA5 cell",
                      "T_curve": T_curve, "rl": return_level(params, T_curve),
                      "lo": np.nanpercentile(boot_c, 5, axis=0),
                      "hi": np.nanpercentile(boot_c, 95, axis=0),
                      "annual_max": am[d].values, "years": years, "duration": d,
                      "event_value": ev_max[d], "event_T": return_period(params, ev_max[d]),
                      "event_label": f"{ev_year} event"})
    am_panels.append({"title": f"{ev['title'].split(',')[0]}: annual maxima {years}, {ev_year} in orange", "series": am[d],
                      "duration": d, "event_year": ev_year, "event_value": ev_max[d]})

out = ROOT / "results"
out.mkdir(exist_ok=True)
pd.DataFrame(summary).to_csv(out / "event_return_periods.csv", index=False)
pd.DataFrame(rl_rows).to_csv(out / "return_levels.csv", index=False)
return_level_plot(rl_panels, ROOT / "figures" / "fig3_return_levels.png")
annual_max_series(am_panels, ROOT / "figures" / "fig4_annual_maxima.png")
print("\nSaved results/event_return_periods.csv, results/return_levels.csv, figures/fig3, fig4")
