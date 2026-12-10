# CL-1366 — the point-in-time companion is handed the live judge's objects as they are (F313)

Session A7, worktree wt-A7, 2026-12-10. Batch B-2026-12-10 (Hussain "yes", relayed by amos-assistant).
The ruling half (judge ruling 12) is answered PROVISIONALLY by the four-step note
`research/R-CL1366-1-companion-scope.md`; this note is the drill's record of the build.

## Route (R4, read in order)

The defect claim, with its file and quote: `adaptive_apex/research/pit_companion.py` `compute`,
`fn = fn or rs.SINGLE[family]` and `p = fn(_StepView(cut, i), i, dict(params), p)` run the POINT rule
on whatever params arrive, and `if last is None or last < window_end:` compares a date with a
timestamp as text.

1. Our own cached data answered first: `data/loop_state/bg_failures.jsonl` (measured 2026-12-10): 12
   judged rows carry a companion; 9 not_applicable, 2 DEFERRED, 1 FAILED `KeyError: 'N'`, 0 served;
   `data/trials/pit_companions.jsonl` does not exist.
2. The module's own docstring: *"THE KEY is (family, candidate params, window_start, window_end)"*.
   It names candidate params and no station; it was written for points (F199, before CL-721).
3. Provenance and scope: CL-858 was marked FIXED on *"produces figures once a release carrying
   a20cfd60 is adopted and one sweep has run"*. Both hold (release 0ba5bb7e adopted 2026-12-08,
   addendum 1651) and 0 figures exist. Clause (a): the contradiction is the finding.
4. Consumer: `pit_replay.replay_judged` hands it `derived_params(... judged_object=station)` for a
   station, and `scripts/loop_background.py` sets `JUDGED_OBJECT = "station"`. The step that answered.

## Differential

- **G1, the input shape** (chosen): the companion runs the point rule on a station dict and reads an
  intraday stamp as text. Evidence: the FAILED reason is exactly `KeyError: 'N'` on a station key, and
  the DEFERRED reason names "ends 2026-12-09, before the window's end 2026-12-09 21:00".
- **G2, a stale cache** (CL-858's mechanism, rejected): the cache reaches 2026-12-09 through the
  producer's pass record (`refreshes.csv` sha256 5b38e965eafe4083) and a point key over the same
  daily window is SERVED (step 1 of the four-step note, S-b), so the cache is not the cause.
- **G3, the companion never called** (rejected): 12 rows carry its block, so the wiring runs.

## Gap

What is missing: a companion that computes on the object the judge judged. Today, every
station-judged US trend row records FAILED and every intraday one DEFERRED. Neither is appended, so
every look retries and fails the same way, and the ruled survivorship comparison (F199 / CL-58 (b))
produces no number on a live row.

## Classification

Record-only research figure (`decides: False`, `forward_evidence: False`), no money, no venue order,
no universe or compliance change, no §51/§46.3 amendment. One new figure-bearing constant is NOT
introduced: the intraday branch adds a state, not a number. The ruling half (ruling 12) is
self-resolved PROVISIONAL under addendum 718, routed to amos-assistant with its break-test.

## Pre-mortem

Assume this failed in a month. (1) The station figure is computed but nobody can read it because the
key string is the whole spec: true, and accepted, since the key is the lookup and the record carries
`object` and `params`. (2) An intraday row reads UNMEASURED and someone reads it as "no inflation":
the reason says the opposite in words. (3) The averaged engine drifts from the replay's: pinned by
the I1 twin (0/1 path equals the point engine to 1e-12). (4) A ma_cross station takes ~100 s per key
on a contended loop: measured, stated, and once per key.

## Reconciliation

Code (what runs): the replay replays a station on `step_paper_averaged` (CL-721), while its companion
ran the point rule. Vault and ledger (what was ruled): addendum 1316 asks for *"the same rule"* over
the point-in-time population; CL-858 assumed figures would follow from the cache alone. Research (what
is known): Lo 2002 (A) and Aiolfi, Capistrán & Timmermann 2010 (A) in the four-step note. Why they
disagreed: an unbuilt intent. F199 was built for points before CL-721 moved the replay to the
station, and nobody carried the companion across.

## Sources and measurement

| A | Lo 2002, *FAJ* 58(4): figures at two frequencies need a conversion (full text, four-step note §2) |
|---|---|
| A | Aiolfi, Capistrán & Timmermann 2010: a combination is its own object (full text, four-step note §2) |

Measured on our stores (derived from data): the census above and the four-step note's step 1
(`research/measure_cl1366_companion_scope.out.json`).

**Simulation leg:** scripts/mc_r_cl1366_1_companion_scope.py

**Simulation leg (planted run):** tests/test_f199_pit_companion.py

**Agreement:** the three legs agree on the build. The census (0 of 12 companion blocks served, the
FAILED and DEFERRED reasons exact), the planted run (four plants RED on 7eb69135, GREEN after), and
the gate (`artifacts/mc_r_cl1366_1/run1.json`: parity 1.8e-14; the cited point off the station by
0.020 to 0.054) all name the input shape, not the cache. They disagree in one place, the intraday
half. The sources include a dissent (B) that the bias exists at every bar, so the build records
UNMEASURED there and never a figure. That reading is PROVISIONAL (R-CL1366-1).
