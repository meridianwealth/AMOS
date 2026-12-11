# R-CL1404: the cold-start seed keyed forex as "fx", which no patch carries, so forex was never seeded (F324 / CL-1404)

Session A11, worktree wt-A11, 2026-12-11. Handed by amos-assistant from batch B-2026-12-11. Claim
F324-COLD-START-CLASS-KEY taken at 0dc82f75 (synced before building). Found by session A6 in
research/R-FABRIC-CONTRACT-2026-12-10.md section 5.2 (a) and (e), defect 4 of section 5.3. Not ruling-held: the
defect is a spelling against an intent already ruled (P-R28), and the fix moves no ruled figure.

## Route (R4)

**The claim, file and quote.** `adaptive_apex/prospecting/cold_start.py:59` (at 0dc82f75):
*`"trend": ("crypto", "equity", "fx", "commodity"),`* and `:64` the same for `breakout`; while
`adaptive_apex/prospecting/emission.py:115` builds every forex node with *`("forex", "forex")`*, and
`universe_graph.py` `patch_id` is *`f"{self.asset_class}/{self.market}/{self.segment}"`*. So
`seeded()`'s `ev.patch_id.split("/", 1)[0]` reads `forex` and `seed_weight_for_class('forex')` is 0.0.

- **Step 1, our own cached data.** The live `data/prospecting/universe_u-2026-12-11.json` carries 76 nodes of class
  `forex` (patch `forex/global/majors`) and none of class `fx`. The live `presence_records.json` carries two
  documented rows marked `class:fx` (trend, breakout), which match no patch.
- **Step 2, the owner's docstring.** `cold_start.py`: *"trend -> every asset class"* and *"breakout (grade B) ->
  every class at HALF weight"*. The intent is every class; the key excludes one.
- **Step 3, the provenance and its scope.** The spelling `fx` is the COMPLIANCE vocabulary:
  `adaptive_apex/compliance/universe.py:6` *`AssetClass = Literal["crypto", "fx", "equity", "commodity"]`*. The
  fabric's universe graph spells it `forex`. Two owners, two spellings: by clause (a) that contradiction is the
  finding, not a question of which owner is right. The seed reads fabric patch ids, so the fabric's spelling governs
  the seed's key.
- **Answered at step 3.** Defect survives: the map's intent (every class) and its key (`fx`) disagree, and nothing
  checks a key against the classes patches carry, so the miss was silent from 2026-09-03 to today.

## Differential

1. **A spelling copied from the compliance vocabulary into a fabric-keyed map, with no check** (locus
   `cold_start.py::EFFECT_CLASS_MAP`). Evidence for: compliance/universe.py spells `fx`; every fabric node spells
   `forex`; `seed_weight_for_class('fx')` on HEAD is 1.5 and `'forex'` is 0.0.
2. **Forex was deliberately left unseeded** (a ruled non-seed, like carry). Evidence against: the docstring names
   every deliberate non-seed with its reason (carry, volatility_risk_premium) and names none for forex; trend's
   grade-A citation (Moskowitz-Ooi-Pedersen 2012) covers currency futures explicitly among its 58 instruments.
3. **The fabric's `forex` is the wrong spelling and the universe should be renamed to `fx`.** Evidence against:
   patch ids are history keys in append-only stores (`fabric_ledger.jsonl`, 3,476 forex hand-off rows on three days
   per the contract note 5.2 (a)); a rename would rewrite or orphan them.

Separating evidence: (2) predicts a stated reason for forex's exclusion; there is none. (3) is refused by the
append-only rule. (1) stands.

## Gap

Missing: a single declared vocabulary of the fabric's asset classes, and a check that a class-keyed map uses it.
Today, in its absence, a class key no patch carries reads exactly like a deliberate non-seed: the class silently
receives no prior (forex, 76 nodes, since 2026-09-03), the documented presence tier writes marker rows nobody can
join (`class:fx`), and a whole new class entering the universe (the event contract Q18 re-arms C-D13 on) is
indistinguishable from a class the seed chose to skip.

## Classification

