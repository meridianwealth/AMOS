# R-CL722-P1 — where EB_HC lives, and whether its prior is refitted: the four steps

Session A6, worktree wt-A6, F184-FORWARD-EXPECTATION-BASIS, row CL-722. 2026-11-18.

**Why this note exists.** CL-722's build (939e178c, addendum 1260) records EB_HC in the forward judge's verdicts
with the prior REFITTED on every cycle, where R-L02-3 (a) placed it "recorded on the judged row". That placement was
surfaced as provisional P1 (`research/R-CL722-eb-hc-build.md`, Reconciliation). On 2026-11-17 Hussain sent P1 back
for the four steps, *"send the rest for four step method"* (the PROVISIONALS triage note under addendum 1288, 2026-11-17,
`MILESTONE_LEDGER.md`). P1 stays in force until he rules. Each step below is its own commit:

1. break each option ALONE, before any simulation;
2. fetch and QUOTE sources at each break;
3. refine and restate;
4. a pre-registered simulation, committed before its first run, its results citing the pre-registration's hash.

Starting points, read and not redone: `research/R-CL722-eb-hc-build.md` (the build) and
`research/R-L023-forward-expectation.md` (A7's design, graded table and gate).

---

## Step 1 — each option broken alone (2026-11-18, before any source or simulation)

### The options

- **O-A, as built (P1).** Every judge cycle refits the prior `(m, tau2)` over every judged cell carrying a replay
  (`forward_expectation.fit_prior` over `judged_rows`), and records each strategy's EB_HC in that day's verdict row
  (`forward_judge.write_verdicts`, `evidence.expectation`, with the prior's own record).
- **O-B, the ruling's words.** EB_HC is computed once, at judgement, with the prior of that moment, and frozen on the
  judged row (`bg_passes.jsonl`, written by `judge_survivor`). Never revised.
- **O-C, both.** A frozen snapshot on the judged row as the prediction of record, and a refitted figure in the
  verdicts.

### Facts measured on our stores before breaking anything (live tree, read only, 2026-11-18 ~14:40Z)

- Judged rows (`bg_passes` + `bg_failures`): 6,784; by month of `run_on`, 2026-08 386, 2026-09 4,535, 2026-10 879,
  2026-11 926 (to the 18th). **Derived from data:** about 30 judged cells a day at the current rate.
- Judged cells carrying a replay: **0** (`forward_expectation.judged_rows(live)`, `need_replay=True`). The prior is
  unfitted; every expectation today reads `no_replay` or `no_figures`.
- `bg_passes.jsonl`: 57 rows, newest 2026-10-29. Passes are about 1 in 100 judged cells.
- The verdict ledger (`data/tester/telemetry.jsonl`) is append-only and the day's first cycle writes one row per
  strategy, `hold` included (`write_verdicts` docstring, CL-150 / CL-169). **So O-A already stores a dated vintage of
  every strategy's expectation, with the prior that produced it, once a day.** That changes what O-A loses; it is
  used in each break below.
- No session holds a claim on `forward_judge.py`, `forward_expectation.py` or `judge_survivor`
  (`tools/fold_claim.py status`, 2026-11-18). The A3 hold named in the build note is gone.

### O-A broken alone

1. **A strategy's expectation moves with no evidence of its own.** `hc` and `v` are fixed by its creation row;
   `m` and `tau2` move as strangers' cells arrive. Today that is a shadow. The day R-L02-3's basis flips
   (`STOPOUT_BASIS` from `frozen`), the EB_HC stop-out limit (`eb_stopout`, mean = `eb_hc * sd / sqrt(bpy)`) moves
   with it, so **a strategy can cross its limit because other strategies were judged**. A stop that a third party's
   arrival can trigger is hard to defend to the operator and is not a property of that strategy. How large the
   movement is depends on `n`: it is large while `n` is near the floor of 30 and small at `n` in the hundreds. That
   is a magnitude for step 4, not settled here.
2. **The figure scored is not a figure anyone held at the time.** A7 §5 says T1 cannot check EB_HC within a year; when
   it can, the check is "did the expectation predict forward Sharpe". A refitted figure read at scoring time is fitted
   on cells judged after the strategy, which is a retrodiction. Not a leak of the strategy's OWN forward outcome (the
   prior reads dev, holdout and replay only), but the claim "it predicted" needs the figure as it stood. **Weakened by
   the measured fact above:** the strategy's first verdict row carries the figure and its prior on that day, so the
   prediction of record exists in O-A's own store. It is recoverable, not declared: nothing names that row as the
   prediction, and a scorer could read the latest row instead.
3. **Population drift re-anchors old strategies.** The creation loop's mix changes (families, intervals, the F176
   re-judge). A refit pulls an old strategy's expectation toward a population it was not drawn from. The build note
   already names the mixed pool as a limit; refitting makes that limit act on every old strategy, not only new ones.
