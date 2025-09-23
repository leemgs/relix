#!/usr/bin/env bash
set -euo pipefail
if ! command -v kind >/dev/null 2>&1; then
  echo "kind is required. Install from https://kind.sigs.k8s.io/"
  exit 1
fi
kind create cluster --name relix-demo --wait 60s || true
kubectl cluster-info
