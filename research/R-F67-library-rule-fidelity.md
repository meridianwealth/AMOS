# R-F67 — library rule fidelity: the EMA cache (CL-297) and martingale_dca (CL-206)

Cluster F67-LIBRARY-RULE-FIDELITY, handed to prod-7a by amos-assistant on
2026-10-19 (both rows eng, no ruling). This note covers the whole build.
CL-206's rule-fidelity half turned out to need a ruling, R-F67-1, which was
sent to amos-assistant on the day it was found. Everything else here is built.

## §0 Pre-registration (written before the gate was run)

Fixed before `scripts/mc_f67_rule_fidelity.py` first ran:

1. **Invariants, every seed, zero tolerance:**
   - I1: an EMA entry planted under a recycled id is never served.
   - I2: an `(id, n)`-keyed replica of the old cache, run on the same plants,
     goes RED on every seed. Without this, I1 proves nothing.
   - I3: under natural id reuse, the fixed cache never serves a wrong EMA.
   - I4: the EMA-reading configs of macd and ma_crossover give the cache-free
     reference's positions.
   - I5: no family's grid crosses a parameter its rule never reads.
   - I6: the old martingale grid is named, with exactly `step`.
2. **Seeds:** 20, starting at 20261019. A failure on any seed is RED, and the
   seed count is not raised after a RED.
3. **What would refute the design:**
   - (a) I2 GREEN: the plant cannot fire.
   - (b) I4 RED: the fix moves a position.
   - (c) a family whose grid really does not read a crossed key, other than
     martingale_dca. That would be a further fault, not a pass.
4. **Not changed:** no rule's decision logic, no candidate, no threshold, no
   gate, and no check. The martingale grid loses only its duplicated configs.

## §1 Route (R4)

**CL-297.** The claim, with its file and quote: `scripts/run_specifications.py`
`_ema`, `key = (id(s), n)` with `cache={}`, recomputed only when
`len(got) <= i`.
- **Step 2 (the function's own docstring)** states the seeding convention and
  says nothing about identity.
- **Step 3 (provenance).** The fault row says the cache is "read by `r_macd`
  and `r_hull_ma`". **The second half is false.** `r_hull_ma` builds its own
  WMAs and never calls `_ema`. The reader the row does not name is
  `r_ma_crossover` in its `mode="ema"` configs (`line(n)` returns
  `_ema(s, i, n)`). Clause (a): the row and the code disagree, and the code is
  right about itself.
- **Step 4 (who consumes it).**
  - The creation judge, through `single_returns` and the judge's position
    walk in `scripts/loop_background.py`.
  - The tester, through `adaptive_apex/testing/t0_parity.py` `_rule_signals`,
    which `t1_paper.step_paper` calls.
  - Six gates clear the cache by hand: `mc_bar_latency_edge`,
    `mc_cl285_presample_seam`, `mc_cl39_data_gate_breaktest`,
    `mc_f29_restated_caches`, and both `mc_joint_signal_replay` gates. Each
    reads `rs._ema.__defaults__[0]`, so the fix keeps that object a dict.

The defect survives the routing: nothing explains it away.

**CL-206.** The claim, with its file and quote: `r_martingale_dca` reads
`step, take = p["step"], p["take"]` and never uses `step`, while `GRIDS`
crosses step (0.05, 0.10) with take (0.05, 0.10).
- **Step 2 (its own docstring)** already says *"The martingale ladder — the
  thing that makes it a martingale — is NOT TESTED."* The rule's infidelity is
  DECLARED. Clause (c): a declared gap explains why no ladder was measured. It
  does not make 63 judged rows verdicts on a martingale.
- **Step 5 (the store).** The trial-count harm the row names, *"overstating
  the family's trial count in the multiple-testing deflation"*, is only half
  true on the record (§2 D). Every one of the 63 judged rows carries
  `effective_trials` 2: `cluster_trials` merged the identical twins. What the
  duplicates did inflate is the pool's NOMINAL registrations.

## §2 Measurement on our stores (2026-10-19, read-only)

Script: `f67_measure.py` in this session's scratchpad. It read
`data/loop_state/bg_failures.jsonl`, `data/loop_state/bg_passes.jsonl`,
`data/trials/kc4_pool.jsonl`, `data/tester/t1_state.jsonl`,
`data/tester/telemetry.jsonl` and `data/cache/*_US_daily.csv`.

**A. Exposure (CL-297), derived from data.** 5,493 judged rows in all.
- **macd:** 227 rows (226 failed, 1 passed). The candidate itself reads
  `_ema`.
- **ma_crossover:** 881 rows (880 failed, 1 passed). The candidate is SMA, so
  the candidate's own positions are not exposed. Four of its eight grid
  members are EMA, and those enter its KC4 pool, clustering and plateau.
- **Process history:** only 4 of the 1,108 rows carry a `run_id`, so for the
  other 1,104 the process each was judged in is not recorded.
- **Re-scoring:** most rows predate F29's consumed digest, so the series they
  stood on cannot be re-read to re-score them.

**Which past rows were actually served a stale EMA cannot be recovered from
the stores.** The bound is 1,108 rows, 2 of them passes.

**B. The one forward strategy that reads `_ema`.** S-BG-10924 is macd on
ATEYY.US, admitted to T1 on 2026-09-18.
- Its single recorded trade was decided 2026-09-23.
- A clean-cache replay on today's `ATEYY_US_daily.csv` flips to long on
  2026-09-22 and does not flip again through the last T1 date (2026-10-13).
- T1 has held the position since. **The paper record agrees with the clean
  replay: no forward evidence was moved.**

**C. The realised rate under a loop-like allocation pattern.** 40 real daily
series were loaded one cell at a time and freed, with every grid of five
families scored per cell. The live cache served **0 wrong positions of
859,536**. Each `csv` read allocates many lists, so the freed id rarely lands
on the next series.

**C'. The rate under tight reuse** (the gate's I3). When lists of one length
are allocated and freed in turn, **2,967 of 3,000 allocations reused an id,
and the old cache served the wrong EMA on all 2,967**. This is prod-8a's
finding (19,688 of 56,510 macd positions wrong in their harness). Whether the
loop hits it depends on what else it allocates between cells. That is an
allocator detail no record carries. It is not a bound.

