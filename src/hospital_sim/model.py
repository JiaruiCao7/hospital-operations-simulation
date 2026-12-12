"""All simulation times are minutes from opening. Inputs describe one day."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import simpy
import yaml

STATES = ("consultation", "assessment", "admission", "discharge")
POOL = dict(
    registration="registration",
    triage="nurse",
    assessment="nurse",
    consultation="doctor",
)


def config(path="configs/clinic.yaml"):
    cfg = yaml.safe_load(Path(path).read_text())
    p = np.array(cfg["routes"])
    if (
        p.shape != (2, 4)
        or np.any(p < 0)
        or not np.allclose(p.sum(axis=1), 1)
        or max(abs(np.linalg.eigvals(p[:, :2]))) >= 1
    ):
        raise ValueError("Routes must be stochastic and eventually leave the clinic")
    if (
        len(cfg["rates"]) != 10
        or min(cfg["rates"]) < 0
        or min(cfg["minutes"].values()) <= 0
        or not 0 <= cfg["priority_fraction"] <= 1
    ):
        raise ValueError("Invalid clinic parameters")
    return cfg


def expected_visits(cfg):
    q = np.array(cfg["routes"])[:, :2]
    return np.linalg.inv(np.eye(2) - q)[0]


@dataclass(frozen=True)
class Patient:
    arrival: float
    priority: int
    visits: tuple
    outcome: str


def arrivals(rates, rng):
    """Independent constant-rate Poisson processes within each clock hour."""
    for hour, rate in enumerate(rates):
        if rate < 0:
            raise ValueError("Negative rate")
        if rate == 0:
            continue
        t = 0
        while True:
            t += -np.log1p(-rng.random()) * 60 / rate
            if t >= 60:
                break
            yield hour * 60 + t


def patients(cfg, seed, rates=None):
    # Draw every pathway before testing any roster, including repeat visits.
    clock, care = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(2))
    result = []
    for t in arrivals(cfg["rates"] if rates is None else rates, clock):
        stages = ["registration", "triage"]
        state = 0
        while state < 2:
            stages.append(STATES[state])
            state = care.choice(4, p=cfg["routes"][state])
        visits = tuple((s, care.gamma(4, cfg["minutes"][s] / 4)) for s in stages)
        result.append(
            Patient(
                t, int(care.random() >= cfg["priority_fraction"]), visits, STATES[state]
            )
        )
    return result


def fixed(cfg):
    return {role: [n] * 10 for role, n in cfg["staff"].items()}


def simulate(day, roster):
    """Use high-priority capacity reservations to taper cover without interrupting care."""
    env = simpy.Environment()
    resources = {}
    events = []

    def cover(pool, counts):
        held = []
        for h, n in enumerate(counts):
            target = pool.capacity - n
            while len(held) > target:
                req = held.pop()
                if req.triggered:
                    pool.release(req)
                else:
                    req.cancel()
            while len(held) < target:
                held.append(pool.request(priority=-1))
            if h < 9:
                yield env.timeout(60)

    for role in set(POOL.values()):
        counts = roster[role]
        if len(counts) != 10 or any(n < 1 or int(n) != n for n in counts):
            raise ValueError("Each pool needs ten positive integer counts")
        pool = resources[role] = simpy.PriorityResource(env, capacity=max(counts))
        env.process(cover(pool, counts))

    def attend(i, p):
        yield env.timeout(p.arrival)
        for j, (stage, duration) in enumerate(p.visits):
            role = POOL[stage]
            joined = env.now
            with resources[role].request(
                priority=p.priority if stage == "consultation" else 1
            ) as req:
                yield req
                start = env.now
                yield env.timeout(duration)
                events.append(
                    dict(
                        patient=i,
                        visit=j,
                        stage=stage,
                        role=role,
                        joined=joined,
                        start=start,
                        end=env.now,
                        priority=p.priority,
                        outcome=p.outcome,
                    )
                )

    for i, p in enumerate(day):
        env.process(attend(i, p))
    env.run()
    return events


def metrics(day, events, roster):
    waits = np.zeros(len(day))
    by_role = dict.fromkeys(roster, 0.0)
    busy = dict.fromkeys(roster, 0.0)
    overtime = 0.0
    for e in events:
        wait = e["start"] - e["joined"]
        waits[e["patient"]] += wait
        by_role[e["role"]] += wait
        regular = max(0, min(600, e["end"]) - e["start"])
        busy[e["role"]] += regular
        overtime += e["end"] - e["start"] - regular
    n = len(day)
    return dict(
        patients=n,
        mean_wait=waits.mean() if n else np.nan,
        median_wait=np.median(waits) if n else np.nan,
        p90=np.quantile(waits, 0.9) if n else np.nan,
        minutes_after_close=max(0, max((e["end"] for e in events), default=0) - 600),
        after_hours_work=overtime,
        staff_hours=sum(map(sum, roster.values())),
        **{r + "_wait": v / n if n else np.nan for r, v in by_role.items()},
        **{r + "_load": busy[r] / (60 * sum(roster[r])) for r in roster},
    )
