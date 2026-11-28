# R-CL845-P1 — how a MINOR's measured cost is charged once it is re-read daily (four steps; session A8, 2026-11-18)

**The question (the S10 provisional held off Hussain's queue by amos-assistant, 2026-11-18).**
Since CL-845 (5999066e, addendum 1308), the standing loop re-reads every targeted crypto pair
once a day. The majors are charged only once a LATER read agrees with the last (CL-439,
addendum 970). A minor is charged from its NEWEST read (`cost_coverage.py` `coverage_for`, the
965 rule). So a minor's charge now moves daily, on ONE read. The minors were never asked.

The method is Hussain's, relayed 2026-11-18. The steps run in strict order, with one commit
each:
1. break-test EACH option alone, on the stores;
2. graded sources, quoted from full text;
3. refine, with a recommendation;
4. pre-register, committed before any code, then simulate.

## Step 1 — each option, alone, on the stores

**The options**, including any that appear later; each is broken on its own:

- **O1, newest read charges** (the 965 rule as it stands; the default).
- **O2, the majors' two-read rule for minors too:** a read is evidence until a read on a later
  day agrees within the record's band (`second_read`). Until then the previous charge stands.
- **O3, the median of the last k daily reads** (k chosen a priori: 5, a trading week).
- **O4, the max of the last k reads** (conservative: never charge below a recent read).

**What breaks an option.** Each is a measurement on our data, never an argument:

- (a) **churn:** how much the charge moves between reads with no real change. Two reads
  minutes apart measure pure noise. Charge churn is what flips a cost-door verdict.
- (b) **staleness bias:** how far the charge sits from the newest true state after a real move.
  October against today measures 46 days of drift.
- (c) **coverage:** what fraction of minors get a charge at all. O2 publishes nothing until two
  reads agree, and a band of hairline width (D2) may never agree.
- (d) **cost differences:** the fee component against the spread component. A fee change is
  exact, so smoothing it is pure lag.

**Data.**
- The live store `data/health/per_instrument_cost.jsonl` holds the 2026-10-01 runs (two that
  day) and the 2026-10-03 run.
- Two fresh whole-target reads were taken 2026-11-18 into scratch files, never the live store:
  `scripts/measure_per_instrument_cost.py --on 2026-11-18 --out C:/t/a8f845/read{1,2}.jsonl`,
  run back to back from the live tree.

### Results (measured 2026-11-18, ~16:50-17:03Z)

**Inputs.**
- Two reads were taken back to back, minutes apart. Each read is 3 samples 1.2 s apart, folded
  to a median by the shipped `fold_samples`.
- They are kept whole at `research/data/R-CL845-P1/read1.jsonl` and `read2.jsonl` (109 rows
  each). 106 minors were read twice; 5 targets are not listed on Kraken; UXLINK-USD had a
  one-sided book and is refused, never zeroed.
- The October history is the live store (evidence@0ad8f004625f:data/health/per_instrument_cost.jsonl).
- The script is `research/data/R-CL845-P1/step1_breaktest.py`. It is re-runnable, and its
  output is quoted below verbatim.

```
minors read twice today: 106 | with an October read: 100
(a) O1 churn |RT read2-read1| bps: median 5.20 p90 45.75 max 246.65; >5bps 54, >10bps 40 of 106
    spread-only churn: median 5.20 p90 45.75 max 246.65
(b) drift RT today - newest October (n=100): median +5.54 p10 -67.24 p90 +192.71; |drift|>10bps 66; fee tier moved for 0
    taker tiers today: {80.0: 106}
(c) O2 would charge today's read for 37 of 100; refusals by reason: [('EVIDENCE ONLY (CL-439, ledger addendum 970)', 63)]
O3 median-of-available minus newest: median -0.06 p90|.| 236.25
O4 max-of-available minus newest:    median +0.00 p90 106.29
(d) fee share of RT today: median 0.807; RT median 198.2
```

### What breaks, option by option

- **O1, newest read charges: BROKEN on churn (a).**
  - Two reads minutes apart move a minor's charged round trip by a median 5.20 bps, a p90 of
    45.75 and a max of 246.65.
  - 40 of 106 move more than 10 bps.
  - **All of it is spread:** spread churn equals round-trip churn exactly, because every
    minor's taker fee is 80 bps/side today.
  - So a daily single read hands creation a charge that moves this much with NO real change.
    My earlier reason for keeping O1 ("the fee is about 160 of 186 bps and exact") is
    **refuted by (a)**: the exact fee does not move, and the noisy part is the part that
    decides.
  - O1 does not break on (b), staleness. It is the least stale by construction.
- **O2, the majors' two-read rule: BROKEN on coverage (c).**
  - Only 37 of 100 minors would have today's read charged against their October read. The
    other 63 stay EVIDENCE ONLY.
  - **Not tested here:** what a refused minor is charged under O2. For a major the refusal
    reads ABSENT and creation charges what it charged before. For a minor with no registry
    schedule, ABSENT may mean no charge at all, which is a coverage loss on top of the lag.
  - The band it agrees within is the tick or a hairline width (D2). So agreement measures tick
    luck, not cost stability. Same-day reads can never confirm, by construction.
- **O3, median of the last k: not broken on (a) or (d), but its LAG is not measurable yet.**
  - With only October plus today as history, its distance from the newest read (p90 236 bps)
    measures the 46-day gap, not the policy.
  - A fair test needs k daily reads, which CL-845 starts producing at the next adopted release.
  - It cannot be adopted on this evidence (break-test item: small N per cell).
- **O4, max of the last k: BROKEN on cost difference.**
  - It charges a p90 of 106 bps above the newest read on the available history, and only ever
    moves up on noise.
  - It is conservative by design, but at these churn levels it ratchets every minor to its
    noisiest read.

### Options that appeared while breaking these (carried to step 3, each to be broken alone)

- **O5, more samples per read:** the same day, spaced over minutes rather than 1.2 s. It
  attacks churn at its source, and it is also D2's width problem (`spread_width_is_lower_bound`
  on 1.2 s samples). The two scratch reads pooled are a 6-sample read over ~13 minutes, so its
  churn can be measured only with a further pair of reads.
