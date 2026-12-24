# R-CL1094 — the 27 never-GREEN gates, each routed; five enter R-CL958-1's class

Session A4, worktree wt-A4, F118-RELEASE-GATE-CLEARING / CL-1094, 2026-12-21. Built on cce151a0
(synced from 17232239). Claim PROVISIONAL on research/R-CL1468-1-j5-on-a-shared-machine-four-steps.md
(READY), units `adaptive_apex/governance/accepted_reds.py` and its tests. Research, build and proof in
one note. Per-gate dossiers: `research/cl1094/dossiers_A_B.md` (three read-only agents of this
session, spot-checked; every fact an entry cites was re-read by A4 before the entry was written).

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md`, CL-1094: *"27 gates that have
never read GREEN in any recorded run are selected as release gates ... so each fails every promotion
that selects it and no row carries it"*, and its remedy cell: *"each must be entered under R-CL958-1
where eligible (settled row, recorded run, a reader), repaired, or taken to its own row"*.

- Step 1, our own data (**measured** 2026-12-21, `research/cl1094/census.py` over the live
  `data/governance/gate_verdicts.jsonl` and `promotion_acts.jsonl`, output
  `research/cl1094/census_2026-12-21.txt`): all 27 still on disk; none GREEN on head since the row was
  written except two that read GREEN in early runs (cl22 4, f12_station_rejudge 7) and TIMEOUT now;
  16 read RED, 10 read TIMEOUT, cl894 reads RED at about 7,000 s; 24 of 27 are in the newest
  promotion's `new_failures` (commit 481c7dfe). `mc_f85_four_steps` was entered by hand today
  (R-CL797-1, 0b713dd9), so it is out of this build.
- Step 1, each RED gate run once on 17232239 (`research/cl1094/red_runs/`, with the release's date
  flags for cl780 and r_cl1021_1, 2026-12-21 22:52-23:05Z, beside the solo timing run of section 7).
- Step 6, the ledger: R-CL958-1 RATIFIED in addendum 1542 item 16 (*"a step-4 result gate on a RULED
  or CLOSED row enters accepted_reds with exactly its recorded run's RED clauses"*); the code admits
  `CLASS_SETTLED = {FIXED, CLOSED, RULED, RATIFIED}`, and the note's section 5.1 excludes blob-pinned
  replays and OPEN rows. Addendum 984 is the ruled budget route for a TIMEOUT (section 7).

## 2. Differential

| Candidate gap, per gate | Evidence that separates | Gates |
|---|---|---|
| D1. The class was never applied: a step-4 result gate on a now-settled row, its RED its scored result | today's clauses equal a committed record's; the row FIXED/RULED | cl1006, cl910 x2, cl955, cl973_1 |
| D2. The row is still PROVISIONAL or has no row, so the class cannot apply | the row's Status / ledger | cl946_verdict_first, cl946_slot_trial, cl964_1, s13_neff |
| D3. A superseded or answered research gate: its record is GREEN/PASS or UNSOUND, a successor carries the result, and nothing retires the old file | the note names the successor; the record is not RED | cl780 (r2), rcl978_1 (round 2), rf193 (v2), r_cl1021_1 (blob-pinned, answered GREEN), cl993 (GREEN record; decision built), cl994 (PASS record; reads its own build) |
| D4. A harness misread: a refusal on the gate's own argument read RED | rc 1 from `raise SystemExit("REFUSED: --sha256 ...")`, unseen by `signal_of` and `_arg_refusals` | cl964_1 |
| D5. A new red on a PASS record | J unknown; the tail cuts the invariants | cl894 |
| D6. Not a verdict at all: the 900 s default cap | TIMEOUT on every recent run | the 10 TIMEOUT gates (section 7) |

The evidence that separates D1 from D3: a D1 gate's record READS the RED it reads today; a D3 gate's
record reads GREEN, PASS or no verdict, so there is no RED for the class to accept.

## 3. Gap (R3)

**Missing for D1:** five class entries R-CL958-1 already authorises. **Today, in their absence:** each
of the five fails every promotion and close that selects it on a RED that is its ruled, recorded result.

**What the mechanism does that the check does not require.**
- Each entry's clauses are RE-READ from its committed record by the tests, not from today's run, so an
  entry cannot drift from the run it cites (`test_each_entry_carries_exactly_its_recorded_runs_red_clauses`).
- Each reader is fail-closed on its own print's invariants: cl1006 checks the printed count against the
  six lines; cl910 refuses a planted run or a missing seed; cl955 refuses VOID and names a dead plant;
  cl973_1 refuses the early `RED:` refusals with no record and names a plant that did not fail.
- A clause outside the set, a TIMEOUT or a GREEN still fails the promotion (the twins).

D2-D6 are NOT built here. Each is routed in section 9.

## 4. Classification

Engineering under a ratified class ruling (R-CL958-1, addendum 1542 item 16), the same act as the
CL-1151/1152/1451 entries (ec7336c0). No money, venue order, universe or compliance; no §51/§46.3
amendment (no gate, threshold or criterion is changed); no NEW NUMBER in a decision path (every clause
is read from a committed record). Not a retirement: a class entry keeps the gate selected and still
fails it on any other clause. CL-1218's per-gate retirement, which IS Hussain's, is not taken.

## 5. Pre-mortem

Assume these entries are wrong in a month. Why?
- A gate moves (a code change under it) and now reads a DIFFERENT RED: the reader names the new clause,
  it is outside the set, the promotion fails. Covered by the twins.
- A gate reads its accepted clause RED for a NEW reason (the same name, a different cause). The class
  cannot see it; that is R-CL958-1's ratified limit (its note section 5.1, S1/S7 rot), not reopened here.
- cl955 and cl973_1 read the live stores (a hard-coded cache path; `--live`): in a release root without
  them they would print something else. The reader then reads UNREADABLE and the gate fails as before,
  so no false accept; stated, not built.
- cl973_1 writes a new record into its own tree on each run; the release's record shield (F22 / CL-1010)
  takes the bytes to scratch.

## 6. Research, graded

No new question: the class, its readers and their limits were researched under R-CL958-1
(`research/R-CL958-1-step4-gates-as-release-gates-four-steps.md` section 2, sources fetched there).
Leaned on here, at the grade given there:

| Grade | Source | What it carries here |
|---|---|---|
| B | S3, *Software Engineering at Google* ch. 14 (Google sells cloud build and CI) | a check whose blessed output is its expectation: the recorded run is the blessing |
| B | S4, Schultzberg et al. 2024 (Spotify sells Confidence) | classes declared before the experiment; only the regression class vetoes |
| A | S7, Habchi et al. ICST 2022 | the other way: a non-blocking class moves the red away from whoever could act on it; bounded here by the fail-closed readers and the record-derived clauses |
| C | S1 Fowler | shaping only; never leaned on |

## 7. The TIMEOUT gates (D6) — measured separately

Addendum 984's route (one solo run, a budget of 3x it) is the ruled remedy. The 10 TIMEOUT gates and
CL-1148's `mc_cl245_weekly_cadence` are being timed ALONE, serially, cap 3,600 s
(`research/cl1094/measure_solo.py`, output `research/cl1094/solo_2026-12-21.out.jsonl`, started
2026-12-21 ~22:45Z). Their budgets are a later act of this cluster, from that record, by the CL-1093
rule; a gate that reads RED alone is then routed by this note's differential.

## 8. Reconciliation

- **Code** (what runs): `accepted_reds` reads exactly CLASS_ENTRIES once `CLASS_RULING_ADDENDUM` is set
  (1542); before this build none of the five had an entry, so `judge` returned *"no accepted-RED entry"*.
- **Vault and ledger** (what was ruled): the class was ratified for any settled row's result gate. On
  2026-11-30 the note excluded cl910 x2 and cl955 ONLY because their rows were open (its lines 397-399);
  CL-910 is FIXED (addendum 1441, R-CL99-1..5 RULED under 1422) and CL-955 FIXED (1617), so the
  exclusion's cause is gone. The register's Status for CL-1006 still reads PROVISIONAL though R-CL1006-1
  was RATIFIED in 1542 item 15: a stale document, recorded, the entry cites the FIXED build 1484.
- **Research**: as section 6.
- Disagreement, recorded: CL-1094's row counts 27 "never GREEN"; the census finds cl22 GREEN 4 times and
  f12_station_rejudge 7 times early in the record, both TIMEOUT since. The row's set stands for routing.

## 9. Where the other 22 go

- D2 (row provisional or absent): cl946 x2 wait on R-CL946-2/-5; cl964_1 on R-CL964-1; s13_neff has no
  CL row. Each keeps failing and keeps its owner; nothing built.
- D3 (superseded or answered): cl780, rcl978_1, rf193, r_cl1021_1, cl993, cl994. The class cannot carry
  them (no RED on record); the route is the governed retirement CL-1218 names as missing, which is this
  cluster's own row, so they wait on that build.
- D4 (cl964_1's `raise SystemExit` refusal read RED): the CL-956 shape in a form `_arg_refusals` does
  not read; a harness repair of its own, routed with CL-1218's census.
- D5 (cl894): a sealed run that prints its invariants, then its own row.
- D6: section 7.

## 10. Build and proof

- `adaptive_apex/governance/accepted_reds.py`: readers `_cl1006_print`, `_cl910_seed_json`,
  `_cl955_print`, `_cl973_1_json` in `READERS`; five `CLASS_ENTRIES` (CL-1006 FIXED 1484, CL-910 FIXED
  1441 x2, CL-955 FIXED 1617, CL-973 FIXED 1447), each on its record's clauses.
- Fixtures: today's real outputs into `tests/fixtures/cl958_gate_outputs/` (the class's own fixture set).
- `tests/test_cl1094_class_entries.py`: 23 collected; **all 23 FAILED on HEAD 172322399** before the
  build (no entry, no reader), 23 passed after.
- The class's pinned tables extended by function identity: `tests/test_cl958_class_accepted_reds.py`
  (`_recorded` branches, `PLANTS`, the count 10 -> 15; test functions 12 before and after) and
  `tests/test_cl474_accepted_reds.py` (the restated table; 43 before and after).
- Neighbours (every test file reading `accepted_reds`): 8 files, 216 collected, 216 passed.

**Simulation leg (planted run):** tests/test_cl1094_class_entries.py

**Agreement:** the measurement (each of the five read today exactly its committed record's clauses, on
the release's argv), the vault (R-CL958-1 ratified for settled rows; the 11-30 exclusions were row-state
only, and those rows have since settled) and the research (S3/S4: a declared class under a named
expectation; S7's rot bounded by fail-closed readers) agree for D1. They disagree on the register's
CL-1006 Status (stale PROVISIONAL against 1542 item 15), recorded in section 8.

## 9. The capped gates re-timed with a 4-hour cap (dated addition, 2026-12-24, session A4)

Section 7's run of 2026-12-21 capped each gate at 3,600 s, and `mc_meta_plants_fire` and CL-1148's
`mc_cl245_weekly_cadence` reached that cap. They were run again, ALONE and serially, through `gate_copy.run` at
fcbad6b2 with the cap raised to 14,400 s (`research/cl1094/measure_solo.py --cap 14400`), together with
`mc_cl409_g4_intraday` (CL-1470's flip). Started 2026-12-24 ~03:00Z, on the busy machine. Raw:
`research/cl1094/solo_2026-12-24.out.jsonl`, where the JSON lines are interleaved with the harness's own progress
lines, and `research/cl1094/solo_2026-12-24.err.txt`.

| Gate | Verdict alone | Gate seconds | Wall (with copy and slot wait) | Budget today |
|---|---|---|---|---|
| `mc_meta_plants_fire` | **TIMEOUT** at the 14,400 s cap | 14,410.9 | 18,120.0 | the default |
| `mc_cl245_weekly_cadence` | **RED** | 3,823.0 | 5,910.2 | the default |
| `mc_cl409_g4_intraday` | GREEN (slot wait about 35 min, outside its seconds) | 3,930.7 | 7,016.3 | 9,403 (on 3,134.1 s, 2026-10-29) |

What each reading routes to:
- **cl409:** 3,930.7 s sits inside its 9,403 s budget. **No change**; recorded only.
- **cl245 (CL-1148):** it now finishes, and it is RED. R-CL245-1 (addendum 981) accepts its RED on I3 alone. The
  measurer keeps only the last 6,000 characters of output, which do not include the `twin (the build):` tally, so
  `accepted_reds.red_clauses` reads the tail as unreadable. The twin lines that are visible all show I3 broken. Under
  the CL-1093 precedent (`tests/test_cl1093_solo_budgets.py`, "not green alone gets no budget from this record"), no
  budget is taken from this record. It is being re-run directly with its whole output kept
  (`research/cl1094/cl245_full_2026-12-24.txt`). If its clauses are exactly {I3}, it is an accepted RED, and the
  984 budget (ceil(3 x 3,823.0) = 11,469 s) is proposed as an accepted-RED's budget. That is a departure from the
  GREEN-only precedent, and it is routed to Hussain as such, not decided here.
- **meta_plants_fire:** this is not a budget question. Its own docstring says it runs every `scripts/mc_*.py` clean
  and once per declared plant (861 gate scripts in the tree today), each up to `--timeout 150` s. So its length
  grows with the estate, and no one solo reading stays true. Addendum 984's "3x one solo run" cannot give it an
  honest budget: by the time a 12 h run finished, the next gates would have lengthened it. **Routed as a finding**
  (a gate whose runtime scales with the number of gates, read in a release batch), for its own row. It is not
  budgeted, and it is not re-run longer here.

### 9.1 cl245's clauses, read whole (dated addition, 2026-12-24, session A4)

`mc_cl245_weekly_cadence` was run directly in wt-A4 at fcbad6b2 with its whole output kept
(`research/cl1094/cl245_full_2026-12-24.txt`, 1,164 bytes; exit 1). Its lines:
- `twin (the build): {'worlds': 362, 'I3': 4}`;
- every plant RED: no-guard, start-record, full-sleep, count-dry, folder-only, dry-takes-record;
- `VERDICT: RED`.

`accepted_reds.red_clauses` reads `['I3']`. That is exactly R-CL245-1's accepted set (addendum 981, RED on I3
alone). **So CL-1148's gate is an accepted RED, and it now finishes**: 3,823.0 s alone at the 14,400 s cap
(section 9). Its only fault in a release batch is the default budget's TIMEOUT.

The cure that addendum 984 gives is ceil(3 x 3,823.0) = **11,469 s**. ~~CL-1093's own test, however, takes budgets
only from GREEN-alone readings ("not green alone gets no budget from this record"). Giving a budget to an
accepted-RED gate applies 984 to a class that test kept out. It is therefore a ruling, routed as R-CL1148-1 through
the four steps (FIX_DRILL step 6), and built provisionally under the standing rule that a ruling never parks a
build. Owed next.~~ *(struck 2026-12-24, session A4: the record already settles it, section 9.2.)*


### 9.2 The ruling already on the record: no R-CL1148-1 (dated correction, 2026-12-24, session A4)

Section 9.1 called a budget for an accepted-RED gate a departure, and routed it as a ruling. R2 says to check the
record for an existing disposition before raising a ruling. The check, read today:
- `adaptive_apex/governance/release_gates.py`, comment above `GATE_BUDGETS_S`: *"mc_cl410_series_clock added
  2026-10-28 by session prod-07 so the gate reaches the RED that R-CL410-1 (addendum 952) accepts under CL-444
  (addendum 979): run alone with no limit ... RED on I4b alone ... 4374 s"*. Its entry today is 13,122 =
  ceil(3 x 4,374): ruling 984 (Hussain, *"yes"*) moved the multiple for that table, cl410 included, and addendum
  989 built it (*"each of the fourteen entries is now math.ceil(3 x measured)"*).
- The same comment: *"mc_cl404 RED as built (H1 FAIL, its own record's reading), 1010.5 s"*, budgeted under 984 the
  next day.
- CL-1093's twin (`tests/test_cl1093_solo_budgets.py`, `test_twin_gates_not_green_alone_get_no_budget_from_this_record`)
  names what it kept out: cl226 and cl404 *"reached the 3,600 s cap (no length measured)"* and cl730 *"read RED
  alone (a stale mutant, not time)"*. Capped or broken runs, not accepted REDs. My reading in 9.1 took its scope
  wider than its own docstring (R4 step 3, the provenance AND ITS SCOPE).

So 984 applies as written to cl245, on cl410's precedent. **No ruling is raised; R-CL1148-1 is withdrawn** (it was
never sent to amos-assistant). Built: `GATE_BUDGETS_S["scripts/mc_cl245_weekly_cadence.py"] = 11469` (measured
3,823.0 s, recorded 2026-12-24).

Classification: no money, venue, universe or compliance; no criterion changed; no new number: 984's rule on a recorded
measurement, as for CL-1093.

Pre-mortem: (1) cl245's RED later gains a clause outside {I3}: the budget lets it finish, and `accepted_reds.judge`
then reads FAIL naming the clause, the right outcome (a TIMEOUT would hide it). (2) The run was on the busy
machine, so the figure is wide, the safe direction. (3) The budgeted lane gains about 3.2 h solo; capacity is
CL-990's route, not changed here.

Break-test: reused holdout, hindsight labels, uncounted trials: N/A, no statistic; small N: one solo run, which is
what 984 rules; cost: section 9.2 (3); a settled ruling it re-opens: none (it follows 984 and cl410); an existing
module it duplicates: none (`GATE_BUDGETS_S` is the one table).

Proof: `tests/test_cl1148_accepted_red_budget.py`, 6 collected: on 8bbf0398c the 2 plants FAIL and the 4 twins pass
(`research/cl1148/plants_on_8bbf0398c.txt`); after, 6/6. `tests/test_release_gate_budgets.py`: 8 test functions
before and after, its count struck 57 -> 58 by its own practice. Budget and accepted-RED neighbours (12 files):
246 collected, 246 passed (`research/cl1148/neighbours_after.txt`).

**Simulation leg (planted run):** tests/test_cl1148_accepted_red_budget.py

**Agreement:** the measurement (RED on I3 alone, 3,823.0 s), the ruled record (R-CL245-1 add. 981; 984 with cl410's
accepted-RED budget in its table) and the code (no budget, so TIMEOUT) agree on the cure. **Disagreement:** my own
section 9.1, which read CL-1093's twin wider than its scope; struck above.
