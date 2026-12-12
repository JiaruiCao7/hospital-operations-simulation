"""Allocate two-hour blocks. Individual shifts are outside this model."""

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from .model import expected_visits, fixed


def allocate(work, n):
    # Minimise absolute deviations from proportional cover at fixed hours.
    work = np.asarray(work).reshape(5, 2).sum(axis=1)
    if not work.sum():
        return [n] * 10
    target = 5 * n * work / work.sum()
    identity = np.eye(5)
    matrix = np.block([[identity, -identity], [-identity, -identity]])
    constraints = [
        LinearConstraint(matrix, -np.inf, np.r_[target, -target]),
        LinearConstraint(np.r_[np.ones(5), np.zeros(5)], 5 * n, 5 * n),
    ]
    result = milp(
        np.r_[np.zeros(5), np.ones(5)],
        integrality=[1] * 5 + [0] * 5,
        bounds=Bounds([max(1, n - 2)] * 5 + [0] * 5, [n + 2] * 5 + [np.inf] * 5),
        constraints=constraints,
    )
    if not result.success:
        raise ValueError(result.message)
    return np.repeat(np.rint(result.x[:5]).astype(int), 2).tolist()


def plan(cfg, rates):
    roster = fixed(cfg)
    doctor, assessment = expected_visits(cfg)
    m = cfg["minutes"]
    # Spread downstream demand across adjacent hours to approximate delays.
    for role, minutes, lag in [
        ("doctor", doctor * m["consultation"], 0.5),
        ("nurse", m["triage"] + assessment * m["assessment"], 0.2),
    ]:
        work = np.convolve(rates, [1 - lag, lag]) * minutes
        work[-2] += work[-1]
        roster[role] = allocate(work[:-1], cfg["staff"][role])
    return roster


def scenarios(cfg):
    base = fixed(cfg)
    opt = plan(cfg, cfg["rates"])
    return {
        "Fixed": base,
        "Extra doctor": dict(base, doctor=[n + 1 for n in base["doctor"]]),
        "Extra nurse": dict(base, nurse=[n + 1 for n in base["nurse"]]),
        "Extra both": dict(
            base,
            doctor=[n + 1 for n in base["doctor"]],
            nurse=[n + 1 for n in base["nurse"]],
        ),
        "Move doctors": dict(base, doctor=opt["doctor"]),
        "Move both": opt,
        "Peak rule": dict(base, doctor=[5, 5, 6, 6, 4, 4, 5, 5, 5, 5]),
    }
