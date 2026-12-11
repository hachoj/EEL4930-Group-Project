"""Final report numbers and figures: round robin of Calculator (reachability objective), Scripted and Opus (low effort).

Reads outputs_dev/v12_reach (no LLM) and outputs_dev/v13_opus/<run> (LLM), writes outputs_dev/final/results.json
and figures in both paper (PDF) and slide (PNG) form. Usage: uv run python report_final.py
"""
import json, os, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, os.path.expanduser("~/Code/Always/presentation_style"))
from lab_mpl import COL, fig, save  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import full_game as f  # noqa: E402
import ultimate as u  # noqa: E402

OUT = Path("outputs_dev/final")
RUNS = {  # label: (games file, LLM memory mode or None)
    "Calculator vs Scripted": ("outputs_dev/v12_reach/Calculator_vs_Scripted_games.json", None),
    "Scripted vs Calculator": ("outputs_dev/v12_reach/Scripted_vs_Calculator_games.json", None),
    "Calculator vs Calculator": ("outputs_dev/v12_reach/Calculator_vs_Calculator_games.json", None),
    "Scripted vs Scripted": ("outputs_dev/v12_reach/Scripted_vs_Scripted_games.json", None),
    "Opus vs Calculator (per game)": ("outputs_dev/v13_opus/game_calc/LLM_vs_Calculator_games.json", "game"),
    "Opus vs Scripted (per game)": ("outputs_dev/v13_opus/game_scr/LLM_vs_Scripted_games.json", "game"),
    "Opus vs Opus (per game)": ("outputs_dev/v13_opus/game_opus/LLM_vs_LLM_games.json", "game"),
}
NAME = {"LLM": "Opus"}


def boot(values, n=2000, seed=0):
    values = np.asarray(values, float)
    if len(values) < 2: return [float("nan")] * 2
    idx = np.random.default_rng(seed).integers(0, len(values), (n, len(values)))
    return np.quantile(values[idx].mean(1), [0.025, 0.975]).tolist()


def per_team(games, t):
    """Points per possession for team index t, plus per-game values for a bootstrap over games."""
    per_game = []
    for g in games:
        ps = [p for p in g["possessions"] if p["team"] == t]
        if ps: per_game.append(sum(p["outcome"] == "score" for p in ps) / len(ps))
    poss = [p for g in games for p in g["possessions"] if p["team"] == t]
    ppp = sum(p["outcome"] == "score" for p in poss) / max(1, len(poss))
    tov = sum(p["outcome"] in ("drop", "interception") for p in poss) / max(1, len(poss))
    return dict(ppp=ppp, ppp_ci=boot(per_game), turnovers_per_possession=tov, possessions=len(poss))


def predictions(games, solver):
    """Solved scoring probability at each possession start vs what happened."""
    rows = []
    for g in games:
        by_turn = {h["turn"]: h for h in g["history"]}
        for p in g["possessions"]:
            h = by_turn.get(p["start_turn"])
            if h is None or h["side"] != 0: continue
            v = float(solver.V[0, 0, u.INDEX[u.key(h["o"], h["d"])]])
            rows.append((g["teams"][p["team"]], v, p["outcome"] == "score"))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    solver = f.load_solver("outputs_dev/v12_reach/solver.pkl")
    results, pred, pred_cc = {}, [], []
    for label, (path, mode) in RUNS.items():
        if not Path(path).exists(): continue
        games = json.loads(Path(path).read_text())
        teams = [NAME.get(t, t) for t in games[0]["teams"]]
        r = dict(games=len(games), memory=mode, teams=teams, target=games[0]["score"] and max(max(g["score"]) for g in games),
                 wins=[sum(g["score"][t] > g["score"][1 - t] for g in games) for t in (0, 1)],
                 points=[sum(g["score"][t] for g in games) for t in (0, 1)],
                 offense=[per_team(games, t) for t in (0, 1)],
                 completion=sum(g["completed"] for g in games) / max(1, sum(g["throws"] for g in games)))
        if mode:
            r["per_game_ppp"] = [per_team([g], 0)["ppp"] for g in games]
            r["llm_calls"] = sum(g.get("llm_calls", 0) for g in games)
        results[label] = r
        rows = predictions(games, solver); pred += rows
        if teams == ['Calculator', 'Calculator']: pred_cc = rows
    # Calibration of the solved value: bin possessions by predicted probability.
    # The solved value assumes both sides play the solved policies, so calibrate on Calculator self-play.
    pv = np.array([v for _, v, _ in pred_cc]); po = np.array([s for _, _, s in pred_cc], float)
    bins = np.r_[0, np.arange(0.65, 0.951, 0.05), 1]; cal = []  # 0.05-wide bins over the observed range
    for lo, hi in zip(bins[:-1], bins[1:]):
        m = (pv >= lo) & (pv < hi if hi < bins[-1] else pv <= hi)
        if m.sum() >= 20: cal.append(dict(lo=float(lo), hi=float(hi), n=int(m.sum()), predicted=float(pv[m].mean()), actual=float(po[m].mean())))
    results["_prediction"] = dict(possessions=len(pred_cc), mean_predicted=float(pv.mean()), mean_actual=float(po.mean()),
                                  correlation=float(np.corrcoef(pv, po)[0, 1]), bins=cal,
                                  by_offense={c: dict(n=int(sum(1 for t, _, _ in pred if t == c)),
                                                      predicted=float(np.mean([v for t, v, _ in pred if t == c])),
                                                      actual=float(np.mean([s for t, _, s in pred if t == c])))
                                              for c in sorted({t for t, _, _ in pred})})
    results["_solver"] = json.loads(Path("outputs_dev/v12_reach/solver.json").read_text())
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    figures(results)
    ufa()
    print(json.dumps({k: v for k, v in results.items() if not k.startswith("_")}, indent=1)[:4000])
    print(json.dumps(results["_prediction"], indent=1))


