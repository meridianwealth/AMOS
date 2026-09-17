# R-HC-VIS — the health checker measures, then hides it: three wiring gaps

Filed 2026-09-17. Proportionate one-pager. Ruled by Hussain the same day
("ruling these three fixes and make sure it is dynamically visible on the
UI as well"). Fix 4 (the comma in `data/health/opportunity_list.json`) is
NOT in scope — that file is the operator's (fix class I).

## The gap, named (R3)

Three mechanisms are missing, each found by reading the estate on
2026-09-17 while answering "is the health checker working properly?":

1. **The one-touch report never grades the seven mechanical checkers.**
   `run_full_assurance` computes `checker_words` from its OWN ~15 receipts
   (CAPABILITY + the v9 surfaces) and fills every other checker with
   "not graded". The same night the nightly appends 216 receipts to the
   harness ledger — today 32 AMBER and 1 RED — that never reach the
   words. Every committed report since 2026-09-09 says "not graded" ×7.
   What the estate does in its absence: `L.checkers` (crew page) shows
   seven "not graded" chips beside a CAPABILITY "watch"; the crew_page.html
   (legacy, nightly) carries the real words and nobody reads it.
2. **Receipts from CORRECT/ALIVE/PRODUCTIVE/ARCHITECTURE never become
   findings.** The only finding factory is `capability_finding` (lens
   hard-coded CAPABILITY). 259/259 findings and 259/262 work orders are
   CAPABILITY. A CORRECT RED ("4/43 parity rows not PARITY_OK") has fired
   nightly since 2026-09-13 with no order. What the estate does in its
   absence: re-measures the same RED forever; `L.workorders` shows only
   spec-mapping notices.
3. **Nothing measures creation-funnel throughput.** No probe reads
   `bg_passes.jsonl` / `bg_failures.jsonl` / `bg_progress.jsonl` for what
   they SAY (the lineage probe checks that they are written). Zero G1
   passes since 2026-09-11, 454/454 judged failures, 78% of the last 3000
   cells killed at the toll gate — invisible. The watcher's stall rule
   cannot fire (parity rows grow daily, so the signature always changes)
   and its intake-starving rule needs `halted > 0` (nothing to halt).
   What the estate does in its absence: `L.loops.line` prints lifetime
   totals ("12 final passes / 2747 judged failures"), `recs` is `[]`.

## What exists (verified) — and why the easy path is DISHONEST

- `words_and_percentages(receipts)` exists and is correct; it is fed the
  wrong list. Easy path: read the whole harness ledger. Dishonest: a RED
  from 2026-09-05 would floor CORRECT forever (the crew page already has
  this defect — it renders from all history). Words must come from the
  RUN's receipts.
- `Finding` + `FindingStore` + `group_by_origin` + `WorkOrderQueue` exist
  and are exercised by the CAPABILITY inlet. Easy path: one finding per
  RED/AMBER receipt per night. Dishonest twice: (a) date-stamped ids refile
  the same standing RED nightly (a new order per night for one defect);
  (b) a single-day XmR AMBER is by the chart's own definition a point to
  WATCH, not a defect — 23 orders a night would bury the RED.
- `exploration_slice.measured_throughput` reads bg_progress for
  visits/day and screen reach — a different question (slice sizing).
  Reused: its cell-parsing shape. Not reused: its numbers.
- `MonitorContext.chart_point` gives XmR limits after 6 points. Honest for
  drift; useless for "zero for eight days" on night one — a rate of
  exactly 0 with a large denominator is a fact, not a control-chart
  excursion.

## Alternatives

- A. Words from the whole ledger. Rejected — history floors words.
- B. Words from the run's receipts (nightly passes its in-memory list;
  standalone reads the ledger for `run_on`). **Chosen.**
- C. One finding per RED/AMBER per night, date-stamped ids. Rejected —
  duplicate orders, AMBER flood.
- D. Finding id keyed on the DEFECT (`F-MECH-<checker>-<qid>`); RED (and
  ERROR) file at once; AMBER files only after `AMBER_PERSISTENCE_DAYS`
  distinct run days (= watcher STALL_DAYS = 3, chosen a priori: one day
  is a pause, two a coincidence). Idempotent by construction. **Chosen.**
- E. Creation throughput as an XmR-only probe. Rejected alone — blind
  for 6 nights.
- F. ONE measurement module (`health/creation_funnel.py`) consumed by
  three surfaces: the nightly PRODUCTIVE probe on component 26 (XmR on
  the 14-day pass rate, learns limits), the watcher rule
  `creation_starving` (absolute: zero passes in `STARVE_WINDOW_DAYS` with
  judged ≥ `STARVE_JUDGED_FLOOR`), and `L.loops.recs` (the finding, with
  the gate that caused it). **Chosen** — one source (R-002's lesson).
  Window 7 days: derived from data — the loop's own longest pass-to-pass
  gap on record is 8 days (2026-09-01 → 2026-09-09), so 7 alarms on the
  first gap that exceeds the loop's history. Judged floor 20: chosen a
  priori — below it the loop is idle, not starving, and the rule must
  say WAITING rather than fire.

## Break-test of the winner (lie / die / drift)

- lie: a planted RED must make its checker read "failing"; a planted
  GREEN-only run must not read "fine" for a checker with no receipt; a
  transient AMBER must NOT cut an order; a 3-day AMBER MUST.
- die: no receipts for `run_on` → words "not graded" AND the report says
  so in words (GRADED FROM line), never silently; dead bg_* stores →
  probe SKIP naming its input, watcher rule silent, `loops.recs` says
  absent.
- drift: a same-day re-run persists zero new findings and zero new
  orders; a pass inside the window silences the starving rule.

## MC (scripts/mc_health_visibility.py, seed 20260916)

Written before implementation. Arms:
1. `words`: 300 random receipt populations — for every checker with ≥1
   non-SKIPPED receipt the word is never "not graded"; the word equals
   the worst outcome's band; own-only words are a superset-of-ignorance
   (own ⊂ combined never LOWERS a grade below what own alone said).
2. `inlet`: planted standing RED × N reruns → exactly one finding id;
   planted 1- and 2-day AMBER → none; 3-day AMBER → one; CAPABILITY
   receipts → none from this path. Planted negative control: a RED that
   the adapter is fed with a CAPABILITY checker must NOT file (it has its
   own path).
3. `funnel`: random pass/fail streams — rule fires iff (no pass in
   window AND judged ≥ floor); planted pass inside window must silence;
   planted idle stream must WAIT not fire; measurement never raises on a
   truncated/absent store.

## Emit shape

No contract change. `L.checkers` keeps `[[name, word]]`; `L.workorders`
keeps its rows (now carrying non-CAPABILITY lenses); `L.loops.recs`
gains one `[title, detail]` row whose detail is ≥12 chars (micro dot
by fingerprint, addendum 276). `L.loops` sources already declare the
three bg_* stores, so the chaos drill covers the new reads.
