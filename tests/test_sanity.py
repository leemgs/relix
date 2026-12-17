"""Sanity tests: every module imports and the deployment sketch is valid YAML."""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(ROOT / "src" / "collector"))
sys.path.insert(0, str(ROOT / "src" / "predictor"))
sys.path.insert(0, str(ROOT / "src" / "health"))


def test_imports():
    import src.collector.proc_reader
    import src.collector.synthetic_stream
    import src.predictor.model
    import src.presenter.dashboard
    import src.health.checks
    import src.health.localize
    import src.orchestration.hooks


def test_manifest_parses_and_declares_the_namespace():
    doc = list(yaml.safe_load_all((ROOT / "docker" / "k8s" / "agents.yaml").read_text()))
    kinds = [d.get("kind") for d in doc if d]
    assert "Namespace" in kinds
    assert all("apiVersion" in d and "metadata" in d for d in doc if d)


def test_proc_reader_exposes_the_expected_interface():
    from proc_reader import read_proc_meminfo, sample_proc
    info = read_proc_meminfo()
    assert isinstance(info, dict)
    assert any(k.startswith("Mem") for k in info)
    gen = sample_proc(interval=0.0, duration=0)
    assert hasattr(gen, "__next__")
