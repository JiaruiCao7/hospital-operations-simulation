"""Check a stationary special case independently of the finite clinic day."""

import numpy as np

from .model import Patient, simulate


def mm1(seed=42, n=40000):
    rng = np.random.default_rng(seed)
    # Rates are 0.5 arrivals and 1 completion per minute.
    times = rng.exponential(2, n).cumsum()
    day = [
        Patient(t, 1, (("consultation", rng.exponential()),), "discharge")
        for t in times
    ]
    events = simulate(day, {r: [1] * 10 for r in ("registration", "doctor", "nurse")})
    return np.mean([e["start"] - e["joined"] for e in events[n // 10 :]])


if __name__ == "__main__":
    print(f"M/M/1 mean queue wait in minutes: {mm1():.4f} (theory 1.0000)")
