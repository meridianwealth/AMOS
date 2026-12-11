# R-CL1115 — the LSE daily bar is declared complete at the end of continuous trading, before its closing auction uncrosses

*Session A11, worktree wt-A11, F43-TRUSTED-PREFIX-UNENFORCED / CL-1115, 2026-12-11. Hand: F43 #5, handed by the dispatcher at A11's F324 close submit; option (a) confirmed by amos-assistant 2026-12-11 ("Finish CL-1115 ... Leave CL-1200 parked on R-CL1200-1 by name").*

## 1. Route (R4)

**The claim, with its file and quote.** `adaptive_apex/runtime/session_calendar.py`, the LSE `VenueCalendar` in `build_default_session_calendar`:

    venue="lse", timezone="Europe/London",
    open_time=_dt.time(8, 0), close_time=_dt.time(16, 30),

and no `closing_print_end`. `VenueCalendar.bar_close_utc` reads `at = self.closing_print_end or self.close_time`, so the LSE daily bar is complete at 16:30 London.

1. **Our own cached data.** `data/tester/bar_refresh.jsonl` (live tree, read 2026-12-11): every `.LSE` row carries `due_close` 16:30:00 London. This confirms that the code runs as quoted. Section 8 has the measurement.
2. **The failing thing's own docstring.** The `closing_print_end` field comment reads: *"when the CLOSING PRICE is formed, if later than the end of continuous trading ... A daily bar is not complete before it; the state machine still reads `close_time`, because no order can be entered in that window."* HKEX, ASX, TSX and KRX each declare it, and LSE does not. The docstring states the mechanism's purpose, and the LSE entry does not use it. **This step answers the claim:** the defect is an unregistered field value, not a missing mechanism.
3. **The provenance and its scope.** The LSE `source` string says *"continuous trading 08:00-16:30"*. That is true of continuous trading, and it is silent on the closing auction. Its scope is the session state. It is not the moment the price is final.
4. Not reached. 5. Not reached. 6. Not reached. 7. Not reached.

## 2. Differential

- **G1 (taken): the field value is missing.** The mechanism exists (`closing_print_end`, consumed by `bar_close_utc`, which `bar_completeness.session_close_utc` reads) and four venues use it. LSE's value was never registered. Evidence: the KRX entry (CL-62, ruled fe8a297e) was this exact change for another venue.
- **G2 (rejected): the vendor finalisation lag is the real gap.** A bar can be stale after the uncross because EODHD has not yet written it, which is CL-1200's question. Evidence that separates the two: CL-1115 is a VENUE fact (the price is not formed yet), while CL-1200 is a VENUE-TO-VENDOR fact (the price is formed but not yet published). A fetch inside the auction cannot hold the official close whatever the vendor does. So G1 holds independently, and CL-1200 stays parked on R-CL1200-1 by name.
- **G3 (rejected): `close_time` should move to 16:35.** Rejected because the session state would then read OPEN through the auction call, during which continuous-trading orders cannot be entered. The field comment says why the two are separate.

## 3. Gap (R3)

**Missing:** the LSE calendar does not declare when its closing price is formed. **What the system does today:** it trusts an `.LSE` daily bar from 16:30:00 London, so a fetch made during the closing-auction call is treated as holding the day's final close. **What the mechanism does that the check does not require:** the bound is built in Europe/London, so BST/GMT move it by construction, and it applies to every `.LSE` and `.L` symbol through `EQUITY_SUFFIX_VENUE`, not only to the symbol the audit named. It also leaves the session state machine unchanged.

## 4. Classification

The change is a calendar field from a published exchange time. Addendum 768 (F14 / CL-72, ruled) is the governing ruling: venue calendar fields are registered *"each with its primary source"*. That is the route CL-62 used for KRX. It is not money, a venue order, the universe, compliance, a §51 or §46.3 amendment, an append-only rewrite or an external send. On whether it is a **new number in a decision path**: it moves a completeness bound later. It cannot admit a bar the old rule withheld; it can only withhold more. Under R1 it is admissible only on a primary source that was read. If none can be read, it is built PROVISIONAL and marked "chosen a priori", as amos-assistant directed on 2026-12-11. **A primary source was read** (section 6, S1-S3), so the value is registered under addendum 768 with no new ruling. The bound covers the published extensions, as TSX's does ("Price Movement Extension 16:00-16:10"); HKEX's and KRX's carry their random end because those venues publish no extension.

**A consumer on the live path, surfaced and not decided here:** `scripts/t2_live_run.py` `_decision_bar` times the ISUS decision bar by `series_clock.anchor_close_utc`, which reads `bar_close_utc`. T2's LSE bar now closes at 16:50 London, not 16:30. T2 stops at the order edge: its transport is not wired, and the default run is DRY. The move only withholds, for 20 minutes, a close the venue has not yet formed. The pinned literal in `tests/test_cl1343_held_series.py::test_plant_t2_decision_bar_reads_the_held_route_on_its_own_close` (16:30Z) now reads the calendar instead. The test's stated intent, "timed on the held series' own clock ... not midnight", is kept.

