#!/usr/bin/env bash
# Defensive-pressure sweep (calibration against UFA scoring and turnover rates).
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONPATH=src
uv run python src/calibrate.py --pressures 0.1 0.2 0.35 0.5 --n 20 --out outputs_dev/calibration
