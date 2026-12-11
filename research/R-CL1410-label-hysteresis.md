# R-CL1410 — P-R34's labels run without their hysteresis, on one bar, with no history

F327-ATTENTION-LADDER-UNWIRED / CL-1410. Session A15, worktree wt-A15,
2026-12-11. Built on 3ef37e56, rebased onto A12's F323 landing for the
`emission.py` lines. No figure or threshold moves: 1.0x and 5 days are
P-R34's own (ledger, the 2026-09-03 self-resolution, held IN FORCE by
contract Q12). One reading is stated and chosen a priori (Seeding, below);
no ruling is read or self-resolved.

## Route

**The claim, with its file and quote** (vault `05-build/open-items.md`
CL-1410, measured 2026-12-10 by A6, research/R-FABRIC-CONTRACT-2026-12-10.md
section 5): `adaptive_apex/prospecting/timeframe_labels.py:59`
`def apply_hysteresis(standing: str, recent_raw: Sequence[str])` has no
production caller; `adaptive_apex/prospecting/condition_stamps.py:88`
`stamps["timeframe_labels"] = {"1d": {"label": label, "basis": why}}` labels
`1d` only from `raw_label`; no store keeps a day's label.

1. Our own data: `data/prospecting/` (live tree) holds no label history;
   `fabric_ledger.jsonl`'s sentinel LOOK rows carry `vol=` only, not the
   median |return| or the volume the label reads, so the history cannot be
   rebuilt from the ledger (read 2026-12-11, last sentinel row).
2. The failing thing's own docstring: `timeframe_labels.py` header, "A label
   flips only after 5 consecutive days on the other side (hysteresis, P-R24's
   pattern)". The code says the rule applies; nothing applies it.
