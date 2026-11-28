# R-CL118 — the counterfactual re-judge's spawn ids, and its row order

*2026-10-07, session `-d3`, cluster F31-REJUDGE-SPAWN-IDS (fault CL-118),
attached to register row L14 as its open item (c). The ledger addendum is the
record; this note is the reasoning.*

## 1. The fault, re-verified (station 1)

`scripts/counterfactual_cost_rejudge.py` `_one_cell_judged` read:

    sid = f"CF-{tag}-{os.getpid()}-{abs(hash(cell)) % 10**8:08d}"

Two of the row's claims, MEASURED on our own stores, and one it did not make:

| Claim | Measured 2026-10-07 | Verdict |
|---|---|---|
| identical re-runs write different ids | `val2` and `rt33_full` (both run_on 2026-09-17, 33 bps, no sample seed) share **23** judged cells: **0 of 23** carry the same `strategy_id` | HOLDS |
| "no pass rate moves" | the same 23 cells: **23 of 23** identical on `final_pass`, `judgement`, `kc4_spa_p`, `g2_creation_score`, `g1_state`, `effective_trials` | HOLDS on 23 |
| (unstated) a collision could move a cell to `errors` | two cells in one worker hashing equal mod 10^8 raise `already registered` in `spawn`'s `register`, caught as `errors`. At `rt33_full`'s ~40 spawns a worker the chance is ~8e-6 a worker; **0 errors** in every recorded run | real, negligible |
| (unstated) the rows cannot be diffed line by line either | `pool.imap_unordered` writes `rows.jsonl` in FINISHING order | HOLDS — same mechanism, same file |

Every consumer of the id was read before deciding the id could change: the
batch `BG-{sid}` and the KC4/SPA candidate label (the SPA's pool keys are
`k=v` strings, so the name cannot meet them); `simplicity_for_row` returns
early for a scalar instrument and writes nothing; `initialise_f25` writes an
in-memory per-process ledger; `_forward_regime().get(sid)` reads the
sandboxed (empty) store. **None persists the id across runs**, so a stable id
cannot turn a random-id miss into a cross-run hit. The one hard constraint is
`adaptive_apex/research/pool_witness.py`'s `RUN_MARKER`, the `CF-` token by
which CL-88 attributes a leaked row: the new id must keep it.

## 2. The sources (station 5)

| Grade | Source | What it says, quoted from source | How it is used |
|---|---|---|---|
| A | Python Language Reference, data model, `object.__hash__` (normative) | str and bytes hashes are *"salted with an unpredictable random value. Although they remain constant within an individual Python process, they are not predictable between repeated invocations of Python."* | the defect, stated by its owner |
| A | Python docs, `PYTHONHASHSEED` (normative) | its purpose is *"to allow repeatable hashing ... or to allow a cluster of python processes to share hash values. ... Specifying the value 0 will disable hash randomization."* | the tempting alternative — see §3 |
| A | Crosby & Wallach, *Denial of Service via Algorithmic Complexity Attacks*, USENIX Security 2003, §5.1 p.40 | the key *"chosen randomly when the program is initialized, will not be predictable by an attacker"* | **the source that argues the other way**: the salt is deliberate, so the fix belongs in the id, not in disabling the salt |
| A | PEP 456 (accepted), Heimes 2013 | *"Only a proper cryptographic hash function prevents the extraction of secret randomization keys."* | the salt is a security property of the interpreter, kept |
| A | Lamb & Zacchiroli, *Reproducible Builds*, IEEE Software 39(2) 2022, Def. 1 and p.3, p.5 | reproducible = *"every build produces bit-for-bit identical artifacts"*; non-determinism when output *"is derived in any way from the state of a pseudorandom number generator or the arbitrary order of process scheduling"*; remedy: *"sorting the results of hash iterations and parallelized tasks before generating output"* | names BOTH halves of this fault — the salted id and the scheduling-ordered rows — and the remedy for the second |
| A | Sandve et al., *Ten Simple Rules for Reproducible Computational Research*, PLoS Comput Biol 2013, Rule 6 | *"the random seed should be recorded. This allows results to be reproduced exactly"* | the rule the old id broke: its randomness had no seed to record |
| A | Dolstra, de Jonge & Visser, *Nix*, LISA 2004, p.6 | names *"computed by hashing all inputs ... two store objects can only differ if the inputs ... differ"* | identity derived from inputs; see §3 for why a hash is not needed here |
| A | RFC 9562 (UUIDs, 2024) §6.5, §6.7 | name-based ids *"generated at different times from the same name ... MUST be equal"*; implementations *"should weigh the consequences of UUID collisions"* | the counter-view — random ids need no coordination — and why it does not apply: §3 |
| A | NIST SP 800-107 Rev.1 §5.1 | truncating a digest to λ bits reduces collision resistance *"from L/2 to λ/2"* | why the row's `sha256` repair needs a stated width, and why a name needs none |

