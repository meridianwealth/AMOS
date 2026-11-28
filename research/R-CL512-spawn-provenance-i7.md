# R-CL512 — mc_spawn_provenance I7: the gate binds by SHAPE, the shipped path binds by RULE

Session A6, worktree wt-A6, F74-STANDING-REDS-UNOWNED, 2026-11-17. Research to station 3; nothing built.

## The claim as logged (R4 form)

`BUILD_ORDERS.md:2643`, CL-512: *"`scripts/mc_spawn_provenance.py` reads FAILED on breach I7 on every close: the
family `volatility_risk_premium` maps shape `threshold` to `threshold_macro`, which
`shape_family_map.NO_CONVENTION_FAMILIES` declares carries NO convention, so `spawn` raises `SpecSilent`"*, logged
2026-11-03 as **NEEDS A RULING** (`research/R-ASSISTANT-PRESENTATION-LIST.md:762`): author a `threshold_macro`
convention, or amend I7 by section 46.3.

Reproduced bare on this tree today (HEAD f301232f):
`I7: volatility_risk_premium: spawn raised SpecSilent: shape 'threshold' maps to 'threshold_macro', which carries NO
convention.` → `FAILED`.

## Route (R4)

1. Cached data: not needed. 2. **The failing thing's own docstring answered.** The gate says of itself
(`scripts/mc_spawn_provenance.py:4-6`): *"THE GATE. The shipped path: the loop's own `EFFECTS`, `KU_HYPS` and
`known_knowns` tables decide what each family IS, and `research.spawn.spawn` freezes the record."* Its `spawn_one`
calls `sp.spawn(..., shape=t["shape"], ...)` with **no `family=`**. `research/spawn.py:261-263` then takes map
version 1's shape-only `bind(shape)`. The shipped path does not: `scripts/loop_background.py:4236-4247` passes
`family=family` (*"F04 / CL-30 (`shape-family-map-2`): the RULE's family"*), which takes `bind_rule`, and
`shape_family_map.py:341-343` says *"Rules that carry their OWN declared convention on a shape whose canonical family
has none (`threshold` -> `threshold_macro`). Their E-fields and grid are the convention; the generic shape stays SPEC
SILENT"* with `RULE_CONVENTIONS = frozenset({"vrp_timing", "volume_spike", "aux_extreme"})`.

So the convention the row asks to be authored **already exists, per rule, since F04** (8c9cd135, a22c44f2,
2026-10-13, ledger addendum 694; the ten widened shapes ruled in addendum 665). The gate (51312e89, 2026-10-06) was
written a week before map version 2 and was never moved onto it; F05 (e23404c2, 2026-10-17) added `route=` but not
`family=`. Clause (a) applies: the gate and the loop are two owners of "the shipped path" and they disagree. That
contradiction is the finding.

## Differential