3. Provenance and scope: P-R34, self-resolved 2026-09-03 (ledger, "P-R34
   timeframe-suitability labels ... 5-day hysteresis (P-R24 pattern)"), held
   in force by Q12 ("okay", R-FABRIC-CONTRACT section 4, C-O4).
4. Consumer: `adaptive_apex/research/creation_feedback.py` `prior_order`
   reads `stamps.timeframe_labels[bar].label` through
   `spawn_priors.family_bar_prior` and reorders creation's cells by it. The
   label is load-bearing for the try-order, never a gate.
5. Store of what happened: the table is overwritten daily; no history.

Step 5 answers: the defect claim SURVIVES (clause (b)): nothing explains the
missing caller.

## Differential

- **G1: the rule is unwired and there is no store to wire it to.** Evidence
  for: no caller (grep), no history store (ls), ledger rows lack the inputs.
- **G2: hysteresis is not needed because the raw label is already stable.**
  Evidence that separates: the own measurement below finds 0 raw flips over
  120 days on 47 replayable rows. G2 is TRUE OF TODAY'S INPUTS and does not
  dispose of G1: the rule is ruled, the reader (C-O4) cannot verify "zero
  flips with fewer than 5 contrary days" without a history, and the inputs
  that would move the label (a registry cost change, a short-history
  listing, the 73 crypto rows the replay could not read) are exactly where
  a raw label would flip. G1 is the gap; G2 is a finding about its present
  exposure.
- **G3: only `1d` is labelled because intraday cannot be measured at L0.**
  True (the sentinel reads daily closes), and CL-24 (ledger) declined to
  extend the label's coverage ("no leg validates range/cost as a selector").
  So the four other bars are not to be ESTIMATED; their ABSENCE is to be
  stated. Today a missing key reads as "never considered".

## Gap

Missing: a per-day record of the raw 1d read and a caller that derives the
standing label from it under the 5-day rule; a stated label for the four
intraday bars creation hunts. Today in its absence: every stamp is one day's
raw read, a flip cannot be counted, and four of five hunted bars carry no
label at all.

## Classification

Prospecting stamps (P-R38: priors, never gates) and a new append-only store
of our own reads. Not money, a venue order, the universe, compliance, a
§51/§46.3 amendment, an append-only rewrite, an external send, or a new
number in a decision path (1.0x and 5 days are P-R34's). Inside the
delegation interval.

**Seeding, chosen a priori (R1):** UNMEASURED is an absence (P-R34: "never
guessed"), not a side; the first measured read fills it and is not a flip.
A flip is SUITABLE<->UNSUITABLE only. The alternative (an UNMEASURED
standing leaves only after five same reads) would show measured rows as
UNMEASURED for four days, contradicting UNMEASURED's own definition, and
would move today's try-order at deployment. `apply_hysteresis` is unchanged.

## Pre-mortem

*Assume this fix failed in a month. Why?*

- **The registry toll changes and the label lags five days.** That is
  P-R34's rule doing its job (a toll change is read like any other contrary
  run); the raw read rides the stamp (`raw`) so a reader sees it at once.
- **Data disappears and a stale SUITABLE persists.** Ruled behaviour
  ("absence of evidence is not evidence of a flip"); the stamp carries
  `standing_since` and today's raw UNMEASURED so the staleness is visible.
- **The store tears under two writers.** Every row goes through
  `locked_append.append_line` (F200 / CL-100). An unparsable line is counted
  (`label_history_unparsed` in the tick result), never fatal.
- **The store grows without bound.** ~120 rows a day, ~44k a year, read
  once per tick; named, not capped here.
- **A row leaves the table and returns.** The replay runs over recorded
  reads in date order, so "consecutive" means consecutive reads on record;
  stated in the module.

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | P-R34's own bases as graded in its spec entry (ledger, 2026-09-03 self-resolution): in-house toll arithmetic A-, Novy-Marx & Velikov (2016, RFS) A | a signal whose trading cost exceeds its capture is not worth trading; the label's 1.0x toll test | the label's rule, not the hysteresis |
| A | Ledger CL-24 (Corwin & Schultz 2012, JF, cited there) | the high-low range carries the spread itself; no leg validates range/cost as a selector, so coverage is not extended | why the intraday bars are UNMEASURED, not estimated |
| E | P-R24's hysteresis pattern (5 days, a priori, `timeframe_labels.HYSTERESIS_DAYS`) | a label should not flip on one day's noise | the window; chosen a priori, not re-opened here |
| E | The other way: the lag every hysteresis carries (a debounce answers a REAL change HYSTERESIS_DAYS - 1 reads late), with our own replay (Own measurement, G2: 0 raw flips in 120 days on 47 rows) as its support today | the rule costs response time and, on today's full-history medians, buys little stability | argues the build changes nothing now; it does not argue the ruled rule should stay unwired. Mitigated by carrying the raw read on the stamp |

## Reconciliation

Code (what runs): raw labels, `1d` only, no history. Vault/ledger (what was
ruled): P-R34 with its 5-day rule, in force by Q12; CL-24 keeps coverage at
1d. Research (what is known): the toll test is graded A; the window is E.
They disagree on one point, and the cause is **an unbuilt intent**: the rule
was built and tested on 2026-09-03 and never given a caller or a store.
Reconciled: wire the ruled rule as written, add the store it needs, state
the intraday absence, change no figure.

## Own measurement

Measured on this tree (wt-A15, 3ef37e56) against the live stores (read
only): `targeting_table.json` 2026-12-11, 120 rows. For every row with a
cached daily series (`data/cache/<sym>_daily.csv`): replay
`compute_sentinel` + `raw_label` at each of its last 120 cached days
(scratch `cl1410_measure.py`). **47 rows replayed, 0 raw flips, 0 standing
flips.** The other 73 rows (crypto) have no daily cache under that name:
their flip rate is UNMEASURED, not zero (R4 clause (c)).

Plants on HEAD 3ef37e56 (HEAD export in scratch, PYTHONPATH-first):
`tests/test_cl1410_timeframe_label_hysteresis.py`: all 10 RED; the tick
plant fails on the flip itself (`assert 'UNSUITABLE' == 'SUITABLE'`), the
stamp plants on `stamps_for() got an unexpected keyword argument
'label_history'`, the bar plant on the missing bars. After the build: 10/10;
with the neighbouring stamp and tick files (overlay adoption, CL-1403,
CL-1406, sentinel-and-emission, futures parallel tick): 64 passed. Rebased
onto A12's F323 landing (34158ec9, synced 7440e7f4): the same files plus
`test_cl1417_table_row_provenance.py`, 81 passed.

Focused set (`suite_time.py focused --scanners`, 86 files for 6 paths):
1367 collected, 1364 passed, 1 failed (OWN:
`test_cl544_nul_tail_readers.py::test_no_standing_loop_reads_a_row_store_unguarded`
named the store reader's bare `json.loads`; it now reads through
`governance/jsonl_rows`), 2 errors at setup
(`test_cl907_import_check_blind_spot` plant, `test_cl594_cl605_tree_lifecycle`
add), ENV: both pass alone, and neither imports a file of this build. After
the fix: those five files, 37 passed. Live lane: 9 collected, 9 passed.

## Simulation

**Simulation leg (planted run):** tests/test_cl1410_timeframe_label_hysteresis.py

No mc_ gate owed: no figure, threshold or policy moves (drill step 13). The
seeding reading is pinned by its own twin
(`test_twin_first_measured_read_seeds_the_label_and_is_no_flip`).

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials: n/a,
no estimate is made and no trial is run; the history records reads made by
the tick, with the tick's own day. Cost differences: none; the toll is the
caller's, unchanged (the forex/commodity 320 bps fallback the audit named
is a separate defect at the caller, not touched). A settled ruling it
re-opens: none; P-R34 is applied as ruled and CL-24's coverage decision is
kept (UNMEASURED, never estimated). An existing module it duplicates:
`capability_inventory --check "label history"` returns no module;
`--check hysteresis` names none that calls `apply_hysteresis`; the fabric
ledger cannot carry the inputs (Route 1).

**Agreement:** code, vault and research agree the 5-day rule is ruled and
unapplied; they DISAGREE on its present value: our own replay finds 0 raw
flips over 120 days on 47 rows, so the hysteresis protects little today.
That is recorded as the finding about exposure (R3), not as a reason to
leave a ruled rule unwired; the 73 crypto rows remain unmeasured.
