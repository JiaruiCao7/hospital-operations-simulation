"""Weekly refits and next-day predictions on a separate synthetic calendar."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import PoissonRegressor

from .model import config, metrics, patients, simulate
from .staffing import plan


def calendar(cfg):
    days = []
    for d in range(112):
        rates = np.array(cfg["rates"]) * [1.15, 1, 1, 0.95, 1, 0.85, 0.75][d % 7]
        days.append(patients(cfg, 10000 + d, rates))
    counts = np.array(
        [
            np.histogram([p.arrival for p in day], bins=np.arange(11) * 60)[0]
            for day in days
        ]
    )
    return days, counts


def features(counts, d):
    return np.column_stack(
        [
            np.eye(10),
            np.tile(np.eye(7)[d % 7], (10, 1)),
            counts[d - 7] / 20,
            counts[d - 7 : d].mean(axis=0) / 20,
        ]
    )


def evaluate(cfg):
    days, y = calendar(cfg)
    x = np.vstack([features(y, d) for d in range(7, len(days))])
    rows = []
    for start in range(84, 112, 7):
        models = {
            "Poisson": PoissonRegressor(alpha=0.002, max_iter=500),
            "Forest": RandomForestRegressor(
                n_estimators=60, min_samples_leaf=6, random_state=44
            ),
        }
        for model in models.values():
            model.fit(x[: (start - 7) * 10], y[7:start].ravel())
        for d in range(start, start + 7):
            predictions = {
                "Last week": y[d - 7],
                "Seven-day mean": y[d - 7 : d].mean(axis=0),
            }
            predictions.update(
                {name: model.predict(features(y, d)) for name, model in models.items()}
            )
            for name, pred in predictions.items():
                roster = plan(cfg, pred)
                m = metrics(days[d], simulate(days[d], roster), roster)
                rows.append(
                    dict(
                        day=d,
                        model=name,
                        mae=np.abs(pred - y[d]).mean(),
                        mse=((pred - y[d]) ** 2).mean(),
                        wait=m["mean_wait"],
                        after_hours=m["after_hours_work"],
                    )
                )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    Path("results").mkdir(exist_ok=True)
    data = evaluate(config())
    data.to_csv("results/forecast_days.csv", index=False, float_format="%.6f")
    print(
        data.groupby("model")
        .mean()
        .drop(columns="day")
        .assign(rmse=lambda x: np.sqrt(x.mse))
    )
