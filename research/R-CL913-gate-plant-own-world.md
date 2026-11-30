# R-CL913 — the F10 gate's I8 plants its own world (F10-LOOP-COST-INPUT, CL-913)

Session A3, worktree wt-A3, 2026-11-30. Claim at 5d30b8a8e (gate, test, this note). Dispatched from batch
B-2026-11-30 (Hussain, "approved"). K01. No ruling is asked: a gate repair, eng, the criterion unchanged.

## Route

The defect claim, with its file and quote. `scripts/mc_f10_cost_input.py` `i8`, at HEAD 5d30b8a8:
*"tmpl.instrument_id = refused[0] if refused else "NONE""* and *""I8_plant_RED": bool(refused) and refused[0]
not in after"*, where `refused` is read from the LIVE `data/tester/t2_status.json`. The second part is in `i3_i4`:
*"plant_viol = 1 if (0.5 * min(cc.block_round_trip(v, "fx", as_of=AS_OF)[0] for v in fx.values())"*, where `fx`
comes from the live cost blocks.

R4 routing, in order:
1. Our cached data. The live store, read 2026-11-30 in the live tree, has 49 status rows (46 HOLDING_AT_T1,
   2 VOID, 1 DEMOTED) and 0 'cost dial ABSENT' refusals. There is no `data/loop_state/bg_cost_registration_needs.jsonl`.
   The gate's first record (`artifacts/f10_cost_input_2026-10-12/result.json`, committed 9f8f39e2) has
   `t2_refused_absent` = 009150.KO, ABBN.SW, DPLM.LSE, MCK.US, PSO.US, `I8_plant_RED` true. So the plant fired
   while the store held refusals, and it stopped firing when they cleared.
2. The failing thing's own docstring: *"Every invariant is a claim the build makes about ITSELF, tested on the
   estate's own stores and on planted worlds"*. I8 had no planted world. Its plant borrowed a live row.
3. Provenance and its scope. The R24 literal's I8 red line, *"a refused instrument registered on a scratch
   registry drops out of the needs"*, presumes a refused instrument exists. Nothing in the gate makes one exist.
4. Who consumes the value. Every close and release that selects the gate. A4 relayed (CL-913 evidence cell)
   *"F10 GATE RED: 8 of 8 invariants hold, 7 of 8 plants RED"* at release r20261119-784e31a.
5. The store that records what happened. Same as 1: the refusals left the store; the code did not change.
6. The ledger. CL-913 is OPEN, eng, no ruling (vault `05-build/open-items.md`, row CL-913). There is no
   disposition to re-ask.

Step 1 answered. The defect claim survives: the gate's verdict follows the store's state, not the code.

## Differential

- **G1, the world (chosen).** I8's plant and its invariant are drawn from live state. With no ABSENT refusal
  stored, the plant cannot fire and the invariant holds on two empty lists. Evidence for: 0 refusals live; the
  first record had 5 and was GREEN; `open_registration_needs` is unchanged and its unit test
  (`tests/test_cell_cost.py::test_open_needs_are_ONE_per_instrument_from_both_records`, on a planted root) passes.
- **G2, the code.** `open_registration_needs` regressed. Separated by: the unit test passes on a planted root.
  This build's planted world reads the five instruments and drops the registered one, on the live tree's code
  at ebb7b559 (below).
- **G3, the worktree crash is a third gap, not the same one.** `i3_i4` calls `min()` on the measured fx blocks,
  which a tree without live stores does not have. It is the same class (a verdict that depends on what the run
  can reach) with a different symptom: a crash, not a RED.

## Gap

What is missing:
- I8 has no world of its own.
- Nothing marks a vacuous I8 as vacuous.
- The gate has no stated verdict for a tree that cannot reach its stores.

What the system does today in their absence:
- On the live tree, with no refusal stored, I8 reads RED on healthy code, and that RED blocks every close
  that selects the gate. The ledger readers learn to pass over it.
- Had the plant been written to default true, the invariant would have read GREEN on nothing.
- In a worktree, the gate dies with `ValueError: min() iterable argument is empty`.

## Classification

