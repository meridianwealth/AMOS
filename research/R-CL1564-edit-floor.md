# R-CL1564 — the merge-forward puts back a row the shared copy received and then edited

Session A15, worktree wt-A15, F119-S28-RELEASE-FLOW, 2026-12-23. Row CL-1564 (K05), logged through
the door (vault 9fb3d406, door lines f362764e) from A12's draft of the doubled CL-1560 row.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/commit_guard.py`, `closest_base`:
the base is the commit "whose non-blank line multiset is CLOSEST to the copy". Its design note,
`research/R-CL737-shared-ledger-copy-behind-head.md` §15: *"Peer edits add the same amount to every
candidate."* That is false for an edit of a line a walked commit ADDED: the edit costs 2 at that
commit (its line missing, the edit extra) and 1 before it (the edit extra only).

1. Our own data: A12's measurement (the row's evidence) fixes the window, 23:47:38Z to 23:50:34Z,
   and three landings inside it, none touching the CL-1560 line.
2. The failing thing's own docstring: `_sync_once` says the clean result "must still be exactly base
   + both insertions - both removals" (the union branch). That held; the base was wrong.
3. Provenance and scope: CL-737 D1's §15 claim was argued, not measured, for this shape; its gate
   (mc_cl737) replays copies BEHIND HEAD and peer appends, never an in-place edit of a fresh line.
4. Consumers: every reader of the shared vault copy and every later blob landing (A12's refused 5
   times: "the blob drops 1 line(s) that HEAD AND the working tree both carry").
5. The store of what happened: the vault history. **Answered here.** Replaying 99ab7b2's
   merge-forward (A13, parent 9f03eaa) through HEAD's `sync_worktree` on a copy equal to 9f03eaa
   with the CL-1560 cell edited gives `MERGED_UNION | base 79ef6bd70, the commit closest to the copy
   (distance 1, 22 walked)` and two CL-1560 rows in A12's order
   (`research/data/R-CL-dup-row/replay_99ab7b2.out`). R4 clause (b), "the writer is NOT identified",
   is closed: the route's own merge-forward wrote it, not A15's CL-1558 cell write and not a writer
   outside the route. The deletion twin restores a deleted row with state MERGED
   (`replay_99ab7b2_delete.out`).

The replay scripts, verbatim (kept here, not as `.py` files under research/data, which the
record-writer census reads as new record writers): they build the copy from `git show 9f03eaa`,
replace (or delete) the one `| **CL-1560** |` line, and call
`CG.sync_worktree(out, P, txt("9f03eaa"), txt("99ab7b2"), committed_raw=raw("99ab7b2"),
history=(V, "99ab7b2^"))` on a scratch directory, then count the CL-1560 rows.

## Check what exists (S3, S4)

`capability_inventory.py --check closest_base`: `commit_guard.py` and `scripts/mc_cl737.py` only.
CL-1027 (`_both_landed`) covers one IDENTICAL novel line both sides hold, in the clean branch; here
the two lines differ and the hunk goes through the insertion-only union. `record_unsynced` /
`record_lacking` (CL-238, CL-737 D4) record what a FAILED sync left out; nothing recorded what a
sync DELIVERED. No register row cites `closest_base` (grep of open-items.md, 2026-12-23).

## Differential

- **G1 (adopted): the base walk cannot tell "never received C" from "received C, then edited C's
  line".** Predicts: the doubling needs a recent landing that ADDED the edited line, small enough
  that walking past it lowers the distance; the edit comes first, the original second (ours, then
  theirs). Both seen in the replay.
