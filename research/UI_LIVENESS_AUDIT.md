# UI liveness audit — every page visited, every control clicked, every line classified
2026-09-16 · method: two scratch bridges (real emit vs fully digit-mutated emit) for
line-level live/static classification; a Playwright sweep clicking every visible
`[onclick]`/button/summary/checkbox/select on all 21 pages (60/page cap, overflow
reported); POST /input intercepted so the audit could not write the real ledger (25
attempts caught); targeted probes on the crew-graph pulse machinery, timers, and render
bugs. Element-level JSON: session scratchpad `deep_audit_report.json`.

## Global findings (every page)

| # | Finding | Class |
|---|---|---|
| G1 | Header chip renders RAW CODE: `ⓘ ${KLVN?KLVN[KLV]:''}` — the interpolation sits in the static HTML skeleton, never evaluated. Visible top-of-page, all pages. | render bug |
| G2 | Masthead: LIVE since the signed patch (date from emit, [SIM]-tagged counter). | fixed |
| G3 | Liveness chip + dots: live, but pages with no L key (ops/const/shadow/chart) draw NO dot — unlabeled fixture surfaces. | labeling gap |
| G4 | `pullL` 2s merge + LSRC posture: genuinely live. Lens switcher, PAPER chip, UI scale: functional. | live |
| G5 | Two fixture OVERWRITES stomp live keys at load: `L.strategies=STR73`, `L.components.registry=CATALOG50`. | root defect |
| G6 | Fabricated motion: `crewTick` (2.6s, canned activity verbs), `tickMkt` (1.4s synthetic ticker), `obDepth` (synthetic order-book RAF). Motion implying liveness that is not happening. | honesty |
| G7 | The sign pipeline is HALF-real: 25 buttons POST real rows to the inputs ledger (fire-and-forget), but the DISPLAYED receipts/counter (`RCP`, `rcpN=456`, `inp-0xxx` ids) are client fiction — real write, fake receipt shown. | split truth |

## Page by page (static % from the clean differential; element verdicts from the sweep)

**home** — mostly live (money zeros, status, tasks, heartbeats, alive, drift, changes).
Crew graph: pulse toggle WORKS but can never pulse (live joints carry no medians — no
cadence store); `cwJoints()` regex expects fixture phrasing ("12 hand-offs · median 1.8h")
so live counts parse to n=0 on 3 of 4 joints — the graph draws empty joints beside text
holding the real numbers; "Slowest joint" finding computes from nulls; canvas click inert.

**trade** — split. LIVE: positions, fills (+real rcp), envelopes/ticket refusals,
schedules-empty, compliance verdicts. FIXTURE: ticker/chart/order book (synthetic, moving),
`POS`/`ORDERS` staging consts, screener universe ([SIM] by ruling G-02). 42 elements
over the audit cap — uncovered, stated. Ticket buttons churn under the 1.4s ticker.

**strat** — the worst page. Databank rows, SQMET metrics, sort/filter/views, dossiers,
portfolio: ALL operate on the 7-strategy STR73 fiction; live L.strategies (8 real, ten
measured metrics) is overwritten at load. Only sched + stress sections are live (today's
builds). Lens/PAPER chips work.

**crew** — split. Fixture: CREW/CREWD personas, CREWLIVE verb ticker (fabricated activity
every 2.6s), PROBES, CHAIN hand-off diagram. Live: checker words, harmony verdict where
bound. The "live activity" feel of this page is manufactured.

**parts** — registry overwritten by CATALOG50 (50 fixture rows vs 65 real parts);
component dossiers open (functional) but their body lines are PARTREP canned text
("live · on schedule · receipted") for every part; "142 nightly checks", "340 listings"
static claims. Live L.parts (real per-part cadence/mtime/state) unused by the cards.

**look** — largely live (targeting 53 rows, buckets, fabric, kk, edge). Universe px/cap
[SIM] by ruling. Screener row taps on view-only rows: no-op without explanation.

**money** — live (zeros true, envelopes with basis, appgrid honestly gated).

**analytics** — live (alloc/latency/loops/perf).

**rules** — constitution text: ruled document, correctly static. Input-ledger display:
RCP fixture rows (inp-045x, "Paper protect £200 ETH-USD") — display fiction, though
Approve POSTS a real row. effects/escal/trials live.

**feed** — inbox live; POSTS/quote chips fixture; ask-box posts real.

**work** — most live lines of any page (workorders, wip, runbooks with measured
vindication). 18 runbook resolve buttons all POST real input rows. Display receipts fake
(G7).

**gaps** — ladder prose = labeled arithmetic (fine). Static-MISLEADING: "currently
−1.2%", "6.8% room", "£250 SIGNAL BECOMES £187", medians "3.1s/6m40s" — current-state
claims not bound to anything. LINES/BARS toggle on the eta chart: DEAD. Sign-plan
button posts real.

**data** — live (B-item truths, remedies); rank button posts real.

**edge** — mostly static narrative page; only counts live. Reads as evidence, is prose.

**sharia** — live shelves/claim gate/purification; futures-confirm posts real; the
dossier-queue panel still says "no dossier store" — STALE against today's G-10 build
(compliance.pending=3 emitted but NO surface binds compliance.pending/dossiers/held —
orphan fields).

**calendar** — live (dated clauses, G5 lapse).

**settings** — recon strings live (updated today); toggles functional; check-in/reset
post real; Posture panel live.

**ops** — fixture run queue (run-0841…), CMDS stage-sign-execute client theatre (MX-04
backend unbuilt), fixture history. No L key → no liveness dot. Ops "risk/reversal"
rows imply an execution surface that does not exist.

