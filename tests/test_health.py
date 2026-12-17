"""Unit tests for the multi-level health model."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "health"))

import checks  # noqa: E402


def test_legacy_basic_health_unchanged():
    assert checks.basic_health(0.5, 0.5, 0.1, 50).system_ok
    assert not checks.basic_health(0.99, 0.5, 0.1, 50).system_ok
    assert not checks.basic_health(0.5, 0.5, 0.1, 250).service_ok


def test_levels_are_graded_by_band():
    reports = {r.level: r for r in checks.evaluate_levels(0.5, 0.5, 0.1, 50.0)}
    assert all(r.severity == 0 and r.healthy for r in reports.values())

    reports = {r.level: r for r in checks.evaluate_levels(0.85, 0.5, 0.1, 50.0)}
    assert reports["system"].severity == 1 and not reports["system"].healthy

    reports = {r.level: r for r in checks.evaluate_levels(0.5, 0.5, 0.1, 150.0)}
    assert reports["service"].severity == 1

    reports = {r.level: r for r in checks.evaluate_levels(0.99, 0.5, 0.1, 50.0)}
    assert reports["system"].severity == 2

    reports = {r.level: r for r in checks.evaluate_levels(0.5, 0.5, 0.1, 50.0, connectivity_ok=False)}
    assert reports["connectivity"].severity == 2


def test_io_is_recorded_but_not_graded():
    """The band model deliberately ignores I/O pressure -- the paper reports that
    this is why static bands miss `io_stress` entirely."""
    reports = {r.level: r for r in checks.evaluate_levels(0.1, 0.1, 0.95, 20.0)}
    assert reports["system"].healthy
    assert reports["system"].evidence["io"] == 0.95


def test_thresholds_are_configurable():
    reports = {r.level: r for r in checks.evaluate_levels(
        0.5, 0.5, 0.1, 50.0, thresholds={"latency_ms": 10.0})}
    assert reports["service"].severity >= 1


def test_unhealthy_services_returns_only_breaches():
    metrics = [
        {"service": "a", "cpu": 0.2, "mem": 0.2, "io": 0.0, "latency_ms": 12.0},
        {"service": "b", "cpu": 0.2, "mem": 0.2, "io": 0.0, "latency_ms": 900.0},
    ]
    out = checks.unhealthy_services(metrics)
    assert list(out) == ["b"]
