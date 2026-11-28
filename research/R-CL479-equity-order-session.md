# R-CL479 — which session a daily equity signal's live order belongs to

Session adaptive-apex-oneclick-prod-7a, 2026-11-02. Cluster F28-LIVE-PATH-RESIDUE, row CL-479.

## 1. The gap (R3)

**What is missing:** no code, ruling or record says which trading session an equity order belongs to.
**What the system does today in its absence:** `LiveOrderRouter` builds every order as `MKT`, and
`LiveIBKRAdapter.submit_order` sends `tif` `DAY` with no session attribute
(`adaptive_apex/execution/live_ibkr_adapter.py`: `"orderType": order_request.get("order_type", "MKT")`,
`"tif": order_request.get("tif", "DAY")`). An order sent after the close is held by the broker. It then fills in
continuous trading just after the next open, which is the widest-spread minute of the day. Nobody chose that, and no
journal row says it happened.

**What the mechanism does that the check does not require:**
* it resolves the session from the venue's own calendar at the moment of sending, with the clock passed in as a
  parameter;
* it confirms that an opening auction exists for the CONTRACT, from the venue's own contract rules, before sending
  one;
* it refuses an equity order for which no session can be honoured;
* it records the session on every order intent.

## 2. Reconciliation — code, vault, literature

| Source | What it says | Why it differs |
|---|---|---|
| Code | MKT DAY everywhere; probe refuses when the venue is closed (`execution_probe.ProbePreflight.venue_open`); the live bot and `scripts/t2_live_run.py` do not | the probe was designed for a session; the daily-signal path never was |
| Vault (CL-479, CL-476) | next open named as the candidate default; F63 and the judge assume minutes after the close | CL-476's "minutes after the close" was argued against a live path that does not exist for equities |
| Config | `config/system.yaml` `symbol_to_conid` maps only SGLN, ISUS (LSE ETFs) and CHFZAR; no US equity can be sent today (the adapter raises without a conid) | the US passes are paper-only |
| Literature | below | — |

## 3. Graded findings (literature by a research agent; IBKR spec parsed from api.ibkr.com OpenAPI)

* **A** Lou, Polk & Skouras 2019, JFE 134: momentum profit is earned overnight, reversal profit intraday. This argues
  AGAINST a next-open fill for trend families.
* **A** Berkman, Koch, Tuttle & Zhang 2012, JFQA 47(4): opening prices are high and reverse intraday, so buying at the
  open costs more than the half-spread. This also argues against the open.
