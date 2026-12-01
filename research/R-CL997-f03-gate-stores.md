# R-CL997 — the F03 data gate on a root without its live stores

F03-DATA-GATE-GATES-NOTHING, row CL-997 (K-class GATES, logged 2026-11-30 by A6 under F74 / CL-958).
Session A1, worktree wt-A1, 2026-12-01 (date -u). Built on 2b448ebc. CL-962, the cluster's other row,
is held on R-CL962-1 and is not touched here.

## Route (R4, in order)

**The claim, with its file and quote.** `scripts/mc_f03_data_gate.py` `pass_series`:
`open(os.path.join(REPO, "data", "loop_state", "bg_passes.jsonl"), ...)`. The row says it *"crashes with
FileNotFoundError wherever that store is absent: in a release export, in a worktree, and so in every
nightly promotion since seq 15, where it reads RED with no owner."*

1. **Our own data first.** Reproduced in wt-A1 at b961c81a: rc 1 in 7.6 s,
   `FileNotFoundError: ... wt-A1\data\loop_state\bg_passes.jsonl`. The crash is real in a worktree.
2. **The gate's own docstring** says *"Every invariant runs the shipped modules ... on the estate's own
   cached series and stores. Nothing here writes a live store."* It names its stores and claims no
   behaviour where they are absent. Silence, R4 (b): the claim survives this step.
3. **Provenance and its scope.** The row's measurement is one worktree run (wt-A6, 1.1 s) plus the
   promotion's list of failing gates. The "every nightly promotion" clause is an inference from that list;
   no promotion run of the gate was read.
4. **Who consumes the value.** `tools/promote.py` runs the gate inside `_hermetic_release` (the
   benchmark's estate copier, which copies `data/` from the live root, `health/benchmark.py`
   `make_estate_copy`). The close runs it in the same kind of copy.
5. **The store of what happened.** `data/governance/gate_verdicts.jsonl`, 45 rows for this gate: every
   promotion run took **130 to 148 s**, not 1 s; the gate ran to its verdict. Since 11-21: release_gate
   RED 9, GREEN on 11-30 (a2ccc15f). **The promotion REDs are not the crash.** R4 (a): the row and the
   record disagree, and that is a finding.
6. **The ledger.** CL-984 (OPEN, R-CL984-1 with Hussain): non-US daily files alternate between
   `adjusted_close` and raw `close`.

**What the promotion RED is, measured.** `tools/worktree.py gate --path . --keep` (CL-605's estate copy,
2026-12-01 ~11:40Z): RED rc 1 in 102.5 s, 7 of 8 invariants, digest e61b242c47e9. The failing invariant is
I2, one row: `005930.KO buy_and_hold, refused_by splice_seam`. The live
`data/cache/005930_KO_daily.csv` (written 2026-12-01 08:43Z, vintage field `close`, digest 58a1b2c1)
carries Samsung's 2018 50:1 split unadjusted: 2018-04-27 2,649,999.95, then 2018-05-04 51,900.0
(`data_defects.seam_indices` index 5528). The vintage ledger `data/cache/vintages/005930_KO_daily.jsonl`
alternates `adjusted_close` and `close` many times a day from 11-19 to 12-01. **So the promotion's RED on
this gate is I2 refusing a real seam that CL-984's alternation puts into the cache: a true detection,
owned by CL-984.** Not measured: which vintage each promotion's copy held (the verdict rows carry a date,
not a time), so the 11-30 GREEN is consistent with an `adjusted_close` copy, not shown to be one.

**The step that answered:** step 5 for the promotion clause (it is wrong); step 1 for the worktree crash
(it is right).

## Differential

