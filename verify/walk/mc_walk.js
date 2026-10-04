// mc_walk.js — THE WALKER (F40; research/R-F40-walker.md, research/R-UPLIFT-walker.md).
//
// What it is: the standing gate that does on every page x lens what Hussain's walkthroughs of 2026-09-18 did
// by hand. Six checks, each read from the record, none of them a grade:
//
//   1 PROVENANCE   every number/date in rendered text traced to a served LEAF value (or a served count, or an
//                  identifier). An unsourced figure is a literal wearing a measurement's clothes.
//   2 TEMPORAL     the page is rendered twice - the base ledger, then a perturbed one SERVED through the
//                  bridge (numbers scaled, dates shifted, arrays grown, strings suffixed) and the page
//                  reloaded, so the LIVE-ADAPTER's fetch-time copies move too. A number that survives both,
//                  at the same site, is static: it cannot be reading the key it sits beside.
//   3 CONTROLS     every [onclick] classified by where its handler ENDS - resolved through the named
//                  function's own source (depth 2), so `gDo()` is judged by its body, not its name.
//   4 CLAIMS       numeric totals (N/N, 100%) and ruled whole-population words must sit beside a served count.
//   5 CONTRADICT   a containment phrase beside a ratio that breaches, and the converse (B-008's class).
//   6 HEADINGS     a heading whose subject (constitution, receipts, crew, money, ...) has no served value of
//                  its own domain in the section it heads - B-015's class, the fifth class mechanised.
//
// It LISTS; it never grades and never fixes. The census is the input to a page walk.
//
// Modes:
//   node verify/walk/mc_walk.js                 walk, compare to the baseline, RED on any NEW finding
//   node verify/walk/mc_walk.js --baseline      walk and WRITE the baseline (done once, deliberately)
//   node verify/walk/mc_walk.js --mc 8          Monte Carlo: N seeds of the perturbation; the clean finding
//                                               set must be IDENTICAL under every seed
//   node verify/walk/mc_walk.js --plant-<x>     one planted defect; the run MUST go RED (five plants)
//   node verify/walk/mc_walk.js --pages a,b     restrict the walk (default: all 20 pages)
//   node verify/walk/mc_walk.js --width 390     walk at a narrow viewport (F24's gate matrix)
//   node verify/walk/mc_walk.js --without a,b   DIAGNOSTIC: delete those top-level L keys before
//                                               walking, so a finding can be attributed to a key
//                                               CAUSALLY rather than by which page it sits on.
//                                               Writes nothing - not the census, not the baseline.
//   node verify/walk/mc_walk.js --dump f.json   DIAGNOSTIC: write the flattened finding set to a
//                                               file, for an external partition. Writes nothing else.
//
// Every --baseline also writes <baseline>.input.json: the key set and a digest of the L it was
// recorded against. A normal run REPORTS the drift against that record so a stale baseline names
// its own cause. It is evidence, never a verdict - the data changes daily and that is not a fault.
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");
const { chromium } = require("playwright");

const ROOT = path.join(__dirname, "..", "..");
const UI = path.join(ROOT, "ui", "apex_v107.html");
const BASE_L = path.join(ROOT, "state", "L.json");
const CENSUS_DIR = path.join(__dirname, "census");
const BASELINE_DIR = __dirname;
const PORT = process.env.WALK_PORT || "8801";

const provenance = require("./lib/provenance");
const temporal = require("./lib/temporal");
const controls = require("./lib/controls");
const claims = require("./lib/claims");
const contradictions = require("./lib/contradictions");
const headings = require("./lib/headings");
const verdictsLib = require("./lib/verdicts");
const { tokens, isIdentifier, skeleton, skelAt } = require("./lib/tokens");

