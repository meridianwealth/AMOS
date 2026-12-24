# R-CL1236: `BucketModel` fitted its buckets at 80 bps whatever cost it was built with

Session A5, worktree wt-A5, 2026-12-24. F291-BUCKET-COST-IGNORED, row CL-1236, dispatched from
batch B-2026-12-24a. Built on e37086e0d (synced from f1192fc97 before the build). `fix_loop.py take`
and `diagnose` both refuse the row ("not a live row in the queue (state absent); only the checker
opens rows"): it is a vault register row, not a fix-loop queue row, so steps 4 and 11's tool
artefacts are not available and the Differential and contract are carried in this note.

## Route (R4)

The claim, with its file and quote: `adaptive_apex/research/bucket_model.py` `fit`,
"`self.bucket_stats = compute_all_bucket_stats(dataset)`", against
`adaptive_apex/research/calibration_dataset.py`
"`def compute_all_bucket_stats(dataset: CalibrationDataset, round_trip_cost_bps: float = 80.0)`".

1. Our own cached data: no store holds fitted `BucketModel` statistics (`data/calibration/` is the
   judge's calibration; `data/plants/bucket_*` and `data/prospecting/bucket_cut_v1.json` are
   instrument buckets, a different object). Nothing to answer from.
2. The failing thing's own docstring: "Simple empirical edge model based on feature buckets."
   Silent on cost; `__init__` stores `round_trip_cost_bps` and no line reads it.
3. Provenance and its scope: the 80 is a function default; `config/system.yaml:151` reads
   `round_trip_cost_bps: 160.0`. The 80 was the pre-2026-07-31 Kraken round trip (CLAUDE.md Cost
   table, 40 bps/side). It is stale, but the defect is not the default: it is that a caller's
   cost is dropped.
4. Who consumes the value: `alpha/empirical_bucket_forecast.py` reads `predict_row(...).tradable`.
   That class is exported but registered nowhere (`alpha/base.py`: "`EmpiricalBucketForecastModel`
   are not registered at all"). `run_calibration.py:400` calls `compute_all_bucket_stats` with its
   own configured cost, so that caller is consistent.
5. The store that records what happened: none for this model (step 1).
6. The ledger: no disposition on CL-1236 or on `BucketModel`'s cost (grep of the register row: OPEN).

Answered at step 4: the defect claim SURVIVES. No owner explains the dropped argument; clause (b)
applies, silence is not an explanation.

## Check what exists (S3)

`tools/capability_inventory.py --check "bucket cost"`: no module. Consumers by grep across
`adaptive_apex/`, `scripts/`, `tools/`, `tests/`: `BucketModel` only in
`alpha/empirical_bucket_forecast.py`; `compute_all_bucket_stats` in `bucket_model.py` and
`run_calibration.py`; no test referenced `BucketModel` before this build. A HAC t of a mean exists
already: `adaptive_apex/research/screen_core.py` `hac_t_mean` (found by the research leg). It is
not duplicated here (see Break-test).

## Differential

- **G1 (taken): `fit` drops the model's cost.** Evidence: the E01 fixture run on HEAD e37086e0d
  (`research/data/R-CL1236/plants_on_head.txt`): a model built at 160 reports net 50.0,
  edge_to_cost 1.625, tradable True, which are exactly the 80 bps figures.
- **G2: the statistics are right and the model's cost is the wrong figure** (i.e. the model should
  use 80). Separated by provenance: the registry and config both charge 160 round trip today; 80 is
  a superseded schedule. G2 would be a stale-default defect, and it does not explain why the
  constructor's argument is silently unused.
- **G3: statistics arrive by assignment, not by `fit`.** `bucket_stats` is a public attribute and
  `run_calibration` produces the same dicts at its own cost; a caller could carry them across. On
  HEAD nothing records which cost a dict was computed at, so a mismatch is undetectable. Not the
  observed defect, but the same gap by another door, so the build closes it too.

## Gap (R3)

**Missing:** a binding between the cost a set of bucket statistics was computed at and the cost the
model that reads them was built with. **Today, in its absence:** `fit` computes at 80 whatever the
model holds, `predict_row` reads `avg_net_return_bps` and `edge_to_cost` without knowing their cost,
and a gross winner that is a net loser at 160 is reported `tradable`.

**What the mechanism does that the check does not require:** each statistics dict records
`round_trip_cost_bps`; `predict_row` refuses (`BucketStatsCostMismatch`) any dict computed at another
cost or recording none, which also covers statistics assigned from `run_calibration` (G3); a
non-finite or negative cost is refused at construction; and a `t_stat_net` (net mean over the same
SEM) is recorded beside the gross `t_stat`, which is kept unchanged because `run_calibration`
prints it.

## Classification

Not in the delegation interval's stop list: no money, venue order, universe or compliance change;
no §51/§46.3 amendment; no append-only rewrite; no external send. **No new number in a decision
path:** the fix makes the model use the number its caller already passes; ~~the 80 bps default and
the 1.5 `min_edge_to_cost` default are left as they are (changing either would be a new number;
see Limits).~~ *(Struck the same day: both defaults are REMOVED, not moved; see Limits.)* The consumer is unregistered, so no decision path reaches it today.

## Pre-mortem

Assume this failed in a month. (a) Someone registers `EmpiricalBucketForecastModel` with a
`BucketModel()` built at the 80 default, and it admits 160-bps losers: the default, not the drop.
Named in Limits; not closed here. (b) A pickled or JSON-saved statistics dict from before this
change is loaded and now raises: intended, loud. No such store exists (Route 1). (c) A caller
relied on `bucket_stats` dicts having exactly ten keys: grep finds none.

## Research (graded)

Research leg run 2026-12-24 (research-leg agent), plus quotes already read in full text and stored
in this tree. A/B/C per addendum 411.

| Grade | Fact | Source (what it sells) | Reading |
|---|---|---|---|
| A | A strategy's cost depends on what it trades; a gross figure is not its edge | Novy-Marx & Velikov (2016), RFS 29(1):104-147, read as NBER WP 20721 printed p.3; quote stored verbatim in `research/F10-literature-leg.md` (full text, pypdf, 2026-10-12). Author consults for Dimensional (per the leg's search, not verified) | "Round trip transaction costs for typical value-weighted strategies average in excess of 50 bps" |
| A (abstract only, NOT USED for a decision) | Ignoring costs biases model comparison toward high-cost candidates | Detzel, Novy-Marx & Velikov (2023), JF 78(3), via `research/F10-literature-leg.md` | "biasing tests in favor of those employing high-cost factors" |
| B | Overlapping windows make residuals serially correlated; even robust SEs are too small in finite samples | Hjalmarsson, "Inference in Long-Horizon Regressions", Fed IFDP 853 (2008), https://www.federalreserve.gov/pubs/ifdp/2006/853/revision/ifdp853r.htm; working paper, sells nothing; first 100k of 184k characters read | "these robust estimators tend to perform poorly in finite samples" |
| NOT USED | **The other way:** realised trading costs are far below academic estimates, so a conservative cost rejects real edges | Frazzini, Israel & Moskowitz, "Trading Costs" (AQR 2018); AQR sells funds, data are its own trades; abstract only | "an order of magnitude smaller than previous studies suggest" |

