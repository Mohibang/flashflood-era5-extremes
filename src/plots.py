"""Static figures (PNG), journal style: greyscale for ERA5, one dark red for the
reported observation / the event being assessed, panel letters instead of titles."""
from __future__ import annotations

import string

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

TEXT = "black"
ERA5 = "black"
ERA5_FILL = "0.55"
BAND = "0.85"
OBS = "#a50f15"

# single-column 85 mm, double-column 175 mm
COL1, COL2 = 85 / 25.4, 175 / 25.4

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "axes.linewidth": 0.6, "lines.linewidth": 1.0,
    "xtick.direction": "in", "ytick.direction": "in",
    "xtick.top": True, "ytick.right": True,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
    "xtick.major.size": 3, "ytick.major.size": 3,
    "axes.grid": False, "legend.frameon": False,
    "savefig.dpi": 300, "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
    "figure.facecolor": "white",
})


def _letter(ax, i, text=""):
    ax.text(0.02, 0.97, f"({string.ascii_lowercase[i]}) {text}".rstrip(),
            transform=ax.transAxes, ha="left", va="top", fontsize=8)


def _short(ev):
    return ev["title"].split(" ")[0]


def event_hyetographs(events: dict, path):
    """Hourly ERA5 precipitation (bars, left) and accumulated depth (line, right)."""
    n = len(events)
    fig, axes = plt.subplots(n, 1, figsize=(COL2, 2.0 * n))
    axes = np.atleast_1d(axes)
    for i, (ax, (key, ev)) in enumerate(zip(axes, events.items())):
        s = ev["series"]
        ax.bar(s.index, s.values, width=1 / 24, align="edge", color=ERA5_FILL,
               edgecolor="none")
        ax.set_ylabel("Hourly precipitation (mm h$^{-1}$)")
        ax.set_ylim(0, s.max() * 1.35)
        ax.set_xlim(s.index[0], s.index[-1] + pd.Timedelta(hours=1))
        ax.xaxis.set_major_locator(mdates.DayLocator())
        ax.xaxis.set_minor_locator(mdates.HourLocator(byhour=[6, 12, 18]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %Y"))
        ax.tick_params(right=False)

        a2 = ax.twinx()
        a2.tick_params(direction="in")
        a2.plot(s.index + pd.Timedelta(hours=1), s.cumsum().values, color=ERA5)
        rep = ev["reported"]
        top = s.sum()
        if rep["duration_h"] >= 24:
            a2.axhline(rep["value_mm"], color=OBS, lw=0.8, ls=(0, (4, 2)))
            a2.text(0.99, rep["value_mm"] * 0.97, f"reported {rep['qualifier']}{rep['value_mm']} mm "
                    f"in {rep['duration_h']} h", color=OBS, fontsize=7, ha="right", va="top",
                    transform=a2.get_yaxis_transform())
            top = max(top, rep["value_mm"])
        a2.set_ylim(0, top * 1.3)
        a2.set_ylabel("Accumulated (mm)")
        _letter(ax, i, f"{_short(ev)}, ERA5 cell {ev['era5_cell_lat']}°N "
                f"{ev['era5_cell_lon']}°E; peak {s.max():.1f} mm h$^{{-1}}$")
    axes[-1].set_xlabel("Time (UTC)")
    fig.tight_layout(h_pad=0.8)
    fig.savefig(path)
    plt.close(fig)


# Jennings (1950) world-record point rainfall envelope, R = 422 D^0.475 (mm, h)
def _jennings(d_h):
    return 422.0 * np.asarray(d_h, float) ** 0.475


def depth_duration(events: dict, path):
    """ERA5 event maximum depth vs duration, reported value, world-record envelope."""
    fig, ax = plt.subplots(figsize=(COL1, COL1 * 0.85))
    d = np.logspace(0, np.log10(48), 50)
    ax.plot(d, _jennings(d), color="0.6", lw=0.8, ls=(0, (1, 1.5)))
    ax.text(2.2, _jennings(2.2) * 1.15, "world-record envelope (Jennings 1950)",
            color="0.45", fontsize=6.5, ha="left", va="bottom", rotation=17)
    markers = ["o", "s", "^", "D"]
    for k, (key, ev) in enumerate(events.items()):
        mx = ev["maxima"]
        dur = sorted(mx)
        m = markers[k % len(markers)]
        ax.plot(dur, [mx[x] for x in dur], color=ERA5, marker=m, ms=3.5, mfc="white",
                mew=0.8, label=f"{_short(ev)} ERA5")
        rep = ev["reported"]
        ax.plot(rep["duration_h"], rep["value_mm"], marker=m, ms=4.5, color=OBS, ls="none",
                label=f"{_short(ev)} reported")
        if rep["qualifier"] == ">":
            ax.annotate("", (rep["duration_h"], rep["value_mm"] * 1.45),
                        (rep["duration_h"], rep["value_mm"] * 1.06),
                        arrowprops=dict(arrowstyle="-|>", color=OBS, lw=0.7,
                                        mutation_scale=6))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 3, 6, 12, 24, 48], ["1", "3", "6", "12", "24", "48"])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlim(0.8, 60)
    ax.set_ylim(2, 6000)
    ax.set_xlabel("Duration (h)")
    ax.set_ylabel("Maximum depth (mm)")
    ax.legend(loc="lower right", handlelength=1.6, borderaxespad=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def return_level_plot(panels: list[dict], path):
    """GEV return-level curve with 90% bootstrap band, annual maxima and event."""
    fig, axes = plt.subplots(1, len(panels), figsize=(COL2, COL2 * 0.36))
    axes = np.atleast_1d(axes)
    for i, (ax, p) in enumerate(zip(axes, panels)):
        T = p["T_curve"]
        ax.fill_between(T, p["lo"], p["hi"], color=BAND, lw=0, label="90% bootstrap")
        ax.plot(T, p["rl"], color=ERA5, label="GEV")
        am = np.sort(p["annual_max"])
        n = am.size
        T_emp = (n + 1) / (n + 1 - np.arange(1, n + 1))  # Weibull plotting position
        ax.plot(T_emp, am, "o", ms=2.5, mfc="white", mec=ERA5, mew=0.6,
                label=f"Annual maxima {p['years']}")
        beyond = not (p["event_T"] <= T[-1])
        Tev = T[-1] if beyond else p["event_T"]
        ax.plot([Tev], [p["event_value"]], "o", ms=4.5, color=OBS, clip_on=False,
                label=p["event_label"])
        if beyond:
            ax.annotate(f"T > {T[-1]:.0f} yr", (Tev, p["event_value"]), xytext=(-6, 0),
                        textcoords="offset points", ha="right", va="center", color=OBS,
                        fontsize=7)
        ax.set_xscale("log")
        ax.set_xlim(1, T[-1] * 1.05)
        ax.set_xticks([1, 2, 5, 10, 20, 50, 100, 200, 500],
                      ["1", "2", "5", "10", "20", "50", "100", "200", "500"])
        ax.set_xlabel("Return period (yr)")
        ax.set_ylabel(f"{p['duration']} h depth (mm)")
        title = p["title"].split(":")[0]
        _letter(ax, i, f"{title.split(' ')[0]}, {p['duration']} h")
    h, _ = axes[0].get_legend_handles_labels()
    years = panels[0]["years"].replace("-", "–")
    fig.tight_layout(w_pad=1.5, rect=(0, 0.07, 1, 1))
    fig.legend(h, ["90% bootstrap range", "GEV fit", f"Annual maxima {years}", "Event"],
               loc="lower center", ncol=4, handlelength=1.6, columnspacing=2.0,
               bbox_to_anchor=(0.5, 0.0))
    fig.savefig(path)
    plt.close(fig)


def annual_max_series(panels: list[dict], path):
    fig, axes = plt.subplots(1, len(panels), figsize=(COL2, COL2 * 0.3))
    axes = np.atleast_1d(axes)
    for i, (ax, p) in enumerate(zip(axes, panels)):
        am: pd.Series = p["series"]
        ax.bar(am.index, am.values, color=ERA5_FILL, width=0.75, edgecolor="none")
        # the event, which need not be that year's annual maximum
        ax.plot(p["event_year"], p["event_value"], "o", ms=4, color=OBS, clip_on=False)
        ax.set_xlim(am.index.min() - 1, am.index.max() + 1)
        ax.set_ylim(0, am.max() * 1.25)
        ax.set_xlabel("Year")
        ax.set_ylabel(f"Annual max {p['duration']} h depth (mm)")
        ax.tick_params(top=False)
        title = p["title"].split(":")[0]
        _letter(ax, i, f"{title.split(' ')[0]}; dot: {p['event_year']} event")
    fig.tight_layout(w_pad=1.5)
    fig.savefig(path)
    plt.close(fig)
