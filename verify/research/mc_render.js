// mc_render.js — Monte Carlo V-gate for the RENDERED PAGE (R-UIFIX).
//
// mc_adapter.js covers the /*==LIVE-ADAPTER==*/ block. This covers everything
// else: render helpers, inline templates and call sites, by asserting through
// the SERVED PAGE rather than through the source — so it sees edits that have
// no function to extract, and cannot rot when the UI is refactored.
//
// Mechanism is not new: the bridge already accepts APEX_STATE_DIR (a frozen
// scratch state dir) and APEX_BRIDGE_PORT — the same lever gate4, gate5_dead
// and verify/replay.py use (CR-022).
//
// Properties (stated in R-UIFIX BEFORE implementation):
//  PR1a FORBIDDEN  — no fabricated literal this session removed may reappear
//                    on any page, under any ledger.
//  PR1b COMPUTED   — each named surface must equal the value computed from the
//                    SERVED L (road %, goal label, WIP tile, verdict line,
//                    learners badge, masthead date). A constant cannot pass N
//                    seeded money/wip shapes.
//  PR2  ABSENCE    — every top-level key deleted one at a time: load every
//                    page, require ZERO page errors and no fixture value.
//  PR3  SENSITIVITY— change a key's value; the rendered text MUST change. An
//                    output insensitive to its own source is a silent unbind.
//
// Usage:
//   node mc_render.js                 full run
//   node mc_render.js --n 20          fewer PR1 trials (default 30)
//   node mc_render.js --plant         re-introduce the 13420 constant; the run
//                                     MUST go RED (a harness that cannot catch
//                                     its own plant proves nothing).
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

const ROOT = path.join(__dirname, "..", "..");
const UI = path.join(ROOT, "ui", "apex_v107.html");
const BASE_L = path.join(ROOT, "state", "L.json");
const PORT = process.env.MC_RENDER_PORT || "8799";
const SEED = 20260918;
const argN = process.argv.indexOf("--n");
const N = argN > -1 ? parseInt(process.argv[argN + 1], 10) : 30;
const PLANT = process.argv.includes("--plant");
const PLANT_DOSS = process.argv.includes("--plant-dossc");
const PLANT_ST = process.argv.includes("--plant-stclass");
const PLANT_RCP = process.argv.includes("--plant-rcp");
const PLANT_VAULT = process.argv.includes("--plant-vault");
const PLANT_BODY = process.argv.includes("--plant-body");
const PLANT_KEY = process.argv.includes("--plant-key");
const PLANT_WALK = process.argv.includes("--plant-walk");
const PLANT_MERGE = process.argv.includes("--plant-merge");
const PLANT_REG = process.argv.includes("--plant-register");
const PLANT_RUNS = process.argv.includes("--plant-runs");
const PLANT_PLAN = process.argv.includes("--plant-plan");
const PLANT_STOPOUT = process.argv.includes("--plant-stopout");
const PLANT_DEPTH = process.argv.includes("--plant-depth");
const PLANT_LESSONS = process.argv.includes("--plant-lessons");
const PLANT_PROBES = process.argv.includes("--plant-probes");
const PLANT_POSTS = process.argv.includes("--plant-posts");
const PLANT_CHECK = process.argv.includes("--plant-check");
const PLANT_LEARNERS = process.argv.includes("--plant-learners");
const PLANT_FL = process.argv.includes("--plant-fl");
const PLANT_CREW = process.argv.includes("--plant-crew");
const PLANT_COV = process.argv.includes("--plant-cov");
const PLANT_MEASURE = process.argv.includes("--plant-measure");
const PLANT_INBOX = process.argv.includes("--plant-inbox");

const PAGES = ["home", "feed", "ops", "parts", "rules", "const", "strat",
               "gaps", "crew", "data", "work"];

// Literals this session removed. Any reappearance is a regression, whatever
// the ledger says — each was a fabricated value, not a formatting choice.
// F13 (2026-09-22): a forbidden literal must not be able to miss its target by one character.
// MEASURED: three distinctive entries were listed as removed and were still in the page -
// "measured median 6 m 40 s" against "measured: median 6 m 40 s" (a colon), "YESTERDAY 14:10, RESOLVED"
// against "yesterday 14:10 - resolved" (case and a dash), "verdicts, Sep 16" against "verdicts','Sep 16".
// A list that matches nothing reads exactly like a list that is doing its job, which is why this went
// unseen. Both sides are normalised - lower-cased, every run of non-alphanumerics collapsed to one space
// - before the containment test. This can only ever make the lists catch MORE, never less.
const norm = t => String(t).toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
// Loose matching is for PROSE, whose punctuation drifts - not for a code token, whose punctuation IS the
// pattern. MEASURED 2026-09-22: normalising every entry made `eta:'~` match the bare word "eta" and
// `'41 effective'` match teaching prose that uses the figure as an example, neither of which is the
// defect the entry names. A phrase earns the loose test only at three alphanumeric words and eight
// alphanumeric characters - the same floor that found the three real near-misses.
const distinctive = lit => {
  const w = norm(lit).split(" ").filter(Boolean);
  return w.length >= 3 && w.join("").length >= 8;
};
// A distinctive phrase must also survive an INSERTED word. MEASURED 2026-09-28: B-036 lists "the Mirror
// reprices tonight" and the page said "the Mirror reprices THE ROAD tonight", so the entry matched nothing
// for its whole life - F13's punctuation normalisation could not see an insertion. The words must appear in
// order with at most GAP inserted words between consecutive ones; that bound is what stops this becoming a
// wildcard that matches any page using the same vocabulary.
const GAP = 2;
const loose = (hay, lit) => {
  const w = norm(lit).split(" ").filter(Boolean);
  const h = norm(hay).split(" ").filter(Boolean);
  for (let start = 0; start < h.length; start++) {
    if (h[start] !== w[0]) continue;
    let i = start + 1, k = 1;
    while (k < w.length && i < h.length) {
      let gap = 0;
      while (i < h.length && h[i] !== w[k] && gap <= GAP) { i++; gap++; }
      if (i >= h.length || h[i] !== w[k]) break;
      i++; k++;
    }
    if (k === w.length) return true;
  }
  return false;
};
const hasLit = (hay, lit) => hay.includes(lit) || (distinctive(lit) && loose(hay, lit));

const FORBIDDEN = [
  ["13% of the road",            "B-006/B-034 fixture-constant progress"],
  ["first verdicts Sep 16",      "B-007 fabricated verdict date"],
  ["WIP cap holding",            "B-008 caption contradicting its own number"],
  ["+£650",                 "B-057 merged total over an empty portfolio"],
  ["£23 of room",           "B-041 fabricated stop-out distance"],
  ["\u26a0 fix Fri",            "B-013 hardcoded probe warning with a weekday (crew page)"],
  ["Scanned 340 new listings overnight", "B-027 literal crew post (feed page)"],
  ["sha256:demo",                "B-049 placeholder shown as an integrity hash"],
  ["nine report cards",          "B-053 literal count over an empty array"],
  ["seed 4471",                  "B-050 fabricated sandbox run"],
  ["nothing real was touched",   "B-029 fabricated pass"],
  ["record opened from the notebook", "B-045 fabricated search hit"],
  // Added after the Tier-A binds (A6/A7): literals replaced by live keys.
  ["Vendor quotes requested",    "B-038 toast asserting an uncheckable fact"],
  ["Test fire scheduled",        "B-038 toast asserting an uncheckable fact"],
  ["4-hour trend family",        "B-040 literal standing in for the edge register"],
  ["Multi-asset bucket M-3",     "B-040 literal standing in for the edge register"],
  // Added 2026-09-18, third session. The first entry corrects a harness defect: the list said
  // "£23 of room" while gOwner2's board said "£23 room", so B-041 was recorded FIXED while the
  // literal still rendered on the money page (measured live before the A3 bind). A forbidden
  // string that does not match the page is theatre; both spellings are now listed.
  ["£23 room",                   "B-041 fabricated stop-out distance (the spelling the page used)"],
  // B-036 (2026-09-19): the caption promised a repricing that existed in no key. Measured on the money page
  // before removal (A13); the post-click spelling is source-scanned below.
  ["repriced by the Mirror tonight", "B-036 a caption promising a repricing no key performs"],
  ["stop-out £120",              "B-041 fabricated sprint-slice stop-out"],
  ["6.8% of room",               "B-071 mode-sheet kill board literal"],
  ["limit 8% · now",             "B-071 mode-sheet kill board literal"],
  ["time-to-flat 2.1",           "B-071 mode-sheet drill measurement never taken"],
  ["Sep 16 · provisional",       "B-072 the B-007 date surviving on the crew shelf"],
  ["first batch Sep 16",          "B-072 the B-007 date surviving in the road projection"],
  ["unproven until Sep 16",       "B-072 the B-007 date surviving in the road projection"],
  ["verdicts, Sep 16",            "B-072 the B-007 date surviving on the five meters"],
  // B-070: the four in-file fixture receipts must never render under a served ledger.
  ["Kill switch drill",          "B-070 fixture receipt rendered as verified on the live page"],
  ["ETH-USD @ 2,980",            "B-070 fixture receipt rendered as verified on the live page"],
  ["cancelled protect on ETH-USD", "B-070 fixture reversal rendered on the live page"],
  ["crypto majors treatment",    "B-070 fixture receipt rendered as verified on the live page"],
  ["Merged into the constitution", "B-044 an approval that merged nothing claimed a merge"],
  ["in the standing rules " + String.fromCharCode(183) + " signed", "B-044 the merged-card copy"],
  ["finder" + String.fromCharCode(8211) + "exam agreement 62%", "B-037 literal meter"],
  ["caught in 41 s",             "B-037 literal meter"],
  ["41 counted trials",          "B-037 literal meter"],
  ["not in the tester",          "E5 — an unmapped stage bucket must not appear under the served enum (PR5 plants one on purpose)"],
];

