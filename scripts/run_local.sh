#!/usr/bin/env bash
set -euo pipefail
uvicorn relix.collector.receiver_api:app --host 0.0.0.0 --port 9001 &
sleep 0.5
uvicorn relix.checker.health_checker:app --host 0.0.0.0 --port 9002 &
sleep 0.5
uvicorn relix.presenter.presenter_api:app --host 0.0.0.0 --port 9003 &
sleep 1
python relix/collector/sender_sidecar.py --service api --interval 1 &
wait
