# R-CL957 — `scripts/mc_barclose.py` I4 draws a venue CL-62 registered

Session A8, worktree wt-A8, cluster F43-TRUSTED-PREFIX-UNENFORCED, row CL-957
(dispatched in batch B-2026-11-30, Hussain: "approved"). Written 2026-11-30.
This note is the **§46.3 repair PREDICTION**. It is committed alone, strictly
before the repair, as R-F118-1 (RATIFIED, ledger addendum 939) requires.

## 1. Route (R4)

**The claim:** the gate is wrong, not the module. File `scripts/mc_barclose.py`
line 142, `symbol = rng.choice(["000270.KO", "ABBN.SW", "7203.TSE", "D05.SG"])`,
and line 273, `symbol="000270.KO", interval="1d", calendar=CAL)`. Against that,
`adaptive_apex/data_vendors/bar_completeness.py` line 130 has `".KO": "krx"}`.

- Step 1 (our own data): this tree's runs. At HEAD 5d30b8a8 the gate reads RED,
  rc 1. Only I4 fails (`seed 20261005 world 2: returned False`, and seeds
  20261006 and 20261007 likewise), and the break test "I4 against a
  seven-year-old series" reads `I4 does not hold here`. All five plants are RED.
- Step 2 (docstring): `venue_for`'s own docstring says None is a real answer
  for every suffix without a registered calendar. Its dated history lists the
  suffixes registered since. I4's docstring says *"No calendar and no vendor
  close: the final bar is WITHHELD."* So I4 is written for an UNREGISTERED
  venue. `000270.KO` stopped being one at acc626a2.
- Step 3 (provenance and its scope): acc626a2, F43 / CL-62 BUILT as RULED (a),
  ledger note fe8a297e, *".KO maps to krx in bar_completeness.EQUITY_SUFFIX_VENUE.
  .SW, .AS, .PA, .CO and .XETRA keep addendum 768's UNDETERMINED withhold."*
  That commit moved the suite's example from `000270.KO` to `ASML.AS`
  (`tests/test_bar_completeness.py` lines 103 and 214), but not the gate's.
- **Answered at step 3.** The module behaves as ruled, and the gate's world
  still holds a symbol that the ruling moved.

## 2. Differential