The change touches no money, no venue order, no universe, no compliance, no amendment and no append-only
rewrite, and sends nothing outside. It puts no new number into a decision path: the five planted instruments
are the gate's own fixture, derived from data (the 9f8f39e2 record), and decide nothing outside the gate.
The R24 literal and every invariant's criterion are unchanged (R3). The vacuity guard makes I8 stricter, not
looser: an empty world can no longer read as holding. Eng, not parked.

## Pre-mortem

Assume this fix has failed a month from now. Why?

- (a) The planted world drifts from the real T2 `why` text: T2 rewords its refusal and the gate's world still
  speaks the old words. Guard: the world uses the exact phrase `open_registration_needs` parses
  ("cost dial ABSENT" … "for '<inst>'"), and the live leg still reads the real store whenever it holds refusals.
- (b) One of the five instruments gets registered with a schedule effective on or before AS_OF, so it drops
  out of the world's needs and I8 reads RED. That would be a true RED about the world, and the fix is to pick
  another unregistered instrument, in its own act. AS_OF is fixed at 2026-10-12, so only a back-dated
  registration can do this.
- (c) The live leg hides a real defect. It fails only on a need that no refusal stands behind, so a need
  missing for a live refusal is not caught live. That case is caught in the world, where `got == refused`
  is exact.
- (d) UNMEASURED is mistaken for a pass. It exits 1 and prints "no verdict".

## Research, graded

Grades: A peer-reviewed; B practitioner text by someone selling something (named); C marketing or anecdote.
Outside sources were read in full text by one research leg of this session on 2026-11-30 unless marked. The
fixture sources are carried from `research/R-CL894-1-world-inputs-ask.md` section 2.2, where they were read
and quoted on 2026-11-20.

| Grade | Source | Verbatim | What it settles |
|---|---|---|---|
| A | Ball and Kupferman, "Vacuity in Testing" (Microsoft Research / Hebrew University; TAP 2008 inferred from the file name), cs.huji.ac.il/~ornak/publications/tap08.pdf, read in full | "Weak vacuity suggest that either there is strong vacuity or that more tests are needed."; "The test suite T then passes vacuously if not all transitions have been marked." | A test that passes without exercising its precondition is a vacuous pass, and the remedy is more test inputs. That is I8 with no refusal |
| A, second-hand | Beer, Ben-David, Eisner and Rodeh, FMSD 18(2) 2001, as quoted in Ball and Kupferman and in Gurfinkel and Chechik (arXiv 1002.4616) | "vacuous passes always point to a real problem in either the design or its specification or environment" | Here it points to the environment: the store. Scope: hardware designs at first verification; the 20% rate it gives does not transfer |
| A | Luo, Hariri, Eloussi and Marinov, "An Empirical Analysis of Flaky Tests", FSE 2014, read in full | "This problem arises when the tests depend on a shared state that is not properly setup or cleaned. The shared state can be either in the main memory ... or some external resource (e.g., files or databases)." | A check whose result depends on an external store's state is flaky by a named, measured cause. Scope: 161 commits, 51 Apache projects |
| spec (the pytest maintainers) | pytest docs, "About fixtures" (carried from R-CL894-1 2.2) | "In testing, a fixture provides a defined, reliable and consistent context for the tests." | A plant's world should be defined, not borrowed |
| B (Google engineers; the book is sold by O'Reilly) | *Software Engineering at Google*, ch. 13 (carried from R-CL894-1 2.2) | "A fake must have its own tests to ensure that it conforms to the API of its corresponding real implementation." | The planted T2 file is a fake, so it owes a fidelity check. Here that check is the live leg, which reads the real store with the same parser |
| C, argues the other way | Principles of Chaos Engineering, principlesofchaos.org (no author named) | "Systems behave differently depending on environment and traffic patterns." | Real data shows what fixtures miss. This is why the live leg is kept and can fail. It is a manifesto with no measurement, so nothing leans on it |
| NOT USED | Sridharan, "Testing in Production" (403); Basiri et al., IEEE Software 2016 (abstract only); Beer et al. and Kupferman and Vardi in full text (behind a login) | — | Not read in full text. No full-text A source arguing for live-state checks was found: a stated gap |

## Reconciliation

- **Code (what runs):** I8 borrowed its plant from the store. The unit test of the same function plants its
  own root.
- **Vault (what was ruled):** CL-913 is OPEN, eng. The gate's docstring promises planted worlds.
- **Research:** a vacuous pass signals a problem; shared external state makes a check flaky; a fixture should
  be defined.

All three agree. The one disagreement is the chaos text, which argues for live data. It is answered by
keeping the live leg, demoting it from the plant's source to a check that can still fail. Why the code
disagreed with its own docstring: an unbuilt intent. The gate was GREEN while the store happened to hold
refusals, so the borrowed plant was never noticed.

## Measurement on our stores

Measured on this tree and on the live tree, 2026-11-30:
- The live T2 store has 49 rows and 0 ABSENT refusals. There is no creation-needs file.
- The first record (9f8f39e2) held 5 refusals.
- HEAD 5d30b8a8 code: the eight tests in `tests/test_cl913_gate_plant_own_world.py` all fail. Their reasons:
  I8_plant_RED False on the live shape; FileNotFoundError with no T2 store; no `world` argument; no `live`
  leg; an invariant ran on absent stores; no `missing_stores`.
- After the build: 8 of 8 pass, and 47 of 47 together with `test_cell_cost`, `test_venue_fee_drift_join` and
  `test_volume_spike_exposure`.
- The whole gate, run from this tree's source against the live stores (live tree at ebb7b559, record write
  disabled): **F10 GATE GREEN: 8 of 8 invariants hold, 8 of 8 plants RED, sha1 e02a84176f2d**, the same sha1
  on a repeat run. With fresh seed 20261130 it is GREEN, sha1 3de0788c41b8.
