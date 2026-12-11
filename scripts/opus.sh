#!/usr/bin/env bash
# Opus games (10 to 5 per matchup, both orders). Needs an authenticated `claude` CLI.
# Usage: scripts/opus.sh Calculator   (or Scripted, Dominator, LLM)
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONPATH=src
OPP=${1:?opponent}; OUT=${OUT:-outputs_dev/opus_rr}
for order in "LLM $OPP" "$OPP LLM"; do
  set -- $order
  uv run python src/full_game.py --team0 "$1" --team1 "$2" --n 5 --target 5 \
    --model opus --effort low --prompt v2 --session-mode game \
    --samples 4 --pressure 0.1 --objective reach --seed 1700 --out "$OUT"
done
