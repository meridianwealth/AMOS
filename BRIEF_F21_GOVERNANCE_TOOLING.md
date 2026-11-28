# BRIEF — `F21-GOVERNANCE-TOOLING`. Station 1 is DONE. Start at station 5.

*Written 2026-10-06 by the L09 session. Six fault rows: CL-12, CL-93, CL-94,
CL-101, CL-103, CL-111. Tier 1, marked `alone`.*

**Run this cluster BEFORE starting sessions wide.** Every row here repairs a
CHECK that other sessions land their work through, and the orchestration
simulation measured deferring it as roughly **tripling escaped false dones**
(0.75 → 2.52 per run). Starting ten windows against a known-broken done-grader
is how you get work that reports finished and is not.

```
py -3.14 tools/fold_clusters.py --cluster F21      # the cluster
py -3.14 tools/fold_clusters.py --protocol         # the shared-write rules
py -3.14 tools/fold_clusters.py --conflicts        # it is ALONE: it conflicts with everything
```

**R3 GOVERNS THIS WHOLE CLUSTER AND IT IS THE FIRST THING TO INTERNALISE.**
Every row repairs a check, so **none of it may ride along with a build.** Not a
screen, not a gate, not a register row's content. If you find yourself fixing a
fault *with* the tooling in one act, stop — that is the clause this cluster
exists to respect.

---

## STATION 1 — measured 2026-10-06. Two rows' figures are wrong, one badly.

### CL-111 is NOT LATENT. It is FIRING RIGHT NOW, on two rows, and they are the fold programme's own.

The L09 handover says CL-111 is *"logged, not fixed, and currently LATENT …
green today ONLY because the X24 session reworded its own row"*. **That is
wrong.** Measured over all 188 live register rows:

| measurement | value |
|---|---|
| rows whose `Status` contains the token `BUILT` | **135** |
| of those, rows that DECLARE open/blocked/not-done | **2 — both grade FALSE DONE today** |
| of those, rows carrying `BUILT` with no date (the `fx` half) | **0** — that session fixed its own row |

The two:

```
CR-PILOT-TRADE-UNIT  (L01)  "OPEN — mechanism BUILT 2026-10-05 (addendum 580) …"
CR-PIT-REPLAY        (L02)  "OPEN — mechanism BUILT 2026-10-05 (addendum 581) …"
```

**Both are this programme's own first two folds, and both have named open
work** — L01's addendum says in terms that *"the live loop's three-line wiring
is the row's open work"*. `done_index.py:284` asks `if BUILT not in status:`
against `BUILT = "BUILT"` (line 120), a bare substring test, so a row that
says OPEN in its first word is graded DONE because the word BUILT appears
later in its own prose. **The fold programme's earliest two clusters currently
report finished while their wiring is not.**

### Why the test that should catch this cannot, and this is the design input

`tests/test_done_index.py::test_no_row_in_the_register_is_a_false_done` passes,
and it is not broken. It calls `false_dones(verdicts)`, whose definition is
*"a BUILT claim with no commit touching the file it names"*. L01 and L02 DO
name files with real commits, so they pass.

**The test checks the BACKING of a BUILT claim. CL-111 is a defect in the
READING that produced the claim.** Those are different questions, and no amount
of strengthening the backing check will reach the reading. So the build is a
NEW check on the reading, not a repair of the existing one — and that
distinction is the cluster's main piece of design.

**State what the mechanism does that the check does not require** (R3): it must
decide whether a row CLAIMS done, from a declared field rather than from prose.
Nothing currently asks that question at all.

### The other four rows, measured