- **G2: a read-modify-write race by a writer outside the route (A15's vcell script).** Predicts: a
  REVERT (one OPEN row, the FIXED edit lost), not two rows. The observed copy held both. Refuted.
- **G3: CL-1027's merge keeping a line twice.** Predicts: two byte-identical lines. The two rows
  differ. Refuted.

## Gap (R3)

**Missing:** the route keeps no record of which landings its merge-forward DELIVERED into the shared
copy, so the base walk must infer the copy's sync point from content alone, and content alone reads
a received-then-edited line as never received. **Today, in its absence:** the next landing writes
the committed original back beside the edit (MERGED_UNION, no refusal), and the duplicate is found
only when a later blob landing refuses and a session deletes it by hand.

## Classification

Not money, a venue order, the universe or compliance; no §51 or §46.3 amendment; no append-only
rewrite; no external send; no new number in a trading decision path (the one count added,
SYNCED_KEEP, is derived from BASE_WALK_K). CL-737 D1 was engineering, not a ruling: the only
ruling on CL-737 is P-737-H1 (the gate's scoring, ledger dated note 2026-11-18), which this does not
touch. No ruling needed.

## Pre-mortem

Assume it failed in a month. Why?
1. A copy reverted by a stale writer AND edited at the same point loses the reverted line (the hold
   stops the walk). Bounded: the copy then lacks a committed line, which the CL-238 revert guard
   refuses at the next working-tree commit; nothing is lost from HEAD.
2. The record is missing (first landing after deploy, a git dir the route cannot write): the walk
   runs as before, so the fault's case returns but nothing new breaks.
3. A peer's DELETION of a received row is still restored. Deliberate and pinned
   (`test_pinned_a_deleted_received_row_is_restored_as_before`): content cannot tell it from a
   stale writer's revert, and restoring loses nothing.
4. The landing is derived from `history=(repo, "<landing>^")`; a caller passing another form
   records nothing (the walk as before). Both shipped callers pass that form (tools/safe_commit.py
   514, adaptive_apex/governance/safe_commit.py 763).

## Research (graded)

| Grade | Source | Used for |
|---|---|---|
| A | Khanna, Kunal, Pierce, "A Formal Investigation of Diff3", FSTTCS 2007, https://www.cis.upenn.edu/~bcpierce/papers/diff3-short.pdf, full text (research leg, 2026-12-23) | decides: a state-based merge is defined over "an archive of the last state they had in common (perhaps saved away at the end of the last synchronization)"; the base is RECORDED, not guessed. Also: over an empty base, different insertions on both sides are a TRUE conflict, never kept both |
| A | Shapiro, Preguiça, Baquero, Zawirski, "Conflict-free Replicated Data Types", SSS 2011, LNCS 6976, full text | decides: a state that must know what it received carries "known and delivered updates" (Theorem 4's construction). **Argues the other way** on the operation-log remedy: it needs "reliable causally-ordered broadcast ... exactly once", so a pure operation log is not adopted |
| B | (vendor specification of its own free tool; nothing sold) git-merge-file documentation, https://git-scm.com/docs/git-merge-file, full text | shapes: keeping both sides is a property only of `--union`, a conflict resolution; the route's insertion-only union does the same thing, so it must only ever see a TRUE base |
| B | (same) git merge-strategies documentation, full text | shapes: git's bases come from a recorded commit graph; its one figure ("has been reported") is second-hand and not used |
| — | Mens, "A State-of-the-Art Survey on Software Merging", IEEE TSE 28(5) 2002 | **NOT USED**: full text not reachable (paywalled); nothing rests on it |

No source discusses guessing a base by line-multiset distance; that the guess cannot separate
"never received" from "received then edited" is our inference from the definitions, and our own
replay (D) is what shows it happens.

## Reconciliation

Code: D1 guesses the base from content on every sync. Vault: CL-737's note §15 says peer edits cost
every candidate equally; CL-1564 measures that they do not for a fresh line. Research: three-way
merge is defined with a RECORDED common state. **Why they disagree:** an assumption the measurement
has overturned (§15's), and an unbuilt intent (the route already records what a sync LEFT OUT,
`record_lacking`, but never what it DELIVERED). The reconciled design keeps D1 (it is still the
only repair for a copy the route never synced or a stale writer reverted, which no record shows) and
adds the recorded half: the walk may not pass a landing the route delivered when the copy holds a
line in place of one that landing added.

## Measured on our stores

- Derived from data, vault history (`research/data/R-CL-dup-row/replay_99ab7b2.out`,
  `replay_99ab7b2_delete.out`): the fault and its deletion twin, on the real commits.
- Derived from data, `research/data/R-CL1564/measure_edit_similarity.py` / `.out` (vault
  open-items.md, last 400 commits; ledger, last 400): content similarity does NOT separate an edit
  from an unrelated line. Register 1:1 edits: min ratio 0.669, median 0.932 (n 507); unrelated
  adjacent rows reach 0.877 (24 of 599 at or above 0.6). Ledger 1:1 edits go as low as 0.379 (10 of
  36 below 0.6). **A similarity threshold was therefore dropped** as the discriminator; the route's
  own record replaced it.
- Plants on HEAD f362764e: `research/data/R-CL1564/plants_on_head_f362764e.out` (the plant and the
  record pin RED; four twins GREEN, the CL-737 cases and the pinned residual).

## Simulation

The base-choice policy moves, so it is simulated. `scripts/mc_cl1564_edit_floor.py`, committed
alone before its first run (d61de90c), R24 literal in the script: OLD (D1, no hold) and NEW on the
same trials over S1 edit, S2 missed, S3 coincide, S4 stale revert, S5 delete, S6 edit plus a
neighbour edit. Results: see the dated addition below. CL-737's own gate, `scripts/mc_cl737.py
--shipped`, re-run on the build at its fixed seed 31117 and a fresh seed 1564, is the check that no
scenario the earlier research covered is lost (`research/data/R-CL1564/mc_cl737_shipped_*.txt`).

**Simulation leg (planted run):** tests/test_cl1564_edit_floor.py

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell: the plants are the measured shape; the gate
  draws fresh registers per seed, and a fresh seed is run.
- Uncounted trials: one discriminator tried and dropped (similarity, measured above); recorded here.
- Cost differences: one small JSON per path in the git dir; `_replaced_lines` aligns parent and copy
  only when the walk would pass a delivered landing with a lacking line (lazy), by the trimmed
  `safe_commit.align` the sync already runs once in `_encode_preserving`.
- A settled ruling it re-opens: none (P-737-H1 is the gate's scoring; untouched).
- An existing module it duplicates: none; it extends `commit_guard`'s CL-238 record with its
  delivered half, beside `record_unsynced`.

## What the mechanism does that the check does not require (R3)

The plant asks only that one edited row is not doubled. The mechanism records, for every landing on
every path the route merges forward (the ledger as well as the vault register), that the copy
received it, and stops the walk at any delivered landing whose line the copy replaced, whatever the
file. It also leaves the walk exactly as before wherever the route has no record, so CL-737's repairs
of raced, conflicted, crashed and stale-reverted copies are kept.

## Dated addition, 2026-12-23 ~03:30Z: the gate's results, a scoring correction, and triangulation

**Run 1 (v1, as pre-registered at d61de90c; harness-only fix 437f9d92 first, git through
`run_scratch` after ENV "Permission denied" killed the first runs, kept in
`research/data/R-CL1564/env_failed/`): RED** (`mc_cl1564_v1_seed1564.txt`,
`mc_cl1564_v1_seed20261223.txt`). The fault's arm is unambiguous: S1, OLD doubled the row on 40 of 40
trials, NEW on 0 of 40. v1 read RED on two clauses only, and both misscored the stated intent:
"NEW equals OLD on S2-S5" demanded identity where the intent is "no CL-737 case lost" (S4 differed
because NEW CONFLICTed LESS), and "a landed row Y is missing" was applied to the OLD arm as well,
which misses Y on 20 of 20 S6 trials. **The v1 RED stands on the record.**

**Correction (v2), committed with the v1 results before any re-run (a92ec028):** per-trial clauses,
both arms on the same trial (H1 S1/S6 never doubled, never lose the edit; H2 S2-S5 NEW holds X
wherever OLD does and misses Y only where OLD does or on a CONFLICT; H3 no silent MERGED without Y;
H4 the plant). R24's red, green and the arms are unchanged; no trial count moved. **This is a
self-resolved PROVISIONAL (R-CL1564-1), routed to amos-assistant**, as P-737-H1 was.

**Run 2 (v2): GREEN on both seeds** (`mc_cl1564_v2_seed1564.txt`, `mc_cl1564_v2_seed20261223.txt`).
Where the arms differ on S2-S5: four S4 trials, each OLD CONFLICT (copy left behind) and NEW MERGED
with X and Y held. NEW not MERGED on S1/S6: three trials (S1 seed 20261223 trials 9 and 13, S6 seed
1564 trial 18) are CONFLICT: the next landing inserted Y right beside the edited row, which git
refuses against the true base; the copy is left as it was and the route records what it lacks
(`record_lacking`), where OLD silently doubled the row on the two S1 trials.

**CL-737's own gate on the build** (`scripts/mc_cl737.py --shipped`, fixed seed 31117 and fresh seed
1564; TMP moved to the job's scratch after two ENV deaths): **VERDICT GREEN on both**
(`mc_cl737_shipped_31117.txt`, `mc_cl737_shipped_1564.txt`). No scenario the CL-737 research covered
is lost.

**Agreement:** the three legs agree. The code ran a guessed base; the research (Khanna et al., A)
defines a three-way merge over a RECORDED common state; our replay (D) shows the guess fails on an
in-place edit and our similarity measurement (D) shows content cannot replace the record. Where they
disagree is only the deletion: content cannot tell a peer's deletion from a stale writer's revert,
and the record cannot either (both follow a delivered landing), so the deletion is still restored, by
design and pinned. Residuals: that deletion; and a landing inserted beside an edited row now reads
CONFLICT (honest, recorded) instead of a silent doubling.

## Step 1 — R-CL1564-1 (the gate's v2 scoring): each option broken alone on our stores

*Added 2026-12-23 (session A15), because `tools/ask_readiness.py` read this note NOT READY (C1: the
results cite no pre-registration; no pre-registration heading). The question R-CL1564-1 puts:
may CL-1564's build (93547e82) stand on a gate whose decision clauses were corrected (v2, a92ec028)
after its pre-registered run (v1, d61de90c) read RED?*

- **O1 — the v1 RED governs: the build is not adopted (revert 93547e82).** Broken on our stores:
  v1's clause "NEW equals OLD on S2-S5" read RED only on S4, where NEW CONFLICTed on fewer trials
  than OLD (four S4 trials: OLD CONFLICT, NEW MERGED with X and Y held), and its "a landed row Y is
  missing" clause fails the OLD arm itself on 20 of 20 S6 trials
  (`research/data/R-CL1564/mc_cl1564_v1_seed1564.txt`, `..._v1_seed20261223.txt`). A clause the
  shipped code fails on its own unchanged scenarios does not discriminate the build. Reverting
  also restores a measured fault: OLD doubled the edited row on 40 of 40 S1 trials, and the live
  vault carried exactly that doubling (CL-1560, replay `research/data/R-CL-dup-row/`).
- **O2 — the v2 correction stands on its own re-run (the state today).** Broken on our stores: the
  v2 clauses were written after the v1 results were seen (hindsight in the clause choice), and the
  v2 run re-used v1's two seeds, 1564 and 20261223 (`mc_cl1564_v2_seed*.txt`): a reused holdout.
  Its GREEN is in-sample for the clauses it was written against.
- **O3 — pre-register the v2 clauses now, as written, and run them on seeds never run before.**
  Broken on our stores: the clause choice is still made after v1 was seen. What bounds that: v1's
  own pre-registered decision text states the intent the v2 clauses score, *"(no CL-737 case lost,
  the residual unchanged)"* (`scripts/mc_cl1564_edit_floor.py` R24, committed d61de90c before any
  run), and the arms, the scenarios, R24's red and green and the trial counts do not move. The
  fresh seeds remove the reused holdout; nothing removes the hindsight, which is why it is
  declared, not cured.

## Step 2 — R-CL1564-1: the sources, fetched and quoted from full text

*Added 2026-12-23 (session A15). Fetched by a research leg and each quote below re-found by this
session in the fetched PDF's extracted text (line numbers and hyphenation stripped). None of the
three speaks to a clause that fails the unchanged baseline arm, or to Monte Carlo seeds: reading
fresh seeds as "new data" is this note's mapping, not theirs.*

| Source | Read from (full text) | Grade |
|---|---|---|
| Lakens, D. (2024). When and How to Deviate From a Preregistration. *Collabra: Psychology* 10(1), 117094. doi:10.1525/collabra.117094 | https://osf.io/ha29k/download (the in-press manuscript; the journal page refused, 403) | A (peer-reviewed; conceptual, nothing to replicate) |
| Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *PNAS* 115(11), 2600-2606. doi:10.1073/pnas.1708274114 | https://errorstatistics.com/wp-content/uploads/2017/07/nosek-et-al-preregistration-revolution.pdf (pre-publication manuscript; PNAS refused, 403) | A (peer-reviewed; the authors run the OSF registry the paper promotes) |
| Rubin, M. (2025). Preregistration does not improve the transparent evaluation of severity in Popper's philosophy of science or when deviations are allowed. *Synthese* 206, 111. doi:10.1007/s11229-025-05191-4 | https://arxiv.org/pdf/2408.12347 | A (peer-reviewed; **argues the other way**) |
| Szollosi et al. (2020), Is preregistration worthwhile?, *Trends in Cognitive Sciences* 24(2) | not fetched | NOT USED |

**Lakens 2024**, "Mistake in the preregistration or study" — against O1: *"In such cases there
might be a substantial reduction in the severity of the test, especially when researchers have
already seen the data. Nevertheless, peers might still agree that the scientific claim should be
based on an analysis that deviates from the preregistration, and not on the preregistered analysis
plan."* Same section: *"After a single study there can remain considerable uncertainty about which
analysis is most valid, and future replication and extension studies should be performed to
examine this question."* Discussion, toward O3: *"If deviations increase the validity of an
inference at the expense of the severity of the test, then subsequent replication and extension
studies should corroborate predictions when the updated analysis plan is used on new data."*

**Nosek et al. 2018**, against O2 alone: *"There is certainly increased risk of bias with
deviations from analysis plans after observing the data, even when changes are reported
transparently."* and *"Formally speaking, analyses conducted on the data that are not part of the
preregistration inform postdiction."* Toward O3: *"Sealing a holdout dataset and preregistering the
outcomes of the discovery process before unsealing converts postdictions from the initial dataset
to predictions for the holdout dataset."*

**Rubin 2025** (the other way), against treating a post-data correction as restoring error
control: *"Lakens (2024) does not consider this forking paths problem in his approach to
sample-based deviations."* And on how O3 must be run: *"First, the researcher may prohibit any
further sample-based validity-enhancing deviations during E2's implementation."* — the corrected
specification is fixed before the new run and not changed again.

## Step 3 — R-CL1564-1: options refined, the recommendation and its reason

*Added 2026-12-23 (session A15).*

**Recommendation: O3.** Keep the build (93547e82) on the record PROVISIONALLY, keep the v1 RED and
the v2 in-sample GREEN on the record as they are, and settle the question by a fresh test: the v2
decision clauses, exactly as committed at a92ec028, pinned by blob before the run; seeds never run
by either version; nothing in the clauses, arms, scenarios or trial counts changed after this
pre-registration (Rubin's "prohibit any further ... deviations"). GREEN on the fresh seeds confirms
the correction on new data, which is what Lakens and Nosek each say only new data can do; RED sends
the build back (revert or redesign), with no further rescoring.

**Why not O1:** the v1 clauses failed the unchanged OLD arm (Step 1), so a RED from them says
nothing about the build, and reverting restores a doubling measured 40 of 40 and seen live
(Lakens: the claim "should be based on an analysis that deviates from the preregistration").
**Why not O2 alone:** its GREEN is postdiction on reused seeds (Nosek); it stands on the record but
does not decide.

**Refinement from the opposing source:** Rubin's point is that a post-data correction leaves the
error rate unknown. O3 does not claim to recover it for v1's seeds; it claims only that the frozen
v2 rule, run once on unseen seeds, either holds or does not. The hindsight in choosing the v2
clauses is declared, bounded by v1's own stated intent ("no CL-737 case lost"), and not cured.

## Pre-registration — R-CL1564-1, step 4: the v2 clauses on unseen seeds

*Committed 2026-12-23 (session A15) BEFORE its gate wrapper is written and before any run.*

- **Gate under test:** `scripts/mc_cl1564_edit_floor.py` at blob `73d2a63d889a39b5a9964d219004b078809eee1f` (as committed at a92ec028; not edited before the results).
- **The test's own gate:** `scripts/mc_cl1564_fresh_seeds.py`, committed ALONE after this pre-registration: it runs the gate under test once per seed below, unchanged, and writes `artifacts/mc_cl1564_fresh_seeds.json` with each seed's v1 and v2 verdict lines and exit code.
- **Seeds:** 271828 and 314159 (chosen a priori: never run by v1 or v2, which ran 1564 and 20261223 only; `research/data/R-CL1564/`). TRIALS 20 per scenario per seed, as the gate fixes.
- **Decision (frozen):** GREEN iff the gate's "VERDICT v2" line reads GREEN (exit 0) on BOTH seeds. Then O3 holds and R-CL1564-1 is presented READY with the build kept. RED on either seed: the build goes back (revert or redesign), and the clauses are NOT rescored. The v1 line is printed and recorded but decides nothing here.
- **Materiality:** one RED seed is enough to send it back; no tolerance is set, because the v2 clauses are per-trial absolutes (H1-H4).
- **Nothing else moves:** arms, scenarios, R24, trial counts and the v2 clauses are as at a92ec028.

## Results — R-CL1564-1, step 4 (against pre-registration f1e07d18)

*Run 2026-12-23 (session A15), by `scripts/mc_cl1564_fresh_seeds.py` (ff7ffa78) on the gate under
test at the pinned blob 73d2a63d (the wrapper checked it). Record `artifacts/mc_cl1564_fresh_seeds.json`,
output `research/data/R-CL1564/mc_cl1564_fresh_seeds.txt`.*

- Seed 271828: exit 0. VERDICT v2 **GREEN** ("every clause holds"); VERDICT v1 RED, on the same two
  misscored clauses as before (S4 identity; Y missing).
- Seed 314159: exit 0. VERDICT v2 **GREEN**; VERDICT v1 RED, the same two clauses.

**Decision, as pre-registered at f1e07d18: GREEN.** The v2 clauses, frozen, hold on two seeds
neither version had run. O3 holds: the build (93547e82) is kept, and R-CL1564-1 goes to Hussain
READY with recommendation O3. That v1 reads RED again on the fresh seeds, on the same clauses only,
is consistent with Step 1's reading that those clauses misscore the unchanged arm, not the build.
