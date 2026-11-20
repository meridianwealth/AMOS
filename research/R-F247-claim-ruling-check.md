# R-F247 — the claim route's ruling check: a new cluster, a wait nobody serves, and the provisional build

F247-CLAIM-RULING-CHECK-NEW-CLUSTER, rows CL-921, CL-930, CL-947. Session A4, worktree wt-A4, 2026-11-20,
researched at 5c16b51b. Handed from batch B-9 (Hussain, 2026-11-20: "2. update it because we've got 25
clusters opened up now"). CL-947 was logged by A4 through the door at Hussain's direction of the same day
(ledger note 0766b79b, "yes for 1"), with amos-assistant's addition that the dispatcher's skip belongs in
the same row.

## Route (R4)

Three defect claims, each with its file and quote.

1. **CL-921.** `tools/fold_claim.py` `main`: *"if not a.no_ruling_check and c is not None:"*, where
   `c = _cluster(a.cluster)` is None for a key the cluster table does not carry. The tool's own header
   says *"a cluster with an open row in the rulings queue holds no claim (`--no-ruling-check` skips the
   queue read; say why in your addendum)"*. Answered at **step 2** (the failing thing's own docstring):
   the header states the rule with no exception for an unknown cluster, and the code makes one. Clause
   (a): a contradiction between two owners is the finding.
2. **CL-930.** `adaptive_apex/governance/fold_claims.py` `fold`: a `wait` row stores
   *"holders": r.get("holders", [])* and a `release` pops only *"st.active.pop(k, None)"* /
   *"st.waiting.pop(k, None)"*. `decide`'s docstring: *"a WAITING ALONE claim RESERVES"*. Answered at
   **step 5** (the store that records what happened): measured on the live claims ledger below, four of
   the five waits on the board name a holder that holds nothing. Face 3 (an ordinary wait reserves
   nothing) is the code doing what its docstring says (step 2), and `research/R-CL701-waiting-alone-reserves.md`
   section 7 item 2 states it was left *"unchanged; not this row"*: deferred, not ruled against (step 6:
   no ledger ruling keeps it).
