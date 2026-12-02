# R-CL994-1 — whether the nested regime-weight look enters g2's effective trial count (F266, CL-994): the four steps

Session A3, worktree wt-A3, 2026-12-02. Ask id R-CL994-1. Hand F266-NESTED-TRIAL-UNCOUNTED, dispatched from batch
B-2026-12-02b (Hussain, 2026-12-02: *"all 14 with the four research ones built provisionally"*). The row was logged by
A5 under F11 / CL-782 (`research/R-CL782-regime-station-wire.md`, Route, defect 4). The claim was refused as
ruling-blocked by CL-994, so the route is the four steps, READY, then a provisional claim. No code is written before
the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-12-02)

### 1.1 The two owners, quoted

- `adaptive_apex/research/regime_weight_test.py`, module block "ONE TRIAL, NESTED": *"R-CL-09: the nested test counts
  as ONE trial in the KC4 pool, not three."* `run_nested_test` registers `f"{strategy.strategy_id}-NESTED"` with
  `trial_type=TrialType.EPISODE` and resolves it in the same act.
- `adaptive_apex/research/pool_deflation.py` `read_pool`, the EPISODE branch: `found = _SCREEN_KEY.match(t.trial_id)`,
  where `_SCREEN_KEY = re.compile(r"^SCREEN-(.+)-\d{4}-\d{2}-\d{2}")`. An EPISODE id that is not a screen key is
  skipped without a word, so a `-NESTED` trial never enters `effective_trials`.
- The spec both owners answer to, `amos_creation_loop_v21.yaml`: standing rule line 13, *"every try is counted in the
  KC4 trial pool"*; station `regime_weight_test` line 200, *"counts_as: ONE trial in KC4 (nested), not three"*.
- The ruling for g2's count, R-CL-23, as `pool_deflation`'s docstring carries it: the creation score deflates
  *"against the clustered effective trial count from the trial registry"*, and ARCH-06 §18 makes it *"monotonic across
  the programme, never reset"*. The spec's `trial_registry` station: *"effective_N: computed by ONE pre-registered
  clustering method ... on LOWER-TAIL correlation, not by raw count; one family ≈ one cluster"*.

### 1.2 What the records show

All measured on the live tree's stores on 2026-12-02 by `research/cl994/measure_cl994.py` and
`research/cl994/measure_cl994_wcorr.py` (outputs beside them, `.out.json`). Derived from data.

- **No nested trial exists yet.** 0 `-NESTED` ids among 128,034 folded trials in `data/trials/kc4_pool.jsonl`
  (255,855 rows). The call site landed today (CL-782, b18de256, addendum 1494); `regime_weight_station` is absent on
  all 7,086 judged rows in `data/loop_state/bg_passes.jsonl` and `bg_failures.jsonl`.
- **The programme count today.** `read_pool(as_of=2026-12-02, interval="1d").effective_trials` = **17,732**.
- **How many looks the station will add.** Judged rows, last 30 days: mean **40.7 a day**, bursty (1 to 232). Every
  judged sid is judged once (7,086 distinct of 7,086), so the station's own one-per-strategy refusal will not bite.
- **The parent is counted the same way already.** A judged strategy's own trial is an EPISODE too (for example
  `S-BG-33096`, EPISODE, `BOBA-USD.CC 1d`, `lead_lag`), and it is not a screen key either. `read_pool` counts it only
  through its cell: (family, instrument, bar size) at the cell's largest cluster count. The nested look is a child of
  that EPISODE on the same development stream.
- **Cells.** 6,869 of 7,086 judged rows sit in a cell the pool already counts. Of the 217 that do not, 204 are the hold
  route (`family` `buy_and_hold`, `route` `hold-premium`), which never calls the station. The other 13 are station-route
  cells with no sweep rows (11 before November, 2 in November: `stretch_reversion 4h`, `macd 4h`).
- **w_form.** Every judged row that carries one reads `flat` (222); 6,864 older rows carry none. Spawn writes `flat`
  always (CL-56). With `flat`, `run_nested_test` weights every bar 1.0, so the nested stream IS the development stream
  KC4 already tested. Only the benchmark differs: cash for KC4, buy-and-hold for the station.
