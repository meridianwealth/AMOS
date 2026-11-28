# F04 rulings CL-11 and CL-23: pre-registration (2026-10-09)

Written BEFORE `scripts/mc_f04_rulings.py` fetched any input or ran any
measurement. Its sha1 goes into `prereg_sha1.txt` and into every artefact.
No decision line below is moved after a result is seen. A line that turns out
wrong is recorded as wrong, never re-cut.

## What is measured, and the decision each measurement can change

**P1 · reconciliation (code reads, no statistics).** The hunted families
(`scripts/loop_background.py` `EFFECTS`), the library families
(`scripts/run_specifications.py` `SINGLE`, `evaluate`), the published-effect
inventory (`adaptive_apex/research/known_knowns.py`), the shape map
(`adaptive_apex/research/shape_family_map.py`), the instrument-baked grid
parameters, and the staleness of the auxiliary series the four non-price
families read. Decides nothing alone. It establishes what admission would
actually change.

**P2 · prior looks.** Every pool row that is an earlier look at a candidate
route: library strategies of family aux_trend, aux_extreme, volume_spike,
lead_lag, low_vol, vol_target, ratio, threshold_macro; and the KK screens for
carry, low-vol and VRP. For each: whether its `family` field is set. A
family-keyed count cannot see a row with a null family.

**P3 · selection by yield (seeded MC).** Under the null (no edge anywhere), K
library configurations are looked at. The family is admitted only if the best
of the K clears a yield line. The hunt then re-looks at the same instrument on
data correlated at rho with the library look. Measure: the false-pass rate of
that re-look at the per-look 5%.
DECISION D-P3: if at rho >= 0.8 the rate exceeds 0.10 (twice nominal), any
admission must be decided on mechanism and data alone, never on observed
yield, and the prior looks must enter k_eff (ARCH-06 §18). Otherwise it is
recorded that yield-based admission is harmless at these sizes.

**P4 · phase dilution (seeded MC, the real `look_ledger.step_up` and
`harmonic`).** One phase of m_base looks (Q3 2026's screen count from the
pool) with T true edges. Four scenarios:

- S0, today;
- S1, CL-11 universe-wide (the four families on every hunted cell);
- S2, CL-11 restricted to the cells whose mechanism and data exist;
- S3, S2 plus the CL-23 routes on their own cells.

New cells carry a true-edge rate. In S2 and S3 it is the estate's measured
pass yield. On mechanism-free cells it is zero, by construction (for example
a Bitcoin leader for USDSEK). Measure: expected discoveries among the
existing true edges, new true discoveries, and the mean false-discovery
proportion, under BHY at q = 0.05.
DECISION D-P4: the scenario with the most expected true discoveries at a mean
FDP <= q is preferred. On a tie (within the MC's 2-se band), fewer looks wins.

**P5 · VRP replication on SPY (real data: FRED VIXCLS and the estate's SPY
daily cache).** Bollerslev, Tauchen & Zhou (2009): VRP_t = VIX_t^2/12 - RV_t,
with RV_t the sum of the last 21 squared daily log returns (x 100^2). This is
coarser than BTZ's 5-minute RV, and that is stated. Regress the forward
63-day log return on VRP_t over non-overlapping 63-day steps, on the full
sample and in each half split at the midpoint date.
DECISION D-P5: VRP may enter the KK tier only if beta > 0 with t > 2 on the
full sample AND beta > 0 in both halves. Otherwise it enters as KU, or not
at all, and the recommendation says which. **This replication is itself ONE
LOOK at VRP on SPY.** If the route is admitted, it is a counted trial and is
declared so.

**P6 · the carry decomposition on the estate's USD pairs (real data: FRED
IR3TIB01 3-month interbank rates and the estate's FX daily cache).** Monthly
data. The signal at month end t uses the rate of month t-1, lagged so that it
is point-in-time. Time-series carry holds the higher-yielding currency of each
pair. The cross-sectional form holds the top three yielders against USD. Each
return is split into the SPOT component (what a swap-free spot holding earns)
and the INTEREST component (what rollover would pay, and what addendum 137's
ratified condition forbids monetising).
DECISION D-P6: if the 95% stationary-bootstrap CI (block 6 months, seeded) on
the annualised SPOT component's mean has a lower bound <= 0, then no
measurable premium survives the swap-free condition. Carry is then NOT
admitted as a known-known, and the recommendation is an excluded-for-mandate
entry. This too is one look per form (TS, XS), declared.

**P7 · milestone.** `adaptive_apex/health/milestone_score.py` as of
2026-10-09: which measures an admission could move, and when.

## Not measured, and why

- No strategy backtest of a VRP, carry or low-vol RULE is run. A rule
  backtest on the hunt's own instruments, before the route is admitted, is an
  uncounted look that would then motivate the admission. That is precisely
  the defect P3 measures.
- Low-vol gets no new measurement. S098 and S154 already measured the
  library's cross-sectional low-vol basket (post_test, KC4 decomposed), and a
  third look would add a trial and decide nothing new.
- DVOL (Deribit) is probed for availability only (one call, one week), never
  measured.

## Seeds and determinism

The seed base is 20261009. Every draw comes from
`numpy.random.default_rng(SEED + offset)`. No wall clock appears in any
computation. Inputs are fetched once by `--fetch`, and the sha256 of each is
written to `inputs_manifest.json`. The run reads only those files. Two runs
must be byte-identical.
