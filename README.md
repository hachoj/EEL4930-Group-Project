# Solved, scripted, playbook or LLM? Coaching 3v3 ultimate

**Does a formally solved abstraction of the game beat a large language model that reads the full field?**

EEL4930 final project. We put four coaches into one turn-based 3v3 ultimate frisbee simulator, fitted to real professional throws, and played them against each other in a round robin.

![Python 3.12](https://img.shields.io/badge/python-3.12-3776ab) ![uv](https://img.shields.io/badge/deps-uv-5c4ee5)

![Dominator vs Calculator, two points from game 18](media/Dominator_Calculator_highlights.gif)

*Dominator (blue) vs Calculator (red), recorded game 18: an interception that the Dominator turns into a score, then a five-throw Calculator drive that finishes with a 43-yard shot. Blue A/B/C is the offense and red D1–D3 the defense. [MP4](media/Dominator_Calculator_highlights.mp4)*

## Results

**Short answer.** The solved coach beats the scripted baseline in 37 of 40 games. Opus, which sees only a sketch of the field, plays it level: 5–5 over 10 games. A hand-written playbook (the Dominator) is the strongest offense and beats the solved coach in 25 of 40 games and Opus 7–3.

Points per possession (PPP) on offense, pooled over both orders of each pairing. Rows are the offense and columns the defense. The Dominator defends with Scripted's man defense, so its column measures that defense.

| Offense ↓ / Defense → | Calculator | Opus | Scripted | Dominator |
|---|---|---|---|---|
| **Calculator** | 0.62 | 0.55 | 0.66 | 0.63 |
| **Dominator** | **0.70** | 0.60 | **0.72** | 0.66 |
| **Opus** | 0.51 | 0.49 | 0.58 | 0.42 |
| **Scripted** | 0.44 | 0.39 | 0.41 | 0.37 |

<img src="media/ppp_matrix.png" alt="Points per possession, offense by defense, all four coaches" width="520">

Games won, games to 10 (Opus: games to 5):

| Pairing | Games | Result |
|---|---|---|
| Calculator vs Scripted | 40 | 37–3 |
| Dominator vs Calculator | 40 | 25–15 |
| Dominator vs Scripted | 40 | 39–1 |
| Opus vs Calculator | 10 | 5–5 |
| Opus vs Scripted | 10 | 7–3 |
| Opus vs Opus | 10 | 5–5 |
| Opus vs Dominator | 10 | 3–7 |

The Calculator, Dominator and Scripted numbers come from the round-robin records in `outputs_dev/dom_rr/` (20 games per order, seeds 1700–1719, pressure 0.1, reach objective), produced from commit `08b53e0`; the simulation code is unchanged at `655836e`. The self-play and Opus numbers come from the Opus game records (`scripts/opus.sh`); Opus vs Opus pools both sides (72 points in 146 possessions). With 10 games per matchup, we read Opus–Calculator as a tie, not a ranking.

## The game

- **Field.** A 10 × 20 grid of 5-yard squares (50 × 100 yards), with the attacked end zone in rows 17–19. Three identical players per side.
- **Turns.** Teams alternate like chess. The thrower pivots; the two receivers each step one square in any of eight directions; the thrower holds or throws and must throw by the third decision. Defense is man-to-man with switches, and the mark forces flicks after every catch.
- **Catch model.** A logistic curve in throw distance, fitted to **84,099 throws** from 157 games of the 2025 UFA season: about 97% at 10 yards, 83% at 40 and 58% at 60. Nearby defenders cut that chance, most from in front of the receiver. One pressure knob is calibrated against UFA completion and scoring rates.

<img src="media/ufa_curve.png" alt="UFA 2025 completion rate against throw distance, with the logistic fit" width="420">

## The coaches

**Calculator (solved abstraction).** Abstracts the ~10¹³-position game to 182,250 states: 3 lanes × 5 depths (the end zone is its own depth) per player, plus a close-in-front / close-behind / far label for each receiver's nearest defender. It solves each possession as a two-player stochastic reachability game with max-reachability value iteration, and computes the positive and almost-sure regions with the game attractor and the almost-sure attractor (APre). In play it scores every legal action by combining the exact next-step catch odds with the solved value of where that action leads. Its values are optimal for the model only: the abstraction forgets where the defenders are, and its values run about 0.15 too optimistic deep in the field.

**Scripted (baseline).** Fixed rules. Receivers cut forward into space; the thrower throws to the best forward target if the catch chance is at least 0.65. Defenders play tight in front, poach off far marks and double when receivers bunch up.

**Opus (LLM).** Claude Opus at low effort, called through `claude -p` with a bare prompt: the rules once, then per turn an ASCII sketch of the field, the score, holds left and the legal moves. No catch odds, rankings or advice. It answers in JSON and defends freely, one square per defender.

**Dominator (hand-designed playbook, by Trican).** A rule table for a real three-person Dominator set, never solved. A dump and an upfield cutter take fixed slots and re-take them after every catch. In practice it sets up the shape, holds, then hucks or hits the strike: 60% of its throws come at the stall limit and quick resets are under 3%. The thrower checks looks in a fixed order (deep, break slash, strike, upline, under, then resets) and throws only above a catch bar of 0.95 with a gain of at least 2 rows.

## Highlights

Each clip is two whole points from one recorded game: a scoring drive with a deep shot, and a point that starts with an interception. Routine throws play at 3x; goals get a slow replay.

| Calculator vs Scripted | Dominator vs Scripted |
|---|---|
| ![Calculator vs Scripted](media/Calculator_Scripted_highlights.gif) | ![Scripted vs Dominator](media/Dominator_Scripted_highlights.gif) |
| Game 8: Calculator intercepts and scores; Scripted answers with a 12-throw drive and a 45-yard shot. [MP4](media/Calculator_Scripted_highlights.mp4) | Game 16: a 12-throw Scripted drive with a 45-yard shot; the Dominator's game-winning interception and score. [MP4](media/Dominator_Scripted_highlights.mp4) |

| Opus vs Calculator | Opus vs Scripted |
|---|---|
| ![Opus vs Calculator](media/Opus_Calculator_highlights.gif) | ![Opus vs Scripted](media/Opus_Scripted_highlights.gif) |
| Game 6: Opus drops a short throw and the Calculator scores; then a 9-throw Opus drive with a 43-yard shot. [MP4](media/Opus_Calculator_highlights.mp4) | Game 9: Opus throws an interception and Scripted scores; then a 9-throw Opus drive with a 32-yard shot. [MP4](media/Opus_Scripted_highlights.mp4) |

| Opus vs Opus | Opus vs Dominator |
|---|---|
| ![Opus vs Opus](media/Opus_Opus_highlights.gif) | ![Opus vs Dominator](media/Opus_Dominator_highlights.gif) |
| Game 7: an interception that Opus 1 turns into a score, then a 9-throw Opus 2 drive with a 35-yard shot. [MP4](media/Opus_Opus_highlights.mp4) | Game 4: a 12-throw Opus drive with a 39-yard shot; then Opus throws an interception and the Dominator scores. [MP4](media/Opus_Dominator_highlights.mp4) |

The Dominator vs Calculator clip is at the top of this page. Opus game records are not in the repo (`outputs_dev/` is gitignored); `make_clips.py --opus-data DIR` reads them.

## Reproduce

Python 3.12 with [uv](https://docs.astral.sh/uv/); ffmpeg on `PATH` for video. Results go to `outputs_dev/` (gitignored).

```sh
uv sync
uv run python -m unittest
scripts/round_robin.sh          # Calculator, Dominator, Scripted round robin + table (first run solves the abstract game, a few minutes)
scripts/opus.sh Calculator      # Opus games vs one opponent (also Scripted, Dominator, LLM); needs an authenticated `claude` CLI
scripts/ablations.sh            # defensive-pressure sweep used for calibration
scripts/figures.sh              # results matrix and highlight clips
```

Any single matchup: `uv run python full_game.py --team0 Dominator --team1 Calculator --n 20 --pressure 0.1 --objective reach --seed 1700 --out outputs_dev/dom_rr`. Opus makes one model call per decision.

## Repo map

| Path | What it is |
|---|---|
| `full_game.py` | Full games to 10: engine, catch model, Calculator solver (value iteration, attractors) and the match runner for any two coaches, incl. the LLM |
| `dominator.py` | Dominator playbook coach |
| `learning.py` | LLM session and prompt handling |
| `joint_calculator.py`, `force.py` | Joint-move resolution and sampled transitions; force-flick rules |
| `ultimate.py`, `replay.py` | Earlier one-possession benchmark, still used for shared helpers |
| `calibrate.py`, `calibrate_force.py` | Pressure calibration against UFA rates |
| `render_full.py`, `make_clips.py` | Broadcast renderer and the highlight clips |
| `report_dominator.py`, `report_final.py`, `fig_ppp_matrix.py` | Round-robin tables and figures |
| `scripts/` | One-command reruns |
| `data/` | UFA 2025 throws and the catch-curve fit (`THROWS.md`) |
| `media/` | Clips, GIFs and README figures |
| `test_*.py` | Unit tests |

## Team

- Harrison Chojnowski (hachoj): LLM coach, simulation setup and calibration, Scripted baseline.
- William Le (Trican): Calculator abstraction and solution algorithm, Dominator playbook.

Both contributed equally.
