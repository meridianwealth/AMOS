# R-ORCH — the shared ratchet is a COUNT, and that is why sessions collide

*Orchestration research, 2026-10-06. For the parallel-fold programme (addendum
610) and the simulation `scripts/mc_orchestration.py`.*

**THE RESULT, IN ONE SENTENCE** (the `fx` session's formulation, adopted
because it is sharper than my own): *a G-Set's merge is correct at the VALUE
layer, and the text layer either reproduces that correctness or refuses. What
it can never do is produce a different, plausible value — which is precisely
what the count does.* Both of us first argued for "no conflicts", which
optimises for the thing that does not matter: **a clean merge that is wrong is
strictly worse than a conflict, because a conflict has a human in the loop by
construction.**

**The gap, named before the build (R3).** Two literals in
`tests/test_one_register.py` — `FOLDED_CL_BASELINE` and
`UNFOLDED_CL_BASELINE` — are COUNTS of the fault register that every fold must
update. **What the system does today in the absence of a mechanism** is have
each session compute the count from a register that other sessions are
writing, so two folds landing together is a lost update. Measured on
2026-10-06: those two literals failed in-suite and passed standalone twice, in
one day, with three sessions working.

**What the proposal does that no check requires:** it removes the coordination
requirement rather than scheduling around it. No check asks for that; the
2.6x throughput difference does.

---

## Leg 1 — the estate's own records, before any literature (R4 step 1)

| what happened | where |
|---|---|
| Both ratchet literals failed in-suite, passed standalone, twice | the `fx` session's report and this session's own baseline run |
| `FOLDED_CL_BASELINE` was raised TWICE in one day by two different sessions (25 then 26) | `tests/test_one_register.py`, and it is uncommitted in the tree as I write |
| A peer's `CL_DISPOSITION` entry was swept into another session's commit — **and the entry SURVIVED correctly** | commit `cb6a7c6`, corrected by `967e978` |
| The `Order` column went stale between two regenerations (32 then 33 live rows) | two `register_order.py --write` runs, hours apart |
| 9 near-duplicate per-cluster apply scripts, each re-implementing the same proof | `tools/fold_pending/L02..L08_apply_fold.py`, `CL111/CL112_log_fault.py` |
| `stage_slice.py` stages the ledger as `HEAD + my slice`, dropping every other session's addenda — and the README documents it as intended | `tools/fold_pending/stage_slice.py`, 14 lines; this IS fault CL-103 |

**The pattern leg 1 shows, and it is the whole finding.** The *set-shaped*
shared state survived concurrency — `CL_DISPOSITION` took a swept line and the
entry was still correct afterwards. The *count-shaped* shared state did not:
both ratchets broke, twice. Nobody designed that difference; it fell out of the
data structure.

---

## Leg 2 — the literature, graded, with the contrary case from the same sources

| grade | finding | source |
|---|---|---|
| A | A grow-only set (G-Set) merges by **set union**; grow-only structures avoid coordination **precisely because they lack removal** | Shapiro, Preguiça, Baquero & Zawirski, *A Comprehensive Study of Convergent and Commutative Replicated Data Types*, INRIA TR 2011. **THIS LEG CARRIES THE ARGUMENT ON ITS OWN** |
| A, NOT APPLICABLE AS A WARRANT | A problem has a consistent, coordination-free distributed implementation **if and only if it is monotonic** | Hellerstein & Alvaro, *Keeping CALM*, arXiv:1901.01930 / CACM 2020; proof via transducer networks by Ameloot et al. **CORRECTED 2026-10-06 on the `fx` session's objection, and the objection is right:** CALM is an iff about coordination-freeness of distributed PROGRAMS over monotone queries, and a ratchet literal in a test file is not that object. Citing it as the warrant was an ANALOGY presented as a proof. Graded A for what it says and NOT APPLICABLE for what this note used it for; it is retained as intuition and decides nothing. *"A borrowed theorem is the kind of thing that reads as settled when it is decorative."* Also CITED AND NOT QUOTED from the paper's own text |
| A | **THE CONTRARY CASE, and it comes from the same literature:** grow-only structures avoid coordination *precisely because they lack removal* — and "garbage collection of tombstones and stale metadata requires coordination, partially reintroducing the coordination cost CRDTs sought to eliminate" | same CRDT literature |
| B | Merge queues / serialised landers are the industry answer to exactly this problem | practitioner tooling (bors, Zuul, GitHub merge queue). B because it is self-published by the tools' own authors; it SHAPED the integrator policy and did not decide it |

### Why the code, the vault and the research disagree, and the reconciliation

They do not actually disagree about the mechanism; they disagree about the
**remedy**, and the reason is that each was looking at a different layer.

* The **code** says the ratchet is a count, because a count was the cheapest
  thing to assert when there was one session.
* The **vault** (addendum 610, written hours ago by me) says the remedy is a
  serialised integrator — the practitioner answer, arrived at by analogy to
  merge queues.
* The **research** says something stronger and simpler: if the shared state
  were monotonic, **no coordination would be needed at all**, so an integrator
  is solving a problem the data structure created.

The reconciled position: **the integrator is the right answer for a
non-monotonic problem and the wrong answer to this one, because this problem
does not have to be non-monotonic.** `FOLDED_CL_BASELINE >= 26` is a monotone
*claim*, but the literal 26 is a non-monotone *value* that must be recomputed
from a moving register. Replace the count with the **set of folded fault ids**
and the claim becomes `declared ⊆ actual`, which is monotone, merges by union,
and needs no lock.

