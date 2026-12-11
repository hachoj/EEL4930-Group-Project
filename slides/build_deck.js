// Final-report deck in the presentation_style template: few words on slides, detail in speaker notes.
// Sections follow the report: Introduction, Preliminaries and problem, Methods, Team, Results and discussion.
// Run: NODE_PATH=<dir with pptxgenjs> PPTX_SKILL=<pptx skill dir> node build_deck.js final_deck.pptx
const path = require("path");
const os = require("os");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const S = require(path.join(os.homedir(), "Code/Always/presentation_style/lab_style.js"));
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const NOTES = require("./notes.json");
const A = (f) => path.join(__dirname, "assets", f);
const FIG = (f) => path.join(__dirname, "..", "outputs_dev", "final", f);

const { HEX, W, M, GAP, CONTENT_Y, CONTENT_H } = S;
const TEAL = "12A08A"; // theme accent 4: the Dominator playbook
const FOOT = "EEL4930 · Solved, designed or generated: 3v3 Ultimate";

function block(s, x, y, w, h, label, head, line, opts = {}) {
  S.card(s, x, y, w, h);
  let cy = y + 0.3;
  if (label) { S.caption(s, label, x + 0.3, cy, w - 0.6, 0.3, { bold: true, color: opts.labelColor ?? HEX.muted, fontSize: 12 }); cy += 0.45; }
  if (head) { s.addText(head, { x: x + 0.3, y: cy, w: w - 0.6, h: opts.headH ?? 0.9, fontSize: opts.headSize ?? 26, bold: true, color: HEX.ink, margin: 0, valign: "top", isTextBox: true }); cy += (opts.headH ?? 0.9) + 0.1; }
  if (line) s.addText(line, { x: x + 0.3, y: cy, w: w - 0.6, h: y + h - cy - 0.2, fontSize: opts.lineSize ?? 18, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true });
}
function cols(n, y, h) {
  const w = (W - 2 * M - (n - 1) * GAP) / n;
  return [...Array(n)].map((_, i) => [M + i * (w + GAP), y, w, h]);
}
function content(pres, title, note) {
  const s = pres.addSlide({ masterName: "Content" });
  s.addText(title, { placeholder: "title" });
  if (NOTES[note]) s.addNotes(NOTES[note]);
  return s;
}
function section(pres, title, sub) {
  const s = pres.addSlide({ masterName: "Section" });
  s.addText(title, { placeholder: "title" });
  if (sub) s.addText(sub, { placeholder: "body" });
  return s;
}
function bigLine(s, runs, y) {
  s.addText(runs, { x: M, y, w: W - 2 * M, h: 0.8, fontSize: 24, margin: 0, valign: "middle", isTextBox: true, color: HEX.ink });
}
// A compact stat card for a stack of three: value 48 pt, one-line label.
function smallStat(s, v, l, x, y, w, h, c) {
  S.card(s, x, y, w, h);
  s.addText(v, { x: x + 0.3, y: y + 0.15, w: w - 0.6, h: 0.8, fontSize: 48, bold: true, color: c, fontFace: "Calibri", margin: 0, valign: "bottom", isTextBox: true });
  s.addText(l, { x: x + 0.3, y: y + 1.0, w: w - 0.6, h: 0.45, fontSize: 14, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true });
}
// A figure (full path) in a card, with up to three stats beside it.
function figureSlide(s, file, stats) {
  const fw = stats.length ? 8.2 : W - 2 * M;
  S.card(s, M, CONTENT_Y, fw, CONTENT_H);
  if (fs.existsSync(file)) s.addImage({ path: file, x: M + 0.2, y: CONTENT_Y + 0.2, w: fw - 0.4, h: CONTENT_H - 0.4, sizing: { type: "contain", w: fw - 0.4, h: CONTENT_H - 0.4 } });
  const sx = M + fw + GAP, sw = W - M - sx, n = stats.length, sh = (CONTENT_H - (n - 1) * GAP) / n;
  stats.forEach(([v, l, c], i) => (n > 2 ? smallStat : S.stat)(s, v, l, sx, CONTENT_Y + i * (sh + GAP), sw, sh, c));
}