Decided on A: an edge test at a cost other than the one the strategy pays is not a test of that
strategy. The other way (Frazzini et al.) bears on WHICH cost is right, not on whether the model
should use the cost it is given, and it was abstract-only, so it decides nothing. The B source
shaped the Limit on the IID SEM. No figure here is taken from any source.

## Reconciliation

Code: `fit` drops the cost; `run_calibration` passes it. Vault: the register row (code-read by R05,
A11, 2026-12-09) and the Cost section of CLAUDE.md (160 round trip for Kraken today). Research: a
gross test is not an edge test. All three agree on the defect. They disagree on nothing about the
fix; the one tension is the stale 80 default, a document-vs-code staleness (the default predates
the 2026-07-31 schedule) left for its own row because moving it is a new number.

## Own measurement (measured on this tree, 2026-12-24)

Derived from data: the cached Binance BTCUSDT bars `data/markets/real/BTCUSDT_BINANCE_1d.jsonl`
(1,238 bars, 2023-01-01 to 2026-05-22) and `..._4h.jsonl` (7,427 bars), through
`RealCalibrationBuilder` exactly as `run_calibration` builds it, each registered strategy with a
horizon (`research/data/R-CL1236/measure_cached_bars.txt`):

- `mean_reversion_v2`: 436 rows, 14 buckets; tradable at HEAD's 80-bps statistics: 0; at 160: 0.
- `trend_breakout_v1`: 32 rows, 8 buckets; 0 and 0.
- `ema_regime_v3`: no `horizon_days`; `run_calibration` cannot run it either.

