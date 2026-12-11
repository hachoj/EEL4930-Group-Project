#!/usr/bin/env bash
# Results matrix and highlight clips from the saved games.
set -euo pipefail
uv run python fig_ppp_matrix.py outputs_dev/opus_rr
uv run python make_clips.py
