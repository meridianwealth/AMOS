# CL-395 — pre-registration (written 2026-10-26, before any code)

Session adaptive-apex-oneclick-prod (CL-395, cluster F50-PASS-CANNOT-BE-REVOKED).
The SHA-1 of this file is written beside it before the first line of the build.

## The gap (R3), named before the build

The ruling (ledger addendum 665 section 1, Hussain, "void them") makes four
MXNZAR.FOREX strategy ids "VOID as not evidence and out of the forward book".
`config/void_evidence.yaml` carries it; `adaptive_apex/testing/forward_holds.py`
`voided` is its one reader. Nothing makes a reader of
`data/tester/registry.jsonl` ask it: the registry has no reader of its own,
each consumer opens the file and iterates it whole.

Measured 2026-10-26 at HEAD 4ea05819, before the build: 38 tracked source
files name the registry; 6 mention the void list (`forward_holds`,
`forward_lane`, `held_book`, `t0_parity_run`, `t1_paper_run`, `loop_tester`).
What the system does today in the void list's absence, per acting reader:

* `scripts/t2_live_run.py` — evaluates and budgets both live void ids every
  cycle (`t2_status.json`: S-BG-7900 and S-BG-7903 read `HOLDING_AT_T1`), and
  POOLS their paper fills: S-BG-7900 is a member of `stretch_reversion|ibkr`
  beside S-BG-7669 (CHFSGD) and S-BG-7685 (CHFZAR), so void evidence enters
  the pooled n and CI two non-void strategies are judged on.
* `adaptive_apex/testing/forward_judge.py` `judge` — judges every registry row,
  void ids included, and can append stage events for them.
* `adaptive_apex/research/creation_feedback.py` — the family-fade map and the
  forward regime weights read void ids' periods and paper returns.
* `adaptive_apex/prospecting/boundary_learning.py` `run` — decay flags join
  void ids' open lessons to their instrument, and the flags refold the odds.
* `scripts/measure_strategy_metrics.py` — publishes replay metrics for void ids
  as measurements (`strategy_metrics.json` carries both).
* `scripts/measure_proxy_fidelity.py` (shadow) — replays void ids.

## The mechanism (and what it does that a check does not require)

1. ONE reader: `adaptive_apex/testing/forward_registry.py` `read(root)` returns
   the registry split into `live` rows and `void` rows, each void row carrying
   its ruling, so an acting consumer can NAME what it left out (silence is not
   an explanation). The void list is read once per call through
   `forward_holds.voided` (no second parser).
2. The six acting readers above read through it. A void id is refused by
   name: T2 writes state `VOID` (after the forward-judge stage refusal, so the
   stage record's X3 agreement is unchanged), contributes to no pool, no
   deployment, no exchange rate; the judge, creation feedback, boundary
   learning, metrics and proxy fidelity skip it and report it.
3. A census (`adaptive_apex/governance/registry_reader_census.py`, held by a
   test): every tracked source file under `adaptive_apex/`, `scripts/`,
   `tools/` that names the registry path is one of MEDIATED (reads through
   the accessor), VOID_AWARE (calls `voided(` / `hold_reason(` itself —
   verified in the file's text), GATE (`scripts/mc_*`, `scripts/break_*`,
   declared measurement scripts, never a standing loop's decision path),
   or DECLARED with a checked reason (observers: health counts, provenance
   lists, docstrings). Anything else fails. This is the part no check today
   requires: it keeps the NEXT reader honest, which is the class (CL-279's
   shape — one ruling, honoured by some stages and not others).

## The gate, `scripts/mc_cl395_void_reach.py` — matrix, exhaustive (fixed seed 0)

Plants, each in its own temporary root (never the live tree):
* P1 T2: a planted root with a void id sharing a pool with a live id. Under
  the build the void id reads `VOID`, is in no pool, and the live id's pool n
  excludes its fills. TWIN: the same root with the void list empty — the id
  is pooled (proves the plant reaches the pooling path).
* P2 forward judge: a void id with a decay lesson — no stage event is written
  for it, and it is named in the pass's `void` report. TWIN: void list empty —
  the id is judged.
* P3 creation feedback: a void id's falling period — absent from the family
  fade; TWIN counts it.
* P4 boundary learning: a void id's open decay lesson — no decay flag on its
  instrument; TWIN flags it.
* P5 metrics: the void id is not in `metrics` and is named under `voided`.
* P6 census: a planted reader that names the registry and acts without the
  accessor reads a FINDING; its twin, routed through the accessor, reads none.
Mutant M1: an accessor that returns every row as live must turn P1-P5 RED.
Live leg (read-only): the accessor over this tree names exactly the void ids
the registry holds (2 at measurement); the pool `stretch_reversion|ibkr`
loses S-BG-7900's fills and keeps S-BG-7669's and S-BG-7685's; the census
over this tree reads zero findings.

Verdict GREEN only if every plant and twin is as predicted, M1 is caught by
every plant P1-P5, and the live leg is as predicted. The verdict names how
many plants ran. Two runs must produce identical records.

## Pre-declared limits

* Static census: a reader handed registry rows by a caller, or the path by an
  imported constant outside a gate, is invisible to it.
* A missing void file voids nothing (the existing `voided` contract): a
  deletion lifts every void silently. Not changed here; stated.
* Lifting a void has no schema yet (the file says a lift is a later dated
  entry; `voided` reads none). No lift exists; stated.