No B or C source was needed or used. One claim the research agent was asked
for — that spawned processes receive their own salt — is **CITED AND NOT
QUOTED**: it is not in the Python docs, and it shapes nothing here (the
measurement in §4 shows the behaviour directly).

## 3. Reconciled, and the proposal that beat the row's

**The code** ran a pid plus a salted hash. **The vault** (the CL-118 row)
proposed *"a stable digest of the cell (e.g. sha256 of its repr)"*. **The
research** says identity should be a function of the inputs (Nix, RFC 9562
§6.5), the salt is deliberate and must not be switched off (Crosby & Wallach,
PEP 456), and parallel results must be ordered before output (Lamb &
Zacchiroli).

Four candidate repairs, each break-tested:

1. **`PYTHONHASHSEED=0` in the workers.** REFUSED. It re-opens what Crosby &
   Wallach and PEP 456 closed, it changes set and dict iteration in every
   worker (a new behaviour difference between the sandbox and the loop it
   imitates), and it fixes nothing about the pid.
2. **A per-run counter, as the live loop does (`S-BG-NNNN`).** REFUSED. The
   live loop is single-process, so its counter is deterministic; here the
   cells reach workers in scheduling order, so a counter would be exactly the
   *"arbitrary order of process scheduling"* Lamb & Zacchiroli name.
3. **The row's remedy, a truncated digest.** Works, but carries a collision
   probability that must be argued from a width (NIST SP 800-107), and is
   unreadable: a reader cannot tell from `CF-…-3fa9c1d2e4b0` which cell it is.
4. **ADOPTED: name the cell.** `CF-{tag}-{instrument}|{effect}|{interval}`.
   Injective BY CONSTRUCTION — the candidate set is a set of distinct tuples,
   and `spawn_id` refuses a field containing the separator — so there is no
   probability to argue at all; it is RFC 9562 §6.5's name-based rule with the
   name kept legible; it keeps the `CF-` marker; and it joins across tags on
   the cell part, so the same cell at 20 and 33 bps can be compared by id.

**What the mechanism does that the check does not require (R3):** the check
asks for identical ids on identical re-runs. The named id also makes a row
self-describing, makes the run's ids joinable ACROSS cost points, removes the
collision path into `errors`, and the ordered hand-back makes `rows.jsonl`
diffable line by line — which the F19 precedent (a byte-identical no-op proof)
needs from any harness it reuses.

**One improvement I dropped, honestly:** I first meant to put the worker's
scratch-pool file name on each row, to keep the pointer the pid used to give.
Break-testing it showed WHICH worker takes a cell is itself scheduling, so the
field would have made two identical runs' rows differ — re-introducing the
defect. A trial is found by its id across the run's scratch pools instead.

## 4. The simulation and the end-to-end (station 6)

