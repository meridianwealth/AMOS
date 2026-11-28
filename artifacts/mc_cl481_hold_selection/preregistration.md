# Pre-registration — `scripts/mc_cl481_hold_selection.py` (F15 / CL-481)

Session adaptive-apex-oneclick-prod-8a, 2026-11-02.

**Disclosure of order, stated rather than hidden.** The gate's code was drafted and exercised on SCRATCH runs
(60 worlds, in an export of HEAD with no live stores) before this file was frozen. Those runs are why I2 now
requires its twin to be EXERCISED: the first scratch run counted point-in-time hold rows only after the fact (19
to 26 per seed). The decisive runs are the 300-world runs on the live tree, after this file's hash was recorded.
Nothing below was changed after a decisive run.

## What the gate decides

That the MECHANISM does what R-CL481-1 says, on worlds where the answer is known:
a single-name `buy_and_hold` pass whose instrument entered the universe after its holdout began is HELD from
nomination, its twin admitted on or before the holdout is not, and nothing else is touched. What a hold pass is
WORTH is not this gate's question. It was measured on real point-in-time data by the two pre-registered
measurements archived under `artifacts/cl481_pit_hold/` (`forward/` and `pit_hold/`).

## Worlds (fixed)

Per world, from `random.Random(seed)`: 5–25 instruments; 1–6 universe snapshots dated in 2026–2027, each
carrying each instrument with probability 0.6; half the instruments carry a research symbol beside the venue
symbol; 10–40 pass rows over four families (`buy_and_hold`, `ma_crossover`, `stretch_reversion`, `breakout`),
each row's instrument the venue or the research symbol, its holdout start drawn 2010–2027 (5% absent), and 10%
of hold rows baskets. **300 worlds per seed; fixed seeds 20261102, 481, 7; one fresh seed, the run day.**

## The oracle (written in the gate, independently of the module)

Held iff single-name `buy_and_hold` AND (no snapshot carries the instrument under either symbol, OR the
holdout start is absent, OR the first snapshot date is AFTER the holdout start).

## Invariants (every one must hold on every seed)

* **I1** every oracle-held row is held by `hold_selection.nomination_hold` under `HOLD_WAIT`.
* **I2** no oracle-clear hold row is held, AND at least one oracle-clear single-name hold row exists per seed.
* **I3** no row of another family is held.
* **I4** an instrument's admission date is found under its research symbol as well as its venue symbol.
* **I5** on the LIVE pass ledger (read only), the module's held count equals the oracle's.
* **I6** the REAL `forward_holds.hold_reason` on the live tree holds a planted hindsight hold on a live
  instrument under `HOLD_WAIT` and does not hold its twin (holdout 2099-01-01) under it.

## Plants (each must turn RED on its own invariant)

`--plant-admit-any` (I1), `--plant-absent-as-pit` (I1), `--plant-hold-all` (I3),
`--plant-instrument-key-only` (I4).

## Verdict

GREEN only if I1–I6 hold on all fixed seeds, and each plant reads RED on its target.
