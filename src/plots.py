"""Static figures (PNG). One light theme, colour-blind-safe two-colour scheme:
blue = ERA5, orange = reported observation / the event being assessed."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ERA5 = "#257de0"
OBS = "#f47230"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.titlecolor": TEXT,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "savefig.dpi": 200, "figure.facecolor": "white",
})


def event_hyetographs(events: dict, path):
    """Hourly ERA5 precipitation (top) and running total (bottom) per event."""
    fig, axes = plt.subplots(2, len(events), figsize=(5.2 * len(events), 6.2),
                             sharex="col", gridspec_kw={"height_ratios": [1.3, 1]})
    axes = np.atleast_2d(axes).reshape(2, -1)
    for j, (key, ev) in enumerate(events.items()):
        s = ev["series"]
        t = s.index
        ax = axes[0, j]
        ax.bar(t, s.values, width=1 / 24 * 0.8, color=ERA5, align="edge")
        ax.set_title(f"{ev['title']}\n{ev['dates']}", fontsize=10, loc="left")
        ax.set_ylabel("ERA5 hourly precipitation (mm)")
        peak_t = s.idxmax()
        ax.annotate(f"peak {s.max():.1f} mm/h", (peak_t, s.max()),
                    xytext=(8, -4), textcoords="offset points", color=TEXT, fontsize=9)
        ax2 = axes[1, j]
        ax2.plot(t, s.cumsum().values, color=ERA5, lw=2, label="ERA5 running total")
        rep = ev["reported"]
        if rep["duration_h"] >= 24:
            ax2.axhline(rep["value_mm"], color=OBS, lw=2, ls="--",
                        label=f"reported: {rep['qualifier']}{rep['value_mm']} mm in {rep['duration_h']} h")
        ax2.set_ylabel("Running total (mm)")
        ax2.set_xlabel(ev["local_tz_note"].split(" (")[0])
        ax2.legend(frameon=False, fontsize=8.5, loc="upper left")
        ax2.set_ylim(bottom=0)
        ax2.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b\n%H:%M"))
        ax2.xaxis.set_major_locator(matplotlib.dates.HourLocator(byhour=[0, 12]))
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def scale_gap(rows: list[dict], path):
    """ERA5 event maximum vs reported value at the reported duration."""
    fig, ax = plt.subplots(figsize=(7.2, 2.9))
    y = np.arange(len(rows))[::-1].astype(float)
    h = 0.34
    for yi, r in zip(y, rows):
        ax.barh(yi + h / 2 + 0.02, r["era5"], height=h, color=ERA5)
        ax.barh(yi - h / 2 - 0.02, r["reported"], height=h, color=OBS)
        ax.text(r["era5"] + 2, yi + h / 2 + 0.02, f"{r['era5']:.1f} mm", va="center",
                color=TEXT, fontsize=9)
        ax.text(r["reported"] + 2, yi - h / 2 - 0.02,
                f"{r['qualifier']}{r['reported']:.0f} mm", va="center", color=TEXT, fontsize=9)
    ax.set_yticks(y, [r["label"] for r in rows])
    ax.set_xlabel("Precipitation (mm)")
    ax.set_xlim(0, max(r["reported"] for r in rows) * 1.25)
    ax.grid(axis="y", visible=False)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=ERA5, label="ERA5 (~31 km grid cell)"),
                       Patch(color=OBS, label="Reported locally")],
              frameon=False, fontsize=8.5, loc="upper right", bbox_to_anchor=(1.0, 1.02))
    ax.set_title("A 31 km reanalysis cell smooths out convective peaks", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def return_level_plot(panels: list[dict], path):
    """GEV return-level curve with 90% bootstrap band, annual maxima and event."""
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 3.9))
    axes = np.atleast_1d(axes)
    for ax, p in zip(axes, panels):
        T = p["T_curve"]
        ax.fill_between(T, p["lo"], p["hi"], color=ERA5, alpha=0.18, lw=0,
                        label="90% bootstrap range")
        ax.plot(T, p["rl"], color=ERA5, lw=2, label="GEV fit")
        am = np.sort(p["annual_max"])
        n = am.size
        T_emp = (n + 1) / (n + 1 - np.arange(1, n + 1))  # Weibull plotting position
        ax.plot(T_emp, am, "o", ms=4, mfc="white", mec=ERA5, mew=1.2,
                label=f"ERA5 annual maxima ({p['years']})")
        beyond = not (p["event_T"] <= T[-1])
        Tev = T[-1] if beyond else p["event_T"]
        ax.plot([Tev], [p["event_value"]], "D", ms=8, color=OBS, mec="white", mew=1.5,
                label=f"{p['event_label']}: {p['event_value']:.1f} mm", clip_on=False)
        if beyond:
            ax.annotate(f"return period\n> {T[-1]:.0f} yr", (Tev, p["event_value"]),
                        xytext=(-10, -6), textcoords="offset points", ha="right", va="top",
                        color=TEXT, fontsize=8.5)
        ax.set_xscale("log")
        ax.set_xlabel("Return period (years)")
        ax.set_ylabel(f"{p['duration']}-h total (mm)")
        ax.set_title(p["title"], loc="left", fontsize=10)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def annual_max_series(panels: list[dict], path):
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 3.2))
    axes = np.atleast_1d(axes)
    for ax, p in zip(axes, panels):
        am: pd.Series = p["series"]
        colors = [OBS if yr == p["event_year"] else ERA5 for yr in am.index]
        ax.bar(am.index, am.values, color=colors, width=0.8)
        ax.set_ylabel(f"Annual max {p['duration']}-h total (mm)")
        ax.set_title(p["title"], loc="left", fontsize=10)
        ax.annotate(str(p["event_year"]), (p["event_year"], am.loc[p["event_year"]]),
                    xytext=(0, 4), textcoords="offset points", ha="center",
                    color=TEXT, fontsize=9)
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
