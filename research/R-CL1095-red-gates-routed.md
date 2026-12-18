# R-CL1095 — nine once-green gates reading RED, routed one by one (F118 / CL-1095)

Session A4 (a read-only fork), 2026-12-18. **Research only: no gate was run, and no code, test, ledger, vault or
fold note was edited.** Every figure below comes from a store that is named next to it. Scripts are in the session
scratchpad (`cl1095/*.py`). They are cheap reads of the stores, plus one read of the live tree's code: f10's
invariants I1–I6 and I10, and I9's kappa inputs, are each called alone (section 2.8).

## 0. The row, as written

CL-1095 (vault `05-build/open-items.md`): *"9 gates that read GREEN before now read RED on their own verdicts in
the promotion, and the rows their names or docstrings cite are closed, so nothing carries the red"*. Measured
2026-12-05 by A7 on promotion_acts.jsonl row 28 (commit 1eb1feb7).

## 1. Route (R4, steps 1–6)

Stores read, all in the live tree `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`:
- `data/governance/promotion_acts.jsonl`: 39 rows. The newest record with mc.runs is row 38, commit 3bd21c50,
  2026-12-18. Each run keeps only a **300-character tail**.
- `data/governance/gate_verdicts.jsonl`: per gate, the commit, verdict, side (head/base), source
  (release_gate/close/attribution) and gate_digest.
- `data/governance/promotion_runs/2026-12-18.log`: verdict lines only, no gate output.
- `data/health/kraken_kappa_samples.jsonl`, `data/cache/*_US_15m.csv`: f10's inputs.

**Where each gate stands now** (promotion rows 27–38, `--` = not selected):

| gate | 12-04 (27) | 12-08 (31) | 12-11 (34) | 12-12..14 (35–37) | 12-18 (38) | gate_verdicts, newest |
|---|---|---|---|---|---|---|
| mc_cl140_holdout_discipline | RED | RED | -- | -- | -- | RED as head on dc4f1b4f; GREEN as base on c7ecb649 (closes 12-11..14) |
| mc_cl351_cache_pair_journal | RED | RED | RED | RED/RED/TIMEOUT | RED | RED |
| mc_cl409_g4_intraday | RED | RED | RED | RED | RED | RED |
| mc_cl460_label_drift | RED | -- | -- | TIMEOUT/--/-- | -- | **GREEN** 12-14 dc4f1b4f and 12-18 3bd21c50 (release_gate) |
| mc_cl741_undeclared_statistic | RED | RED | RED | RED | RED | RED |
| mc_cl875_1_gics_vintage | RED | RED | RED | RED | RED | RED |
| mc_f03_data_gate | RED | RED | -- | -- | -- | **GREEN** on every head run since 12-08 c14bfb3e (six runs, through 3bd21c50 12-18) |
| mc_f06_trial_slots | RED | RED | RED | RED | RED | RED |
| mc_f10_cost_knowledge_and_bounds | RED | RED | RED | RED | RED | RED |

**Two of the nine no longer read RED: mc_cl460 and mc_f03.** Seven do.

