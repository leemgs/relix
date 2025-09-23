#!/usr/bin/env bash
set -euo pipefail
echo "Simulating DB latency by running a local service that injects 100–200ms delays."
python - <<'PY'
import time, random
for _ in range(50):
    time.sleep(random.uniform(0.1,0.2))
print("DB latency simulation done.")
PY
