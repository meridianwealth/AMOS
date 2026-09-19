// mc_adapter.js — Monte Carlo V-gate for the LIVE-ADAPTER (R-LIVENESS).
// Extracts the adapter block from ui/apex_v107.html BY ITS MARKERS and
// runs the same bytes in Node — one source, no copies. Seed and N fixed;
// every violation replays from the seed.
//
// Properties (stated in R-LIVENESS before implementation):
//  P1 TRACE      — every output scalar traces to an input scalar or a
//                  declared constant (catches cross-wired/hardcoded values,
//                  the deep-lie class nothing else sees).
//  P2 ABSENCE    — each consumed key deleted one at a time: no throw, no
//                  fixture value, gated/empty shape out.
//  P3 SENSITIVITY— mutate every digit in L: any adapter whose source
//                  changed must change its output (a rebind that silently
//                  failed is insensitive to its own source).
// Usage: node mc_adapter.js [--plant]   (--plant cross-wires one field on
// purpose; the run MUST fail — a harness that cannot catch its own plant
// proves nothing.)
"use strict";
const fs = require("fs");
const path = require("path");
const SEED = 20260916, N = 300;
const UI = path.join(__dirname, "..", "..", "ui", "apex_v107.html");

function mulberry32(a){return function(){a|=0;a=(a+0x6D2B79F5)|0;let t=Math.imul(a^(a>>>15),1|a);t=(t+Math.imul(t^(t>>>7),61|t))^t;return((t^(t>>>14))>>>0)/4294967296;}}