// B-010 is a SOURCE defect: the greeting was built as `${...}tember.`, and the rendered
// string "September." contains "tember." legitimately — checking the page would be a false
// positive. The concatenation itself is the thing that must never come back.
const FORBIDDEN_SRC = [
  ["}tember.", "B-010 hardcoded month suffix concatenated onto a date"],
  ["100000-13420", "B-006/B-034 fixture balance inside the road arithmetic"],
  // C1 (2026-09-19): the run room's dead end and its unmeasured ETA literals. Source-scanned because
  // neither renders on load (A13: a forbidden string is listed where it can be measured).
  ["executor unbuilt", "C1 the run room's dead-end message - the executor exists (MX-04, CR-031)"],
  ["Not wired: no check runs from here yet", "C2 the crew card's dead-end toast - CMD-007 exists (B-029)"],
  ["no sandbox runner exists behind this button", "C2 the lab's dead-end toast - CMD-008 exists (B-050)"],
  ["yesterday 14:52 recovery", "B-080 the engineer lens's literal incident row (source; the lens renders under a non-default lens)"],
  ["fees measured 0.096% vs 0.10% budgeted", "B-080 the investor lens's literal figure (source)"],
  ["w:'LO',t:'2h'", "B-027 the literal crew post's relative stamp (source; the stamp is the row's own field now)"],
  ["['alive','up','beat on time']", "B-013 the literal probe triple (source; a title attribute, not rendered text)"],
  ["eta:'~", "C1 unmeasured ETA literals on the command rows (the measured last duration renders now)"],
  ["the Mirror reprices tonight", "B-036 the post-signature promise of a repricing no key performs"],
  ["Adjusted plan:", "B-036 the free-text plan sentence (the plan is a structured record now)"],
  // C10 (2026-09-20): the crew page's literal activity engine and its fictions - inside collapsed <details> or under
  // the engineer / investor / family lenses, so source-scanned (A13: listed where it can be measured).
  // Two literals C10 removed from the crew page ("Everything is okay.", "one twitchy test quarantined") ALSO live on
  // the home page and are NOT listed: measured present there before listing (A13) - build order F13.
  ["const CREWLIVE", "C10 the literal activity engine (twelve invented figures, clock-of-day log rows, a random pulse)"],
  ["YESTERDAY 14:10, RESOLVED", "C10 the fictional 42-minute incident (the ledger reads none on record)"],
  ["last plant caught in 41", "C10 a timing no store carries (the drill receipt has outcome and words only)"],
  ["measured median 6 m 40 s", "C10 a heartbeat median the estate does not measure (L.alive carries the measured one)"],
  ["demo cadence", "C10 the crew row's own admission that its view was a demo"],
  ["is build order A3b", "A3b the stated absence of the per-strategy stop-out (emitted now, CR-034)"],
  ["58 raw attempts", "B-046 invented registry figure in the topic shelf's prose"],
  // D2 (2026-09-19): the records shelves render inside the desk PANEL, which PR1a does not open, so these
  // two literals were never measurable on load - source-scanned, not listed as rendered text (A13).
  ["'41 effective'", "B-046 literal registry count on the records shelf"],
  ["'2 matured'", "B-046 literal effect-report count on the records shelf"],
];

let failures = [];
const fail = (p, msg) => failures.push(`${p} ${msg}`);

function mulberry32(a){return function(){a|=0;a=(a+0x6D2B79F5)|0;let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;return((t^(t>>>14))>>>0)/4294967296;};}

// ---------- scratch state dir + bridge ----------
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "mcrender-"));
const baseL = JSON.parse(fs.readFileSync(BASE_L, "utf-8"));
function serve(L){ fs.writeFileSync(path.join(scratch, "L.json"), JSON.stringify(L)); }
serve(baseL);

