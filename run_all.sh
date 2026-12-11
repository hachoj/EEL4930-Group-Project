#!/usr/bin/env bash
# Rerun everything that needs no LLM: tests, round robin, pressure sweep, figures and clips.
# Opus games: scripts/opus.sh <Calculator|Scripted|Dominator|LLM> (needs an authenticated `claude` CLI).
set -euo pipefail
cd "$(dirname "$0")"; export PYTHONPATH=src
uv sync
uv run python -m unittest discover -s tests -t .
scripts/round_robin.sh
scripts/ablations.sh
scripts/figures.sh
