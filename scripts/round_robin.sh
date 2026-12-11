#!/usr/bin/env bash
# Non-LLM round robin: Calculator, Dominator, Scripted, 20 games to 10 per order.
set -euo pipefail
cd "$(dirname "$0")/.."; export PYTHONPATH=src
OUT=${OUT:-outputs_dev/dom_rr}
for pair in Calculator:Scripted Dominator:Calculator Dominator:Scripted; do
  a=${pair%:*}; b=${pair#*:}
  for order in "$a $b" "$b $a"; do
    set -- $order
    uv run python src/full_game.py --team0 "$1" --team1 "$2" --n 20 --jobs 4 \
      --samples 4 --pressure 0.1 --objective reach --seed 1700 --out "$OUT"
  done
done
uv run python src/report_dominator.py "$OUT"