- **A non-flat w is close to its parent, but not in the tail.** The shipped `causal_volatility_weights` applied to ten
  real daily series (1,499 bars each: SPY, AAPL, MSFT, BTC-USD, ETH-USD, XOM, GLD, EURUSD, 000660.KO, CSCO), as the
  100%-in-market case: corr(r, w·r) **0.93 to 0.99**; over the parent's worst decile of bars **0.53 to 0.94**
  (000660.KO 0.53, SPY 0.72). R-CL-23 clusters on lower-tail correlation, so a scaled look may be a separate cluster.
- **Who consumes the count.** `scripts/loop_background.py` (`judge_survivor`, g2 at line ~3021) and
  `adaptive_apex/research/premium_stage.py` (the hold route, line ~473). Both feed g2, which is stamped *"RANKING score
  — gates nothing (addendum 621, CL-01)"* (`creation_score.RANKING_ROLE`). g2 then initialises the F25 running score
  (`creation_feedback.initialise_f25`, `exchange_rate_wire.ledger_update`). The station's record says `"gates": False`
  and the row carries it beside the verdict, never in it.

### 1.3 The options, each broken alone

The effect of each on the 1d count, from the measured 40.7 looks a day (bar ratio = `pool_deflation.expected_bar_change`,
sqrt(ln N'/ln N), the scale of E[max SR]):

| Option | Adds in 30 days | Adds in 365 days | Bar ratio at 365 days |
|---|---|---|---|
| O0 as built | 0 | 0 | 1.000 |
| C1 +1 per look | 1,222 | 14,868 | 1.031 |
| C2 the look joins its cell | about 75 | about 911 | under 1.002 |
| C3 +1 only for a non-flat w | 0 today | 0 today | 1.000 |
| G count only once the station gates | 0 | 0 | 1.000 |

- **(O0) Leave it.** `read_pool` skips the look.
  - Broken: R4 (b), silence. The reading carries no count of nested looks and no reason they are absent, so a reader
    of `g2_pool` cannot tell "seen and absorbed" from "never seen". The two docstrings keep contradicting.
  - Broken: a look in a cell with no sweep rows is counted nowhere (2 such cells in November).
  - Broken: the day w is not flat, a new configuration with lower-tail correlation as low as 0.53 enters uncounted.
  - Not broken: on today's stores it equals C2 for 6,869 of 7,086 cells, because the parent's cell already counts.
- **(C1) Add one per look, programme-wide.**
  - Broken: with w flat the look is the same stream KC4 already tested. Counting it adds a "trial" with correlation
    1.0 to one already counted, which is the raw count R-CL-23 and the spec's `trial_registry` rule out (*"not by raw
    count"*).
  - Broken: it nearly doubles N in a year (17,732 plus 14,868) and moves every g2 bar by 3.1% for no new
    configuration.
  - Not broken: it is the literal reading of the module's sentence.
- **(C2) The look joins its cell.** A `-NESTED` EPISODE is read into its (family, instrument, bar size) cell. A cell
  already counted adds nothing; a cell present only through a look counts `UNMEASURED_CELL_K` (2). The reading records
  how many looks it read and how many cells they added.
  - Broken: for a non-flat w the look may be its own lower-tail cluster (0.53 measured), so "a cell counts once"
    undercounts it.
  - Broken: R-CL-09's sentence still reads as "+1", so the docstring needs a dated note saying how the one trial is
    counted. That note is part of the build, not a reading of the ruling.
  - Not broken: it is how the parent EPISODE is already counted, so the count stays monotonic and order-free.
- **(C3) +1 only for a non-flat w.**
  - Broken alone: it leaves the flat look silent (O0's break) and the no-sweep-rows cell uncounted.
  - Broken: the trial row does not carry w_form as a field; the reader would parse it from `basis` text
    (`"w=volatility-scaled"`), a free-text contract.
  - Not broken: it counts exactly the case where the look is a new configuration.
- **(G) Count only once the station gates.**
  - Broken alone: the trial row does not carry `gates`; the reader cannot see it.
  - Broken: today it is O0 under another name.
  - Not broken: it names the condition under which Hansen's warning (A5's note: *"the day the buy-and-hold p shapes
    acceptance, the run is part of the exploration and must be counted"*) bites. As a guard, not a count, it is worth
    keeping.

**Where step 1 leaves it.** Every option alone breaks. On today's stores the numeric difference is small except for
C1. The defect that is real today is the silence: the reading cannot say it saw the look. Step 2 researches what N
counts and whether a look that selects nothing is a trial; step 3 recommends.

RULINGS: none yet. This note will carry the ask R-CL994-1.