let uiBackup = null;
if (PLANT_DOSS) {
  // B-069 replant: index the 50-row fixture again. PR4 must catch it, or PR4 is theatre.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("function dossReg(ri){return dossRow(partsREG()[ri]);}",
                                   "function dossReg(ri){return dossRow(CATALOG50[ri]);}");
  if (planted === uiBackup) { console.error("FAIL: dossC plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: dossC indexes CATALOG50 again — B-069)");
}
if (PLANT_RUNS) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C1 replant: the chip stops reading L.runs - every command reads IDLE whatever the executor says.
  const planted = uiBackup.replace("function opRunOf(id){const rs=(typeof L!=='undefined'&&L.runs&&Array.isArray(L.runs.recent))?L.runs.recent:[];", "function opRunOf(id){const rs=[];");
  if (planted === uiBackup) { console.error("FAIL: runs plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the run room chip ignores L.runs - C1)");
}
if (PLANT_LESSONS) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // D2 replant: the per-record lesson reader ignores L.lessons (every strategy reads as not emitted).
  const planted = uiBackup.replace("function lessonsFor(sid){const ls=(typeof L!=='undefined'&&L.lessons&&L.lessons.strategies)?L.lessons.strategies:null;", "function lessonsFor(sid){const ls=null;");
  if (planted === uiBackup) { console.error("FAIL: lessons plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: strategy lessons ignore L.lessons - D2)");
}
if (PLANT_PROBES) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C5 replant: every lens ticks whatever its state - the B-013 defect put back.
  const planted = uiBackup.replace("<b>${PRB_MARK[p[1]]||PRB_MARK.ng}</b>", "<b>${PRB_MARK.ok}</b>");
  if (planted === uiBackup) { console.error("FAIL: probes plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: every probe ticks regardless of state - C5)");
}
if (PLANT_INBOX) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C11 replant: the page ignores L.inboxState and reads its device memory only - the B-022 shape put back.
  const planted = uiBackup.replace("function inboxState(x){const led=inboxLedgerState(x);if(led)return led;", "function inboxState(x){");
  if (planted === uiBackup) { console.error("FAIL: inbox plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the inbox ignores L.inboxState - C11)");
}
if (PLANT_LEARNERS) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C3 replant: an unmeasured answer draws the fine glyph - the vacuous-tick defect (B-053) put back.
  const planted = uiBackup.replace("unmeasured:'\\u2014'};", "unmeasured:'\\u2713'};");
  if (planted === uiBackup) { console.error("FAIL: learners plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: an unmeasured learner answer ticks - C3)");
}
if (PLANT_MEASURE) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // F7 replant: "Measure the learners now" toasts a measurement and stages nothing - the B-029 class (a button
  // claiming a run that never ran) put back on the learners shelf.
  const planted = uiBackup.replace("onclick=\"event.stopPropagation();opCtx('CMD-009')\">Measure the learners now</button>", "onclick=\"event.stopPropagation();moment('Measured - receipts filed')\">Measure the learners now</button>");
  if (planted === uiBackup) { console.error("FAIL: measure plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the learners shelf toasts a measurement and stages nothing - F7)");
}
if (PLANT_COV) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // F3 replant: the page COMPUTES the named count (total - tested) instead of printing the served one - a coverage
  // the emitter never measured, rendered as if it had (law 1: the UI never computes truth).
  const planted = uiBackup.replace("named by a graded capability ${n(C.named)}", "named by a graded capability ${n(C.total-C.tested)}");
  if (planted === uiBackup) { console.error("FAIL: cov plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the parts page computes a coverage count the emitter did not serve - F3)");
}
if (PLANT_CREW) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C10 replant: the drill line prints the literal "caught in 41 s" instead of the receipt's own words - the B-037
  // class put back on the crew page (a figure no store carries).
  const planted = uiBackup.replace("return `${prbEsc(D.outcome)} \\u00b7 ${prbEsc(D.on||'undated')} \\u00b7 ${prbEsc(D.detail)}", "return `caught in 41 s \\u00b7 ${prbEsc(D.outcome)}");
  if (planted === uiBackup) { console.error("FAIL: crew plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the drill line prints a literal timing no store carries - C10)");
}
if (PLANT_FL) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C9 replant: a recorded-only failure is worded as learned - the page assigning a status the emitter did not.
  const planted = uiBackup.replace("recorded_only:'recorded only',waiting:'waiting'};", "recorded_only:'learned',waiting:'waiting'};");
  if (planted === uiBackup) { console.error("FAIL: fl plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: a recorded-only failure reads learned - C9)");
}
if (PLANT_CHECK) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C2 replant: "Run a check now" toasts a pass and signs nothing - the B-029 defect put back.
  const planted = uiBackup.replace("onclick=\"event.stopPropagation();opCtxArgs('CMD-007',{component:'${no}'},'${prbEsc(lbl)}')\">Run a check now", "onclick=\"event.stopPropagation();moment('Check ran in the sandbox: pass, receipted')\">Run a check now");
  if (planted === uiBackup) { console.error("FAIL: check plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the check button toasts a pass and signs nothing - C2)");
}
if (PLANT_POSTS) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // C6 replant: the feed prints a relative age instead of the row's own stamp - the B-027 defect put back.
  const planted = uiBackup.replace("lp.map(p=>({w:p.w,t:p.t,tx:p.tx,", "lp.map(p=>({w:p.w,t:'2h',tx:p.tx,");
  if (planted === uiBackup) { console.error("FAIL: posts plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the feed stamps every post 2h - C6)");
}
if (PLANT_DEPTH) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // D1 replant: the explanations ignore the depth dial again (B-066's defect, one level up).
  const planted = uiBackup.replace("function gr(f){return Array.isArray(f)?String(f[Math.min(KLV,f.length-1)]):String(f||'');}", "function gr(f){return Array.isArray(f)?String(f[2]):String(f||'');}");
  if (planted === uiBackup) { console.error("FAIL: depth plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the explanations ignore the depth dial - D1 / B-066)");
}
if (PLANT_STOPOUT) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // A3b replant: the board stops reading L.stopouts (every leg reads as not emitted).
  const planted = uiBackup.replace("const so=(typeof lgone==='function'&&lgone('stopouts'))?null:((typeof L!=='undefined'&&Array.isArray(L.stopouts))?L.stopouts:null);", "const so=null;");
  if (planted === uiBackup) { console.error("FAIL: stopout plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the kill board ignores L.stopouts - A3b)");
}
if (PLANT_PLAN) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  // B-036 replant: the page stops reading L.plan (every plan reads as not emitted).
  const planted = uiBackup.replace("function planOnFile(){const p=(typeof L!=='undefined'&&L.plan&&typeof L.plan==='object')?L.plan:null;return p;}", "function planOnFile(){return null;}");
  if (planted === uiBackup) { console.error("FAIL: plan plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the money page ignores L.plan - B-036)");
}
if (PLANT_REG) {
  // E4 replant: the register stops reading LGONE.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("const gone=(typeof LGONE!=='undefined')?[...LGONE]:[];", "const gone=[];");
  if (planted === uiBackup) { console.error("FAIL: register plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the register ignores LGONE - E4)");
}
if (PLANT_MERGE) {
  // B-044 replant: the approval toast claims a merge again.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("render();moment('Signature filed as '+id+", "render();moment('Merged into the constitution " + String.fromCharCode(183) + " '+id+");
  if (planted === uiBackup) { console.error("FAIL: merge plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the approval claims a merge again - B-044)");
}
if (PLANT_WALK) {
  // B3 replant: the drift findings stop reading the walk (every section reads as unwalked).
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("return v.filter(s=>s&&s.state);}", "return v.filter(s=>s&&s.stateX);}");
  if (planted === uiBackup) { console.error("FAIL: walk plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the drift section ignores the vault walk - B3)");
}
if (PLANT_KEY) {
  // clause keying replant: a curated clause keyed to a section the vault does not carry.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("{id:'C-6.1',sec:51,", "{id:'C-6.1',sec:99,");
  if (planted === uiBackup) { console.error("FAIL: key plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: C-6.1 keyed to a section that does not exist)");
}
if (PLANT_BODY) {
  // CR-029 body route replant: point the page at a route the bridge does not serve.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("fetch('/vault/'+file,{cache:'no-store'})", "fetch('/vaultx/'+file,{cache:'no-store'})");
  if (planted === uiBackup) { console.error("FAIL: body plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the body route is broken - CR-029)");
}
if (PLANT_VAULT) {
  // B1 replant: the ARCH-06 folder stops reading L.vault. PR6 must catch it, or PR6 is theatre.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("((typeof L!=='undefined'&&L.vault&&Array.isArray(L.vault.sections))?L.vault.sections:[]).forEach(s=>out.push(", "[].forEach(s=>out.push(");
  if (planted === uiBackup) { console.error("FAIL: vault plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the ARCH-06 folder ignores L.vault - B1)");
}
if (PLANT_RCP) {
  // B-070 replant: stop seeding RCP from L.inputs, so the fixture receipts render on live again.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("if(LSRC==='live'&&L.inputs&&Array.isArray(L.inputs.recent)){", "if(false){");
  if (planted === uiBackup) { console.error("FAIL: rcp plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: RCP is the fixture on live again — B-070)");
}
if (PLANT_ST) {
  // E5 replant: file HOLDING_AT_T1 under the live path again (the regex bridge's defect).
  // PR5 must catch it, or PR5 is theatre.
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("'HOLDING_AT_T1':'exam'", "'HOLDING_AT_T1':'live'");
  if (planted === uiBackup) { console.error("FAIL: stclass plant did not apply"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: HOLDING_AT_T1 classified as live again — E5)");
}
if (PLANT) {
  uiBackup = fs.readFileSync(UI, "utf-8");
  const planted = uiBackup.replace("function roadNeed(){const m=moneyNow();return Math.max(0,m.goal-m.total);}",
                                   "function roadNeed(){return 100000-13420;}")
                          .replace("${roadPct(m)} of the road", "13% of the road");
  if (planted === uiBackup) { console.error("FAIL: plant did not apply — fix the plant, not the page"); process.exit(1); }
  fs.writeFileSync(UI, planted);
  console.log("(planted defect active: the 13420 fixture constant is back)");
}
function restore(){ if (uiBackup !== null) fs.writeFileSync(UI, uiBackup); }

const bridge = spawn("python", [path.join(ROOT, "bridge", "serve.py")],
  { env: { ...process.env, APEX_STATE_DIR: scratch, APEX_BRIDGE_PORT: PORT },
    stdio: "ignore" });

const sleep = ms => new Promise(r => setTimeout(r, ms));
// The page fetches /l.json on load and every 2s after. Wait until the rendered text
// stops changing, so assertions never read the pre-fetch (embedded-fixture) state.
async function settle(page, budget = 3000) {
  await sleep(700);                       // floor: let pullL() land before sampling
  let last = null, stable = 0, waited = 0;
  while (waited < budget) {
    const t = await page.evaluate(() => document.body.innerText);
    if (t === last) { if (++stable >= 2) return; } else { stable = 0; last = t; }
    await sleep(120); waited += 120;
  }
}

async function waitUp(){
  for (let i = 0; i < 40; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/l.json`); if (r.ok) return true; } catch(e){}
    await sleep(250);
  }
  return false;
}

// ---------- generators ----------
function genMoney(rng){
  const pick = rng();
  if (pick < 0.15) return { total: 0, goal: 0, month: 0, pace: 0 };            // no goal set
  if (pick < 0.30) return { total: 0, goal: 100000, month: 0, pace: 0 };       // today's shape
  const goal = Math.floor(rng()*900000)+1000;
  return { total: Math.floor(rng()*goal), goal, month: Math.floor(rng()*5000), pace: Math.floor(rng()*40) };
}
function genWip(rng){ const cap = Math.floor(rng()*20); return { cap, open: Math.floor(rng()*400) }; }

// ---------- property runners ----------
async function pr1(page, rng){
  for (let t = 0; t < N; t++) {
    const L = JSON.parse(JSON.stringify(baseL));
    L.money = genMoney(rng);
    L.wip = genWip(rng);
    if (rng() < 0.3) L.verdicts = { due: "none scheduled — no store", sample: [], channels: "not reporting — x" };
    serve(L);
    await page.reload({ waitUntil: "load" });
    await page.evaluate(() => { try { nav('home'); } catch(e){} });   // B-061 persists PG across reloads
    await settle(page);
    // B-071: the mode sheet (header chip, every page) renders only when opened — open it so
    // its kill board is inside the scan, then close it so the rest of the page is unchanged.
    // F13: an explainer popup renders only when the operator taps the row it belongs to, so a scan of
    // document.innerText cannot see it - the same shape as the mode sheet above, and the same remedy.
    // Every PEEK entry is opened, read and closed. MEASURED before this existed: "first verdicts Sep 16"
    // had been on the FORBIDDEN list since B-007 and the gate was GREEN with the literal one tap away.
    const txt = await page.evaluate(() => {
      let ms = "";
      try { modeSheet(); ms = document.getElementById("modesheet").innerText; modeSheet(); } catch (e) {}
      let pks = "";
      try {
        const ev = { stopPropagation() {}, target: { getBoundingClientRect: () => ({ left: 0, bottom: 0 }) } };
        // `const PEEK` at top level is a global LEXICAL binding, reachable by name but never a window
        // property - `window.PEEK` reads undefined and the loop would silently do nothing.
        const P = (typeof PEEK !== "undefined") ? PEEK : {};
        for (const k of Object.keys(P)) {
          try {
            pk(ev, k);
            const el = document.querySelector(".peek");
            if (el) pks += "\n" + el.innerText;
            closePk();
          } catch (e) {}
        }
      } catch (e) {}
      return document.body.innerText + "\n" + ms + "\n" + pks;
    });

    // PR1a scans EVERY page, not home alone: the --plant-rcp plant stayed GREEN on 2026-09-18 because
    // the fixture receipts live on the records page and only home was read. A harness that cannot
    // catch its own plant proves nothing (R-UIFIX). Trial 0 walks all pages; later trials read home.
    const txtAll = t === 0 ? await page.evaluate(async (pages) => { let acc = ""; for (const pg of pages) { try { nav(pg); } catch (e) {} await new Promise(r => setTimeout(r, 80)); acc += "\n" + document.body.innerText; } try { nav("home"); } catch (e) {} return acc; }, PAGES) : "";
    // PR1a — forbidden literals
    for (const [lit, why] of FORBIDDEN)
      if (hasLit(txt, lit) || hasLit(txtAll, lit)) fail("PR1a", `trial=${t}: forbidden literal "${lit}" on screen (${why})`);

    // PR1b — computed surfaces
    const expectPct = L.money.goal > 0 ? Math.round(100*L.money.total/L.money.goal) + "%" : "not set";
    const m = txt.match(/([\w.]+%|not set) of the road/);
    if (!m) fail("PR1b", `trial=${t}: road line missing entirely`);
    else if (m[1] !== expectPct) fail("PR1b", `trial=${t}: road reads "${m[1]}", ledger gives "${expectPct}" (total=${L.money.total} goal=${L.money.goal})`);

    const expectWip = `${L.wip.open} of ${L.wip.cap}`;
    if (!txt.includes(expectWip)) fail("PR1b", `trial=${t}: WIP tile does not read "${expectWip}"`);
    const over = L.wip.open > L.wip.cap;
    const cap = txt.includes("over the WIP cap"), within = txt.includes("within the WIP cap");
    if (over && !cap) fail("PR1b", `trial=${t}: ${L.wip.open}>${L.wip.cap} but caption is not "over the WIP cap"`);
    if (!over && !within) fail("PR1b", `trial=${t}: ${L.wip.open}<=${L.wip.cap} but caption is not "within the WIP cap"`);
  }
}

async function pr2(page){
  const keys = Object.keys(baseL).filter(k => k !== "meta");
  for (const k of keys) {
    const L = JSON.parse(JSON.stringify(baseL));
    delete L[k];
    serve(L);
    const errs = [];
    const onErr = e => errs.push(String(e.message || e));
    page.on("pageerror", onErr);
    try {
      await page.reload({ waitUntil: "load" });
      await settle(page);
      for (const pg of PAGES) {
        await page.evaluate(x => { try { nav(x); } catch(e) { throw e; } }, pg);
        await sleep(60);
      }
    } catch (e) { errs.push("nav threw: " + e.message); }
    page.off("pageerror", onErr);
    if (errs.length) fail("PR2", `key "${k}" deleted -> ${errs.length} page error(s): ${errs[0].slice(0,120)}`);
    else {
      // M1b: the key stays, neutralised to its declared empty type and recorded in LGONE.
      // The failure to catch is the FIXTURE VALUE surviving, not the key surviving.
      // The adapter must have run before LFIX means anything. Wait for it, bounded; a page that never
      // runs the adapter is its own finding and is reported as one rather than defaulted past.
      let adapterRan = false;
      for (let w = 0; w < 40; w++) {
        adapterRan = await page.evaluate(() => typeof LFIX !== "undefined" && !!LFIX);
        if (adapterRan) break;
        await sleep(100);
      }
      if (!adapterRan) fail("PR2-adapter", `key "${k}" deleted -> the live adapter never ran, so no absence `
        + `could be recorded (LFIX is still null after 4s)`);
      const st = await page.evaluate(kk => {
        if (typeof L === "undefined") return { gone: false, v: null };
        const v = L[kk];
        // "Empty" must be DEEP: M1b preserves the declared shape and empties the
        // leaves, so {chain:[], surveyed:""} is correctly empty even though it has keys.
        const isEmpty = (x, d) => {
          if (d > 6) return true;
          if (x === undefined || x === null || x === "" || x === 0 || x === false) return true;   // undefined: a non-fixture key deleted outright (CR-029/030 while proposed)
          if (Array.isArray(x)) return x.length === 0;
          if (typeof x === "object") return Object.keys(x).every(kk => isEmpty(x[kk], d + 1));
          return false;
        };
        const empty = isEmpty(v, 0);
        // a key the FIXTURE never declared (CR-029/030 while proposed) has no stale value to record:
        // absence there means `undefined` in L, which `empty` checks; LGONE is owed only for declared keys.
        // LFIX is guaranteed set by the wait above; keep the guard, but never default an unknown to
        // "declared" - that turned a lost race into a violation for six days.
        const declared = (typeof LFIX !== "undefined" && LFIX) ? LFIX.has(kk) : null;
        return { gone: (typeof LGONE !== "undefined") && LGONE.has(kk), empty, declared };
      }, k);
      if (st.declared === null) fail("PR2-gone", `key "${k}" deleted -> LFIX unreadable, so "declared" `
        + `could not be evaluated; an unevaluable check is a finding, not a pass`);
      else if (!st.gone && st.declared) fail("PR2-gone", `key "${k}" absent from the emit but not recorded in LGONE (B-067)`);
      if (!st.empty) fail("PR2-fixture", `key "${k}" absent from the emit but L still holds a non-empty value — fixture backfill (B-067)`);
      const undef = await page.evaluate(() => (document.body.innerText.match(/undefined/g)||[]).length);
      if (undef) fail("PR2b-undefined", `key "${k}" absent -> ${undef} literal "undefined" on screen`);
    }
  }
}

async function pr3(page){
  const probes = [
    ["money.total", L => { L.money = { total: 42424, goal: 100000, month: 0, pace: 0 }; }, "42"],
    ["wip.open",    L => { L.wip = { cap: 8, open: 777 }; },                               "777 of 8"],
  ];
  for (const [name, mut, expect] of probes) {
    const A = JSON.parse(JSON.stringify(baseL)); serve(A);
    await page.reload({ waitUntil: "load" });
    await page.evaluate(() => { try { nav('home'); } catch(e){} });
    await settle(page);
    const before = await page.evaluate(() => document.body.innerText);
    const B = JSON.parse(JSON.stringify(baseL)); mut(B); serve(B);
    await page.reload({ waitUntil: "load" });
    await page.evaluate(() => { try { nav('home'); } catch(e){} });
    await settle(page);
    const after = await page.evaluate(() => document.body.innerText);
    if (before === after) {
      const road = (after.match(/([\w.]+%|not set) of the road/)||[])[1];
      const book = (after.match(/IN THE BOOK\s+(\S+)/i)||[])[1];
      fail("PR3", `${name} changed but the page text did not — silent unbind (road read "${road}", book read "${book}")`);
    }
    if (!after.includes(expect)) fail("PR3", `${name} changed; expected "${expect}" on screen, absent`);
  }
}

// PR4 IDENTITY — a row must open ITS OWN record. B-069: dossC indexed a 50-row fixture
// while the table rendered a 365-row registry, so the first ~50 rows opened another
// component's dossier and the rest threw. Sampled across the whole table, not the head.
async function pr4(page){
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('parts'); } catch(e){} });
  await settle(page);
  const n = await page.evaluate(() => document.querySelectorAll('.ctr').length);
  if (!n) { fail("PR4", "parts table rendered no rows"); return; }
  const idxs = [0, 1, Math.floor(n/4), Math.floor(n/2), n-2, n-1].filter((v,i,a2)=>v>=0&&v<n&&a2.indexOf(v)===i);
  for (const i of idxs) {
    const r = await page.evaluate(k => {
      const rows = [...document.querySelectorAll('.ctr')];
      const name = (rows[k].querySelector('.c1 b')||{}).innerText || "";
      const ci = parseInt((rows[k].getAttribute('onclick')||'').match(/dossReg\((\d+)\)/)?.[1], 10);
      let shown = null, threw = null;
      try { dossReg(ci); const e = document.querySelector('.dsx b'); shown = e ? e.innerText : null; }
      catch (err) { threw = err.message; }
      try { dossClose(); } catch(e){}
      return { name, shown, threw };
    }, i);
    if (r.threw) fail("PR4", `row ${i} "${r.name}" -> dossier threw: ${r.threw.slice(0,70)}`);
    else if (!r.shown) fail("PR4", `row ${i} "${r.name}" -> dossier opened with no title`);
    else if (!r.shown.startsWith(r.name)) fail("PR4", `row ${i} "${r.name}" -> dossier shows "${r.shown}" (B-069 wrong-index bind)`);
  }
}

// PR5 VOCAB (E5, R-RULINGS.md) — the tester's stage enum is canonical and the page's three
// filters are a DECLARED partition of it. Expected buckets come from the testing spec's ladder,
// not from reading the page: HOLDING_AT_T1 is on the exam road (held at T1 paper), REFUSED is
// retired, READY_AWAITING_LIVE_FLAG is past the gate. A state outside the enum must surface as
// its own visible bucket, never be absorbed. Plant: --plant-stclass.
const VOCAB = [
  ["T1 paper", "Exam road"], ["HOLDING_AT_T1", "Exam road"], ["DEMOTED", "Exam road"],
  ["READY_AWAITING_LIVE_FLAG", "Live path"], ["LIVE_ORDER_SUBMITTED", "Live path"], ["PROMOTED", "Live path"],
  ["REFUSED", "Retired"],
];
async function pr5(page){
  const L = JSON.parse(JSON.stringify(baseL));
  const proto = (L.strategies && L.strategies[0]) ? L.strategies[0] : null;
  if (!proto) { fail("PR5", "no strategy row in the base ledger to clone"); return; }
  L.strategies = VOCAB.map(([st], i) => Object.assign(JSON.parse(JSON.stringify(proto)), { id: "PR5-" + i, n: "PR5-" + i + " · " + st, st }));
  L.strategies.push(Object.assign(JSON.parse(JSON.stringify(proto)), { id: "PR5-X", n: "PR5-X · unknown", st: "ZZZ_NEW_STATE" }));
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('strat'); } catch(e){} });
  await settle(page);
  const seen = await page.evaluate(() => {
    const out = {};
    for (const f of ["All", "Live path", "Exam road", "Retired", "Unmapped"]) {
      SFC = f; render();
      out[f] = [...document.querySelectorAll('tr[onclick^="dossS("] td:first-child b')].map(b => b.innerText.trim());
    }
    out.text = document.body.innerText;
    return out;
  });
  for (const [st, bucket] of VOCAB) {
    const id = "PR5-" + VOCAB.findIndex(v => v[0] === st);
    for (const f of ["Live path", "Exam road", "Retired"]) {
      const inF = (seen[f] || []).includes(id);
      if (f === bucket && !inF) fail("PR5", `${st} must list under "${bucket}" (testing spec ladder) — absent`);
      if (f !== bucket && inF) fail("PR5", `${st} listed under "${f}" — belongs under "${bucket}" (E5: HOLDING_AT_T1-class misfile)`);
    }
  }
  const total = (seen.All || []).length, parts = ["Live path","Exam road","Retired","Unmapped"].reduce((a,f)=>a+((seen[f]||[]).length),0);
  if (total !== parts) fail("PR5", `filters are not a partition: All=${total}, buckets sum to ${parts}`);
  if (!(seen.Unmapped || []).includes("PR5-X")) fail("PR5", `a state outside the enum (ZZZ_NEW_STATE) is not surfaced under a visible Unmapped bucket`);
  if (!seen.text.includes("not in the tester")) fail("PR5", `the unmapped chip does not say the state is outside the tester's vocabulary`);
}

// PR6 VAULT (ruling B1, CR-029) - the constitution renders the vault. With L.vault served, the
// ARCH-06 folder must list every emitted section, opening one must show its own title and its
// citations, and the findings must state the measured totals. With L.vault absent the page must
// say so in words and throw nothing (PR2 covers the throw). Plant: --plant-vault.
async function pr6(page){
  if (!baseL.vault || !Array.isArray(baseL.vault.sections) || !baseL.vault.sections.length) { fail("PR6", "base ledger carries no vault - emit one first"); return; }
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('const'); } catch(e){} });
  await settle(page);
  const want = baseL.vault.sections.map(s => "§" + s.n + " ");
  const r = await page.evaluate(async () => {
    const files = [...document.querySelectorAll('.vfile')].map(e => e.innerText.trim());
    let opened = null; try { vopen('S46'); await new Promise(r => setTimeout(r, 1500)); opened = document.body.innerText; } catch (e) { opened = 'THREW ' + e.message; }
    return { files, opened, text: document.body.innerText };
  });
  const missing = want.filter(w => !r.files.some(f => f.startsWith(w)));
  if (missing.length) fail("PR6", `${missing.length} of ${want.length} emitted sections missing from the ARCH-06 folder (e.g. ${missing.slice(0,3).join(", ").trim()})`);
  const s46 = baseL.vault.sections.find(s => s.n === 46);
  if (s46 && !r.opened.includes(s46.title)) fail("PR6", `opening §46 did not show its emitted title "${s46.title}"`);
  if (s46 && !r.opened.includes(`Cited by ${s46.cited_by} note`)) fail("PR6", `§46 must state its emitted cited_by (${s46.cited_by})`);
  if (!r.text.includes(`${baseL.vault.sections.length} canonical ARCH-06 sections`)) fail("PR6", "findings do not state the emitted section count");
  // CR-029 body route (signed): the note body is shown VERBATIM from the vault. "46.3 REGISTRATION"
  // is a heading in the real S46 note; a broken route must say so, never show a fixture body.
  if (s46 && !r.opened.includes("46.3 REGISTRATION") && !r.opened.includes("refused or could not find")) fail("PR6-body", "neither the vault body nor an honest refusal is on screen after opening §46");
  if (s46 && !r.opened.includes("46.3 REGISTRATION")) fail("PR6-body", "the body route did not deliver the S46 note (the page states the refusal, but the route is broken)");
  const L2 = JSON.parse(JSON.stringify(baseL)); delete L2.vault; serve(L2);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('const'); } catch(e){} });
  await settle(page);
  const t2 = await page.evaluate(() => document.body.innerText);
  if (!t2.includes("L.vault is not emitted this tick")) fail("PR6", "vault absent from the emit but the page does not say so");
  if (t2.includes("canonical ARCH-06 sections")) fail("PR6", "vault absent from the emit but the findings still claim measured totals");
}

// PR7 KEYING (CR-029 signed: the curated layer is KEPT, keyed). Every `sec` on a curated clause
// must be a section the served vault carries, the findings must name the unkeyed clauses in
// words, and a key to nothing must be reported as a gap. Plant: --plant-key.
async function pr7(page){
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('const'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => ({ keys: CL9.map(c => [c.id, c.sec, c.rec || null]), text: document.body.innerText }));
  const canon = new Set((baseL.vault.sections || []).map(s => s.n));
  for (const [id, sec] of r.keys) if (typeof sec === "number" && !canon.has(sec)) {
    fail("PR7", `${id} keyed to §${sec}, which the vault does not carry`);
    if (!r.text.includes("keyed to a section the vault does not carry")) fail("PR7", "and the findings do not say so");
  }
  const none = r.keys.filter(([, sec, rec]) => typeof sec !== "number" && !rec).map(([id]) => id);
  for (const id of none) if (!r.text.includes(id + " ")) fail("PR7", `${id} rests on no record and the findings do not name it`);
  if (!r.text.includes("curated clauses summarise an ARCH-06 section")) fail("PR7", "the keyed count is not stated in words");
}

// PR8 WALK (B3). The drift section must state the served walk counts in words, name every section
// the walk says has no repo artefact, and never claim the walk when it is absent. Plant: --plant-walk.
async function pr8(page){
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  // the drift panel lives on HOME inside the desk panel (panelTog) - measured 2026-09-18, first PR8 draft read the wrong page
  await page.evaluate(() => { try { nav('home'); if(!EXPANDR[PG]) panelTog(); } catch(e){} });
  await settle(page);
  const t = await page.evaluate(() => document.body.innerText);
  const W = (baseL.vault.sections || []).filter(s => s.state);
  const n = k => W.filter(s => s.state === k).length;
  const want = `${W.length} ARCH-06 sections measured against the repo: ${n("implemented and pinned")} implemented and pinned`;
  if (!t.includes(want)) fail("PR8", `drift section does not state the served walk ("${want}")`);
  for (const s of W.filter(s => s.state === "no repo artefact cites it")) if (!t.includes("§" + s.n + " " + s.title)) fail("PR8", `§${s.n} has no repo artefact and the drift section does not name it`);
  const L2 = JSON.parse(JSON.stringify(baseL)); delete L2.vault; serve(L2);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('home'); if(!EXPANDR[PG]) panelTog(); } catch(e){} });
  await settle(page);
  const t2 = await page.evaluate(() => document.body.innerText);
  if (!t2.includes("not emitted this tick")) fail("PR8", "vault absent but the drift section does not say the walk is not emitted");
  if (t2.includes("sections measured against the repo")) fail("PR8", "vault absent but the drift section still claims a walk");
}

