# R-CL719 — the regime-lag door, re-opened (CL-03, with CL-715 folded in)

Session A2, worktree wt-A2, 2026-11-14. Re-opened by Hussain ("yes"; ledger
2e00409a, a note under addendum 1221) and routed to A2 under his four-step
method (ledger a1a58fce). The steps are:

1. break-test the statistic and the bound, each on its own;
2. research at each break, from any field whose method transfers;
3. refine the options;
4. only then run a pre-registered simulation comparing the refined set.

Logged through the door as **CL-719** (vault 4db673d, repo c7e8d626), cluster
F01-JUDGE-VALIDATION-SET. CL-03 itself stays FOLDED as CR-GATES-CAN-FAIL; this
row carries the re-open. CL-715's research is `research/R-CL715-class-dial-holdout.md`.

**Status: step 1 done; steps 2 to 4 open.** This note is appended as each step
completes.

## The record (R4 step 5: the store of what happened)

Derived from data, read-only, by `scripts/measure_cl719_stale_share.py`:

- **Failures store:** `data/loop_state/bg_failures.jsonl` holds 798 rows
  carrying `regime_lag_shadow`, run_on 2026-10-07 to 2026-11-13; **0
  would_reject**.

  | interval | n | min | median | p90 | max |
  |---|---|---|---|---|---|
  | 1d | 702 | 0.007 | 0.084 | 0.126 | 0.170 |
  | 4h | 39 | 0.018 | 0.038 | 0.093 | 0.125 |
  | 8h | 39 | 0.008 | 0.054 | 0.101 | 0.118 |
  | 1h | 12 | 0.035 | 0.069 | 0.082 | 0.084 |
  | 15m | 6 | 0.058 | 0.095 | 0.101 | 0.101 |

- **Passes store:** `data/loop_state/bg_passes.jsonl` holds 34 passes since
  2026-10-08, all run_on 2026-10-29 and all route `hold-premium`. None carries
  the shadow. The cause is not a dropped field: `adaptive_apex/research/hold_route.py`
  assembles its gate 1 with `median_lag_bars=0.0` and *"vacuous: no regime
  label is consumed"*, and the hold route never calls `stale_share_shadow_for`.
  So no strategy judged by `judge_survivor` has passed since the shadow went
  in, and the shadow's record is failures only. That answers amos-assistant's
  "where do passed rows carry it": they do not, and on that route they need not.
- **Dial store:** `data/loop_state/bg_regime_dials.json` holds 15 dials, all
  0.0 (2026-10-03). The median door passes every cell.

## Step 1 — break test

### The bound, 0.25, on its own

**It breaks: 0.25 is above every value the statistic reaches.**
- Live: max 0.170 over 798 rows.
- Synthetic, through the shipped labellers (20 seeds, 2,000 bars each): no
  regimes (iid returns) gives median 0.014 and max 0.033. With regimes (a
  two-state Markov volatility switch, persistence 0.995, volatility ratio 3)
  it gives median 0.049 and max 0.154.

A strongly regime-switching series does not reach the bound, so the bound
cannot reject what it exists to reject. It was chosen a priori in addendum 623,
and the shadow was the planned check on it. The shadow has now answered: "nothing".

### The statistic, the stale share, on its own

**It holds in one respect: it sees regimes.** The probability that a regime
series reads higher than a regime-free one is 0.86 (0.5 would mean blind). The
median lag does not have this property (CL-03).

**It breaks in another: it is blind to the hold.** The stale share divides the
stale bars by ALL regime bars, so a long regime dilutes a late entry. The harm
the door exists for is a strategy acting on a stale label for a large part of
its own trade. Measured per regime entry against the cell's own median hold
(the door's threshold), over 785 live rows:
- stale bars per entry divided by hold: median 0.256, p90 0.691, max 3.86;
- 21.7% of cells are at or above half the hold;
- 4.2% are at or above the whole hold.

Every one of those cells passes at 0.25. (The per-entry figure counts an
unresolved regime as stale for its whole length, so it is an upper reading;
the share that are unresolved is carried on each row.)

**It may break in a third way: exposure.** The rule families `judge_survivor`
judges (`scripts/run_specifications.py` `SINGLE`: breakout, ma_cross,
ts_momentum, ...) do not read regime labels in their signals. Labels enter
through alignment (`d in labels`), the regime cells the data gate builds and
deploys by, and the forward regime weights. So the harm reaches a strategy
only through WHICH regime it is deployed in. The hold route declares exactly
this: *"no regime label is consumed"*. Step 2 must establish the exposure
path before any door is sized to it. A door on a harm a strategy is not
exposed to is a different defect from a door that cannot fail.

### What step 1 hands to step 2

- **B1:** a bound above the reachable range. What transfers from fields that
  set alarm thresholds against a measured null?
- **B2:** a share statistic diluted by long regimes, blind to the consumer's
  horizon. What transfers from detection-delay measurement (quickest
  detection, alarm latency against a decision horizon)?
- **B3:** the exposure path. Which consumer of the label does a late label
  harm, and should the door be per consumer rather than per strategy?
- Side by side: CL-04, the regime-exit monitor (AUC 0.846 / 0.753, no
  consumer), as a candidate consumer or detector.
- And CL-715: whatever statistic survives is measured on the dev window only.
