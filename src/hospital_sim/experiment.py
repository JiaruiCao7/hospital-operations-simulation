"""Run paired clinic days from the repository root."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from .model import config, metrics, patients, simulate
from .staffing import scenarios


def interval(values):
    values = np.asarray(values)
    half = t.ppf(0.975, len(values) - 1) * values.std(ddof=1) / np.sqrt(len(values))
    return values.mean() - half, values.mean() + half


def run(cfg, reps=100):
    rosters = scenarios(cfg)
    rows = []
    for factor in [1, 1.1, 1.2, 1.3]:
        for seed in range(reps):
            day = patients(cfg, seed, np.array(cfg["rates"]) * factor)
            for name, roster in rosters.items():
                if factor > 1 and name not in ("Fixed", "Move both"):
                    continue
                rows.append(
                    dict(
                        factor=factor,
                        seed=seed,
                        policy=name,
                        **metrics(day, simulate(day, roster), roster),
                    )
                )
    return pd.DataFrame(rows)


def summarise(df):
    rows = []
    for factor, block in df.groupby("factor"):
        reference = block.query("policy=='Fixed'").set_index("seed").mean_wait
        for name, group in block.groupby("policy", sort=False):
            delta = group.set_index("seed").mean_wait - reference
            low, high = interval(delta)
            rows.append(
                dict(
                    demand=factor,
                    policy=name,
                    change=delta.mean(),
                    low=low,
                    high=high,
                    **group.drop(columns=["factor", "seed", "policy"]).mean().to_dict(),
                )
            )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = Path("results")
    out.mkdir(exist_ok=True)
    data = run(config())
    data.to_csv(out / "days.csv", index=False, float_format="%.6f")
    summary = summarise(data)
    summary.to_csv(out / "comparison.csv", index=False, float_format="%.4f")
    print(summary.round(2).to_string(index=False))
