.PHONY: setup run compose k8s-up k8s-down test clean

setup:
	python3 -m venv .venv && . .venv/bin/activate && pip install -U pip && pip install -r requirements.txt

run:
	UVICORN_LOG_LEVEL=warning uvicorn relix.collector.receiver_api:app --reload --host 0.0.0.0 --port 9001 & \	UVICORN_LOG_LEVEL=warning uvicorn relix.checker.health_checker:app --reload --host 0.0.0.0 --port 9002 & \	UVICORN_LOG_LEVEL=warning uvicorn relix.presenter.presenter_api:app --reload --host 0.0.0.0 --port 9003

compose:
	docker compose up --build

k8s-up:
	kubectl apply -f k8s/

k8s-down:
	kubectl delete -f k8s/ || true

test:
	python scripts/measure_latency.py

clean:
	rm -rf __pycache__ .pytest_cache dist build .venv