The step that answered, gate by gate:
- **cl140.** Step 2 (the gate's own code) and step 6 (the ledger), at ruling R-CL774-1 (d).
- **cl741.** Step 2 and step 6, at R-CL741-1 (c').
- **cl875.** Step 2 and step 6, at R-CL875-1.
- **f10.** Step 2 (it names its own STATE) and step 6, at R-CL1006-1 item 15 of addendum 1542.
- **cl460 and f03.** Step 5, the verdict store: they are green now.
- **cl351, cl409 and f06.** No step answered (R4(b)). Step 5 only narrows where the cause is. The record cannot
  name the failing clause because it keeps a 300-character tail.

## 2. Per gate: the evidence, file:line with quote

### 2.1 mc_cl140_holdout_discipline — STALE EXPECTATION (a ratified ruling moved the bar; the gate was not carried)
- `adaptive_apex/research/holdout_discipline.py:492-493`: `# enough new bars that an edge the judge is tested to
  find would show. No moments on the read` / `# is UNDECIDABLE, never D0's figure`
- `scripts/mc_cl140_holdout_discipline.py:114-129`: `_row` builds a prior read with `g1_door_values`,
  `selection_overfit` and `holdout_discipline`, and **no holdout moments**.
- `scripts/mc_cl140_holdout_discipline.py:319-321` and `:327`: leg 1b's chain is made with that `_row`, and it
  requires `allowed.decision == hd.RETRY_ALLOWED`. HEAD's decide returns UNDECIDABLE there. The discipline worlds
  built at :142-151 also expect RETRY_ALLOWED from rows without moments.
- **The turn.** Commit 907e1dab (2026-12-03, F217 / CL-774 Rd-1, *"R-CL774-1 (d) RATIFIED in ledger addendum 1542
  item 10, 'adopted together with the change to tests/test_cl140_holdout_discipline.py's pin'"*) changed
  holdout_discipline.py and the TEST, but not the gate (its stat: `scripts/loop_background.py`, two tests).
  - gate_verdicts: the first head RED is 1eb1feb7, 2026-12-04. Every promotion before it was GREEN (first GREEN
    c1991be5, 2026-11-12).
  - c7ecb649 (2026-11-16, before 907e1dab) reads GREEN as base in the same closes where dc4f1b4f reads RED as
    head (12-11, 12-13, 12-14).
  - gate_digest adae36a629 is unchanged throughout, so the gate file did not move. The code under it did.
- **Fix.** Carry the ratified rule into the gate the way 907e1dab carried it into the test: `_row` gets holdout
  moments sized to the target block, by function identity. Add a twin with no moments that must read UNDECIDABLE.
  This uses no new number: the moments are copied from the ratified test fixture.
- **Ruling needed:** no. It follows R-CL774-1 (d), already ratified (addendum 1542 item 10).

### 2.2 mc_cl741_undeclared_statistic — STALE EXPECTATION (the fix the gate chose was shipped, so its plant arm is gone)
- `scripts/mc_cl741_undeclared_statistic.py:223`: `"C2": c2["c"] < c2["a"]`. The PLANT line of the docstring is
  *"a on the P90 kind in scenario T has a wrong rate > 0.10"*.
- Arm a is *"the shipped reader on the row as written"* (docstring), and `:140` calls
  `VF.drift_vs_registry([swapped], ...)` on the SHIPPED module.
- `adaptive_apex/execution/venue_fee_measure.py:532-534`: `def _undeclared_spread_verdict(...)` /
  `"""F85 / CL-741, option (c'), as ruled: a schedule that does not say which`. Commit 9a0f7d2c (2026-11-29,
  *"F85 / CL-741 BUILT as RULED ... R-CL741-1 option (c')"*) moved option c' INTO the shipped reader, so arm a is
  now c'.
- **Measured.** Promotion row 38's tail: `"plant_a_wrong_P90_T": 0.0133` and `"C2": false`. On 2026-11-20 the live
  artifact `artifacts/mc_cl741_undeclared_statistic/mc_cl741_2026-11-20.json` read seed 11 C2 `{"a": 0.1731,
  "c": 0.0044}`.
  - Last GREEN: ac8dccde, 2026-11-29 (the build landed that evening). First RED: 88437fee, 2026-12-02.
  - gate_digest 238f59d70f is unchanged.
- **Fix, two candidates (differential section 3):**
  - (i) Pin arm a to the pre-build reader, compiled from `9a0f7d2c^` the way mc_cl409's A0 compiles judge.py from
    6f199556 (`scripts/mc_cl409_g4_intraday.py:775-780`). The gate then keeps scoring the question it was
    pre-registered on.
  - (ii) Treat it as a scored step-4 record whose question is settled: R-CL958-1's class, which is CL-1094's
    mechanism, accepted on its recorded run.
- **Ruling needed:**
  - for (i), no: an engineering repair that changes no threshold or arm.
  - for (ii), yes, if it is read as retiring a gate that stands on a ruled pre-registration (CL-1218: *"retiring
    any gate that stands on a ruled pre-registration stays Hussain's per gate"*).

### 2.3 mc_cl875_1_gics_vintage — STALE EXPECTATION (same shape as cl741; Sharia screen leg, compliance-adjacent)
- `scripts/mc_cl875_1_gics_vintage.py:127-132`: the void plants
  - `"G1_o0_reproduces_shipped"`: o0 must equal the SHIPPED `gic_exclusion`
  - `"G2_defect_reproduces"`: o0 must read the three CL-875 sub-industries clean
- Commit 1c9c9874 (2026-12-03, *"F218 / CL-875 BUILT ... the Sharia screen's GICS leg keys the three 2023 Financial
  Services sub-industries and reads an unknown sub-industry name UNMEASURED"*) changed the shipped function, so o0
  can no longer equal both the shipped reader AND the defect. The run reads VOID on every seed (row 38 tail:
  `1875 void ... 20261202 void`).
- History: GREEN at 88437fee (12-02) and 1a251a24 (12-03, both before the build); RED from 1eb1feb7 (12-04) on.
  gate_digest 27e54fcf64 is unchanged.
- **Fix.** The same two candidates as cl741:
  - (i) Pin o0 / `shipped` to `gic_exclusion` from `1c9c9874^`, via `git show`, the cl409 A0 pattern.
  - (ii) The R-CL958-1 class.
  - This changes no screen behaviour: `ratio_screen.py` is untouched either way.
- **Ruling needed:**
  - (i): no. It is a gate repair. The screen and universe do not move, and the gate's reader functions are pure
    copies (docstring: *"nothing in `adaptive_apex/` changes"*).
  - (ii): yes, on the same retirement rule as cl741, and the screen is §8 / compliance territory.
  - Flag: compliance-adjacent. Route (i) only, with no edit to `adaptive_apex/compliance/`.

### 2.4 mc_f10_cost_knowledge_and_bounds — STATE by design under a ratified ruling. Its remaining step is Hussain's act.
- Measured today, by calling the live tree's invariants alone (scratchpad `cl1095/f10inv_live.py`; live code
  7d906e6a plus its working copy):
  - I1–I4 hold; I6 holds (430 US names); I10 holds (201 names).
  - **I5 False**: *"STATE (a calibration vintage moved; not a rule failure): ... ATEYY.US@v1 STATE vintage moved,
    unpinned: derives ('THIN_ROLL', 47.36), registered ('THIN_ROLL', 56.0); move recorded: same-commit
    discordance: gate commit c1991be5 read GREEN on 2026-11-12 and RED on 2026-11-24"*.
  - **I9 holds**, measured from `data/health/kraken_kappa_samples.jsonl` (246,662 rows, 4,253 clean; pooled
    clean lower95 0.3082; BTC-USD lower95 0.1850 n 2438 → P3; ETH-USD 0.6306 n 1112 → P3; SOL-USD ≈0 n 700 →
    P1; every pair bounded and as ruled).
  - That leaves one failing invariant (I5), matching the tail: *"RED: 9 of 10 invariants hold"*.
- `scripts/mc_f10_cost_knowledge_and_bounds.py:345-346`: *"STATE is never a hold: the invariant reads False with
  its what beginning "STATE""*. This was built as R-CL1006-1 C+S (b7a0daec), ratified in addendum 1542 item 15.
  Ledger (`MILESTONE_LEDGER.md`, R-CL1006-1 lines): *"The ATEYY/AIQUY quote-sampling day stays Hussain's act."*
- History: c1991be5 GREEN on 2026-11-12 and RED as base on 2026-11-24, with code and gate unchanged. The vendor's
  bytes moved (window 2026-11-13..17, recorded in research/R-CL1006-1-calibration-bytes-ask.md §1.1).
- **Class: ENV/DATA, the declared STATE of a ratified ruling.** It is not a regression.
- **Fix.** Give the red a carrier: an owner key or accepted-red entry naming R-CL1006-1 part 2 (the quote-sampling
  day), *"RULING CL-1006"* as the ledger's LEFTOVERS line reads. The cure itself (re-pinning the v1 calibration
  on new quotes) is a cost figure in a decision path.
- **Ruling needed:**
  - for the carrier, no: registration only.
  - for the cure, YES: money / cost registry, his act, already standing in his queue.

### 2.5 mc_cl460_label_drift — NOT RED NOW. The reds were ENV/HARNESS at the time.
- GREEN on 2026-12-14 (dc4f1b4f, release_gate, 5,489.8 s) and 2026-12-18 (3bd21c50, release_gate, 5,060.6 s).
- REDs from 12-04 to 12-07 (head 1eb1feb7 and 0ba5bb7e). On 12-07, attribution runs of six other commits read RED
  too (a51a5683, d7a9ecbd, 324b42ed, 0e9e1f23, 1eb1feb7, f928c5aa), all at about 5,000–5,500 s. Then four
  TIMEOUTs on 12-11..14 at about 5,800–6,370 s.
- Many commits reading RED on the same day, then the same gate digest (c344b7c551) reading GREEN later, puts the
  cause outside the commit.
- **The finding that remains is time.**
  - Budget: `adaptive_apex/governance/release_gates.py:230`, `"scripts/mc_cl460_label_drift.py": 5676,  #
    measured 1891.7 s, recorded 2026-11-19`.
  - The runs since 12-04 take 5,060–6,370 s (2.7–3.4x the measured solo). The GREEN on 12-18 used 89% of the
    budget.
  - Under addendum 984's rule this is CL-990's budget-breach class (HC.gates.budget_breach), not CL-1095's.
- **Fix.** No build here. Close it on evidence, and hand the duration to CL-990 / CL-1093's solo re-measure.
- **Ruling needed:** no.

### 2.6 mc_f03_data_gate — NOT RED NOW. Cured. Its cause is not identified.
- **Two gate states.**
  - Old gate (digest bf208596a6): RED 11-21..11-29; GREEN once on 11-30 (a2ccc15f); RED again on 12-01 (fe361e0a).
  - 03042391 (2026-12-01, *"F03 / CL-997 BUILT ... refuses ... on a root that does not hold its live stores"*)
    produced digest 0c564c684a. That digest read RED on 12-01..12-08, then GREEN from c14bfb3e (12-08) through
    3bd21c50 (12-18), six head runs.
- The same digest reading RED and then GREEN puts the cure outside the gate file: the release lane's carried
  stores, or code under the gate.
- **R4(b): this explains why it is green, not why it was red.** The record cannot separate them (300-character
  tail).
- **Fix.** None owed: close on six green runs.
- **Ruling needed:** no.

### 2.7 mc_cl351_cache_pair_journal — UNRESOLVED (leading: ENV, machine load on the contention arms)
- Verdict line, row 38: `"verdict": "RED (6 of 7 invariants; 3 plants run, each RED as required)"`. One of
  J1, J2, J3, J5 or J7 failed (J4 and J6 hold, by the branch taken at `:205-209`). **The record does not say which:
  every stored tail is 300 characters (rows 10–38).**
- `scripts/mc_cl351_cache_pair_journal.py:194-202`:
  - J3: `b["fell_back"] == 0 and b["refused"] == 0 and b["door_torn"] == 0 ...`
  - J5: `res["shared"]["publishes"] >= 10 * max(1, b["publishes"])`
  - Both are timing-sensitive. The SHARED publishes in the tails vary from 40 to 147 across rows 10–38.
- **Why ENV leads.**
  - The gate digest held at 632c609639 from 11-30, which read GREEN on 11-30 (a2ccc15f) and 12-01 (fe361e0a) and
    RED from 12-02 (88437fee).
  - The OLD gate (4bb3b547e2) on OLD code also reads RED as base from 12-02: da02e00b 12-02, 56a56b98 12-08,
    c7ecb649 12-11, e8f5d5ab 12-12. Those same digest and commits read GREEN through 11-26.
  - The gate reads no live store: `arm_census` scans the commit's own code, and every other arm uses temp
    folders.
  - So the input that moved on 2026-12-02 is the machine.
- SOLO_GATES (`release_gates.py:222-223`) makes J5 solo within one promotion run, but not across the machine,
  where closes run at the same time.
- **Evidence missing:** the invariants dict of one failing run. The full JSON goes to stdout and is cut to 300
  characters.
- **Fix, after the evidence:**
  - If J5: CL-469's solo reading has to become machine-solo, or the bar read against the measured busy share. That
    is a 46.3 / threshold matter, so **ruling y**.
  - If J3: a harness or contention defect in `runtime/kill_trial.arm_contend_journal`, owned by F98, not CL-1095.

### 2.8 mc_cl409_g4_intraday — UNRESOLVED (window narrowed by the attribution lane's own runs)
- Tail, row 38: `VERDICT RED: 3 seed(s), adopted A3, shipped A3m` with `"build_matches_decision": true`. So the red
  sits in a per-seed invariant or plant, A0, B, C or D (`scripts/mc_cl409_g4_intraday.py:816-846`). The clause is
  not in the tail.
- **The bisect from gate_verdicts** (digest 581a144b87 throughout, so the gate file did not move):
  - The last GREEN is bd2750b6 (2026-11-17 14:36Z), read GREEN by attribution on 12-12 and 12-13.
  - The first RED is 4f6d0408 (2026-11-19 13:34Z), RED as base on 12-09.
  - Every commit after reads RED, and every commit before reads GREEN, including runs as late as 12-14. **So it is
    commit-dependent, i.e. code, not ENV.**
- In that window, 417 commits:
  - The gate's direct imports, `adaptive_apex/research/judge.py` and `adaptive_apex/research/g4_clock.py`, are
    UNCHANGED.
  - In `adaptive_apex/series`, only 992ed23d changed (`trusted_series.py`, F43 / CL-864). judge.py and g4_clock.py
    do not import trusted_series.
  - `adaptive_apex/governance/git_env.py` changed at 436f987f (F22 / CL-830, CL-848, CL-849). A0 compiles HEAD's
    judge through `git show 6f199556:...` with `scrubbed` (`:775-780`).
- **Evidence missing:** one RED run's full output, which names the clause, and a bisect between bd2750b6 and
  4f6d0408. That bisect is about 9 runs of about 2,800 s each, heavy, and needs the assistant's word.
- **Possible regression; not in live trading code** (a research g4 gate).
- **Ruling needed:** unknown until the clause is known. If the red is a g4 verdict move in judge's path, it bears
  on G6 strategy judgement, so it routes to a ruling.

### 2.9 mc_f06_trial_slots — UNRESOLVED (leading: the E twin reading the live loop's ledgers)
- Tail, row 38: `RED: 21 checks, 9 plant checks ran, seeds [7, 11]`. The failing check is not in the tail.
- **Why outside the commit:**
  - The newest digest d6419b7029 read GREEN through fe361e0a (12-01), then TIMEOUT 12-01..12-03 (default 900 s
    budget) and RED from 12-04.
  - The OLD gate (efc41e80dd) also reads RED as base from 12-02 (da02e00b, 56a56b98, c7ecb649, e8f5d5ab), and the
    same date as cl351.
  - The gate reads live stores in the release's estate copy:
    - `scripts/mc_f06_trial_slots.py:120`, `REPO / "data" / "cache" / ...`
    - `:127`, `REPO / "data" / "loop_state" / f`
  - Its E twin (`:640-653`) requires `e["labelled"] == e["label_targets"] and ... e["unclustered"] == 0 and
    e["scopes_consistent"] and e["judged_consistent"]` over the REAL loop's ledgers.
  - The gate's own note at `:582-587` records that inputs moving under it made two runs disagree once before.
- **Evidence missing:** the failing check line. The rows carrying the E twin's subjects (CL-612 / CL-738 hold
  route) need re-reading once it is known.
- **Fix:** after the evidence. If E fails on a new live registration with no label, the red is a real defect in
  the loop's writer (F06's), not the gate. **Ruling:** n for engineering.

## 3. Differential (two or more candidate gaps per group)

- **G1: cl140, cl741, cl875 (a ratified or ruled build changed shipped behaviour; the gate kept pinning the old
  one).**
  - (a) The gates are stale: the builds were right and the gates were not carried.
  - (b) The builds regressed what the gates guard.
  - What separates them: each build cites its ruling (R-CL774-1 (d) ratified 1542 item 10; R-CL741-1 (c') "both"
    d374390f; R-CL875-1), and each gate's RED begins on the first promotion after that build, with the gate
    digest unchanged. (a) holds.
  - (c) The gate should have been retired with its row (CL-1094 / R-CL958-1). Separated by whether the gate still
    guards a live mechanism:
    - cl140 does (the holdout discipline runs nightly), so repair.
    - cl741 and cl875 are pre-registered decision records whose decision is now shipped, so repair (pin the
      pre-build reader) or the R-CL958-1 class.
- **G2: f10 (a declared STATE).**
  - (a) A ratified STATE awaiting his act.
  - (b) A cost regression.
  - Separated by I5's own text (*"not a rule failure"*), by c1991be5's same-commit discordance, and by I9 and I6
    holding today.
- **G3: cl460, f03 (no longer red).**
  - (a) Load or time.
  - (b) A transient input.
  - Separated, for cl460, by the duration series against the budget; for f03 by nothing (cause unrecorded).
- **G4: cl351, f06 (red on old code too since 2026-12-02).**
  - (a) Machine load.
  - (b) Live-store content.
  - (c) The release lane's environment (estate copy or git).
  - What would separate them: cl351 reads no live store, f06 does, and both turned the same day. Either (a) for
    both, or (a) for cl351 and (b) for f06. The missing clause decides it.
- **G5: cl409 (commit-dependent, 11-17..11-19).**
  - (a) The git_env change on A0's `git show` path.
  - (b) A series change.
  - (c) A change elsewhere in the import closure.
  - What would separate them: one RED run's clause, then the bisect.

## 4. Gap (R3)

What is missing:
- (1) **No carrier.** The four reds whose cause is known (cl140, cl741, cl875, f10) are carried by no OPEN row, no
  owner key and no accepted-red entry, so every promotion reads them UNOWNED.
- (2) **No clause in the record.** For cl351, cl409 and f06 the record keeps 300 characters of output, so no
  session can say WHICH clause failed without re-running a heavy gate. This is why three of nine stay UNRESOLVED.
  It is a gap in the promotion record: `release_gates` keeps the tail, not the failing clause.
- (3) **The step a build forgets.** A build that changes behaviour a pre-registered gate pins does not re-carry
  the gate. 907e1dab carried the test and not the gate; 9a0f7d2c and 1c9c9874 carried neither.

What the system does today:
- It reads all seven as UNOWNED RED every night (HC.release.promotion).
- The promotion fails on them among the 77 failing, row 38 / promotion_runs 2026-12-18.log:579.

## 5. Classification (delegation interval)

| gate | class | fix | in the interval? |
|---|---|---|---|
| cl140 | STALE (R-CL774-1 (d)) | carry the ratified moments into `_row`; add a no-moments twin | no |
| cl741 | STALE (R-CL741-1 c' shipped) | (i) pin arm a to `9a0f7d2c^`, or (ii) the R-CL958-1 class | (i) no; (ii) yes (retiring a ruled pre-reg gate, CL-1218) |
| cl875 | STALE (R-CL875-1 shipped) | (i) pin o0 to `1c9c9874^`, or (ii) the R-CL958-1 class | (i) no, compliance-adjacent, gate-only; (ii) yes |
| f10 | ENV/DATA, the declared STATE of R-CL1006-1 | carrier now; cure = the quote-sampling day | carrier no; cure YES (money/cost, his act) |
| cl460 | not red; ENV/HARNESS (time) | close on evidence; duration to CL-990 / CL-1093 | no |
| f03 | not red; cured, cause unrecorded | close on six greens | no |
| cl351 | UNRESOLVED (lead ENV) | evidence first; then J5 = ruling y, J3 = F98 harness | possibly (a threshold, 46.3) |
| cl409 | UNRESOLVED (commit-dependent bd2750b6..4f6d0408) | evidence first, then bisect | unknown |
| f06 | UNRESOLVED (lead: live ledgers / E twin) | evidence first | likely no |

## 6. Pre-mortem — "assume this fix failed in a month: why?"

- **cl140's moments are copied from the test fixture,** and the next ruling on RETRY_TARGET moves them again: the
  gate and test drift apart once more. Mitigation: have the gate import the test's fixture builder, or a shared
  one, rather than a second copy.
- **Pinning the pre-build reader via `git show`** breaks under a scrubbed git env in the release lane. That is
  exactly cl409's G5 suspect. Mitigation: pin the source text as a committed file, not a live `git show`.
- **The f10 carrier becomes permanent:** his act never comes, and the accepted red hides a real I5 rule FAIL
  later. Mitigation: the carrier accepts only an I5 whose text begins "STATE" (the clause, not the gate), the way
  R-CL245-1's entry reads `{"I3"}`.
- **Closing cl460 and f03 on greens** hides a recurrence. Mitigation: HC.gates.budget_breach already watches
  cl460's duration. For f03, its green runs are recorded.

## 7. Reconciliation (code / vault / research)

- **cl140.** The code (holdout_discipline.decide, HEAD) and the vault (CL-774 row; addendum 1542 item 10) agree.
  The GATE disagrees with both. Why: an unbuilt intent. The ruling named the test, the build changed the test, and
  no one named the gate.
- **cl741 and cl875.**
  - The code and the vault agree that c' and the 2023 keys are shipped.
  - The gates disagree, because their arms are defined as "the shipped reader", which was the defect only until
    the decision shipped.
  - Why: a stale document inside the gate. Its docstring describes the pre-build world.
- **f10.**
  - The code reads STATE.
  - The vault/ledger says *"stays Hussain's act"*.
  - The research (R-CL1006-1 §1.1) says the vendor's bytes moved.
  - All three agree; nothing carries the red. Why: a carrier was never registered.
- **cl351, cl409, f06.** The code cannot be reconciled without the failing clause. The record (gate_verdicts) and
  the code disagree on nothing yet, because no record states the clause.
- **External research.** None was needed (R4 step 7 not reached). The Barr et al. 2015 citation in cl460's
  docstring was not re-read.

## 8. Measured on our stores (the own-measurement leg)

- `data/governance/promotion_acts.jsonl` (live): rows 27–38, each gate's verdict, seconds and 300-character tail
  (scratchpad `cl1095/fail.py`, `tails.py`, `t351.py`).
- `data/governance/gate_verdicts.jsonl` (live, 14.5 MB): per gate, the GREEN→RED turn by commit, side, source
  and gate digest (scratchpad `cl1095/gv.py`, `gv2.py`, `py.py`).
- `data/health/kraken_kappa_samples.jsonl` (live): f10 I9 inputs (scratchpad `cl1095/i9.py`).
- `data/cache/*_US_15m.csv` (live, 1,293 files): f10 I5/I6/I10 called alone through live-tree code (scratchpad
  `cl1095/f10inv_live.py`).
- `data/governance/promotion_runs/2026-12-18.log`: verdict lines 131, 200, 235, 279, 349, 358, 360 and 578.
- `artifacts/mc_cl741_undeclared_statistic/mc_cl741_2026-11-20.json` (live): the last recorded GREEN-era arm a.

## 9. What is owed next (for A4, not done here)

1. **Repair cl140**: carry the ratified moments. Engineering, no ruling.
2. **cl741 and cl875**: choose (i) pin the pre-build reader (no ruling), or (ii) the R-CL958-1 class (a retirement
   ask). Recommend (i) for both.
3. **f10**: register the I5-STATE carrier, with the cure named as R-CL1006-1 part 2, his act.
4. **cl460 and f03**: close on evidence. Hand cl460's duration to CL-990 / CL-1093.
5. **cl351, cl409 and f06**: get the failing clause. Either one solo run each, which needs the assistant's word
   (machine quiet rule), or better (R3: build the gap), have the promotion record keep each gate's failing-clause
   line rather than a 300-character tail. The latter is probably CL-1092 / CL-1186 territory; check before
   building.

## 10. Sources (graded; added 2026-12-18, session A4, at the build)

| Grade | # | Source | Finding | Scope |
|---|---|---|---|---|
| A | 1 | Pinto, Sinha and Orso, "Understanding Myths and Realities of Test-Suite Evolution", FSE 2012 (peer-reviewed) | test modifications are common, and many are repairs of tests the code's INTENDED change broke, not fixes of bugs (paraphrased) | Why a gate that turns RED after a ruled build is first a stale-expectation suspect: the G1 class here. |
| A | 2 | Labuschagne, Inozemtseva and Holmes, "Measuring the Cost of Regression Testing in Practice", ESEC/FSE 2017 (peer-reviewed) | of failing builds in open-source CI, a large share of non-flaky test failures came from tests that needed updating, not from code bugs (paraphrased) | ARGUES THE OTHER WAY on cost: an obsolete test still costs every run until repaired, and the other share ARE regressions, which is why each gate here was routed to a commit and a quote before being called stale. |
| D | 3 | `data/governance/gate_verdicts.jsonl`, the promotion record's `mc.runs` tails (live tree, read-only) | per-gate first RED and last GREEN commits (section 2) | The measurement. |

## 11. Build, 2026-12-18 (session A4): the G1 class repaired; the rest stays as routed

- **cl140** (`scripts/mc_cl140_holdout_discipline.py`): `_row` carries Rd-1's holdout moments (the test's own
  fixture, sized from `hd.MINTRL_Z` to a 99.5-bar target block); the own-MinTRL-inf world split into 109 refuses /
  110 retries; a no-moments UNDECIDABLE world added; random chains judged on TARGET_BLOCK + hold; the plants carry
  every other PriorRead field (`dataclasses.replace`). On b9d6feca: RED, 36/36 plants, 3/9 twins
  (`research/cl1095/cl140_on_b9d6feca.txt`); after: GREEN, 36/36 plants, 9/9 twins (`research/cl1095/cl140_after.txt`).
- **cl741** (`scripts/mc_cl741_undeclared_statistic.py` `read_arms`): arm a is the shipped reader on the row with
  its p90 set to its own median, which is exactly the pre-build median-alone verdict; no git, no old source.
  On b9d6feca RED (C2 false, plant 0.0133); after GREEN, and seed 11 reads C2 a 0.1731 / c 0.0044, the figures the
  2026-11-20 record holds (`research/cl1095/cl741_record_after.json`), so the arm is the one pre-registered.
- **cl875** (`scripts/mc_cl875_1_gics_vintage.py`): `pre_build_exclusions()` is the shipped map less the three
  ruled keys (1c9c9874 added exactly those); G1 reads "agrees, or differs only as the ruled change does". On
  b9d6feca VOID; after PASS, o0 failing K1 (the CL-875 defect) as pre-registered, r clean. Nothing under
  `adaptive_apex/compliance/` is touched.
- The pre-mortem's `git show` risk is avoided in both cl741 and cl875: neither compiles old source.
- **Not built here, each carried on as section 9 says:** cl460 and f03 are GREEN on the record (closed on that
  evidence); f10's I5 waits on Hussain's quote-sampling day; cl351, cl409 and f06 have no failing clause on the
  record; each was run alone on 2026-12-18 (or routed) and logged as its own residual row through the door:
  CL-1468 (cl351: alone it fails J5 ONLY, 6.71x against 10x at busy share 0.382, research/cl1095/cl351_alone.txt;
  a 46.3 matter on CL-469's solo reading, ruling YES), CL-1469 (f06: alone it fails the E twin ONLY, labels on
  46 of 48 registered trials with 2 hold nominations, after CL-738 FIXED 2026-11-17, a possible regression;
  research/cl1095/f06_alone.txt; joined F06 by mechanism), CL-1470 (cl409: commit-dependent, bisect owed) and
  CL-1471 (f10: a carrier for I5's STATE red; the cure waits on Hussain's quote-sampling day).

**Simulation leg (planted run):** tests/test_cl1095_stale_gate_expectations.py

Tests: 6 collected, 6 passed. On b9d6feca's three gate files the 4 plants fail and the 2 twins pass
(`research/cl1095/plants_on_b9d6feca.txt`).

**Agreement:** for the three G1 gates the code (each gate's RED on b9d6feca, GREEN after), the vault (the three
rulings: R-CL774-1 (d) in 1542 item 10, R-CL741-1 (c'), R-CL875-1 r in 1536) and the research (A1: an intended
change breaks its tests) agree that the gate, not the shipped code, was wrong. **Disagreement:** A2 warns that a
share of reds are real regressions; for cl351, cl409 and f06 the record cannot yet say which, so they are not
called stale.