def matrix(results):
    """Offense ppp of row coach against column defense, pooling both sides of a matchup."""
    pool = {}
    for label, r in results.items():
        if label.startswith("_") or r["memory"] == "run": continue
        for t in (0, 1):
            off, de = r["teams"][t], r["teams"][1 - t]
            a = pool.setdefault((off, de), [0, 0])
            a[0] += r["offense"][t]["ppp"] * r["offense"][t]["possessions"]; a[1] += r["offense"][t]["possessions"]
    coaches = [c for c in ("Calculator", "Opus", "Scripted") if any(c in k for k in pool)]
    return coaches, {k: v[0] / v[1] for k, v in pool.items() if v[1]}


def figures(results):
    coaches, ppp = matrix(results)
    # 1 Offense x defense points per possession.
    for kind, (w, h) in (("paper", (3.4, 2.6)), ("slide", (7.6, 4.8))):
        fg, ax = fig(w, h)
        M = np.full((len(coaches), len(coaches)), np.nan)
        for i, o in enumerate(coaches):
            for j, d in enumerate(coaches):
                M[i, j] = ppp.get((o, d), np.nan)
        ax.imshow(M, cmap="Blues", vmin=0, vmax=1); ax.grid(False)
        for i in range(len(coaches)):
            for j in range(len(coaches)):
                if not np.isnan(M[i, j]): ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", color=COL["ink"] if M[i, j] < .6 else "white", fontsize=11 if kind == "paper" else 16)
        ax.set_xticks(range(len(coaches)), coaches); ax.set_yticks(range(len(coaches)), coaches)
        ax.set_xlabel("Defense"); ax.set_ylabel("Offense")
        ax.set_title("Points per possession" if kind == "slide" else "")
        fg.tight_layout(); save(fg, OUT / f"ppp_matrix_{kind}.{'pdf' if kind == 'paper' else 'png'}")
    # 2 Solved vs real scoring.
    cal = results["_prediction"]["bins"]
    for kind, (w, h) in (("paper", (3.4, 2.6)), ("slide", (6.0, 4.8))):
        fg, ax = fig(w, h)
        ax.plot([0, 1], [0, 1], color=COL["muted"], lw=1, ls="--")
        ax.scatter([b["predicted"] for b in cal], [b["actual"] for b in cal], s=[b["n"] / 2 for b in cal], color=COL["blue"], alpha=.35)
        ax.plot([b["predicted"] for b in cal], [b["actual"] for b in cal], "o-", color=COL["blue"])
        ax.set_xlim(0.3, 1.02); ax.set_ylim(0.3, 1.04); ax.grid(True, axis="both")
        ax.set_xlabel("Solved P(score) at possession start"); ax.set_ylabel("Actual scoring rate")
        ax.set_title("Solved vs real" if kind == "slide" else "")
        fg.tight_layout(); save(fg, OUT / f"calibration_{kind}.{'pdf' if kind == 'paper' else 'png'}")


def ufa():
    """UFA 2025 completion by distance vs the fitted catch curve: table rows and a paper figure."""
    import csv
    rows = [r for r in csv.DictReader(open("data/throws_2025.csv")) if float(r["distance"]) >= 1]
    d = np.array([float(r["distance"]) for r in rows]); c = np.array([int(r["completed"]) for r in rows])
    fit = lambda x: 1 / (1 + np.exp(-(4.15701518 - 0.06417449 * x)))
    edges = [1, 10, 20, 30, 40, 60, 120]; table = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (d >= lo) & (d < hi)
        table.append(dict(lo=lo, hi=hi, n=int(m.sum()), observed=float(c[m].mean()), model=float(fit(d[m]).mean())))
    fg, ax = fig(3.4, 2.4)
    mids = [(b["lo"] + b["hi"]) / 2 for b in table]
    ax.plot(np.linspace(1, 80, 200), fit(np.linspace(1, 80, 200)), color=COL["blue"], label="Logistic fit")
    ax.scatter([float(d[(d >= b["lo"]) & (d < b["hi"])].mean()) for b in table], [b["observed"] for b in table], color=COL["coral"], zorder=3, label="UFA 2025, binned")
    ax.set_xlim(0, 80); ax.set_ylim(0.4, 1); ax.set_xlabel("Throw distance (yd)"); ax.set_ylabel("Completion rate"); ax.legend(fontsize=8)
    fg.tight_layout(); save(fg, OUT / "ufa_curve_paper.pdf")
    (OUT / "ufa_table.json").write_text(json.dumps(dict(throws=int(len(d)), completion=float(c.mean()), bins=table), indent=1))
    return table


if __name__ == "__main__":
    main()
