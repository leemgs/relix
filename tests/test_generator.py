"""Unit tests for the synthetic telemetry generator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "collector"))

import synthetic_stream  # noqa: E402


def test_plan_is_deterministic_for_a_seed():
    a = synthetic_stream.make_plan(4000, seed=7)
    b = synthetic_stream.make_plan(4000, seed=7)
    c = synthetic_stream.make_plan(4000, seed=8)
    assert a == b
    assert a != c


def test_plan_windows_do_not_overlap():
    plan = synthetic_stream.make_plan(6000, seed=3)
    assert plan, "a long series must contain faults"
    for prev, nxt in zip(plan, plan[1:]):
        assert prev["cool_end"] < nxt["ramp_start"]
    for f in plan:
        assert f["ramp_start"] < f["start"] < f["end"] < f["cool_end"]


def test_labels_only_inside_the_incident_window():
    plan = synthetic_stream.make_plan(3000, seed=11)
    rows = list(synthetic_stream.generate(3000, seed=11, plan=plan))
    labelled = {r["step"] for r in rows if r["label"] == 1}
    expected = set()
    for f in plan:
        expected.update(range(f["start"], f["end"]))
    assert labelled == expected
    assert all(r["fault"] for r in rows if r["label"] == 1)


def test_indicators_stay_physical_and_ramp_is_monotone():
    plan = synthetic_stream.make_plan(3000, seed=5)
    rows = list(synthetic_stream.generate(3000, seed=5, plan=plan))
    for r in rows:
        assert 0.0 <= r["cpu"] <= 1.0
        assert 0.0 <= r["mem"] <= 1.0
        assert 0.0 <= r["io"] <= 1.0
        assert r["latency"] >= 0.0
    fault = plan[0]
    weights = [synthetic_stream._intensity(t, fault)
               for t in range(fault["ramp_start"], fault["start"])]
    assert weights[0] < weights[-1]
    assert all(b >= a - 1e-12 for a, b in zip(weights, weights[1:]))


def test_same_seed_reproduces_the_same_samples():
    a = list(synthetic_stream.generate(200, seed=42))
    b = list(synthetic_stream.generate(200, seed=42))
    numeric = [{k: v for k, v in row.items() if k != "timestamp"} for row in a]
    numeric_b = [{k: v for k, v in row.items() if k != "timestamp"} for row in b]
    assert numeric == numeric_b


def test_fixed_t0_makes_csv_byte_identical(tmp_path):
    p1 = tmp_path / "a.csv"
    p2 = tmp_path / "b.csv"
    synthetic_stream.write_csv(str(p1), 120, seed=4, t0=1766000000.0)
    synthetic_stream.write_csv(str(p2), 120, seed=4, t0=1766000000.0)
    assert p1.read_bytes() == p2.read_bytes()


def test_demo_defaults_are_still_supported():
    """The original positional call used by `make demo` must keep working."""
    rows = list(synthetic_stream.generate(30, seed=0))
    assert len(rows) == 30
    assert set(rows[0]) >= {"timestamp", "cpu", "mem", "io", "latency", "label"}