| row | measured state |
|---|---|
| **CL-103** | **CONFIRMED and worse than a smell.** `tools/fold_pending/stage_slice.py` is **14 lines** and stages the ledger as `HEAD + my own slice`, dropping every other session's uncommitted addenda — and the README documents that as intended. The `fx` session reports it already cost **eleven addenda** stranded on disk for three days, including its own 561, recovered in `05a29b9`. **The remedy that session arrived at, and the behaviour to keep: prove the working-tree ledger is a line-for-line SUPERSET of HEAD (0 HEAD lines missing), then stage the WHOLE file.** It ran that proof before every commit today and it read clean — which is the point of it |
| **CL-101** | The row says the done index verifies a BUILT claim against a commit whose content no longer exists in HEAD. **A grep of `done_index.py` for `locator_commit`, `rev-parse`, `cat-file` found NOTHING**, so either the verification lives elsewhere or the row names a mechanism that is not there. **Re-verify this one first** — it is the row most likely to be mis-stated |
| **CL-12** | `ruling_register.py` holds **101 registered rulings** and exports `RULINGS`, `RULING_ID`, `Ruling`, `RulingStatus`, `binding_rulings`. The row says three in-force rulings are missing. **Name the three before designing** — the row does not, and station 1's standing finding is that a row's own figure moves |
| **CL-93** | Provisional self-resolutions age with nothing reporting it. Note `adaptive_apex/health/governance_interval.py` ALREADY EXISTS for this (CLAUDE.md's own pointer, addendum 593) and its receipt runs in SHADOW. So this is plausibly a WIRING row, not a build row — **run `tools/capability_inventory.py --check` before writing anything** |
| **CL-94** | No independent validator: the only reader of the agent's work who is not the agent is the owner. **This is a GOVERNANCE question, not an engineering one.** Today produced direct evidence for it in both directions — the `fx` session caught this session's false attribution in addendum 609, and this session caught that session's stale 137-character reading. Two independent sessions caught each other. That is data for the row, and the row's disposition is Hussain's |

---

## What today already proved, so you do not re-derive it

* **Concurrency IMPROVES correctness here, measured.** The orchestration
  simulation has serial at **0.85** escaped false dones — *worse* than every
  parallel policy — because no peer reads the work. Peer review is the
  mechanism, and it fired twice today in opposite directions. CL-94's answer
  is probably not "build a validator" but "keep two sessions on adjacent
  work", and that is worth putting to Hussain rather than deciding.
* **The ratchet is now a grow-only SET** (`FOLDED_CL_IDS`, commit `67b1e05`),
  so folds no longer contend on a count. The file carries the measured merge
  table and a caveat on the cluster-keyed refinement — **take the caveat with
  the refinement if you take it**: grouping moves the conflict from always to
  sometimes and never reintroduces a silent loss.
* **The property worth preserving everywhere in this cluster**, in the `fx`
  session's words: *a merge is correct at the value layer, and the text layer
  either reproduces that correctness or refuses; what it can never do is
  produce a different, plausible value.* **A clean merge that is wrong is
  strictly worse than a conflict, because a conflict has a human in the loop
  by construction.** Every tool this cluster touches should be judged against
  that, not against "does it conflict".

## Traps specific to this cluster

* **`tools/fold_pending/` is NOT a patch queue despite its name.** It is NINE
  near-duplicate per-cluster apply scripts (`L02..L08_apply_fold.py`,
  `CL111/CL112_log_fault.py`), each re-implementing the same mtime check,
  byte-identical proof and git preflight. Real duplication — CL-76's "23
  implementations of 11 concepts" shape in the fold's own tooling. **Consolidating
  them is tempting and is a BUILD, so R3 forbids it in this act.** Log it.
* **You will be editing the files every other session lands through.** Expect
  to coordinate before writing, and expect to be the reason someone else's
  suite goes red if you do not.
* **`tests/test_one_register.py` has two owners' history in it now** — this
  session's L09 note and the `fx` session's CL-114 raise, both preserved.
  Do not tidy either.

## The five questions station 1 has earned, and the sixth

1. Does the row RECOMMEND a remedy? Break-test it first.
2. Does the row make an ABSENCE claim? Two have been false.
3. Does it cite a STORE and a FIELD that exist?
4. Does the row PARSE? (`CL-15`, `CL-76`, `CL-77` do not.)
5. Does the row's own REMEDY survive its own measurement?
6. **NEW, and this brief paid for it: is the check that should catch the fault
   even ASKING THE SAME QUESTION?** `test_no_row_in_the_register_is_a_false_done`
   is green, correct, and structurally incapable of catching CL-111. A green
   check is not evidence about a fault it does not ask about.

---

*The record is `MILESTONE_LEDGER.md` addendum 610 and the research note
`research/R-ORCH-monotonic-ratchet.md`. The cluster map is
`tools/fold_clusters.py`. Measured figures in this brief: re-run them, because
every figure in the log has moved in ten of ten clusters.*
