# R-CL134 — two harness seeds taken from the salted builtin hash(), and the guard the lesson never had

*2026-10-08, session `-29`, cluster F37-SALTED-HASH-SEEDS (fault CL-134),
attached to register row L14 `CR-CHECK-CAN-ANSWER` beside its sibling CL-118.
The ledger addendum is the record; this note is the reasoning.*

## 1. The fault, re-verified (station 1)

Both seed sites read exactly as the row quotes them. Every figure below was
MEASURED on this tree on 2026-10-08.

| Claim | Measured | Verdict |
|---|---|---|
| `mc_decay_predictors.py` draws differ per process | 8 fresh stores under PYTHONHASHSEED 0–7: `subset_std` differs on **204 of 204** cells (up to 0.157); the other 8 per-cell fields are **byte-identical** to the 2026-10-02 store | HOLDS, and it reaches ONE predictor |
| `remediation_authority_sim.py` per-type multipliers differ per run | 32 interpreters (PYTHONHASHSEED 0–31): the rotten-type draw moves every figure | HOLDS |
| "How far the salt moves either recorded figure is UNMEASURED" | now measured — table below | CLOSED |
| (unstated) the row's own 0.56 is a salted number | addendum 510's headline "AUC 0.56–0.63": its LOWER bound is `subset_std`'s 0.563 | the salt carried a headline bound |
| (unstated) `len(fam)` keys a cell by its family name's LENGTH | latent on leg A (its 4 families are 11/8/17/13 long) but over the estate's 20 single families **14 share a length** (`breakout`, `dead_cat`, `lead_lag`, `ma_cross` are all 8) | a second identity defect at the same site |
| (unstated) the cache is keyed by cell, not by seed | `run_plants` skips any cached `(symbol, family)` regardless of `--seed` or scheme, so a resume silently mixes two draws | a third defect at the same site |
| (unstated) the lesson existed and was never enforced | `checker_v8_sim.py` and `fault_localisation_sim.py` both call "never hash()" *"the remediation sim's D2 lesson"* (2026-09-09) while the remediation sim itself still did it; L09's `mc_screen_core`, `mc_f25` and CL-118 repeated the defect after | the GAP (R3): five prose statements, no mechanism |
| the third site, `adaptive_apex/health/row_integrity.py:98`, is "benign: no salt can change an outcome" (-d3) | NOT strictly: the key feeds `repeated_lines` (line 122), so two DIFFERENT lines whose 64-bit hashes collide count as a repeat, and which pairs collide depends on the salt — about n²/2⁶⁵, ~3e-10 at 100,000 lines | negligible, kept, and the allowance says so rather than the stronger claim |

**What the salt did to the recorded figures** (before = the record; band =
the old code under the salts named; after = the shipped fix):

| Figure | Recorded | Salt band | After the fix |
|---|---|---|---|
| decay: `subset_std` AUC (spurious or decay vs genuine) | 0.563 | 0.517–0.635 (8) | **0.518** |
| decay: `subset_std` Spearman vs shortfall | −0.017 | **−0.105 to +0.117** (8) — the SIGN moves | −0.064 |
| decay: OLS R² of shortfall on all seven | 0.253 | 0.165–0.331 (8) | 0.311 |
| decay: the gate's own `shuffle-truth` plant | RED (0.077) | **GREEN "FIX THE HARNESS" in 1 of 8** (0.16) | RED (0.105) |
| sim: B_FULL governance incidents | 14,940 | 12,756–15,192 (32) | 14,952 |
| sim: B_DYNAMIC worst margin over A | +0.3% | +0.26% to +0.40% (32) | +0.34% |
| sim: B_FENCED worst margin over A | +3.3% | +3.13% to +3.36% (32) | +3.27% |
| sim: H39 false closures at catch 0.9 | 24.9 → 2.6 | 24.5–25.9 → 2.5–2.8 (32) | 25.6 → 2.7, damage −35.3% |
| sim: every VERDICT and direction | as ruled | **32 of 32 identical** | identical |

The salt sampled exactly the component each seed governs, so each band IS
that component's seed variance at N=8 or N=32 — the reading Bouthillier et al.
ask for (§2).

## 2. The sources (station 5)