// PR9 APPROVAL (B4). A PROPOSED CR served as an inbox row must become a card with its TODAY / IF SIGNED
// text; approving it must file a receipt whose payload names the CR, and must never claim a merge.
// Plant: --plant-merge.
async function pr9(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.inbox = [{ t: "CR-901 " + String.fromCharCode(183) + " the widget key", st: "unread", s1: "Awaiting your signature", s2: "TODAY: the contract as it stands - unsigned", s3: "IF SIGNED: New top-level key widget {a, b}" }].concat(L.inbox || []);
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { localStorage.removeItem('apexsigned'); } catch(e){} try { nav('rules'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => {
    const before = document.body.innerText;
    let toast = "", what = "", err = null;
    try { apprR(0, null); toast = document.getElementById("mom").textContent; what = RCP[0] ? RCP[0].what : ""; } catch (e) { err = e.message; }
    return { before, toast, what, err, after: document.body.innerText };
  });
  if (!r.before.includes("AWAITING YOUR SIGNATURE " + String.fromCharCode(183) + " CR-901")) fail("PR9", "the served PROPOSED CR did not become an approval card");
  if (!r.before.includes("New top-level key widget")) fail("PR9", "the IF SIGNED text is not on the card");
  if (r.err) fail("PR9", "apprR threw: " + r.err);
  if (!/^Ratified CR-901/.test(r.what)) fail("PR9", `approval did not file a receipt naming the CR (got "${r.what.slice(0,40)}")`);
  if (/merged into/i.test(r.toast)) fail("PR9", "the approval toast claims a merge (B-044)");
  if (!/nothing is merged/i.test(r.toast)) fail("PR9", "the approval toast does not say nothing is merged");
  if (!r.after.includes("SIGNATURE FILED")) fail("PR9", "the card does not show the filed signature");
  await page.evaluate(() => { try { localStorage.removeItem('apexsigned'); } catch(e){} });
}

// PR10 REGISTER (E4). With a key deleted from the emit, the run-room register must name it under
// "Keys not emitted this tick". Plant: --plant-register.
async function pr10(page){
  const L = JSON.parse(JSON.stringify(baseL)); delete L.money; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('ops'); } catch(e){} });
  await settle(page);
  const t = await page.evaluate(() => document.body.innerText);
  const m = /Keys not emitted this tick\s*\n([^\n]*)/.exec(t);
  if (!m) fail("PR10", "the register row for keys not emitted is missing");
  else if (!/\bmoney\b/.test(m[1])) fail("PR10", `money deleted from the emit but the register reads "${m[1].slice(0,80)}"`);
}
// PR11 DESK ROUTES (E3). The desk panel's money tile navigates to the money page.
async function pr11(page){
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  const r = await page.evaluate(() => { try { nav('home'); const el = document.querySelector('.hero .n'); if (!el) return 'no tile'; el.click(); return PG; } catch(e) { return 'THREW ' + e.message; } });
  if (r !== "gaps") fail("PR11", `the money tile did not route to the money page (landed on "${r}")`);
}