const crypto = require("crypto");
const argv = process.argv.slice(2);
const has = f => argv.includes(f);
const val = (f, d) => { const i = argv.indexOf(f); return i > -1 ? argv[i + 1] : d; };
const WRITE_BASELINE = has("--baseline");
const MC = parseInt(val("--mc", "0"), 10) || 0;
const WIDTH = parseInt(val("--width", "1600"), 10);
// DIAGNOSTIC flags (2026-10-04). Both default to off and neither changes what the walk DECIDES.
// `--without` exists because a baseline goes stale by CAUSE, not site by site: L.json grew 59 -> 72
// keys after the 2026-09-30 baseline and the walk reported 348 new sites, which is far past any
// threshold at which a human review of a diff is real. Deleting the suspected keys and re-walking
// says which findings exist BECAUSE of them. Ablation can also ADD findings (an emptied section
// renders its own site), so the caller must partition three ways and not two.
const WITHOUT = (val("--without", "") || "").split(",").map(x => x.trim()).filter(Boolean);
const DUMP = val("--dump", "");
// One baseline per WIDTH: a narrow viewport renders different content, so a 390px walk compared against the
// wide baseline reports every wide-only finding as "no longer present" and says nothing (measured
// 2026-09-22: 1,500 of them). The default width keeps the original filename.
const BASELINE = path.join(BASELINE_DIR, WIDTH === 1600 ? "baseline.json" : "baseline-" + WIDTH + ".json");

// The record of what a baseline was recorded AGAINST (2026-10-04). Without it a stale baseline is
// unattributable: the served L is uncommitted and each emit overwrites it, so the input a baseline
// was taken from ceases to exist the next time the emitter runs. Measured that day: the walk went
// RED on 348 new sites, HEAD's L.json predated the baseline by a fortnight so a git diff was the
// wrong instrument, and ablation could account for only 18 of them.
const BASELINE_INPUT = BASELINE.replace(/\.json$/, "") + ".input.json";
const PLANTS = {
  date: has("--plant-literal-date"),
  static: has("--plant-static-number"),
  toast: has("--plant-toast"),
  claim: has("--plant-claim"),
  heading: has("--plant-heading"),
  overflow: has("--plant-overflow"),
  verdict: has("--plant-verdict"),
  stamp: has("--plant-stamp"),
};
const ANY_PLANT = Object.values(PLANTS).some(Boolean);

const ALL_PAGES = ["home", "trade", "chart", "ops", "feed", "rules", "crew", "gaps", "shadow", "parts",
                   "work", "strat", "look", "analytics", "edge", "data", "sharia", "const", "calendar", "settings"];
const PAGES = (val("--pages", "") || "").length ? val("--pages", "").split(",") : ALL_PAGES;
const LENSES = (val("--lenses", "") || "").length ? val("--lenses", "").split(",")
                                                 : ["owner", "engineer", "scholar", "investor", "family"];
const SEP = " :: ";
// The identity a numeric finding CARRIES, appended to its display text. Double-spaced around the marker so
// it cannot collide with the single-spaced " · " the pages render inside their own copy.
const SITE = "  ·  #";

// ---------------------------------------------------------------- plants
let uiBackup = null;
function plant() {
  if (!ANY_PLANT) return;
  uiBackup = fs.readFileSync(UI, "utf-8");
  let s = uiBackup;
  const apply = (from, to, what) => {
    if (!s.includes(from)) { console.error("FAIL: plant anchor absent (" + what + ")"); restore(); process.exit(1); }
    s = s.replace(from, to);
  };
  // Each plant re-introduces a defect class the register recorded, at a site this walk visits.
  if (PLANTS.date) apply("${habitChip('crew')}",
    "${habitChip('crew')}<div class=\"gh\">Last full check 2026-09-11 14:10</div>", "literal date");
  if (PLANTS.static) apply("<div class=\"gh\">The crew — placed in the order information flows</div>",
    "<div class=\"gh\">The crew — 214 of 340 screened today</div>", "static number");
  if (PLANTS.toast) apply("onclick=\"event.stopPropagation();opCtxArgs('CMD-007',{component:'${no}'},'${prbEsc(lbl)}')\">Run a check now</button>",
    "onclick=\"event.stopPropagation();moment('Check ran')\">Run a check now</button>", "toast control");
  if (PLANTS.claim) apply("${habitChip('crew')}",
    "${habitChip('crew')}<div class=\"gh\">All crews all live</div>", "unpopulated claim");
  if (PLANTS.heading) apply("<div class=\"gh\">The crew — placed in the order information flows</div>",
    "<div class=\"gh\">The constitution, clause by clause</div>", "heading with no key of its domain");
  if (PLANTS.overflow) apply("<div class=\"gh\">The crew — placed in the order information flows</div>",
    "<div class=\"gh\" style=\"width:2400px\">The crew — placed in the order information flows</div>",
    "an element wider than any viewport");
  // F55's two plants. The verdict plant is B-090's own defect: a cheerful sentence about the whole estate
  // on a page whose served status says otherwise. The stamp plant is the ruling register's: a date the
  // page states and no served value carries.
  if (PLANTS.verdict) apply("<div class=\"gh\">The crew — placed in the order information flows</div>",
    "<div class=\"gh\">Everything is okay — the crew, placed in the order information flows</div>",
    "a whole-estate verdict the status does not support");
  if (PLANTS.stamp) apply("<div class=\"gh\">The crew — placed in the order information flows</div>",
    "<div class=\"gh\">The crew — last reviewed yesterday</div>",
    "a relative stamp no served value carries");
  fs.writeFileSync(UI, s);
  console.log("(planted: " + Object.keys(PLANTS).filter(k => PLANTS[k]).join(", ") + ")");
}
function restore() { if (uiBackup !== null) { fs.writeFileSync(UI, uiBackup); uiBackup = null; } }