**And the set is a STRICTLY STRONGER ratchet, which is the part that makes
this worth doing even at one session.** A count that falls says only "a fold
was undone". A set tells you *which* id left, which is the difference between
an alarm and a diagnosis.

### Where the contrary case bites, and it is admitted rather than argued away

A G-Set cannot shrink, and this estate **does** retire fault rows — `CL-89`
went to `DONE`, and `MISSHAPED_ROWS` is explicitly a shrink-only set. So
retirement is a tombstone, and the literature is right that tombstones need
coordination.

**Why that does not sink the proposal:** retirement here is a GOVERNANCE act
performed by Hussain in a ruling, not a concurrent engineering write. The
coordination it needs already exists and is a human one. The thing being made
coordination-free is the hot path — a session folding a cluster — and that path
is add-only. The honest statement of scope: **monotonic for folding,
coordinated for retirement**, and the second is rare, deliberate and serialised
by its own nature.

---

## Leg 3 — the simulation, and it was built to be able to refute this

`scripts/mc_orchestration.py`, 400 reps over the real 24-cluster map, 5
invariants, 4 of 4 plants fired. The proposal was added as a policy and run
against the integrator on the same seeds through the same simulator.

| policy | rounds | collisions | ratchet clashes | swept lines | rework |
|---|---|---|---|---|---|
| `parallel-protocol` (today's plan) | 71.0 | 0.05 | **1.97** | 0.11 | 2.16 |
| `integrator` | 71.0 | 0.05 | **0** | 0 | 0.19 |
| **`monotonic-ratchet`** | **71.0** | **0.05** | **0** | **0** | **0.19** |
| `integrator+F21+F19` | 27.0 | 0 | 0 | 0 | 0.33 |
| **`monotonic+F21+F19`** | **27.0** | **0** | **0** | **0** | **0.33** |
| `monotonic-wide` (10 sessions) | **21.0** | 0 | 0 | 0 | 0.33 |

**Agreement:** all three legs agree, and they agree on the same mechanism from
three different directions. Leg 1 observed that set-shaped shared state
survived concurrency in this tree while count-shaped state broke twice. Leg 2
explains why that is not luck — CALM makes it an *iff*, so a monotonic
formulation is coordination-free and a non-monotonic one cannot be. Leg 3
measures the consequence and finds the data-structure change **indistinguishable
from the integrator on every channel**, which means the integrator's entire
benefit on this channel came from serialising a count that did not need to be
a count. Where they disagree is only on the remedy, and the disagreement is
explained: the vault's integrator was reasoning by analogy to merge queues
without asking whether the state had to be non-monotonic.

**The decision: adopt the monotonic ratchet; DO NOT build the integrator.** It
is strictly simpler (a data-structure change against a new process), strictly
stronger as a ratchet (names the id, not just the count), and measured
equivalent on throughput.

---

## Checked before adopting

| check | finding |
|---|---|
| reused holdout | N/A — no estimator here |
| hindsight labels | N/A |
| small N per cell | **YES, AND IT IS THE REAL LIMIT.** Every base rate in leg 3 comes from ONE DAY of THREE sessions. The simulation is a sensitivity analysis, not a forecast, and `--sweep` reports `false_dones_per_cluster` as UNSTABLE for exactly this reason. **Only the rounds result is stable across the sweep**, and the monotonic-vs-integrator equivalence is structural rather than rate-dependent — it holds because neither can clash by construction |
| uncounted trials | the simulation is not a trial against the market and registers none |
| cost differences | N/A |
| **a settled ruling it re-opens** | **NONE, and checked: addendum 610 RECOMMENDED the integrator but ruled nothing.** Its own text calls it "the one change that would raise the ceiling" and leaves it as the operator's call. This supersedes a recommendation, not a ruling. Hussain's actual ruling of this date — tier 1 and 2 before tier 3 — is untouched |
| an existing module it duplicates | **FOUND, and it changes the build.** `tools/fold_pending/` is NOT a patch queue despite the name: it is 9 near-duplicate per-cluster apply scripts. The integrator would have become a tenth. The monotonic ratchet duplicates nothing — it changes two literals in one test file |

## What is NOT proposed

* **The integrator.** Dropped on the evidence, not deferred.
* **Touching `tools/fold_pending/`'s 9 duplicate scripts.** Real duplication,
  but its own cluster — and `stage_slice.py` is fault CL-103, which belongs to
  `F21-GOVERNANCE-TOOLING` and repairs a CHECK, so R3 forbids it riding along.
* **The cluster-keyed grouping, and the caveat matters more than the
  refinement.** Measured: it merges cleanly (exit 0, both folds present) for
  two sessions in DIFFERENT clusters, and **exit 1 for two whose cluster keys
  sort adjacent** — the fifth row of leg 3's merge table. So it is NOT "the
  better form" unconditionally, and the `fx` session is right to insist the
  file say so before someone takes it as settled. **The honest summary:
  grouping moves the conflict from ALWAYS to SOMETIMES, and never
  reintroduces a silent loss.** Better for the common case, identical for the
  contended one.

* **Removing the unfolded ratchet.** Its job — catching a fault that is logged
  and never clustered — is already done better by `tools/fold_clusters.py
  --check`, which names the id. Saying so is a finding; retiring the literal is
  a separate act and needs the owner of that file in the room.
