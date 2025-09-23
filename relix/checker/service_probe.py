import time, requests

def probe_db(api_url: str, timeout_s: float = 1.0) -> float:
    t0 = time.time()
    r = requests.get(f"{api_url}/db/ping", timeout=timeout_s)
    r.raise_for_status()
    return (time.time() - t0) * 1000.0