`scripts/mc_cl118_rejudge_ids.py`, R-24 declared. Over the **2,691** real
candidate cells at 20 bps (the weekly grid's cheapest point, the largest set),
and seeds 7, 11 and the run day's ordinal:

- I1 cross-process: the shipped ids are identical in **4** interpreters under
  PYTHONHASHSEED 7, 11, the run day and `random`.
- I2 injective: **5,382** spawn and respawn ids, **0** duplicates.
- I3 marker: **0** of 8,073 ids or batch ids unattributable by the witness.
- I4 order: a real Pool whose tasks finish in reverse returns them in order.
- **6 of 6 plants RED** (6 ran): salted+pid (4 distinct digests in 4
  interpreters), **salted alone without the pid** (the salt by itself breaks
  it), a two-hex-character digest (4,870 duplicates), the interval dropped
  (1,794 duplicates — 1d and 1h of one rule would share an id), no marker,
  and `imap_unordered`.
- The gate run twice: records **byte-identical**.

END-TO-END ON THE REAL RUNNER, measured 2026-10-07: two runs of the real
`rejudge` at 20 bps, same tag, sample seed 7, 16 cells on 16 workers, fresh
scratch each time. **`rows.jsonl` byte-identical** across the two runs (10
judged rows; tally toll 3, pilot refused 1, pilot killed 2, judged 10, final
pass 0, errors 0), the summary identical but for `elapsed_s`, and the
isolation proof held on every worker. Respawned cells carry `…|1hR`, distinct
from every base id. The e2e tag's folder was removed after the run, so the
weekly reader never sees it. **Its scope, stated:** the judge reads the live
held book and the forward regime weights at run time (reads, never writes),
so two runs are identical only while those stores are unchanged. Across this
pair nothing they feed moved: the rows are byte-identical (inferred from the
rows, not read from the stores). That is an INPUT, like the cached bars, not a
non-determinism in the runner.

## 5. The adoption checks

- **Reused holdout / hindsight labels:** none — the change names trials; it
  touches no data window and no label.
- **Small N per cell / uncounted trials:** the scratch pools are never
  counted (CL-88); the number of spawns per cell is unchanged.
- **Cost differences:** none; the cost is a run input, not in the id.
- **A settled ruling it re-opens:** none. Build-order ruling R-15 (fix the
  harness side, never the loop) is kept: `scripts/loop_background.py` is not
  edited.
- **An existing module it duplicates:** `tools/capability_inventory.py
  --check` for stable_id, content_id, trial_id_for, cell_id and
  deterministic_id returned nothing; `adaptive_apex/research/shape_hunt.py`
  hand-rolls a sha256 seed inline, which is the estate's idiom for SEEDS — an
  id needs no hash, so there is nothing to share.

## 6. Found and NOT fixed here

Each is its own mechanism, so each was LOGGED through the F27 intake door
(`tools/log_fault.py`), which issued the id: **CL-134** (cluster
F37-SALTED-HASH-SEEDS) and **CL-135** (cluster F38-REJUDGE-DIAL-RACE). Both
are OPEN; neither is fixed in this act.

1. **The same salted-`hash()` mechanism at two more sites**, MEASURED by a
   grep of every builtin `hash(` call under `adaptive_apex/`, `scripts/` and
   `tools/`: `scripts/mc_decay_predictors.py:130`
   (`np.random.default_rng([seed, hash(sym) % 10 ** 6, len(fam)])`) seeds the
   draws of addendum 510's decay-predictor gate per process, and
   `adaptive_apex/research/design_sims/remediation_authority_sim.py:145`
   (`random.Random(hash(("types", seed)) & 0xffffffff)`) seeds the per-type
   multipliers of the design simulation addendum 219 reproduced before landing
   the v8 checker's fold-in (it matched DIRECTIONS and ORDERINGS, which a salt
   may not move; its exact figures cannot be reproduced from a fresh
   interpreter, and how far a salt moves them is UNMEASURED). `adaptive_apex/health/row_integrity.py:98` is the one
   other site, and it is BENIGN: an in-process dedupe key whose outcome no
   salt can change.
2. **A scheduling race in the sandbox's learned dial.** Every worker of a
   re-judge run shares one scratch `bg_regime_dials.json`, and
   `_class_dial_measure` fixes a class's dial on whichever instrument reaches
   the judge FIRST — scheduling, not data. MEASURED today: the dial is **0.0
   on all 626** candidate instrument-intervals (1d 136, 1h 134, 4h 148, 8h
   125, 15m 83), so the race moves **no** verdict now — consistent with
   addendum 623, which found the median lag is zero and rejects nothing. It
   becomes live the day a dial that varies by instrument decides a door while
   still measured on a class's first arrival.

**Agreement:** the three legs agree. The normative sources say the old id
could not repeat across interpreters; our own stores measured it not repeating
(0 of 23) while the verdicts did (23 of 23); and the simulation shows the
named id repeating in every interpreter and every plant of the old shape
failing. Where the vault's proposed digest and the research differ — a digest
needs a width argued from NIST's bound, a name needs none — the name was
taken.