// PR12 RUN ROOM (C1, CR-031). Served L.runs must drive the chips and the history: VERIFIED for the verified
// run, EXECUTING for the executing one, a state outside the lifecycle shown as its own visible words, the
// executor note and the receipt id on screen, the context packet reading L.runs.map, and opening the packet
// never advancing a command; verified->failed must move the chip; with runs deleted the absence is stated.
// Plant: --plant-runs.
async function pr12(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.runs = { store: "present", count: 3, executor: { alive: true, pid: 1, state: "idle", run_id: null, note: "idle " + String.fromCharCode(183) + " alive (heartbeat within 15s)" },
    recent: [
      { id: "run-inp-0777", cmd: "CMD-001", topic: "run.screen", title: "Run the daily screen", input_id: "inp-0777", nonce: "n1", state: "verified", t: "2026-09-19T12:00:00", detail: "artefact witnessed: data/prospecting/screen_buckets.json", dur_s: 38.2, rc: 0, artefact: "x", receipt: "rcp:abc123def456", sim: false },
      { id: "run-inp-0778", cmd: "CMD-003", topic: "run.backtest", title: "Backtest sweep", input_id: "inp-0778", nonce: "n2", state: "executing", t: "x", detail: "argv: run_specifications.py", dur_s: null, rc: null, artefact: null, receipt: null, sim: false },
      { id: "run-inp-0779", cmd: "CMD-002", topic: "run.datapull", title: "Pull market data", input_id: "inp-0779", nonce: "n3", state: "zzz_new_state", t: "x", detail: "?", dur_s: null, rc: null, artefact: null, receipt: null, sim: false } ],
    map: { "CMD-001": { title: "Run the daily screen", topic: "run.screen", runs: "python scripts/run_prospecting.py --as-of <today>", artefact: "data/prospecting/screen_buckets.json", timeout_s: 600, refused: null, note: "n" } } };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { localStorage.removeItem('apexopsig'); OPSIG = {}; nav('ops'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => {
    const chip = id => { const e = document.querySelector(`[data-opst="${id}"]`); return e ? e.textContent : null; };
    let ctx = ""; try { opRun('CMD-001'); opRun('CMD-001'); ctx = document.getElementById('srco').innerText; opSet('CMD-001', 0); document.getElementById('srco').classList.remove('show'); } catch(e) { ctx = "THREW " + e.message; }
    return { c1: chip('CMD-001'), c3: chip('CMD-003'), c2: chip('CMD-002'), text: document.body.innerText, ctx, opst: Object.values(OPST).every(v => v <= 1), runs: RUNS.length };
  });
  if (r.c1 !== "VERIFIED (last run)") fail("PR12", `CMD-001 chip reads "${r.c1}" with a verified run served`);
  if (r.c3 !== "EXECUTING (last run)") fail("PR12", `CMD-003 chip reads "${r.c3}" with an executing run served`);
  if (!/not in the lifecycle: zzz_new_state/.test(r.c2 || "")) fail("PR12", `a state outside the lifecycle is not surfaced in words (chip: "${r.c2}")`);
  if (!r.text.includes("run-inp-0777")) fail("PR12", "the verified run is not in the run history");
  if (!r.text.includes("rcp:abc123def456")) fail("PR12", "the run's receipt id is not on screen");
  if (!r.text.includes("alive (heartbeat within 15s)")) fail("PR12", "the executor note is not on screen");
  if (!r.ctx.includes("run_prospecting.py")) fail("PR12", "the context packet does not show what would run (L.runs.map)");
  if (!r.opst) fail("PR12", "opening the context packet advanced a command past REQUESTED");
  if (r.runs !== 3) fail("PR12", `RUNS holds ${r.runs} rows for 3 served`);
  L.runs.recent[0].state = "failed"; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('ops'); } catch(e){} });
  await settle(page);
  const c1b = await page.evaluate(() => { const e = document.querySelector('[data-opst="CMD-001"]'); return e ? e.textContent : null; });
  if (c1b !== "FAILED (last run)") fail("PR12", `chip insensitive to its source: verified->failed reads "${c1b}"`);
  delete L.runs; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('ops'); } catch(e){} });
  await settle(page);
  const t2 = await page.evaluate(() => document.body.innerText);
  if (!t2.includes("No runs on record")) fail("PR12", "with L.runs absent the run history does not state the absence");
  if (t2.includes("run-inp-0777")) fail("PR12", "a run survived the deletion of L.runs (fixture backfill)");
}

