# F04-SHAPE-MAP-COVERAGE: three ruled effects the hunt cannot test (CL-1176, CL-1177, CL-1178)

Session A1, worktree wt-A1, 2026-12-22. Hand: F04-SHAPE-MAP-COVERAGE#5 (batch B-2026-12-21, Hussain
"okay approved"). Asks carried: **R-CL1176-1** (how a low-turnover cross-sectional effect is evidenced),
**R-CL1178-1** (a 12-1 cs_momentum convention version, and on which members), **R-CL1177-1** (whether
ISUS.LSE may be offered to `vrp_timing` alone). Each step below is its own commit (the four-step method;
`tools/ask_readiness.py` reads the order from git).

**Four-step: step 1 of 4**

Measurement script, read only on the live tree's stores: `research/data/R-F04-cs/step1_feasibility.py`;
outputs `research/data/R-F04-cs/step1_2026-12-22.json` and `step1_2026-12-22_unbalanced.json`. It
computes NO return, Sharpe or edge figure for any candidate convention: a figure on the held-out window
before a counted trial would be an uncounted look (break-test items "reused holdout", "uncounted trials").

## 1. Step 1 — each option broken alone on our stores

### 1.1 CL-1177 (`vrp_timing`): the row's own diagnosis does not survive the store

The row says the family "has never been offered a cell" because SPUS.US, HLAL.US and ISUS.LSE are not in
the daily hunt. **Route step 5 (the store that records what happened) contradicts it.**
`data/loop_state/bg_parked.jsonl` holds 13 `vrp_timing` park rows at interval `1d`, every one
`"gap": "VARIANT_CAP"`, from 2026-10-13 to 2026-12-07, e.g. the newest:
*"58 variants spent on this instrument; MinBTL cap 24 on 1.74 holdout years"* (SPUS.US, 2026-12-07) and
*"55 variants spent on this instrument; MinBTL cap 27 on 1.85 holdout years"* (HLAL.US, 2026-12-02).
The cell IS reached at 1d and is parked before its trial; `bg_progress.jsonl` holds 0 rows because a park
writes no progress row. Session A1 recorded the same reading on 2026-11-17
(`research/R-CL512-spawn-provenance-i7.md`: *"vrp_timing's zero is the variant cap parking it before
spawn, not a convention refusal"*). By R4 clause (a) the contradiction is the finding.

Measured (step1 JSON, `vrp_budget`), trial keys by interval:

| instrument | trial keys | 1d | sub-day | latest vrp park | daily history |
|---|---|---|---|---|---|
| SPUS.US | 58 | 9 | 49 | 2026-12-07 VARIANT_CAP, cap 24 | 2019-12-18 .. 2026-12-07, 1,751 bars |
| HLAL.US | 55 | 9 | 46 | 2026-12-02 VARIANT_CAP, cap 27 | 2019-07-16 .. 2026-12-07, 1,860 bars |
| SPY.US (research proxy of SPUS) | 64 | 15 | 49 | none (not in scope) | 1993-01-29 .. 2026-12-21, 8,532 bars |
| ISUS.LSE | 0 | 0 | 0 | none (never offered) | 2008-01-22 .. 2026-12-07, 3,763 bars |

The cap's scope, "the instrument, across families and bar sizes", is RULED (CL-41 (ii), addendum 665,
as `research/R-CL1349-variant-count-at-trial.md` line 33 records). The SPUS and HLAL budgets were spent
before the family's first visit: the first `vrp_timing` park (2026-10-13) already reads 58 and 55.

Options, each broken alone:
- **O1 leave it.** The two reached instruments need cap >= 59 and >= 56; the cap rose 22 -> 24 in two
  months on SPUS, so the family stays parked for decades. Breaks: a ruled effect stays untested, and since
  CL-1345 the coverage page says so (LIVE_PARKED) rather than hiding it.
- **O2 the row's own fix, "route the three funds to the daily hunt".** Breaks on the store: SPUS and HLAL
  are already in it (13 parks at 1d). It changes nothing.
- **O3 exempt a scoped family from the cap, or count the cap per bar size.** Breaks: re-opens CL-41 (ii)
  (a settled ruling), and the counting literature (step 2) counts trials by data set, not bar size.