**D. CL-206.**
- **Judged rows:** 63, 0 passes, every row `effective_trials` 2.
- **Pool:** 236 rows name a `STEP0.1` sweep variant (registration and
  resolution rows, so about 118 trials), each a duplicate of a `STEP0.05`
  twin with the same take.
- **The duplicates:** every `SWEEP-MARTINGALE_DCA-...-STEP0.1-TAKE*` trial id
  in `data/trials/kc4_pool.jsonl` duplicates the `STEP0.05` id with the same
  take, instrument, interval and run date. The pool is append-only, so they
  are recorded by that rule here and in the gate's record, not edited.

**E. The whole library's grids.** On real series (SPY, AMD, XOM) and on
seeded ones, martingale_dca is the only family whose grid crosses an unread
key. Two families coincide on configs without being unread:
- **bollinger_squeeze:** N=50, k=2.5 at pct 0.10 and 0.20 coincide on some
  synthetic samples, because entry needs a rare joint event. They differ on
  real series and at pct's extremes.
- **aux_extreme:** coincides on synthetic series with no auxiliary data.

Families that never trade on a price series (aux_trend, low_vol_rank,
vrp_timing) are named as not evaluable here.

**F. Why the cache stays.** macd uncached took 0.22 s for 550 bars, and the
cost grows with the square of the length. That is about 6.5 s per config at
3,000 bars, against 0.013 s cached. Dropping the cache is not viable.

## §3 Differential (two candidate gaps, and what separates them)

1. **The cache key is the wrong identity.** It is keyed on an address that
   outlives the object.
2. **The cache should not exist.** It is a premature optimisation.

§2 F separates them: without a cache the judge is quadratic in the series
length. The gap is (1).

For CL-206, the candidates are:
1. **The grid is wrong.** It crosses a key the rule never reads.
2. **The rule is wrong.** It is not a martingale.

Both are true and they are separable. (1) is engineering; (2) needs fractional
sizing or a governance act, so it goes to ruling R-F67-1.

## §4 Gap (R3)

**What is missing.** A cache entry tied to the OBJECT it was computed from,
and a check that no library grid crosses an unread parameter. **What the
system does today without them:**
- it can serve one instrument's EMA to another whenever an id recycles,
  silently;
- it counts two configs that are one strategy as two trials, with nothing to
  name it.

**What the mechanism does that the check does not require.**
- The cache is now bounded: it keeps 32 series rather than every series a
  standing loop ever saw. Nothing in the fault row asks for this.
- The unread-parameter detector runs over EVERY family in `GRIDS`, and over
  any grid added later. The row named only martingale_dca.

## §5 Classification (step 6)