// ---------------------------------------------------------------- bridge
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "walk-"));
const baseL = JSON.parse(fs.readFileSync(BASE_L, "utf-8"));
// A digest of the L AS SERVED, taken before any ablation, so the record describes the real page
// state. Key order is sorted so a re-serialisation with different ordering is not read as a change.
function lDigest(L) {
  const keys = Object.keys(L).sort();
  const canon = JSON.stringify(keys.map(k => [k, L[k]]));
  return { keys, sha256: crypto.createHash("sha256").update(canon).digest("hex") };
}

// The ablation, and it REFUSES a key that is not there: a silent no-op would make the partition
// read "all 348 explained" while having changed nothing, which is the failure mode this whole
// diagnostic exists to avoid.
if (WITHOUT.length) {
  const missing = WITHOUT.filter(k => !(k in baseL));
  if (missing.length) {
    console.error("WALK ERROR: --without names " + missing.length + " key(s) absent from "
                + "state/L.json: " + missing.join(", ") + ". A no-op ablation would report every "
                + "finding as explained while changing nothing.");
    process.exit(1);
  }
  for (const k of WITHOUT) delete baseL[k];
  console.log("WALK --without: " + WITHOUT.length + " key(s) ablated (" + WITHOUT.join(", ")
            + "); " + Object.keys(baseL).length + " key(s) served. DIAGNOSTIC - writes nothing.");
}
function serve(L) { fs.writeFileSync(path.join(scratch, "L.json"), JSON.stringify(L)); }
serve(baseL);
plant();
const bridge = spawn("python", [path.join(ROOT, "bridge", "serve.py")],
  { env: Object.assign({}, process.env, { APEX_STATE_DIR: scratch, APEX_BRIDGE_PORT: PORT }), stdio: "ignore" });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function waitUp() {
  for (let i = 0; i < 40; i++) {
    try { const r = await fetch("http://127.0.0.1:" + PORT + "/l.json"); if (r.ok) return true; } catch (e) {}
    await sleep(250);
  }
  return false;
}
function bye(code) { restore(); try { bridge.kill(); } catch (e) {} process.exit(code); }