* **A** McInish & Wood 1992, JF; Chan, Chung & Johnson 1995, JFQA: spreads are U-shaped and widest at the open. This
  argues against a continuous fill at the open (today's behaviour) and is neutral on the auction, which prints one
  price.
* **A** Madhavan & Panchapagesan 2000, RFS; Barclay, Hendershott & Jones 2008, JFQA: the NYSE and Nasdaq opening
  crosses are efficient price-discovery events.
* **A** Bogousslavsky & Muravyev 2023, JFM 66: closing-auction prices deviate from the pre-close mid and reverse
  overnight. This is a cost of MOC, worst in small and volatile names.
* **A** (rulebooks): Nasdaq MOO orders are accepted until 09:28 ET. NYSE MOC entry is cut off at 15:50 ET.
* **A** (IBKR OpenAPI, parsed): the order `tif` enum is DAY, GTC, OPG, IOC (PAX for crypto), and MOO is `MKT` with
  `OPG`. The contract's allowed `tifTypes` come from `GET /iserver/contract/{conid}/info-and-rules`; for example,
  "OPG/LIMIT,MARKET,a" is present for a listed stock and ABSENT for another contract in the same spec. The MOC order
  string is NOT confirmed for the Web API.
* **B** (OTC Markets' own product page, sells the venue): OTC Link runs a closing auction for a subset of names. No
  evidence of any OTC OPENING auction was found.
* **B** (NYSE, Greenwich, BMLL, Virtu; exchange and vendor research): the opening auction is about 1–1.25% of volume,
  the closing auction about 5.5–12%. A USD 1–5k order is far below any impact threshold.
* **E** (pre-registered, run below): signal agreement and Sharpe under same-close, MOC on a pre-close signal, and next
  open.


| Grade | Source | Quote or fact | Bearing |
|---|---|---|---|
| A | Lou, Polk & Skouras (2019), *JFE* 134 | momentum alpha about 0.95% overnight versus an insignificant 0.11% intraday | **THE OPPOSING SOURCE**: a next-open fill forfeits the overnight leg of a trend family |
| A | Berkman, Koch, Tuttle & Zhang (2012), *JFQA* 47(4) | opening prices are high and reverse intraday | the cost of buying at the open; also opposing |
| A | McInish & Wood (1992), *JF* 47 | NYSE spreads are U-shaped, widest at the open | against the broker-held continuous fill (the status quo) |
| A | Madhavan & Panchapagesan (2000), *RFS* 13(3); Barclay, Hendershott & Jones (2008), *JFQA* | the opening calls are efficient price discovery | for the auction |
| A | Bogousslavsky & Muravyev (2023), *JFM* 66 | closing-auction prices deviate from the pre-close mid and reverse overnight | a cost of option (3), MOC |
| A | IBKR OpenAPI (api.ibkr.com, parsed 2026-11-02); Nasdaq Opening Cross guide | `tif` enum DAY, GTC, OPG, IOC; per-contract `tifTypes`; MOO accepted until 09:28 ET | the order form and the cutoff |
| B | OTC Markets product page (sells the venue) | OTC Link runs a closing auction for a subset; no opening auction found | OTC ADRs refused after the close |

## 4. Our own measurement (D — derived from data)

Pre-registered before the run (decision rule R1–R3, the scratchpad pre-registration, copied in §7).
`scripts/measure_cl479_order_session.py`; the five US passes' frozen rules through `run_specifications.SINGLE`;
adjusted ohlcv; window = the 15-minute cache, 2020-10 to 2026-10; 30 bps a round trip, chosen a priori; SE from
Lo 2002.

| pass | SAME | MOC_PRE | NEXT_OPEN | pre-close disagrees |
|---|---|---|---|---|
| AMD breakout S-BG-0238 | 0.836 ± 0.473 | 0.870 | 0.771 | 0.66% |
| AMD ma_cross S-BG-0239 | 0.476 ± 0.430 | 0.497 | 0.503 | 0.46% |
| AIQUY divergence S-BG-10696 (OTC) | 0.611 ± 0.451 | 0.545 | 0.736 | 0.68% |
| ATEYY macd S-BG-10924 (OTC) | 0.490 ± 0.438 | 0.737 | 0.841 | 2.01% |
| CHRW rsi S-BG-11265 | 0.642 ± 0.447 | 0.664 | 0.696 | 0.20% |

No convention moves any pass by as much as one SE. **The test has little power:** one SE is about 0.45 Sharpe on six
years. The only direction consistent with Lou-Polk-Skouras is AMD breakout's next-open loss (−0.065), and it is well
inside noise.

**Reading of the pre-registered rule, stated honestly.**
* R2 ranks MOC_PRE first on the exchange-listed names: under 2% disagreement and within 1 SE.
* R1 requires that a session be EXECUTABLE, and MOC_PRE is not executable on this system today, for two reasons. No
  live path computes a signal before 15:50 ET: the live bot is tick-driven, and `t2_live_run` acts on a date. And
  the Web API's MOC order string is unverified.
* Reading R1 as "executable by THIS system" is a reading I am declaring now, after the run. So MOC_PRE is recorded as
  the measured alternative for Hussain, not adopted.
* R3 holds: NEXT_OPEN is never more than 1 SE below SAME.

## 5. Proposal (provisional R-CL479-1, self-resolved, IN FORCE AWAITING PRESENTATION once built)

Resolved per order, at the moment of sending, from the venue calendar (`runtime/session_calendar.py`):

1. **CONTINUOUS**: Kraken, crypto at IBKR (24/7), or a declared FX or spot-commodity instrument while the `fx`
   calendar reads open. Refused at the weekend. The order is unchanged (MKT).
2. **IN_SESSION**: an equity whose listing calendar reads OPEN or HALF_DAY now. The order is MKT DAY and fills now.
3. **NEXT_OPEN_AUCTION**: an equity whose listing calendar is closed now, sent at or before the declared last-submit
   time ahead of the next open. The order is MKT with OPG (market-on-open). It is sent only if the contract's own
   `tifTypes` list OPG for MARKET; otherwise it is refused, naming the contract's answer.
4. **REFUSED**, naming the reason, in four cases: an equity with no declared listing; a listing with no opening
   auction (the OTC ADRs); a closed venue inside the cutoff margin before the open; an instrument with no declared
   class.

Declared values (R1):
* Nasdaq/NYSE MOO cutoff 09:28 ET (rulebook, A). The last submit is 09:20 ET, chosen a priori with an 8-minute margin
  for the broker's own earlier cutoff, which is unverified.
* LSE: the opening auction call runs 07:50–08:00 London (LSE published hours). The last submit is 07:45, chosen a
  priori so the order is in before the call opens. The IBKR LSE cutoff is unverified, and the contract-rules check
  is the guard.
* Listings: AMD.US, CHRW.US and SPY.US list on the US calendar with an auction. AIQUY.US and ATEYY.US are OTC, with no
  opening auction (cost registry rows: "thin OTC ADR"; OTC Markets B). ISUS and SGLN list on LSE with an auction
  (`config/system.yaml` conid comments: LSEETF).

## 6. Break test

| attack | result |
|---|---|
| OPG sent between the cutoff and the open | refused inside the margin; re-sent IN_SESSION at the open |
| Friday close, holiday, half-day | OPG targets the next open, whichever day; HALF_DAY after 13:00 reads CLOSED, so it goes to the auction |
| OTC name after the close | refused; no designed session exists. Raised for Hussain: a marketable limit order 15–30 minutes after the open needs a scheduler that does not exist |
| contract rules unreadable | refused (fail closed); a guess at OPG on a contract without it would be rejected by the broker, or worse |
| wall clock in a decision path | the clock is a parameter, from `LiveBot._now()` and the entry-point time |
| re-opens a ruling | no: CL-476's judge convention is untouched; this sets the live leg only |
| duplicates a module | no: it reuses `session_calendar`; `venue_guard.mode_permits` reads venue SYSTEM status, a different source |
| F63 reads every auction fill SLOW | true, and harmless for a daily cell; the intent row now carries `session`, so F63 can separate them (LEFTOVER, LIMIT) |
| uncounted trials / reused holdout | the measurement selects nothing; one look at each of three conventions, all reported |
| cost difference | equal costs across conventions by construction; auction versus continuous spread is not charged in the replay (LIMIT) |

## 7. Pre-registration (verbatim, written before the run)

```
CL-479 pre-registration — written 2026-11-02 BEFORE the session measurement ran (session prod-7a)

Conventions replayed through the judge's own rule functions (rs.SINGLE) on the five US passes' frozen params,
adjusted daily closes/opens from each *_US_ohlcv.csv, window = days the 15m cache covers:
  SAME      decided at close d with close d, earns close d -> close d+1   (the judge today)
  MOC_PRE   decided at day d with the price of the last 15m bar ENDING <= 15:45 ET substituted for close d,
            filled at close d (MOC), earns close d -> close d+1; own path-dependent position
  NEXT_OPEN decided at close d (SAME's decisions), filled at open d+1, earns open d+1 -> open d+2
Cost: 30 bps round trip on every turn, a priori, identical across conventions (CL-476's footing).
Materiality: one standard error of the window Sharpe, SE = sqrt((1 + SR^2/2)/years) (Lo 2002).
Decision rule fixed now:
  R1 a session is a candidate default only if it is EXECUTABLE on every instrument it is applied to;
  R2 among candidates, MOC_PRE is preferred only if, on EVERY name where it is executable, its decisions disagree with
     SAME on < 2% of days AND its Sharpe is within 1 SE of SAME; otherwise next open is the default;
  R3 next open is accepted only if no pass's NEXT_OPEN Sharpe is below SAME by more than 1 SE (else: finding, raise).
```

## 8. What the build does and does not do

**Built:**
* `adaptive_apex/execution/order_session.py`, the one resolver;
* `LiveOrderRouter`, which requires a session and raises on a REFUSED one;
* `LiveBot`, which resolves the session before the token is consumed, refuses with
  `BLOCKED_BY_ORDER_SESSION` and journals the `session` on SUBMIT_INTENT;
* `scripts/t2_live_run.py`, which resolves at the entry edge's clock;
* `LiveIBKRAdapter.submit_order`, which refuses a tif outside IBKR's enum and refuses OPG unless the contract's
  `tifTypes` allow it (the connector gains `contract_info_and_rules`).

The gate is `scripts/mc_cl479_order_session.py`: 52,560 ten-minute instants across 2026 plus 20,000 seeded instants
over 2025–2027, read against the calendar itself. Three plants go RED: the status quo, no cutoff margin, and OPG sent
to an OTC ADR.

**Not built, and open for Hussain** (amos-assistant's conditions, 2026-11-02):
* option (3), market-on-close from a 15:45 ET signal;
* any live session for an OTC ADR after the close.

**LIMITS:**
* The convention is not chosen on evidence of return: all three conventions sit within 1 SE, and the two cited A
  papers argue against the open for trend families. It is chosen on spread (the auction prints one price) and on the
  absence of a pre-close signal.
* F63 reads auction fills as SLOW.
* Spot gold reads the `fx` calendar, which is close to IBKR's metals hours but not identical.
* IBKR's own MOO cutoff ahead of the exchange's is unverified, and the 8-minute margin is chosen a priori.
* No IBKR order has yet been sent with OPG, so the contract-rules response shape is read from the OpenAPI examples
  only.

**Agreement:** the three legs agree on the order FORM and disagree on the TIMING.
* The IBKR spec (A), the cutoff rulebook (A) and the gate's simulation over a year of send times agree that a
  market-on-open order to the next opening cross is a session that exists and can be honoured, and that the status quo
  is not.
* The measurement on our own stores (D) cannot separate same-close, MOC and next-open within 1 SE.
* The two A sources on overnight returns argue that, for trend families, the close is the better time to trade.
* The disagreement is therefore not resolved by this build. It is put to Hussain as option (3), with CL-476.

## 9. Part 1 for Hussain: should an order be sent while the market is shut? (2026-11-02)

Hussain asked: *"can we first research on whether its a good practice to send orders when the market is shut?"*

**The point that frames the rest.** A daily signal is decided after the close, so no route can trade before the
reopen. The overnight jump therefore hits every route equally, except deciding BEFORE the close. The routes differ
in two things only: the quality of the price at the fill, and whether we can change our mind overnight.

**Graded findings** (web research by a research agent; some broker pages returned 403 and are marked as excerpts):

| Grade | Source | Finding |
|---|---|---|
| A | McInish & Wood 1992, JF 47(2) | spreads are widest at the open |
| A | Brooks & Su 1997, JFQA 32(4) | small market-at-open orders got better prices than market or limit orders during the day (old, pre-decimal) |
| A | Madhavan & Panchapagesan 2000, RFS; Barclay, Hendershott & Jones 2008, JFQA; Pagano, Peng & Schwartz 2013, JFM | the US opening calls discover prices well |
| A, opposing | Berkman, Koch, Tuttle & Zhang 2012, JFQA 47(4) | opening prices of attention stocks are pushed up and fall back during the day; the implicit cost of buying at the open can exceed the half-spread |
| A, opposing | Lou, Polk & Skouras 2019, JFE 134 | the open-versus-close choice changes which part of a return a strategy earns |
| A | Bogousslavsky & Muravyev 2023, JFM 66 | closing-auction prices overshoot by about 8 bps and reverse overnight |
| A | Nasdaq rule filings and ETA2021-6 | market-on-open orders can be entered until 09:28 ET and cancelled until 09:25 |
| A | NYSE "Opening Process" fact sheet (2021) | orders can be entered and cancelled until the stock opens; newsy stocks open late |
| A | LSEG "ETF & ETP Market Maker Obligations" | the opening call runs 07:50 to 08:00; **no market-maker quoting duty during the opening auction** |
| B (Dimensional, sells ETFs) | European ETF market overview | UK opening-auction ETF participation is about 1.3–1.4% of volume, the lowest in Europe |
| B (Schwab, Fidelity, brokers) and A (SEC bulletin) | | warn against plain market orders entered while the market is shut; aimed at a day order filling in continuous trading, not at auction orders |
| B (Morningstar, WisdomTree, Dimensional) | | ETF spreads are widest at the open and settle about 30 minutes in |
| C (forums) | | IBKR OPG orders are sometimes cancelled with "At the open order could not be executed" |

**Our data (D, six years from 2020-10, the vendor cache; scratch measurement folded into
`scripts/measure_cl479_gap_condition.py`):** the median absolute overnight jump is:

| Name | Median jump | Days over 2% |
|---|---|---|
| SPY | 0.31% | 1.4% |
| CHRW | 0.36% | 3.0% |
| AMD | 0.96% | 20.8% |
| ATEYY | 1.72% | 44% |
| ISUS | 0.37% | 1.1% |

The FX crosses' weekend jump has a median of 0.15–0.32%; the vendor's FX opens may copy the last close, so this
figure is the least reliable.

## 10. Part 2 for Hussain: should the order depend on the overnight jump or pre-market prices? (2026-11-02)

Hussain: *"the volatility is relatively high on the assets we trade in with swing strategies, or day strategies so
placing an order before the market opens without knowing the price and movement premarket etc sounds a bit silly.
check it properly and see if literature proves me wrong"*.

**Graded findings:**

| Grade | Source | Finding |
|---|---|---|
| A | Berkman et al. 2012 | in hard-to-value, illiquid stocks the overnight +0.4–0.6% reverses by −0.4–0.7% during the day, mostly in the first hour |
| A | Branch & Ma (2006 working paper; 2012, J. Applied Finance; 2018 update) | overnight and intraday returns correlate at −0.22 (1994–2005); by 2011–2017 the reversal is gone, or slightly positive, for S&P 500 names |
| A | Akbas, Boehmer, Jiang & Koch 2022, JFE 145 | the tug-of-war effect is very small in S&P 500 names and does not replicate in the UK |
| A | Gao, Han, Li & Zhou 2018, JFE 129 | SPY's first half-hour, including the gap, predicts its last half-hour (out-of-sample R² about 1%): continuation |
| A | Plastun, Sibande, Gupta & Wohar 2020, NAJEF | index gaps move in their own direction; "gaps get filled" is not supported |
| A | Barclay & Hendershott 2003, RFS; 2004, JF | pre-open trading discovers some price, inefficiently; spreads are 3 to 4 times daytime levels |
| A | Biais, Hillion & Spatt 1999, RES | early pre-open indications are close to noise |
| A | Perold 1988, JPM; Harris & Hasbrouck 1996, JFQA | a skipped or unfilled order turns its cost into the missed return of the trade not made |
| B (QuantRocket, sells a backtester) | | gap trades reported gross of costs only |
| C (2024 QuantConnect replication) | | buy-on-gap lost money even with a filter |
| inference | Lou-Polk-Skouras with Akbas et al. | a gap rule is the overnight leg of a reversal or momentum signal: a new signal, not an execution detail |

**Pre-market data on this account: none.**
* The vendor's 15-minute US bars hold no pre-market bars: 0 of about 39,000 for AMD, SPY and ATEYY.
* IBKR's US quotes are delayed 15 minutes (CL-286).

**Our data, pre-registered (|t| > 3.2 is 35 looks at 5%, Bonferroni; exits never cancelled; 30 bps a round trip):**
`scripts/measure_cl479_gap_condition.py` replays the five US passes' frozen rules against seven alternatives to a blind
market-on-open order:
* cancel an entry after an adverse jump of 1, 2 or 3% (three variants);
* cancel after a favourable jump of 1, 2 or 3%, "don't chase" (three variants);
* send 30 minutes after the open.

| Strategy | Blind Sharpe | Best alternative | Change | t |
|---|---|---|---|---|
| AMD breakout | 0.77 | delay 30 min | +0.05 | +0.07 |
| AMD ma_cross | 0.50 | cancel if 3% adverse | +0.01 | +1.04 |
| AIQUY divergence | 0.72 | none; cancel 1% adverse is the worst | −0.08 | −1.43 |
| ATEYY macd | 0.82 | don't chase 2% | +0.08 | +1.04 |
| CHRW rsi | 0.70 | cancel if 2% adverse | +0.06 | +0.98 |

The largest |t| of the 35 looks is 1.43. The filters cancelled 0 to 32 entries in six years.

The day after a jump, mean open-to-close move signed by the jump (+ continues, − fades):

| Name | Jump 1–2% | Jump over 2% |
|---|---|---|
| SPY | 0 bps (t 0.0) | −55 bps (t −1.1, n 21) |
| AMD | +8 bps (t 0.6) | +14 bps (t 0.8) |
| CHRW | −39 bps (t −2.6) | +108 bps (t +2.2) |
| ISUS | −20 bps (t −3.1) | −59 bps (t −1.5, n 17) |
| AIQUY | −5 bps (t −1.0) | −50 bps (t −3.5) |
| ATEYY | −2 bps (t −0.3) | −40 bps (t −5.0) |

**Reading.** Hussain is right about the thin names: the open overshoots and fades, as Berkman predicts. He is not
right about the liquid and volatile US names: AMD's jump predicts nothing about its day, and no gap rule beat a
blind order beyond noise. The honest limit is that the filters fire so rarely that a real effect of modest size
would not show in six years. This is absence of evidence of benefit, not proof of none.

## 11. Part 3: break test, simulation and the close (2026-11-02)

Hussain: *"this definitely needs more looking into. research, break test and simulate your proposal and make sure
the close is robust and safe"*.

**The proposal under test:**
* blind market-on-open for US exchange-listed names;
* refusal after the close for ISUS, SGLN and the OTC ADRs until a capped-limit route exists;
* gap-fade offered to the creation loop as a hypothesis.

**Break test, clause by clause:**

| Clause | Attack | Result |
|---|---|---|
| Thin auction: "our order is most of the auction" | read the order size the estate actually sends | **REFUTED AS STATED.** The T2 pilot notional is **GBP 25** (`data/tester/t2_envelope_v1.json`), not the GBP 3–10k the question assumed. ISUS's room at the a-priori cap is GBP 413 (10% × 1.3% × a median day of about GBP 318k, last 252 days). At GBP 25 the auction is deep enough; at GBP 5,000 it is not. **The refusal must be computed from the order's notional, not written into the listing table.** That also answers "what refuses it if the auction turns out deep": a measured auction share replaces the a-priori 1.3% and the rule follows it. |
| US names: a gap filter would help | what would have to be true | an effect of about 0.1 Sharpe from 1–30 cancels in six years; the SE of a difference that rare is far larger than any plausible effect, so 35 looks would miss it. The post-2011 literature (Branch & Ma 2018; Akbas et al.) says the effect is absent in large US names. The finding stands as "no evidence", not "proof none". |
| Refusal path never drops a signal | trace each refusal | **LiveBot:** `BLOCKED_BY_ORDER_SESSION` is returned before the token, and the next in-session tick decides again, so the signal is not lost. **T2:** `REFUSED` with the reason is written to `t2_status.json`, which is overwritten each run; the history of refusals is not kept (LIMIT). |
| Cutoff margins | gate W5, every 2026 weekday, one-minute resolution | GREEN: no market-on-open inside the margin. |
| Halted or delayed open | gate W3: the broker ends the entry with each terminal word the IBKR adapter can emit | **RED, a real defect.** `live_ibkr_adapter.IBKR_STATUS_WORDS` maps IBKR's `Inactive` to `INACTIVE`, and `_TERMINAL_WORDS` holds it, but `live_lifecycle.TERMINAL_UNFILLED` is {CANCELLED, CANCELED, REJECTED, EXPIRED}. An entry IBKR ends INACTIVE stays `ENTRY_SUBMITTED` after two reads, and the bot refuses every later entry (BLOCKED_BY_LIFECYCLE). Pre-existing, outside this build's diff: a fault row. |
| Overnight event on a queued order | gate W2: T2 sends after the close, and the broker fills at the open | **RED, a real defect.** `scripts/t2_live_run.py` waits `FILL_WAIT_S` = 30 s, writes "no fill within 30 s (last: OPEN)", and nothing re-reads the order: `exchange_rate_wire.live_costs` counts the row as without a fill for ever. The event risk itself is the same as every route's; what is unsafe is that the outcome is never recorded. A fault row. |
| Broker refusal | gate W4: the adapter raises "market-on-open refused" | GREEN: `REFUSED` with the reason, and no order row. |
| F63 reads SLOW | | unchanged LIMIT: the intent row names the session so a market-on-open fill can be separated. |
| One-night-stale signal | against CL-476 (R-CL476-1, ruled 2026-11-02: exchange-listed equities judged at the next open) | the live fill is at the judged price. No staleness beyond the judge's own. |

**Simulation.** `scripts/mc_cl479_close_safety.py` was pre-registered in its docstring before the first run. Seven
worlds drive the shipped code; each plant must read RED.

| World | Shipped | Plant |
|---|---|---|
| W1 thin auction | RED: ISUS at GBP 5,000 is queued into GBP 413 of room | sends any size: RED, caught |
| W2 queued order overnight | RED: its fill at the open never reaches the record | reader drops the row: RED, caught |
| W3 halted open | RED: INACTIVE leaves the entry stuck | terminal set emptied: RED, caught |
| W4 broker refuses OPG | GREEN | (shipped behaviour is the check) |
| W5 cutoff margin | GREEN | no margin: RED, caught |
| W6 clean US | GREEN | status quo: RED, caught |
| W7 capped-limit miss (design) | GREEN on the model | miss dropped: RED, caught |

GATE RED on W1, W2 and W3. That is the pre-implementation reading. The gate is the acceptance test for the build.

**W7, the capped-limit design** (a buy capped at last close × (1 + c); misses when the open is above the cap). Miss
rate on ISUS over six years:

| Cap | Days missed |
|---|---|
| 0.5% | 22.1% |
| 1.0% | 5.9% |
| 2.0% | 0.7% |

Two routes:
* **(i) limit-on-open:** IBKR LOO, cancelled if not filled at the open. It needs the OPG path plus a price, and W2's
  resolver to record the miss.
* **(ii) a capped limit order about 30 minutes in:** it needs a scheduler and the same resolver.

Either way a miss is a record (outcome MISS, the reason, re-evaluate at the next decision), never a dropped signal.

**What the proposal becomes after the break test:**
1. US exchange-listed names: market-on-open, unchanged.
2. Any auction listing: an unpriced after-close order only within the notional cap. Over it, REFUSED with the cap
   named, until the capped route exists. At today's GBP 25 pilot, ISUS and SGLN pass.
3. OTC ADRs: refused, unchanged.
4. Two defects to fix before any after-close order is relied on: W2 (the queued order's outcome is never resolved)
   and W3 (INACTIVE is not terminal).
5. No gap logic in the order path. Gap-fade in thin names goes to the creation loop as a hypothesis.

**Candidate row, named: event-gap position risk.** An earnings or news gap on a name already held is a POSITION risk
(an earnings-calendar block), not an order-timing one. Not built.

**Limits:**
* The auction shares are a priori (grade B), not measured on ISUS or SGLN.
* IBKR's cutoffs, its handling of a halted open and its LSE OPG support could not be read (403).
* W2 and W3 are proven on the shipped code with stub venues, not against IBKR.

**Agreement:** the literature (A), our measurement (D) and the simulation agree that market-on-open is a sound form
for US exchange-listed names, and that a gap rule adds nothing measurable there. They disagree with the first
proposal on the thin names: the size of the order, not the listing, decides. The simulation found two defects that
make any after-close order unsafe to rely on until fixed.

## 12. The ruling and the build (2026-11-02)

**Ruled.** Hussain, *"yes"*: CL-479 RULED as R-CL479-2 (ledger addendum 1028). R-CL479-1 is accepted as amended by
section 11's break test. The two defects the simulation found were logged through the fault door on his word, as
CL-492 (INACTIVE) and CL-493 (the queued order), both in F28. This section records the build that ruling ordered.

**The gap, named (R3).** Before this build:
* an unpriced market-on-open order to any auction listing went at any size;
* the live bot never read IBKR's INACTIVE as an end;
* the T2 runner never learned the outcome of an order the venue filled after its 30-second wait.

**What was built:**

| Ruled item | Where | What it does |
|---|---|---|
| (i) the size cap | `adaptive_apex/execution/auction_capacity.py` (new) | `resolve` is `order_session.resolve`, then the cap. Room = 10% × auction share × median daily traded value over the 252 days strictly before the send date, read from the cache's daily OHLCV through the shared reader, each day through `impact_estimate.daily_notional`. The share is a measured one where one exists (`MEASURED_AUCTION_SHARE`, empty today), else the assumption: LSE 1.3% as ruled, US 1.0%, the pre-registered gate's figure and the tighter of the two. Over the cap, or unsized (no price, no file, under 60 days), the session is REFUSED with every figure named. Within it, the figures ride on the session's reason, so the order and its journal intent carry them. |
| (i) recorded and re-decided | `adaptive_apex/runtime/live_bot.py`; `scripts/t2_live_run.py` | The live bot sizes from the event's price and journals a refusal as a `DECISION` row (`order_session_refused`) once per change of reason. Its return is `BLOCKED_BY_ORDER_SESSION` before the token, so the next tick decides again. T2 refuses at its order edge before it connects. |
| (ii) INACTIVE | `adaptive_apex/runtime/live_lifecycle.py` | `TERMINAL_UNFILLED` reads INACTIVE (CL-492). The two identical reads still apply. |
| (iii) the queued order | `scripts/t2_live_run.py`; `adaptive_apex/testing/exchange_rate_wire.py` | In live mode, T2 re-reads every order with no fill and no settlement, under the venue account's lock, and APPENDS one settlement row per order whose outcome the venue knows: FILLED with the fill, or MISS with the venue's word. An order the venue still holds writes nothing and is read again next cycle. The order row is never rewritten. `live_costs` folds a settlement onto its order, so each order counts once (CL-493). |
| (iv) the gate | `scripts/mc_cl479_close_safety.py` | See below. |
| (v) no gap logic | (none) | Nothing in the order path reads the gap. |
| (vi), (vii) | section 11 | The capped-limit route is designed, not built. Event-gap risk on a held name is named as its own candidate row. |

**The amendment to the pre-registration, and its reason.** On the shipped code before the build, W2 could only read
RED: no re-read existed. After the build, W2 drives the build's re-read, `t2_live_run._settle_held`, at the next
cycle with the venue reporting the fill at the open. Two outcomes the ruling names were added to W2:
* an order the venue ends INACTIVE is a MISS with the venue's word;
* an order still held writes nothing.

One plant was added: "the re-read never runs" must read RED. No invariant was loosened. The W1, W5 and W6 resolver is
now `auction_capacity.resolve`, the one call an order sender makes.

**The gate after the build, on the build's own code:**

| World | Before the build (section 11) | After |
|---|---|---|
| W1 thin auction | RED: ISUS at GBP 5,000 into GBP 413 of room | GREEN |
| W2 queued order overnight | RED: the fill never reaches the record | GREEN, including the INACTIVE miss and the still-held order |
| W3 halted open | RED: INACTIVE stuck | GREEN |
| W4 broker refuses OPG | GREEN | GREEN |
| W5 cutoff margin | GREEN | GREEN |
| W6 clean US | GREEN | GREEN |
| W7 capped-limit design | GREEN | GREEN (22.1% / 5.9% / 0.7% missed at 0.5% / 1% / 2%) |

Seven plants, each RED (caught). GATE GREEN.

**The live order path, before and after** (the auction room read from the cache on 2026-11-02 for a send on
2026-11-03 at 18:00 London):

| Case | Before (R-CL479-1 as built, commit d3f34b5b) | After (R-CL479-2) |
|---|---|---|
| ISUS, GBP 25, after the close | MKT OPG at the next auction | MKT OPG, "within the auction size cap: GBP 25.00 of GBP 413.14" |
| ISUS, GBP 5,000, after the close | MKT OPG, unbounded | REFUSED: "exceeds the 10% cap of the expected opening auction for ISUS, GBP 413.14", journaled |
| SGLN, GBP 25, after the close | MKT OPG | MKT OPG, room GBP 30,835 (daily OHLCV fetched 2026-11-02 through the data door; there was none) |
| AMD.US / CHRW.US / SPY.US, GBP 25, after the close | MKT OPG | MKT OPG (room GBP 8.3m / 199k / 32.1m) |
| an auction order with no readable price | MKT OPG | REFUSED: its size against the auction is unknown |
| AIQUY.US / ATEYY.US after the close | REFUSED (no opening auction) | unchanged |
| any listing in session; FX, crypto, Kraken | as before | unchanged; the cap is never read |
| an IBKR entry the venue ends INACTIVE | the bot stays ENTRY_SUBMITTED and refuses every later entry | ended unfilled after two reads; the bot can enter again |
| a T2 order filled at the open after its wait | "no fill within 30 s" for ever; never costed | settled at the next live cycle, its fill costed once |

**Tests.** `tests/test_cl479_close_safety.py` (new): 17 collected, 17 passed. The 35 test files that import a changed
module: 677 passed.

**LIMITS, carried:**
* **The auction shares are assumptions.** ISUS's 1.3% is inferred from a European average, not measured.
* **The USD-to-GBP rate is a priori at 1.30.** Above 1.30 the room reads larger than it is, by the same ratio.
* ~~**The cost reference is the pre-close quote.** A settled auction fill's cost is computed against the quote
  recorded at submission, before the close, so it includes the overnight move as well as the execution cost.
  Nothing yet separates the two.~~ *(Struck the same day: found writing this section and FIXED inside this build's
  diff, logged through the fault door as FIXED. A market-on-open fill trades at the opening cross's one price, so
  its settlement row is benchmarked at that print and its cost is its fee. The pre-close quote is kept as
  `submission_reference_px` and not charged, because `exchange_rate_wire.realised_fill_cost` says of its own
  benchmark: "Delay and opportunity are NOT in it". An in-session order settled late keeps its submission quote.)*
* **T2's refusal history is still the status file**, overwritten each run. The live bot's refusals are journaled.
* **The re-read runs only in live mode.** A dry run sends nothing, so there is nothing to read.

**Agreement:** the ruling, the pre-registered gate and the shipped code now agree on every world. The gate read RED on
exactly the three worlds the ruling ordered fixed, and GREEN on all seven after the build, with every plant caught.