- **(a) Stale world (the claim).** The builder draws a symbol that is now
  registered, so the oracle sees a correct "trusted all" answer as an I4
  breach. Evidence for it: I4 fails only on draws of `000270.KO` (on
  `acc626a2` exactly the three seeds' first `.KO` draw), and the other three
  symbols pass.
- **(b) A real permissive regression in `venue_for`** (plant P1's shape, where
  every symbol gets a venue). Evidence against it: `venue_for` returns None for
  `ABBN.SW`, `7203.TSE`, `D05.SG` and `ASML.AS`, and in the repaired world I4
  holds over 3 × 200 worlds.
- **(c) A calendar defect in the new KRX VenueCalendar,** making `.KO` trusted
  when it should not be. Evidence against it: I4's draw observes 1 to 900 days
  after the last bar, so every KRX close has passed and "trusted all" is the
  ruled answer. The KRX calendar's own tests (`tests/test_f43_krx_calendar.py`)
  own that question.

(a) is the one the evidence supports, and (b) and (c) are separated from it by
the measurements above.

## 3. Gap (R3)

**What is missing:** the gate holds its own frozen copy of what the module's
ruled table leaves UNDETERMINED, and nothing ties the two together. **What the
system does today without it:** every ruled registration of a suffix
(addendum 768 for FX, HKEX and ASX, giving CL-421; CL-62 for KRX, giving
CL-957) silently stales I4's world. The gate then reads RED in a way the
verdict cannot tell apart from plant P1, a real permissive defect, and every
promotion that selects the bar-completeness modules goes RED with no owner.

This is two acts, kept apart (R3, and addendum 939: *"a repair is never taken
in the same act as a build"*):

1. **The §46.3 repair** restores the stressor: `000270.KO` → `ASML.AS` at the
   draw and in the old-series break test. It uses the suite's own example, as
   cd93f6e2 did. The oracle is untouched.
2. **The build** adds a REPORTED world check. The gate names any I4 example
   whose suffix is a key of `EQUITY_SUFFIX_VENUE` (a ruled table) and records
   it as a stale world. The verdict formula stays byte-identical. **What it does
   that the check does not require:** it attributes the next registration's
   RED to the harness in one read of the record. It also leaves a real
   permissive `venue_for` (a suffix NOT in the table getting a venue)
   attributed to the module. A test pins both.

## 4. Classification

None of the delegation interval's stops apply. No money, venue order,
universe, compliance, §51 amendment, append-only rewrite or external send is
involved, and no new number enters a decision path (a test symbol is not a
decision figure). §46.3 is governed by R-F118-1 (RATIFIED, addendum 939).
Under R2 its disposition exists, so it is cited, not re-asked. Engineering.
`RULINGS: none`.

## 5. Pre-mortem

Assume that in a month this failed. Possible reasons:

- **`.AS` is registered next.** The repair stales again. Act 2 exists so that
  this reads as a named stale world and not as an anonymous I4 RED.
- **The world check masks a real defect.** A regression makes `venue_for`
  permissive, and the record blames the harness. This is guarded because the
  check reads the ruled TABLE, not `venue_for`'s answer, and a test plants
  exactly that permissive resolver with the table unchanged and requires that
  nothing is named stale.
- **The world check turns into a verdict gate,** so a ruled registration hides
  as GREEN. This is refused: the check is reported and never enters the
  verdict.

## 6. Research (graded, A/B/C/E per addendum 411)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Jia & Harman, "An Analysis and Survey of the Development of Mutation Testing", IEEE TSE 37(5), 2011 | An *equivalent mutant* cannot be told apart from the program by any test. Telling the two apart needs information outside the test's verdict. | After CL-62, P1 (every symbol gets a venue) and the ruled change are indistinguishable ON `000270.KO`: both give it a venue. The verdict alone cannot separate them. Attribution needs the ruled table, which is information from outside the verdict. |
| B | Meszaros, *xUnit Test Patterns*, Addison-Wesley 2007, "Conditional Test Logic" and "Fragile Fixture" smells (a practitioner book; the author sells the book and consultancy) | **Argues the other way.** Logic inside a test is a smell, because it can hide failures. A shared fixture that other changes alter is "fragile". | This shapes the build. The world check stays OUT of the verdict (no conditional pass), and the fixture symbol comes from the suite's own example, not a second invented list. |
| D | This estate, R-F118-1 (addendum 939) and cd93f6e2 / f894a722 (our own record) | A repair restores a stressor a later fold removed. There are four clauses and the prediction is committed first. | This governs act 1. |

No C source is used.

## 7. Reconciliation

- **Code** (what runs): the module maps `.KO` to krx. The gate treats `.KO` as
  unregistered.
- **Vault and ledger** (what was ruled): fe8a297e registers `.KO`, and
  addendum 768 keeps `.SW`, `.AS`, `.PA`, `.CO` and `.XETRA` withheld.
- **Research:** the equivalent-mutant point above.

Code and ruling AGREE on the module. The gate disagrees with both. **Why:** an
unbuilt intent, because CL-62 moved the suite's example by function identity
but not the gate's. The repair aligns the gate with the ruling.

## 8. Measured on this tree (derived from data: git archives of the named commits, run with `py -3.14 -I` in the scratchpad)

| Commit | Verdict | rc | I4 | Old-series break test | Plants P1-P5 |
|---|---|---|---|---|---|
| `acc626a2~1` (c855a88b) | GREEN | 0 | pass | still withheld | all RED |
| `acc626a2` (first RED) | RED | 1 | FAIL | `I4 does not hold here` | all RED |
| HEAD 5d30b8a8 | RED | 1 | FAIL (seeds 20261005 w2, 20261006 w3, 20261007 w2) | `I4 does not hold here` | all RED |
| HEAD + repair | GREEN | 0 | pass | still withheld | all RED |

The repaired record ran twice with the same sha1, 3bf9790e54b0. Against the
committed `artifacts/mc_barclose.json` (from cd93f6e2), it differs only in
`measured_on` and in the old-series world line, where `000270.KO` becomes
`ASML.AS`. The policy arm is identical to the third decimal on all three seeds.

**Simulation leg (planted run):** tests/test_cl957_barclose_world.py

The gate `scripts/mc_barclose.py` is itself the simulation (3 seeds × 200
worlds per invariant, five plants). It carries no R24 literal, so the
planted-run test is the declared leg. At this commit it pins the fault's
mechanism with a forced draw: I4 is False on registered `000270.KO` and True
on unregistered `ASML.AS`, on the same path. The repair commit adds the test
that reads the gate's OWN example list, which is RED before it and GREEN after.

**Agreement:** the three legs agree. The code (`.KO` maps to krx), the ruling
(fe8a297e registers `.KO`, and addendum 768 keeps `.AS` withheld) and the
measurement (RED only at and after acc626a2, only I4, only on `.KO` draws)
all place the fault in the gate's world, not in the module. Where the legs
DISAGREE: the research's B source (Meszaros) argues against logic in a test
harness, and act 2 adds some. That is resolved by keeping the world check out
of the verdict. It is reported, never gating.

## 9. R-F118-1's four clauses, read for this repair

1. **GREEN on the same state at the commit immediately before the first RED:**
   `acc626a2~1` is GREEN (table above). The promotion logs agree: GREEN on
   da8a7b9c 2026-11-19, RED on a323b93c 2026-11-20 (the register row's cell).
2. **The first-RED commit removed the stressor from the builder's world:**
   acc626a2's diff adds `".KO": "krx"` to `EQUITY_SUFFIX_VENUE`. `000270.KO`
   is no longer an unregistered venue, so a draw of it no longer stresses I4.
   This is a judgement read from the diff, recorded here as clause 2 requires.
3. **The oracle text is byte-identical:** only three string literals change,
   lines 142, 273 and 276. `i4_undetermined_is_conservative`'s return
   expression, `run_plants`, the break-test verdict strings and `main` are
   untouched.
4. **Every plant is still RED:** P1-P5 are all RED after the repair (table
   above).

## 10. PREDICTION (registered before the repair commit)

The repair commit changes only the three literals above and re-records
`artifacts/mc_barclose.json`. Its run will read **GREEN, rc 0**, with I1-I7
passing, P1-P5 all RED, and the old-series break test reading
`still withheld`. The record will equal the committed one except
`measured_on` and the one world line.

Act 2, the world check, follows in its own commit. Prediction for it: the
verdict is unchanged (GREEN), the record gains `world_check` with an empty
`registered_in_table`, and its test plants (`.AS` added to the table, and a
permissive `venue_for` with the table unchanged) read as stated in section 5.

## 11. Results, dated 2026-11-30 (written after each act; sections 1-10 stand as registered)

**Act 1, the repair (aae23b25), as predicted.** GREEN, rc 0. I1-I7 pass,
P1-P5 are RED, and the old-series break test reads `still withheld`. The
record differs from cd93f6e2's only in `measured_on` and the world line. The
new plant `test_every_i4_example_the_gate_draws_is_an_unregistered_venue` is
RED on the unrepaired gate (*"I4's world holds registered venues
['000270.KO']"*) and GREEN after.

**Act 2, the world check (its own commit).** The I4 list becomes the constant
`I4_UNDETERMINED`. The draw and the break-test world read it: same symbols,
same order, same RNG calls. `world_check()` runs before any plant and is
recorded as `world_check`. The verdict formula is untouched. Measured:

- Verdict GREEN, rc 0, on two runs (same sha1, 5daf1ade2959). The record
  equals act 1's plus the `world_check` key, which reads
  `registered_in_table: []`.
- Planted next ruling (`.AS` added to `EQUITY_SUFFIX_VENUE`, in process, no
  record written): I4 is false in 109 of 400 seeded worlds (about the quarter
  expected from one symbol in four), the break test reads
  `I4 does not hold here`, and `world_check` names `['ASML.AS']`. So the RED
  stays RED and is attributed in one read.
- The P1-shaped twin (`venue_for` permissive, table unchanged) leaves I4 False
  and the world check names nothing, so a real defect stays the module's.
- Tests: `tests/test_cl957_barclose_world.py`, 5 collected, 5 passed.
