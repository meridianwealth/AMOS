# R-F110 — the learned ledger's gate against signed CR-007 (CL-381), stations 1 to 3

Session A4, worktree wt-A4, 2026-11-12. Hand: F110-LEARNED-GATE-CR007#2, dispatched
from batch B-1, RESEARCH ONLY to station 3. **Research only: nothing in the code,
the register's Status or the tier changed.** Measured read-only on the live
stores (the live tree, HEAD e30e4a1c; this worktree at 4cc38c1d), with
`adaptive_apex/reporting/l_emitter.py` `_learned` and the stores each line names.

## 0. What holds this cluster — a ruling or the tier gate?

The hand reads *"RESEARCH ONLY to station 3 (ruling-blocked)"*. **The ruling is
given.** Ledger addendum 886 (2026-10-26): *"CL-381 RULED by Hussain, "yes"
(option a); none self-resolved"*, option (a) as amended by prod-2f's break test
(`research/R-CL358-git-isolation.md` section 4a): the gate enforces CR-007's
text, and the change events the estate already reads as learned are fed to it as
receipted change rows. The register cell carries the same dated note. R2: no
ruling is raised again.

**What actually holds it is the tier gate.** `tools/fold_clusters.py` declares
F110 `tier=3`, and `--waves` prints it *"[tier gate: after tiers 1-2]"*. The
wording "ruling-blocked" comes from one constant,
`adaptive_apex/governance/dispatcher.py` `RESEARCH_ONLY`, used for both the
ruling hold and the tier hold (line 378's *"no approved cluster may be built now;
{RESEARCH_ONLY} by {held_back...}"*). So a tier-held hand tells its session that a
ruling is missing. It sent this session to the ledger to look for one. That is a
LEFTOVER outside this cluster's diff, so it is logged through the door (section 5).

## 1. Station 1 — RE-VERIFY (R4 steps 1 to 6, run today)

1. **Our data.** `data/receipts/chain.jsonl` verifies VALID and holds **53 rows:
   39 lesson, 11 fill, 2 run, 1 drill** (the row's figure: 16 rows, 2 lesson).
2. **The failing thing's docstring.** `learned_gate`: *"an entry passes only with
   ALL of who (the component), what (the change), ev (citable evidence), eff (a
   named downstream effect) and rcp (a receipt id)"*. The code tests only that
   the five strings are non-empty. `_learned` offers every `kind == "lesson"`
   receipt.
3. **Provenance and scope.** CR-007 (signed): *"A learning event is emitted ONLY
   when all five are true: a named component changed a parameter or a label; the
   evidence is citable (window, n, source); a downstream effect is nameable; a
   receipt exists; and the change is reproducible from the ledger"*. CR-018: *"an
   empty learning ledger is honest; unreceipted entries are not"*.
4. **The consumer.** The `learned` key of `build_l`, drawn as the charter's
   learning ring.
5. **The store that records what happened.** `l_emitter._learned('.')` today
   returns **39 rows**, every one `decay_monitor`, every cause *"none crossed,
   score fell"*. They cover 4 strategies (S-BG-10385, S-BG-10924, S-BG-11265,
   S-BG-12567) on 16 dates from 2026-10-21 to 2026-11-11. Each lesson's own
   statement ends *"Not a retirement on this reading (T-R11)"*, so no parameter
   or label changed.
6. **The ledger.** Addendum 886 rules (a). No later addendum changes the gate.

**Outcome: LIVE, and larger.** The row's 2 published observations are now 39:
19.5 times as many in 20 days, one per held strategy per tester cycle. The fault
grows with the forward book, and every new held strategy adds a row a day.

## 2. The ruling's known gap, measured: which producer records an old value?

Addendum 886: *"which of the three producers records the old value is unmeasured
and the build owes it per producer; a producer that cannot name its old value
cannot qualify."* Measured here, on each producer's own store.

| Producer (`failure_learning` line) | `failure_learning` reads | What its own record shows | Old → new on the record? |
|---|---|---|---|
| fabric shadow promotion (`data/prospecting/fabric_ledger.jsonl`, `SHADOW_PROMOTION`) | learned | **24 promotions in 94 challenges**, each row carrying `patch_id` (new) and `displaced_patch_id` (old), with `entry_id` and `occurred_at`. Latest 2026-11-12: forex/global/majors over equity/EU/staples | **YES**, recorded on the row. Qualifies as it stands. |
| fabric focus set (same ledger, `FOCUS_DECISION`) | (not a line) | 744 decisions on 72 dates. The focus SET changed **15 times**, the latest on 2026-11-12 (equity/NL/unclassified out, equity/EU/staples in). `displaced_patch_id` is null on every row | **DERIVED only**: the old value is the previous date's set, which the ledger can reproduce but the row does not name |
| hunt allocator (`data/loop_state/bg_hunt_allocation.jsonl`, `plan` rows) | learned (*"the redirected budget is where the finds are"*) | **315 plans from 2026-09-18 to 2026-11-12. `focus` is `['equity@1d', 'forex@1d']` on all 315, and `tier_split` is one value on all 315.** The per-arm SW-UCB `index` moves every plan | **NO change event.** The focus never moved, so there is no old value to name. The index moves mechanically every sweep, which is a computation, not a change of a ruled parameter. |
| judge family fade (`data/loop_state/bg_failures.jsonl`, `family_fade`) | learned | 6,196 failures, 3,178 with the block, **5 whole-family fades**, each *"REPORT ONLY"* by its own basis, with thresholds *"a priori, UNRULED"* | **NO**: a label on a report row that routes nowhere, so no parameter or label of the estate changed |
| family convention re-validation (`data/loop_state/bg_convention_revalidation.jsonl`) | (not a line) | 7 rows, **`applied` False on all 7** | NO, nothing applied, by ruling (CL-50: re-validation writes no convention) |
| lesson resolutions (`data/forward/lesson_resolutions.jsonl`) | learned (*"lesson(s) closed"*) | 634 rows: open → resolved, dated by evidence | A label change (the lesson's state), but on an OBSERVATION, not on a component's parameter. This is the "third reading" addendum 886 told the build to name, not merge. |

**RESTATED against the break test.** Section 4a's B2 named three producers whose
change "IS a parameter and label change": the judge's fade, the allocator's
redirected budget and the fabric's promotions. On their own records, **only the
fabric's promotions are a recorded change with an old and a new value.** The
allocator's "redirection" is a static focus whose finds-per-look are compared
with a shadow slice; nothing moved. The judge's fade is report-only by its own
basis. Both were read from `failure_learning`'s `status` word, not from the
stores. That was R4 step 5 skipped: B2 read the projection's word, not the record
the projection reads. So the build that addendum 886 authorises has **one
producer that qualifies today** (24 rows), and one that qualifies if the build
derives its old value (the focus set, 15 changes). **The ledger would read 24
rows, not [] and not 39.**

This does not reopen the ruling. Option (a)'s own clause, *"a producer that
cannot name its old value cannot qualify"*, already decides the allocator and the
judge. The measurement only says which producers survive that clause.

## 3. Station 2 — CLUSTER by mechanism

The Where cell names one owner module, `adaptive_apex/reporting/l_emitter.py`
(`learned_gate`, `_learned`), and one gap: a key check where the contract names
conditions. **One cluster, F110 as declared.** The ruled build also needs a
producer of receipted CHANGE rows. The chain's writer is `scripts/receipt_events.py`
(today it chains `fill`, `lesson`, `run` and `drill` only), and the fabric ledger is
the source. That is the build's DESIGN, inside the ruling, not a second row: no
second fault exists, and the producer gap is what the ruling ordered built.
`tools/fold_clusters.py` F110's `files` will need `scripts/receipt_events.py`
added at build time. That is the claim's business, recorded here so the claim
names it.

Shared surface to read before building (inventory): `adaptive_apex/reporting/failure_learning.py`
keeps its own wider "learned" STATUS word. Section 2 shows it disagrees with
CR-007 on two of three producers. It is a projection labelled as the wider
record, and l_emitter's own docstring already says so at its `failureLearning`
key. The build should name the difference on the page and not merge it
(addendum 886).

## 4. Station 3 — RANK

- **Constraint:** not on the money path, and it blocks no live-ready strategy.
- **Frees:** nothing. `tools/register_order.py --freed` names no row held on CL-381.
- **Detection:** the health estate cannot see it. No `HC.` question reads the
  `learned` key or CR-007. `adaptive_apex/health/benchmark.py` only classes
  CL-381 as K05. The fault has grown 2 → 39 rows with no alarm.
- **Size:** one gate, two pins, one receipt producer.

**Reading on station 3's own a priori rule:** *"2 = frees at least one register
row, or undetectable by the health estate"*. CL-381 is undetectable, so the rule
reads **tier 2**, while `tools/fold_clusters.py` declares `tier=3`. **I have not
changed the tier.** Moving it would move the cluster ahead of the tier gate, and
that is a dispatch decision, not research. It goes to amos-assistant as a finding.

## 5. LEFTOVERS

- The dispatcher's research-only wording names a ruling hold for a tier hold
  (section 0): logged through the fault door as `FAULT CL-681` (cluster F160-LIVE-DISPATCHER, owned by A10).
- The tier reading (section 4): raised to amos-assistant for the dispatch side.
  It is not a fault. The tier is a declared a-priori value, and the rule that
  reads otherwise is stated.

## 6. What the build owes (for the session that builds at its wave)

1. `learned_gate` checks CR-007's five conditions: component, parameter or
   label, old and new values (both non-empty and DIFFERENT), citable evidence,
   receipt, and the reproducing ledger row (`entry_id` resolvable in its store).
2. `_learned` offers `kind == "change"` receipts. Lesson receipts stay on the
   chain as evidence and stop being candidates.
3. `scripts/receipt_events.py` chains the fabric's `SHADOW_PROMOTION` rows as
   `change` receipts (old = `displaced_patch_id`, new = `patch_id`, reproduce =
   `entry_id`). The focus-set change is a second producer only if its old value
   is written on the receipt from the previous date's set, never inferred at
   read time.
4. The two pins (`tests/test_receipts_chain.py`
   `test_invariant_4_receipts_precede_consequences`, `tests/test_l_emitter.py`
   `test_cr007_gate_is_a_mechanism_not_a_comment`) change in the same act, as
   the ruling allows. Plant: a lesson observation offered to the gate must be
   refused. Twin: a promotion change row must pass.
5. A health question should read the gap this row hid: published learned rows
   whose change cannot be reproduced. It is optional, and if built it starts in
   shadow.

**Agreement:** the code (`_learned` offers lessons), the vault (CR-007 and
addendum 886) and the stores agree that the 39 published rows are observations.
**They DISAGREE on one premise:** the break test's B2 said three producers
change something, and the stores show one, plus one derivable. The stores govern.

*Dated addition, 2026-11-12, same day (amos-assistant, recording this note's
hand-off):* **re-tiering is engineering, not a ruling.** The next build step
re-tiers F110 from tier 3 to tier 2 in `tools/fold_clusters.py` on section 4's
basis: undetectable by the health estate, which station 3's a-priori rule
reads as tier 2. Re-check that basis first: confirm that still no `HC.`
question reads the `learned` key. Under the tier rule as amended in bc799c87
(a priority, not a block), F110 then builds at once from section 6. The
re-tier edits `CLUSTERS`, so claim it first. At this note's writing A3 held
it for F96, and amos-assistant was carrying CL-681's cluster line.
