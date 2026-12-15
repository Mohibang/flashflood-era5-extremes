"""Step 1 (works offline): analyse the two flash-flood events from the cached
ERA5 hourly data in data/events/ and compare with locally reported rainfall.

    python run_events.py
"""
import json
from pathlib import Path

import pandas as pd

from src.extremes import DURATIONS_H, event_maxima
from src.plots import event_hyetographs, scale_gap

ROOT = Path(__file__).parent
events = json.loads((ROOT / "events.json").read_text())

rows, table = [], []
for key, ev in events.items():
    df = pd.read_csv(ROOT / "data" / "events" / f"{key}.csv", parse_dates=["time_utc"])
    s = df.set_index("time_utc")["precip_mm"]
    ev["series"] = s
    mx = event_maxima(s)
    rep = ev["reported"]
    table.append({"event": key, **{f"max_{d}h_mm": round(mx[d], 1) for d in DURATIONS_H},
                  "event_total_mm": round(s.sum(), 1),
                  "reported": f"{rep['qualifier']}{rep['value_mm']} mm in {rep['duration_h']} h"})
    rows.append({"label": f"{ev['title'].split(',')[0]}\n({rep['duration_h']}-h total)",
                 "era5": mx[rep["duration_h"]], "reported": rep["value_mm"],
                 "qualifier": ">" if rep["qualifier"] == ">" else "~"})
    ratio = rep["value_mm"] / mx[rep["duration_h"]]
    print(f"{ev['title']} ({ev['dates']})")
    print(f"  ERA5 cell {ev['era5_cell_lat']}N {ev['era5_cell_lon']}E")
    print("  ERA5 max totals: " + ", ".join(f"{d} h {mx[d]:.1f} mm" for d in DURATIONS_H))
    print(f"  reported: {rep['text']}")
    print(f"  reported / ERA5 at {rep['duration_h']} h: {ratio:.1f}x\n")

out = ROOT / "results"
out.mkdir(exist_ok=True)
pd.DataFrame(table).to_csv(out / "event_maxima.csv", index=False)
event_hyetographs(events, ROOT / "figures" / "fig1_event_hyetographs.png")
scale_gap(rows, ROOT / "figures" / "fig2_era5_vs_reported.png")
print("Saved results/event_maxima.csv and figures/fig1, fig2")
