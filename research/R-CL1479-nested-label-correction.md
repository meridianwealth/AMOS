# R-CL1479: a dated correction labels the `-NESTED` trials written without a regime label (F06 / CL-1479, and CL-1498; session A13, 2026-12-21)

Needs a ruling: **no** (both rows' cells: eng, no ruling). amos-assistant, 2026-12-21: the four-step ask on the 89
historical rows was DROPPED; S6's appended dated correction is engineering's route (vault row CL-1479).

## 1. Route (R4)

**The claim, with its file and quote.** Vault `05-build/open-items.md` CL-1479: *"The 89 `-NESTED` trials registered
before CL-1469's build (2026-12-08 to 2026-12-18) stay in the KC4 pool with `regime_label` null and nothing records
the label each should carry."* `adaptive_apex/research/trial_registry.py` (HEAD b6d71064) has three events,
`REGISTERED`, `RESOLVED`, `REGISTERED_RETROSPECTIVELY`, and no path that fills a slot after registration; `resolve`
copies the folded trial's `regime_label` unchanged.

**Step that answered: 1, then 5.** Step 1 (our own data): the judged row the creation loop wrote for each nested
trial in the same act already records the window's composition (section 9). Step 5 (the store that records what
happened): `data/trials/kc4_pool.jsonl`, 182 `-NESTED` event lines on the evening of 2026-12-21 (91 trials), none
labelled. The count grows until a release carries 77d75999: the loops run r20261207-0ba5bb7.

**A second claim found on the way (CL-1498, logged through the door, vault row at open-items.md:2093).**
`trial_registry._append` at HEAD: *"`fh.write(json.dumps({**{k: row[k] for k in RECORD_FIELDS_V2}, "w_form":
row.get("w_form")}, ...))`"*: version 4's `registered_on` never reaches the file. CL-1415's FIXED cell says *"the trial
row records `registered_on`"*. Clause (a): two owners contradict, and that IS the finding. Reproduced: `register`
with `registered_on='2026-12-21'` into a temp file writes no key and `read` returns None.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check` on "correction event", "regime_label correction", "trial correction",
"append-only correction": no module. "backfill" names `connectors/fill_backfill.py` (closing a coverage hole with a
record the venue itself states, F80 / CL-280): the same posture, a different store, nothing to reuse. The build
reuses `trial_registry._append` (the locked append), `parse_regime_label` (the canonical form) and
`MIN_BASIS_LENGTH`; it adds no labeller and reads no series.

## 3. Differential

- **D1 (taken): an appended dated `CORRECTED` row, the label read from each trial's own judged row.** The judged row
  records `regime_weights_in_sample.cells` (bar counts per FILTERED state over `dated[:dev_n]`) and
  `inputs.labels.labeller`; the station read the same `dated[:dev_n]` and recorded `result.bars`. Separating
  evidence: on all 91, the cells sum to `bars` exactly (section 9).
- **D2 (rejected): re-label each window today** (re-read the cached series, run `filtered_labels`, join over the
  re-built dev window). Hindsight by construction: the vendor may have moved the series since (`series/fingerprint.py`
  exists because it does), `LABELLER_VERSION` may have moved, and re-building `dated` needs the strategy re-run.
  Nothing it would add is not already recorded.
- **D3 (rejected): leave the 89 unlabelled and declare them.** The row's own cell: the label of each *"is derivable
  from its own dated returns"*; a declared gap explains the absence of a label, not its value (R4 (c)), and here the
  value is on the record.
- **D4 (rejected): rewrite the 182 rows in place.** S6.

## 4. Gap (R3)

**Missing:** any way for the trial registry to record, after registration, a slot a writer defect left blank; and
the label of each nested trial written before CL-1469. **Today:** the pool is append-only and has no correction
event, so 91 trials read `regime_label` None through `read`, the scorecard sheet, the stage prober and the record
resolver, each a look booked to no regime. (CL-1498: every row reads `registered_on` None whatever its writer passed.)

**What the mechanism does that the check does not require.** The row asks only that the 89 carry labels. The build
(a) adds a general, closed correction route (`trial_registry.correct_slot`, `CORRECTABLE_SLOTS`) that fills a blank
and REFUSES to replace a value, so it cannot become a retraction path; (b) carries provenance on every correction
(`corrected_on`, `correction_slot`, `correction_basis`, `correction_source`: store, batch, run, judge start, label
digest); (c) proves each label from the record row by row (the sum check) and refuses by name where it cannot;
(d) is idempotent, so the trials still being written unlabelled until the release moves are labelled by re-running
it; (e) makes the two raw readers that read slots off raw rows (`health/stage_probers.py`,
`health/record_resolvers.py` `kc4_pool_resolver`) apply a correction without counting it as a trial or as the
trial's newest event.