**CL-297's fix and the grid change.** Neither is in any HALT class:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no append-only rewrite and no external send;
- no new number in a decision path. `EMA_CACHE_SERIES` sizes a cache and
  decides nothing.

The grid change removes duplicated configs and changes no candidate.

**CL-206's rule fidelity is a HALT.** Making the rule a martingale needs
either fractional exposure, which is money-path sizing that paper and live
would trade, or parking or renaming a ruled family, which is a governance act.
It was sent to amos-assistant as R-F67-1 with options, a recommendation and a
break-test, and nothing was built for it.

## §6 Pre-mortem

Suppose the fix has failed a month from now. The likely reasons:
1. **A caller mutates an interior bar of a cached list in place.** Only the
   length and endpoints are checked. Every reader in the tree builds a new
   list, but this is stated as the limit.
2. **A future caller interleaves more than 32 series.** The cost is only
   misses, never wrong values.
3. **The unread detector false-alarms on a rare-entry rule.** It already did
   once, on bollinger, before the extremes check; the twin test pins that
   case.
4. **A gate that clears `rs._ema.__defaults__[0]` breaks.** The default is
   still a dict.

## §7 Sources, both ways

**For keying a cache on the object, not its address (A).**
- The Python Language Reference, built-in `id()`: *"Two objects with
  non-overlapping lifetimes may have the same id() value."* This is the
  primary specification of the mechanism CL-297 travels by. *Grade A (the
  language's own specification).*
- `weakref` module documentation: a cache keyed on an object should hold or
  watch the object, not its id, because ids are reused. Lists cannot be
  weak-referenced, so the entry holds a strong reference and the cache is
  bounded. *Grade A (primary documentation).*

**For counting trials honestly (A).**
- Bailey, Borwein, López de Prado & Zhu 2014 (Notices of the AMS 61(5)) and
  Harvey, Liu & Zhu 2016 (RFS 29(1)): the deflation needs the number of
  DISTINCT trials. A config identical to another is not a further trial.
  *Grade A.*
- López de Prado 2018, *Advances in Financial Machine Learning*, ch. 8 and
  14: the effective number of trials is estimated by clustering the trials'
  returns. That is exactly why the judged rows' `effective_trials` already
  read 2. *Grade B (a practitioner text; the author sells research services).*

**Against (B).**
- Knuth's dictum on premature optimisation (Knuth 1974, *Structured
  Programming with go to Statements*, Computing Surveys 6(4)): a cache
  introduces exactly this class of bug. Removing it would be the "simplest"
  fix. Refuted for this code by §2 F, where uncached macd is quadratic.
  *Grade A (the source); refuted here by measurement.*
- The clustering argument above also argues AGAINST the row's harm claim:
  with `effective_trials` merging twins, the deflation was not overstated.
  That is accepted: §1 records the row's harm as half true.

| Grade | Source | Leg | Direction |
|---|---|---|---|
| A | Python Language Reference, `id()`; `weakref` docs | literature | for: never key a cache on an id the object does not keep alive |
| A | Knuth 1974 | literature | against: drop the cache — refuted by §2 F |
| A | Bailey et al. 2014; Harvey, Liu & Zhu 2016 | literature | for: count distinct trials only |
| B | López de Prado 2018 | literature | against the harm claim: clustering already merged the twins |
| D | §2 A-F, measured on the live stores this session | own measurement | exposure 1,108 rows; forward record unmoved; 0 of 859,536 in a loop-like replay |
| D | `scripts/mc_f67_rule_fidelity.py`, 20 seeds | simulation | replica wrong on 2,967 of 3,000 under tight reuse; fixed 0; old grid named `step` |

**Agreement:** the three legs agree that the cache must be tied to the
object, and the simulation shows the defect fires near-certainly under tight
reuse. They DISAGREE on how often it fired in the loop: the loop-like replay
saw none, the tight replay nearly always, and the records cannot say. That
disagreement is why the finding is an exposure bound and not a count. On
CL-206 they agree the grid double-counted. The literature and the store
together show the deflation's effective count was protected by clustering,
and only the nominal pool count was inflated.

## §8 Reconciliation

- **Code against the vault.**
  - CL-297's row names hull_ma, and the code does not read `_ema` there.
  - CL-206's row says the deflation was overstated, and the store shows
    `effective_trials` 2.
  - In both cases the code and the store govern, and the rows are corrected
    by their disposition text, never by rewriting them.
