# F101 / CL-346 — pre-registration (written before any code, 2026-10-20, HEAD df88136)

## The ruling being built

Ledger addendum 837 (Hussain, *"yees"*, option (a)); session named by Hussain's *"yes"* to *"Do you
approve (a), naming prod-07 for F101 and then CL-354?"*: the evidence sizer subtracts the deployed
size's per-fill fixed fee from the edge before sizing; plants, twins and a gate on the REAL sizer; the
cost-parity direction as a shadow health question; a K05 planter on a non-fx instrument.

## The mechanism, fixed now

* `evidence_sizing` takes an optional per-step fixed-fee series (`fixed_fees`, fractions, aligned with
  `returns`, each >= 0); every statistic is computed on `returns - fixed_fees`. A step the fee lands on
  that had a zero return becomes informative (a fill day that cost money is an observation). Misuse
  (length mismatch, a negative or non-finite fee) raises. With no series the sizer is byte-for-byte
  what it was. The record carries the fee total, the number of charged steps and the basis.
* T2 (`scripts/t2_live_run.py` `_budget_for`) builds the series: for each return step, the number of
  paper fills on that step's bar date (all legs of the strategy, each leg's fill weighted 1/n_legs,
  because the aggregate equity is the equal-weight mean of legs, R-CL-26) times the deployed size's FLAT
  per side, `dial_at_deployed.flat_round_trip_bps / 2` — exactly the flat part of what
  `framework_deployment.restate` adds to each paper fill. Impact is NOT netted: the ruling's words are
  the fixed fee, and impact is size-dependent and modelled (stated limit). Netting happens only where T2
  itself restates (framework in force and a deployed dial exists); elsewhere no series is passed and the
  record says so.

## Gate W-invariants (on the REAL sizer and the REAL fee-series builder), fixed now

* S1 PLANT: a seeded series whose mean gross edge per informative step is positive and whose mean net
  of the fee is negative, at or above the 30-observation floor: the sizer returns NON_POSITIVE, sized 0.
* S2 TWIN: the same series with a fee of 1e-9 per fill (negligible): status and sized fraction equal to
  the unnetted sizer's to 1e-9.
* S3 BOUNDARY: a series built so the net mean is exactly 0 at the fee (to float precision): NOT sized
  (status NON_POSITIVE); one-ulp-smaller fee... measured as: fee x (1 - 1e-6) leaves it SIZED (positive
  net edge), fee x (1 + 1e-6) leaves it NON_POSITIVE.
* S4 IDENTITY: with no series, the record equals the pre-change sizer's (a frozen copy of the old
  arithmetic) on 2,000 seeded worlds, field for field.
* S5 BUILDER: on planted state and telemetry rows, the fee series places the fee on exactly the steps
  whose bar date holds a fill, weighted 1/n_legs, and sums to fills x flat / n_legs.
* Plants that must go RED: `subtraction_removed` (the sizer ignores the series: S1 RED),
  `fee_on_wrong_step` (the builder shifts each fee one step later: S5 RED), `fee_doubled` (S3 RED).

## Health question HC.cost.fixed_fee_parity (born in shadow), fixed now

Per T2 status row whose deployed dial carries a flat component > 0: FINDING when (a) the sizer's netted
fee per fill differs from T2's restated flat per side by more than 1e-4 bps, or (b) the sizer nets
nothing although T2 restates a flat (once the row was written by a T2 run on this code — a row with no
`fixed_fee_basis` field reads UNMEASURED, never a finding), or (c) creation's registry charge
(`cell_cost.registry_cost`) at the creation notional omits the flat the registry carries at that size.
Paper is recorded, not judged: under ruling 737 condition 2 paper charges a rate and T2 restates the
flat, so paper's own figure carries no flat by design.

## K05 planter

Read first: `plant_k05` plants a family disagreement (t0_frozen vs registry), a bucket-odds cut_version
and a targeting-table row_count — none is fixed-fee parity, so a target is ADDED, not duplicated: in the
estate copy's `data/tester/t2_status.json`, a NON-FX strategy row's sizer fee is moved off T2's restated
flat (plant) or re-written at its own value (twin).

## Decision rule

Ship the sizer change only if S1-S5 are GREEN on seeds 20261020 and 7 and the fresh 1020, and all three
plants RED. If S4 fails, the change is not a no-op without fees and is reverted.