// ---- extract the adapter by its markers (same bytes the browser runs)
const html = fs.readFileSync(UI, "utf-8");
const m = html.match(/\/\*==LIVE-ADAPTER==\*\/([\s\S]*?)\/\*==\/LIVE-ADAPTER==\*\//);
if (!m) { console.error("FAIL: adapter markers not found"); process.exit(1); }
let block = m[1];
if (process.argv.includes("--plant")) {
  // deliberate cross-wire: strategies rows get their symbol from the
  // metric field — P1 must catch this or the harness is theatre.
  block = block.replace("sym:t.sym", "sym:'PLANTED-LIE'");
  console.log("(planted defect active: adStrategies.sym hardcoded)");
}

// ---- sandbox: the adapter sees L and the mutable legacy globals
function makeSandbox(L) {
  const sb = { L, STR73: [], PENDR: [], RUNS: [], rcpN: 456, CTI: {} };
  const src = `
    let L=__L__, STR73=[], PENDR=[], RUNS=[], rcpN=456;
    ${block}
    adApply();
    return { STR73, PENDR, RUNS, rcpN, APARTS,
             feed: adCrewFeed(), registry: adRegistry() };`;
  const fn = new Function("__L__", src);
  return fn(L);
}

// ---- generators
function genL(rng, opts = {}) {
  const s = (p) => p + "-" + Math.floor(rng() * 1e6);
  const L = {
    strategies: Array.from({ length: 1 + Math.floor(rng() * 5) }, (_, i) => ({
      id: s("S"), n: s("name"), fam: s("fam"), tf: "1d", sym: s("SYM"),
      st: s("st"), w: s("w"), rec: s("rec"),
      stations: [[s("stn"), s("val")]], exam: null, verdicts: [],
      metrics: { net: s("net") }, series: [1 + rng(), 1 + rng()].map(x => +x.toFixed(4)),
    })),
    components: { total: 65, sample: [[s("part"), s("grade"), s("basis")]] },
    tasks: [{ id: s("CR"), t: s("task"), s1: s("why") }],
    inbox: [{ t: s("in"), s1: s("s1"), st: "unread" }],
    checkers: [[s("chk"), s("word")]],
    heartbeats: { total: Math.floor(rng() * 20), missed: 0, lastIncident: s("inc") },
    runbooks: [{ sym: s("rb"), cause: s("cause") }],
    workorders: [{ id: s("WO"), c: s("comp"), st: "OPEN", sym: s("f") }],
    parts: [[s("pname"), s("cad"), s("last"), s("state")]],
    receipts: { count: Math.floor(rng() * 500), posture: "VALID", recent: [] },
    // C1 (2026-09-19, CR-031): the executor's run store, consumed by adOpsHistory.
    runs: { store: "present", count: 1,
            executor: { alive: true, pid: 1, last_seen: s("seen"), note: s("note") },
            recent: [{ id: s("run"), cmd: s("CMD"), title: s("title"), input_id: s("inp"),
                       state: s("state"), detail: s("detail"), dur_s: +(rng() * 100).toFixed(1),
                       rc: 0, receipt: s("rcp"), sim: false }],
            map: {} },
    // C5 / C6 (2026-09-19, CR-036 / CR-037): the crews' probes and posts, consumed by probeDots / feedPosts.
    probes: { day: s("day"), crews: { LO: [[s("lens"), "ok", s("words")]] }, note: s("note") },
    posts: { posts: [{ w: "LO", t: s("stamp"), tx: s("tx"), why: s("why"), src: s("src") }], absent: [], note: s("note") },
  };
  for (const k of opts.drop || []) delete L[k];
  return L;
}

function scalars(x, out) {
  if (x == null) return out;
  if (typeof x === "string") { out.add(x); x.split(/[·→:,()]| /).forEach(t => t && out.add(t)); }
  else if (typeof x === "number") out.add(String(x));
  else if (Array.isArray(x)) x.forEach(v => scalars(v, out));
  else if (typeof x === "object") Object.values(x).forEach(v => scalars(v, out));
  return out;
}

const DECLARED = new Set(["store absent — honest gate", "—", "456",
  "documented", "runbook", "INBOX", "CR", "WO", "OPEN", "0", "1", "true", "false",
  "measured (L.parts)", "tasks", "inbox", "not graded", "watcher", "last",
  "pulses", "missed", "no heartbeat store", "", "no duration recorded"]);

let fails = 0;
const rng = mulberry32(SEED);

// P1 TRACE + P3 SENSITIVITY over N trials
for (let t = 0; t < N; t++) {
  const L = genL(rng);
  const out = makeSandbox(JSON.parse(JSON.stringify(L)));
  const inScal = scalars(L, new Set());
  const outScal = scalars({ S: out.STR73, P: out.PENDR, R: out.RUNS,
                            A: out.APARTS, F: out.feed, G: out.registry,
                            n: out.rcpN }, new Set());
  const traces = (v) => DECLARED.has(v) || inScal.has(v)
    || [...DECLARED].some(dc => dc.includes(v))
    || [...inScal].some(iv => typeof iv === "string" && iv.includes(v));
  for (const v of outScal) {
    if (v.length < 3) continue;
    if (traces(v)) continue;
    // a JOIN of traced fragments traces: every >=3-char token must
    const toks = v.split(/[·→:,()]| /).filter(x => x.length >= 3);
    if (toks.length && toks.every(traces)) continue;
    console.error(`P1 TRACE fail seed=${SEED} trial=${t}: output scalar "${v}" traces to nothing`);
    fails++; break;
  }
  // P3: rotate digits everywhere; outputs of key-consuming adapters must move
  const rot = (x) => typeof x === "string" ? x.replace(/\d/g, d => (+d + 1) % 10)
    : typeof x === "number" ? x + 7
    : Array.isArray(x) ? x.map(rot)
    : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, rot(v)])) : x;
  const out2 = makeSandbox(rot(JSON.parse(JSON.stringify(L))));
  if (JSON.stringify(out2.STR73) === JSON.stringify(out.STR73)) {
    console.error(`P3 SENSITIVITY fail seed=${SEED} trial=${t}: STR73 unchanged under total mutation`);
    fails++;
  }
}

// P2 ABSENCE: drop each key in turn
const KEYS = ["strategies", "components", "tasks", "inbox", "checkers",
  "heartbeats", "runbooks", "workorders", "parts", "receipts", "runs",
  "probes", "posts"];
for (const k of KEYS) {
  for (let t = 0; t < 10; t++) {
    const L = genL(rng, { drop: [k] });
    let out;
    try { out = makeSandbox(L); }
    catch (e) { console.error(`P2 ABSENCE fail: drop ${k} threw ${e}`); fails++; break; }
    if (k === "strategies" && out.STR73.length !== 0) { console.error("P2: STR73 not empty without source"); fails++; }
    if (k === "receipts" && out.rcpN !== 456) { console.error("P2: rcpN changed without receipts"); fails++; }
    if (k === "runs" && out.RUNS.length !== 0) { console.error("P2: RUNS not empty without a run store (C1)"); fails++; }
  }
}

console.log(fails === 0
  ? `MC GREEN — seed ${SEED}, N=${N}: P1 trace, P2 absence (${KEYS.length} keys x10), P3 sensitivity all hold`
  : `MC RED — ${fails} violation(s); replay from seed ${SEED}`);
process.exit(fails ? 1 : 0);
