# R-CL349 — the batch-station monitors could not come out the other way

*Session adaptive-apex-oneclick-prod-07, cluster F20-HEALTH-ESTATE, 2026-10-22. Pre-registration
`artifacts/mc_cl349_station_footprint/preregistration.md` (written and hashed at HEAD 3248613 before
any code; one dated amendment, also before any code). Gate `scripts/mc_cl349_station_footprint.py`.*

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/monitors.py` `_batch_station`:
*"if not ctx.exists(module)"* … *"batches = ctx.jsonl(\"data/batches/batch_001.jsonl\")"* … *"return
_c(GREEN, f\"{station}: module present and batches on record"*. It serves Q24.C1 (edge map), Q25.C1
(family conventions), Q28.C1 (spec ensemble) and Q29.C1 (nested regime test).

1. **Our own cached data** answered it, and moved the row's figure. Measured 2026-10-22:
   `data/batches/batch_001.jsonl` was last written **2026-08-28**, so the GREEN rested on a file frozen
   for eight weeks as well as on a module's existence. The judged-row stores show what each station
   actually wrote: `regime_weights_in_sample` (edge map) on every row from 2026-09-17/18, `mechanism`
   on every row from 2026-10-16/19, `judged_object` (the ensemble station) on **0 of 5,511** rows,
   including the 11 the running loop wrote on 2026-10-20 and 21.
2. **The failing thing's own docstring** asserted the opposite of (1): *"its outputs live inside
   batch/post_test rows"*. Nothing read them.
3. **Provenance and its scope.** `regime_weight_test.py`'s own docstring: *"Its call site is in
   `scripts/loop_background.py`'s per-cell stage … the wire is registered as a row blocked on F19, not
   made here"* — register row L21 `CR-REGIME-STATION-WIRE`, OPEN. So Q29 has graded GREEN a station
   its own module says is not called.
4. **Who consumes the value.** The four receipts reach the harness ledger, `receipt_findings` (a RED
   files a work order), and `question_proof.py`, which on 2026-10-07 listed all four as UNPROVEN.
5. **The store that records what happened.** The creation daemon's pid record
   (`data/daemon/creation.pid.json`): every standing loop runs release **r20261017-556c49d**, which
   predates F12's wiring commit 4c2c6d8 (2026-10-20 20:05). So the ensemble station is wired in HEAD
   and **not running in production** — a fact only a records-based check can see.
6. **The ledger.** CL-349 is a re-discovery of **CL-119** (logged 2026-10-07 by the F11 session,
   verified by F20, folded onto L14 `CR-CHECK-CAN-ANSWER` as its open item (d)). R2: the existing
   disposition was read before acting; this build closes both rows' defect, and item (d) of L14.

Step 6 answered; the defect claim SURVIVES every step (R4 (b): nothing explained it away).

## Differential

| candidate gap | evidence that separates |
|---|---|
| (i) the monitor has no input that depends on the station being called | the old check's GREEN on worlds where the station's key is stripped: **measured GREEN on 300 of 300** planted worlds per seed (F9) |
| (ii) the monitor reads the right input but a stale copy (a K04 STALE-INPUT, like CL-84) | refuted: refreshing `batch_001.jsonl` would not move the verdict, because no batch row carries any station's output (the file holds 2026-08-28's batch summaries) |
| (iii) the stations themselves are broken, the monitor fine | refuted for Q24 and Q25 (their keys are on every current row) and confirmed as a SEPARATE fact for Q28 (deploy lag) and Q29 (no caller) — which the monitor must report, not cause |

(i) is the gap; (iii)'s two true halves are what a working monitor should now SAY.

## Gap (R3)

**Missing:** any reading of the station's own output. **What the system does today in its absence:**
grades four stations GREEN on existence, so a skipped station (CL-51 for weeks; Q28 and Q29 today)
reads healthy, and `question_proof` can only ever call the four UNPROVEN.

**What the mechanism does that the check does not require:** (1) the cause of an absence, read from
the code the daemon is RUNNING (DEPLOY_LAG / SKIPPED / UNLOCATED), so a RED says whether the fix is a
release adoption or a code defect; (2) value checks a station's own v10 question asks about (edge-map
weights in [0, 1] and citing a counted cell; ensemble members and bets listed; mechanism ruled);
(3) the station's own DECLINED states kept apart from absence, all-declined as AMBER; (4) a declaration
table pinned two ways to the code — a renamed key fails the suite, and the day the loop calls the
nested test the suite fails until its footprint is declared; (5) a K01 benchmark target, so the
nightly benchmark measures this class's discrimination from now on.

## Classification (drill step 6)

None of the eight HALT classes: no money, venue, universe or compliance act; no §51/§46.3 amendment
(no scenario, threshold or criterion is changed — the monitors' QUESTIONS are unchanged, only what
they read); no append-only rewrite; no external send; no new number in a decision path (`TAIL_ROWS`
5,000 is a read depth in a health monitor, chosen a priori with its basis). Health-checker upgrades
are under Hussain's standing permission of 2026-10-05 (build once research is break-tested,
triangulated and simulated).

## Pre-mortem

*Assume this failed in a month — why?* (a) A renamed judged-row key turns a healthy station RED —
guarded: `test_every_declared_marker_matches_the_loop_that_writes_it`. (b) The nested test is wired
and Q29 stays RED NOT_WIRED for ever — guarded: `test_a_station_the_loop_calls_must_declare_its_
footprint` fails on the wiring commit. (c) The creation loop stops judging and the stale last run
reads GREEN — named in every detail (the run and its newest date); liveness is the alive lens's
question, not this one's. (d) Q28's DEPLOY_LAG RED becomes noise while the release waits on
Hussain's GO — it is a true statement that the station he ruled (addendum 814) is not running; the
work order it files keys on the condition and retires when a release carrying the writer is adopted.
(e) The benchmark copy reads the real release's code for the cause — the cause is diagnosis only and
never the verdict.

## Sources

Read from source by a research pass this session; six quotes re-verified by me against the downloaded
PDFs (three needed a loose match only because of extraction artefacts: a line-broken "end-to- end",
split words, and "20%" encoded as glyph codes in the CAV copy).

| Grade | Source | Quote, read from source | What it decides here |
|---|---|---|---|
| A | Just, Jalali, Inozemtseva, Ernst, Holmes & Fraser 2014, FSE | *"a statistically significant correlation between mutant detection and real fault detection, independently of code coverage"*; a test *covers* a mutant if it *"reaches and executes"* it and *detects* it if *"the test outcome indicates a fault"* | A planted skip that flips the verdict measures DETECTION; reachability measures at most coverage |
| A | Inozemtseva & Holmes 2014, ICSE | *"high coverage does not indicate that a test suite is effective"* | Static reach can give a trustworthy RED (not wired), never a GREEN on its own |
| A | Saltzer, Reed & Clark 1984, ACM TOCS 2(4) | *"The acknowledgement that is really desired is an end-to-end one, which can be originated only by the target application – 'I did it', or 'I didn't.'"* | The footprint on the row the station produced is the end-to-end acknowledgement; the file's existence is the per-hop checksum |
| A | Leucker & Schallhart 2009, JLAP 78(5) | *"runtime verification may act as a partner to theorem proving and model checking"*; it is among *"usually incomplete verification techniques"* | Runtime record decides, static reading explains (design C); no records means nothing judged — UNMEASURED |
| A | Armoni, Fix, Flaisher, Grumberg, Piterman, Tiemeyer & Vardi 2003, CAV, quoting Beer et al. 1997 | *"typically 20% of specifications pass vacuously during the first formal-verification runs … vacuous passes always point to a real problem"*; vacuous: *"some subformula ψ of φ does not affect φ"* | The old GREEN is a vacuous pass: "the station ran" did not affect the verdict. Beer et al. quoted second-hand only |
| A | Gurfinkel & Chechik 2010, arXiv 1002.4616 (ACM TOCL) | a property *"is satisfied vacuously by any system that never produces a request"* | "Every row carries the key" over zero rows is vacuous — reads UNMEASURED, never GREEN |
| A | Stanislaw & Todorov 1999, BRMIC 31(1), after Green & Swets 1966 | *"The hit rate … and the false-alarm rate … fully describe performance on a yes/no task."* | The plant (hit) and the twin (false alarm) are both required |
| B | Ewaschuk / Beyer (eds.), *Site Reliability Engineering* ch. 6, Google 2016 — **Google sells cloud and monitoring services** | *"black-box monitoring is symptom-oriented"*; *"what's broken, and why?"* | Shapes, does not decide: footprint = symptom, code reading = cause |
| — | DeMillo, Lipton & Sayward 1978; Kupferman & Vardi 2003 | CITED AND NOT QUOTED (no readable full text) | shapes nothing |

**Argues the other way (A).** Papadakis, Shin, Yoo & Bae 2018, ICSE: *"all correlations between
mutation scores and real fault detection are weak when controlling for test suite size"* — killing
the "station skipped" mutant is NECESSARY for a GREEN that can turn RED, not proof the monitor catches
real faults. Just et al. 2014 themselves: *"17% of real faults are not coupled to mutants"* — a
station that runs and writes a WRONG value is a different fault; the value checks reach some of
those, the correctness clauses needing a mutated station (Q24's held-out feed, Q28's selection) are
not answered and every GREEN detail says so. Saltzer's own limit: "I did it" is not "I did it right".

## Own measurement (derived from data, the stores named)

- `data/loop_state/bg_failures.jsonl` (5,488 rows) and `bg_passes.jsonl` (23), read 2026-10-22.
  **Replayed over all 653 historical runs**: the reader's verdict per run — 390 runs Q24/Q25/Q28 RED,
  261 Q24 GREEN with Q25/Q28 RED, 2 Q24/Q25 GREEN with Q28 RED. **Zero** DECLINED, BYPASSED or
  value-check readings on any real row: every RED in history is a key genuinely missing (the edge map's
  key first appears 2026-09-17/18, mechanism's 2026-10-16/19, `judged_object` never). The old check
  read GREEN on all 653. False alarms of the new reader on real RAN rows: **0 of 653 runs**.
- Live reading (read-only, 2026-10-22), exactly as pre-registered: Q24.C1 GREEN (11 of 11 rows of run
  bg-20261020T113019Z-48400), Q25.C1 GREEN (11 of 11), Q28.C1 RED DEPLOY_LAG (ABSENT on 11 of 11;
  release r20261017-556c49d does not write `judged_object`), Q29.C1 RED NOT_WIRED.

## Simulation

`scripts/mc_cl349_station_footprint.py`, 300 seeded worlds per seed (1–4 runs, 1–25 rows a run, rows
split between the two stores, a seeded share of DECLINED rows), the REAL reader through the REAL
`MonitorContext`; 1,535 checks a seed. Seeds 20261022 and 7 (fixed) and 1022 (fresh): F1–F10 GREEN on
each — hit rate 1.0 on the planted skip (k of n rows, k drawn 1..n), false-alarm rate 0.0 on the twin,
an empty window UNMEASURED, the window the newest run in both directions, F8 identical on a re-run.
**F9 (E, measured, not argued): the pre-build `_batch_station`, loaded from git at 3248613, read GREEN
on 300 of 300 planted worlds — hit rate 0.** Five plants against the gate each turn it RED on the
invariant named (window_all_history → F1/F4/F5/F7; empty_is_green → F3; any_row_suffices →
F1/F4/F10; cause_ignored → F7; value_check_off → F10).

**Missed scenarios the research covers, checked:** antecedent failure (zero records) — F3; a station
that ran on some rows only — F1 with k < n; "ran but wrong" — partly (value checks, F10), the rest
stated as not answered; a static-only GREEN — impossible by construction (no key, no GREEN).

## Benchmark (E, pre-registered)

**NOT MEASURED, and the attempt caused an incident.** The pre-registered run
(`scripts/run_health_benchmark.py --classes K01 --seeds 1,5 --no-fresh --no-record`, started about
11:23 on 2026-10-22) never produced a grade. The runner executes the real nightly in an estate copy
with `GIT_DIR` set to the LIVE repository (`_env`); a git write made inside the copy landed in the
live repository: `.git/config` was rewritten (core.worktree onto the copy, user t) and the copy's
tree was committed to the branch as `fb81af0` "base". The run was stopped by PID; the repair was
approved by Hussain and landed as `dd25f05` (a forward commit, 9141f0d's tree plus a5a3e05's two
documents). The defect is fault **CL-358** (F22-HARNESS-HYGIENE), and no benchmark run is safe until
it is fixed.

What stands in for the E-leg, stated as weaker than it: `tests/test_station_footprint.py`
`test_the_k01_station_skip_plant_is_caught_and_its_twin_is_not` runs the REAL `plant_k01` (the new
`station_skip` target) on a judged-row store and then the REAL monitors on the planted copy and the
twin, on six seeds: the plant reads RED naming the dropped key on 6 of 6, the twin GREEN on 6 of 6.
That proves the planter and the monitor agree; it does not prove the full nightly's grading path
(control copy, twin, receipt naming) grades it CAUGHT. That is owed after CL-358 is fixed.

## Break test (drill step 14)

- **Reused holdout / hindsight labels:** no fitted quantity; the K01 target never plants
  `judged_object` (CL-349's own instance, added to `LOGGED["K01"]`).
- **Small N per cell:** the verdict is per row and deterministic; a one-row run is read as one row,
  and the detail says n.
- **Uncounted trials:** none; the gate's 300 worlds a seed are all reported, failures included.
- **Cost differences:** not applicable (no money path).
- **A settled ruling it re-opens:** none. Release adoption is Hussain's GO (R-CL244-10); Q28's RED
  reports that the ruled station is not running and acts on nothing.
- **An existing module it duplicates:** `spec_requirements.py` grades static reach of spec
  requirements; `question_proof.py` labels questions by their flips; `store_liveness` judges store
  freshness. None reads a station's key on the judged rows. This module is the runtime leg those
  sources call the partner of the static one, and it moves `question_proof`'s four UNPROVEN labels
  by giving them something to flip on.
- **What broke and was fixed before adoption:** the first reading of Q25 against its own v10 question
  showed its label ("family conventions") and module (`family_mechanism.py`) are two owners (R4 (a)):
  the spec's `family_conventions` node is the per-family entry/hold/exit convention, cited at spawn.
  The question's own clause *"Mechanism flag present and ruled?"* is what `family_mechanism` answers,
  so the footprint reads that clause and the detail names the clauses it does not answer (plateau
  recognition, pooling within a bucket version).

## Reconciliation

The **code** (what runs) said GREEN; the **vault** (the spec's `checklist_fields_by_station`, the v10
questions, register rows L14 and L21) said each station must write named fields and that two of them
are unwired; the **research** says an existence check is a vacuous pass and the runtime record is the
end-to-end acknowledgement. Code and vault disagreed because the monitor's docstring asserted a
record it never read — a claim stood in for a reading. The reconciled design takes the vault's
fields, the code's keys, and the records' rows, and lets the runtime record decide.

**Agreement:** all three legs agree that the old check could not come out the other way (the
literature's vacuity definition; the simulation's F9, 300 of 300 GREEN on plants; the measurement's
653 of 653 historical runs GREEN while the key was missing on 651). They agree on design C. They
**disagree** on one point, recorded and not resolved by fiat: the research (Papadakis 2018, Just 2014)
says one killed mutant does not show the monitor catches real faults, while the simulation and the
benchmark measure exactly one mutant shape (station skipped). The disagreement is carried as a stated
limit: the reader proves a station RAN on each row and checks the values its question names; it does
not prove the station is correct.
