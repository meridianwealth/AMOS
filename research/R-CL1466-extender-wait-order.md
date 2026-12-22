# R-CL1466 — an extending claim is served out of wait order (F247 / CL-1466)

Session A14, worktree wt-A14, 2026-12-22. Hand F247-CLAIM-RULING-CHECK-NEW-CLUSTER (batch B-2026-12-21,
self-dispatched). Class `eng`, no ruling. Claim granted at 79915398c.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/governance/fold_claims.py`, `decide`:

    if mine is None:
        my_seq = st.waiting.get(k, {}).get("seq")
        for wk, w in st.waiting.items():
            if wk == k or wk in st.active:
                continue

Two clauses make the FIFO reservation of CL-930 apply only between claimants holding nothing:
`if mine is None` (a claimant that already holds something for its cluster never meets a reservation) and
`wk in st.active` (a waiter that already holds something never reserves).

1. **Our own cached data.** The live claims ledger `data/governance/fold_claims/claims.jsonl` (Prod tree), 5,933
   rows, sha256 prefix 7da28ac11a12cd1e, read 2026-12-22. Rows 5577-5592 (vault row CL-1466): A14/F18 waits on
   `benchmark.py::module::FAULT_CLASS` at 5577 while holding its build files; A1/F341 waits on the same unit at
   5588 while holding its own; A6 releases at 5589; A1 is GRANTED at 5591; A14 re-waits behind A1 at 5592.
   The step answers: the order was violated on the record.
2. **The docstring.** It states the scope on purpose: *"For a NEW claimant (no active holding for this session
   and cluster) ... An ACTIVE holder extending its own claim is not new: it is what the alone claim waits on,
   and binding it would deadlock the two."* and *"No cycle can pass through a reservation: only a claimant
   holding nothing waits on one"*. So the exclusion is a deliberate DEADLOCK guard, not an oversight. This is
   the step that shapes the build: the guard is needed, but it is wider than the deadlock it guards.
3. **Provenance and its scope.** CL-701 (F91, 2026-11-13) and CL-930 (F247, 2026-11-20,
   `research/R-F247-claim-ruling-check.md`). Both were scoped to NEW claimants. Neither note measured how many
   grants are extensions.
4. **Consumers.** `tools/fold_claim.py claim` (every claim), `dispatcher.py` forecast (calls `decide` on
   basenames), `reserved_by_waiting` (the commit-side twin, CL-985, which skips `wk in st.active` the same
   way).
5. **The store of what happened.** As step 1. Measured below.
6. **The ledger.** No ruling on extender order; CL-1466 is `eng`, ruling `no`.

The claim SURVIVES: a contradiction between the docstring's purpose ("prevents starvation", CL-930) and its
reach (most claims that meet a shared unit are extensions; see the measurement). Clause (a).

## Differential

| Candidate gap | Evidence for | Evidence against | Verdict |
|---|---|---|---|
| G-A: the reservation's deadlock guard is too wide — it exempts every extender, where only an extender that the reserving waiter itself waits on (directly or through others) can deadlock | rows 5577-5592; the docstring names deadlock as the only reason; PostgreSQL's lock manager (below) keeps extenders in FIFO and reorders only where a cycle would close | — | **the gap** |
| G-B: the release notice (F250) wakes every waiter at once, so the race is poll latency; the fix is to wake only the head of the queue | true that it wakes all | waking one cannot help while `decide` grants the first poller: A1 would still be granted whenever it polled first, notice or not; and a notice is advice, `decide` is the arbiter | a symptom, not the gap |
| G-C: the waiter's `seq` is lost on re-wait, so A14 had no place | `fold` keeps `prev_w["seq"]` across re-waits; A14's seq stayed 5577 | the fold says otherwise | rejected |

`fix_loop.py diagnose` does not apply: CL-1466 is a register row, not a health work order (as CL-882's note
records for its own row). The diagnosis is this section.

## Gap (R3)

**Missing:** a wait order among claimants that already hold something. **Today:** an extending claimant waits
only on the active holder; on release, whichever waiter polls first is granted, and an earlier waiter is put
back behind it with no reservation recorded for it. The commit route (`reserved_by_waiting`) has the same
hole: a waiting claim whose key also holds reserves nothing against an unclaimed commit.

**What the build does that the check does not require:** it honours every earlier reservation for every
claimant, new or extending, EXCEPT one that would close a wait cycle, decided by a reachability walk over the
recorded waits-for edges (so the deadlock guard becomes exact rather than blanket, and covers TRANSITIVE
cycles, which no test asks for); and it closes the same hole on the commit route.

## Classification

Governance tooling (`fold_claims.decide`). Not money, a venue order, the universe or compliance; not a §51 /
§46.3 amendment; no append-only rewrite; no external send; no new number in a decision path (the rule is
order, not a threshold). **eng — proceed.**

## Pre-mortem

Assume this failed in a month. Why?
1. **A deadlock the reachability walk missed**, because an edge is not recorded: a waiter's `holders` list is a
   snapshot taken at its last poll. Answer: an edge that exists but is not recorded is created only at a
   re-poll, and a re-poll's new edges meet the same rules (a waiting holder makes it YIELD; a reservation is
   walked). The gate's stall clause (G1) and a transitive plant test it.
2. **More yields**: an extender that now waits on a reservation is "a holder in the way that is itself
   waiting", so a third claimant meeting it yields where before it would have waited. The gate REPORTS yields
   in both arms.
3. **A stale wait reserves for ever**: a session that died while waiting now blocks extenders too. Today it
   already blocks new claimants (CL-930); `fold_claim.py status` shows it and the assistant releases it. The
   reach widens; the remedy is the same.
4. **The commit-route change refuses a commit a builder needs mid-build.** The refusal names the waiter and
   the remedy (claim the unit: the claim route then decides, with the cycle exception).

## Research, graded (full text only, addendum 1833)

| Grade | Source | Read | Verbatim | Use |
|---|---|---|---|---|
| B | PostgreSQL Global Development Group (sells nothing; a design note for a lock manager deployed for decades, not a measurement): `src/backend/storage/lmgr/README`, tag REL_17_2, raw.githubusercontent.com/postgres/postgres/REL_17_2/src/backend/storage/lmgr/README, sha256 prefix 381d8acfeeb06103 | in full, the sections "Deadlock Detection" through "Miscellaneous Notes" | "Rule (b) ensures that conflicting requests are granted in order of arrival." / "if the process already holds locks on this same lockable object that conflict with the request of any pending waiter, then the process will be inserted in the wait queue just ahead of the first such waiter" / "If a process A is behind a process B in some lock's wait queue, and their requested locks conflict, then we must say that A waits for B ... We call these \"soft\" edges" / "A \"soft\" block ... has the same potential for inducing deadlock as a hard block. However, we may be able to resolve a soft block without aborting the transactions involved: we can instead rearrange the order of the wait queue." | The design built here, nearly clause for clause: a process that already HOLDS locks still queues in arrival order (no extender exemption); it goes ahead of a waiter only where that waiter conflicts with what it holds (our direct case); a queue-order edge that would close a cycle is reversed (our transitive case). Shapes the build. |
| B | Linux kernel maintainers (sell nothing): `Documentation/locking/mutex-design.rst`, tag v6.12, sha256 prefix e953f9a58c2666ed | in full | "optimistic spinning, tries to spin for acquisition while the lock owner is running ... The rationale is that if the lock owner is running, it is likely to release the lock soon." / "the performance of this lock has been seen to significantly improve a number of workloads" | **ARGUES THE OTHER WAY**: a running newcomer may take a lock ahead of sleeping waiters, for throughput. Its premise is a wake cost of microseconds against holds of microseconds. Ours is the reverse: a wake is a poll (minutes), a hold is a build (hours), and the cost being saved is fairness, not cycles. Does not transfer; recorded. |
| — | Gray & Reuter 1993, ch. 7-8, cited by CL-930's note and `decide`'s docstring | NOT read by this session | — | **NOT USED** here (no full text in hand); the PostgreSQL note carries the same rule in full text. |
| E | Our own design: the cycle exception by reachability over recorded `holders` | — | — | pre-registered below |

## Reconciliation

- **Code (what runs):** FIFO among claimants holding nothing; none among extenders (both clauses quoted above).
- **Vault and ledger (what was ruled/intended):** CL-930's purpose is starvation prevention (*"a FIFO lock
  queue"*); CL-1466 records it failing for extenders. No ruling chose the exemption for its own sake; the
  docstring gives deadlock as its only reason.
- **Research:** a lock manager that serves holders in arrival order and reorders only around cycles.
- **Why they disagree:** an UNBUILT INTENT. CL-701 was written for one alone claim against new claimants, where
  a blanket exemption was the cheap exact guard; CL-930 widened the reservation to ordinary waits but kept the
  exemption, and at that width the exemption is most of the traffic (measured below). Not a stale document;
  not an overturned assumption.
- **Reconciled picture:** keep the deadlock guard, make it exact: skip a reservation only when its waiter can
  reach the claimant through recorded waits.

## Own measurement (measured on this tree's code, against the live claims ledger)

Script: the session scratchpad's `cl1466/measure.py` (replays `FCL.fold` row by row; read-only). Live ledger
5,933 rows, sha256 prefix 7da28ac11a12cd1e.

- **Extending grants: 1,745.** Of these, **98** granted a NEWLY claimed unit that an earlier-queued waiter wanted
  while that waiter did not want any unit the extender already held (so the direct deadlock guard did not
  apply). The incident is one of them: row 5591, A1/F341 past A14/F18 (queued 5577).
- Most recent instances: rows 4535, 4850, 5297, 5448, 5591, 5701 (x2), 5762 (x4), 5873. Row 5762 is A5/F22
  granted past four earlier waiters (A4/F118, A8/F98, A14/F02, A13/F06).
- Derived from data; not a rate of harm (a passed-over waiter may have been granted soon after).

## Simulation and agreement

**Simulation leg:** scripts/mc_cl1466_extender_wait.py (pre-registered below, written after this commit).

**Agreement:** PENDING the gate's run: this line is rewritten by dated note in the results commit, saying where the code, the record and the research agree and where they disagree. Before the gate: the record (rows 5577-5592, 98 of 1,745) and the research (PostgreSQL's arrival order for holders) agree that the exemption is too wide; the research the other way (Linux optimistic spinning) disagrees and does not transfer (wake cost of a poll, not a spin).

## Contract

Not a health work order (no `fix_loop.py` queue entry); written here:
- **Goes quiet:** a grant to an extending claimant of a unit an earlier waiter wants, where that waiter does
  not reach it through recorded waits; by the build commit.
- **Must not move:** every CL-701 and CL-930 test (`tests/test_cl701_waiting_alone_reserves.py`,
  `tests/test_f247_claim_route.py`); `scripts/mc_f247_wait_reserves.py` PASS; an extender the waiter waits on is
  still granted (the deadlock guard).
- **By:** 2026-12-29.

## Pre-registration — fixed before `scripts/mc_cl1466_extender_wait.py` is written

Worlds exactly as `scripts/mc_f247_wait_reserves.py` (3-7 sessions, 3-6 files, 2-4 tasks each; a task claims
1-2 files, ALONE with probability 0.2, holds 1-4 ticks, extends by one file with probability 0.3 mid-hold;
seeded re-poll order; all through the shipped `fold_claims.claim` / `release` on a temp ledger), with ONE
change chosen a priori to exercise the gap: extension probability **0.6** (0.3 gives few extender meetings;
0.6 doubles them and keeps the world otherwise identical). 400 worlds per seed; fixed seeds **1466, 1467**,
and one fresh `--seed`.

- **G1** no world stalls within 400 ticks (0), shipped — a deadlock shows here.
- **G2** no grant (new OR extending) of a NEWLY granted unit that an earlier-queued waiting claim wants, unless
  that waiter reaches the grantee through the recorded waits-for edges (0), shipped. Read from the ledger's
  own fold before each grant by the gate's OWN reachability walk, not the shipped helper.
- **G3** safety: never two active holders on one unit, never an active alone claim beside another (0), shipped.
- **G4** CL-701 and CL-930 unchanged: no NEW claimant is granted while an earlier alone claim waits, and none
  past an earlier overlapping ordinary wait (0), shipped.
- **G5** materiality: the plant must read RED on G2 (at least one extender overtake), and the mean over worlds
  of the per-world MAXIMUM wait of an EXTENDING claim must be lower shipped than under the plant by more than
  2 standard errors of the paired per-world difference.
- **REPORTED, not gated:** yields in both arms; mean non-alone wait in both arms (the cost).
- **PLANT (same path):** `fold_claims.decide` replaced by its text at 79915398c (`_decide_before`, verbatim).
  The shipped run is the GREEN twin.

No clock is read. A world is determined by (seed, index). Exit 0 when every gated clause holds.

## Results — trial 1 (the design above), gate run at the tree of 070f30e9f plus the uncommitted build

Run 2026-12-22, `py -3.14 scripts/mc_cl1466_extender_wait.py` (seeds 1466, 1467; 400 worlds each) and `--seed
873882981` (fresh, drawn with `secrets`). Verbatim:

    seeds [1466, 1467]: SHIPPED: stalled 0, G2 overtakes 0, G4 overtakes 2, unsafe 0, yields 3233,
      non-alone wait 6.387 (se 0.056, n 9832), extender wait 0.558 (se 0.024, n 5268), per-world max extender
      wait 2.788 (se 0.116, n 800)
    PLANT (decide at 79915398c): stalled 0, G2 overtakes 420, G4 overtakes 0, unsafe 0, yields 2062,
      non-alone wait 6.405 (se 0.056, n 9776), extender wait 0.336 (se 0.015, n 5324), per-world max extender
      wait 1.762 (se 0.077, n 800)
    paired per-world max extender wait, PLANT - SHIPPED: -1.025 (se 0.092, n 800)
    FAIL: G4 2 new-claimant overtake(s) shipped; G5 per-world max extender wait not lower by 2 se
    fresh 873882981: SHIPPED G2 0, G4 0, stalled 0, unsafe 0, yields 1621; PLANT G2 214, yields 946;
      paired max extender wait -1.005 (se 0.134, n 399); FAIL: G5

**Verdict: trial 1 FAILS its pre-registration and is NOT ADOPTED.** G1, G2, G3 hold on every seed (the gap
closes: 420 and 214 overtakes to 0, no stall, no unsafe pair). G5 fails the other way: a queued extender
waits about one tick longer at the per-world maximum, which is the queue's price, and the clause was
registered in the wrong direction for a fairness change (it measured the extenders who used to barge, not the
waiters they passed). **The material cost is one the pre-mortem named (item 2) and the gate only reported:
yields rose 57% (2,062 to 3,233; 946 to 1,621 fresh).** A yield releases a session's holdings for the
cluster, so this is worse than the fault it fixes. Cause: an extender now waiting on a reservation is "a holder
in the way that is itself waiting", and `decide` yields on ANY such holder.

**G4's two overtakes, traced** (scratchpad `cl1466/g4.py`; seed 1466 world 180, seed 1467 world 397): in both,
a new claimant was granted past an earlier ALONE waiter that REACHES it through recorded waits (s0 -> s3 ->
s6; s4 -> s5 -> s2). Honouring the reservation would have closed a cycle, so the skip is the deadlock
exception doing its job, not lost fairness. In the first, the cycle had already been closed by an ALONE
claimant holding nothing waiting on a waiting holder (the CL-701 exemption from yielding), and the skip broke
it. G4 as registered did not allow for the exception; it reads FAIL and is recorded as such.

## Trial 2 — pre-registered before `scripts/mc_cl1466_exact_yield.py` is written (a NEW trial; counted)

**Trials counted: 2.** Trial 2 was designed AFTER reading trial 1's results; that is disclosed here and is why
its clauses differ.

**Design E2.** Trial 1's queue, plus the yield rule made exact the same way: a claimant YIELDS only when a
waiting holder in its way REACHES it through recorded waits (waiting would close a cycle); a waiting holder
that does not reach it is waited on. This is the yield rule's own stated purpose: `research/R-WAVE-CLAIMS.md`
grounds it in Coffman, Elphick & Shoshani 1971 as breaking hold-and-wait "at the moment a cycle would close".
The code approximated that by yielding on any waiting holder. The approximation is what trial 1 paid for.
PostgreSQL's README (above) cancels a request only when a cycle is found. Coffman et al. was NOT read by this
session and is NOT USED here; it is cited only as the record of the rule's intent.

Worlds, seeds (1466, 1467; one fresh), plant (`decide` at 79915398c) as trial 1.
- **G1** no stall (0), shipped. **G3** safety (0), shipped.
- **G2** as trial 1 (0 overtakes shipped), and the plant RED on it.
- **G4'** no NEW claimant is granted past an earlier waiter that holds nothing, whether alone or wanting an
  overlapping unit, UNLESS that waiter reaches it through recorded waits (0), shipped.
- **G5'** cost bound, yields: mean over worlds of (shipped yields - plant yields) per world is NOT above 0 by
  more than 2 standard errors of the paired difference.
- **G6'** cost bound, waits: mean over worlds of (shipped - plant) per-world MAXIMUM wait over every non-alone NEW
  claim and every extension (as trial 1's gate records them), is NOT above 0 by more than 2 standard errors.
- REPORTED: trial 1's numbers beside trial 2's for the same seeds (trial 1's arm re-run in the same script).

Trial 2's gate: scripts/mc_cl1466_exact_yield.py (committed with this section, before any run).

## Results — trial 2, gate run on the build (070f30e9f's tree plus E2, uncommitted at the run)

Run 2026-12-22, `py -3.14 scripts/mc_cl1466_exact_yield.py` (seeds 1466, 1467; 400 worlds each) and `--seed
1524139713` (fresh, drawn with `secrets`). Verbatim:

    seeds [1466, 1467]: SHIPPED (E2): stalled 0, unsafe 0, G2 0, G4' 0, yields 155
      PLANT (79915398c): stalled 0, unsafe 0, G2 420, G4' 0, yields 2062
      TRIAL 1 (reported): stalled 0, unsafe 0, G2 0, G4' 0, yields 3233
      G5' yields per world, SHIPPED - PLANT: -2.384 (se 0.180, n 800)
      G6' max wait per world, SHIPPED - PLANT: -0.784 (se 0.103, n 800)
      PASS
    fresh 1524139713: SHIPPED G2 0, G4' 0, yields 68; PLANT G2 203, yields 878; TRIAL 1 yields 1522;
      G5' -2.025 (se 0.232, n 400); G6' -0.615 (se 0.120, n 400); PASS

**Verdict: trial 2 PASSES on both fixed seeds and the fresh seed. ADOPTED.** The gap closes (420 and 203 to 0),
yields fall 92% against the code before (2,062 to 155), and the per-world maximum wait falls (0.78 ticks, more
than 7 se), against trial 1, where yields rose. The yield rule's blanket approximation was the larger cost all
along. The queue only exposed it.

## Break-test before adopting (drill step 14)

- **Reused holdout:** trial 2 reran trial 1's fixed seeds. The fresh seed 1524139713 was drawn after trial 2
  was pre-registered, and it agrees.
- **Hindsight labels:** trial 2 was designed after trial 1's result, which is disclosed and counted. Its
  clauses are cost bounds against the plant, not tuned to a number seen.
- **Small N per cell:** 800 and 400 worlds. The effects are more than 5 se.
- **Uncounted trials:** two, both recorded. No other design was run.
- **Cost differences:** none (no money path).
- **A settled ruling it re-opens:** none found. The ledger carries no ruling on the yield rule. It came with
  the wave-claims build (b35997a38, research/R-WAVE-CLAIMS.md), and the change makes it do what that note says
  it is for.
- **An existing module it duplicates:** `_reaches` is new. `tools/capability_inventory.py --check deadlock`
  names governance/fold_claims.py, tools/fold_claim.py and four modules outside claims (research/uu_finder.py,
  research/design_sims/remediation_authority_sim.py, testing/dynamic_envelope.py, scripts/mc_cache_pair_write.py).
  `--check waits-for` names only this row's own gate. None of them walks a waits-for graph over claims.
- **Scenario coverage against the research:** PostgreSQL's README covers holders in arrival order (G2), the
  holder ahead of a conflicting waiter (twin test, direct), cycle-only cancellation (trial 2, plant test), and
  queue rearrangement around a soft cycle (the chain test and G4's two traced cases). It also covers a timed
  deadlock check, which we do not need: `decide` is evaluated on every poll under `pair_lock`. Linux's
  optimistic spinning (the other way) is a throughput policy for microsecond holds and is not modelled.

*Dated note, 2026-12-22, the Agreement line above was marked PENDING; it is now:*

**Agreement:** the record (98 of 1,745 extending grants passed an earlier waiter; rows 5577-5592), the research
(PostgreSQL: holders queue in arrival order, and a request is cancelled only on a real cycle) and both trials
agree that the exemption was too wide and the queue closes the gap. They DISAGREED on cost: trial 1 showed that
the queue alone raises yields 57%, which the research did not predict because PostgreSQL never had our
blanket yield. Trial 2 resolves it by making the yield exact, as the research has it. The other-way source
(Linux optimistic spinning) does not transfer and is not contradicted.
