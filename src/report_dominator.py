"""Dominator round robin table, in the format of Table II of paper/report.tex.

Reads <dir>/<A>_vs_<B>_games.json from full_game.py runs (pressure 0.1, reach objective,
games to 10). Games won pool both orders of a pairing (20 + 20); PPP is per offense with a
95% percentile bootstrap over games, as in report_final.py. Usage:
  .venv/bin/python report_dominator.py outputs_dev/dom_rr
"""
import json, sys
from pathlib import Path
import numpy as np

def boot(values, n=2000, seed=0):
    values = np.asarray(values, float)
    if len(values) < 2: return [float("nan")] * 2
    idx = np.random.default_rng(seed).integers(0, len(values), (n, len(values)))
    return np.quantile(values[idx].mean(1), [0.025, 0.975]).tolist()

def offense(games, name):
    """PPP and turnovers per possession for coach `name` on offense; per-game PPP for the bootstrap."""
    per_game, poss = [], []
    for g in games:
        for t in (0, 1):
            if g["teams"][t] != name: continue
            ps = [p for p in g["possessions"] if p["team"] == t]
            if ps: per_game.append(sum(p["outcome"] == "score" for p in ps) / len(ps))
            poss += ps
    return (sum(p["outcome"] == "score" for p in poss) / len(poss), boot(per_game),
            sum(p["outcome"] in ("drop", "interception") for p in poss) / len(poss), len(poss))

def main(root):
    root = Path(root); load = lambda a, b: json.loads((root / f"{a}_vs_{b}_games.json").read_text())
    rows = []
    for a, b in [("Dominator", "Calculator"), ("Dominator", "Scripted"), ("Calculator", "Scripted")]:
        if not (root / f"{a}_vs_{b}_games.json").exists(): continue
        games = load(a, b) + load(b, a)
        wins = {n: sum(g["score"][g["teams"].index(n)] > g["score"][1 - g["teams"].index(n)] for g in games) for n in (a, b)}
        for off, de in ((a, b), (b, a)): rows.append((off, de, f"{wins[off]}/{len(games)}", *offense(games, off)))
    games = load("Dominator", "Dominator")
    # Self-play: pool both teams' possessions, as Table II does for Calculator vs Calculator.
    per_game = [sum(p["outcome"] == "score" for p in g["possessions"] if p["team"] == t) / max(1, sum(p["team"] == t for p in g["possessions"])) for g in games for t in (0, 1)]
    poss = [p for g in games for p in g["possessions"]]
    rows.append(("Dominator", "Dominator", "--", sum(p["outcome"] == "score" for p in poss) / len(poss), boot(per_game),
                 sum(p["outcome"] != "score" for p in poss) / len(poss), len(poss)))
    print(f"{'Offense vs. defense':28} {'Games won':>9}  {'PPP':20} {'Turnovers/poss.':>15} {'Possessions':>11}")
    for off, de, won, ppp, ci, tov, n in rows:
        print(f"{off + ' vs. ' + de:28} {won:>9}  {ppp:.2f} [{ci[0]:.2f}, {ci[1]:.2f}]     {tov:>15.2f} {n:>11}")
    print("\nLaTeX rows:")
    for off, de, won, ppp, ci, tov, n in rows:
        print(f"{off} vs.\\ {de} & {won} & {ppp:.2f} [{ci[0]:.2f}, {ci[1]:.2f}] & {tov:.2f} \\\\")

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "outputs_dev/dom_rr")
