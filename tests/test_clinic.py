import numpy as np
import pytest

from hospital_sim.experiment import run, summarise
from hospital_sim.forecast import features
from hospital_sim.model import (
    Patient,
    arrivals,
    config,
    expected_visits,
    fixed,
    metrics,
    patients,
    simulate,
)
from hospital_sim.staffing import scenarios
from hospital_sim.validation import mm1


def test_arrivals():
    rng = np.random.default_rng(11)
    counts = [len(list(arrivals([0, 15], rng))) for _ in range(2000)]
    assert abs(np.mean(counts) - 15) < 0.3
    assert list(arrivals([0] * 10, rng)) == []


def test_pathways():
    cfg = config()
    assert np.allclose(expected_visits(cfg), [1.25, 0.3125])
    outcomes = [p for d in range(60) for p in patients(cfg, d)]
    assert abs(np.mean([p.outcome == "admission" for p in outcomes]) - 0.15625) < 0.015


def test_conservation():
    cfg = config()
    day = patients(cfg, 12)
    assert day == patients(cfg, 12)
    roster = fixed(cfg)
    events = simulate(day, roster)
    assert len(events) == sum(len(p.visits) for p in day)
    for i, p in enumerate(day):
        trace = [e for e in events if e["patient"] == i]
        assert [e["stage"] for e in trace] == [s for s, _ in p.visits]
        assert all(e["end"] > e["start"] >= e["joined"] for e in trace)
        assert all(a["end"] == b["joined"] for a, b in zip(trace, trace[1:]))
    for role, n in cfg["staff"].items():
        times = [
            (e[k], delta)
            for e in events
            if e["role"] == role
            for k, delta in [("start", 1), ("end", -1)]
        ]
        assert max(np.cumsum([d for _, d in sorted(times)])) <= n
    m = metrics(day, events, roster)
    assert m["mean_wait"] == pytest.approx(sum(m[r + "_wait"] for r in roster))


def case(t, d, p=1):
    return Patient(t, p, (("consultation", d),), "discharge")


def test_priority_and_closing():
    roster = dict(fixed(config()), doctor=[1] * 10)
    events = simulate([case(591, 10), case(592, 3), case(595, 4, 0)], roster)
    assert [e["patient"] for e in events] == [0, 2, 1]
    assert events[-1]["end"] == 608


def test_shift_changes():
    roster = dict(fixed(config()), doctor=[2, 1] + [2] * 8)
    events = simulate([case(55, 30), case(56, 80), case(61, 3)], roster)
    assert events[1]["start"] == 120
    assert events[-1]["end"] == 136


def test_coverage():
    rosters = scenarios(config())
    for name in ["Move doctors", "Move both", "Peak rule"]:
        assert [sum(rosters[name][r]) for r in ("nurse", "doctor")] == [30, 50]
    with pytest.raises(ValueError):
        simulate([], dict(rosters["Fixed"], nurse=[0] * 10))


def test_mm1():
    assert abs(mm1() - 1) < 0.08


def test_forecast_timing():
    y = np.arange(300).reshape(30, 10)
    before = features(y, 21)
    y[21:] = 0
    assert np.array_equal(before, features(y, 21))


def test_pairing():
    df = run(config(), 3)
    assert (df.groupby(["factor", "seed"]).patients.nunique() == 1).all()
    assert (summarise(df).query("policy=='Fixed'").change == 0).all()
