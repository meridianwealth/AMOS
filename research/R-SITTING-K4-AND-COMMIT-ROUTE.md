# R-SITTING-K4-AND-COMMIT-ROUTE — the sitting reads the ratified K, and every session is brought onto the safe commit route

*2026-10-09. Two engineering acts Hussain ruled in the "four answers given together" note under ledger addendum 665,
plus the rulebook correction his ruling (2) of the "two register conventions" note under the same addendum requires.
Session `sitting-k4`.*

**His words, verbatim (addendum 665):** *"2. yes. 3. whichever approach is cleanest,safest and smoothest, is ratified so
if you wanna triangulate again on this please do but im trusting you with this one."* And, on who marks a row finished:
*"2 is ratified"*.

---

## Part 1 — the sitting's batch is the ratified K

### Route (R4)

The claim: the live sitting runs at a capacity nobody ratified. FILE `adaptive_apex/alerts/rulings.py`, QUOTE
`BATCH_START, BATCH_MIN, BATCH_MAX = 5, 3, 10`; FILE `config/delegation_interval.yaml`, QUOTE `capacity_K: 4`
(*"grade D, MEASURED"*). Step 1 (our own data): `data/alerts/sitting.json` on 2026-10-09 read `"batch": 5`, five items,
`pos` 0, opened 2026-10-05 02:12 and never answered; no `data/alerts/sitting_batch.json` existed, so the 5 was
`BATCH_START` itself, never a ratchet step. Step 4 (who consumes it): `adaptive_apex/alerts/telegram.py`
(`_brief_reply`, `_sitting_command`) and `scripts/loop_alerts.py` (`cycle`, the abandonment close). Step 6 (the ledger):
addendum 602 ratified K = 4 and said nothing read the file; addendum 665 ruling 2 applies it. R4 clause (a): two owners
in contradiction, and the ratified one governs.

### Differential