// PR13 PLAN (B-036, CR-033). A served SIGNED plan must be read back on the money page: the plan row
// names it, the dial shows its deposit, the certain road is the emitter's figure; a served EXPIRED plan
// must say so; with plan deleted the absence is stated. Plant: --plant-plan.
async function pr13(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.plan = { state: "signed", id: "inp-0042", signed_at: "x", valid_until: "2100-01-01T00:00:00Z", deposit_gbp_month: 1600,
             appetite: "careful", use_frac: 0.5, stop_dd: 0.05, slots: 2, basis: "b", sim: false, note: "plan inp-0042 in force until 2100",
             refused: [], caps: [{ cls: "crypto (1 at gate)", st: "not-viable", ceiling: 1000, may_use: 0 }], road_months_certain: 57,
             consumers: "read by the money page" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { PLAN_EDITED = false; nav('gaps'); } catch(e){} });
  await settle(page);
  const t = await page.evaluate(() => ({ text: document.body.innerText, dep: DEP, app: APP }));
  if (!t.text.includes("SIGNED inp-0042")) fail("PR13", "a served signed plan is not named on the money page");
  if (t.dep !== 1600 || t.app !== "careful") fail("PR13", `the dial did not follow the signed plan (DEP=${t.dep}, APP=${t.app})`);
  if (!/57 mo/.test(t.text)) fail("PR13", "the certain road does not read the emitter's road_months_certain");
  if (!t.text.includes("Re-sign this plan")) fail("PR13", "the button does not say the dials show the signed plan");
  L.plan.state = "expired"; L.plan.note = "plan inp-0042 EXPIRED at 2026-09-01 — fail closed"; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { PLAN_EDITED = false; nav('gaps'); } catch(e){} });
  await settle(page);
  const t2 = await page.evaluate(() => document.body.innerText);
  if (!t2.includes("EXPIRED")) fail("PR13", "an expired plan is not shown as expired");
  if (t2.includes("SIGNED inp-0042")) fail("PR13", "an expired plan still reads SIGNED");
  delete L.plan; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('gaps'); } catch(e){} });
  await settle(page);
  const t3 = await page.evaluate(() => document.body.innerText);
  if (!t3.includes("L.plan not emitted this tick")) fail("PR13", "with L.plan absent the page does not state it");
  if (t3.includes("inp-0042")) fail("PR13", "a plan survived the deletion of L.plan");
}

// PR14 STOP-OUTS (A3b, CR-034). Served L.stopouts must drive the kill board: a measured leg's room, limit
// and source; an unmeasured leg's counts; a breached leg BREACHED; with the key deleted the absence stated.
// Plant: --plant-stopout.
async function pr14(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.stopouts = [
    { sid: "S-PR14-M", cls: "crypto", status: "measured", n_steps: 300, n_informative: 120, dd_now_pct: 1.5, limit_pct: 8.5, room_pct: 7.0, bars_to_loss: 40, tuw_limit_bars: 160, source: "bootstrap", basis: "R-CL-16 limit 8.50% (bootstrap)", paper: true },
    { sid: "S-PR14-U", cls: "equity", status: "unmeasured", n_steps: 40, n_informative: 3, dd_now_pct: 0.2, limit_pct: null, room_pct: null, bars_to_loss: null, tuw_limit_bars: null, source: null, basis: "3 informative of 40 steps - below the ruled 30-observation floor", paper: true },
    { sid: "S-PR14-B", cls: "fx", status: "measured", n_steps: 300, n_informative: 200, dd_now_pct: 9.0, limit_pct: 8.0, room_pct: -1.0, bars_to_loss: 30, tuw_limit_bars: 120, source: "closed_form", basis: "R-CL-16 limit 8.00%", paper: true } ];
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('gaps'); } catch(e){} });
  await settle(page);
  const t = await page.evaluate(() => document.body.innerText);
  if (!t.includes("S-PR14-M") || !t.includes("7.00% of room")) fail("PR14", "a measured leg's room is not on the kill board");
  if (!t.includes("limit 8.50% (bootstrap)")) fail("PR14", "the measured leg's limit and source are not shown");
  if (!t.includes("S-PR14-U") || !t.includes("not measurable yet") || !t.includes("3 informative of 40 steps")) fail("PR14", "an unmeasured leg does not show its counts");
  if (!t.includes("BREACHED by 1.00%")) fail("PR14", "a breached leg is not marked BREACHED");
  L.stopouts[0].room_pct = 2.25; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('gaps'); } catch(e){} });
  await settle(page);
  const t2 = await page.evaluate(() => document.body.innerText);
  if (!t2.includes("2.25% of room") || t2.includes("7.00% of room")) fail("PR14", "the room is insensitive to its source");
  delete L.stopouts; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('gaps'); } catch(e){} });
  await settle(page);
  const t3 = await page.evaluate(() => document.body.innerText);
  if (!t3.includes("L.stopouts not emitted this tick")) fail("PR14", "with L.stopouts absent the board does not state it");
  if (t3.includes("S-PR14-M")) fail("PR14", "a leg survived the deletion of L.stopouts");
}

// PR15 DEPTH (D1, B-066). On the constitution page, opening a clause at Plain and at Everything must show
// different explanations (why / alt / enf), each the clause's own string for that depth. Plant: --plant-depth.
async function pr15(page){
  serve(baseL);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('const'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => {
    const c = CL9[0];
    const out = {};
    for (const d of [0, 3]) { klvSet(d); const h = cl9card(c); out[d] = { why: h.includes(c.why[d]), notOther: !h.includes(c.why[3 - d]), enf: h.includes(c.enf[d]) }; }
    klvSet(1);
    return out;
  });
  if (!(r[0].why && r[0].notOther && r[0].enf)) fail("PR15", "at Plain the card does not show the Plain explanations (or shows the Everything ones)");
  if (!(r[3].why && r[3].notOther && r[3].enf)) fail("PR15", "at Everything the card does not show the Everything explanations (or shows the Plain ones)");
}

