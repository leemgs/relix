"""Multi-level health checks (connectivity / system / service).

The original scaffold returned a single boolean triple with hard-coded
thresholds.  The version below keeps that entry point (``basic_health``) so
existing callers and tests keep working, and adds an explicit three-level
evaluation with configurable thresholds and a severity grading that the
localisation stage consumes.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional

# Operating thresholds used by the multi-level evaluation.  They are exposed as
# a dict so that experiments can sweep them without patching the module.
DEFAULT_THRESHOLDS: Dict[str, float] = {
    "cpu": 0.80,        # sustained CPU utilisation
    "mem": 0.80,        # memory utilisation
    "latency_ms": 100.0,  # service probe p95 (ms)
}


@dataclass
class HealthStatus:
    """Legacy three-flag view, kept for backward compatibility."""

    connectivity_ok: bool
    system_ok: bool
    service_ok: bool


@dataclass
class LevelReport:
    """Outcome of one level of the health model."""

    level: str
    healthy: bool
    severity: int                      # 0 healthy, 1 warning, 2 critical
    evidence: Dict[str, float] = field(default_factory=dict)


def _grade(value: float, warn: float, critical: float) -> int:
    if value >= critical:
        return 2
    if value >= warn:
        return 1
    return 0


def basic_health(cpu, mem, io, latency):
    """Legacy check with the thresholds of the original scaffold."""
    return HealthStatus(
        connectivity_ok=True,
        system_ok=(cpu < 0.95 and mem < 0.95),
        service_ok=(latency < 200),
    )


def evaluate_levels(cpu, mem, io, latency, connectivity_ok: bool = True,
                    thresholds: Optional[Dict[str, float]] = None):
    """Evaluate the three levels of the ReLiX health model.

    Level 1 (connectivity) is a reachability verdict produced by the collector
    path; levels 2 and 3 are indicator band checks.  The critical band starts
    1.15x above the configured warning threshold for utilisation indicators and
    at twice the latency threshold, so that a single noisy sample does not
    escalate an alert while a genuine saturation still does.
    """
    th = dict(DEFAULT_THRESHOLDS)
    if thresholds:
        th.update(thresholds)

    system_sev = max(
        _grade(cpu, th["cpu"], min(1.0, th["cpu"] * 1.15)),
        _grade(mem, th["mem"], min(1.0, th["mem"] * 1.15)),
    )
    service_sev = _grade(latency, th["latency_ms"], th["latency_ms"] * 2.0)

    return [
        LevelReport("connectivity", bool(connectivity_ok), 0 if connectivity_ok else 2,
                    {"reachable": float(bool(connectivity_ok))}),
        LevelReport("system", system_sev == 0, system_sev,
                    {"cpu": float(cpu), "mem": float(mem), "io": float(io)}),
        LevelReport("service", service_sev == 0, service_sev,
                    {"latency_ms": float(latency)}),
    ]


def unhealthy_services(metrics, thresholds: Optional[Dict[str, float]] = None):
    """Return ``{service: severity}`` for metrics that breach a level check.

    ``metrics`` is an iterable of dicts with ``service``, ``cpu``, ``mem``,
    ``io`` and ``latency_ms`` keys, i.e. the payload the sidecar collector
    pushes to the receiver.
    """
    out = {}
    for m in metrics:
        reports = evaluate_levels(m.get("cpu", 0.0), m.get("mem", 0.0),
                                  m.get("io", 0.0), m.get("latency_ms", 0.0), thresholds=thresholds)
        sev = max(r.severity for r in reports)
        if sev > 0:
            out[m["service"]] = sev
    return out