**The defect is latent on our data:** no bucket clears even 80 bps, so no verdict flips today. The
E01 fixture (five rows of 130 bps) is the flip, and it is the plant.

## Simulation

**Simulation leg (planted run):** tests/test_cl1236_bucket_model_cost.py

No Monte Carlo gate, by the drill's own condition: no figure, threshold or policy moves. The thresholds (5
samples, 1.5 edge-to-cost) and the cost value are unchanged; the fix routes an existing argument.

## Break-test before adopting

- Reused holdout / hindsight labels / small N per cell: not engaged; no figure is fitted or chosen.
- Uncounted trials: none run.
- Cost differences: the point of the fix; the model now uses the cost it is built with.
- A settled ruling it re-opens: none found (no disposition on CL-1236; the Cost section governs the
  value, untouched).
- An existing module it duplicates: `screen_core.hac_t_mean` computes a HAC t of a mean. The new
  `t_stat_net` is deliberately the IID t on the same SEM as the existing `t_stat`, so the two are
  comparable; swapping both to HAC needs the rows ordered and a bandwidth, which is a change to
  `run_calibration`'s printed figure. Recorded as a Limit and as the seam, not duplicated.

## Triangulation

**Agreement:** the code reading (argument dropped), the HEAD run of the plant (net 50.0 / 1.625 /
True at 160) and the research (an edge test is at the strategy's own cost) agree. Where they
disagree: our stores show no flip today, so the measured harm is nil and the defect is latent; the
fixture is the only flip on record.

## Proof

Plant `tests/test_cl1236_bucket_model_cost.py::test_plant_model_built_at_160_judges_e01_at_160`
RED on HEAD e37086e0d, twin `test_twin_model_at_default_80_still_admits_e01` GREEN on HEAD
(`research/data/R-CL1236/plants_on_head.txt`). After: the file's 9 tests collected, 9 passed.
Closure set (`tools/suite_time.py select --base e37086e0d --paths <the three files> --run`,
test-select-5, 119 of 1,565 test files): 2,306 collected, 2,304 passed, 2 skipped
(`research/data/R-CL1236/closure_after.txt`). The closure set was not run before the edit; the
before count is the same 119 files less the 9 new tests.

## Limits

- ~~The 80 bps default on `BucketModel.__init__` and `compute_all_bucket_stats` is stale against
  today's 160 round trip, and `min_edge_to_cost` 1.5 differs from config's
  `gates.economics.min_edge_to_cost` 2.0. Both are new numbers in a would-be decision path; not
  moved here.~~ *(Struck the same day, second commit of this build: the vault's register refused
  the close without a declared residual, and on re-reading the defaults are not a number to MOVE
  but a second, undated owner to REMOVE. `round_trip_cost_bps` (in `BucketModel`,
  `compute_bucket_statistics` and `compute_all_bucket_stats`) and `min_edge_to_cost` (in
  `BucketModel`) now carry no default, as the cost registry's own rule has it. No number is
  added; every in-tree caller already passed the cost (`run_calibration.py:400`), and nothing in
  the tree constructs `BucketModel`. Pinned by
  `test_model_and_statistics_carry_no_default_cost_or_edge_bar`.)* Whoever registers
  `EmpiricalBucketForecastModel` must pass the registry or config figures.
- `t_stat` and `t_stat_net` use an IID SEM; overlapping forward windows make both overconfident
  (Hjalmarsson, B). `screen_core.hac_t_mean` is the seam. Logged as this row's residual through
  the door (see the addendum).
- `BucketModel` resolves no dated registry schedule; it takes one scalar, like the config scalar
  the Cost section already names as date-blind.