// PR16 LESSONS (D2, CR-035). A served L.lessons must drive the strategy LEARN: the record's own lessons on
// screen; an unkeyed strategy told so; with the key deleted the absence stated. Plant: --plant-lessons.
async function pr16(page){
  const L = JSON.parse(JSON.stringify(baseL));
  const sid = (L.strategies && L.strategies[0]) ? L.strategies[0].id : "S-PR16";
  L.lessons = { count: 2, window: "w", causes: { data_revision: 2 }, note: "n",
    strategies: { [sid]: { n: 2, unresolved: 2, recent: [{ id: "l1", date: "2026-09-18", cause: "data_revision", statement: "PR16 planted lesson: one signal flipped", route: null, resolved: false }] } } };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('strat'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate((sid) => { learnRec(null, 'strategy', sid); const a = document.getElementById('srco').innerText; learnRec(null, 'strategy', 'S-PR16-NONE'); const b = document.getElementById('srco').innerText; return { a, b }; }, sid);
  if (!r.a.includes("PR16 planted lesson")) fail("PR16", "a strategy LEARN does not show the lesson keyed to it from L.lessons");
  if (!r.a.includes("2 lessons")) fail("PR16", "the lesson count is not on screen");
  if (!r.b.includes("No lesson is keyed to S-PR16-NONE")) fail("PR16", "an unkeyed strategy is not told so");
  delete L.lessons; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('strat'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate((sid) => { learnRec(null, 'strategy', sid); return document.getElementById('srco').innerText; }, sid);
  if (!c.includes("not emitted this tick")) fail("PR16", "with L.lessons absent the LEARN does not state it");
}

// PR17 PROBES (C5, CR-036). A served L.probes must drive the crew tiles: a RED lens renders down with the
// failing component's words on the tile; with the key deleted every crew reads not reporting. Plant: --plant-probes.
async function pr17(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.probes = { day: "2026-09-19", crews: { LO: [["correct", "dn", "PR17 planted RED: Screen-on-touch gate"]], MA: [["alive", "ok", "g"]], PR: [["alive", "ok", "g"]], HE: [["all lenses", "ng", "no receipt"]] }, note: "n" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('crew'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!r.includes("correct <b>\u2717</b>")) fail("PR17", "a RED lens does not render down on the crew page");
  if (!r.includes("PR17 planted RED: Screen-on-touch gate")) fail("PR17", "the failing component's words are not on the tile");
  if (!r.includes("all lenses <b>\u2014</b>")) fail("PR17", "a crew with no receipt does not read not graded");
  delete L.probes; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('crew'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("not reporting <b>\u2014</b>")) fail("PR17", "with L.probes absent the tile does not state it");
}

// PR18 POSTS (C6, CR-037). A served L.posts must drive the feed: the post's words and its stamp VERBATIM;
// an absent ledger names its crew; with the key deleted the absence is stated. Plant: --plant-posts.
async function pr18(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.posts = { posts: [{ w: "MA", t: "2026-09-18 19:50", tx: "PR18 planted post: S-PR18 G1 FAILED", why: "w", src: "data/loop_state/bg_failures.jsonl" }], absent: ["LO"], note: "n" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('feed'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!r.includes("PR18 planted post: S-PR18 G1 FAILED")) fail("PR18", "the served post is not on the feed");
  if (!r.includes("By Make \u00b7 2026-09-18 19:50")) fail("PR18", "the post's stamp is not the row's own, verbatim");
  if (!r.includes("No post from Look")) fail("PR18", "a crew whose ledger is absent is not named");
  delete L.posts; serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('feed'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("L.posts not emitted this tick")) fail("PR18", "with L.posts absent the feed does not state it");
}

// PR19 CHECK RUNNER (C2, CR-039). Served L.probes.components drives the crew report cards; clicking "Run a
// check now" STAGES a packet (files nothing); clicking its Sign files ONE command envelope carrying the
// component as a bounded argument; nothing claims a pass. Plant: --plant-check.
async function pr19(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.probes = { day: "2026-09-19", crews: { LO: [["correct","ok","g"]], MA: [["correct","ok","g"]], PR: [["correct","dn","x"]], HE: [["correct","ok","g"]] },
    components: { LO: [[1,"Universe graph & snapshots","fine",null,5]], MA: [[17,"Data gate","watch","PRODUCTIVE",3]], PR: [[34,"T0 parity runner","failing","CORRECT",4]], HE: [[50,"Harness itself","fine",null,9]] }, note: "n" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('crew'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => {
    const h = document.getElementById('main').innerHTML;
    const n0 = RCP.length;
    const b = [...document.querySelectorAll('button')].find(x => x.textContent.trim() === 'Run a check now' && /component:'34'/.test(x.getAttribute('onclick') || ''));
    if (!b) return { h, nobtn: true };
    b.click();
    const ctx = document.getElementById('srco').innerText;
    const staged = RCP.length === n0;
    const sb = [...document.getElementById('srco').querySelectorAll('button')].find(x => /Sign/.test(x.textContent));
    if (!sb) return { h, ctx, staged, nosign: true };
    sb.click();
    let env = null; try { env = JSON.parse(RCP[0].payload); } catch(e) {}
    return { h, ctx, staged, env, n: RCP.length - n0 };
  });
  if (!r.h.includes("34 \u00b7 T0 parity runner") || !r.h.includes("failing \u00b7 correct")) fail("PR19", "the report cards do not show the served component and its word");
  if (r.nobtn) { fail("PR19", "the PR card has no Run-a-check button"); return; }
  if (!r.staged || !String(r.ctx || "").includes("component = 34")) fail("PR19", "clicking Run a check now did not stage a context packet naming the argument (or it filed a receipt)");
  if (r.nosign) { fail("PR19", "the context packet has no Sign button"); return; }
  if (!(r.n === 1 && r.env && r.env.cmd === "CMD-007" && r.env.args && r.env.args.component === "34")) fail("PR19", "the signature did not file one envelope carrying the component argument");
  await settle(page);
}

// PR20 INBOX STATE (C11, CR-040). A served L.inboxState drives an item's state on the page; marking an item
// files ONE signed preference record (kind inbox_state) to the bridge; with the key deleted the device memory
// stands in. Plant: --plant-inbox.
async function pr20(page){
  const L = JSON.parse(JSON.stringify(baseL));
  const it = (L.inbox || [])[0];
  if (!it) { fail("PR20", "no inbox item served"); return; }
  const key = String(it.t).slice(0, 120);
  L.inboxState = { store: "present", count: 1, keys: 1, states: {}, refused: [], note: "n" };
  L.inboxState.states[key] = { st: "archived", id: "inp-pr20", at: "2026-09-19T10:00:00Z", sim: false };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { localStorage.clear(); nav('home'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate((key) => {
    const it = (L.inbox || [])[0];
    const before = inboxState(it);
    const n0 = RCP.length;
    inboxSet(it.t, 'read');
    let env = null; try { env = JSON.parse(RCP[0].payload); } catch(e) {}
    return { before, n: RCP.length - n0, obj: RCP[0].object, env, after: inboxState(it) };
  }, key);
  if (r.before !== "archived") fail("PR20", `the served ledger state does not drive the item (reads "${r.before}")`);
  if (!(r.n === 1 && r.obj === "preference" && r.env && r.env.kind === "inbox_state" && r.env.st === "read" && r.env.key === key)) fail("PR20", "marking an item did not file one signed inbox_state preference record");
  if (r.after !== "archived") fail("PR20", "the device memory overrode the served ledger state before the ledger echoed");
  await settle(page);
}

// PR21 LEARNER CARDS (C3, CR-041). A served L.learnerCards drives the report cards: a failing answer is a cross
// with the estate's word, an unmeasured answer is a dash and never a tick, the heavy-run day is printed, a spec
// learner no analyzer covers is named; with the key deleted the shelf states it. Plant: --plant-learners.
async function pr21(page){
  const L = JSON.parse(JSON.stringify(baseL));
  const A = (st, d) => ({ st, detail: d || "d", on: "2026-09-13" });
  L.learnerCards = { day: "2026-09-13", cadence: "c", questions: L.lq, cards: [
    { key: "creation", label: "the creation loop's learners", crew: "MA", spec_learners: ["tier budget (R-CL-14)"], day: "2026-09-13", word: "failing", measured: 2, unmeasured: 3,
      answers: { improving: A("unmeasured", "no receipt on 2026-09-13: the analyzer does not name this question"), disciplined: A("unmeasured"), not_overfitting: A("unmeasured"), not_frozen: A("fine"), forgets_correctly: A("failing", "PR21 planted RED: exact-spec re-asks") } },
    { key: "tester", label: "the tester's learner", crew: "PR", spec_learners: ["tester channel authority"], day: "2026-09-13", word: "fine", measured: 1, unmeasured: 4,
      answers: { improving: A("unmeasured"), disciplined: A("fine"), not_overfitting: A("unmeasured"), not_frozen: A("unmeasured"), forgets_correctly: A("unmeasured") } } ],
    unmeasured_learners: [{ name: "goal contract versions", why: "no analyzer measures this learner" }], note: "n" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('parts'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    let g = h.slice(h.indexOf('grid-template-columns:1fr repeat(5,30px)')); g = g.slice(0, g.indexOf('</div>'));
    const n = re => (g.match(re) || []).length; const rr = lrnRows();
    return { cross: n(/>\u2717<\/span>/g) === 1 && g.includes("forgets correctly: failing"), word: h.includes("1 failing"),
             dash: n(/>\u2014<\/span>/g) === 7 && n(/>\u2713<\/span>/g) === 2 && g.includes("improving: unmeasured"),
             rows: rr.includes("\u2717 forgets correctly") && rr.includes(">failing<") && rr.includes("\u2014 improving") && !rr.includes("\u2713 improving"),
             day: h.includes("measured 2026-09-13"), un: h.includes("goal contract versions") && h.includes("no analyzer"), badge: lrnBadge(), tone: lrnTone() }; });
  if (!r.cross || !r.word) fail("PR21", "a failing answer does not draw one cross named in its title, counted by the shelf word");
  if (!r.dash) fail("PR21", "an unmeasured answer does not draw a dash (or a tick is drawn where nothing was measured)");
  if (!r.rows) fail("PR21", "the row shelf does not print each answer's glyph beside its question with the estate's word");
  if (!r.day) fail("PR21", "the card does not print its heavy-run day");
  if (!r.un) fail("PR21", "a spec learner with no analyzer is not named");
  if (!(String(r.badge).includes("1 failing") && String(r.badge).includes("7 unmeasured") && r.tone === "dn")) fail("PR21", `the badge does not count the cards (reads "${r.badge}" / ${r.tone})`);
  delete L.learnerCards;
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('parts'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("L.learnerCards not emitted this tick")) fail("PR21", "with L.learnerCards absent the shelf does not state it");
  await settle(page);
}

// PR22 FAILURE LEARNING (C9, CR-042). A served L.failureLearning drives the strategies-page shelf: the status
// word as emitted, the effect text verbatim, absent stores named; with the key deleted the shelf states it.
// Plant: --plant-fl.
async function pr22(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.failureLearning = { on: "2026-09-19", counts: { learned: 1, recorded_only: 1, waiting: 1 }, absent: ["frontier"], note: "n", lines: [
    { loop: "creation", crew: "MA", key: "allocator", failed: "5 arm(s) with 1000+ looks and no find", response: "their index is depleted", effect: "finds per look: focus 16/8,912 vs shadow 0/104,666", status: "learned", src: "data/loop_state/bg_hunt_allocation.jsonl", on: "2026-09-19" },
    { loop: "testing", crew: "PR", key: "lessons", failed: "949 lessons filed", response: "the router named a route on 1; resolved set on 0", effect: "PR22 planted: nothing closes on this ledger", status: "recorded_only", src: "data/forward/lessons.jsonl", on: "2026-09-18" },
    { loop: "creation", crew: "MA", key: "tier_budget", failed: "survival counts accrue", response: "re-ruled only at a boundary", effect: "first re-rule this ledger can see: 2026-10-01", status: "waiting", src: "data/loop_state/bg_hunt_allocation.jsonl", on: "2026-09-19" } ] };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('strat'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    return { rec: h.includes(">recorded only<") && h.includes("PR22 planted: nothing closes on this ledger"),
             lw: h.includes(">learned<") && h.includes("focus 16/8,912") && h.includes(">waiting<") && h.includes("2026-10-01"),
             badge: h.includes("1 learned \u00b7 1 recorded only \u00b7 1 waiting"), ab: h.includes("Stores absent") && h.includes("frontier") }; });
  if (!r.rec) fail("PR22", "a recorded-only failure does not print the emitted status word with its effect text");
  if (!r.lw) fail("PR22", "learned and waiting lines do not carry their measured effect and date");
  if (!r.badge) fail("PR22", "the shelf badge does not count the emitted statuses");
  if (!r.ab) fail("PR22", "an absent store is not named");
  delete L.failureLearning;
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { nav('strat'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("L.failureLearning not emitted this tick")) fail("PR22", "with L.failureLearning absent the shelf does not state it");
  await settle(page);
}

// PR23 CREW ACTIVITY (C10, CR-043). A served L.crewActivity drives the crew page: each crew's figures with their
// labels, the newest log row's own stamp and repeat count, the activity label from the served counts, the incident
// card, the drill line (the receipt's words, no timing), the quarantine line, a dated boundary; a crew with no
// store says so; the family lens prints L.status; with the key deleted every crew row states it. Plant: --plant-crew.
async function pr23(page){
  const L = JSON.parse(JSON.stringify(baseL));
  const days = ["2026-09-13","2026-09-14","2026-09-15","2026-09-16","2026-09-17","2026-09-18","2026-09-19","2026-09-20"];
  L.crewActivity = { on: "2026-09-20", absent: ["MA"], note: "n",
    crews: { LO: { stats: [["17", "looks recorded 2026-09-20", "data/prospecting/fabric_ledger.jsonl"]],
                   log: [["2026-09-18", "LOOK \u00b7 PR23 planted log row", "data/prospecting/fabric_ledger.jsonl", 3]],
                   activity: { days, counts: [1,2,3,4,5,6,7,8], unit: "rows per day", newest: "2026-09-20", undated: 0, src: "data/prospecting/fabric_ledger.jsonl" }, absent: [] },
             PR: { stats: [], log: [], activity: null, absent: ["tester progress (cycles, intake)"] },
             HE: { stats: [["9", "receipts graded 2026-09-20", "data/health/full_assurance_report.json"]], log: [], activity: null, absent: [] } },
    incident: { last: "2026-09-18 \u00b7 AMBER WATCH.funnel_creation \u00b7 PR23 planted alarm", alarms: 2, src: "data/health/harness_ledger.jsonl", last_start: "2026-09-16T14:54:39 loop_tester: STARTED headless", start_src: "data/health/daemon_starts.log" },
    drill: { on: "2026-09-20", outcome: "GREEN", detail: "PR23 planted drill detail", question: "Q17.C1.drill", count: 30, src: "data/health/harness_ledger.jsonl" },
    quarantine: { suites: 4, quarantined: ["q.suite"], rungs: { AMBER_ONLY: 3, QUARANTINED: 1 }, false_alarms: 2, src: "data/health/authority_ladder.json" },
    boundaries: [["HE", "heavy suites for every checker (weekly boundary)", "2026-09-27", "Sunday after the report"]] };
  L.status = "attention";
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('crew'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    return { stat: h.includes(">17<") && h.includes("looks recorded 2026-09-20") && h.includes("data/prospecting/fabric_ledger.jsonl"),
             log: h.includes("PR23 planted log row") && h.includes("<b>2026-09-18</b>") && h.includes("\u00d73"),
             act: h.includes("rows per day") && h.includes("2026-09-13 \u2192 2026-09-20") && h.includes("newest day 8 row(s)"),
             inc: h.includes("PR23 planted alarm") && h.includes("2 alarm(s) on the ledger") && h.includes("2026-09-16T14:54:39"),
             drill: h.includes("PR23 planted drill detail") && h.includes("30 drill receipt(s)") && h.includes("no store records how fast a plant was caught") && !h.includes("caught in 41"),
             quar: h.includes("1 quarantined: q.suite") && h.includes("2 false alarm(s)"),
             bound: h.includes("next: heavy suites for every checker") && h.includes("<b>2026-09-27</b>"),
             miss: h.includes("no store readable for MA this tick") && h.includes("no figure served for PR") }; });
  for (const [k, msg] of [["stat", "a served figure does not render with its label and source"], ["log", "the newest log row does not print its own stamp and repeat count"],
       ["act", "the activity label does not state the served window and newest count"], ["inc", "the incident card is not the served alarm, count and daemon start"],
       ["drill", "the drill line is not the receipt's own words without a timing"], ["quar", "the quarantine line does not name the quarantined suite"],
       ["bound", "a dated boundary does not render"], ["miss", "a crew or part with no store does not say so"]]) if (!r[k]) fail("PR23", msg);
  await page.evaluate(() => { try { setLens('family'); nav('crew'); } catch(e){} });
  await settle(page);
  const f = await page.evaluate(() => document.getElementById('main').innerHTML.includes("<b>attention</b>"));
  if (!f) fail("PR23", "the family lens does not print the served status word");
  delete L.crewActivity;
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('crew'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("L.crewActivity not emitted this tick")) fail("PR23", "with L.crewActivity absent the crew rows do not state it");
  await page.evaluate(() => { try { setLens('owner'); } catch(e){} });
  await settle(page);
}

// PR24 PART COVERAGE (F3 / Q2, CR-044). A served L.partCoverage drives the parts page's coverage row: the counts per
// ladder as served, the per-crew counts, the unnamed names and the sources; an absent record reads not reporting,
// never zero; with the key deleted the row states it. Plant: --plant-cov.
async function pr24(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.partCoverage = { total: 388, tested: 280, named: 112, receipted: 3, unnamed: 276, unnamed_sample: ["alpha/base.py", "PR24 planted unnamed part"],
    per_crew: { Health: [91, 73, 54, 2], Make: [116, 86, 11, 0] }, matrix_rows: 70, day: "2026-09-20",
    src: { tested: "L.components", named: "data/health/capability_matrix.json", receipted: "data/health/harness_ledger.jsonl" }, note: "n" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('parts'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    return { counts: h.includes("Measurement coverage \u2014 388 parts") && h.includes("named by a graded capability 112") && h.includes("receipted by module on 2026-09-20 3") && h.includes("named by none 276"),
             crews: h.includes("Make 11/116") && h.includes("Health 54/91") && h.includes("PR24 planted unnamed part") && h.includes("data/health/capability_matrix.json") }; });
  if (!r.counts) fail("PR24", "the coverage row does not print the served counts per ladder");
  if (!r.crews) fail("PR24", "the coverage row does not print the served per-crew counts, the unnamed names and the sources");
  L.partCoverage = { total: 388, tested: 280, named: null, receipted: null, unnamed: null, unnamed_sample: [], per_crew: { Make: [116, 86, null, null] }, matrix_rows: null, day: null, src: {}, note: "capability matrix absent" };
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('parts'); } catch(e){} });
  await settle(page);
  const a = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    return h.includes("named by a graded capability not reporting") && h.includes("Make ?/116") && !h.includes("named by a graded capability 0"); });
  if (!a) fail("PR24", "an absent record does not read not reporting (or reads zero)");
  delete L.partCoverage;
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('parts'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!c.includes("L.partCoverage not emitted this tick")) fail("PR24", "with L.partCoverage absent the row does not state it");
  await settle(page);
}

// PR25 LEARNER MEASUREMENT COMMAND (F7, CMD-009, CR-045). The learners shelf's control STAGES the context packet
// from the served runner map and the signature files one arg-less envelope; the last run is read from L.runs;
// nothing toasts a measurement; with the runner absent from the map the row says so. Plant: --plant-measure.
async function pr25(page){
  const L = JSON.parse(JSON.stringify(baseL));
  L.runs = Object.assign({}, L.runs || {}, { recent: [{ id: "run-inp-pr25", cmd: "CMD-009", input_id: "inp-pr25", state: "verified", args: {}, receipt: "rcp:pr25" }],
    map: Object.assign({}, (L.runs && L.runs.map) || {}, { "CMD-009": { title: "Measure one learner, or all", topic: "run.learners", runs: "python scripts/run_learner_measurement.py --run-on <today> --loop <arg:loop>", artefact: "data/health/learner_measurements/learners_<today>.json", timeout_s: 600, refused: null, note: "PR25 planted note", args: null } }) });
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { localStorage.removeItem('apexopsig'); OPSIG = {}; setLens('owner'); nav('parts'); } catch(e){} });
  await settle(page);
  const r = await page.evaluate(() => { const h = document.getElementById('main').innerHTML;
    // the CONTROL's own handler must stage (a button rewired to a toast is the B-029 class - the plant): aim at the
    // rendered onclick, not at the staging function, which a rewired button never calls.
    // F19 (2026-09-28): this used to require the label "Measure the learners now" and an ARG-LESS
    // opCtx('CMD-009'). CMD-009 now carries a bounded loop, so the shelf stages `all` explicitly and the
    // card stages its own key. The handler check still aims at the RENDERED onclick, because a button
    // rewired to a toast never calls the staging function.
    const row = h.includes("Measure every learner now") && h.includes("runs python scripts/run_learner_measurement.py") && h.includes("VERIFIED \u00b7 run-inp-pr25")
      && /onclick="event\.stopPropagation\(\);opCtxArgs\('CMD-009',\{loop:'all'\},[^"]*\)">Measure every learner now</.test(h) && !/moment\('Measured/.test(h);
    const n0 = RCP.length; opCtxArgs('CMD-009', { loop: 'all' }, 'every learner'); const ctx = document.getElementById('srco').innerHTML;
    const staged = ctx.includes("CMD-009") && ctx.includes("PR25 planted note") && RCP.length === n0;
    opSignArgs('CMD-009', { loop: 'all' }); let e = null; try { e = JSON.parse(RCP[0].payload); } catch (x) {}
    const signed = RCP.length === n0 + 1 && e && e.cmd === "CMD-009" && e.nonce;
    const carries = !!(e && e.args && e.args.loop === 'all');
    document.getElementById('srco').classList.remove('show');
    return { row, staged, signed, carries }; });
  if (!r.row) fail("PR25", "the learners shelf does not carry the staging control with the served runner and last run");
  if (!r.staged) fail("PR25", "the control does not stage the executor's own packet, or files something before signature");
  if (!r.signed) fail("PR25", "the signature does not file one CMD-009 envelope");
  if (!r.carries) fail("PR25", "the CMD-009 envelope does not carry the loop it was staged with — a "
    + "one-loop measurement must not witness as though every learner had been measured (F19)");
  delete L.runs.map["CMD-009"];
  serve(L);
  await page.reload({ waitUntil: "load" });
  await page.evaluate(() => { try { setLens('owner'); nav('parts'); } catch(e){} });
  await settle(page);
  const c = await page.evaluate(() => document.getElementById('main').innerHTML);
  if (!(c.includes("runner map not emitted this tick") || c.includes("REFUSED by the executor"))) fail("PR25", "with the runner absent from the map the row does not say so");
  await settle(page);
}

