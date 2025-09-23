# Measure detection latency by timestamping injection and first alert
import time, requests, json

presenter = "http://localhost:9003"
receiver = "http://localhost:9001"

# clear baseline by reading alerts
_ = requests.get(f"{presenter}/alerts").json()

t_inject = time.time()
# inject one high-latency metric
requests.post(f"{receiver}/ingest", json={
    "service":"api","node":"local","ts":t_inject,"cpu":5.0,"mem_mb":128.0,"latency_ms":400.0,"ok":False,"extra":{"bench":"latency"}
}, timeout=2)

# poll presenter for first alert with bench tag
t0 = time.time()
detected = None
while time.time() - t0 < 15:
    arr = requests.get(f"{presenter}/alerts").json()
    for a in arr[::-1]:
        if "bench" in str(a.get("details","")):
            detected = a.get("ts", None)
            break
    if detected: break
    time.sleep(0.5)

if detected:
    print(json.dumps({"inject_ts": t_inject, "detected_ts": detected, "detection_latency_s": detected - t_inject}, indent=2))
else:
    print(json.dumps({"error":"no_alert_observed_within_timeout"}))