3. **CL-947.** Ledger note 0766b79b (step 6): Hussain directed *"the ones waiting on a ruling by me. they
   should get built on with provisional rulings using four step methods and then i will be looking at
   them once done"* and, to the stated form (claim tool fixed first, a build only on a READY note, three
   kinds still waiting), answered *"yes for 1"*. `tools/fold_claim.py` refuses every ruling-blocked
   cluster (*"REFUSED: {c.key} is ruling-blocked by ... a blocked cluster holds no claim; research it to
   station 3"*); `adaptive_apex/governance/dispatcher.py` `pick_next` skips a researched one (*"waits only
   on {...}, nothing to hand until he rules"*); `tools/ask_readiness.py` *"refuses nothing"*. The direction
   and the code disagree; the direction is the later owner.

## Differential

- **CL-921, candidate A:** the guard reads only the clusters it knows, and an unknown key is a bypass.
  **Candidate B:** unknown keys are legitimate pseudo-clusters (an assistant ledger note, a research
  run) that should pass. Separating evidence, measured below: 14 of 2,240 claim rows on the live ledger
  name a key that resolves to no cluster; 13 are from 2026-10-09 to 2026-10-16, before every claim was
  tied to a handed cluster, and the one since 2026-10-16 is A5's door-line landing under a key that was
  renamed before landing. No current workflow needs an unknown key. A, not B.
- **CL-930, candidate A:** the fold never re-reads a wait when its holder releases (faces 1-2).
  **Candidate B:** the waiter is simply not told (CL-926 part (4) built `notify_release` for that).
  Separating evidence: the notification exists now (`fold_claims.release`, F250) and the board still
  reads four stale holders, so telling is not the gap; the stored holder list is.
- **CL-947, candidate A:** the claim tool lacks a provisional admission. **Candidate B:** the override
  `--no-ruling-check` already serves (Hussain types it per build). Separating evidence: the override
  checks neither the READY note nor the three kept kinds, writes nothing on the row, and is spent on a
  wait (CL-930). It cannot carry the direction's two conditions. A.

## Gap (R3)

**Missing:** (1) a ruling check that refuses what it cannot read (a cluster absent from the table);
(2) a wait that is re-read when its holders release, that reserves its place against a newer claimant
as an ALONE wait does, and that carries the override typed on it; (3) a provisional-build route: the
claim admitted past an open ruling only on a four-step note that reads READY and cites the blocking
row, refused for the three kinds Hussain kept, and recorded on the claim row as provisional; and the
dispatcher handing such a cluster.

**What the system does today without it:** a session that knows a new key claims anything with no
word from Hussain and no record; the board names holders that hold nothing and a third session can
claim past a waiter; a typed override is lost on a wait; and the 22 ruling-held clusters outside the
kept kinds wait for him although he directed they be built.

## Classification

Governance tooling (who may take a claim). None of the stop classes: no money, no venue order, no
universe or compliance change (the three kept kinds are exactly what this build keeps OUT of the
provisional route), no §51/§46.3 amendment, no append-only rewrite, no external send. No new number in a
decision path: the kept kinds are words, the reservation rule has no threshold. The build is Hussain's
directed design (0766b79b), so it is not a self-resolved provisional; the keyword reading of the kept
kinds is grade D and is stated as such.

## Pre-mortem

Assume it failed in a month. Why?
- The kept-kind reading MISSED a Sharia or live-money row (a row worded without the words), and a
  provisional build changed it. Mitigation: the reading is wide by design (tags AND words, over every
  open row of the cluster and the blocking rows' ruling cells), and a false hit costs only a wait for
  Hussain; the claim row records the admission so his review finds every provisional build.
- The reading was so wide it refused most clusters, and sessions went back to asking for the override.
  Measured: it keeps 10 of 32.
- A dead waiter's reservation blocked a unit for days. Measured: waits end by the waiter's own claim
  (212) or release (154) or yield (3); 5 are open now, and none older than today.
- The dispatcher handed a provisional build whose note went NOT READY between the hand and the claim.
  The claim re-reads readiness, so the build still cannot start.
- The override carried from a wait into a claim the override was never meant for. It carries only to
  the same session and cluster whose wait row recorded it.

## Research, graded

| Grade | # | Source | What it says | Use here |
|---|---|---|---|---|
| A | 1 | Saltzer & Schroeder, "The Protection of Information in Computer Systems", Proc. IEEE 63(9), 1975 | *"Fail-safe defaults: Base access decisions on permission rather than exclusion"*; *"Complete mediation: Every access to every object must be checked for authority"* | CL-921: a key the guard cannot read must be refused, not passed; every claim is mediated |
| A | 2 | the same paper, *"Psychological acceptability"* | ARGUES THE OTHER WAY for over-refusal: a mechanism users find hard to use is bypassed | the kept-kind reading must not keep most clusters, or the override returns; measured 10 of 32 |
| A | 3 | Gray & Reuter, *Transaction Processing: Concepts and Techniques*, 1993, ch. 7-8 (lock manager: granted group, FIFO wait queue) | a new request incompatible with a WAITING request queues behind it (FIFO), to prevent starvation | CL-930 face 3: an ordinary wait reserves the units it wants against a newer overlapping claimant |
| A | 4 | Courtois, Heymans & Parnas, CACM 14(10), 1971 | ARGUES THE OTHER WAY: a waiting writer blocking new readers can starve the readers | the reservation's cost to newer claimants is measured in the simulation, reported, and bounded: it binds only an OVERLAPPING newer claimant |
| D | 5 | `adaptive_apex/governance/earned_authority.py` `HALT_KEYWORDS` | classes a decision as money, venue, universe/compliance by keyword, and is *"deliberately wide, which errs toward MORE classes"* | the same stance for the kept kinds; its classes 1-3 keep 17 of 32, so the narrower directive words are used (below) |

## Reconciliation

- **Code** (what runs): the guard reads known clusters only; the fold keeps wait rows as written; the
  provisional route does not exist; the dispatcher skips a researched ruling-held cluster.
- **Vault / ledger** (what was ruled): the tool header says no ruling-held cluster holds a claim, no
  exception; 0766b79b directs the provisional route with three kept kinds; CL-701's note left ordinary
  waits unchanged as out of its row, not as a ruling.
- **Research** (what is known): fail-safe defaults and complete mediation (1) side with the header
  against the code on CL-921; FIFO queues (3) side with reservation for every wait, with (4) the cost.
- **Why they disagree:** CL-921 is an unbuilt intent (the header's rule, the code's `c is not None`
  shortcut for a lookup that can miss). CL-930 is an unbuilt intent (CL-701 scoped itself to ALONE). CL-947
  is a stale document against a newer ruling (the header and `pick_next` predate 0766b79b).

## Own measurement

Measured on this tree (5c16b51b) and the live stores, 2026-11-20:
- Live claims ledger `data/governance/fold_claims/claims.jsonl`, 3,884 rows: 2,240 claim rows, 14 under a
  key resolving to no cluster (9 keys), 1 since 2026-10-16 (A5, F253-RUNTIME-ATTRIBUTION-DEAD-IMPORT,
  door lines; the key was renumbered F255 before landing).
- The same ledger folded at 15:10Z: 2 held, 5 waiting; 4 of the 5 waits name only holders that hold
  nothing (A1, A11 and A4 on A5/F21, which is itself only waiting; A8 on A10/F158, released). Wait episodes
  ended by: claim 212, release 154, yield 3; open 5.
- The live sitting: `fold_clusters.ruling_blocked(ruling_queue_ids())` names 32 ruling-held clusters. The
  kept-kind reading (a COMPLIANCE, SHARIA, LIVE or LIVE PATH tag on an open row; a Sharia word or a
  live-money word in any open row or its ruling cell; the F203 key) keeps 10: F08, F115, F174, F203,
  F212, F218, F23, F26, F71, F95. `earned_authority.HALT_KEYWORDS` classes 1-3 would keep 17.

**Simulation leg:** scripts/mc_f247_wait_reserves.py (pre-registered below; the gate is committed after this note).

**Agreement:** (as researched, before the gate runs) code, record and research agree on all three gaps; they disagree only on the cost of reserving every wait (source 4 against source 3), which the gate measures and reports.

## Pre-registration (CL-930 face 3, the reservation policy) — fixed before the gate script is written

Gate `scripts/mc_f247_wait_reserves.py`. Worlds as `scripts/mc_cl701_waiting_alone.py` (3-7 sessions,
3-6 files, 2-4 tasks each, a task claims 1-2 files, ALONE with probability 0.2, holds 1-4 ticks, extends
by one file with probability 0.3; every waiting session re-polls each tick in a seeded order), all claims
through the shipped `fold_claims.claim` / `release` on a temp ledger per world. Fixed seeds 947, 948, 400
worlds each; a fresh seed by `--seed`.
- **G1** no world stalls within 400 ticks (0), shipped;
- **G2** no NEW claimant is granted a unit an EARLIER-queued waiting claim wants (0 overlapping
  overtakes), shipped;
- **G3** safety unchanged: never two active holders on one unit, never an active alone claim beside
  another (0), shipped;
- **G4** CL-701 unchanged: no NEW claimant is granted while an earlier alone claim waits (0), shipped;
- **G5** materiality: the mean over worlds of the per-world MAXIMUM wait of a non-alone task is lower
  shipped than under the plant by more than 2 standard errors of the paired per-world difference.
- REPORTED, not gated: the mean non-alone wait under both (the reservation's cost, source 4).
- **PLANT** (same path): `fold_claims.decide` replaced by its text at 5c16b51b (ordinary waits reserve
  nothing): G2 must read RED. The shipped run is the GREEN twin.

## Results (the gate, run after commit ed63c6c9, whose pre-registration it follows unchanged)

| Run | G1 stalled | G2 overlapping overtakes | G3 unsafe | G4 alone overtakes | non-alone mean wait (se) | per-world max (se) | G5 paired diff (se) | Gate |
|---|---|---|---|---|---|---|---|---|
| shipped, seeds 947 and 948, 800 worlds | 0 | **0** | 0 | 0 | 6.292 (0.053) | 12.241 (0.182) | 2.928 (0.162) | PASS |
| plant (decide at 5c16b51b), same worlds | 0 | **4,439** | 0 | 0 | 5.407 (0.060) | 15.169 (0.257) | - | G2 RED, as it must |
| shipped, fresh seed 20261120, 400 worlds | 0 | **0** | 0 | 0 | 6.245 (0.078) | 12.133 (0.281) | 2.953 (0.232) | PASS |
| plant, fresh seed | 0 | **2,097** | 0 | 0 | 5.297 (0.087) | 15.085 (0.396) | - | G2 RED |

Every gated clause holds on the fixed and the fresh seed, and the plant reads RED. The cost the research predicted (source 4) is real and REPORTED: the mean non-alone wait rises by about 0.9 ticks (5.41 to 6.29), while the worst wait in a world falls by about 2.9 ticks (15.17 to 12.24): the FIFO trade, the tail cut for a small rise in the mean.

Kept-kind reading, re-measured after the build's word list was tuned (`withdraw*` and `sized` dropped as noise): 12 of 32 ruling-held clusters kept (F08, F11, F115, F174, F203, F212, F218, F23, F25, F26, F71, F95); the 10 in "Own measurement" was the first reading.

**Agreement:** the three legs agree: the code now does what the header, the direction and the lock-queue literature say, and the simulation confirms the reservation stops overtaking with no stall and no unsafe state. They disagree only on the cost, which the gate measures (+0.9 ticks mean, -2.9 ticks worst).
