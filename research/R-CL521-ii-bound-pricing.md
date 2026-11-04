# R-CL521-ii — how a sub-day decision whose delay bound exceeds its bar is priced

*CL-521 question (ii), measured for Hussain's presentation. Handed on his word,
2026-11-04, under F131#3. Session adaptive-apex-oneclick-prod-c5. Research only:
nothing here changes code, and no ruling is self-resolved.*

## §0 Pre-registration (fixed before any price was read)

**The question.** R-CL517-2's NO_FINE clause prices a decision whose delay bound
exceeds its bar at the next close. R-CL517 §6 measured that as optimistic. Three
candidates price the SAME decisions:

1. **SAME-SERIES.** The first close of the decision's own series at or after
   decision + bound.
2. **COARSER.** The first 1h close at or after decision + bound.
3. **NEXT CLOSE.** The series' next close, as today.

**Truth.** The 1-minute store (`adaptive_apex/series/minute_bars.py`), read at the
first minute close at or after decision + bound.

**Scope, and it does not extend further.** One week, 2026-10-26 to 2026-10-31, the
store's whole coverage, and three instruments: SPY.US, EURUSD.FOREX, BTC-USD.CC.

**Bounds.** 3,660 s and 900 s, as handed, plus 1,800 s, added here to see the
crossover.

**Decision sets, on the 15m caches:**

- **FAMILY.** `intraday_momentum`'s entries and exits, both grid points, read as
  position changes from the shipped rule. N is small by construction, at most a
  few per day, and is stated.
- **RANDOM.** Every 15m close in the week is one decision, with a seeded random
  side. Seeds 521, 11 and 20261104.
- **TREND.** Every 15m close, side = the sign of that bar's own return. Added here,
  before the run, because random sides make every candidate's signed mean about
  zero by construction, so RANDOM alone cannot show optimism.

**Statistic.** Signed fill error in bps, `side × (candidate − truth) / truth × 1e4`,
so positive means the candidate charges MORE than truth (adverse, pessimistic) and
negative means it flatters the decision. Mean and p90, per candidate, instrument,
bound and set. Mean and p90 of the absolute error are reported beside them, since
RANDOM's signed mean is expected to tie.

**Comparison.** On the decisions where all three candidates and truth are defined,
so each candidate is judged on the same set.

**Materiality.** The week's own standard error is the sd of the daily means over
sqrt(days). A candidate is preferred only if its mean error is closer to zero than
the next by more than the larger of the two candidates' standard errors. Otherwise
they tie, and a tie goes to the pessimistic side: the tied candidate with the most
positive signed mean. The same rule is applied separately to mean absolute error.

**UNDEFINED.** Recorded per candidate and bound:

- on a session venue, no bar of the decision's own session closes at or after
  decision + bound (1 and 2), or the next close lies in a later session (3);
- no truth, because decision + bound is past the store's end.

Each carries what it falls back to and is excluded from the comparison.

**Two checks that qualify the table, computed and reported, deciding nothing:**

- **Clock and feed basis.** Each cached close against the minute close at its
  `close_instant`, per instrument and series. The minute feed is not the bar feed
  (`adaptive_apex/series/minute_bars.py`, *"THE FEEDS ARE NOT SPLICED"*), so a
  candidate's error holds feed basis as well as timing.
- **Timing only.** Each candidate's INSTANT read in the minute store, which removes
  the basis and leaves pure timing error.

**What this cannot show.** It is one week, in one volatility state, with overlapping
windows and only five daily means behind every standard error. It measures what
each rule charges against a price at the bound. It does not measure whether a fill
at the bound was achievable, or a strategy's edge. No return of any strategy is read.

## §1 The result

Record: `artifacts/cl521_ii_bound_pricing_2026-11-04.json`, from
`scripts/measure_cl521_ii_bound_pricing.py`, measured on the store's one week.
Candidates: 1 same series, 2 the 1h close, 3 the next close. Error is in bps
against the minute price at decision + bound.

**At a bound longer than the bar (3,660 s), every 15m close as a decision, random
side (seed 521). The absolute columns do not depend on the side.**

| instrument | n | mean \|error\| 1 / 2 / 3 | p90 \|error\| 1 / 2 / 3 | signed mean ± se 1 / 2 / 3 |
|---|---|---|---|---|
| SPY.US | 105 | **6.62** / 8.34 / 12.73 | **13.4** / 18.4 / 27.4 | +0.49±0.83 / +0.77±1.19 / +1.47±0.64 |
| BTC-USD.CC | 476 | **13.64** / 21.50 / 26.28 | **29.5** / 49.5 / 59.5 | +0.42±0.54 / +0.13±0.91 / -4.78±1.31 |
| EURUSD.FOREX | 460 | **3.41** / 3.85 / 5.53 | **6.7** / 8.2 / 11.2 | -0.09±0.17 / -0.45±0.25 / -0.31±0.39 |

EURUSD's errors hold a feed basis (below). With it removed, in the timing-only arm,
its mean absolute error reads 2.56 / 3.23 / 4.56.

