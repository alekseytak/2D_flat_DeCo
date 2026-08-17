#!/usr/bin/env bash
set -euo pipefail

# Pake 3.x uses config-driven output naming and no longer supports --output.
mkdir -p dist
pake http://localhost:8000 \
  --config pake-app.json \
  --name "KEM-Chat" \
  --targets mac \
  --iterative-build \
  --no-bundle
