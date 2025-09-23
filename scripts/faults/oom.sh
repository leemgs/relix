#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" != "--containerized" ]]; then
  echo "[Guard] Running OOM generator in a container (safe mode). Pass --containerized explicitly if you know what you're doing."
fi
docker run --rm -m 128m --name oom-demo python:3.11 bash -lc "python - <<'PY'
a = []
try:
  while True:
    a.append('x'*1024*1024)  # allocate 1MB chunks
except MemoryError:
  pass
print('Simulated OOM in container.')
PY"