**The crossover.** Candidate 1 and candidate 3 are the same fill wherever the bound
is no longer than the bar: at 900 s on 15m bars they are identical, with timing
error 0.00. They part once the bound exceeds the bar. At 1,800 s candidate 1 reads
0.00 timing error, but only because 1,800 s is an exact multiple of the bar; 3,660 s
is the honest case, a residual of up to one bar. Candidate 2 is worse than candidate
1 at every bound on the absolute error. Against candidate 3 it is much worse at
900 s (SPY 7.64 against 0.02), about level at 1,800 s (SPY 7.22 against 7.38) and
better at 3,660 s (SPY 8.34 against 12.73).

**The pre-registered rule, as it fell.**

- **On the signed mean it does not select a candidate.** Nearly every comparison
  ties, and the tie-break to the most positive mean changes with the random seed:
  at 3,660 s SPY picks 2, 3, 3 across the three seeds, and BTC picks 1, 1, 2. That
  is noise, as §0 expected for random sides. TREND, the set added to show optimism,
  also ties: at 3,660 s the next close reads -0.92±0.96 on SPY and -2.06±3.03 on
  BTC. **So one week does not reproduce R-CL517 §6's finding that the next close is
  optimistic.** It neither confirms nor refutes it: a signed bias of a few bps is
  inside this week's noise.
- **On the absolute error it selects candidate 1.** At 3,660 s it is clear on all
  three seeds for SPY and BTC. On EURUSD the fill arm ties it with candidate 2 on
  all three seeds (the tie-break names candidate 2 on one of them), and the timing
  arm, with the basis removed, selects candidate 1 clearly on all three.
- **FAMILY cannot decide anything.** It holds 4 decisions on SPY, 6 on EURUSD and 4
  on BTC, in the week.

**UNDEFINED, which is the finding that matters most for the family.**

- **SPY at 3,660 s: all 4 family decisions are undefined for candidates 1 and 2**,
  because decision + bound lies after the session's close. At 1,800 s, 2 of 4 are.
  On today's bound, the fallback is what prices this family on its own venue.
- Across every SPY bar at 3,660 s, 26 of 131 are undefined for candidate 1 and 23
  for candidate 2. Candidate 3 is undefined for 6: the next close lies in a later
  session or across a closure.
- EURUSD at 3,660 s: 5 for candidate 1, 6 for candidate 2 and 1 for candidate 3,
  each across a market closure. BTC: none.
- **Named by candidate 1's rule, the fallback is the next close: a fill EARLIER than
  the bound allows, on a trade that could not have filled in the session at all.**
  A fallback to the next close keeps pricing it. Whether such a decision should be
  priced or held is a separate question from (ii), and is Hussain's. The answer
  CL-521 (i) gave, a smaller bound, is what shrinks this set.

**The feed basis, measured.** SPY's and BTC's cached closes equal the minute close at
each close instant: median gap 0.00 bps, so the clock reading is right on both. On
EURUSD the 15m close sits above the minute close on 99.4% of 469 bars, by a median
+2.74 bps, every day of the week (+2.64 to +2.84). That is a LEVEL between the two
feeds, not noise, and it is about twice the 1.40 bps spread registered for the pair.
It cancels across a round trip only when both legs are priced from the same feed.
Logged as its own fault rather than folded in here.

**Reconciled, and the grades.**

| grade | source | finding | used for |
|---|---|---|---|
| A | Perold, *The Implementation Shortfall: Paper versus Reality*, J. Portfolio Management 14(3), 1988 (cited from memory, not re-read in this session) | the cost of a decision is measured against the price when it was made, and delay is a part of it | why truth is the price at decision + bound, and why a rule that fills earlier than the bound understates delay cost |
| E | this note's one week, 15m, three instruments | §1 above | a measurement to pre-register against more weeks, not a settled rate |

The opposing evidence is this note's own signed arm: the measured optimism of the
next close does not appear in this week. So the recommendation below does not rest
on bias. The simulation behind that claim is R-CL517 §5 and §6, not this note.

**Agreement:** the code (`adaptive_apex/research/fill_convention.py`'s NO_FINE
clause) charges the next close, the record (R-CL521 §6) recommends candidate 1, and
this measurement supports candidate 1 on dispersion only, not on bias. They disagree
on how much is known: R-CL521's reason was pessimism, which one week could not show.

## §2 Recommendation, for Hussain

**Candidate 1, on a narrower ground than R-CL521 stated.** A bound longer than the
bar is priced from the first close of the same series at or after the bound. On the
absolute error it cuts the next close's error by about half at 3,660 s: mean 6.6 vs
12.7 bps on SPY and 13.6 vs 26.3 on BTC, with p90 about half too. It equals the next
close whenever the bound fits inside the bar, so nothing changes below that.
Candidate 2 is dominated. Its ground is accuracy against the bound, not pessimism:
the week shows no reliable sign on any candidate.

**Three limits to read it with.** It is one week and three instruments. On the
family this measure exists for, on SPY at today's bound, candidate 1 never applies,
so the fallback decides the price. And its fill is up to one bar later than the
bound, so it still misses the price at the bound, by 6.6 bps on SPY in this week.
