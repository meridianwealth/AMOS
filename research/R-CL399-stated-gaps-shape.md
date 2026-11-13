# R-CL399 — a schedule's stated gaps are sentences, and a string of them was split into characters

F114-STATED-GAPS-SHAPE, row CL-399. Session A9, worktree wt-A9, 2026-11-12. Base 84ef6e465.
Claimed at build start (`tools/fold_claim.py claim`, granted: no ruling-queue row blocks it since
CL-669's ruling under addendum 1169, which made the tier order a priority and not a block).

## 1. Route (R4), the claim with its file and quote

**Claim:** `adaptive_apex/execution/cost_registry.py` declares `_ISUS_MEASURED_STATED_GAPS = (` as
eleven adjacent string literals inside parentheses with no trailing comma, so the value is ONE
`str` of 1,025 characters. `CostRegistry.resolve` runs `gaps = tuple(sch.stated_gaps) + ...` and
`restated` runs `stated_gaps=tuple(new.stated_gaps) + (gap,)`, and `tuple()` over a `str` yields
its characters.

1. **Our own cached data (step 1) answered it, and it is worse than the row said.** The row said
   readers in memory see characters. The live `data/tester/t2_status.json` carries, at
   `status/BH-ISUS-001/cost/dial/stated_gaps`, a LIST of 1,025 single characters — the T2 dial
   (`adaptive_apex/testing/cost_dial.py`, `stated_gaps=tuple(buy.stated_gaps)`, written with
   `list(self.stated_gaps)`) recorded them for a live paper strategy. The other 14 dial entries in
   that file are lists of 5 to 9 sentences. (A first grep for the split signature found nothing
   because the file is pretty-printed one element per line; read by JSON, it is there.)
2. The failing thing's own docstring: `CostSchedule.stated_gaps: tuple = ()`; every other builder
   in the module passes a tuple.
3. Provenance and its scope: the constant was written by G37 CP-FEE-FLOOR (addenda 573/574); its
   content is the four declared gaps of the measured schedule, and nothing scopes it as one string.
4. Consumers: `RegistryCostEstimate.exclusions` (the summary's EXCLUDED lines, `cost_surface.py`'s
   stated gaps, `cost_model.py`'s exclusions), `cost_dial.py` (T2's dial, persisted), and `restated`
   (the ISUS@2c correction row).
5–7 were not needed: step 1 and step 4 answered it. No contradiction between owners: every owner
   says tuple; one constant is not one.

## 2. Differential

- **(a) One missing comma in one constant.** Fixes ISUS@3 and, through `restated`, ISUS@2c.
  Separating evidence: a census over `schedules + corrections` finds no other row whose gaps are a
  `str` or carry a one-character element (measured, §6). So (a) is the whole of the CURRENT damage.
- **(b) Nothing refuses the shape.** `CostSchedule` is a plain `@dataclass` with no construction
  check, so the next builder that writes one parenthesised string repeats it silently. The only
  existing guard, `cost_schedule_config.py:227-229` ("stated_gaps must be strings"), covers rows
  loaded from the YAML config and nothing built in code. Separating evidence: `replace(row,
  stated_gaps="x")` constructs without error at 84ef6e465.
- **(c) The readers should defend themselves** (each `tuple(...)` site refuses a `str`). Rejected:
  there are at least four sites in this module and more downstream (`cost_dial`, the replay
  adapter's `live_schedule.stated_gaps + (...)`); defending each duplicates one rule four-plus
  times, and a new reader would not inherit it.

(a) is the instance and (b) is the gap. The build does both.

## 3. Gap (R3)

**Missing:** a refusal, at the one place every schedule passes through (construction, which
`dataclasses.replace` also runs), of a tuple-typed field that is not a tuple, and of a declared gap
that is not a sentence. **Today in its absence:** a `str` is accepted, every reader's `tuple()`
splits it, and the result is persisted — 1,025 characters in T2's live status.

**What the mechanism does that the check does not require:** the plant asks only that the
REGISTERED rows have tuples of sentences; the mechanism refuses the shape for every schedule ever
built — registered, restated, replaced, built in a test or by config — and for all four tuple-typed
fields (`stated_gaps`, `unmeasured_uncertainty`, `impact_profile`, `corrects`), not only the one
that failed.

## 4. Classification

Not money, not a venue order, not the universe or compliance, no §51/§46.3 amendment, no
append-only rewrite, no external send, **no new number in a decision path**: no figure, rate or
band moves; the change is to the SHAPE of a declaration. The text of ISUS's gaps is unchanged byte
for byte (§6). In the delegation interval; no ruling owed.

**The one check touched** is `tests/test_cost_registry_isus_measured.py`
`test_the_row_DECLARES_that_the_sell_side_is_unmeasured`, which reads the gaps by substring. It is
repaired as its OWN act and commit, before the build (R3: never in the same act), and the repair
reads the declared TEXT whatever its shape — `gaps` if a `str`, else `" ".join(gaps)`. Green before
the build and after it; and because the build's join reproduces the old string exactly (pinned by
digest), the four assertions read the identical 1,025 characters both times. The repair loosens
nothing.

## 5. Pre-mortem

Assume this fix failed in a month. Why?
- **A caller passes a list.** A YAML-free builder writing `stated_gaps=[...]` is now REFUSED, where
  it used to work (lists were split correctly by `tuple()`). Measured: no caller in the tree passes
  a list (`stated_gaps=[` appears once, in a YAML-row dict in `tests/test_cost_schedule_config.py`,
  which the config loader converts). Accepted: the refusal names the field and says tuple.
- **A legitimate one-character gap.** None exists (shortest registered gap measured, §6); a gap is
  a sentence by the registry's own rule ("declared rather than guessed at"). Accepted.
- **The persisted T2 record keeps the characters.** `t2_status.json` is a derived store rewritten
  by the tester each cycle; it heals when a release carrying this is adopted, not before. Stated,
  not hidden: until adoption the live store still reads characters.
- **Another dataclass with a `stated_gaps: tuple` field** (`parameter_store.py`,
  `intraday_spread_profile.py`) has the same hazard and no guard. Measured in §6 (no instance
  today), logged through the door as **CL-688** into this cluster by mechanism, and BUILT here: the
  rule moved to one shared module, `adaptive_apex/contracts/declared_gaps.py` `shape_refusal`, which
  all three classes call from `__post_init__`, each raising its own error. Three copies of one rule
  would have failed this note's own break test (§8, "an existing module it duplicates").

## 6. Research, graded, and the measurement on our stores

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Python tutorial, §5.3 Tuples and Sequences (docs.python.org, fetched 2026-11-12; the language's own documentation) | *"a tuple with one item is constructed by following a value with a comma (it is not sufficient to enclose a single value in parentheses)."* | The defect's mechanism |
| A | PEP 557, Data Classes (peps.python.org, fetched 2026-11-12) | *"none of the Data Class machinery examines the type specified in the annotation"*; data classes are not appropriate where *"value validation or conversion is required"* | Why the annotation `tuple` guarded nothing |
| A | **Against:** PEP 557's own trade-off, and the static-typing position (PEPs 484/526): leave the annotation to a static checker rather than add runtime validation | Data classes deliberately omit validators *"to achieve simplicity"* | Argues for a type checker, not `__post_init__` |

**Reconciling the source that argues the other way:** the static route is right where a checker
runs. Measured: this tree has no mypy, ruff or pyright configuration and none in its requirements,
so the annotation is read by nothing. A runtime refusal at construction is the route that runs.
And a static checker would not catch the 2c path: `tuple(str)` IS a tuple; only a check on the
ELEMENTS sees it, which no annotation `tuple` expresses.

**Measured on this tree (derived from data, at 84ef6e465):**
- `build_default_registry()`: 29 rows in `schedules`, plus the rows in `corrections`. Over
  `schedules` alone, the only non-tuple tuple-typed field is ISUS@3 `stated_gaps` (`str`, 1,025).
  That first census MISSED ISUS@2c, because corrections are a separate list (`register` appends a
  row that `corrects` anything to `_corrections`) — `row_for`'s docstring warns of exactly this. Over
  both lists: ISUS@3 (a `str`) and ISUS@2c (a tuple of 1,025 characters plus one sentence).
- 29 rows in `schedules` and 9 in `corrections`. The shortest genuine gap on any of them is 72
  characters (XAUUSD.FOREX@1), so refusing an element shorter than two characters refuses no real
  declaration.
- The sibling dataclasses with a `stated_gaps: tuple` field (`runtime/parameter_store.py`,
  `execution/intraday_spread_profile.py`) and the two constants in `runtime/regime_parameters.py`:
  every one is a tuple today. Same hazard, no instance — a leftover, logged through the door.
- `_ISUS_MEASURED_STATED_GAPS` sha256 `3957efafc1eb6eebfc764e6986a44f12ccaacdda142c0b12404cf4e13918da57`.
- `data/tester/t2_status.json`: 15 dial `stated_gaps` entries; `BH-ISUS-001`'s is a list of 1,025
  characters; the rest are lists of 5–9 sentences.
- No other live store under `data/` or `artifacts/` carries ISUS's gap text in either form (grep
  for its phrase found only three archived scratch copies of the vault and ledger).

## 7. Simulation leg

Drill step 13 does not require one (no figure, threshold or policy moves), but whether the guard
DISCRIMINATES is an empirical question, so it was measured: `scripts/mc_cl399_gap_shape.py`. Its
invariants were written with the gate before its first run and were not committed ahead of it —
stated, not hidden; nothing in it is a tuned figure.

2,000 worlds per run, each a declaration drawn from the registry's own 85 distinct gap sentences
(no invented text), built over ISUS@3 through `dataclasses.replace`, so through the shipped
`__post_init__`. Faulty shapes are the four a builder can write: F1 one joined string, F2
`tuple(str)`, F3 a list, F4 a string in one of the other three tuple fields.

| Run (seed 20261112) | I1 faulty missed | I2 healthy refused | I3 registry | Gate |
|---|---|---|---|---|
| healthy (shipped) | 0 of 2,000 | 0 | builds, ISUS@3 digest equal | GREEN |
| plant no_guard | 2,000 of 2,000 | 0 | builds | RED |
| plant type_only | 526 of 2,000 — exactly every F2 world | 0 | builds | RED |
| plant comma_dropped | 0 | 0 | does not build: "ISUS@3: stated_gaps must be a tuple, got str" | RED |

A fresh seed (20261113) reads GREEN; two runs per seed give one digest (I4). **The type_only plant
is the finding that justifies the element check:** a guard on the container alone — which is all
the annotation, or a static checker, could express — lets the 2c path through every time.

The equivalent proof that no declaration changed is the digest pin: the six sentences joined by a
space reproduce the old 1,025-character string.

## 8. Break test, before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable — no
  statistic is estimated or selected.
- Cost differences: none. No bps value on any row moves; the T2 dial's number is unchanged and its
  gaps become six readable sentences.
- A settled ruling it re-opens: none. G37's measured schedule and its four gaps stand verbatim.
- An existing module it duplicates: `cost_schedule_config.py`'s element check for YAML rows. Not
  duplicated in spirit — it guards the file route only — and left as it is; the constructor check
  is the general one the config route now also passes through.
- The check repair is a separate prior commit (f7d543d0), green on both shapes, reading identical
  text.
- Plant first, proven on the committed HEAD: `tests/test_cost_schedule_gap_shape.py` run against an
  export of f7d543d0's package reads 13 RED (every plant, for its stated reason) and 2 GREEN (both
  twins); in the built tree all 15 pass.

