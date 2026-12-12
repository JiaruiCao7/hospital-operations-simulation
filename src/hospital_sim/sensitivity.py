"""Probe uncertain inputs without retuning the staffing plan."""

from copy import deepcopy

import numpy as np
import pandas as pd

from .experiment import interval
from .model import config, metrics, patients, simulate
from .staffing import scenarios


def evaluate():
    cfg = config()
    rosters = scenarios(cfg)
    rows = []
    for field, value in [
        ("consultation", 12),
        ("consultation", 16),
        ("assessment probability", 0.15),
        ("assessment probability", 0.35),
    ]:
        settings = deepcopy(cfg)
        if field == "consultation":
            settings["minutes"][field] = value
        else:
            settings["routes"][0] = [0, value, 0.1, 0.9 - value]
        pairs = []
        for seed in range(100):
            day = patients(settings, seed)
            pairs.append(
                [
                    metrics(day, simulate(day, rosters[key]), rosters[key])["mean_wait"]
                    for key in ["Fixed", "Move both"]
                ]
            )
        fixed, moved = np.array(pairs).T
        low, high = interval(moved - fixed)
        rows.append(
            dict(
                parameter=field,
                value=value,
                fixed=fixed.mean(),
                moved=moved.mean(),
                change=(moved - fixed).mean(),
                low=low,
                high=high,
            )
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    evaluate().to_csv("results/sensitivity.csv", index=False, float_format="%.4f")
