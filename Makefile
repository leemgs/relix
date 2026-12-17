SHELL := /bin/bash
PY := .venv/bin/python
TT := $(HOME)/.TinyTeX/bin/x86_64-linux
export PATH := $(TT):$(PATH)

.DEFAULT_GOAL := help
.PHONY: help setup demo cluster deploy faults eval test layout \
        experiments experiments-detection experiments-localization experiments-ablation \
        experiments-sensitivity experiments-overhead figures paper references clean

help:                     ## show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-26s\033[0m %s\n", $$1, $$2}'

setup:                    ## create .venv and install requirements
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

demo:                     ## quick start: synthetic metrics -> train -> infer -> dashboard
	$(PY) src/collector/synthetic_stream.py --duration 600 --seed 0 --out data/traces/demo_metrics.csv
	$(PY) src/predictor/train_lstm.py --data data/traces/demo_metrics.csv --val-data data/traces/demo_metrics.csv \
	    --horizon 30 --model-path data/model.pt
	$(PY) src/predictor/infer_lstm.py --data data/traces/demo_metrics.csv --model-path data/model.pt \
	    --out data/traces/predictions.csv
	@echo "run '$(PY) src/presenter/dashboard.py' and open http://127.0.0.1:8000"

cluster:                  ## create a local kind cluster (optional)
	@bash docker/kind_up.sh

deploy:                   ## apply the Kubernetes deployment sketch
	kubectl apply -f docker/k8s/

faults:                   ## run the guarded fault-injection scripts
	bash scripts/faults/oom.sh --containerized
	bash scripts/faults/db_latency.sh --containerized
	bash scripts/faults/net_partition.sh --containerized
	bash scripts/faults/mesh_crash.sh --containerized

eval:                     ## analyse existing predictions (requires `make demo`)
	$(PY) notebooks/analysis_entrypoint.py

test:                     ## unit tests
	$(PY) -m pytest tests -q

experiments: experiments-detection experiments-localization experiments-ablation \
             experiments-sensitivity experiments-overhead figures  ## every result table and figure

experiments-detection:    ## Table 3/4: detector comparison on held-out series
	$(PY) scripts/experiments/run_detection.py

experiments-localization: ## Table 5: dependency-aware localisation
	$(PY) scripts/experiments/run_localization.py

experiments-ablation:     ## Tables 6-8: horizon / window / normalisation / learned baseline
	$(PY) scripts/experiments/run_ablation.py --parts horizon window norm logreg threshold

experiments-sensitivity:  ## Table 9 + Figures 5: observation-noise sweep, error analysis
	$(PY) scripts/experiments/run_sensitivity.py

experiments-overhead:     ## Table 10: runtime cost
	$(PY) scripts/experiments/measure_overhead.py

figures:                  ## rebuild every figure from results/ (no hand drawing)
	$(PY) scripts/experiments/make_figures.py

layout:                   ## verify PDF margins and overfull boxes (PyMuPDF)
	$(PY) paper/tools/check_layout.py

paper:                    ## build paper/main.pdf
	cd paper && pdflatex -interaction=nonstopmode main.tex > build1.log; \
	  bibtex main > bib.log || true; \
	  pdflatex -interaction=nonstopmode main.tex > build2.log; \
	  pdflatex -interaction=nonstopmode main.tex > build3.log; \
	  grep -c "Overfull" build3.log || true; tail -5 build3.log

references:               ## verify every reference against Crossref, then rewrite the .bib
	$(PY) paper/tools/verify_refs.py --fix && git diff --stat paper/reference-data.bib

clean:
	rm -rf data/traces/*.csv data/model.pt data/model.json __pycache__ .pytest_cache
