# R-CL780-2: which adopted question alarms when the cross-asset panel stops advancing, four steps (F211 / CL-780 part (b))

Session A6, worktree wt-A6, 2026-12-03. A companion to `research/R-CL780-regime-stall-ungraded.md`
(the build note: route, graded sources in section 9, the scored gate
`scripts/mc_cl780_regime_stall_r2.py`). Its section 14.3 found that option B3 does not
hold: the panel store's only grader, `HC.store_liveness`, is refused by the detector gate
and runs in SHADOW. This note takes the new option through the four steps, each in its own
commit. It is engineering, not a ruling: a health-checker change with no money, order,
universe or compliance in it, and no new number in a decision path. The deadline is
learned, not written here.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 The claim and its route (R4)

The claim: *"no adopted question alarms on a regime store that stops advancing while its
process lives"*. FILE `scripts/run_health_checker.py` step 3, QUOTE `for stage, path in
LOOP_LEDGERS.items():` over `"prospecting.loop"`, `"tester.loop"`, `"creation.loop"`.
FILE `adaptive_apex/health/detector_changes.py`, QUOTE *"A REFUSED CHANGE RUNS IN SHADOW
... it may not alarm"*. `refused_questions()` lists `HC.store_liveness` (run 2026-12-03).

- Step 1, our cached data: every `HC.store_liveness` receipt from 2026-11-25 to
  2026-12-03 is `SKIPPED` "SHADOW" (`data/health/harness_ledger.jsonl`).
- Step 2, the docstring: `store_liveness.py` says *"Stores a component is already wired to
  are left to that component's own question"*. `_wired()` reads only `monitors.WIRINGS`
  artifacts, and no WIRINGS artifact is a regime store (grep `regime|cross_asset` in
  `monitors.py`: none).
- Step 4, the consumer: `GRADED_CHECKERS` includes ALIVE, and `authority_gate.py` turns
  three consecutive run days AMBER on one condition into a RED candidate. So an ALIVE
  receipt from step 3 reaches the alarm path, and a shadow one does not.
- Steps 5 and 6 add nothing against this. The claim SURVIVES (clause (b)).

### 1.1 Measured on our stores (live tree, read-only, 2026-12-03 ~13:10Z)

`data/health/alive_baselines.json`, with the deadline computed by the shipped rule
(mean + 2.66 × mean moving range):

| store | spacings | max | deadline (d) | leave-one-out AMBER | prefix-replay AMBER (from n=20) |
|---|---|---|---|---|---|
| `cross_asset_panel.json` | 37 (FIRM) | 3.999 | 4.287 | 2 (both ~4.0 d) | 0 |
| `cross_asset_regime_calls.jsonl` | 40 | 3.994 | 3.95 | 1 | 2 |
| `regime_loop_calls.jsonl` | 53 | 4.000 | 1.404 | 1 | 1 |

`alive_last_write.json`: the panel was last written 0.92 days ago, quiet 0.
`regime_loop_calls.jsonl`'s rows hold one real gap over 1.5 days, 2026-09-01 to 2026-10-07
(36.1 d, CL-123's). Its 4.0-day spacing has no matching row gap, so it is a gap between
nightly looks, not a stall. A store written every few minutes is always young when looked
at, whatever its spacings say.

### 1.2 The options, each broken alone

| Option | What it is | Break, on the stores |
|---|---|---|
| **B4** put the panel store in the adopted ALIVE pass (nightly step 3) at a regime component, keyed `store:data/loop_state/cross_asset_panel.json` so its FIRM baseline carries | Reuses an adopted rule; no new number. | (i) False alarms on calendar spacings: the leave-one-out replay AMBERs on 2 of 37. The prefix replay, which is how the nightly met them, AMBERs on none. An AMBER escalates only after three consecutive days (`authority_gate`). (ii) A double receipt: `store_liveness` would still name the same store in shadow, which breaks its own docstring promise unless it is excluded. (iii) The component number is chosen a priori: 19 "Regime detection" (`question_bank.COMPONENTS`) is the nearest component, since no component owns the regime loops. |
| **B5** get `HC.store_liveness` adopted | Every unwired store alarms. | It names 2 to 18 stores a night as stopped (`halt_board.json` 22 d; 18 on 2026-12-02), and none of them is the panel. Adopting it is the detector gate's own decision (its prospective check, 0 of 2). It re-opens a settled refusal and floods the alarm path. |
| **B6** alarm on `cross_asset_regime_calls.jsonl` instead | A store the loop writes too. | Restarts write `panel-stalled` rows (65 of 71 are restarts, build note section 4.2), so a stalled panel under a restarting loop still looks alive. Its prefix replay AMBERs twice. The wrong store. |
| **B7** the loop alarms on itself, N sessions behind | The producer grades itself. | B2's break (build note section 8.2): publication lag is UNMEASURED, so N is a new number, and a dead loop raises nothing. S4 (E): *"less trustworthy, because they are inside the components"*. |

`regime_loop_calls.jsonl` (the per-asset loop) is outside CL-780 (b), which names the
PANEL. Its stall is the process dying, which `daemons_down` P0 catches, or its Kraken feed,
which is its own row. It is not added here.

**Four-step: step 2 of 4**

## 2. Step 2 — the sources at each break, graded

This note is engineering, not an ask, so it owes no re-fetch record. Every source below was
read in FULL TEXT for the build note and is quoted and graded in its section 9.1 (S-ids are
that table's). No new external source bears on a question that differs: which of two
in-house questions carries an alarm. The deciding evidence is our own measurement (D), in
1.1.

| Break | Source | Grade | What it says here |
|---|---|---|---|
| B4 (i) false alarms on calendar spacings | S8, Human, Kritzinger & Chakraborti 2011 | **A** | XmR-type limits from MR/d2 on skewed data run 27-49% short of nominal in-control run length: *"An excessive number of false alarms will be expected"*. Against B4. |
| B4 (i), the other way | S9, McNeese 2014 (sells SPC for Excel) | **B** | *"Data do not have to be normally distributed before a control chart can be used"*. For B4. |
| B4 (i), ours | addendum 501's simulation (`alive.py` docstring), and 1.1's prefix replay | **D** | 0.00 false alarms per 100 healthy nights on a daily writer; 0 of 17 AMBER on the panel's own history as the nightly met it. It decides, and S8 says to watch it. The leave-one-out 2 of 37 is the upper bound. |
| B4 vs B6/B7: which store, inside or outside | S4, Candea & Fox 2003 | **E** | Counters inside components are *"less trustworthy, because they are inside the components"*. For grading the output store from outside (B4), against B7. |
| the same, other side | S7, Google SRE, "Monitoring Distributed Systems" | **C** | White-box signals catch *"failures masked by retries"*. For B7, but B7's own break (a dead loop raises nothing) stands. |
| what to alarm on | S6, Google SRE Workbook | **C** | *"Alerting on the symptom (versus the cause) reduces monitoring gaps."* The panel not advancing is the symptom. Shapes; does not decide. |
| B5, adopting the refused question | `detector_changes.py` (H68, the house rule) | **D** | Adopted *"the day the record shows it catching one"*. B5 bypasses that gate. B4 does not: it extends an ADOPTED rule (ALIVE step 3, `Registered` with its own prospective record) to one more store. |

**What the sources leave open (E, worth pre-registering).** Whether the panel, judged by
the adopted pass, AMBERs on a healthy holiday week. The 2026-12-25 closure (Thursday bar to
Monday bar) is the next live instance. The gate in step 4 replays the panel's own spacings
through the shipped step, so this is measured before the live instance arrives.

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined, and the recommendation

No option is added here. B4 is refined against its own three breaks:

- **(ii) the double receipt.** A new module constant
  `adaptive_apex/health/store_liveness.py` `ADOPTED_STORES` (repo-relative path ->
  component number and label) is read by `_wired()`, so the shadow pass leaves an adopted
  store to the adopted pass. That keeps its docstring's promise, *"one stale store does
  not raise two alarms"*. The nightly's step 3 reads the same constant. One table, two
  readers, so the two can never disagree about which pass owns a store.
- **(i) false alarms.** The stage key is the shadow pass's own key,
  `store:data/loop_state/cross_asset_panel.json`. The 37 spacings it has learned (FIRM)
  carry over, so the adopted pass starts at the 4.287-day deadline and not at UNMEASURED.
  `observe` takes one look per stage per day (`on=run_on`), so a store is never sampled
  twice in one night. An AMBER files only on persistence and escalates only on three
  consecutive run days (`authority_gate.effective_outcomes`, `AMBER_PERSISTENCE_DAYS` 3).
  Step 4 measures the false-alarm rate on the store's own history.
- **(iii) the component.** 19, "Regime detection" (`question_bank.COMPONENTS`), CHOSEN A
  PRIORI: it is the component whose subject the panel feeds (the cross-asset regime view),
  and no component owns the regime loops. It is a label for the receipt and the authority
  pass, not a number in any decision.

**Recommendation: B4, refined as above.** The nightly's ALIVE step is extracted into
`alive_step(run_on, now, baselines, root)`, which judges `LOOP_LEDGERS` as before and then
each `ADOPTED_STORES` entry. Behaviour for the three loop ledgers is unchanged.

**What the mechanism does that the check does not require (R3).** The check (CL-780 (b))
asks for a stalled panel to be alerted. B4 also: (1) alarms when the loop is DEAD and its
P0 has been silenced or missed, because it grades the output, not the process; (2) alarms
when the vendor's EOD publication stops while the loop runs, the stall `panel-stalled` rows
recorded but nothing read; (3) makes adopting any further store a one-line table entry
that also removes it from the shadow pass, so the next store this happens to costs one
line, not a note.

**Not recommended.** B5 bypasses the detector gate's own adoption rule (H68). B6 grades a
store that restarts refresh. B7 is a new number on an unmeasured lag, and a dead loop
raises nothing.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration (committed before the gate script and before any code)

The gate is `scripts/mc_cl780_2_panel_alarm.py`. It is committed ALONE after this section,
run on HEAD (before the build), then the build lands and it is run again unchanged. Results
land in their own commit citing this one. It reads no live store, works in temporary
roots, and writes only `artifacts/mc_cl780_2_panel_alarm.json` (with `--write`).

**Inputs pinned.** The 37 spacings of `store:data/loop_state/cross_asset_panel.json` in
`data/health/alive_baselines.json`, read 2026-12-03 (derived from data, the store named;
sha256 of the 6-place list 90b0a84ee49f), pasted into the gate as a literal.

**The shipped path.** Every look goes through `scripts/run_health_checker.py`'s ALIVE step
as the nightly calls it (`alive_step`, once the build lands). On HEAD, where there is no
such function, the gate calls the HEAD step's own body: `LOOP_LEDGERS` through
`check_alive`, exactly as written at step 3. Shadow exclusion goes through
`store_liveness.store_liveness_receipt(..., shadow=True)`. Escalation goes through
`authority_gate.effective_outcomes`.

**Seeds.** Fixed 7802 and 20261203, plus a fresh seed from `--recorded-on`. A seed sets
each daily look's hour (uniform 0-23 h). A verdict that moves across seeds is reported as a
non-deterministic gate.

| Id | RED plant | GREEN twin | Criterion (each per seed) |
|---|---|---|---|
| Q1 | the panel file unwritten for 10 daily looks, with the pinned baseline | the same looks with the file rewritten before each | the plant yields an ALIVE receipt for the panel stage, AMBER at the first look past the deadline; the twin's is GREEN at every look. Material: no receipt, or no AMBER within one look past the deadline, is a miss. |
| Q2 | the same world through `store_liveness_receipt(shadow=True)` | an unadopted store with 7 daily spacings, stale 10 days, in the same world | the plant's receipt does NOT name the panel; the twin's DOES name the other store. Material: the panel named by both passes is the double alarm. |
| Q3 | three consecutive run days of Q1's plant AMBER, through `effective_outcomes` | the twin's three GREEN days | the panel's condition is `escalated` True under the plant, absent under the twin. |
| Q4 | — (replay) | each pinned spacing i = 20..36 as the age at a look, against the deadline of spacings 0..i-1 | count of AMBER. Material: any AMBER is a false alarm the nightly would have raised on a healthy store. |
| Q5 | — (holiday) | the full pinned baseline, a look at age 4.0 days (Thursday 2026-12-24 bar to a look before Tuesday's write) | GREEN. Material: AMBER here is a false alarm on 2026-12-28. |
| Q6 | — (no regression) | a world holding all three `LOOP_LEDGERS` files, each with a planted baseline, looked at by the HEAD body and by the built `alive_step` | identical receipts (stage, component, outcome, detail) for the three loop ledgers. |

**Predictions, written before the gate exists.** On HEAD: Q1 plant MISSED (no receipt names
the panel), Q2 plant FAILS (the shadow pass names the panel), Q3 MISSED, Q4 0 of 17, Q5
GREEN, Q6 not applicable. After the build: Q1 AMBER at the first look past 4.287 days on
every seed, Q2 and Q3 pass, Q4 0 of 17, Q5 GREEN, Q6 identical.

**What would change the recommendation.**
- Q4 above 0, or Q5 AMBER: B4's false-alarm cost is real on this store. The build stays,
  because an AMBER only files on persistence, but the finding goes to ALIVE's owner as
  K2's candidate confirmed, through the door.
- Q1 or Q3 failing after the build: B4 does not reach the alarm path. The build is
  reverted and B4 dropped.
- Q6 not identical: a regression in the loop ledgers. The build is reverted.

## 5. Step 4c — results, against the pre-registration at ef9213bd

Gate `scripts/mc_cl780_2_panel_alarm.py`, committed at 81050ecf (sha256 83356089b9e246bb),
`--recorded-on 2026-12-03`, seeds 7802, 20261203 and 61203 (the fresh seed). Verdicts were
stable across seeds in both runs. Record `artifacts/mc_cl780_2_panel_alarm.json` (the run
after the build).

**Disclosed.** The HEAD run was made from the gate file before it was committed: its first
commit was refused by the write-site census, and the run had been chained with `;`. The
committed bytes are the bytes that ran (same sha256). Nothing in the gate was changed after
either run. The census refusal was cured by declaring the one fixture site in
`gate_report.NON_RECORD_SITES`, in the same commit as the gate.

| Criterion | HEAD (before the build) | Predicted on HEAD | After the build | Predicted after | Scored |
|---|---|---|---|---|---|
| Q1 stalled panel | MISSED on every seed: no receipt names the panel; the twin has no receipt either | MISSED | AMBER at day 5, the first look past 4.287 d, on every seed; the twin is GREEN at all 10 looks | AMBER at the first look past the deadline | **PASS** |
| Q2 shadow pass | names the panel AND the other store | FAILS | names only the other store | pass | **PASS** |
| Q3 escalation | MISSED | MISSED | escalated on days 7-10 (the third consecutive AMBER on), on every seed; the twin never | pass | **PASS** |
| Q4 replay of 17 spacings | 17 unjudged (no adopted receipt) | 0 of 17 | 0 of 17 AMBER, 0 unjudged | 0 of 17 | **PASS**. The HEAD prediction was WRONG in form: on HEAD the panel is not judged at all, so the count is not 0 AMBER but 17 unjudged. |
| Q5 holiday look at 4.0 d | unjudged | GREEN | GREEN (deadline 4.287) | GREEN | **PASS**. The HEAD prediction was wrong in the same way as Q4. |
| Q6 loop ledgers | not applicable | not applicable | IDENTICAL (3 receipts, stage, component, outcome, detail) | identical | **PASS** |

**What the results say.** B4 closes the renamed gap: a panel that stops advancing raises
an adopted ALIVE AMBER at the first nightly look past its learned deadline, escalates on
the third consecutive night through `authority_gate`, and is no longer double-named by the
shadow pass. The loop ledgers are judged byte-for-byte as before. On the panel's own
history the adopted pass raises no false AMBER, and the Christmas shape (4.0 days) reads
GREEN. The margin is narrow: 4.0 against 4.287. If the deadline narrows, or a longer
closure falls on a long weekend, a single AMBER is possible. It files only on persistence.

Tests: `tests/test_cl780_panel_alarm_adopted.py`, 10 collected, 10 passed. With
`ADOPTED_STORES` emptied (the HEAD state), 8 fail, every plant among them.

**Agreement:** the code (the adopted pass now reaches the panel), the stores (37 learned
spacings carry over, and the prefix replay is clean) and the gate (Q1-Q6 as predicted after
the build) agree. Two disagreements. The HEAD predictions for Q4 and Q5 assumed a judged
store that HEAD does not judge, which is the same blind spot section 14.3 of the build note
names. And S8 (A) still says XmR limits run short on skewed spacings. This store's 37
spacings do not show it at the adopted pass, but the Christmas margin is the place to
watch.

**Simulation leg:** scripts/mc_cl780_2_panel_alarm.py

### Break test F211-REGIME-STALL-UNGRADED#1
- attack the check's own claim :: the recorded claim "ALIVE catches a stalled panel" was attacked through its consumer and found false: `research/R-CL780-regime-stall-ungraded.md` section 14.3 (bc671ff3), every HC.store_liveness receipt 2026-11-25..12-03 SHADOW in `data/health/harness_ledger.jsonl` (evidence@ba426deb581f)
- include files I did not write :: `py -3.14 tools/suite_time.py focused --paths scripts/run_health_checker.py adaptive_apex/health/store_liveness.py adaptive_apex/governance/gate_report.py scripts/daemon_manager.py tools/nightly_phases.py --run`, 80 test files, 1099 collected, 1099 passed (f28b929d message)
- vary the world size :: `scripts/mc_cl780_2_panel_alarm.py` q4 replays the panel against baselines of 20 to 36 spacings (17 sizes), 0 AMBER (section 5)
- try the obvious fix and show it is wrong :: the obvious fix, adopting HC.store_liveness (B5), would raise 2 to 18 stores a night as stalled, none of them the panel: section 1.2 of this note, from `data/health/harness_ledger.jsonl`
- run it where I did not write the tests :: the sealed live lane ran the 8 live-state tests of the focused set read-only on a snapshot of this tree, 8 passed (snapshot 49b5c7bd0a53)
- reproduce on the unchanged code first :: `py -3.14 scripts/mc_cl780_2_panel_alarm.py --recorded-on 2026-12-03` on HEAD before the build: Q1 and Q3 MISSED, Q2 FAIL (gate 81050ecf, section 5)
- walk it on the AST, not on a string :: NOT PERFORMED (no string or source matching in this build: the change is a table and a loop)
