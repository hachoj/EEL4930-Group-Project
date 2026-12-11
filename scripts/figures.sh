#!/usr/bin/env bash
# Results matrix and highlight clips from the saved games.
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONPATH=src
uv run python src/fig_ppp_matrix.py outputs_dev/opus_rr
uv run python src/make_clips.py
