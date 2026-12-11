"""Fig. 2 of the report: points per possession, offense rows x defense columns, pooled over both orders.

Reads the no-LLM round robin in outputs_dev/dom_rr (pressure 0.1, reach objective, games to 10) and
Guy's Opus game files (games to 5). No LLM calls. Pairings never played are left blank.
The Dominator defends with Scripted's man defense, so its column is that defense.
Usage: .venv/bin/python fig_ppp_matrix.py [opus_dir]
"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RR = Path("outputs_dev/dom_rr")
OUT = Path("outputs_dev/figures/ppp_matrix.pdf")
COACHES = ["Calculator", "Dominator", "Opus", "Scripted"]
INK, MUTED = "#2b3646", "#3d4a5c"

def games(opus_dir):
    for f in sorted(RR.glob("*_vs_*_games.json")): yield from json.loads(f.read_text())
    for f in sorted(Path(opus_dir).glob("LLM_vs_*_games.json")): yield from json.loads(f.read_text())

def matrix(opus_dir):
    """Score and possession counts for each (offense, defense), pooling every game and both teams."""
    pool = {}
    for g in games(opus_dir):
        teams = ["Opus" if t == "LLM" else t for t in g["teams"]]
        for p in g["possessions"]:
            a = pool.setdefault((teams[p["team"]], teams[1 - p["team"]]), [0, 0])
            a[0] += p["outcome"] == "score"; a[1] += 1
    M = np.full((len(COACHES), len(COACHES)), np.nan)
    for (o, d), (s, n) in pool.items(): M[COACHES.index(o), COACHES.index(d)] = s / n
    return M

def main(opus_dir):
    M = matrix(opus_dir)
    plt.rcParams.update({"font.family": "Helvetica Neue", "font.size": 10, "text.color": INK,
                         "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "pdf.fonttype": 42})
    fg, ax = plt.subplots(figsize=(3.4, 2.8))
    ax.imshow(M, cmap="Blues", vmin=0, vmax=1)
    for i in range(len(COACHES)):
        for j in range(len(COACHES)):
            if not np.isnan(M[i, j]):
                ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=10, color=INK if M[i, j] < .6 else "white")
    ax.set_xticks(range(len(COACHES)), COACHES, fontsize=8.5, rotation=30, ha="right", rotation_mode="anchor"); ax.set_yticks(range(len(COACHES)), COACHES, fontsize=8.5)
    ax.tick_params(length=0); ax.set_xlabel("Defense"); ax.set_ylabel("Offense")
    for s in ax.spines.values(): s.set_visible(False)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fg.tight_layout(); fg.savefig(OUT); fg.savefig(OUT.with_suffix(".png"), dpi=200)
    print("\n".join(f"{o:10} " + " ".join("  -- " if np.isnan(v) else f"{v:.3f}" for v in row) for o, row in zip(COACHES, M)))

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "outputs_dev/opus_rr")
