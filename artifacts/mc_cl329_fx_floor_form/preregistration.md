# CL-329 — pre-registration (§0), written BEFORE any code change

*2026-10-19, session adaptive-apex-oneclick-prod-07, named by Hussain for CL-329 (F10's last
open row) through amos-assistant. sha1 beside it in `prereg_sha1.txt`.*

## The gap (R3)

`adaptive_apex/research/cell_cost.py` `_fx_commission_floor_bps` builds the registry's own fx
builder (`fx_cross_ibkr_interim`) with its default ADD-form keywords (0.20 bps plus USD 2.00 a
side added), while the registry itself has carried IBKR's tariff on the MINIMUM form since
CL-300 (max(USD 2.00, 0.20 bps), `cost_registry.minimum_form`, F82, db4617f), registered as
a CORRECTION (a restated past, never a fee change). Measured 2026-10-19 before any change:
the add form over-states the round trip by exactly 0.40 bps at every notional up to the
crossover (USD 1,000: 40.4 vs 40.0; USD 5,000: 8.4 vs 8.0; USD 100,000: 0.8 vs 0.4) and by
0.04 at USD 1,000,000. Two live judged rows carry the floor's text (USDJPY, NOKSGD, both
2026-10-13/14), each charged the MATCHED interim 10.03 bps with the floor not binding.

What the fix does that the pins do not require: the floor is computed by the registry's
own minimum-form move, so no commission figure is re-typed in `cell_cost` (T1b stands), and
the floor's docstring claim — IBKR's PUBLISHED commission — becomes true at every notional.

## Invariants (asserted by `scripts/mc_cl329_fx_floor_form.py`)

- **W1** for every drawn cross and notional, the creation floor equals the registry's own
  minimum-form resolution of the same builder, both legs, to 1e-9 bps.
- **W2** the floor never exceeds the registry's figure for a REGISTERED cross on its
  minimum-form version (v3) at the same notional and date on or after the restatement.
- **W3** before/after on the live judged rows that carry the floor: the charged round trip
  of every row whose matched interim exceeds the new floor is UNCHANGED; the count of rows
  where the floor binds is reported before and after.
- **W4** `cell_cost.py` carries no numeric commission literal (the T1b rule).

## Plants, each RED on its invariant

- `add_form` — the floor built on the ADD form (the defect): W1 RED (+0.40 bps), W2 RED.
- `retyped_literal` — the floor computed from a re-typed `2.00` in cell_cost: W4 RED.

Seeds: fixed 20261019 and 7 (draw which crosses and notionals); fresh 1019 once.

## Refutation clause

If any live judged row's charged cost MOVES under the fix (the floor was binding on it), the
fix still lands (it is the published figure), but the row is listed by id in the research
note and the addendum, and whether it is re-judged is raised, not decided here.