| Grade | Source | What it says, quoted from source | How it is used |
|---|---|---|---|
| A | Python Language Reference, data model, `object.__hash__` (normative) | *"By default, the `__hash__()` values of str and bytes objects are "salted" with an unpredictable random value. Although they remain constant within an individual Python process, they are not predictable between repeated invocations of Python."* and *"Changing hash values affects the iteration order of sets."* | the defect, stated by its owner; and the sibling route the guard does NOT see (§5) |
| A | Python Library, `random.seed` (normative) | *"With version 2 (the default), a str, bytes, or bytearray object gets converted to an int and all of its bits are used."*; reproducibility: *"the same sequence should be reproducible from run to run"* when *"the compatible seeder is given the same seed"* | the sim's repair: a str seed, deterministic by the library's own guarantee |
| A | CPython `Lib/random.py` (3.14), `Random.seed` | `a = int.from_bytes(a + _sha512(a).digest())` for a str (after `a.encode()`) | the implementation behind the guarantee: the str's own bytes plus their SHA-512, no salt |
| A | NumPy docs, *Parallel random number generation* (normative for `default_rng`) | *"If these IDs are created deterministically and uniquely, then one can derive reproducible parallel PRNG streams by combining the ID and the root seed integer in a list"*; *"It is recommended to place the varying IDs before the unvarying root seed."*; and *"UNSAFE! Do not do this! worker_seed = root_seed + worker_id"* | the decay repair is numpy's own recipe; the old seed broke its precondition twice (a salted id, and `% 10**6` plus `len(fam)` are not unique) |
| A | NumPy docs, `SeedSequence` | entropy is *"{None, int, sequence[int]}"*, *"All integer values must be non-negative"* | why the cell's name is encoded as one non-negative int (measured: a 247-bit int is accepted and reproduces) |
| A | Bouthillier et al., *Accounting for Variance in Machine Learning Benchmarks*, MLSys 2021, §3 | fixing one seed means *"we are conditioning the distribution of R̂e on some arbitrary ξ"*; robust comparison *"would require multiple training of the full learning pipelines, including ... random seeding"* | **the source that argues the other way**: a deterministic seed makes one draw REPRODUCIBLE, not REPRESENTATIVE. It is why §1 reports the band beside the figure and why the thin margins are named |
| A | Crosby & Wallach, USENIX Security 2003 (quoted from source by R-CL118 §2) | the per-process key *"will not be predictable by an attacker"* | the salt is deliberate: the fix belongs in the seed, never in `PYTHONHASHSEED=0` |
| A | Sandve et al., PLoS Comput Biol 2013, Rule 6 (quoted from source by R-CL118 §2) | *"the random seed should be recorded. This allows results to be reproduced exactly"* | the rule the salted seed broke: there was no seed to record |

**CITED AND NOT QUOTED, shaping nothing:** Matsumoto et al., *Common defects
in initialization of pseudorandom number generators*, ACM TOMACS 2007 — the
fetch returned the author's CV, not the paper. NumPy's warning above carries
the same point from a source that WAS read. No B or C source was used.

## 3. Reconciled, and the proposal that beat the row's

**The code** seeded from `hash()`, and its own docstrings said
"DETERMINISM: one seed" and "Reproduce on Hussain's machine". **The vault**
(the CL-134 row) proposed *"a stable digest of the same inputs (as
`shape_hunt.py` does with sha256)"*. **The research** says a stream's id must
be deterministic AND unique (NumPy), that the stdlib already guarantees a str
seed (Python docs), and that one reproducible draw is still one draw
(Bouthillier). They disagree only in degree: the row's digest works, but
NumPy's precondition is uniqueness, and a truncated digest needs a width
argued; the name needs none.

Four candidate repairs, each break-tested:

1. **`PYTHONHASHSEED=0`.** REFUSED — re-opens Crosby & Wallach, changes set
   order everywhere, and is an environment the next session forgets.
2. **The row's sha256 digest, as `shape_hunt.look_seed`.** Works; adopted
   NOWHERE here because both sites have a better native route, and calling
   `shape_hunt` from a design sim would couple a sim's figures to a research
   module's version.
3. **ADOPTED for the sim: `random.Random("types|{seed}")`.** The library's
   own guaranteed str seeder (SHA-512 inside, per CPython), a str so the
   stream cannot meet the world's own `random.Random(seed)`.
4. **ADOPTED for the decay gate: name the cell.** `[int(UTF-8 of
   "{sym}|{fam}"), seed]` — NumPy's list recipe with the varying id first,
   injective BY CONSTRUCTION (UTF-8 is injective, a name never leads with a
   NUL, the separator is refused), the family's NAME in place of its length,
   no hash and no width to argue.

**What the mechanism does that the check does not require (R3).** The check
is "the same figure in a fresh interpreter". The build also: (a) keys a cell
by its family's name, closing the `len(fam)` collision that 14 of 20 families
would hit; (b) records `seed` and `seed_scheme` on every store row and REFUSES
a resume that would mix two draws, which no figure check would notice; (c)
puts the lesson five docstrings could not enforce into
`adaptive_apex/governance/salted_hash_scan.py` — every builtin `hash()` call
under `adaptive_apex/`, `scripts/` and `tools/` must carry a stated reason or
the suite fails; (d) reports each recorded figure's seed band beside it.

**Doubled down, honestly:** the CL-118 precedent fixed an instance and logged
the siblings; the siblings then had to be found by a grep. The guard turns
"grep for `hash(`" into a test that runs on every suite, keyed on the call's
text so an edit to an allowed call has to be argued again.

