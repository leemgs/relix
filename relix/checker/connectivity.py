import time, requests

def check_connectivity(url: str, timeout_s: float = 1.0) -> float:
    t0 = time.time()
    r = requests.get(url, timeout=timeout_s)
    r.raise_for_status()
    return (time.time() - t0) * 1000.0