- **G1 — a convention is missing (the row's reading).** Predicts: the shipped path also refuses `threshold` rules.
  Evidence against: the live pool holds them (measured below), and `bind_rule` succeeds on all three.
- **G2 — the gate drives a stale binding (this note's reading).** Predicts: exactly the `RULE_CONVENTIONS` families
  fail under v1 and none under v2; threading `family=` turns the clean arm GREEN with no plant going GREEN. All three
  predictions measured true.
- **G3 — I7 is mis-specified.** I7 is *"NO NEW TRIALS: one trial per spawn"*; its catch-all
  `except Exception → I7` is what files a binding refusal under I7. That is a labelling weakness, not the cause: under
  G2's repair no exception is raised. Not separated further because G2 explains every observation.

## Gap (R3)

**What is missing:** the gate's drive of `spawn()` does not carry the rule's family, so it exercises map version 1
for the three rule-convention families while the loop exercises version 2. **What the system does today in its
absence:** the gate reads FAILED on every close, which every close must excuse through F74, and it tests a binding
the loop has not used since 2026-10-13. A second, independent gap was found on the way: `--plant-new-field` now
CRASHES (traceback at `scripts/mc_spawn_provenance.py:233`, `list(read(pool))`) instead of reading I6 RED, because
F98 / CL-544 (87bb1072, 2026-11-11) made `trial_registry.read` refuse a row missing a `RECORD_FIELDS` member
(*"row for 'S-MC-0001' is missing ['origin']"*). The committed artifact (dd25f057, 2026-10-22) shows that plant RED
on I6 and I7 before CL-544. So a bare `--all` run cannot complete on HEAD either.

## Classification

Not money, not a venue order, not the universe or compliance, not an append-only rewrite, not an external send, no
new number. It is a repair of an mc_ gate to its OWN declared target (the shipped path). Whether that counts as a
section 46.3 amendment of I7 is the one question for the sitting: **I7's text and criterion do not change**; only
the gate's drive moves onto the binding the shipped path uses. Held to station 3 because the row was dispatched as
ruling-blocked.

## Pre-mortem

Assume the repair failed in a month. (1) A future family lands in `RULE_CONVENTIONS` but the loop's `EFFECTS` names
it under a different rule name: `bind_rule` refuses on the two-owner contradiction, and I7 reads red again, which is
correct. (2) The repaired clean arm passes because `family=` hides a real loop-side refusal: the loop's call site
passes the same argument (`scripts/loop_background.py:4247`), but **no test pins that argument** (checked:
`tests/test_spawn_provenance.py` reads `LOOP_SRC` for origin and reference only; `tests/test_f04_shape_map.py:72`
pins `bind_rule("threshold", family="vrp_timing", ...)` but not the loop's call). The build owes that pin. (3) The reader
guard swallows a real I7 breach: the guard must report the reader's refusal as a breach of the planted invariant,
never skip it.

## Research, graded

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | DeMillo, Lipton & Sayward (1978), "Hints on test data selection", IEEE Computer 11(4) | a check is judged by the faults it kills; a mutant it cannot run tells nothing | the plants are mutants; a crashing plant (`new-field`) is a mutant not run |
| A | Papadakis et al. (2019), "Mutation testing advances", Advances in Computers 112 | an equivalent or stillborn mutant must be detected and excluded, not counted | the gate's verdict counts 5 declared plants; one cannot run on HEAD |
| A | Knight & Leveson (1986), "An experimental evaluation of the assumption of independence in multiversion programming", IEEE TSE 12(1) | **argues the other way**: a check that shares the production path shares its faults; independence has value | the gate deliberately drives the FIX (`origin_for`), not the loop's call site; repairing the binding keeps that independence for tier and citation, and shares only the binding, which is the thing under test |

No B or C source is leaned on. Decided on A: a gate whose drive diverges from the path it claims to test reports on a
path nobody runs; the contrary source is satisfied because the repair aligns only the binding argument.

## Reconciliation

- **Code** (what runs): the loop binds by rule (`family=`); the gate binds by shape. They disagree.
- **Vault / ledger** (what was ruled): addendum 665 ruled the widened shapes; addendum 694 folded map version 2 with
  per-rule conventions. Nothing ruled that `threshold_macro` needs a generic convention for these rules.
- **Research:** a mutant check must exercise the path it claims; the row's own reading pre-dated a look at the call.
- **Why they disagree:** an unbuilt intent. F04 moved the loop and the map but not this gate, and the 2026-11-03 log
  read the gate's message and stopped at it (step 2 not taken on the CALL, only on the refusal text).

## Measured on our stores (read only, the live tree, 2026-11-17)

- `data/trials/kc4_pool.jsonl` (150,837,366 bytes, mtime 2026-11-17 10:39): rows with `"family": "volume_spike"`
  **1,236**, `"aux_extreme"` **718**, `"vrp_timing"` **0**. Two of the three rule-convention families spawn live,
  which G1 cannot explain.
- `data/loop_state/bg_parked.jsonl`: **9** `vrp_timing` park rows, each `"gap": "VARIANT_CAP"` (e.g. SPUS.US: *"58
  variants spent on this instrument; MinBTL cap 23 on 1.73 holdout years"*). `vrp_timing`'s zero is the variant cap
  parking it before spawn, not a convention refusal.
- Binding every one of the gate's 27 `EFFECTS` by v1 and by v2 (`bind` / `bind_rule`, measured on this tree): v1
  refuses exactly `aux_extreme`, `volume_spike`, `volatility_risk_premium` (`vrp_timing`); v2 refuses **none**. HEAD's
  clean arm reports 24 families because those three are dropped.

## Simulation leg

`scripts/mc_spawn_provenance.py` with `family=family` threaded into `spawn_one` (a scratch copy, not committed),
seed default:
- clean: **27 families**, tier on disk known_known 7 / known_unknown 20, Faber citations 1, breaches **none**.
- `--plant-claim-mechanism`: I1, I3, I5 RED. `--plant-faber-everywhere`: I2 RED (20 Faber citations).
  `--plant-supply-tier`: I4 RED. `--plant-upgrade-tier`: I1, I3, I5 RED on stoch_rsi only.
- `--plant-new-field`: **crashes** in `trial_registry.read`, identically on HEAD (the second gap).
No plant went GREEN under the repair. The tracked artifact was restored from HEAD after each run.

## Break-test (seven items)

Reused holdout: none (no data fitted). Hindsight labels: none. Small N per cell: n/a; 27 families, all run. Uncounted
trials: the gate writes a scratch pool only (`tempfile.mkdtemp`), the live pool untouched. Cost differences: none.
**A settled ruling it re-opens:** none; it carries out addendum 694's per-rule binding and leaves R-CL-05 (I4) and
`RECORD_FIELDS` (I6) as they are. **An existing module it duplicates:** none; it changes one argument and one guard.

## Agreement

**Agreement:** code, ruling and research agree that the convention exists per rule and that the gate drives a binding
the shipped path left on 2026-10-13; they disagree only with the 2026-11-03 log's reading, which no store supports.

## Recommendation (the one ask)

CL-512 is **not** ruling-blocked on a convention. Recommended build, inside F74: (1) `spawn_one` passes
`family=family`, the docstring's measured count moved to 27 and its "shipped path" claim made true; (2) the I7 read
of the pool reports a reader refusal under a plant as that plant's breach instead of crashing, so `--all` completes
and `--plant-new-field` reads I6 RED again; (3) a RED plant (shape-only drive of a `RULE_CONVENTIONS` family), a pin that the loop's call passes `family=`, and a
GREEN twin pinned in `tests/`. No `threshold_macro` convention is authored and I7's text does not change.

## Limits

The `vrp_timing` live zero is attributed to the variant cap from 9 park rows; whether it has EVER spawned before the
cap bit was not traced. G3 (I7's catch-all label) is noted, not fixed.