## 5. Classification

Engineering. No money, venue order, universe, compliance, amendment or external send. Not an append-only rewrite:
no existing row is touched; a row is appended. No new number in a decision path: `regime_label` gates nothing (no
verdict reads it; the station gates nothing, CL-782), and the labels are counts already on the record.

## 6. Pre-mortem

Assume this failed in a month. (1) A raw reader counts the `CORRECTED` row as a trial: every registration counter
filters on the `REGISTERED` prefix or `RESOLVED` (`health/monitors.py`, `learning_health.py`, `stage_probers.py`,
`prospecting/handoff.py`, `research/creation_route.py`, `prospecting/life_remaining.py`, `scripts/run_prospecting.py`
reads lines containing `"REGISTERED"`), and `CORRECTED` matches none (plant 4). (2) A citation that expects the
newest row of a trial to be `RESOLVED` reads `CORRECTED`: `grounded_live` cites by strategy id, never a `-NESTED`
id, and the resolver now keeps the newest event (plant). (3) The correction is used to change a label: refused
(plant 2). (4) A judged row is re-written later with other numbers: two disagreeing rows refuse (plant). (5) The loops
keep writing unlabelled nested rows until a release carries 77d75999: the run is idempotent and is re-run then
(LEFTOVER).

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| A | Goldacre B. et al., *COMPare: a prospective cohort study correcting and monitoring 58 misreported trials in real time*, Trials 20:118 (2019), https://doi.org/10.1186/s13063-019-3173-2 | **ARGUES THE OTHER WAY:** post-hoc changes to a registered trial's record are how outcome switching enters; journals accepted silent changes | decides the refusals: a correction never changes a result, a registration, or a recorded value; it fills a blank, dated and sourced |
| A | Zarin D.A. et al., *The ClinicalTrials.gov results database: update and key issues*, NEJM 364:852-860 (2011), https://doi.org/10.1056/NEJMsa1012065 | a registry keeps every version of a record; a change is a new dated version, the old one stays visible | decides the form: an appended row, the history intact |
| A | Bailey D.H. and López de Prado M., *The Deflated Sharpe Ratio*, J. Portfolio Management 40(5), 2014, https://doi.org/10.3905/jpm.2014.40.5.094 | deflation needs every trial actually run, with its bookkeeping | decides: the 91 are trials whose bookkeeping must be complete |
| B | Snodgrass R.T., *Developing Time-Oriented Database Applications in SQL*, Morgan Kaufmann 2000 (selling: the book) | bitemporal records: a correction is a new row with its own transaction time; valid-time facts are never overwritten | shapes: `corrected_on` (when written) beside `date` (what the trial is about) |
| B | `adaptive_apex/connectors/fill_backfill.py` (estate's own, F80 / CL-280) | a hole is closed only with a record the source itself states, refused whole where it cannot state its window | shapes: the label comes from the judged row, refused where the row cannot prove the window |
| C | "re-run the labeller on the cached series; it is causal, so it gives the same answer" | rejected | the series and the labeller version can both have moved since; D2 |

Cited from prior knowledge at abstract depth; not re-fetched this session.

## 8. Reconciliation

- **Code:** no correction route; nested trials written before CL-1469 unlabelled; `_append` drops `registered_on`.
- **Vault and ledger:** F06's contract labels every episode; S6 makes the pool append-only; CL-1415 is FIXED.
- **Research:** a correction is a new dated version and never a silent change.

They disagree twice. **CL-1479, cause: unbuilt intent**: the append-only rule and the label contract were both
ruled, and nothing joined them for a row written before the label writer. **CL-1498, cause: a stale document**:
CL-1415's cell describes the field as recorded; the writer never wrote it.

## 9. Measured on our stores

**Measured on the live tree**, read-only, 2026-12-21 evening: `data/trials/kc4_pool.jsonl` 182 `-NESTED` event lines,
91 trials (REGISTERED + RESOLVED each), 0 labelled, 0 rows of any kind carrying `registered_on`. Judged rows
(`data/loop_state/bg_failures.jsonl`, `bg_pending.jsonl`, `bg_passes.jsonl`): all 91 trials found; for 91 of 91 the
`regime_weights_in_sample.cells` observations sum exactly to `regime_weight_station.result.bars`, 3 cells each,
labeller FILTERED-2; 2 trials (S-BG-35206, S-BG-35230) have a second row in `bg_pending.jsonl` with identical cells
and label digest. Example: S-BG-34715-NESTED, MU.US 1d, bars 6772 = 4691 + 920 + 1161.

**Code read on the release that wrote them** (`releases/current`, commit 0ba5bb7): `scripts/loop_background.py`
2787/2801 set `dated, dev_n` (candidate's, or the station bundle's); 3106-3107 `_regime_weight_station(...,
dev_dated=dated[:dev_n], ...)`; 3310-3311 `regime_is = cf.regime_weights(cf.regime_returns_from(labels,
dated[:dev_n]), ...)`; no assignment to `dated`, `dev_n` or `labels` between. The recorded labeller is
`regime_estimator.LABELLER_VERSION` (2656), the value `join_regime_label` defaults to.

**Derived from data**, `scripts/correct_nested_regime_labels.py --root <live> --corrected-on 2026-12-21` (dry run,
writes nothing): derivable 91, refused 0.

## 10. Contract

- **Goes quiet:** unlabelled `-NESTED` trials in `trial_registry.read` of the live pool: 91 to 0 when the correction is
  run, and again after each idempotent re-run until a release carries 77d75999; `registered_on` None on new rows from
  the first loop run on a release carrying this build.
- **Must not move:** `trial_registry.count`, every registration counter (`REGISTERED*` / `RESOLVED` filters), the stage
  prober's `trials_scanned`, the newest event the record resolver reports; neighbours 147 collected, 146 passed, 1
  deselected before and after (tests/test_trial_registry.py, test_f06_trial_slots.py, test_health_stage_probers.py,
  test_health_grounded_live.py, test_cl1469, test_cl994, test_cl738, test_cl758, test_cl766, test_cl612, test_cl1415,
  test_cl1412, test_cl1438, test_cl452, test_look_make_attention_handoff.py).
- **By:** 2027-01-04.

**Focused set** (`tools/suite_time.py focused --scanners --run`, on the build before the census declaration):
focused: 1942 collected, 1927 passed, 15 failed. 6 were this build's: `tests/test_cl1065_readback_census.py`
named `nested_label_correction.py` as an undeclared reader of the judged stores; it is now declared RECORD in
`readback_census.DECLARED`, and that file plus this build's plants read 40 collected, 40 passed. 9 are
`tests/test_cl1481_cl1482_gate_reach.py`, A5's plants committed before their fix (b6d71064, "research note and
plants, before the fix"): 9 failed, 1 passed on an export of HEAD b6d71064 too (PEER, not this build).
live lane: 7 collected, 7 passed.

## 11. Plants

`tests/test_cl1479_nested_label_correction.py`: 21 plants (the correction fills a blank and changes nothing else; it
never replaces a label; six refusals; it is not counted as a trial; the derivation is the recorded composition; four
derivation refusals; the recorded cells equal the join on 20 random windows; apply labels once and is idempotent;
disagreeing judged rows refuse; the script's dry run writes nothing; the stage prober and the record resolver read
the correction; CL-1498 `registered_on` reaches the file), 3 twins (rows without a correction read as before; a row
without `registered_on` keeps no key; the resolver's newest event wins without a correction). **21 RED, 3 GREEN on
HEAD b6d71064; 24 of 24 on the build.**

No figure, threshold or policy moves, so no Monte Carlo is owed.

**Simulation leg (planted run):** tests/test_cl1479_nested_label_correction.py
(`test_plant_the_recorded_cells_are_the_join_on_the_same_window`: 20 seeded random windows, seed 1479, the judge's
in-sample record and the station's join agree on every one).

## 12. Break-test before adopting (drill step 14)

Reused holdout: none; no statistic is computed. Hindsight labels: none can enter; no series is read and no labeller
run, and every label is the FILTERED composition the judge recorded before the trial resolved. Small N per cell: no
figure moves. Uncounted trials: none added; a correction is not counted (plant). Cost differences: none. A settled
ruling it re-opens: S6 (kept: append only), R-CL994-1 (the nested trial counts once: kept), CL-782 (gates nothing:
kept), CL-1415's design (kept; the writer now does what its cell says). An existing module it duplicates: none
(section 2).

**LEFTOVERS:** (1) the loops write unlabelled `-NESTED` trials until a release carries 77d75999: re-run
`scripts/correct_nested_regime_labels.py --write` after that adoption (idempotent). (2) The pool rows written before
this build carry no `registered_on`; no record holds their registration day (CL-1415's own LIMIT stands).

## 13. Triangulation

**Agreement:** all three legs agree on the form (an appended, dated, sourced correction that never replaces a value)
and on the source (the record written at the time, not a re-run). The one disagreement is between the vault and the
code twice (section 8), each a finding: an unbuilt join (CL-1479) and a stale FIXED cell (CL-1498).
