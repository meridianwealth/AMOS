# R-CL1469: the nested regime-weight trial is registered without F06's regime label (F06 / CL-1469, session A13, 2026-12-21)

Needs a ruling: **no** for the build (the row's own cell: eng, no ruling). The 89 `-NESTED` registrations already in
the live pool stay as written (the pool is append-only, S6); whether any reader should be told about them is raised
through amos-assistant, not decided here.

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/regime_weight_test.py` `run_nested_test` (at
26d5ab34) registers `Trial(trial_id=f"{strategy.strategy_id}-NESTED", ..., w_form=strategy.w_form, basis=...)` with
no `regime_label`; `scripts/loop_background.py` `_regime_weight_station` calls `_rwt.run_station(POOL, ...)` with no
labels, though `judge_survivor` holds them (`labels`, the hub's `filtered_labels`).

**Step that answered: 1 then 5.** Step 1 (our own data): `scripts/mc_f06_trial_slots.py`'s E twin re-run on seed 7
with a spy on `label_verdict` (scratchpad probe, output kept in section 9): the two unlabelled registrations of 48
are both `S-BG-0001-NESTED` (one per drive mode, `trial_type` episode, basis "nested regime test, default case").
**Neither is a hold registration**, so the row's first candidate (a hold registration lost its label) is refuted.
Step 5 (the store that records what happened): the live pool, section 9.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check regime_label` names `trial_registry.join_regime_label` (the spec's one join,
FILTERED-enforced) and `join_pooled_regime_label`; every other writer (`pilot_test`, `premium_stage`, the judge's
`dev_label`/`held_label`, `spawn`) already uses it. The fix reuses `join_regime_label`; it adds no new labeller and no
new field.

## 3. Differential

- **D1 (taken): a registration path born after CL-738 never carried the label.** CL-782 (b18de256, 2026-12-02) wired
  the nested station into the loop; CL-738 (3f252a88, 2026-11-17) had labelled every path that existed then. The gate
  reads RED from 2026-12-02 (R-CL1095-red-gates-routed.md 2.9): the same day. Separating evidence: the unlabelled
  ids end `-NESTED`; live, 0 of 89 `-NESTED` rows are labelled and 7,717 of 7,717 other registrations since 12-02 are.
- **D2 (rejected): a hold registration lost its label (CL-738 regressed).** Every `HOLD-` registration in the twin is
  labelled, and the live `episode` class (holds included) is 5056/5056.
- **D3 (rejected): the twin counts a target CL-738 never labels, so the gate's expectation is stale.** F06's own
  contract (`trial_registry` docstring: *"every episode written as one trial; regime label joined to episode here"*)
  covers every EPISODE; a `-NESTED` trial is an episode and is counted by `pool_deflation` (CL-994). The gate is right.

`fix_loop.py diagnose CL-1469 --klass K12 --locus adaptive_apex/research/regime_weight_test.py`.

## 4. Gap (R3)

**Missing:** the nested trial's FILTERED composition at registration, and any refusal that stops a station caller
registering a look without one. **Today:** every judged survivor with a strategy writes one `-NESTED` episode with
`regime_label` None (89 live since 2026-12-08), so each is a look booked to no regime: the uncounted-regime defect
F06 closed for every other path.

**What the mechanism does that the check does not require:** the gate needs 48/48 on one seeded world. The build
(a) joins the label from the window the statistic actually reads (`dated_returns`' dates, the stop-out stream
included), not from the judge's `dev_label`, which is cut on a different date list; (b) refuses, with a record and
nothing registered, when a station caller hands no labels; (c) refuses a window bar without a FILTERED label, so a
hindsight label cannot enter by this route either. (b) holds for every future caller, which no count on today's
world can show.

## 5. Classification

Engineering. No money, venue order, universe, compliance, amendment, external send or new number in a decision path:
the station GATES NOTHING (`gates` False, pinned by `tests/test_cl994_nested_trial_count.py`), and the label is a
record field. Not an append-only rewrite: no existing row is touched.

## 6. Pre-mortem

Assume this failed in a month. (1) The hub passes labels that do not cover the stop-out stream's dates, so every
station call REFUSES and the nested test silently stops running: the record carries REFUSED with the reason, and
`dated` is built from `d in labels` on both branches; the plant on the hub pins the keyword, the E twin pins RAN rows.
(2) A future station caller is added without labels: it gets REFUSED, never an unlabelled row (plant 2). (3) Someone
reads the 89 historical rows as labelled: they are not; raised, section 12.

## 7. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| ~~A~~ | ~~Harvey, Liu and Zhu, *...and the Cross-Section of Expected Returns*, RFS 29(1), 2016~~ | ~~every look must be counted for a multiple-testing correction to hold~~ | ~~decides: a look with no regime bookkeeping is an uncounted look in that regime~~ |
| ~~A~~ | ~~Bailey and López de Prado, *The Deflated Sharpe Ratio*, JPM 40(5), 2014~~ | ~~the deflation needs the number and variance of trials actually run~~ | ~~decides: the nested trial is a trial and must carry the slots the deflation reads~~ |
| B | `research/R-F06-trial-registry-slots.md` (estate's own, already graded there) | the label is the window's composition, not one state | shapes: the join is over the statistic's own dates |
| C | "the station gates nothing, so its trial needs no label" | **ARGUES THE OTHER WAY** | rejected: CL-994 counts the look in `pool_deflation` whether it gates or not |

~~Cited from prior knowledge at abstract depth; not re-fetched this session.~~

### 7a. Dated correction, 2026-12-22: the two literature rows re-graded on their FULL text (Hussain's standing rule, addendum 1833)

The two A rows above were cited at abstract depth, and they are struck. Under Hussain's rule of 2026-12-22 (*"can we make sure if you need access to literature you ask instead of reading abstracts"*, addendum 1833) a source counts only on its full text:

| Grade | Source (full text read) | Finding, with the passage | Use |
|---|---|---|---|
| A | Harvey C.R. and Liu Y., *Evaluating Trading Strategies*, J. Portfolio Management 40(5), 2014; reading list `C:/Users/info/OneDrive/READING LIST FOR EDGE/ssrn-2474755.pdf` (16 pp., sha256 f745fa4bb5c2) | p. 2: *"It is crucial to correct for multiple testing."* p. 10: *"Sharpe Ratios based on historical backtests are often inflated because of multiple testing. Researchers explore many strategies and often choose to present the one with the largest Sharpe Ratio."* | decides: every look must be counted, and a look with no regime bookkeeping is uncounted in that regime |
| A | Bailey D.H. and López de Prado M., *The Deflated Sharpe Ratio*, J. Portfolio Management 40(5), 2014; authors' copy https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf (22 pp., sha256 ca4a1e834a29) | Introduction: *"Not controlling for the number of trials involved in a particular discovery leads to over-optimistic performance expectations."* p. 9: the disclosure of *"The number of independent trials carried out (N); ii) the variance of the backtest results"* | decides: the nested trial is a trial and must carry the slots the deflation reads |

**NOT USED:** Harvey, Liu and Zhu, *...and the Cross-Section of Expected Returns*, RFS 29(1), 2016, https://doi.org/10.1093/rfs/hhv059: no full text was read, and the Harvey and Liu row carries its claim. The build and section 13's **Agreement** are unchanged: the claim each struck row carried is carried by a full-text row.


## 8. Reconciliation

- **Code:** the nested trial registers unlabelled; every other path labels.
- **Vault and ledger:** F06's contract labels every episode; CL-738's fix note says every registration counts.
- **Research:** every look counted with its bookkeeping.

They disagree. **Cause: unbuilt intent** — a path wired after the labelling build, with no refusal to catch it.

## 9. Measured on our stores

**Measured on the live tree**, `data/trials/kc4_pool.jsonl`, read-only, 2026-12-21 (newest registration 2026-12-18
20:55), REGISTERED rows dated 2026-12-02 on: `-NESTED` 89, labelled 0 (first 2026-12-08); episode 5056/5056,
pilot adjustment 2013/2013, held-out batch 130/130, sweep variant 518/518. **Derived from data**, the E twin on seed
7 at 26d5ab34: 48 targets, 46 labelled, the 2 unlabelled `S-BG-0001-NESTED` (dates 2026-09-29 and 2026-09-30).

## 10. Contract

- **Goes quiet:** `mc_f06_trial_slots` E twin's label check (48/48), and new `-NESTED` registrations without a label,
  from the first loop run on a release that carries this.
- **Must not move:** every other check of `mc_f06_trial_slots`; the station's other refusals and results;
  `tests/test_regime_weight_test.py`, `tests/test_cl782_regime_station_wire.py`, `tests/test_f11_regime_modules.py`,
  `tests/test_cl994_nested_trial_count.py` (67 collected before, 67 after; three helpers changed by function identity
  to hand labels).
- **By:** 2027-01-04.

## 11. Plants

`tests/test_cl1469_nested_trial_regime_label.py`: 5 plants (the registration carries the stream's composition; no
labels refuses and registers nothing; a missing date refuses; a hindsight label refuses; the hub passes the keyword
on both calls), 2 twins (a direct `run_nested_test` without labels registers as before; an envelope refusal is still
reported as itself). All plants RED on HEAD 26d5ab34 (the keyword does not exist there).

No figure, threshold or policy moves, so no new Monte Carlo is owed; the existing gate
`scripts/mc_f06_trial_slots.py` re-run on the build reads its E twin label check 48/48.

**Simulation leg (planted run):** tests/test_cl1469_nested_trial_regime_label.py

## 12. Break-test before adopting (drill step 14)

Reused holdout: none, no statistic changes. Hindsight labels: refused by the join (plant 4). Small N per cell: no
figure moves. Uncounted trials: this is the fix for one. Cost differences: none. A settled ruling it re-opens: none;
R-CL994-1 (count) and CL-782 (gates nothing) are kept. An existing module it duplicates: none; it reuses
`join_regime_label`. **Not done here:** the 89 historical unlabelled rows. A backfill would rewrite an append-only
store; a dated correction event is a design question. Raised to amos-assistant as a LEFTOVER.

## 13. Triangulation

**Agreement:** all three legs agree. The code shows one path unlabelled, the ruled contract labels every episode, and
the research counts every look. The one disagreement is the gate's own reading (D3), which the code reading refutes.
