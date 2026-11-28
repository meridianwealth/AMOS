# R-CL517: the first sub-day family, its session clock and its fill

*2026-11-03, session adaptive-apex-oneclick-prod-e0, cluster F131-INTRADAY-HORIZON
(fault CL-517, logged by amos-assistant the same day). The ledger addendum is the
record; this note is the reasoning.*

*Rulings:*
- *R-CL517-1 (the venue scope, ledger addendum 1056) and R-CL517-2 (the delay
  bound, addendum 1057) are Hussain's.*
- *R-CL517-3 (the admission beyond the momentum pair) and R-CL517-4 (an
  exchange's intraday bar priced inside its session) are this session's,
  self-resolved and PROVISIONAL, IN FORCE, AWAITING PRESENTATION.*

*The pre-registration and its three amendments are in
`artifacts/cl517_intraday_2026-11-03/`.*

## 1. The fault, re-verified (station 1, R4 step 1: our own cache first)

| Claim in the row | Measured 2026-11-03 | Verdict |
|---|---|---|
| no family on the menu holds inside one trading day | every family in `EFFECTS` is a daily rule applied to whatever bars it is handed; `family_scope` scopes the newer ones to 1d | HOLDS |
| the judge prices every sub-day decision at the next close | the delay record is ABSENT, so `measured_latency_s` returns none and every intraday bar falls back (NO_LATENCY) | HOLDS |
| (not in the row) a rule could not even FIND the session's first half-hour | EODHD's 15m bar is every third 5m bar by POSITION (`market_data._eodhd_intraday`: ``series = series[k - 1::k]``), stamped with that 5m bar's start. Its phase moves at every gap: SPY's 15m stamps sit on all twelve 5-minute offsets (3,300 to 4,050 each), as do EURUSD's, CHFZAR's and AMD's. Binance's 15m (crypto) is clean. The 4h and 8h bars of both vendors are every 4th or 8th 1h bar by position. | **NEW, a defect**, logged through the door |
| (not in the row) the plan's 4h and 8h close instants | `_continuous_plan` added 4 or 8 hours to the stamp; a positional 4h bar closes ONE hour after its stamp | **NEW, a defect**, fixed in this diff (no plan reached it: no delay was bounded) |
| (not in the row) the judge's finer bars for a 15m decision | the 1h file; a 1h close cannot lie inside the next 15m bar, so every 15m decision would fall back NO_FINE even with a measured delay | **NEW**: the minute store below |

**Who consumes the columns (R4 step 4).**
- The paper twin replays a family through `run_specifications.SINGLE` with its
  frozen params (`t0_parity._rule_signals`). So the new family replays in paper with
  no further registration.
- The live path (`scripts/t2_live_run.py`) runs once per tester cycle (section 6).

## 2. The sources (station 5)

| Grade | Source | What it says | How it is used |
|---|---|---|---|
| A | Gao, Han, Li and Zhou, "Market intraday momentum", JFE 129(2), 2018, 394-414; read from the paper's own text | r1 runs from "previous day's close price" to "the price at 10:00am"; the position is taken "at the beginning of the last half-hour" and "closed at the market close"; eta(r1) earns 6.7% a year (Sharpe 1.08, SD 6.19%), 7.96% before and 6.52% after costs since 2005, with half of a 1.2 bp spread; "intraday momentum is a phenomenon specific to days when the first half-hour returns are positive" (section 5.1) | **DECIDES** the rule, the candidate (eta(r1)), the grid's second point (eta(r1, r12)) and the long-only form |
| A | Shen, Urquhart and Wang, "Bitcoin intraday time series momentum", Financial Review 57(2), 2022 (abstract, the repository record) | the first half-hour predicts the last on Bitcoin, using volume to define trading time | **SHAPES** the continuous-venue reading; crypto is out of the ruled scope |
| A | Elaut, Fr&ouml;mmel and Lampaert, "Intraday momentum in FX markets", Journal of Financial Markets 37, 2018 (abstract) | intraday momentum on RUB-USD, from liquidity providers' aversion to overnight positions | **SHAPES** the FX class: the effect has been found in FX |
| C | out-of-sample SPY studies after 2022 (an SSRN working paper on a related rule, a public replication, a blog over 1,085 0DTE-era sessions) | the last-half-hour effect is weaker, regime-dependent or flat in recent years | **THE SOURCE THAT ARGUES THE OTHER WAY.** Never leaned on; it is why the family is judged by the loop's counted, cost-charged judge and is not assumed |

**What the A source means for cost.** The published edge is about 3 bps a round trip.
The registry's all-in round trip at the creation notional (USD 5,000) on
2026-11-03:

| Instrument | Round trip |
|---|---|
| EURUSD | 12.4 bps |
| CHFZAR | 12.3 bps |
| CHFSGD | 19.6 bps |
| SPY | 11.8 bps (its spread point an UPPER BOUND, not a measurement) |
| AMD | 14.0 bps |
| XAUUSD | 17.5 bps |
| Kraken | 180 bps |

So no venue passes the published family at the creation notional. This was sent to
amos-assistant before Hussain ruled the venue, and it changed the recommendation he
accepted (addendum 1056).

## 3. Reconciled, and what was built

**What each leg says:**
- The code had no session clock and no sub-day family.
- The vault row named the family and the fill.
- The data add that the bars themselves are positional, and that the fill's finer
  bars were too coarse.
- The literature fixes the rule.

**The mechanism, in five parts:**
- **`adaptive_apex/research/intraday_session.py`:**
  - each cached bar's CLOSE instant, by its vendor's convention, capped at the
    session's end;
  - each venue's trading day, from the owners: `session_calendar` for exchanges,
    `fx_day` for FX and the UTC day for crypto;
  - the causal decision roles: ENTRY, HOLD, and the bars each signal reads.

  Every role is a function of a bar's close instant, never its position.
- **`r_intraday_momentum` (`scripts/run_specifications.py`):** long over the last
  `hold_min` minutes when the first `open_min` minutes rose from the previous
  close. Grid: eta(r1) as the candidate, eta(r1, r12) as the second point.
- **The scope:**
  - `family_scope.INTRADAY_FAMILIES` holds the family to 15m only. A 30-minute hold
    is two 15m bars, and a hold shorter than two bars cannot be held.
  - The venue scope is DATED DATA in `config/intraday_scope.yaml`, read by
    `adaptive_apex/research/intraday_scope.py` (R-CL517-1):
    - FX pairs: IN;
    - US names: WAITING ON A MEASURED SPREAD until listed, and none is today, since
      the registry calls its own delayed-quote points "UNMEASURED by realtime
      quotes";
    - spot metals: declared second;
    - crypto: out.
  - The first look is ordered by the mean holdout net Sharpe of the family's judged
    rows per class. A class with no rows comes after, by registry cost.
  - A class opens only once every class ahead of it holds a look. The sweep looks
    at every admitted cell it is handed, so the order acts on WHICH CLASS IS
    ADMITTED, never on a queue that changes nothing.
- **The fill:**
  - `adaptive_apex/series/minute_bars.py` holds 1-minute closes per symbol, keyed by
    close instant, through the cache pair journal. It is filled only by its own
    fetch act (`scripts/fetch_minute_bars.py`), from EODHD for everything but
    `.CC` and from Binance for `.CC` (`market_data.binance_minutes`). It is never
    spliced into a series.
  - The judge reads it for a sub-hour bar.
  - An exchange's intraday decision is priced inside its session and falls back
    at the session boundary (R-CL517-4).
- **The bound (R-CL517-2):**
  - `fill_convention.DELAY_BOUNDS`, one dated constant per venue: ibkr 3,660 s and
    kraken 3,600 s. `DELAY_BOUND_POLICY` is the one word that reverts it.
  - A plan priced on it is `close_plus_bound`.
  - The T2 gate's new condition (f) refuses a bound-priced verdict while its
    venue's delay is unmeasured: WAITS ON A MEASURED DELAY.
  - `bound_rejudges_due` lists every such verdict once its venue is measured.

**What the mechanism does that no check requires (R3).**
- (a) It places every bar of every hunted interval on its venue's day, including the
  positional ones, rather than refusing the files.
- (b) It names, per day, why a signal could not be read.
- (c) It gives every sub-day plan, for every family, true close instants and a
  minute-priced fill path.
- (d) It makes widening the venue scope one dated edit.

## 4. The measurement (station 6), positions only before the decision

From `mechanics.json`, over 9 series × 20,000 15m bars, NO return read:

| Measure | Value |
|---|---|
| phi against the 8 momentum variants | median -0.003, max 0.042 |
| turnover per 15m bar | 0.039 (median) |
| days entered on equities | 51-56% |
| readable days, US names | 99% |
| readable days, crypto | 99% |
| readable days, FX | 57-60% |

FX's 15m file is gappy around the 17:00 New York roll, which is where its day's
first window sits.

Addendum 533 R2's breadth conjunct on the reference instruments' 15m streams
(`r2_breadth_intraday_momentum.json`):

| Instrument | Breadth delta |
|---|---|
| AMD | +0.83 |
| BTC | +0.86 |
| EURUSD | +0.88 |
| SPY | +0.86 |
| **median** | **+0.862**, against the ruled 0.5 |

XAUUSD has no exposure at all: spot gold's daily break is 17:00-18:00 New York, so
the FX day's first window never has a bar. The screen leg is UNMEASURED, because
the family has no look yet.

## 5. The simulation

`scripts/mc_cl517_intraday_family.py`, ten invariants on the shipped code:

| Invariant | What it checks |
|---|---|
| I1 | causal at every bar of four real series and a planted positional one |
| I2 | the published instants through both DST changes and two half days, against an independent local-time reference |
| I3 | the minute-priced fill on planted continuation worlds |
| I4 | the ruled scope |
| I5 | the plan |
| I6 | the admission, pre-registered |
| I7 | determinism |
| I8 | the live cadence, reported |
| I9 | the bound |
| I10 | the look order |

**Results:**
- GREEN on seeds 20261103 and 43, byte-identical on a second run, and on the
  fresh seed (the run day's ordinal, 739923). Ten plants read RED on the final
  code. The records are `result_seed{20261103,43}_amended.json`. The two first
  records, written before amendments 2 and 3, are kept as written.
- **D-517 reads ADMIT.** The family false pass at 9 looked momentum variants is
  0.0265 / 0.0253, with upper 95% bounds 0.031 / 0.029, under CL-254's 0.05.
- **The power on an old variant's edge** is 0.388 against 0.399 without the family.
  Reported only.
- **I3:** on a continuous world, the next-close fallback captures 0.56 / 0.54 of
  what a 60 s delay captures on the fixed seeds, and 0.30 on the fresh seed. This
  is the cost CL-517 names, measured: about half the edge, or less. On a session
  world both conventions capture the same quarter-hour.

## 6. Before adopting it

**Uncounted trials, all in the amendments:**
- Amendment 1:
  - the first HOLD made every convention hold a quarter-hour;
  - the first `leak` plant moved one decision in 2,560 bars;
  - the per-bar I3 statistic compared two different halves.
- Amendment 2: the rulings changed I4's expected scope and added I9 and I10.
- Amendment 3: I9's revert clause asserted a string, not the behaviour.
- A harness defect, found by running: I9 hid the delay record by patching
  `Path.exists` and restored the record's BOUND method onto the class. Every later
  `exists()` in the process then answered for that one file, so I8 read a cache
  `.pending` name that was never on disk. The restore now uses the class's own
  function. No criterion changed.

**The cadence, measured (I8).**
- The live path runs once per tester cycle: 24 a day, 3,600 s.
- On the cached 2024-11 to 2026-11 calendars, an hourly cycle at a uniform phase
  acts on an entry before the close on 58% of SPY days and 50% of BTC days. It
  captures 34% and 26% of the hold, and sends 73% of exits after the close.
- Live, on today's cadence, would carry this family overnight. The paper twin
  replays bar by bar and is unaffected.

**The bound's consequence.**
- Ruled at no smaller than the poll interval, the bound is an hour.
- That is longer than a 15m or a 1h bar, so no finer bar lies inside the next bar.
  Every such decision falls back to the next close, named NO_FINE, by the ruling's
  own clause.
- That fallback is EARLIER than the live path could fill, so it is optimistic for
  the family it exists for. On 4h and 8h bars the bound prices one hour after the
  close for every family.

**Other limits:**
- **Hindsight labels.** None: no return was read before the admission, and no
  holdout was touched.
- **Small N.** I3 has 193 trades per world; the bar is 3 se.
- **Cost differences.** No registry figure moves.
- **A settled ruling re-opened.** None.
- **A module duplicated.** None. The calendars, the FX day, the registry, the
  breadth functions, the T2 gate's refusal pattern and the cache publish are each
  read from their owners.

## 7. What is left open

- An exchange's exit at the close is a closing-auction order (CL-479). Until then a
  session venue holds a quarter-hour of the half-hour.
- The live loop's cadence (3,600 s) cannot trade a 30-minute hold, and the bound
  inherits it.
- The positional 15m and 4h/8h resample in `market_data`.
- The re-run executor for bound-priced verdicts once a venue is measured (R-CL517-2
  (iv)). The detector `bound_rejudges_due` is built; the trigger needs live fills.
- The minute store is filled by an act, never by the loop. Today it holds one week
  for three symbols.

**Agreement:** the three legs agree on the mechanism. The literature fixes the rule
and its long-only form. The simulation shows the clock places every decision where
the paper does, causally, on clock and positional bars alike, and that every one of
ten removals is seen. The measurement shows the family is nearly orthogonal to the
momentum book and adds 0.86 effective bets. They disagree on one point, recorded
rather than resolved: the published edge (about 3 bps a trade) is below every round
trip the registry charges at the creation notional, so the family is expected to
read FAILED until a cheaper measured cost exists. That is a finding, not a defect
of the build.