- **Code against the research.** Agree.
- **Vault against the research.** CL-206's row and the literature agree that
  duplicates must not count as trials. They disagree only on whether ours
  did. The store answers that.

## §9 Break-test (step 14)

- **Reused holdout:** none. No rule is re-judged.
- **Hindsight labels:** none.
- **Small N per cell:** the realised loop rate is named as unmeasurable rather
  than estimated from 4 run-id rows.
- **Uncounted trials:** the grid change REDUCES nominal trials. The candidate
  and its pool ids are unchanged, so no past look is re-counted or lost.
- **Cost differences:** none.
- **A settled ruling re-opened:** none. The family's admission is untouched,
  and R-F67-1 is raised, not decided.
- **An existing module duplicated:** none. The detector reuses `SINGLE`,
  `GRIDS` and the rules themselves.

## §10 Results

- **The gate is GREEN on 20 seeds:**
  - I1 0 failures.
  - I2: the replica is RED on every seed.
  - I3 0 wrong under 2,967 reuses per seed.
  - I4: no position moved.
  - I5: no unread key.
  - I6: `step` was named on both scan seeds.
- **Tests:** `tests/test_f67_rule_fidelity.py`, 10 tests. Six were RED on HEAD
  before the fix, as their plants require.

## §11 What this does NOT do

- **It does not make martingale_dca a martingale.** That is ruling R-F67-1.
- **It does not re-judge any past row.** Which rows a stale EMA actually moved
  is unrecoverable (§2 A). Re-judging is the restatement question F29 left
  with Hussain, and this build does not answer it.
- **It does not change the six gates that clear the cache by hand.** Their
  clears are now harmless and stay.

## §12 R-F67-1's known gap, closed by measurement (2026-10-19)

The ruling's first form said, as its known gap, that under option 1 the
martingale's own drawdown profile is never measured. Hussain's standard for a
ruling (relayed by amos-assistant the same day) is that a known gap is
researched and closed or the proposal is not ready. It is closed by
`scripts/mc_f67_martingale_ladder.py`, whose record is
`artifacts/mc_f67_martingale_ladder.json`. It runs OFF the judge: no judged
row, no pool entry, nothing a loop reads.