- In wt-A3, which has no stores: "F10 GATE UNMEASURED: no verdict …", exit 1, no traceback.

**Simulation leg:** scripts/mc_f10_cost_input.py

**Simulation leg (planted run):** tests/test_cl913_gate_plant_own_world.py

The gate is the simulation: fixed seeds 20261012, 1 and 7, and fresh seed 20261130; its eight plants are RED
and its healthy route is GREEN. No figure, threshold or policy moves. Scenario coverage: the research's cases
were a vacuous pass, shared external state and a defined fixture, each with a test above. Real data diverging
from a fixture is the live leg's job.

## Break-test before adopting

- **Reused holdout:** none. There is no fitted figure.
- **Hindsight labels:** the five instruments come from the gate's first record, a fact of 2026-10-12, which
  is the gate's AS_OF. Nothing later is used.
- **Small N per cell:** five instruments plus one duplicate and one other-reason refusal is enough to exercise
  'exactly' and 'one per instrument'. The criterion is exact equality, not a rate.
- **Uncounted trials:** one build, no variants tried.
- **Cost differences:** none. The gate prices nothing new.
- **A settled ruling it re-opens:** none. No ruling on CL-913 exists, and the R24 literal is unchanged.
- **An existing module it duplicates:** `_refused_absent` repeats the gate's own former parse, moved into a
  function. `open_registration_needs` is reused, not copied. The unit test's planted-root pattern is followed.
- **Not built, named:** a `--root` argument. The stores the gate reads are bound to `REPO` constants in four
  modules (`loop_background`, `run_specifications`, `venue_fee_measure`, `mc_portfolio_risk_thresholds`).
  A partial redirect would read two trees in one verdict. The gate's run home is the live tree or a release.
  A worktree now gets a stated UNMEASURED instead of a crash.

**Agreement:** the code (8 plants RED on HEAD, GREEN after; the whole gate GREEN on the live stores, repeat
sha1 equal, fresh seed GREEN), the record (the first record GREEN with 5 refusals; the live store with 0) and
the research (vacuity points to the environment; external shared state makes a check flaky) agree that I8's
RED was the store's state and not the code. **They disagree once:** the chaos text says only real data shows
real behaviour. That is why the live leg is kept and can still fail, though it can no longer supply the plant.

RULINGS: none asked.
