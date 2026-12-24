# R-CL1301 — the quarterly kill drill and the drift survey get the nightly as their caller (F268 / CL-1301)

Session A3, worktree wt-A3, 2026-12-24. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). The row reads `Needs a ruling: no — building it needs none`,
owner eng. Base a29e32533.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/run_full_assurance.py` (at base) carries the
drill's only scheduler, `_maybe_quarterly_kill_drill(run_on)` (line 34), and the survey's,
`_run_drift_survey(run_on)` (line 59), both called from its `main()`; `scripts/run_health_checker.py`
line 1152 reads `from adaptive_apex.health.full_assurance import run_full_assurance` and never runs
the script. So the drill "rides the nightly on a 90-day gate" (addendum 283, 2026-09-16) is false.

1. *Our own cached data:* `data/health/adversarial_runs.jsonl` (live tree) holds ONE row,
   `KD-2026-09-16-SHADOW` PASS (rcp:35e067b89d19); `data/health/drift_surveys.jsonl` newest
   `run_on` 2026-10-16. The drill was due 2026-12-15 and did not fire. **This step answered.**
2. *Docstrings:* `run_kill_drill.py` says "This is the mode this script runs unattended";
   `run_drift_survey.py`'s row says `"by": "... (nightly via run_full_assurance)"`. Both claim an
   unattended caller that does not exist — a contradiction between the docstrings and the
   nightly (clause (a)).
3. *Provenance and scope:* addendum 283 recorded the intent (G-05, G-18); no declared gap.
4. *Consumer:* `reporting/l_emitter._cal` printed a literal `"quarterly (never yet run)"` /
   "no drill on record" beside a drill on record — a second reader that never read the store.

## 2. Differential

* **(a) The hooks have no scheduled caller** (the nightly moved to the module; the script is
  hand-only). Evidence for: the two stores stop on the script's last hand-run date (2026-10-16
  survey; the drill's only row is its first run); `grep` finds `_maybe_quarterly_kill_drill`
  called only from the script's `main`.
* **(b) The drill runs but fails before writing.** Evidence against: the drift survey, an
  independent hook beside it, stopped on the same day; and the real drill, run on a tmp root with
  the live `config/system.yaml`, PASSES all four legs (plant 2 of the test).
* **(c) The 90-day gate is mis-read** (e.g. an unparseable date). Against: the one row's date
  parses; days since it are 99 on 2026-12-24, so the gate would fire.

(a) is the gap; (b) and (c) are refuted by the measurements named.

## 3. Gap (R3)

**Missing:** a scheduled caller for MX-08's quarterly kill drill and for the recurring drift
survey. **Today, in its absence:** neither runs unless a person runs `scripts/run_full_assurance.py`
by hand; the emergency stop has been exercised once, in shadow, 99 days ago, and the L report
says it never ran.

**What the mechanism does that the check does not require:** one due rule in one module
(`adaptive_apex/health/scheduled_drills.py`) that both callers use, so the nightly and the
one-touch script cannot drift apart again; a failed drill names its failed legs on the night's
line, and a hook that raises is named with its exception without stopping the survey or the
night; the drift survey's row names the caller that really ran it; the L report's calendar line
is read from the store (last drill, next due date) instead of a literal.

## 4. Classification

Not money, not a venue order (the drill is SHADOW only: `live=False` on every call, the scratch
switch file is a temp dir), not the universe or compliance, no §51/§46.3 amendment, no
append-only rewrite (the two stores are appended exactly as the scripts already append them),
no external send, **no new number** (`QUARTER_DAYS = 90` is moved unchanged from
`run_full_assurance._QUARTER_DAYS`, MX-08's "quarterly", chosen a priori as the clause's own word).
Proceed.

## 5. Pre-mortem

*Assume this failed in a month — why?*
* The nightly runs from a release whose `scripts/` lacks the drill scripts. Mitigated: a release
  is an export of a commit and carries `scripts/`; a missing script raises inside the guard and
  the line names it.
* The drill row is written but nobody reads a FAIL. Partly mitigated (the night's line, the L
  calendar); a health question grading the drill does not exist — LEFTOVER, below.
* The drill writes the live receipt chain every quarter. That is the drill's existing contract
  ("receipt BEFORE the store row counts"); the nightly root is the live root.
* A test drives the nightly's `main()` in a tmp cwd: the hook then writes under that tmp root
  only (root `"."`), and the receipt chain of a non-live tree is unanchored (`receipts.anchor_dir`).

## 6. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| A | Commission Delegated Regulation (EU) 2017/589 (RTS 6), OJ L 87/417, 31.3.2017, https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R0589 — primary legal text, read in full 2026-12-24 (1,143 lines as text, sha256 73777e473d76) | Art. 12(1): *"able to cancel immediately, as an emergency measure, any or all of its unexecuted orders"*; Art. 14(2)(e): business continuity includes a *"usage policy regarding the functionality referred to in Article 12"*, and 14(4): *"review and test its business continuity arrangements on an annual basis"*; Art. 10: stress tests of the Art. 12-18 controls carried out *"in such a way that they do not affect the production environment"*; Art. 16(4): *"periodically test its communication channels"* | a kill function must be tested on a schedule, and the test must not touch production — the drill's SHADOW mode is the right unattended form |
| A (argues the other way) | the same text, Art. 9 and 14(4) | the regulator's cadence for testing is **annual**, not quarterly | MX-08's quarterly clause is stricter than the regulatory floor; this build changes neither, it only makes the ruled cadence run |

The SEC's Knight Capital order (Release 34-70694), cited by the auditor, was not read in full by
this session: NOT USED.

## 7. Reconciliation

The **vault/ledger** (addendum 283) ruled the drill onto the nightly on a 90-day gate; the
**code** placed the gate in the hand-run script, which the nightly does not run — an **unbuilt
intent**, not a stale document (the record was right about what was wanted). The **research**
agrees on scheduled testing of the kill function outside production and disagrees only on the
cadence (annual floor against the estate's quarterly), which this build does not reopen.

## 8. Own measurement

**Measured on this tree, store named:** live tree `data/health/adversarial_runs.jsonl`, 1 row
(`KD-2026-09-16-SHADOW`, PASS, legs fire/latch/refuse/release_record all true); live tree
`data/health/drift_surveys.jsonl`, newest `run_on` 2026-10-16. `grep` over `adaptive_apex/`,
`scripts/` and `tools/` for `_maybe_quarterly_kill_drill|run_kill_drill|run_drift_survey`: called
only from `scripts/run_full_assurance.py` and `scripts/mc_cl230_kill_switch_missing_file.py` (a
gate's own world). The real drill, run by plant 2 on a tmp root with the live
`config/system.yaml`, PASSES.

## 9. Simulation leg

**Simulation leg (planted run):** `tests/test_cl1301_scheduled_drills.py`, 13 nodes. On HEAD
a29e32533, 12 plants RED and 1 twin GREEN (`research/data/R-CL1301/plants_on_head.txt`); after
the build, 13 passed. No figure, threshold or policy moves (the 90 days is moved, not changed),
so no `mc_` gate is owed.

## 10. Break-test

* Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none —
  nothing is fitted, chosen or priced.
* A settled ruling it re-opens: none — it builds addendum 283's stated intent; the drill stays
  SHADOW, `--live` stays the operator's act.
* An existing module it duplicates: none — `capability_inventory --check kill_drill` names only
  `scripts/run_kill_drill.py` (called, not copied) and the CL-230 gate; the due rule is MOVED out
  of `run_full_assurance.py`, leaving one copy.

**Agreement:** the store, the ledger's intent and RTS 6 agree that the kill function is tested on
a schedule and outside production; they DISAGREE only on the cadence (RTS 6 annual, MX-08
quarterly), and the build keeps the estate's own stricter clause.

## LEFTOVERS

* No health question grades the drill: a drill that stops firing again, or FAILS, shows on the
  nightly line and the L calendar but turns nothing AMBER. A candidate fault row, to be drafted
  through the door.