// ---------- main ----------
(async () => {
  if (!(await waitUp())) { console.error("FAIL: bridge did not come up on port " + PORT); restore(); bridge.kill(); process.exit(1); }
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(`http://127.0.0.1:${PORT}/`, { waitUntil: "load" });
  await sleep(400);
  // PR1a (source half) — run once, before the page trials
  const uiSrc = fs.readFileSync(UI, "utf-8")
    .replace(/\/\*[\s\S]*?\*\//g, " ")      // block comments — the fix notes quote the literals
    .replace(/(^|[^:])\/\/.*/g, "$1 ");     // line comments (naive on purpose; a containment scan)
  for (const [lit, why] of FORBIDDEN_SRC)
    if (hasLit(uiSrc, lit)) fail("PR1a-src", `forbidden source pattern "${lit}" present (${why})`);
  const rng = mulberry32(SEED);
  try {
    await pr1(page, rng);
    await pr2(page);
    await pr3(page);
    await pr4(page);
    await pr5(page);
    await pr6(page);
    await pr7(page);
    await pr8(page);
    await pr9(page);
    await pr10(page);
    await pr11(page);
    await pr12(page);
    await pr13(page);
    await pr14(page);
    await pr15(page);
    await pr16(page);
    await pr17(page);
    await pr18(page);
    await pr19(page);
    await pr20(page);
    await pr21(page);
    await pr22(page);
    await pr23(page);
    await pr24(page);
    await pr25(page);
  } finally {
    await browser.close(); bridge.kill(); restore();
    try { fs.rmSync(scratch, { recursive: true, force: true }); } catch(e){}
  }
  if (failures.length) {
    const seen = new Set(); const shown = [];
    for (const f of failures) { const k = f.slice(0, 60); if (!seen.has(k)) { seen.add(k); shown.push(f); } }
    shown.slice(0, 25).forEach(f => console.log(f));
    console.log(`MC-RENDER RED — ${failures.length} violation(s) (${shown.length} distinct); replay from seed ${SEED}`);
    process.exit(1);
  }
  console.log(`MC-RENDER GREEN — seed ${SEED}, N=${N} PR1 trials, PR2 over ${Object.keys(baseL).length-1} keys x ${PAGES.length} pages, PR3 sensitivity, PR4 identity, PR5 vocab (${VOCAB.length} states + 1 unknown), PR6 vault (${(baseL.vault&&baseL.vault.sections||[]).length} sections), PR7 keying, PR8 walk, PR9 approval, PR10 register, PR11 desk routes, PR12 run room, PR13 plan, PR14 stop-outs, PR15 depth, PR16 lessons, PR17 probes, PR18 posts, PR19 check, PR20 inbox, PR21 learners, PR22 failure learning, PR23 crew activity, PR24 part coverage, PR25 learner measurement command`);
})().catch(e => { console.error("HARNESS ERROR:", e.message); restore(); bridge.kill(); process.exit(1); });