Inside the delegation interval. No money, venue order, universe or compliance change (the universe and the screens
are untouched; `compliance/universe.py` keeps `fx`). No amendment, no append-only rewrite (the presence store is
re-written whole by `scripts/loop_fabric.py` `_presence` each run; it is not append-only). **No new number:** the
seed's figures (`SEED_FINDS_PER_EFFECT` 1.0, `SEED_LOOKS` 10.0, `GRADE_B_WEIGHT` 0.5, a priori grade E, P-R28) are
unchanged; forex now receives the 1.5 that the ruled map always named for it. The decision path's input for one
class changes, which the W6 report states.

## Pre-mortem

Assume this failed in a month: (i) a NEW class key is added to the map spelled from yet another vocabulary: it now
refuses at import, loudly, in every reader of the module, which is the intent (a misspelling is cheaper to fix than
to carry). (ii) The universe builder adds a class (a bond lane) and `ASSET_CLASSES` is not updated: the
`test_plant_the_class_vocabulary_is_what_the_universe_builder_writes` pin goes red, and `seed_coverage` names it
`unknown`. (iii) Forex's index rises mid-phase, after R-CL729-1's frozen fit: the fit is applied, never refitted, to
the seeded evidence, the same as every other class's since 09-03; and passes are never seeded, so the judged-pass
yield is untouched. (iv) The coverage is computed and nobody reads it: stated as a LEFTOVER below, because its tick
wiring sits in `scripts/run_prospecting.py`, held today by A3 (F322).

## Research

| Grade | Source | What it says | Bears on this build |
|---|---|---|---|
| A | Moskowitz, Ooi, Pedersen, "Time Series Momentum", Journal of Financial Economics 104(2), 2012 (the inventory's own trend citation, read from `research/known_knowns.py`) | Time-series momentum across 58 liquid instruments, currency futures among them. | Trend's seed applies to forex by the inventory's own source; forex is not a transfer the source fails to document. |
| B | J. Shore, "Fail Fast", IEEE Software 21(5), 2004 (practitioner column; the author sells agile consulting and books) | A program should fail at the point a bad assumption is made, not carry a silent default onward. | Shapes the import-time refusal of an unknown key. |
| C | R. Braden (ed.), RFC 1122 section 1.2.2, 1989, the robustness principle: *"Be liberal in what you accept, and conservative in what you send"* | **Argues the other way:** tolerate variant input (here: alias `fx` to `forex`). | Rejected for this map: an alias makes two spellings permanent and the presence tier writes both marker rows. RFC 9413 (Thomson and Schinazi, 2023, IAB informational) itself revisits the principle for the same reason; consensus guidance, not measurement, so it shapes and does not decide. |

**Decided on** our own measurement (D, below) and the ruled P-R28 intent; the A source fixes that forex is in the
seed's scope; B and C shape only the refusal-versus-alias choice.

**Simulation leg (planted run):** tests/test_cl1404_cold_start_class_key.py

## Reconciliation

Code (what runs): `fx` in the map, `forex` on every patch, no check. Vault/ruling (what was intended): P-R28 seeds
trend and breakout on every class; contract Q18 keeps C-D13 one-time and re-armed on a new asset class. Research:
trend's grade-A source covers currencies. They disagreed because of **an unbuilt intent** (no class vocabulary for
the fabric, so a key from the compliance vocabulary passed unchecked), not a stale document or an overturned
assumption. The estate keeps two vocabularies (`fx` in compliance and execution, `forex` in the fabric); unifying
them is not this build (it would rename patch ids in append-only stores), and the fabric's own is now declared.

## Measurement (measured on this tree)

- HEAD 0dc82f75's module, loaded from `git show`: `seed_weight_for_class('forex')` = 0.0, `('fx')` = 1.5.
- After: the live universe `universe_u-2026-12-11.json`, 1,187 nodes in 54 patches, through `seed_coverage`:
  *seeded {commodity 1.5, crypto 1.5, equity 5.5, forex 1.5}, unseeded (), unknown ()*.
- The live presence store (`presence_records.json`) documented tier: `class:equity` 6, `class:crypto` 2,
  `class:fx` 2, `class:commodity` 2; after the fix `documented_from_inventory` writes `class:forex` in place of
  `class:fx`, still 12 rows. The only reader of `class:*` rows (`bucket_admission.profiles_from_records:90`) skips
  them, so no admission figure moves.

## Simulation

None: no figure, threshold or policy moves. The seed figures are P-R28's, unchanged; the build changes which class a
ruled figure reaches. The planted run is the test file named above.

