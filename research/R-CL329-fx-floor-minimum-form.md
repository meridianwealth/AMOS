# R-CL329 — creation's fx commission floor on the registry's MINIMUM form (F10, CL-329)

*2026-10-19, session adaptive-apex-oneclick-prod-07, named by Hussain for CL-329 through
amos-assistant ("yes"). Pre-registration `artifacts/mc_cl329_fx_floor_form/preregistration.md`,
sha1 `c51192bf6ce29e0408ca8c3c7e3a1a07e818ad2e`, hashed before any change. prod-e0's hand-over
notes (its F82 fold, which logged the row) were station 1's starting point and every figure
in them was re-measured here.*

## 1. Route (R4)

- **Claim:** creation's fx commission floor over-states IBKR's published tariff.
- **Read at:** `adaptive_apex/research/cell_cost.py` `_fx_commission_floor_bps` — *"IBKR's
  published fx commission, both legs, at the notional — computed by the registry's OWN fx
  builder on a scratch registry, spread set to zero"*, building
  `fx_cross_ibkr_interim(symbol, 0.0, ...)` with the builder's defaults `commission_bps=0.20,
  commission_flat_usd=2.00` — the ADD form. The registry's own words on the two forms
  (`cost_registry.minimum_form`): *"`s` with its per-order USD figure moved from the flat ADD
  (`commission_flat_usd`) to the FLOOR (`commission_min_usd`) ... the one move CL-300 makes"*,
  and the builder's: *"IBKR's published figure is one or the other"*.
- **Step 1, our own data:** measured 2026-10-19 before the change, the add form reads 40.4 /
  16.4 / 8.4 / 4.4 / 2.4 / 0.8 / 0.44 bps a round trip at USD 1,000 / 2,500 / 5,000 / 10,000 /
  20,000 / 100,000 / 1,000,000 against the minimum form's 40.0 / 16.0 / 8.0 / 4.0 / 2.0 / 0.4 /
  0.40 — an over-statement of exactly 0.40 bps (twice the 0.20 bps rate) wherever the USD 2.00
  minimum binds, and 0.04 above the crossover.
- **Step 3, provenance and scope:** the figure's provenance is the registry's fx builder
  (addendum 266: *"0.2bps + USD2 min commission (IBKR published tier)"*). The scope of the
  CORRECTION is the registry's: CL-300 restated every open fx row's v2 range onto the
  minimum form (`tests/test_cl300_fx_minimum_floor.py`: *"version_2s_range_is_RESTATED_for_a
  _lookup_that_knows"*, *"the_three_steps_are_declared_CORRECTIONS"*). Creation's floor is a
  second owner of the same tariff and did not move — clause (a): the contradiction is the
  finding.
- **Step 4, consumers:** `kind_interim` (the fx class interim's floor), `block_round_trip`
  (the carry of a measured fx block to the creation notional: the floor is subtracted at the
  measured size and added back at the new one, so the 0.40 cancels in the carry unless the
  spread part is clipped at zero) and `_prepare`'s unregistered-fx charge.
- **Step 5, the store:** `data/loop_state/bg_failures.jsonl` holds two judged rows whose cost
  basis carries the floor's text (USDJPY 2026-10-14, NOKSGD 2026-10-13); each was charged the
  matched interim 10.03 bps with the 8.40 floor NOT binding.

## 2. Differential

- **A — the floor should follow the registry's bitemporal reading** (add form before
  2026-10-19, minimum form after). Against: CL-300 is registered as a CORRECTION, a restated
  past, not a fee change (addendum 677's rule); IBKR's tariff was always a minimum, and the
  add form was the estate's mis-reading. A date-split floor would re-create the defect for
  every replay dated before the restatement.
- **B — the floor is the minimum form at every date** (chosen). For: the correction shape;
  the floor's own docstring ("published"); no figure is re-typed, because `minimum_form`
  moves the builder's own USD figure. The conversion leg (`_fx_conversion_round_trip_bps`)
  already does exactly this, in the same module.
- **C — leave it: the error is conservative.** Against: a floor that over-states is not the
  bound its docstring claims, and R4 (c) says a declared gap bounds no error; the three pins
  of 8.4 would go on asserting the wrong tariff as a check.

## 3. Gap (R3)

Missing: the minimum-form move on the creation floor. Today: 0.40 bps over-stated wherever
the floor is read. What the mechanism does that the check does not require: it keeps the
floor equal to the registry's figure by CONSTRUCTION (the same builder, the same move) rather
than by a pinned number, so a future tariff change in the builder moves both at once (R-002).

## 4. Classification

A cost figure in a decision path moves (8.4 → 8.0 bps on the fx floor). HALT class 7 asks
whether a decision path newly reads a number: here the number is the registry's existing one
(F82 / CL-300, ruled and landed), read by a second owner that lagged it — no NEW number, and
the direction is the one the registry already took. Measured on the live store, no judged
cell's charge moves (§7). Not a HALT; said here so a reader can disagree.

## 5. Pre-mortem

"In a month this failed because": (a) a replay dated before 2026-10-19 charged 8.0 where the
judge of the day charged 8.4 — true by design (a correction restates the past), and the 0.40
is in the permissive direction by 0.4 bps on a 10 bps charge; (b) someone re-types 2.00 in
cell_cost to "fix" a cross that is not an IBKR cross — T1b refuses the literal and the gate's
`retyped_literal` plant is RED; (c) the carry in `block_round_trip` clips a negative spread
part to zero after the floor moves — the floor is subtracted and added at the same form, so
the difference between measured sizes is unchanged.

## 6. Research (graded, both ways)

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | the registry's own record of IBKR's spot-fx tariff — `cost_registry.fx_cross_ibkr_interim` and addendum 266, R1-provenanced "IBKR published tier" (0.20 bps, USD 2.00 minimum per order); the IBKR pricing pages returned 403 on 2026-10-19 to this session and are CITED AND NOT QUOTED here | the per-order USD figure is a MINIMUM, not an add | **for** the minimum form |
| A | Kleppmann 2017, derived data (graded in R-CL307) | one system of record | **for** computing the floor FROM the registry's move rather than a second constant |
| A | Chen & Velikov 2023 (graded in R-F81) — **argues the other way**: spreads and fees are a lower bound and selection drifts into the tail, so an over-stated cost is the safe direction | a 0.40 bps pad is "safe" | **shapes**: the pad was not a declared margin but a mis-reading presented as the published figure; a margin, if wanted, is a ruling with its own number (CL-300 kept none) |
| D | §7 | the add form over-states by exactly 0.40 bps up to the crossover; no live judged charge moves | for the fix as made |

**Agreement:** the legs agree; the contrary leg changes the wording (a floor is the published
figure; a margin is a separate, declared act), not the decision.

## 7. Measured on our stores (the gate, `scripts/mc_cl329_fx_floor_form.py`)

BEFORE (record `before_gate_seed20261019.json`): W1 RED — every drawn cross and notional
reads +0.40 bps over the minimum form (0.04 at USD 1,000,000); W2 GREEN (the add-form floor is
still below a registered cross's full figure, which carries its spread); W3 GREEN — 2 live
rows, the floor binding on 0 of them before and after, 0 charges move; W4 GREEN.

AFTER (records `gate_seed20261019.json`, `gate_seed7.json`, `gate_seed1019.json`): W1–W4
GREEN on all three seeds. Plants: `add_form` W1 RED on both fixed seeds (W2 stays GREEN — the
add-form floor is still under a registered cross's full figure, which carries its spread, so
W2 is a bound and not a detector of this defect; said, not re-cut); `retyped_literal` W4 RED
on both.

**The pins.** Of the three in `tests/test_cell_cost.py` that read 8.4, TWO are re-pointed to
8.0 with a comment naming this row (lines 92 and 206: the fx interim's floor and the
unregistered-fx charge), because they encoded the defect — a check that pins the wrong
tariff is a check that was wrong (R3's repair route, taken as its own named act inside the
fold, the old values kept in the comments). **The third (line 125, the carry of a measured
block to the creation notional) is NOT re-pointed, and the first re-point of it was wrong and
is disclosed:** the carry subtracts the floor at the measured size and adds it at the new
one, and the form's 0.40 cancels between two sizes below the crossover, so the carried total
is the same 11.623 bps under both forms. The fixture block was MEASURED under the add form
(its 43.623 embeds commission 40.40), so the minimum-form floor reads its spread part as
3.623 where the add form read 3.223 — the attribution moves, the total does not. The pin now
asserts both decompositions. A plant (`add_form`) and twin (the registry's own minimum-form
resolution at five notionals) are added beside them.

**What this says about the published fx blocks:** a venue-measured block's commission part
is resolved from the registry at the coverage read (`cost_coverage.coverage_for` resolves
both legs), so live blocks read the minimum form since F82; only a FROZEN block, like the
test's fixture, embeds the add form. Above the crossover the two forms' difference is not
constant (0.04 at USD 1,000,000), so a frozen block measured there and carried below it would
move by up to 0.36 bps — no such block exists in the live store (every fx block is at the
coverage grid's sizes, all below the crossover).

## 8. Limits

- The floor is the minimum form at EVERY date, including replays dated before 2026-10-19,
  by the correction's own rule; a reader who wants the add form "as judged on the day" must
  take it from the judged row's recorded `cost` block, which is unchanged.
- Only two live judged rows carried the floor's text, and on neither did it bind; the
  measured effect on live cells is zero. The effect on the FOUR fx paper strategies' equity
  (the paper engine's fx legs) is CL-332 / F95, not this row.