**shadow** — static mini-page, no L key, no dot.

**const** — constitution + curriculum: static BY DESIGN (ruled text), but broken
features: clause links `vopen()` DEAD (7 sampled), curriculum answer buttons inert on
re-ask. Document static ≠ feature dead; the features are dead.

**chart** — everything synthetic (WLIST + mulberry32 series, indicators computed on
fiction, drawings). Tools work — on fiction. CR-025 (seeded PRNG + in-surface [SIM])
PROPOSED, unsigned. No [SIM] badge on the surface today.

## Dead controls (confirmed, excluding idempotent false-positives)
- Header ⓘ knowledge-dial chip: acts, but its LABEL is the raw-template bug (G1).
- gaps: eta chart LINES/BARS toggle.
- const: `vopen()` clause cross-links (× every clause), curriculum re-answer.
- home: crew canvas click; pulse toggle acts on a permanently pulse-less graph without
  saying why (MX-28's own rule: a control that cannot act must say why).
- look: view-only screener rows swallow taps silently.

## Audit coverage, honestly
60-element cap per page: trade left 42 unclicked, parts 9, const 2 — every other page
fully swept. Sub-tab-revealed text was element-verdict'd but not line-classified against
the mutated bridge (the click sweep polluted client state between bridges); the clean
differential of addendum 282 + today's re-runs carry the line classification.

## CLOSING VERIFICATION (2026-09-16, post-rebind — the exhaustive pass)
Full button sweep, NO per-page cap, ticker frozen (?seed=), POSTs intercepted (31, none written):
- **Every one of 21 pages is non-identical under total digit mutation** (liveness holds end to end; strat 27 live lines, work 90, trade 42).
- **17 "dead" controls all verified as method blind-spots**, not bugs: setTheme (onyx->midnight, 303 chars CSS — my innerText/HTML-length diff can't see CSS), tkgSet 1->5, pitSet now->enacted, part dossiers (open+body), all WORK; uiScale(100)/gmode('local')/tkgSet(1) are no-ops because already-selected; canvas clicks (gClick/chTap/cwClick) need coordinates. The ONE genuine silent no-op: view-only fx screener rows (scrTap false) — arguably by-design (view-only must not open a ticket) but should state why.
- **Reindex artifacts** (trade 49, parts 40, const 22 "not clickable in place"): elements re-render and reindex between enumerate and click — a HARNESS limit, not dead controls; the parts dossiers and const clauses were confirmed working by direct state probe.
- **Store-truth value fidelity: 9/9** — receipts.count==chain rows, strategy metrics/series==tester stores, components.total==65 matrix rows, stress rcp on the chain, compliance.pending derived, workorder ids in store. Every rendered value recomputes from its backend store.

### REAL FINDING surfaced by the store-truth pass (not a liveness bug)
`measure_strategy_metrics.py` **net% is implausible for 6 of 8 strategies** (S-BG-7903 = 30,128,317%; S-BG-0238 = 158,322%; S-BG-0239 = 48,502% against its true +9.6% paper equity). The databank renders them faithfully — liveness correct, MEASUREMENT wrong (compounding/scale bug). Filed WO-2026-09-16-METRIC-NET. The net column means nothing until the metric is fixed.

## INDICATOR AUDIT (2026-09-16) — the test my row-level method lacked, and what it found
Prompted by Hussain: "are the status symbols and colored indicators correct?" My earlier
tests watched whether a ROW's text changed under data mutation — a row that is live in its
text and hardcoded in its status chip/colour passes that test. New tests close the gap:
- `verify/research/indicator_semantic.js` — flags any element whose COLOUR contradicts its
  own TEXT (a bad-news word painted green, or vice versa), on the live system. Result: 1 —
  **status "attention" rendered GREEN** (a warning state shown healthy).
- `verify/research/indicator_audit.js` — colour differential: renders a HEALTHY vs a
  deliberately-SICK system (harmony RED, status halt, checkers fail, joints broken) and
  flags health elements whose colour does not move. Surfaced the crew page's residual
  fixture narrative (PROBES/CREWD) as a bonus.
- Source scan (decisive for the word-and-colour-agree-but-both-ignore-data case): the
  right-side VALUE CHIP and its COLOUR are HARDCODED across the health/crew/analytics rows,
  while the same row's title and subtitle are live. Confirmed hardcoded indicators:
  `L.harmony` -> chip 'GREEN'/up (real data: "not graded"); `L.arch` drift -> '3 + 1'/wa
  (real: "7 of 7 in force"); `L.arch` gov -> '1 orphan'/wa; `L.attest` -> checkmark/up;
  `L.alloc` -> 'vindicated'/up; `L.latency` WIP -> 'holding'/up; `L.edge` -> 'on target'/up;
  `L.joints` -> checkmark/up x rows; status tile -> `${L.status}` in a HARDCODED green;
  home "System state" -> chip 'all calm' HARDCODED, ignoring L.status entirely.

**Verdict: the health/crew section's TEXT is live, but its at-a-glance layer — the value
chips, ✓/✗ symbols and green/amber/red lights — is decorative and does not track the data.**
A glance-level "GREEN ✓" shows even while the underlying word says "not graded" or would say
"broken". This is a distinct build item (INDICATOR REBIND): each chip value + colour must be
derived from its L.<key> (RED/fail/halt->red, GREEN/pass/calm->green, watch/attention->amber,
not-graded->neutral), enforced by the two tests above becoming standing gates.
