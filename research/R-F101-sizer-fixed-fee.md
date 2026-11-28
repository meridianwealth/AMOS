# R-F101 — the evidence sizer nets the deployed size's per-fill fixed fee (CL-346)

*Session adaptive-apex-oneclick-prod-07, 2026-10-20. RULED by Hussain, ledger addendum 837, "yees"
(option a); the session named by his "yes" to "Do you approve (a), naming prod-07 for F101 and then
CL-354?". Gate `scripts/mc_f101_sizer_fixed_fee.py`, pre-registered and hashed before any code changed
(sha1 c13194def1bc, in the gate's record folder).*

## 1. The gap, named (R3)

The evidence sizer (`adaptive_apex/testing/evidence_sizing.py`) sized on the paper path's returns,
which carry the paper charge only. T2 restates every paper fill with the deployed size's flat and
impact (`framework_deployment.restate`) before its cost tests. So the same fill carried a fixed fee
for one reader and not for the other: the Kelly edge the sizer sized on omitted IBKR's per-order
minimum that T2's containment charges. Under G10's ruled design (paper charges the registry RATE,
addendum 737 condition 2) the omission would grow to the whole minimum. Found by F95's reading (CL-346).

## 2. Reconciling the three sources

* **The code**: the sizer takes a return series and nothing else; T2's `_budget_for` builds that series
  from the bar path; the deployed dial on the same T2 row carries `flat_round_trip_bps` split out of
  the all-in. The fills are in the telemetry store, dated by the bar they execute on.
* **The vault and ledger**: decision 3 under addendum 665 (every forward cost all-in at the deployed
  size); addendum 737 condition 2 (paper charges a rate, T2 the flat and impact); addendum 837 (this
  ruling). The deployed size is the risk-only framework size (R-F02-6), not an output of the sizer, so
  netting a fee priced at it is not circular.
* **The research**: growth with costs is growth net of what each trade pays (row 1); the other school
  handles costs by a no-trade region instead (row 2). Here the trades are fixed by each strategy's
  rule, not chosen by the sizer, so growth over a given trade sequence is gross growth less the fee per
  fill — exactly per-fill netting. The no-trade-region result is about WHEN to trade, which the sizer
  does not decide.

## 3. Graded sources

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Morton & Pliska (1995), *Optimal Portfolio Management with Fixed Transaction Costs*, Mathematical Finance 5(4) 337-356; abstract read at RePEc | the investor pays a fixed fraction of portfolio value on each trade; the growth-optimal policy is solved net of it, and even small costs make trading very infrequent | the objective the sizer serves (log growth) is to be computed NET of each trade's cost |
| A | Davis & Norman (1990), Mathematics of Operations Research 15; CITED AND NOT QUOTED (described by secondary sources) | the other way: proportional costs are handled by a no-trade region, trading only at its boundaries | shapes nothing in the build: it governs when to trade, and the sizer does not choose trades |
| A | Lo, Mamaysky & Wang (2004), JPE 112(5); abstract read at the authors' copy | *"even small fixed costs can give rise to large "no-trade" regions"* | a fixed fee is priced at the traded size, never as a proportion |
| A | Baker & McHale (2013), Decision Analysis 10(3), the sizer's own source | the shrink t^2/(1+t^2) on the plug-in edge | unchanged; it now reads the edge net of the fee |

## 4. Measured on our own stores (2026-10-20)

Derived from data: `data/tester/t2_status.json`, the paper trade rows in `data/tester/telemetry.jsonl`
and the T1 state store, through T2's own `_budget_for` (the real path, not a copy).

| Strategy | Deployed flat a side | Fills netted | Mean before | Mean after | Status |
|---|---|---|---|---|---|
| S-BG-7669 CHFSGD | 8.4179 bps | 2 | -2.83 bps | -3.47 bps | UNSIZED_BELOW_FLOOR (unchanged) |
| S-BG-7685 CHFZAR | 10.0367 bps | 2 | +74.63 bps | +70.62 bps | UNSIZED_BELOW_FLOOR (unchanged) |

The netted flat equals each row's own restatement exactly (8.4179 and 10.0367). Seven T2 rows carry a
deployed flat today — five US equities on the USD 0.35 minimum and the two fx crosses — and the parity
question reads all seven: creation and T2 agree with the registry on every one; the sizer reads
UNMEASURED until T2 runs on this code.

## 5. Simulation and break test

`scripts/mc_f101_sizer_fixed_fee.py` on the REAL sizer and builder, seeds 20261020, 7 and fresh 1020:
S1 the plant (positive gross edge, negative net) sized zero in 200 of 200 worlds; S2 the twin; S3 the
boundary (dyadic returns, so the net mean is EXACTLY zero at the fee: not sized; one part in a million
under: sized; over: not); S4 no series against the PRE-BUILD sizer loaded from git, 2,000 of 2,000
records identical field for field; S5 the builder on 300 planted paths with 1-3 legs. Plants
`subtraction_removed` (S1 and S3 RED), `fee_on_wrong_step` (S5 RED), `fee_doubled` (S3 RED) on both
fixed seeds.

**Defects in my own gate, found by running it.** (1) The pre-registered twin tolerance (|d sized| <=
1e-9 at a 1e-9 fee) demanded that the sizer IGNORE a fee, the opposite of the ruling: measured, the
sized fraction moves about 1,250 times the fee, linearly (1.25e-6 at 1e-9, 1.25e-9 at 1e-12), with no
status change in any world. The twin is read as the same status and the size within 0.01% relative —
a correction after the pre-registration, recorded here and in the gate. (2) The pre-build loader
failed until the module was registered under its name (a dataclass resolves its module by name).

**Scenarios the research covers that the build might miss — checked.** Impact is NOT netted: the
ruling's words are the fixed fee and impact is a modelled, size-dependent term; on every row today
impact is 0.0, so nothing differs (stated limit). A multi-leg strategy's deployed dial is priced on its
first leg only (T2's convention, `resolve_book`), so its fee per fill is the first leg's (stated limit).
`dynamic_envelope.compute_envelope` sizes on returns too and receives no fee; no live path calls it
(searched: no caller under `adaptive_apex/` or `scripts/`), stated rather than wired. No holdout,
label or trial count is touched; the cost difference is the subject; no settled ruling is re-opened
(the build is the ruling); no module is duplicated (the fee is read from the row T2 restates from).

## 6. The direction for the health checker

`HC.cost.fixed_fee_parity` (`adaptive_apex/health/cost_parity.py`, born in shadow, registered with
the detector gate claiming K05): for every T2 row with a deployed flat, a FINDING when the sizer's
netted flat, T2's restatement and creation's registry charge disagree beyond twice the restatement's
rounding. By mechanism, not by the fx fee: the live rows it reads are five US equities and two fx
crosses. The K05 planter gains a target on a NON-fx row (`plant_k05`'s `fixed_fee_parity`): the K05
planter's existing three targets (a family, a cut version, a row count) did not cover fixed-fee parity,
so this adds rather than duplicates.

**Agreement:** the three legs agree that the size decision must see the cost each fill pays (the
growth literature, the ruling, and the measurement that the netted flat equals T2's restatement on
every row), and that today's two fx strategies do not change status. They disagree only with the
no-trade-region school on method, and the disagreement dissolves because the sizer does not choose
when to trade.