## Plants

`tests/test_cl1404_cold_start_class_key.py`: 7 plants RED on HEAD 0dc82f75 (forex weight 0.0; no
`ASSET_CLASSES`; no `check_class_keys`; `class:fx` written; no `seed_coverage`), 3 twins GREEN on HEAD (equity 5.5,
crypto 1.5, commodity 1.5 unchanged; `bond` still 0.0 and its evidence untouched; 12 documented rows). After: 10 of
10 GREEN.

## Break-test before adopting

- Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none apply (no figure is
  fitted or chosen).
- A settled ruling it re-opens: none. P-R28's figures and non-seeds (carry, volatility_risk_premium) stand.
- An existing module it duplicates: `compliance/universe.py`'s `AssetClass` is a vocabulary, but a different one
  (`fx`); reusing it would carry the defect. `ASSET_CLASSES` is the fabric's own, pinned to the builder's output.

## What the mechanism does that the check does not require (R3)

The check needs forex seeded. The build also: declares the fabric's class vocabulary once, pinned to what the
universe builder writes; refuses, at import, any class key outside it (so the next misspelling cannot be silent);
corrects the documented presence tier's marker to `class:forex`; and gives `seed_coverage`, which separates a class
deliberately unseeded from a class the vocabulary does not know, the event on which C-D13 re-arms (Q18).

**Agreement:** the code (`fx` vs `forex`), the store (76 forex nodes, 0.0 seed; two unjoinable `class:fx` rows) and
the ruling (P-R28 every class; Q18 re-arm) agree that forex was meant to be seeded and was not. They disagree only on
the vocabulary, compliance `fx` against fabric `forex`, which is recorded and not unified here.

## LEFTOVERS

- `seed_coverage` is not yet printed or recorded by the tick: its caller is `scripts/run_prospecting.py`, claimed by
  A3 for F322 today. Nothing records the seed in `fabric_ledger.jsonl` either (contract 5.2 (e), *"nothing records
  the seed"*), which is C-D13's evidence column; that recording is a separate gap, not logged here.

### Break test F324-COLD-START-CLASS-KEY#1
- attack the check's own claim :: `tests/test_cl1404_cold_start_class_key.py::test_plant_a_misspelled_class_key_is_refused_not_silently_unseeded` (a map carrying both `crypto` and `fx` refuses) and `::test_plant_coverage_names_a_class_that_enters_with_no_seed` (a class outside the vocabulary is named `unknown`, never read as a deliberate non-seed)
- include files I did not write :: the live `data/prospecting/universe_u-2026-12-11.json` (1,187 nodes, 54 patches) through `seed_coverage`: seeded commodity 1.5, crypto 1.5, equity 5.5, forex 1.5; unseeded none; unknown none
- vary the world size :: three patch ids in `tests/test_cl1404_cold_start_class_key.py` against the live universe's 54 patches in the same `seed_coverage` call; the 83-node builder pin `::test_plant_the_class_vocabulary_is_what_the_universe_builder_writes`
- try the obvious fix and show it is wrong :: two obvious fixes. Alias `fx` and `forex` both in `adaptive_apex/prospecting/cold_start.py` EFFECT_CLASS_MAP: `check_class_keys` refuses `fx`, and `presence_seeding.documented_from_inventory` would write 14 rows with two unjoinable `class:fx`. Rename the universe to `fx` in `adaptive_apex/prospecting/emission.py:115`: rewrites the patch id every forex row in `fabric_ledger.jsonl` is keyed on (append-only)
- run it where I did not write the tests :: `tests/test_prospecting_allocation.py` and `tests/test_cl718_comparator_d.py` (A-written cold-start pins): 40 passed with the new file; and the focused set over the changed paths
- reproduce on the unchanged code first :: 0dc82f75: 7 of 10 RED (the 7 plants), and its `cold_start.py` loaded from `git show 0dc82f75:adaptive_apex/prospecting/cold_start.py` reads forex 0.0, fx 1.5
- walk it on the AST, not on a string :: `adaptive_apex/prospecting/emission.py` walked with `ast`: every `asset_class=` keyword literal and the `("forex", "forex")` / `("commodities", "commodity")` pairs give {commodity, crypto, equity, forex}, a subset of `ASSET_CLASSES`