// ------------------------------------------------------- collect (in page)
// Pure DOM work in the browser: render each page x lens and hand back text, sections and controls. Every
// accordion is opened first - a literal hidden behind a shelf is still a literal, and the operator opens
// them (a closed <details> contributes nothing to innerText: measured 2026-09-22).
// Each handler is resolved through the SOURCE of the functions it names (depth 2), so a named handler is
// judged by what it does: `gDo()` reads as nothing from its attribute and as a ledger write from its body.
const COLLECT = function (args) {
  const pages = args.pages, lenses = args.lenses;
  const out = {};
  const srcOf = function (name) {
    try { const f = window[name]; if (typeof f === "function") return Function.prototype.toString.call(f); } catch (e) {}
    return "";
  };
  const NAME_RE = /([A-Za-z_$][A-Za-z0-9_$]*)\s*\(/g;
  // Presentation helpers are never resolved: a toast's own body repaints the page, and a repaint is not
  // an act of the control that called it (measured 2026-09-22).
  const PRESENTATION = /^(moment|prbEsc|lrnEsc|esc|fmt|money|hc|hcw|GH|row|shelf|lchip|sref|habitChip|NOTE)$/;
  const namesIn = function (s) {
    const out2 = []; let m; const re = new RegExp(NAME_RE.source, "g");
    while ((m = re.exec(s))) out2.push(m[1]);
    return out2;
  };
  for (let pi = 0; pi < pages.length; pi++) {
    for (let li = 0; li < lenses.length; li++) {
      const pg = pages[pi], ln = lenses[li];
      let err = null;
      try { PG = pg; LENS = ln; EXPANDR = {}; render(); } catch (e) { err = String((e && e.message) || e); }
      const main = document.getElementById("main");
      if (main) { const ds = main.querySelectorAll("details"); for (let i = 0; i < ds.length; i++) ds[i].open = true; }
      const text = main ? main.innerText : "";
      const sections = [];
      if (main) {
        const heads = main.querySelectorAll(".gh");
        for (let i = 0; i < heads.length; i++) {
          const h = heads[i];
          let body = "";
          for (let sib = h.nextElementSibling; sib; sib = sib.nextElementSibling) {
            if (sib.classList && sib.classList.contains("gh")) break;
            body += "\n" + (sib.innerText || "");
          }
          // A heading whose own siblings say nothing may head a wrapped block: fall back to its parent's text.
          if (!body.trim() && h.parentElement) body = h.parentElement.innerText || "";
          sections.push({ heading: (h.innerText || "").trim(), text: body });
        }
        const shelves = main.querySelectorAll("details.grow");
        for (let i = 0; i < shelves.length; i++) {
          const t = shelves[i].querySelector("summary .t");
          if (t) sections.push({ heading: (t.innerText || "").trim().split("\n")[0], text: shelves[i].innerText || "" });
        }
      }
      const ctrls = [];
      if (main) {
        const els = main.querySelectorAll("[onclick]");
        for (let i = 0; i < els.length; i++) {
          const h = els[i].getAttribute("onclick") || "";
          let eff = h;
          const seen = {};
          const first = namesIn(h).slice(0, 8);
          for (let a = 0; a < first.length; a++) {
            const n1 = first[a];
            if (seen[n1] || PRESENTATION.test(n1)) continue; seen[n1] = 1;
            const s1 = srcOf(n1); eff += " " + s1;
            const second = namesIn(s1).slice(0, 20);
            for (let b = 0; b < second.length; b++) {
              const n2 = second[b];
              if (seen[n2] || PRESENTATION.test(n2)) continue; seen[n2] = 1;
              eff += " " + srcOf(n2);
            }
          }
          ctrls.push({ h: h, eff: eff.slice(0, 8000), label: (els[i].innerText || "").trim().slice(0, 50) });
        }
      }
      // F24: horizontal overflow is a LAYOUT fact - the six text checks cannot see it, and B-048
      // (+67px at 390px, on every page) survived every gate because no gate rendered a narrow viewport.
      const de = document.documentElement;
      const over = Math.max(de.scrollWidth, document.body.scrollWidth) - window.innerWidth;
      out[pg + "|" + ln] = { text: text, sections: sections.filter(s => s.heading), controls: ctrls,
                             err: err, overflow: over };
    }
  }
  return out;
};

async function collectAll(page, pages, lenses) {
  return await page.evaluate(COLLECT, { pages: pages, lenses: lenses });
}

// ---------------------------------------------------------------- checks
function findingsFor(base, pertA, pertB, L) {
  const f = { unsourced: [], staticNums: [], toast: [], nothing: [], claims: [], contradictions: [], headings: [], verdicts: [], overflow: [], errors: [] };
  if (base.err) f.errors.push(base.err);
  // A tolerance of 1px absorbs sub-pixel rounding; anything more is a scrollbar the operator can see.
  if (typeof base.overflow === "number" && base.overflow > 1) {
    f.overflow.push("the page is " + base.overflow + "px wider than the viewport");
  }
  const idx = provenance.leafIndex(L);
  const unsourcedSet = new Set();
  for (const u of provenance.unsourced(base.text, L)) {
    unsourcedSet.add(u.tok + "@" + u.skel);
    f.unsourced.push(u.tok + "  ·  " + u.ctx + SITE + u.skel);
  }
  if (pertA && pertB) {
    // Anchored on the context SKELETON (the alphabetic characters a perturbation cannot change), never on
    // the bare value: a "0" elsewhere on the page must not make every "0" read static. And required under
    // BOTH perturbations: "clone" catches a literal (no original value survives it), "copy" clears a
    // legitimate count of a sub-category (which moves only when unperturbed members are added).
    // `t.skel` and not `skeleton(t.ctx)`: the character window was displaced by a neighbouring number's
    // digit width, so a literal beside a moving figure matched nothing in the perturbed renders and was
    // excused as bounded — a false NEGATIVE, measured (tokens.js, R-F17-walker-sitekey.md §2).
    const keyOf = t => t.tok + "@" + t.skel;
    const afterA = new Set(); for (const t of tokens(pertA.text)) afterA.add(keyOf(t));
    const afterB = new Set(); for (const t of tokens(pertB.text)) afterB.add(keyOf(t));
    for (const t of tokens(base.text)) {
      const key = keyOf(t);
      if (!afterA.has(key) || !afterB.has(key)) continue;   // it moved under one of them: bound
      if (!/[0-9]/.test(t.tok)) continue;
      if (isIdentifier(t)) continue;            // an id, not a figure
      if (unsourcedSet.has(key)) continue;      // already listed, once is enough
      if (!provenance.isSourced(t, idx)) continue;
      f.staticNums.push(t.tok + "  ·  " + t.ctx + SITE + t.skel);
    }
  }
  for (const c of base.controls) {
    const kind = controls.classify(c.eff || c.h, c.h);
    if (kind === "toast") f.toast.push((c.label || "(no label)") + "  ·  " + c.h.slice(0, 90));
    if (kind === "nothing") f.nothing.push((c.label || "(no label)") + "  ·  " + c.h.slice(0, 90));
  }
  for (const c of claims.unpopulated(base.text, L)) f.claims.push(c.claim + "  ·  " + c.why + "  ·  " + c.ctx);
  for (const c of contradictions.contradictions(base.text)) f.contradictions.push(c.why + "  ·  " + c.ctx);
  for (const h of headings.unanswered(base.sections, L)) f.headings.push(h.heading + "  ·  " + h.subject + "  ·  " + h.why);
  // F55: a whole-estate verdict against the SERVED status word, and a date no served value carries.
  for (const v of verdictsLib.verdicts(base.text, L)) f.verdicts.push(v.item + "  ·  " + v.why);
  return f;
}

// A finding's IDENTITY is its site, not its digits: page|lens, the kind, and the alphabetic skeleton of the
// text around it. A re-emit moves values at sites already known; a new site is a new finding.
function siteKey(kind, item) {
  if (kind === "unsourced" || kind === "staticNums") {
    // The identity travels ON the item, after SITE: re-deriving it from the display context cannot be
    // done digit-proof, because the display context is itself a character window (tokens.js).
    const at = item.lastIndexOf(SITE);
    if (at >= 0) return item.slice(at + SITE.length);
    const ctx = item.split("  \u00b7  ").slice(1).join("  \u00b7  ");
    return skeleton(ctx) || item.replace(/[0-9]/g, "");
  }
  if (kind === "overflow") return "overflows its viewport";
  if (kind === "verdicts") {
    // The identity is the SENTENCE and the reason, never the served status word quoted inside the reason -
    // that word changes every time the estate's condition changes, and the site does not.
    return item.split("  ·  ")[0].replace(/\s+/g, " ").trim().replace(/[0-9]+/g, "#");
  }
  if (kind === "toast" || kind === "nothing") {
    // the label identifies the control; the handler's wording does not
    return item.split("  \u00b7  ")[0].replace(/\s+/g, " ").trim().replace(/[0-9]+/g, "#");
  }
  return item.replace(/[0-9]+/g, "#");
}

// `unsourced` and `staticNums` are ONE site class for identity. Which of the two a site lands in is
// decided by `provenance.isSourced`, a VALUE-COINCIDENCE test (a literal 2 reads sourced on any night some
// served leaf happens to equal 2), so the list a site appears in moves with the data while the site does
// not. Measured 2026-09-30: 15 of 25 "new" findings were an identical page|lens and skeleton already in
// the baseline under the other kind. The walker LISTS, never grades, so the grading is not the identity;
// the full text, including which list, stays in the census for reading.
const NUMSITE = "numsite";
const foldKind = k => (k === "unsourced" || k === "staticNums") ? NUMSITE : k;

function flatten(census) {
  const out = new Set();
  for (const key in census) for (const kind in census[key]) for (const item of census[key][kind]) out.add(key + SEP + foldKind(kind) + SEP + siteKey(kind, item));
  return out;
}

// -------------------------------------------------------- site-key self-test
// Five invariants of the numeric site key, asserted through the REAL findingsFor / flatten path rather
// than against the helper, so a future edit that stops threading `t.skel` fails here. Deterministic,
// seedless and browserless: it is a property of the key, not of a render. Four of the five FAIL on the
// code as it stood on 2026-09-30 (research/R-F17-walker-sitekey.md §2-§3); the fifth is the guard against
// over-repairing, which the fold could have broken.
//
// Run:  node verify/walk/mc_walk.js --selftest
function selfTest() {
  const R = [];
  const say = (ok, what) => { R.push([ok, what]); };
  const render = text => ({ text, controls: [], sections: [], err: null, overflow: 0 });
  // One served leaf, value 340: the literal 214 beside it is sourced by nothing.
  const L = { screened: 340 };
  const f = (b, a, c) => findingsFor(render(b), render(a), render(c), L);
  const listed = (fin, tok) => [...fin.staticNums, ...fin.unsourced].some(x => x.split("  ·  ")[0] === tok);

  const B  = "the crew screened 214 of 340 instruments today across every venue";
  const A1 = "the crew screened 214 of 9999 instruments today across every venue";  // width 3 -> 4
  const C1 = "the crew screened 214 of 8888 instruments today across every venue";
  const A2 = "the crew screened 214 of 999 instruments today across every venue";   // width unchanged
  const C2 = "the crew screened 214 of 888 instruments today across every venue";

  // 1. THE FALSE NEGATIVE. A literal no render changed must be listed, even when its NEIGHBOUR's digit
  //    width moves. This is the one the shipped check missed.
  say(listed(f(B, A1, C1), "214"),
      "a literal beside a number whose digit width changes is listed");
  // 2. CONTROL. The same literal beside a same-width neighbour was already listed; it must stay listed,
  //    which is what isolates the cause to width rather than to the value.
  say(listed(f(B, A2, C2), "214"),
      "the same literal beside a same-width neighbour is still listed");
  // 3. NO FALSE POSITIVE BOUGHT. The served 340 genuinely moves and must NOT be listed as static.
  say(!f(B, A1, C1).staticNums.some(x => x.split("  ·  ")[0] === "340"),
      "a served number that moves is not listed as static");
  // 4. IDENTITY UNDER A RE-EMIT. Two renders differing ONLY in a served number's digit WIDTH must produce
  //    the same site set - the invariant R-F40 section 11 claimed and the character window did not hold.
  //    Sourcedness is held fixed (the leaf follows the value), because a number that stops matching a leaf
  //    gains a finding OF ITS OWN and that is the check working, not the identity moving. Getting this
  //    wrong is how a repair reads as broken: the first spelling of this invariant varied the width AND
  //    the sourcedness together and failed for the second reason (2026-09-30).
  const one = findingsFor(render(B), render(A1), render(C1), { screened: 340 });
  const wide = B.replace("340", "77777");
  const two = findingsFor(render(wide), render(A1), render(C1), { screened: 77777 });
  const s1 = flatten({ "x|owner": one }), s2 = flatten({ "x|owner": two });
  say([...s2].every(x => s1.has(x)) && [...s1].every(x => s2.has(x)),
      "a re-emit that changes only a served digit width adds no site and removes none");
  // 5. NOT BLINDED. Two different sentences that share a tail must stay two sites - the guard on the
  //    fold and on the letters window, which both widen what "the same site" means.
  const P = "loops with fresh progress 3 of the creation loop today";
  const Q = "venues with fresh progress 3 of the creation loop today";
  say(skelAt(P, P.indexOf("3"), 1) !== skelAt(Q, Q.indexOf("3"), 1),
      "two distinct sentences do not collapse to one site");

  for (const [ok, what] of R) console.log((ok ? "PASS  " : "FAIL  ") + what);
  const bad = R.filter(r => !r[0]).length;
  if (bad) { console.error("SITE-KEY RED — " + bad + " of " + R.length + " invariant(s) broken"); return 1; }
  console.log("SITE-KEY GREEN — " + R.length + " invariants hold (digit-proof identity, folded numeric kinds)");
  return 0;
}

// ---------------------------------------------------------------- main
(async () => {
  if (has("--selftest")) bye(selfTest());
  if (!(await waitUp())) { console.error("FAIL: bridge did not come up on port " + PORT); bye(1); }
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: WIDTH, height: 1000 } });
  // Seed the page's own randomness before every navigation: the trade and chart pages build a simulated
  // book and tape from Math.random, so without this a re-run of an unchanged page reports every one of
  // their figures as new (measured 2026-09-22: 82 of them). The walk measures structure, not draws.
  await page.addInitScript(() => {
    let t = 20260922 >>> 0;
    Math.random = function () {
      t = (t + 0x6D2B79F5) >>> 0;
      let x = Math.imul(t ^ (t >>> 15), t | 1);
      x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
      return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
    };
  });
  await page.goto("http://127.0.0.1:" + PORT + "/", { waitUntil: "load" });
  await sleep(900);

  const seeds = MC ? Array.from({ length: MC }, (_, i) => 20260922 + i * 7717) : [20260922];
  let firstCensus = null, mcStable = true, mcDetail = "";

  for (const seed of seeds) {
    serve(baseL);
    await page.reload({ waitUntil: "load" }); await sleep(900);
    const base = await collectAll(page, PAGES, LENSES);
    const pertA = temporal.perturb(baseL, seed, "clone");
    serve(pertA.L);
    await page.reload({ waitUntil: "load" }); await sleep(900);
    const afterA = await collectAll(page, PAGES, LENSES);
    const pertB = temporal.perturb(baseL, seed, "copy");
    serve(pertB.L);
    await page.reload({ waitUntil: "load" }); await sleep(900);
    const afterB = await collectAll(page, PAGES, LENSES);
    serve(baseL);
    const pert = pertA;

    const census = {};
    for (const key of Object.keys(base)) census[key] = findingsFor(base[key], afterA[key], afterB[key], baseL);
    if (!firstCensus) firstCensus = census;
    else {
      const a = flatten(firstCensus), b = flatten(census);
      const only = [...a].filter(x => !b.has(x)).concat([...b].filter(x => !a.has(x)));
      if (only.length) {
        mcStable = false;
        mcDetail = "seed " + seed + " (factor " + pert.meta.factor + ", days " + pert.meta.days + ") differs on "
                 + only.length + ": " + only.slice(0, 3).join(" | ").slice(0, 320);
      }
    }
  }

  const census = firstCensus;
  // F16 (2026-09-22): a PLANT run must not overwrite the census. It did, so whatever was committed after
  // running the plants carried the planted finding - measured: the census committed with F13 held the
  // heading plant s row, and a later comparison against it read as a real change. The census is the
  // page s state; a plant is not the page.
  if (!ANY_PLANT && !WITHOUT.length) {
    fs.mkdirSync(CENSUS_DIR, { recursive: true });
    fs.writeFileSync(path.join(CENSUS_DIR, "census.json"), JSON.stringify(census, null, 1));
  }
  const counts = { unsourced: 0, staticNums: 0, toast: 0, nothing: 0, claims: 0, contradictions: 0, headings: 0, verdicts: 0, overflow: 0, errors: 0 };
  for (const k in census) for (const kind in counts) counts[kind] += census[k][kind].length;
  console.log("WALK " + PAGES.length + " page(s) x " + LENSES.length + " lens(es) @ " + WIDTH + "px — "
            + Object.keys(counts).map(k => k + " " + counts[k]).join(" · "));
  await browser.close();

  const now = flatten(census);
  if (DUMP) {
    fs.writeFileSync(DUMP, JSON.stringify([...now].sort(), null, 1));
    console.log("WALK DUMP - " + now.size + " finding(s) written to " + DUMP);
  }
  if (WRITE_BASELINE && WITHOUT.length) {
    console.error("WALK ERROR: --baseline with --without would record an ABLATED page as the "
                + "starting state. Refused.");
    bye(1);
  }
  if (WRITE_BASELINE) {
    const d = lDigest(baseL);
    fs.writeFileSync(BASELINE_INPUT, JSON.stringify({
      recorded_on: new Date().toISOString().slice(0, 10),
      width: WIDTH, pages: PAGES, lenses: LENSES,
      l_sha256: d.sha256, l_key_count: d.keys.length, l_keys: d.keys,
      note: "The L this baseline was recorded against. state/L.json is "
          + "uncommitted and each emit overwrites it, so without this record "
          + "a stale baseline cannot be attributed to a cause."
    }, null, 1));
    console.log("WALK BASELINE INPUT RECORDED — " + d.keys.length
              + " key(s), sha256 " + d.sha256.slice(0, 12));
    fs.writeFileSync(BASELINE, JSON.stringify([...now].sort(), null, 1));
    console.log("WALK BASELINE WRITTEN — " + now.size + " finding(s) recorded as the starting state");
    bye(0);
  }

  if (MC) {
    if (!mcStable) { console.error("MC-WALK RED — the clean finding set is NOT stable across seeds: " + mcDetail); bye(1); }
    console.log("MC-WALK GREEN — " + MC + " seed(s): the finding set is identical under every perturbation");
    bye(0);
  }

  if (!fs.existsSync(BASELINE)) { console.error("FAIL: no baseline. Run with --baseline once, deliberately."); bye(1); }
  // INPUT DRIFT — evidence, not a verdict. It says what changed about the baseline's own input, so
  // a new finding can be attributed instead of guessed at.
  if (!WITHOUT.length) {
    if (!fs.existsSync(BASELINE_INPUT)) {
      console.log("WALK INPUT RECORD: ABSENT for this baseline — it was taken before the record "
                + "existed, so any new finding below CANNOT be attributed to an input change. "
                + "Re-baselining would bury it. Record one with the next deliberate --baseline.");
    } else {
      const rec = JSON.parse(fs.readFileSync(BASELINE_INPUT, "utf-8"));
      const d = lDigest(baseL);
      if (d.sha256 === rec.l_sha256) {
        console.log("WALK INPUT RECORD: the served L is IDENTICAL to the baseline's "
                  + "(sha256 " + d.sha256.slice(0, 12) + "), so any new finding below is a PAGE "
                  + "change, not a data change.");
      } else {
        const was = new Set(rec.l_keys || []);
        const nowk = new Set(d.keys);
        const addedK = d.keys.filter(k => !was.has(k));
        const goneK = (rec.l_keys || []).filter(k => !nowk.has(k));
        console.log("WALK INPUT RECORD: the served L DIFFERS from the baseline's "
                  + "(recorded " + rec.recorded_on + ", " + rec.l_key_count + " keys; now "
                  + d.keys.length + ")."
                  + (addedK.length ? " keys ADDED: " + addedK.join(",") : "")
                  + (goneK.length ? " keys REMOVED: " + goneK.join(",") : "")
                  + ((!addedK.length && !goneK.length)
                      ? " Same key set, so the CONTENT changed — use --without <keys> to attribute."
                      : ""));
      }
    }
  }
  const baseline = new Set(JSON.parse(fs.readFileSync(BASELINE, "utf-8")));
  const added = [...now].filter(x => !baseline.has(x));
  const gone = [...baseline].filter(x => !now.has(x));
  if (added.length) {
    console.error("WALK RED — " + added.length + " NEW finding(s) against the baseline:");
    for (const a of added.slice(0, 25)) console.error("  " + a.slice(0, 220));
    bye(1);
  }
  console.log("WALK GREEN — no new finding; " + gone.length + " baseline finding(s) no longer present"
            + (gone.length ? " (re-baseline deliberately once they are fixed)" : ""));
  bye(0);
})().catch(e => { console.error("WALK ERROR:", e && e.message); bye(1); });