**Dropped, honestly:** I meant to re-derive the H38b figures for the
B_COMBINED arm (`+0.5%`, `−0.7%`, `+0.3%`). Addendum 219 produced them with a
driver over `run_world` that is NOT in the repo, and the adversarial and
rotten worlds change module constants nobody recorded. Rebuilding that driver
from prose would be a guess presented as a reproduction, so those figures are
reported as NOT re-derivable rather than re-run.

## 4. The simulation and the end-to-end (station 6)

`scripts/mc_cl134_salted_seeds.py`, R-24 declared (fixed salts 7 and 11, fresh
the run day's ordinal, plus `random`). Record `artifacts/mc_cl134_salted_seeds.json`:
**GREEN: 8 of 8 invariants GREEN, 7 of 7 plants RED (7 ran)**, and the gate
run twice wrote a **byte-identical** record.

- I1: the shipped decay seed over all **204** plant cells and the shipped sim
  seed over all **200** worlds give 1 digest in 4 interpreters.
- I2: **1,560** symbol × family cells (the plant symbols × the estate's 20
  families), 0 duplicate keys; the `len(fam)` plant: **702** duplicates.
- I3: the guard over the real tree — 5 calls, 0 unexplained, 0 stale; a
  planted seed and an edited allowed call are both seen; the word in a
  comment or docstring is not.
- I4: `read_store` refuses a mixed store and accepts its own; the legacy
  resume accepts the mix.
- I5: the REAL `cell_predictors` on 6 cells and the sim's whole `__main__`
  are byte-identical under two salts; the old seed through `cell_predictors`
  is not.

END-TO-END AT FULL SCALE: leg A's 204 cells re-run under PYTHONHASHSEED 7
into `data/plants/decay_predictors_cl134_20261008.jsonl` and under 11 into a
scratch store — **byte-identical stores**; the sim's `__main__` under 7 and
`random` — **byte-identical output**, saved as
`artifacts/remediation_authority_sim_cl134.txt`. The re-scored artifacts are
`artifacts/mc_decay_predictors_cl134.json` and
`artifacts/mc_decay_predictors_plant_shuffle_cl134.json`; the 2026-10-02 ones
are untouched as 510's record.

## 5. The adoption checks

- **Reused holdout / hindsight labels:** none. The dev/holdout split, the
  sealed truth and its sha256 check are untouched; labels are read only at
  `score`, as before.
- **Small N per cell:** unchanged — 30 subset draws per cell, 200 worlds, as
  before. The bands in §1 are N=8 (decay) and N=32 (sim) and are stated so.
- **Uncounted trials:** the draw scheme was FIXED before the re-run and run
  once; no scheme was tried and discarded. The salt runs are measurements of
  the old code, not candidates.
- **Cost differences:** none; `lb.DEFAULT_COST` is unchanged and not in any key.
- **A settled ruling it re-opens:** none. H38a/H38b (addendum 219) rest on
  DIRECTIONS, and 32 of 32 salts and the fix keep every one. Addendum 510's
  conclusion (decay unmeasurable per strategy; the predictors marginal) is
  unchanged and if anything strengthened: `subset_std` reads at chance in
  every draw.
- **An existing module it duplicates:** `capability_inventory --check` for
  stable_seed, derive_seed, seed_from, digest_seed returned nothing; three
  inline idioms exist (`shape_hunt.look_seed`, `health/scheduler.py`,
  `composition_wire.seed_for`), none shared, none a guard.
  `tests/test_determinism_harness.py` scans the replay path and alpha models
  for wall-clock and unseeded tokens — a different class at a different scope,
  and a ported harness this fold does not touch.

**What the guard does NOT see**, carried in its own docstring: `h = hash;
h(x)`, the salted iteration order of a set of str (no call at all), `id()` and
`os.getpid()`. Those are other routes to the same defect, not claimed.

## 6. Found and NOT fixed here

- **CL-136, cluster F39-SHUFFLE-PLANT-BAR** (logged through the F27 door):
  the decay gate's `shuffle-truth` plant judges ONE shuffle against a 0.12 bar
  that the null clears **319 times in 1,000** (median largest deviation
  0.103). The salt exposed it — one interpreter in eight read the plant GREEN.
  A CHECK repair, so not in this act (R3).
- The H38b B_COMBINED figures are not re-derivable from the repo (§3).
- `run_real` (leg B) shares one `default_rng(1)` across the 14 real cells in
  list order: deterministic, so outside this fault, but a cell's draw depends
  on the cells before it. Not changed: it moves a recorded figure for no
  defect.

**Agreement:** the three legs agree. The code measurement shows the salt
reached exactly one predictor and one multiplier stream and moved figures but
no verdict; the research says the repair is a deterministic, unique id with
the stdlib's or NumPy's own seeder, never a disabled salt; the simulation
shows the shipped seeds identical across 4 interpreters and every plant RED.
They disagree only with the row's remedy in degree — a digest works where a
name is exact — and with the bare idea that determinism is enough, which
Bouthillier answers: the band is reported beside the figure.