- **O6, newest read for the FEE, smoothed spread (O3's median) for the SPREAD:** it keeps a fee
  change exact and immediate, (d) says the fee is 0.807 of the round trip, and it damps only
  the noisy component.

### Step 1 verdict

- O1 is broken on churn, O2 on coverage and O4 on cost. O3 cannot yet be judged (small N).
- O5 and O6 are new and go to step 2.
- **The provisional as first raised (keep O1) does NOT survive step 1.** The 965 rule stands
  meanwhile, as the assistant said. Nothing changes in code until step 4's pre-registration.

## Step 2 — graded sources, quoted from full text (2026-11-18)

**How they were gathered.** A research-leg agent did the searching. Each quote below is as
fetched. Where only the abstract could be read, the row says so: an abstract-only row informs,
and it decides nothing.

| Grade | Source (depth read) | Verbatim | What it bears on | Scope limit |
|---|---|---|---|---|
| A | Brauneis, Mestel, Riordan, Theissen, "How to measure the liquidity of cryptocurrency markets?", *J. Banking & Finance* 124 (2021) 106041 (FULL TEXT) | the quoted spread of *"each order book snapshot, divided by the quote midpoint… and averaged over all observations in the interval"*, with *"an order book snapshot every nine seconds on average"*. Table 3, daily quoted spread in bps, mean / s.d. / median: Bitstamp 6.553 / 3.270 / 6.377; Coinbase Pro 0.636 / 3.965 / 0.194 | The benchmark AVERAGES every snapshot in the interval, never one read. Day-to-day dispersion is large (Bitstamp s.d. about half its mean), and it has heavy right tails (Coinbase s.d. about 6× its mean) | BTC and ETH on three venues, 2017-12 to 2019-12. Not minors, not Kraken |
| A | Chordia, Roll, Subrahmanyam, "Order Imbalance, Liquidity, and Market Returns", working paper 2001, published JFE 2002 (FULL TEXT) | *"QSPR_t: the quoted bid-ask spread averaged across all trades on day t."* *"Changes in the quoted spread are significantly negatively autocorrelated at lags of one and two days"* (Table 1, lag-1 −0.321) | Day-to-day spread moves partly REVERSE, so part of a day's move is transient. That is the condition under which a k-day median (O3, O6) lowers the error | Market-wide NYSE value-weighted spreads, 1988-98. Not thin names |
| A | Dyhrberg, Foley, Svec, "How investible is Bitcoin?", *Economics Letters* 171 (2018) 140-143 (ABSTRACT ONLY) | *"the highest trading activity, highest volatility and lowest spreads coincide with US market trading hours."* | Crypto spreads have an hour-of-day shape. A read at a FIXED clock time carries a bias that a median across days does not remove (it bears on O5) | BTC, three US exchanges |
| A | McInish & Wood, "An Analysis of Intraday Patterns in Bid/Ask Spreads for NYSE Stocks", *J. Finance* 47(2) (1992) 753-764 (ABSTRACT ONLY) | time-weighted spreads show a *"crude reverse J-shaped pattern"* | The classic case for time-weighting, and for the time-of-day dependence | NYSE about 1989, with a session close. Crypto runs 24/7 |
| B | Coin Metrics, "Liquidity metrics" documentation (PRIMARY; Coin Metrics SELLS market data) | *"The 1-minute metric is the simple arithmetic mean of every quote update received for the market during that minute."*; the daily value is the mean of 24 hourly values; *"The spread average weights quote updates, not time."* | A commercial daily spread is built from every minute of the day, never from snapshots | A vendor's own convention, with no error measure |
| A | **Argues the other way:** Petersen & Fialkowski, "Posted versus effective spreads: Good prices or bad quotes?", *JFE* 35(3) (1994) 269-292 (ABSTRACT ONLY) | *"For most orders, the effective spread averages half the posted spread."*; *"only 10 to 22 % of the increase appears in the effective spread"* | A wider posted quote passes through only weakly to the cost actually paid. Charging the posted spread, and above all its MAX (O4), overstates the cost | NYSE retail orders with specialist price improvement. Kraken has no specialist |
| A | **Argues the other way, the other direction:** Brauneis et al. 2021, as above (FULL TEXT) | daily means in bps, quoted vs effective: Bitfinex 0.721 vs 1.040; Coinbase Pro 0.636 vs 1.173; Bitstamp 6.553 vs 6.99 | On crypto venues the averaged QUOTED spread UNDERSTATES the effective spread. On the thinner venue the two are close | Majors only |
| E | No source found: how much quoted spreads vary within a day and between days for THIN crypto pairs | searched, with none found (the agent's queries are recorded in its report) | Our 106-pair measurement (step 1) is the only figure in scope. O5's sampling span and the hour of the read are worth pre-registering as an experiment | — |

**What step 2 settles and what it leaves open.**

- **Agreed by every source that measures:** a spread for costing is an AVERAGE over many
  snapshots or quotes in the day (Brauneis, Chordia, Coin Metrics, McInish-Wood). None uses
  one read a day.
  - This confirms step 1's break of O1, from outside: our one read is 3 samples in 2.4 s.
- **Smoothing across days is supported:** spread changes reverse at lags 1-2 (Chordia), which
  favours O3 and O6.
- **The mean or max is NOT supported:** heavy right tails (Brauneis' Coinbase) mean a mean,
  and a fortiori a max (O4), is driven by spikes, while a median is not. This repeats step 1's
  break of O4.
- **Time of day is a separate bias:** spreads depend on the hour (Dyhrberg, McInish-Wood). A
  median across days at a fixed hour keeps it. Only spreading samples through the day (O5)
  removes it.
- **Direction of bias, unsettled:** NYSE effective is about half of quoted, while liquid crypto
  effective is above quoted. Neither is measured on Kraken minors. The charge stays the quoted
  spread (the ruled measure), and this is NOT re-opened here.

**Agreement:** our own measurement (step 1) and the graded sources AGREE that one read a day is
too noisy to charge from, and that a median beats a mean or a max. They also agree that
smoothing across days is supported (Chordia's reversal) and that the fee needs no smoothing
(it is exact). They DISAGREE, or are silent, on two points:
- the size of the hour-of-day bias for thin pairs (no source; our data has one hour);
- whether quoted over- or understates the paid cost (opposite findings, NYSE vs crypto).

Step 3 refines on that; step 4's simulation and pre-registration test O5 and O6.

## Step 3 — refine, and the recommendation (2026-11-18)

### O6 broken alone on the stores (it appeared at step 1)

Script: `research/data/R-CL845-P1/step3_o6.py`. Read2 is treated as the read after read1, and
each minor's history is its October reads (evidence@0ad8f004625f). Output, verbatim:

```
O1 newest: n=100 churn median 5.20 p90 47.38 max 246.65; >10bps 37
O6 fee newest + median spread (history H): n=100 churn median 4.66 p90 96.35 max 6556.80; >10bps 30
```

**O6 is BROKEN at small N:** it is better in the middle and much worse in the tail.
- The history mixes 46-day-old reads with today's. With 3-5 values, the median flips between
  the two levels.
- An even count averages two values, one of them an outlier spread (the max quoted spread
  today is 18,095 bps).
- So O6 needs k RECENT daily reads, an odd k, and nothing older than k days. Until then it
  would fall back to O1, with O1's churn.
- It cannot be judged until CL-845's daily reads exist (step 2's Chordia reversal still favours
  it once they do).

### Refinement: O5 at no extra cost (O5')

- **Today:** `run_once` takes each pair's 3 samples 1.2 s apart (2.4 s of book), then moves on.
- **O5':** take the SAME calls in THREE PASSES over the target list. Each pair's 3 samples then
  lie a full pass apart, about 2.5 minutes on 106 pairs.
  - Same call count and the same 1.2 s spacing, so the rate budget is untouched.
  - The shipped `fold_samples` median is unchanged.
- **What it fixes, and why the sources say it should:**
  - It averages over minutes of book rather than one instant. That is the direction of every
    measuring source in step 2: Brauneis' ~9 s snapshots averaged over the interval, and Coin
    Metrics' minute means.
  - It also gives D2 a real width (`spread_width_is_lower_bound` comes from 1.2 s samples).
  - It does NOT fix the hour-of-day bias (one cycle a day, at a fixed hour). That stays a
    graded-E question.
- **Pre-mortem:**
  - Thin books may be refreshed rarely, so even 2.5 minutes may not decorrelate them. In that
    case O5' does not move churn, and that is the finding.
  - A pass interrupted by a kill leaves some pairs with fewer samples. `fold_samples` already
    records `samples_taken`, and CL-845's per-row append would become per-pair-at-pass-3.

### Recommendation

**O5' (three passes), with the charge left as the 965 rule (the newest read).** Reasons:
- step 1 shows the noise is inside one read;
- step 2 says a costing spread is an average over time;
- O5' is the only option that attacks the noise at its source, costs nothing extra, and
  re-opens no ruling (the charge rule is untouched, and only how one read is sampled changes).

O6 is re-broken once 5 recent daily reads exist. O2 and O4 stay rejected.

**What decides it (step 4 pre-registers this before any code):**
- O5' must cut the minutes-apart churn p90 by at least half against O1's measured 45.75 bps.
  The bar is chosen a priori: a half is the smallest cut that moves the >10 bps count
  materially.
- It must be measured on two O5'-style read pairs.

**Agreement:** step 1 (our stores), step 2 (graded sources) and this step's O6 break agree that
the noise is inside the single read and that averaging over time is the remedy. They DISAGREE
on whether averaging across DAYS (O6) is safe now: the sources favour it in principle, and our
stores break it at today's small N. The hour-of-day bias is unmeasured by all three.

## Step 4 — PRE-REGISTRATION (committed before any code; 2026-11-18, A8)

**Hypothesis H1.** Sampling each minor's 3 Depth reads ONE PASS APART (O5') instead of 1.2 s
apart (today's arm, A) cuts the minutes-apart churn of the charged round trip.

**The real-book experiment (E1).**
- **Arms:** A is the shipped `run_once` (3 samples in a row). B is O5' (the same calls in three
  passes over the targets).
- **Order:** A1, B1, A2, B2, A3, B3, A4, B4, taken back to back from the live tree into SCRATCH
  files only (never the live store). Interleaving puts both arms at the same hours.
- **Pairs:** A1/A2 and A3/A4 for A; B1/B2 and B3/B4 for B.
- **Metric:** per minor, |RT(x2) − RT(x1)| in bps, over the minors read in all 8 runs. Per arm
  and per pair-set, report the median, the p90 and the count above 10 bps.
- **PASS:** in BOTH pair-sets, p90(B) ≤ 0.5 × p90(A), and median(B) ≤ median(A).
- **FAIL:** in either pair-set, p90(B) > 0.8 × p90(A). The bars were chosen a priori: half is
  step 3's bar, and 0.8 is the line below which the gain is too small to justify a change to
  the sampler.
- **INCONCLUSIVE:** anything between, OR fewer than 80 minors read in all 8 runs. An
  inconclusive result is reported as such and is NEVER rounded to a pass.
- **No re-run to a pass:** the runs are taken once. A failed run is recorded with its cause and
  is not replaced silently.

**The simulation (S1), for the measurement's power: `scripts/mc_cl845_p1_sampling.py`,
carrying an `R24` literal.**
- **Worlds:** per pair, a spread process that is AR(1) in continuous time with a decorrelation
  time τ, drawn a priori from {2 s, 30 s, 150 s, 600 s, ∞}. The noise level and the pair count
  (106) are taken from step 1's measured distribution.
- **Sampled as both arms:** A takes 3 samples 1.2 s apart, and B takes 3 samples 150 s apart.
- **Plants:**
  - RED: τ = ∞, a frozen book. B must NOT pass, because no sampler can help a book that never
    moves.
  - GREEN: τ = 2 s. B must pass.
- **Seeds:** fixed 7 and 11, plus one fresh seed. Each must reproduce exactly.
- **What S1 settles:** whether E1's bar CAN tell a real gain from none at N=106 and two
  pair-sets. If S1's GREEN plant fails the bar, the bar is too strict for the sample, and E1's
  bar is NOT then loosened. E1 runs as registered, and a fail is reported with S1's power beside
  it.

**What may change the shipped code, and what may not.**
- Only on an E1 PASS does the sampler of `scripts/measure_per_instrument_cost.py` become O5'.
  That is a change to how ONE read is sampled, and it goes to Hussain as a recommendation
  through amos-assistant.
- The 965 charge rule is untouched in every outcome.
- O6 is re-broken only once 5 recent daily reads exist.
- **Not re-opened:** the quoted spread as the charged measure; CL-439's two-read rule for the
  majors.

**Materiality.**
- A PASS halves the p90 churn: about 23 bps less movement of a minor's charge at the 90th
  percentile, at an unchanged call count.
- A FAIL leaves the sampler as it is. The provisional then goes to Hussain as "the newest-read
  churn is a known limit, measured", with this note.

### Step 4, S1 result: the POWER of E1's bar (2026-11-18)

- **Inputs:** `scripts/mc_cl845_p1_sampling.py`, with the fixed seeds 7 and 11 and the fresh
  seed 20261118. It is GREEN, and each seed reproduces exactly.
- **Output:** kept verbatim at `research/data/R-CL845-P1/s1_output.txt`.
- **Deviation from the pre-registration, stated:** τ = ∞ is degenerate. A frozen book has zero
  churn in both arms, so 0 ≤ 0.5 × 0 would read PASS. The RED plant is τ = 10,000 s instead.

**Plants:**
- RED, τ = 10,000 s: never PASS (FAIL on all three seeds).
- GREEN, τ = 2 s: B's p90 is below A's on all three seeds.

**THE POWER FINDING:** E1's registered bar has LOW POWER at N = 106 with two pair-sets.
- Even where B is genuinely better (τ = 2 s), the p90 ratio B/A ranges from 0.43 to 0.85 over
  the seeds. The bar reads PASS on 1 of 3 seeds, INCONCLUSIVE on 1 and FAIL on 1.
- At τ = 30-150 s it reads mostly INCONCLUSIVE.
- So a real gain will most likely NOT clear the bar.

**What follows, as registered:**
- The bar is NOT loosened. E1 runs as registered and its result is reported with this power
  beside it.
- An E1 FAIL or INCONCLUSIVE therefore does NOT show that O5' is useless. It shows that this
  experiment cannot see a gain of this size.
- The honest next measurement is more pair-sets, which become possible once the daily reads
  accumulate. That is a future pre-registration, not a re-run of this one.

### Step 4, E1 result: the real books, scored by the REGISTERED bar (2026-11-18, 17:13-18:09Z)

- **Inputs:** 8 interleaved scratch reads, A1 B1 A2 B2 A3 B3 A4 B4, about 7 minutes each, kept
  whole in `research/data/R-CL845-P1/e1/` (times in `run_times.txt`).
- **Arm A:** the shipped `run_once`.
- **Arm B:** `research/data/R-CL845-P1/o5_read.py`, three passes of about 138 s each. Its exact
  as-run text lands with its write declared to the record census, which is held by A9 when
  this is written.
- **Score:** `score_e1.py`, verbatim output in `e1_score.txt`:

```
minors read in all 8 runs: 106
pair-set 1: A median 6.56 p90 50.85 >10 43 | B median 4.52 p90 26.92 >10 34 | p90 B/A 0.529
pair-set 2: A median 3.96 p90 50.08 >10 37 | B median 3.11 p90 48.85 >10 36 | p90 B/A 0.975
E1 VERDICT (registered bar, 226a6213): FAIL
```

**Reading it, without re-scoring it.**

**E1 FAILS** under the registered bar: pair-set 2's p90 ratio of 0.975 is above 0.8.

- **Pair-set 1** came close to a PASS: 0.529 against the 0.5 bar.
- **The medians are lower under B in BOTH sets:**
  - set 1: 6.56 → 4.52;
  - set 2: 3.96 → 3.11.
- **The count above 10 bps** fell in set 1 (43 → 34) and barely moved in set 2 (37 → 36).
- **S1 said** a bar this strict passes 1 time in 3 even when the gain is real.
  - So this FAIL does not show that O5' is useless.
  - It shows that O5' does not reliably cut the TAIL of the churn on these books.
  - The tail is what moves cost-door verdicts.

**What follows, as registered:**
- The shipped sampler is NOT changed.
- The 965 charge rule (the newest read) stands.
- The provisional goes to Hussain as a MEASURED known limit:
  - a minor's charge moves a median of about 4-7 bps between reads minutes apart;
  - at p90 it moves about 50 bps, and neither the samplers nor the smoothers tried here
    reliably cut that tail;
  - O6 (a median across days) is re-broken once 5 recent daily reads exist, under a new
    pre-registration, never by re-running this one.

**Agreement (final):** the stores (steps 1 and 3), the graded sources (step 2), S1 and E1
agree that the noise is real and lives inside the single read. They also agree that a median
beats a mean or a max. They disagree on whether averaging over minutes REMOVES the tail: the
sources say average over the day, and E1 shows minutes were not enough on one
of the two pair-sets. What remains untested, by any leg, is averaging over the whole day or across
days.
