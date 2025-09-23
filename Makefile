SHELL := /bin/bash
PY := .venv/bin/python

.PHONY: setup demo cluster deploy faults eval clean

setup:
	python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

demo:
	$(PY) src/collector/synthetic_stream.py --duration 60 --out data/traces/demo_metrics.csv
	$(PY) src/predictor/train_lstm.py --data data/traces/demo_metrics.csv --model-path data/model.pt
	$(PY) src/predictor/infer_lstm.py --data data/traces/demo_metrics.csv --model-path data/model.pt --out data/traces/predictions.csv
	$(PY) src/presenter/dashboard.py & \
	sleep 2 && echo "Dashboard running at http://127.0.0.1:8000"

cluster:
	@echo "Setting up kind (local k8s) cluster..."
	@bash docker/kind_up.sh

deploy:
	@echo "Applying K8s manifests (agents, services, RBAC)..."
	kubectl apply -f docker/k8s/

faults:
	bash scripts/faults/oom.sh --containerized
	bash scripts/faults/db_latency.sh --containerized
	bash scripts/faults/net_partition.sh --containerized
	bash scripts/faults/mesh_crash.sh --containerized

eval:
	$(PY) notebooks/analysis_entrypoint.py

clean:
	rm -rf data/traces/*.csv data/model.pt __pycache__ .pytest_cache