* **G1 (the row's reading): a crash where one file is absent.** Fix: resolve the path, or catch the
  error. Evidence for: the worktree run. Against: it explains none of the promotion REDs (step 5).
* **G2: the gate has no precondition that its stores are under its root.** Where they are absent it
  crashes (I2) OR PASSES VACUOUSLY. Separating evidence, measured on the plants: over an empty
  `data/cache`, `clean_pool` returns no series and I1 reads OK on 0 of the 12 it samples; over 3 clean
  series I1 reads OK on 3. I2 over passes whose daily files are absent marks each row "UNREAD" and stays
  OK; I3's census over zero files is OK; I3 skips MXNZAR when its file is absent. Only I2's open of the
  passes stopped a worktree run from printing a GREEN made of nothing. Fixing G1 alone (catch or skip the
  passes) would turn that crash into a GREEN on no data: F03's own name, a gate that gates nothing.
* **G3: the promotion's RED.** CL-984's, measured above. Not this row's gap.

G2 is the gap; G1 is its one visible symptom; G3 belongs to CL-984.

## Gap

**Missing:** a precondition, in the gate, that the live stores its invariants read are present and large
enough to sample, with a refusal when they are not. **Today, in its absence:** on a root without the
stores the gate crashes at I2 (rc 1, read by `release_gates` as RED and by `red_routing` as CRASH), and on
a root with the passes but a short cache it would read GREEN with I1 and I3 measured on fewer series than
they claim, or none.

## Classification

Engineering. No money, no venue order, no universe or compliance change, no §51 or §46.3 amendment, no
append-only rewrite, no external send, and no new number in a decision path: the pool sizes are the
invariants' own (I1 samples 12, I3 24), and the gate is not a decision path. No ruling needed.

## Pre-mortem

Assume this failed in a month. Why?
* **The refusal hides a real RED.** A store goes missing in the estate copy itself and the gate now reads
  REFUSED where a crash used to be loud. Answer: in the copy the stores are copied from the live root, and a
  REFUSED is still rc 2, which `release_gates` counts as failing (`FAILING` holds RED), so nothing turns
  green; `red_routing` only re-labels it, as it was built to.
* **A new store is read and not declared.** A later invariant reads a fifth store and the list here does
  not name it. Answer: the list is beside the invariants it serves; a missing store still fails loudly in
  the invariant (it does not become vacuous) unless it is sampled through the pool, which is guarded.
* **The promotion RED is blamed on this build.** It stays RED after the build, because I2's RED is CL-984's.
  Answer: said in the route, the addendum and the hand-off, so CL-997's close is not read as clearing it.

## Research (graded, addendum 411)

| Grade | # | Source | What it says here |
|---|---|---|---|
| A | 1 | Gruber, Lukasczyk, Kroiss, Fraser, "An Empirical Study of Flaky Tests in Python", ICST 2021 | A "brittle" test *"needs s to set up a shared state ... When run in isolation, a brittle fails"*: a check whose outcome depends on state another actor sets, here the live loops. Quote as carried in `adaptive_apex/governance/suite_lanes.py` (CL-378), not re-read this session. |
| A | 2 | Breck, Cai, Nielsen, Salib, Sculley, "The ML Test Score", IEEE BigData 2017 | **Argues the other way:** *"Monitor 2: Data invariants hold in training and serving inputs"*. Checks on live data are worth keeping, so the fix must not rewrite the gate onto fixtures or drop its live reading. Quote as carried in `suite_lanes.py`, not re-read this session. |
| B (Google describes its own practice and sells nothing here; self-published practice, not replicated) | 3 | Winters, Manshreck, Wright, *Software Engineering at Google*, ch. 14 | A copy *"trades fidelity for safety"*: the estate copy is the right place for a live-store gate, at the price of reading the stores as copied. Quote as carried in `adaptive_apex/governance/gate_copy.py` (CL-605). |
| D (our own record) | 4 | `research/R-CL958-promotion-reds-owners.md`, class A | *"refuses to run. rc 2 with a REFUSED line"*: the estate's convention for "no verdict on code", read by `governance/red_routing.py` `REFUSED`. |

**Decided on A:** source 1 names the defect class (state-dependent outcome read as a code verdict);
source 2 forbids the easy fix of making the gate hermetic. **B shaped** where it runs: the estate copy.

## Reconciliation

* **Code (what runs):** the gate reads stores relative to its root; `gate_copy` (CL-605) and the close
  run it in an estate copy that holds them; nothing refuses where they are absent.
* **Vault (what was ruled):** ARCH-06 §28.F: a worktree carries no link onto the live stores (addendum
  932). CL-605 built the estate-copy route because such gates *"cannot run in a worktree at all"*. CL-424
  (ruled, addendum 951) declares state files the copy lacks; it does not apply here, since the copier
  carries `data/`.
* **Research:** keep the live reading (source 2) and refuse rather than vote where the state is absent
  (source 1).
* **Where they disagree, and why:** the row reads the promotion RED as the crash. That is a provenance
  scope error (R4 step 3): one worktree run was generalised to the copy, which holds the stores. Reading
  the store through `live_root` from a worktree (a third option) was considered and dropped: it reads live
  stores the loops are writing, from a tree §28.F gives no link onto, and duplicates CL-605's route
  (checklist: an existing module it duplicates).

## Own measurement

Measured on this tree and on an estate copy of the live stores, 2026-12-01:
* wt-A1 at b961c81a: rc 1, FileNotFoundError at I2 (the row's crash, reproduced).
* Estate copy (`tools/worktree.py gate`, snapshot 5d691fea): RED rc 1, 102.5 s, I2 only, digest
  e61b242c47e9; derived from data: `data/cache/005930_KO_daily.csv` and its vintage ledger, as above.
* With the build, in the SAME kept copy: RED, 7 of 8, digest **e61b242c47e9**, identical. In wt-A1: rc 2,
  two REFUSED lines naming all four absences and the route. `release_gates.signal_of` still reads RUN.

## Simulation

No figure, threshold or policy moves, so no `scripts/mc_` gate is owed. The planted run is the proof:

**Simulation leg (planted run):** tests/test_cl997_f03_gate_stores.py

* RED plant 1: `main()` on a root with the check registry and no stores. On b961c81a: FileNotFoundError at
  I2. With the build: rc 2, REFUSED, each store named, the route named, no VERDICT line.
* GREEN twin 1: the same `main()` on a root holding every store (run stubbed): rc 0, VERDICT GREEN, no
  REFUSED. GREEN before and after.
* RED plant 2: I1 over a cache of 3 clean series. On b961c81a: ok=True on 3 of 12. With the build: raises
  `StoresAbsent`.
* GREEN twin 2: I1 over 12 clean series: all 12 sampled, ok. GREEN before and after.
* Scenario check: the gate's own R24 plants are untouched (no plant path changed); the healthy digest in the
  copy is identical, so no scenario the gate covered is lost.

## Break-test before adopting (addendum 411)

* reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none; nothing is
  judged or sized.
* a settled ruling it re-opens: none. It follows §28.F and CL-605, and leaves CL-424's shrink-only
  manifest alone.
* an existing module it duplicates: none. It reuses the REFUSED convention `red_routing` reads, and names
  CL-605's route rather than building a second way to reach the stores.

## Build

`scripts/mc_f03_data_gate.py`: `STORES` (the three store files, each with the invariant that reads it),
`POOL` (I1 12, I3 24, the counts the invariants already sampled), `stores_absent()`, `StoresAbsent`, and
`_pool()` (a short `clean_pool` refuses). `main()` checks first and prints `REFUSED:` twice (what is
absent, then the route) and returns 2; a short pool met during a run does the same. `pass_series` reads the
new `PASSES` constant.

**What the mechanism does that the check does not require (R3):** it names every absent store, not only the
one that crashed; it closes the VACUOUS GREEN (I1 and I3 on a short pool) that a crash-only fix would have
opened; and it names the route that does carry the stores.

**Agreement:** the code leg (the worktree crash, the vacuous I1), the store leg (gate_verdicts' 130-148 s
runs, the copy's I2 on 005930.KO) and the research leg (a state-dependent outcome is not a code verdict;
keep the live check) agree that the gate must refuse, not crash or pass, where its stores are absent. They
DISAGREE with the row on the promotion: its REDs are CL-984's seam, measured, and stay RED after this build.
