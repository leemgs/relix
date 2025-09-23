from dataclasses import dataclass

@dataclass
class HealthStatus:
    connectivity_ok: bool
    system_ok: bool
    service_ok: bool

def basic_health(cpu, mem, io, latency):
    return HealthStatus(
        connectivity_ok=True,
        system_ok=(cpu < 0.95 and mem < 0.95),
        service_ok=(latency < 200)
    )
