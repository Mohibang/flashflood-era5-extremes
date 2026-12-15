"""Extreme-value tools: rolling-duration totals, annual maxima, GEV fits.

Conventions
-----------
* Durations are moving windows of D hours over the hourly series
  (D = 1, 3, 6, 12, 24, 48 h), so a 24-h total can start at any hour.
* Annual maxima are block maxima per calendar year.
* The GEV is fitted by maximum likelihood with scipy. scipy's shape c equals
  -xi in the climate literature: xi > 0 (c < 0) means a heavy upper tail.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

DURATIONS_H = (1, 3, 6, 12, 24, 48)
RETURN_PERIODS = (2, 5, 10, 25, 50, 100)


def rolling_totals(series: pd.Series, durations=DURATIONS_H) -> pd.DataFrame:
    """Moving D-hour totals (mm) for each duration; series is hourly mm."""
    s = series.fillna(0.0)
    return pd.DataFrame({d: s.rolling(d, min_periods=d).sum() for d in durations})


def event_maxima(series: pd.Series, durations=DURATIONS_H) -> dict[int, float]:
    tot = rolling_totals(series, durations)
    return {d: float(tot[d].max()) for d in durations}


def annual_maxima(df: pd.DataFrame, durations=DURATIONS_H,
                  min_hours: int = 8000) -> pd.DataFrame:
    """Calendar-year maxima of D-hour totals. Years with < min_hours valid
    hours are dropped so a partial year cannot bias the sample."""
    s = df.set_index("time_utc")["precip_mm"]
    tot = rolling_totals(s, durations)
    valid = s.notna().groupby(s.index.year).sum()
    am = tot.groupby(tot.index.year).max()
    return am.loc[valid[valid >= min_hours].index]


def fit_gev(sample) -> tuple[float, float, float]:
    """MLE GEV fit, started from a Gumbel fit for stability. Returns (c, loc, scale)."""
    x = np.asarray(sample, dtype=float)
    x = x[np.isfinite(x)]
    loc0, scale0 = stats.gumbel_r.fit(x)
    c, loc, scale = stats.genextreme.fit(x, 0.0, loc=loc0, scale=scale0)
    return float(c), float(loc), float(scale)


def return_level(params, T) -> np.ndarray:
    c, loc, scale = params
    return stats.genextreme.ppf(1 - 1 / np.asarray(T, dtype=float), c, loc=loc, scale=scale)


def return_period(params, value: float) -> float:
    """Return period (years) of a value under the fitted GEV. Returns inf
    if the value lies beyond a bounded upper tail."""
    c, loc, scale = params
    p_exceed = stats.genextreme.sf(value, c, loc=loc, scale=scale)
    return float(np.inf) if p_exceed <= 0 else float(1 / p_exceed)


def bootstrap_return_levels(sample, T=RETURN_PERIODS, n_boot: int = 300,
                            seed: int = 1) -> np.ndarray:
    """Non-parametric bootstrap of return levels. Returns array (n_boot, len(T))."""
    rng = np.random.default_rng(seed)
    x = np.asarray(sample, dtype=float)
    out = np.full((n_boot, len(T)), np.nan)
    for i in range(n_boot):
        xb = rng.choice(x, size=x.size, replace=True)
        try:
            out[i] = return_level(fit_gev(xb), T)
        except Exception:  # an occasional failed fit is left as NaN
            pass
    return out


def empirical_rank(sample, value: float) -> tuple[int, int]:
    """Rank of value among the annual maxima (1 = largest) and sample size."""
    x = np.sort(np.asarray(sample, dtype=float))[::-1]
    return int(np.sum(x > value) + 1), int(x.size)