(async () => {
  const pres = new pptxgen();
  S.setup(pres, { title: "Solved, Designed or Generated? Coaching 3v3 Ultimate", footer: FOOT });
  const Y = CONTENT_Y + 0.3;

  let s = pres.addSlide({ masterName: "Title" });
  s.addText("Solved, Designed or Generated? Coaching 3v3 Ultimate", { placeholder: "title" });
  s.addText("Harrison Chojnowski · William Le · EEL4930", { placeholder: "body" });
  s.addNotes(NOTES.title);

  // Introduction
  s = content(pres, "Introduction", "intro");
  const m = cols(4, Y, 2.6);
  block(s, ...m[0], "REAL GAME", "Too big to solve", null, { headSize: 22 });
  block(s, ...m[1], "SOLVED COACH", "Exact on a model", null, { labelColor: HEX.blue, headSize: 22 });
  block(s, ...m[2], "PLAYBOOK COACH", "Expert set, never solved", null, { labelColor: TEAL, headSize: 22 });
  block(s, ...m[3], "LLM COACH", "Sees all, no model", null, { labelColor: HEX.coral, headSize: 22 });
  bigLine(s, [{ text: "Which wins, and what does the model miss?", options: { color: HEX.ink2 } }], Y + 3.0);

  // Preliminaries and problem
  s = content(pres, "The game", "game");
  S.card(s, M, CONTENT_Y, 3.0, CONTENT_H);
  s.addImage({ path: A("field.png"), x: M + 0.25, y: CONTENT_Y + 0.2, w: 2.5, h: 5.0 });
  const gx = M + 3.0 + GAP, gw = W - M - gx;
  ["3v3 on a 10 × 20 grid", "Turns alternate", "Throw within 3 turns", "Score: catch in the end zone"]
    .forEach((t, i) => s.addText(t, { x: gx, y: CONTENT_Y + 0.2 + i * 0.75, w: gw, h: 0.6, fontSize: 24, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, bullet: { code: "25CF" } }));
  block(s, gx, CONTENT_Y + 3.4, gw, CONTENT_H - 3.4, "CATCH MODEL", "Distance × pressure × lane", "Fit to 84k UFA throws, calibrated to UFA stats", { labelColor: HEX.blue, headSize: 24, headH: 0.6 });

  s = content(pres, "Problem: a reachability game", "model");
  bigLine(s, [{ text: "Turn-based stochastic game, ~10¹³ states", options: { bold: true } }], Y - 0.1);
  bigLine(s, [{ text: "V*(s) = max", options: {} }, { text: "σ", options: { subscript: true } }, { text: " min", options: {} }, { text: "τ", options: { subscript: true } }, { text: "  Pr(◇F)", options: {} }], Y + 0.9);
  const pr = cols(3, Y + 2.0, 2.2);
  block(s, ...pr[0], "OFFENSE", "Maximizes", "Reach the end zone", { labelColor: HEX.blue });
  block(s, ...pr[1], "DEFENSE", "Minimizes", "Force a turnover");
  block(s, ...pr[2], "ALSO", "Win regions", "PosAttr(F), almost-sure");

  // Methods
  s = content(pres, "The Calculator: abstraction", "calc");
  S.card(s, M, CONTENT_Y, 4.9, CONTENT_H);
  s.addImage({ path: A("field_real.png"), x: M + 0.35, y: CONTENT_Y + 0.35, w: 1.75, h: 3.5 });
  s.addImage({ path: A("arrow.png"), x: M + 2.25, y: CONTENT_Y + 1.95, w: 0.39, h: 0.19 });
  s.addImage({ path: A("field_abstract.png"), x: M + 2.8, y: CONTENT_Y + 0.35, w: 1.75, h: 3.5 });
  S.caption(s, "~10¹³ POSITIONS", M + 0.2, CONTENT_Y + 4.0, 2.1, 0.3, { bold: true, align: "center", fontSize: 12 });
  S.caption(s, "182,250 STATES", M + 2.65, CONTENT_Y + 4.0, 2.1, 0.3, { bold: true, align: "center", fontSize: 12, color: HEX.blue });
  const sx = M + 4.9 + GAP, sw = W - M - sx;
  ["Abstract: zones + nearest defender", "Simulate: sampled transitions", "Solve: value iteration + attractors", "Play: exact next step + solved value"].forEach((t, i) => {
    const y = CONTENT_Y + 0.1 + i * 0.95;
    s.addText(String(i + 1), { x: sx, y, w: 0.55, h: 0.55, shape: "ellipse", fill: { color: HEX.blue }, color: HEX.white, bold: true, fontSize: 18, align: "center", valign: "middle", margin: 0 });
    s.addText(t, { x: sx + 0.8, y, w: sw - 0.8, h: 0.55, fontSize: 22, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true });
  });
  s.addText([{ text: "Blind spot: ", options: { bold: true } }, { text: "exact defender positions" }],
    { x: sx, y: CONTENT_Y + 4.3, w: sw, h: 0.65, shape: "roundRect", rectRadius: 0.12, fill: { color: HEX.coral }, color: HEX.white, fontSize: 20, margin: [0, 15, 0, 15], valign: "middle" });

  s = content(pres, "Value iteration and attractors", "solve");
  const lw = 7.0;
  S.card(s, M, CONTENT_Y, lw, CONTENT_H);
  S.caption(s, "ON THE ABSTRACT GAME", M + 0.3, CONTENT_Y + 0.3, lw - 0.6, 0.3, { bold: true, color: HEX.blue, fontSize: 12 });
  const rows = [["Algorithm", "Gives"], ["MaxSat value iteration", "V"], ["Game attractor", "PosAttr(F)"], ["Almost-sure attractor (APre)", "Almost-sure region"]];
  s.addTable(rows.map((r, i) => r.map((t) => ({ text: t, options: { bold: i === 0, color: i === 0 ? HEX.muted : HEX.ink, fontSize: i === 0 ? 13 : 18 } }))),
    { x: M + 0.3, y: CONTENT_Y + 0.8, w: lw - 0.6, colW: [3.9, 2.5], border: { type: "solid", pt: 0.75, color: HEX.line }, fill: { color: HEX.card }, rowH: 0.6, margin: 0.08, valign: "middle" });
  s.addText("Offense max, defense min.  V(F) = 1, V(turnover) = 0", { x: M + 0.3, y: CONTENT_Y + 3.7, w: lw - 0.6, h: 0.8, fontSize: 18, color: HEX.ink2, margin: 0, valign: "middle", isTextBox: true });
  const rx = M + lw + GAP, rw = W - M - rx, sh = (CONTENT_H - GAP) / 2;
  S.stat(s, "0.66", "V from a pull", rx, CONTENT_Y, rw, sh, HEX.blue);
  S.stat(s, "0", "almost-sure states: every throw can fail", rx, CONTENT_Y + sh + GAP, rw, sh, HEX.coral);

  s = content(pres, "The other coaches", "coaches");
  const q = cols(3, Y, 2.8);
  block(s, ...q[0], "GENERATED", "Claude Opus", "ASCII field + legal moves only", { labelColor: HEX.coral });
  block(s, ...q[1], "DESIGNED", "Dominator set", "Fixed spots, fixed reads, 95% bar", { labelColor: TEAL });
  block(s, ...q[2], "BASELINE", "Scripted", "Throw if ≥ 65%, else hold", { labelColor: HEX.gray });

  // Team
  s = content(pres, "Team", "team");
  const t = cols(2, Y, 2.8);
  block(s, ...t[0], "HARRISON CHOJNOWSKI", "LLM coach, setup, baseline", null, { headSize: 24, headH: 1.2 });
  block(s, ...t[1], "WILLIAM LE", "Calculator algorithm, Dominator coach", null, { headSize: 24, headH: 1.2 });
  bigLine(s, [{ text: "Equal contribution", options: { color: HEX.ink2 } }], Y + 3.2);

  // Results and discussion
  s = content(pres, "Round robin", "rr");
  // assets/ppp_matrix.png: paper/figures/ppp_matrix_paper.pdf (fig_ppp_matrix.py) at 450 dpi via pdftocairo, outer white made transparent.
  figureSlide(s, A("ppp_matrix.png"), [["37 / 40", "Calculator wins vs Scripted", HEX.blue], ["25 / 40", "Dominator vs Calculator", TEAL], ["5 – 5", "Opus vs Calculator", HEX.coral]]);

  s = content(pres, "Dominator playbook", "dom");
  const d = cols(4, Y, 2.8);
  S.stat(s, "25 / 40", "wins vs Calculator", ...d[0], TEAL);
  S.stat(s, "39 / 40", "wins vs Scripted", ...d[1], TEAL);
  S.stat(s, "7 / 10", "wins vs Opus", ...d[2], TEAL);
  S.stat(s, "0.70", "pts/poss. vs Calculator, the best offense", ...d[3], TEAL);

  s = content(pres, "Does the model predict reality?", "pred");
  figureSlide(s, FIG("calibration_slide.png"), [["0.87", "scored near the end zone (0.87 predicted)", HEX.blue], ["0.52", "scored from deep (0.67 predicted)", HEX.coral]]);

  s = content(pres, "Opus", "llm");
  const o = cols(4, Y, 2.8);
  S.stat(s, "5 – 5", "vs Calculator (0.51 vs 0.55 pts/poss.)", ...o[0], HEX.coral);
  S.stat(s, "7 – 3", "vs Scripted (0.58 vs 0.39 pts/poss.)", ...o[1], HEX.blue);
  S.stat(s, "5 – 5", "Opus vs Opus (0.52 vs 0.47 pts/poss.)", ...o[2], HEX.coral);
  S.stat(s, "3 – 7", "vs Dominator (0.42 vs 0.60 pts/poss.)", ...o[3], TEAL);

  s = content(pres, "Lessons and next steps", "lessons");
  const l = cols(3, Y, 2.6);
  block(s, ...l[0], "LESSON", "Expertise competes", "Playbook beat the solver", { labelColor: TEAL });
  block(s, ...l[1], "LESSON", "Abstraction decides", "Accurate near goal only", { labelColor: HEX.coral });
  block(s, ...l[2], "NEXT", "Refine + extend", "Dominator defense, zone, longer runs");

  await pres.writeFile({ fileName: process.argv[2] });
  await applyTheme(process.argv[2], S.THEME);
  console.log("wrote", process.argv[2]);
})();
