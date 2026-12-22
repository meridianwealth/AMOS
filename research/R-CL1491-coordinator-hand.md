# R-CL1491: the dispatcher hands the coordinator a build at a close-only submit

F160-LIVE-DISPATCHER / CL-1491, session A5, worktree wt-A5, 2026-12-22. Claim at ed64a79e, tree synced to
bc85ae8f. Every figure below is "measured on this tree" (the store named) or names its source; no new number
enters a decision path.

## Route

The defect claim, with its file and quote. Vault `05-build/open-items.md` row CL-1491 (logged by A6 from
amos-assistant's report): *"The dispatcher hands the coordinator a build whenever it submits a close-only hand.
`hand_on_submit` refuses only a submitter who is not the owner"*. The code, `adaptive_apex/governance/dispatcher.py`
`hand_on_submit` at bc85ae8f: *"if owner != session:"* is its only refusal before the reading; `BATCH_WRITER =
"amos-assistant"` is defined in the same module and not consulted there or in `dispatch`.

R4's steps, in order:
1. **Our own data.** The live board (`data/governance/assignments/assignments.jsonl`, read 2026-12-22): six
   close-only hands to amos-assistant on 2026-12-21/22 (F175, F76, F43, F14 twice, F204, built by A4, A4, A8,
   A10, A6). At three of its submits the dispatcher handed it a build: F22-HARNESS-HYGIENE at F76's submit
   (F76-20261221T175420Z-569), F128-UNPRICED-T2-REGISTRATIONS at F204's (-578), F28-LIVE-PATH-RESIDUE at F14's
   (-583, 2026-12-22, after the row was logged); at F175's submit (-568) it ADDED and bound a worktree
   `wt-amos-assistant` for the coordinator. The defect is real and still firing.
2. **The failing thing's own docstring.** `hand_on_submit`: *"the hand at the moment the OWNER's close is
   ACCEPTED"*, and it hands *"only when the reading ... says the session is FREE"*. It equates owning the close
   with having built the cluster. `assignments.hand`'s docstring says a close-only hand's *"only job is to close
   a build another session finished"* and carries `built_by`. The two owners disagree on what the owner of a
   close-only hand is: by clause (a) that is the finding.
3. **Provenance and scope.** CL-667 (dispatch on submit, `research/R-CL667-dispatch-on-submit.md`) was written
   for builders closing their own builds; close-only hands (addendum 7) predate it and were out of its scope.
   The three close-only hands to builder sessions on the board are 2026-10-19 and 2026-11-09, before
   dispatch-on-submit; every close-only hand since is the coordinator's.
4. **Who consumes the value.** `tools/close_queue.py` `submit_hand` passes only `owner`; `cmd_submit` holds the
   current hand (`cur`, an `Assignment` with `close_only` and `built_by`) and drops both.
5. **The store that records what happened.** Step 1's board rows.
6. **The ledger.** R-F119-1, RATIFIED (addendum 960): the assistant session works the governance record only
   (`MILESTONE_LEDGER.md`, `research/`, `FIX_DRILL.md`, `CLAUDE.md`), any other commit refused. A build handed
   to it cannot land. Hussain 2026-11-06 (session memory, his words): *"building work need to be picked up on by
   the building sessions."*
Answered at step 6; no external research is needed for the defect itself.

## Differential

- **G1. The close-only flag never reaches the hand.** Separating evidence: `cmd_submit` reads `cur` and passes
  `owner=cur.session` only; the five assistant submits above were all of close-only hands.
- **G2. The dispatcher has no notion of a session that builds nothing.** Separating evidence: the session
  binding cannot carry it. The board reads amos-assistant as `engineering` (its own `bound` row of 2026-11-03,
  and the dispatcher's tree at F175's submit), so a role check would pass it; the R-F119-1 `assistant` bind was
  never written. A hand the coordinator holds that is NOT close-only (F357, *"named at the door with
  CL-1502"*, 2026-12-22) would still be followed by a build at its submit under G1's fix alone, and
  `tools/dispatch.py hand --session amos-assistant` would hand it one.
- **G3. Freedom is mis-read.** Rejected: `freedom` is right that the coordinator holds no unsubmitted work; the
  fault is that it is asked at all.

G1 and G2 are both real and independent; the build closes both.

## Gap

Missing: (1) the submitted hand's close-only flag at the dispatch-on-submit, and (2) any refusal by the
dispatcher of the coordinator. Today a close-only submit reads as the builder's own, and the coordinator is
handed the batch's next cluster and given a worktree, which then waits on a manual release while a free builder
loses the pick.

What the mechanism does that the check does not require: `not_a_builder` sits in `dispatch` itself, the one act,
before any reading, tree or hand, so the verb (`tools/dispatch.py hand`) refuses the coordinator too, not only the
submit path; it reads the session NAME, not the board binding the dispatcher itself has overwritten. And a
close-only submit by a BUILDER is also handed nothing, with the builder named, since the build it closes was not
its own.

## Classification

Not money, not a venue order, not the universe or compliance, not a §51 or §46.3 amendment, not an append-only
rewrite, not an external send. No new number in a decision path. The register row is `eng`, ruling `no`; the
claim's ruling check passed. The coordinator rule rests on R-F119-1, RATIFIED; nothing self-resolved.

## Pre-mortem

Assume this fix failed in a month. Why?
1. **The coordinator is renamed.** `BATCH_WRITER` is the one name both the batch writer and this refusal read,
   so a rename moves both. Stated limit: a second coordinator session under another name is not covered.
2. **A builder taking a close-only hand is left idle.** It is handed nothing at that submit and is told to run
   `tools/dispatch.py hand`, which builders already do after every clear (self-dispatch rule, 2026-12-11). On
   the board, no builder has taken a close-only hand since dispatch-on-submit existed.
3. **The coordinator's existing `wt-amos-assistant` binding stays.** This build stops new hands; it does not
   remove the tree (a worktree is removed only through `tools/worktree.py`, the coordinator's act). Reported in
   the hand-off.

## Research

The question: should an automatic work allocator assign work to a participant by what it currently holds, or by
its declared role?

| Grade | Source | What it says | Scope |
|---|---|---|---|
| A | Ferraiolo and Kuhn, "Role-Based Access Controls", 15th National Computer Security Conference, Baltimore, 1992, pp. 554-563 (NIST reprint, csrc.nist.gov; read in full this session, 11 pages, 149,115 bytes, sha256 708995374af7b1a4601da5efe2fed3f7e57810c5c4cebf2c6f8ed4da24faf4f4; text extracted to research/cl1491/ferraiolo_kuhn_1992.txt). Replicated as the basis of the NIST RBAC model and its later standard | p.3: *"A role based access control (RBAC) policy bases access control decisions on the functions a user is allowed to perform within an organization."* p.6, rule 3: *"Transaction authorization: A subject can execute a transaction only if the transaction is authorized for the subject's active role"*; and *"because the conditional is ``only if'', this rule allows the possibility that additional restrictions may be placed on transaction execution."* | whether a session is handed a build is decided by its function (the coordinator's, under R-F119-1), not by what it happens to hold (the owner of a close) |
| A | **DISSENT, same paper**, p.9 (separation of duty): *"A static policy could require that no individual who can serve as payment initiator could also serve as payment authorizer ... Such a policy may be too rigid for commercial use"*; *"for the dynamic case, the system must use both role and user ID in checking access to transactions."* | argues against a blanket role rule where a per-instance check (who did what) is the real requirement | read against C1: a builder's close-only submit is refused per instance (the build was `built_by`, not the submitter), not by role; a builder is not barred from builds, only not handed one at another's close. Under C2 the coordinator rule is the static one, and R-F119-1 ruled it |
| E | re-hand count to the coordinator after the build | worth watching, not pre-registering: the plants pin the mechanism | not run |

Decide on A: the coordinator's function excludes builds (rule 3 with R-F119-1 as its TA), and a close-only submit is a per-instance check on who built, as the dissent's dynamic case requires (role AND identity: `not_a_builder` reads the role's one holder by name; `close_only`/`built_by` read the instance). The dissent is met, not overridden: no session is barred from building by this change except the one whose function excludes it.

## Reconciliation

- **Code** (what runs): the dispatcher hands any owner who is free, close-only or not, coordinator or not.
- **Vault** (what was ruled): R-F119-1 confines the assistant to the governance record; addendum 7 says a
  close-only hand closes another session's build.
- **Research**: decisions by function (role), with per-instance checks where identity matters (Ferraiolo and Kuhn 1992).

Where they disagree, why: an unbuilt intent. CL-667 never read addendum 7's flag or R-F119-1's role, because
when it was written only builders submitted closes. Reconciled: hand at a builder's own submit only.

## Measured on this tree

Derived from data: the live board, read 2026-12-22 (step 1): 9 close-only hands in all; 6 to amos-assistant
(2026-12-21/22), 3 to builders (2026-10-19, 2026-11-09 twice); 205 hands written by the dispatcher at a submit,
of which 3 went to amos-assistant, plus one worktree added and bound for it.

## Simulation

No figure, threshold or policy moves. The simulation leg is the planted run on the shipped path (the REAL
board, `freedom`, `pick_next`, `dispatch` and `tools/close_queue.py` `submit_hand`).

**Simulation leg (planted run):** tests/test_cl1491_coordinator_hand.py: on HEAD bc85ae8f, 8 collected, 7 failed
(research/cl1491/plants_on_head_bc85ae8f.txt): the close-only submit (C1), the coordinator's close-only and own
submits (C2), the verb's refusal, `not_a_builder`, the tool's flag, and the builder twin C1, which fails on HEAD
only for the new `close_only` keyword. The verb's builder twin passed on HEAD as it must. After the build: 8 of 8;
with test_cl667_dispatch_on_submit.py (68 collected before and after; one assertion's expected keywords
extended by function identity), test_cl658_live_dispatcher.py and test_cl751_822_dispatch_reason.py, 146 passed.

## Break-test before adopting

1. Reused holdout: none. 2. Hindsight labels: none; the plants are the board's recorded shapes. 3. Small N per
cell: structural, pinned by plants. 4. Uncounted trials: one design; the HEAD run is saved. 5. Cost differences:
none. 6. A settled ruling it re-opens: none; it applies R-F119-1 and leaves CL-667's H1-H9 whole (all pass).
7. An existing module it duplicates: none; one function added to the dispatcher, two keywords through the tool.

**Agreement:** the code, the ledger and the board agree that the coordinator builds nothing and that a close-only
hand closes another's build. They disagreed only in the dispatcher, which read ownership of a close as
authorship of the build; the cause was CL-667's scope, which predates any coordinator close-only hand.