(i) The ratchet is right and only its START is wrong (start at 4, keep +1 to 10). Refuted by the ruling's own words,
"the ratchet to 10 is removed", and by X24's basis: past the knee each slot "begins costing reviews that did not really
happen". (ii) K is a CAP and the down-ratchet (floor 3) may stay beneath it. Not taken: "the batch is K" is the brief,
and a batch that drifts below K leaves the measured capacity unused (X24's queue clears in ~a fortnight only at K);
recorded as a reading for Hussain, not a ruling. (iii) Copy 4 into the module. Refused: a second constant is the R-002
shape.

### Gap (R3)

Missing: any reader of `sitting.capacity_K`. Today, without it: the sitting presents 5 items, ratchets to 10 on clean
sittings, and the ratified file is read by nothing (only `tests/test_runtime_reach.py` names it).

### Classification

HALT class 7 ("any number a decision path newly reads") — and it is ratified: Hussain ruled it (addendum 665, ruling 2).
Not a halt for this session.

### Pre-mortem

*Assume it failed in a month: why?* (1) The YAML is edited into a draft shape (`AWAITING_RATIFICATION`) and the sitting
silently runs at a default — prevented: there is no default, `capacity_k` REFUSES and the bot says so. (2) The 5-item
sitting opened on 2026-10-05 keeps running at 5 — prevented: `conform_sitting` cuts it to K at its next brief through the
module's own save. (3) The YAML module is missing on the daemon's interpreter — PyYAML 6.0.3 is installed on `py -3.14`,
measured.

### Built

`adaptive_apex/alerts/rulings.py`: `capacity_k` (the one reader; refuses a missing or unparseable file, an absent key,
a bool, a float, zero and the draft string), `batch_size` (now K), `next_batch` (K, or why none, never raises),
`conform_sitting`; removed `BATCH_START`, `BATCH_MIN`, `BATCH_MAX`, `BATCH_REL`, `set_batch`, `ratchet_batch`.
`telegram.py` refuses a sitting with the reason; `scripts/loop_alerts.py` reports `next_batch`.
`scripts/mc_rulings_queue.py` keeps the RETIRED ratchet's three numbers as its own constants so addendum 569's
measurement still reproduces, and reports K beside it. **The missing-file decision: REFUSE, not fail-safe** — a fail-safe
needs a number of the module's own, which is the second constant the brief forbids; the cost of refusing is a delayed
sitting announced to the owner in words, and the file is git-tracked.

**What it does that the check does not require:** it cuts the live open sitting, and it refuses a draft-shaped value.

### Measured (grade D, our own stores)

`scripts/mc_rulings_queue.py`, 300 worlds, seed 20261005, the 108-item queue shape measured 2026-10-05 (no arrivals):

| batch rule | decisions/sitting | reversals/100 | sittings to clear |
|---|---|---|---|
| retired ratchet (5, 3..10) | 6.25 | 7.87 | 17.65 |
| **K = 4 (live)** | 3.77 | **5.77** | 28.70 |
| fixed 3 | 2.70 | 5.08 | 40.06 |
| fixed 10 | 9.54 | 9.81 | 11.34 |

That model has no arrival process, so "sittings to clear" is a one-off backlog, not X24's steady state; X24's own gate
(`scripts/mc_sitting_capacity.py`, 400 worlds per K at lambda 1.36 per active day) is the measurement the ruling rests on,
and it put the zero-leak knee at K = 4. The two agree on direction: K trades clearing speed for fewer
fatigue-reversals.

---

## Part 2 — bringing every session onto the route (ruling 3)

### Route (R4)

The claim: sessions commit by routes that can silently revert a peer. FILE `MILESTONE_LEDGER.md` addendum 673, QUOTE
*"the claim lock governs sessions that use it — a plain `git commit` bypasses it"*. Step 1 (our own data), the branch's
reflog, measured 2026-10-09 (`scripts/mc_commit_route.py --live`):

| day | through `safe_commit` | plain `git commit` | `update-ref`, no message | other |
|---|---|---|---|---|
| 2026-10-09 | 11 | 3 | 7 | 2 |
| 2026-10-08 | 0 | 28 | 5 | 0 |
| 2026-10-07 | 0 | 33 | 2 | 0 |

Step 5 (the store of what happened): on 2026-10-09 the plain commit 8482b47 reverted d9a2c82 (restored by 1cbeee9), and
3ac1d95 reverted 1cbeee9's files (restored by 9c5c357) — both found by reading, none by a check. Step 4 (consumers):
`tools/stage_ledger.py` "never commits" — it stages the ledger WHOLE into the shared index and the session runs a plain
`git commit` (b457bcc, 2026-10-08) or a hand-built private-index `update-ref` (02e4fb8, 2026-10-09). **So today's ledger
route is itself a non-route commit, and must keep working under whatever is adopted.**

A side finding of step 5, reported and not touched: F53's wiring for `HC.milestone.stage_exit` — its lines in
`scripts/run_health_checker.py`, `adaptive_apex/health/detector_changes.py` and `amos_health_checker_v10.yaml` — has been
in the working tree since 2026-10-08 and in no commit when this session looked (`git log -S` returned nothing), and was
committed by a peer's 16f196c ("Tracked edits of finished acts, committed") while this session worked. A third shape of
the same gap: finished work that no route had landed, found by reading.

### Differential — three options

| | (a) DOCS only | (b) SEEN: trailer + nightly reader | (c) HOOK refusing plain commits |
|---|---|---|---|
| what it is | kickoff text, FIX_DRILL, `--protocol`, CLAUDE.md | (a) + `Commit-Route: safe_commit` stamped by the route; `HC.governance.commit_route` names commits without it | (a) + a `pre-commit` hook refusing commits without an env marker the route sets |
| bypasses BLOCKED | 0 | 0 | plain commits only |
| bypasses SEEN | 0 | every one | 0 |
| bypasses UNNOTICED | all | 0 | every `commit-tree` + `update-ref` commit (hooks never run) |
| legitimate routes BROKEN | 0 | 0 | today's ledger route, and every peer mid-work |
| reversible | yes | yes (shadow, a label) | needs a file in `.git/hooks`, unversioned, unreviewable |

### Simulation — `scripts/mc_commit_route.py`

Real git, real tools, throwaway repositories; a world is six commits by routes drawn (seeded) from the four the reflog
shows in use — the route, a plain commit, a hand-built `commit-tree` + `update-ref`, and the ledger stager's route — after
one routed adoption commit. Fixed seeds 20261009 and 11, 8 worlds each (96 drawn commits per option); fresh seed 7, 8
worlds. Artifact `artifacts/mc_commit_route.json` (fixed seeds):

| option | non-route commits | BLOCKED | SEEN | UNNOTICED | legitimate commits | legitimate BROKEN |
|---|---|---|---|---|---|---|
| (a) docs | 71 | 0 | 0 | **71** | 59 | 0 |
| (b) trailer + reader | 71 | 0 | **71** | 0 | 59 | 0 |
| (c) hook | 71 | 53 | 0 | **18** (every hand-built update-ref) | 59 | **34** (every ledger-stager commit) |

Fresh seed 7: (a) 30 of 30 unnoticed; (b) 30 of 30 seen, 0 of 28 broken; (c) 22 blocked, 8 unnoticed, 10 of 28 broken —
the same shape. ("Legitimate" counts the ledger stager's route, which is legitimate today; under (b) it is SEEN, which is
why the ledger was given a place on the route rather than an exemption from the reader.) Five plants, each with a GREEN twin on the
same path: `plain_seen`, `handref_seen`, `handref_hook` (the hook's hole), `ledger_broken` (the hook breaks the ledger
route), `ledger_drop` (the route's ledger proof refuses a lost HEAD line). Two runs on the fixed seeds byte-identical.

### Graded sources

| Grade | Source | What it says, and how it is used |
|---|---|---|
| A | IEEE Std 1003.1 (POSIX), `fcntl` record locking — a normative standard | POSIX record locks are ADVISORY: they bind only processes that ask for them. The claims ledger has the same shape (`fold_claims` says so of itself), so the honest design target is to make the non-asking commit visible, not to pretend the lock is mandatory. Paraphrased, not quoted |
| A | Bird, Rigby, Barr, Hamilton, German & Devanbu 2009, "The promises and perils of mining git", MSR 2009 (peer-reviewed) | git history is mutable and its metadata is whatever the committer wrote; a commit-message field is evidence of a claim, not proof. Shapes the reading: SAFE means "claims the route". Paraphrased, not quoted |
| B | The git project's own documentation, `githooks(5)` and `git-update-ref(1)` (vendor-documented; interest: none commercial, it describes its own tool) | hooks live in the local `.git/hooks`, are not carried by a clone, and `git commit --no-verify` skips `pre-commit`; `update-ref` documents no hook. MEASURED here rather than trusted: the `handref_hook` plant lands under the hook |
| B | Shingo 1986, *Zero Quality Control: Source Inspection and the Poka-yoke System* (practitioner book; interest: the author's consultancy) | **ARGUES THE OTHER WAY**: prevent the defect at the source with a device rather than inspect for it afterwards — the case for (c). Taken seriously and answered by measurement: here the device prevents only one of two bypass routes and breaks a legitimate one, so it is not a poka-yoke in Shingo's sense (a device that makes the error impossible) |

### Reconciliation

Code (what runs): `safe_commit` runs any hook itself via `git hook run`, so a hook would also need the route to set an
env marker — the marker is trivially typed by anyone, so (c) is a label too, but one that breaks people. Vault (what was
ruled): addendum 665 asks for "cleanest, safest and smoothest" — safety here is first "never silently revert a peer",
which a hook does not deliver (update-ref bypasses it) and the route does. Research: POSIX's advisory-lock precedent and
Bird et al. agree a cooperative label cannot be proof; Shingo argues for prevention, and the measurement shows this
device does not prevent.

### Classification

Not a HALT class: no money, venue, universe, amendment, append-only rewrite, external send or new decision-path number.
The trailer is new commit metadata; the nightly question is born in SHADOW (H68), so it alarms nothing until it earns it.

### Pre-mortem

*Assume (b) failed in a month: why?* (1) Sessions keep committing plainly and the shadow receipt is read by no one —
answered by putting the route in every kickoff block, FIX_DRILL step 20, `--protocol` and CLAUDE.md, the four places a
session reads before it writes; and the receipt names commits, so a sitting can act on it. (2) The ledger route stays
plain because the stager never commits — answered: `tools/safe_commit.py` now runs the stager's own proof
(`ledger_stage.prove_stageable` and `evidence_not_in_commit`) on the EXACT ledger bytes it commits, with HEAD's tree as
the file set — which also sidesteps CL-173's shared-index defect on this route. (3) A peer's tool writes the trailer
without using the route — the check cannot see that; stated as its limit. (4) The adoption point is my own first routed
commit, so everything before it is PRE_ADOPTION and never graded — deliberate: no commit is graded against a rule that
did not yet exist.

### Built (choice: (a) + (b); (c) rejected)

* `adaptive_apex/governance/safe_commit.py` — `ROUTE_TRAILER`, `with_route_trailer` (start of the trailer block, so a
  closing `Co-Authored-By:` stays last; idempotent); `land` stamps it.
* `tools/safe_commit.py` — `ledger_reasons`: the ledger on the route, with `--mine`, `--note-under`,
  `--allow-incomplete`, `--allow-unstaged-evidence` (the stager's flags, same meanings).
* `adaptive_apex/health/commit_route.py` — `read_commits`, `classify`, `receipt_from`, `commit_route_receipt`;
  `HC.governance.commit_route`, wired at step 6x of `scripts/run_health_checker.py`, registered in
  `adaptive_apex/health/detector_changes.py` (refused on the prospective check, so SHADOW), named in
  `amos_health_checker_v10.yaml`.
* Docs: `tools/gen_build_orders.py` (every kickoff block), `FIX_DRILL.md` step 20, `tools/fold_clusters.py --protocol`,
  CLAUDE.md (one dated pointer row).

**What it does that the check does not require:** the ledger proof on the route (so the last non-route commit kind has a
route), and a reader that sees hand-built `update-ref` commits, which a hook never could.

**Agreement:** the three legs agree that (c) is the wrong means — the graded sources say a cooperative mechanism binds
only cooperators, the simulation shows the hook blocking only plain commits while missing every hand-built `update-ref`
commit and breaking the ledger route, and the measurement shows the hand-built route is in daily use (7 of 23 updates on
2026-10-09). They agree (b) sees every bypass and breaks nothing. They DISAGREE on one point and it is stated: Shingo's
prevention-first stance would accept a partial block as better than none; the estate's own evidence (the two reverts on
2026-10-09, one through a plain commit and one through an early, since-fixed version of the route) says the damage comes
from content, which the route's refuse-not-revert proof addresses and a hook does not.

---

## Part 3 — who marks a row finished (ruling 2), and what is scoped, not done

Corrected by dated strike, old text kept: `FIX_DRILL.md` roles paragraph and steps 20 and 22; the vault register banner
(`05-build/open-items.md`, the "You never close a row" lines); CLAUDE.md's 2026-10-05 drill pointer sentence.

**Scoped, NOT done — folding the checker's fix items into the one register.** Ruling 2's note says *"the checker's 87
fix items fold into the one register"*. What that act needs, measured from the code and not done here:
(1) a disposition map from each fix-loop row id to a register `Seq` row, in the shape of `CPB_DISPOSITION` /
`CL_DISPOSITION` in `adaptive_apex/governance/id_registry.py`, with `tests/test_one_register.py` holding both directions;
(2) the register rows written by an apply script that proves every other line byte-identical (HC-39d: no tool edits the
register); (3) `scripts/fix_loop.py` given the builder's "finished" verb with its evidence, and
`adaptive_apex/health/fix_loop.py` changed from closing on three GREEN days to verifying and REOPENING; (4) the rulings
sitting's queue and `tools/register.py` taught the folded rows. It touches the fix loop's ledger, the nightly, the
register and the id registry — four shared surfaces — so it is its own act with its own addendum, and the 87 figure
should be re-measured from the fix loop's own store at its start, not taken from this note.

---

*Dated note, 2026-10-09, same session — the first live reading, after commit 5ddcc9b.* `HC.governance.commit_route`
on the live branch read (shadow-capped in the nightly; raw outcome AMBER): **adoption at cc0a522**, a PEER's commit made
through the route at 16:57 — before this act's commit landed — because every session runs `tools/safe_commit.py` from
the one shared working tree, so the trailer code was live for everyone the moment it was saved. **The first BYPASS is
814f5df (17:01), the addendum-673 ledger commit "staged whole through the F48 stager" by a plain `git commit`** — exactly
the shape the break test predicted for today's ledger route, and the reason the ledger now has a place on the route.
It was made after the design and did not shape it; the question stays in shadow all the same (H68's adoption is the
detector gate's, not this session's), and this reading is recorded for whoever moves it.