## 8a. CL-688, the siblings

`ParameterSet` (`runtime/parameter_store.py`) declares `stated_gaps: tuple`; `IntradaySpreadProfile`
(`execution/intraday_spread_profile.py`) declares `stated_gaps` and `non_pricing_reasons`, and its
`summary()` prints one GAP line per element — one per CHARACTER for a string. Neither checked the
shape. Both now call `shape_refusal` (the profile treats its reasons as sentences too) and raise
`ParameterSetMalformed` / `IntradayProfileMisuse`. Measured before building: no caller passes a list
or a string to either field (`PostTestRecord.stated_gaps` is a `str` by design and is not touched),
so no existing construction is refused; `tests/test_parameter_store.py` and
`tests/test_intraday_spread_profile.py` pass unchanged.

## 9. Reconciliation: code, vault, research

The code runs a `str`; the vault row (CL-399) says the gaps should be the row's four declared gaps;
the research says the comma is the language's rule and the annotation is enforced by nothing. No
document is stale; the disagreement is an unbuilt intent (the annotation states a contract nobody
enforces), and the step-1 store shows it reached a persisted record the row did not know about.

## 10. The three legs

**Agreement:** the language documentation (one item needs the comma; annotations are unchecked),
the vault row (the gaps are four declarations, not characters) and our stores (T2's live dial holds
1,025 characters for `BH-ISUS-001`) agree on the defect. They DISAGREE on its reach: the row named
in-memory readers only, and the store shows it persisted, which this note adds. The source arguing
for static typing disagrees on the remedy and is answered by measurement (no checker runs here, and
none would see the 2c path).

## 11. Rulings

None owed and none raised. No provisional.