## 5. Pre-mortem

Assume the fix failed within a month. Why?
- An extension (a market-order or price-monitoring extension) pushed the uncross past the registered bound on a volatile day, and a fetch in that tail was trusted. Section 9 covers the mitigation.
- Half days (24 and 31 December) close continuous trading at 12:30 and run their own closing auction. `bar_close_utc` ignores `half_day_close`, so on a half day the bar is held until 16:35:30. That is late but conservative (it withholds; it never trusts early). It is recorded as a LIMIT.
- A reader that bypasses `bar_close_utc` and compares against `close_time` directly. A search of the readers found none for the daily bar (section 7).

## 6. Research (graded, A/B/C/E per addendum 411)

A research leg (research-leg agent, 2026-12-11) found the documents and read them through a text-extraction proxy. **I then parsed the workbook's own XML myself** (`research/R-CL1115-gate/read_business_parameters.py`; the rows are in `research/R-CL1115-gate/business_parameters_rows.txt`, sha256 of the bytes c6779adf…52d2). The figures below rest on that direct reading, not on the proxy.

| Grade | Source | What it says (quoted) | Scope |
|---|---|---|---|
| A | S1: LSEG, *Millennium Exchange & TRADEcho Business Parameters*, "as at 23 October" 2026 (xlsx, londonstockexchange.com technical library), **Trading Cycles** ((the venue's own parameters)) | SETS-L1 and NE OB CAC (the ETF cycle): "Closing Auction Call 16:30:00 / *16:35:00"; "Closing Price Crossing Session # *16:35:00 / ~16:40:00"; "Post Close ~16:40:00"; legend "* = subject to 30 second random periods and any price or market order extensions", "~ = delayed by 5 minutes if 1 extension or by 10 minutes if more than 1 extension", "# = only occurs if there is a closing auction UT" | Standard day and Early Close Day (12:30 / *12:35 / ~12:40) |
| A | S2: Same workbook, **Trading Service Breakdown**, rows SETS and ETPs | H4 header: "Scheduled closing auction ... N.B. mandatory period does not end until the auction process including any extensions and random periods has concluded"; SETS and ETPs: PME duration 5, MOE duration 2, max closing PMEs 2, max closing MOEs 1, random period 30 s; closing price priority "1. That day's closing auction UT 2. Mid best bid-offer immediately before start of closing auction ..." | All SETS segments |
| A | S3: Same workbook, **Sector Breakdown** column BB, "Maximum possible number of Closing Auction & EDSP price monitoring extensions" | 2 on all 109 SETS sector rows with a value (ETF2 sectors EFL, EFLL, EFLN, EFEU, EFEN included); 5 only on the 2 Private Securities Market rows (a non-daily auction) | Settles the research leg's open conflict (C2 below): the ETF figures of "4 or 5" are the OPENING auction column (AO), not the closing one |
| A | S4: LSEG, *MIT201 Guide to the Trading System*, issue 15.9, effective 27 July 2026 (§7.2.1-7.2.3, §4.5) (read by the leg through the proxy) | "a configured random period precedes invocation of each extension and the final uncrossing"; extension durations "configurable", set in the Business Parameters | Mechanism, not values |
| A | S5: LSE, "Exchange delivery settlement price (EDSP) intraday auction" page (08 Dec 2026) (proxy) | "follows the same functionality as the London Stock Exchange's daily closing auction"; "A single 2 minute market order extension"; "a 5 minute price monitoring extension"; "up to 1 market order and 2 price monitoring extensions"; "random period of up to 30 seconds" | EDSP auction. Agrees with S2 |
| A | S6: LSEG, *ETF & ETP Market Maker Obligations* (22 Jul 2025) (proxy) | "Closing Auction Uncrossing at 16:35", "subject to 30-second random end period"; obligations run through "any price monitoring extensions and random end periods" | ETFs |
| A | C1: Cboe Europe, *Auction Viewer Help* (undated) (for Cboe, **argues the other way** for a reader who takes it as LSE) | "The maximum possible extension is 6 minutes" | Cboe's own closing auction, not LSE's. Under S1-S3 an LSE close can run 14 minutes past 16:35. Not adopted |
| C | C2: LSE *ETP Price Monitoring Mechanisms* factsheet (NOT read: 403; graded C because only search snippets were seen) | search snippets only: "four or five" PMEs for ETPs | Resolved by S3: that is the opening auction |
| E | E1: — | The real distribution of LSE uncross times (how often an extension fires) | Not needed: the bound must cover the worst published case, not the typical one |

**The bound.** S1 states that the crossing session ends, and post-close begins, at 16:40 delayed by at most 10 minutes, so **by 16:50:00**. The closing auction must have uncrossed before then. Derived from S2 and S4 as a cross-check: 16:35:00 + 30 s + 2 min (MOE) + 30 s + 5 min (PME) + 30 s + 5 min (PME) + 30 s = **16:49:00**, the latest uncross. 16:50:00 is the stated figure and lies past the derived one, so it is registered. **R1: primary source cited (S1, the venue's own parameters workbook, read directly), cross-checked by derivation from S2.**

## 7. Reconciliation

- **Code (what runs):** LSE has no `closing_print_end`, and `bar_close_utc` falls back to 16:30.
- **Vault (what was ruled):** addendum 768 rules that venue calendar fields carry their primary source. The register row CL-1115 states the auction timing from the audit (V-115), not re-fetched.
- **Research (what is known):** section 6.

The code and the ruling disagree for one reason: **an unbuilt intent.** The field was added for HKEX, ASX and TSX in CL-72, and LSE was already registered (2026-09-17, for the IBKR-routed ETFs), so it was not revisited. Readers of the daily-bar close (searched with `grep closing_print_end|bar_close_utc`): `bar_completeness.session_close_utc` only. `intraday_session` and `intraday_spread_profile` read `close_time`/`half_day_close` for INTRADAY sessions, which the auction does not change.

## 8. Measured on this tree (derived from data)

Store: `data/tester/bar_refresh.jsonl` (live tree, 2026-12-11, 1,251,011 bytes), `.LSE` rows only (32 rows, all DPLM.LSE, 2026-11-19 to 2026-12-10), with `at` converted to Europe/London:
- 16 due days. The first fetch of a due day fell inside 16:30:00-16:35:30 on **2 of 16** days (2026-11-20 at 16:34:20, 2026-11-27 at 16:32:56). Both returned `NOT_YET`: EODHD had not yet published the day's bar.
- Every `GOT` was at 17:34:21 or later.
- **Latent:** no LSE bar was consumed inside the auction window on our stores. The vendor's own publication lag (about 1 h) has hidden the defect so far. That is clause (c) territory: the lag explains why no bad value was taken. It does not bound the error if EODHD ever publishes faster.

## 9. Break-test before adopting (addendum 411's seven)

- *Reused holdout / hindsight labels / small N per cell / uncounted trials:* none apply. No figure is fitted; the bound is a published exchange time.
- *Cost differences:* none. The change does not touch the cost path.
- *A settled ruling it re-opens:* none. It applies addendum 768. R-CL1200-1 (vendor lag) is untouched.
- *An existing module it duplicates:* none. It uses the existing `closing_print_end` field (`capability_inventory --check closing_print_end`).
- *Extensions:* covered. Section 6 sets the bound at the stated end of the longest published extension sequence.
- *What it can break:* a reader that pinned 16:30 for LSE. A search of `tests/` for LSE and 16:30 found one, the CL-1343 decision-bar test (section 4). The focused set with scanners is the check that nothing else moved (section 11).
- *Join order:* `series_clock.anchor_close_utc` orders an LSE row against other venues' closes. No registered venue closes between 16:30 and 16:50 London (US 21:00 GMT, the fx day 22:00 GMT, the Asian venues hours earlier), so no join changes order.

## 10. Simulation leg

No Monte Carlo. No threshold or policy is chosen from data: the figure is a published exchange time, and the change can only withhold, never trust earlier. The evidence is in `tests/test_cl1115_lse_closing_auction.py`: plants for a fetch inside the auction, at the scheduled uncross, and inside the longest extension, all withheld; a twin for a fetch after the bound, trusted. On HEAD 976394e1's calendar 5 of 7 fail, and both twins pass on HEAD and on the fix. The scenarios the research covers are the standard day, the extensions, the ETF cycle and the half day. The half day is the one the tests do not plant: it is a LIMIT (section 5), conservative by construction.

**Simulation leg (planted run):** tests/test_cl1115_lse_closing_auction.py

## 11. Proof

*(filled after the focused set)*

**Agreement:** the three legs agree. Code: the mechanism (`closing_print_end`) exists and LSE leaves it unset. Vault: addendum 768 rules that calendar fields carry their primary source, and CL-1115's row quotes the audit. Research: LSEG's own parameters bound the close at 16:50. They disagree in one place: the row quotes "about 16:35:00-16:35:30 (later under an extension)", and the research turns "later" into a number. The register row was right about the extension and did not size it; the audit's 16:35:30 alone would have left the extension window trusted. Our store (section 8) cannot confirm either figure, because EODHD has never published an LSE bar before 17:34. That is why the fix is latent today, not a reason to doubt it.