4. **Cost.** Every cycle re-reads both judged stores (tens of MB) inside the judge. Bounded today by the
   `"paper_sharpe"` line prefilter; it grows with the store.
5. **What survives:** an early strategy judged before the floor is reached gets an expectation once it is reached.
   Under O-B it would not (below).

### O-B broken alone

1. **Strategies judged before the floor never get an expectation.** Frozen at judgement with an unfitted prior, the
   figure stays `prior_unfitted` forever. **Weakened by measurement:** at about 30 judged cells a day, the floor is
   reached in about one day once replays are carried; at about 1 pass per 100 cells, the expected number of passes
   frozen unfitted is near one. Small, but not zero, and it recurs if the floor is ever raised.
2. **A noisy prior frozen forever.** The moment estimate of `tau2` at `n` = 30 is the noisiest it will ever be, and
   `Z = tau2 / (tau2 + v)` inherits that noise for the strategy's whole life. With `tau2` floored at 1e-9, a sampling
   dip puts `Z` near 0: the strategy's expectation is then the population mean, whatever its own tests said. Frozen,
   that is never repaired. How often this happens at `n` = 30 is a step-4 figure.
3. **It moves a computation into the creation loop's write path.** `judge_survivor` would read both judged stores to
   fit the prior at each judgement. The ruling says the figure gates NO creation (a non-zero bar is a new number, his
   to rule later). Placing it on the creation row puts it one line away from becoming a gate, and puts a prior-fit
   failure on the creation loop's path rather than the forward judge's, where "a record never stops the judge"
   already holds.
4. **The stop-out basis would read a figure that never learns.** If the prior at judgement was badly fitted, the limit
   is badly placed for the strategy's whole forward life, with no route to correct it short of a re-judge.
5. **What survives:** the figure is a true prediction of record. It is declared before any forward bar, so scoring it
   later is honest without reconstruction. And a stop decided on it depends only on the strategy's own evidence and
   the prior it was born with.

### O-C broken alone

1. **Two figures, one decision.** The moment the stop-out basis flips, something must name WHICH figure it reads. Two
   values of one quantity in two stores, with no rule binding the consumer to one, is the R-002 defect's exact shape
   (`CLAUDE.md`, Cost: two disconnected sources). O-C is honest only if it declares roles: one figure is the
   prediction of record (scoring), the other is operative (or reverse), and a test pins which the consumer reads.
2. **It inherits O-B's 2 and 3** for the snapshot: noise frozen at `n` = 30, and a computation on the creation path.
3. **It may duplicate what O-A already stores.** The verdict ledger's first row per strategy already IS a dated
   snapshot with its prior. A second frozen copy on the creation row adds a store and a writer for what may only need
   a NAME on an existing row: "the first verdict row's expectation is the prediction of record".
4. **What survives:** it separates the two jobs the figure has, predicting (wants frozen) and deciding (wants the best
   current estimate, or wants stability; that tension is the open question).

### What step 1 leaves for the later steps

- The real tension is between **two jobs**: a prediction of record (frozen wins) and an operative stop-out input
  (refitted is the better estimate; frozen is more stable and depends only on the strategy's own evidence).
- **Two measured facts already narrow it.** O-A's ledger stores a daily vintage, so O-A's loss of a prediction of record
  is a naming gap, not an absence. And the floor is reached in about a day, so O-B's "never fitted" loss is about one
  pass.
- **Step 4 must measure two magnitudes:** (i) how far a fixed strategy's expectation, and its stop-out limit, move
  between `n` = 30 and `n` = 1,000 under the gate's own generator; (ii) how often a frozen `n` = 30 prior puts `Z`
  near 0 or near 1 against the `n` = 1,000 prior's value.
- **A refinement to break in step 3, named here and not yet argued:** O-A plus a declared prediction of record (the
  first `measured` verdict row), plus a prior VINTAGE that the operative figure uses, refitted on a stated schedule
  rather than every cycle.
