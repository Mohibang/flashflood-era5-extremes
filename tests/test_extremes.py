"""Sanity checks on synthetic data (no internet needed):  python -m pytest -q"""
import numpy as np
import pandas as pd
from scipy import stats

from src.extremes import (annual_maxima, empirical_rank, fit_gev, return_level,
                          return_period, rolling_totals)


def test_rolling_totals():
    s = pd.Series([1.0, 2.0, 3.0, 4.0])
    tot = rolling_totals(s, (1, 2, 3))
    assert tot[2].max() == 7.0 and tot[3].max() == 9.0


def test_gev_recovers_known_parameters():
    true = (-0.1, 20.0, 5.0)  # scipy c = -xi, i.e. xi = 0.1 (heavy tail)
    x = stats.genextreme.rvs(*true[:1], loc=true[1], scale=true[2], size=4000,
                             random_state=np.random.default_rng(0))
    c, loc, scale = fit_gev(x)
    assert abs(loc - 20) < 0.5 and abs(scale - 5) < 0.4 and abs(c - true[0]) < 0.05


def test_return_level_and_period_are_inverse():
    params = (-0.1, 20.0, 5.0)
    v = return_level(params, [100])[0]
    assert abs(return_period(params, v) - 100) < 1e-6


def test_annual_maxima_and_rank():
    t = pd.date_range("2000-01-01", "2002-12-31 23:00", freq="h")
    p = np.zeros(t.size)
    p[t.get_loc(pd.Timestamp("2001-07-14 12:00"))] = 50.0
    am = annual_maxima(pd.DataFrame({"time_utc": t, "precip_mm": p}), durations=(1, 24))
    assert am.loc[2001, 1] == 50.0 and am.loc[2000, 1] == 0.0
    assert empirical_rank(am[1].values, 50.0) == (1, 3)