- **O4 widen the scope to SPY.US** (VIX is the S&P 500's own implied volatility; SPY trades via SPUS).
  Breaks: SPY.US has 64 trial keys, also over any cap its 1d holdout would give. Spent.
- **O5 offer ISUS.LSE to `vrp_timing` ALONE** (the one scoped instrument with a fresh budget, 0 keys,
  18.9 years of daily bars). Breaks found: (a) admitting ISUS.LSE to the universe generally would let the
  16 price families spend its budget exactly as they spent SPUS's; only a scope-only offer survives;
  (b) ISUS's eligibility record is CONDITIONAL and says *"Not an assertion that ISUS is cleared as a wave-1
  backtest candidate"* (`compliance/eligibility_registry.py`, `interim_isus_ibkr`), so the offer touches
  the screen's own reservation: a universe and compliance call, which the drill's step 6 parks for the
  sitting; (c) clock: ISUS closes 16:30 London, VIX at 16:15 New York, so a same-date join pairs a VIX
  close with an ISUS close 4h45m EARLIER; the rule must read the prior VIX date (series_clock's
  date-join rule).

### 1.2 CL-1176 (`low_vol_rank`): the per-instrument cell is the wrong unit, and the bucket route has a second break

Re-read on the row's own figures: JNJ 6, KO 5, PEP 7, XOM 11, PG 16 completed round trips over ~6,977 dev
bars, against a 30-trip floor (`MIN_TRADES = 30`, chosen a priori as the CLT rule of thumb).

- **O1 leave it.** 0 judged rows ever; the theme reads LIVE_PARKED since CL-1345.
- **O2 lower the floor for this family.** Breaks: re-opens an a-priori figure in a decision path (drill
  step 6, a NEW NUMBER), and the row itself rules it out. At 5 to 16 trips the per-trip mean has no CLT
  support whatever the floor says.
- **O3 the hold route (CL-74).** Breaks: `research/hold_route.py` nominates a premium the sweep FOUND as a
  buy-and-hold; low-vol membership switches (median turnover 9.1% of the quintile per monthly rebalance),
  so it is not a hold, and nothing has been found to nominate.
- **O4 the cross-sectional bucket route** (rank the PASS peers monthly by trailing volatility, hold the
  bottom quintile equal weight, judge the portfolio stream against 1/N and the singles by R-CL-28's
  simplicity gate, the route `cs_momentum` already rides; the observation is the portfolio's daily return,
  not a round trip). **Broken on our stores as the code stands:** `cs_momentum._aligned_closes` INTERSECTS
  the members' dates. On the 58 PASS peers that leaves **633 shared bars from 2024-03-27** (the youngest
  member sets the start), **6 development rebalances**; the same 58 members, sorted among those ALIVE at
  each date, give **432 monthly rebalances with >= 10 ranked peers since 1990-12-31, median 51 peers**.
  The intersection discards 98.6% of the sort's history. So O4 survives only with an unbalanced-panel sort.

### 1.3 CL-1178 (`cs_momentum`): the 12-1 version, and the bucket it would run on

- **O1 leave it** (one verdict, on a 12-bar convention its own docstring flags as near reversal).
- **O2 a 12-1 convention version on ebkt-001 as it stands.** Broken on our stores: `bucket_cut_v1.json`'s
  ebkt-001 now holds **184 members: 80 `.US`, 84 `.CC`, 18 `.FOREX`, 2 `.LSE`**. A momentum sort across
  crypto, currencies and equities ranks volatility as much as momentum (the crypto names' 12-month
  returns dwarf the rest), and Jegadeesh-Titman's effect is a cross-section of STOCKS. The intersection
  panel over the 180 cached members is **0 shared bars** (crypto's calendar and the equities' never
  intersect on enough members). The 2026-09-04 spawn ran on an 88-member freeze of an older cut.
- **O3 a 12-1 version on the bucket's equity members, sorted unbalanced.** The 12-1 formation needs 273
  bars before the first sort; unbalanced over ebkt-001 it ranks from 1991-01-21 with a median of 81 peers
  (the equity-only count is the build's to measure; the 80 `.US` members are the candidate).
- **O4 put cs families in the standing hunt (re-judged each sweep).** Breaks: re-judging a growing window
  every sweep re-reads the held-out window (reused holdout), each re-judgement is a KC4 trial, and the
  standing hunt is a ruled scope; a ONE-OFF counted spawn per convention version is the ratified shape
  (addendum 196: *"a longer formation ... as a NEW convention version with new trials, never an edit"*).

RULINGS: none yet (step 1 records breaks; the recommendation is step 3).
