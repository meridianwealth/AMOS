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