**The ladder as simulated** is S268's mechanism: a base buy of 1 unit, then 5
safety orders each twice the last (1, 2, 4, 8, 16, 32: 63 units of capital),
each `step` below the previous fill. Everything is sold `take` above the
AVERAGE COST. Exposure is fractional (the deployed share of capital), and cash
earns nothing. It runs at 4 configs (step 0.05/0.10 × take 0.05/0.10) and 5.51
bps a side (ISUS v2's rate), on every cached daily series with at least 1,500
bars (1,158 series, last 3,000 bars each).

**Pre-registration and its three refutations.** Each refutation came from
running the PLANTS, before any real reading decided anything:
1. **A driftless LOG random walk is not a fair game in the units the ladder
   trades.** Its arithmetic price drifts up by sigma²/2 a bar, and the ladder
   read an edge there that Doob's optional stopping theorem says cannot exist.
   The null is now an arithmetic martingale (log drift −sigma²/2).
2. **A MEDIAN, or a median Sharpe, reads a martingale's fair game as an
   edge.** Many small wins and a rare ruin give a positive median and a zero
   mean. The plant statistic is now the ladder's MEAN return on its whole
   capital.
3. **An excess over holding at the ladder's own mean exposure manufactures an
   edge.** Exposure rises when a world's price falls, so subtracting
   exposure × hold return is biased upward on a fair game.

The world count was raised for the same reason: 40, then 300 worlds each read
a fair game above 2 standard errors on some config. 1,000 worlds on two seed
bases read +0.9 and −0.5 standard errors. The gate now runs 1,000.

**The plants, at 1,000 worlds** (the instrument verdict is GREEN):
- **P1:** on mean-reverting OU worlds the ladder's mean return is 1.3 to 4.9%
  a year at 40+ standard errors, and its Sharpe beats holding by 0.61 to 0.88.
  On fair-game worlds the mean return is within 2 standard errors of zero at
  every config.
- **P2:** on fair-game worlds the ladder exhausts on 90 to 100% of worlds, and
  its worst drawdown is 97%.
- **The survivorship null:** fair-game worlds kept only if they never close
  below 5%, 10% or 20% of their start, which is the survivorship a cache of
  names listed TODAY carries. There the ladder's Sharpe beats holding by +0.05
  to +0.14 at every config. **Survivorship alone makes the ladder look better
  than holding.**

**The real reading** (all 1,158 series):

| config | ladder − hold Sharpe (mean ± se) | beats hold | max DD median / p90 / worst | ladder exhausted | longest underwater (median bars) |
|---|---|---|---|---|---|
| step 0.05, take 0.05 | −0.057 ± 0.008 | 466 | 23% / 62% / 100% | 86% | 254 |
| step 0.05, take 0.10 | −0.053 ± 0.007 | 471 | 26% / 64% / 100% | 87% | 390 |
| step 0.10, take 0.05 | −0.048 ± 0.007 | 510 | 9% / 58% / 99% | 51% | 214 |
| step 0.10, take 0.10 | −0.050 ± 0.007 | 500 | 11% / 60% / 99% | 54% | 265 |

Holding's own median max drawdown is 55%. **At zero cost** the ladder still
trails holding at every config, by 0.042 to 0.050.

**Option 1 is not refuted.** Its pre-registered refutation needed the real
advantage less 2 standard errors to exceed the 10%-survivor null's plus 2
standard errors. The real advantage is NEGATIVE at about 7 standard errors
while the survivor null's is positive, so the true shortfall is, if anything,
understated. Parking forgoes no measured edge. The tail it avoids is now
measured: a worst drawdown of 99 to 100% and the ladder exhausted on 51 to 87%
of instruments.

**What this measurement does not do.**
- It prices no market impact: the deepest safety order is 32 units, and a
  real book would pay more for it, so the ladder is if anything flattered.
- It reads one sizing scheme (scale 2, five orders). A gentler scale is a
  different strategy, and S268 names a martingale, which doubles.
- The real-series mean RETURN on capital is dominated by a few series with
  data jumps (its standard error is larger than the mean). That is why the
  decision statistic is the Sharpe difference, which a jump cannot dominate.

## §13 R-F67-1 RULED, and the park as built (2026-10-19)

Hussain ruled R-F67-1 on 2026-10-19 (ledger addendum 797, verbatim "yes for
both"): park `martingale_dca` as untestable under full-or-flat sizing. The
family stays admitted, its 63 past rows are recorded as verdicts on a different
rule, and nothing is deleted. §11's first bullet, "it does not make
martingale_dca a martingale", stands. What this section adds is that the
estate now SAYS so on every cell.

**Built.**
- `config/theme_variants.yaml`: martingale_dca leaves short-term reversal's
  first pass (7 variants become 6). A dated `parked` entry carries the
  ruling, the reason (UNTESTABLE UNDER E13) and the evidence it is checked
  against.
- `adaptive_apex/research/theme_variants.py`:
  - `Parked`, and `ThemePlan.parked`;
  - `allowed` reads the park FIRST and withholds the family on every cell
    with that reason and the words "the family stays admitted";
  - `from_mapping` refuses a parked entry without its date, ruling, reason or
    evidence, a park under the wrong theme, and a family both parked and
    listed to run.
- `config/family_admissions.yaml` is untouched.
- `scripts/record_f67_parked_verdicts.py` wrote
  `artifacts/f67_martingale_dca_verdicts.json` once, through `write_record`.
  It holds the 63 judged rows by id (0 passes), the rule they judged, the
  strategy the family is named for, and CL-206's 118 duplicate sweep trial ids,
  each with its twin. It changed no store.

**What the park moves, stated.**
- **Spawning:** the creation loop's spawn path for this family is
  `scripts/loop_background.py` `f04_gate`, which asks `plan.allowed`. No other
  loop spawns it: `scripts/loop_kk_queue.py` spawns only its own convention
  families.
- **The KC4 cross-rule pool:** a parked family also leaves the cross-rule pool
  of OTHER families' KC4 bar. By `cross_rule_pool`'s own docstring that pool
  is "THE PLANNED SET", the rules the plan admits here, and a parked rule is
  not planned. No check changed, but one fewer near-buy-and-hold rule is in
  every instrument's pool. That is the consequence of the ruling, recorded as
  a LIMIT.
- **Pins:** `tests/test_f04_shape_map.py`'s count of short-term reversal's
  first pass moves from 7 to 6 with a dated note. The cap and the criterion
  are unchanged.

**Plants.** `tests/test_f67_park.py`, 9 tests. On HEAD before the park, 7 were
RED: the shipped plan ran the family, the refusals did not exist, and the
record was absent. The twins stay green there and after: the theme's siblings
still run, and the family is still admitted.
