# R-CL1559-2: bound T2's opening-auction BUY by the trade's own risk, and at what cost in missed trades?

Session A3, worktree wt-A3, 2026-12-24. F268 / CL-1559 (`Needs a ruling: YES`, owner eng). The
second ask on this row. **Nothing is built on the order path before Hussain rules it**, and O0
(today's market-on-open) stands meanwhile (ledger addendum 1995).

**What was ruled, and what this note owes.** R-CL1559-1 (research/R-CL1559-1-open-auction-fill-bound.md)
recommended O1', a buy limit-on-open at a flat decision x 1.20. Hussain, 2026-12-23 (addendum 1995),
verbatim: *"it shouldnt be tied to of the expected price but more to the risk part bc maybe it was
a trade with tighter margin and coulve caused us losses"*, then *"yes"* to: bound the opening-auction
BUY by the trade's own risk. That means the strategy's declared stop or target where it has one,
with the gap using no more than a set share of it, and the instrument's own volatility where it does
not. `QUOTE_DECISION_BAND` 0.20 stays only as the outer catastrophe limit, and exits are unchanged.
The design, its numbers and its measured cost in missed trades and returns (AMD-type continuing
moves counted) return to him as their own ruling.

**What stands from R-CL1559-1 and is not re-derived.** The store's gap distribution (§1 there), the
venue's LOO mechanics (B, IBKR "Limit on Open"; B, NYSE Rule 13(c)(3): an unmarketable LOO is
cancelled, which CL-493's re-read records as a MISS), the rejection of exit LOOs (O3) and of the
scheduler and pre-market options (O4, O5), and the adapter path the build would need (LMT + OPG,
the contract's `tifTypes` read, the price on the contract's increment, unreadable refuses).

## 1. Step 1: each risk form broken alone on our stores

**Four-step: step 1 of 4**

**Which risk measure exists today.** No T2 strategy declares a stop or a target (A9's reading
under R-CL1085-1 / CL-1622, cited in addendum 1995). So the stop and target forms cannot be
measured on any strategy today. The form available is the instrument's own volatility, and that
form comes first.

**Measured on our stores** (live tree, 2026-12-24; script and output
`research/data/R-CL1559-2/measure_step1.py`, `step1_run.txt`). Derived from data: the cached daily
OHLCV of T2's roster (27 of 34 names; the seven without an OHLCV cache named in R-CL1559-1 §1) and
of the five declared auction listings, on the adjusted basis. W = last 500 entries per roster
series, H = the 500 before, D = the declared set's last 1,000. **Every day is read as an entry**, a
proxy for the strategies' own entries, which are too few to read. This is the step's main weakness,
named.

**Arm V(k, n):** a buy LOO at d x (1 + min(k x sigma_n, 0.20)). Here d is the decision close and
sigma_n is the standard deviation of the n daily log returns ending ON the decision day (causal).
For each miss (open above the limit):
* *avoided* is what O0 pays above the limit;
* *forgone* is what the entry would have made from the open to the close h sessions later. That is
  the AMD-type continuation, counted.

*Net* = (forgone - avoided) per entry, in bp. Positive means the cap COSTS return against O0.
Roster sigma_20: median 1.52% (W), 1.27% (H); p90 3.03% / 2.14%.

| arm | misses W / H / D | net bp/entry at h = 20, W / H / D | net at h = 5, W / H / D |
|---|---|---|---|
| O1' flat 20% | 1 / 0 / 1 (0.007% / 0 / 0.020%) | -0.06 / 0 / -0.09 | -0.07 / 0 / -0.45 |
| V(1, 20) | 644 / 523 / 328 (4.8% / 3.9% / 6.6%) | **+4.70 / +4.46 / +9.17** | -1.73 / -1.66 / -2.62 |
| V(2, 20) | 109 / 99 / 55 (0.81% / 0.73% / 1.10%) | +0.41 / +0.67 / +1.91 | -0.95 / -0.65 / -1.85 |
| V(3, 20) | 39 / 49 / 20 (0.29% / 0.36% / 0.40%) | +0.18 / +0.34 / +0.93 | -0.62 / -0.52 / -1.37 |
| V(4, 20) | 18 / 36 / 8 (0.13% / 0.27% / 0.16%) | -0.09 / +0.33 / -0.05 | -0.40 / -0.22 / -1.20 |
| V(5, 20) | 9 / 21 / 6 (0.07% / 0.16% / 0.12%) | -0.13 / +0.20 / -0.09 | -0.27 / -0.06 / -0.99 |

(n = 60 reads within a few hundredths of n = 20 at k >= 3; both are in `step1_run.txt`.)

**The arms, each broken alone:**
* **V at k = 1 to 2: broken on cost.** It misses 0.7% to 6.6% of entries, and over 20 sessions it
  forgoes more continuation than it saves in overpayment (net +0.4 to +9.2 bp per entry against
  O0). An up-gap of one to two daily moves is ordinary, and the entries it drops continue on
  average. This is the "missed winners" cost Hussain asked measured, and here it dominates. It is
  also the gap logic R-CL479-2 ruled out ("No gap logic in the order path"), since it removes a
  selected slice of entries.
* **V at k = 3: broken on the declared set.** Net +0.93 bp at h = 20 on D. The five auction
  listings' largest misses continued: AMD +37.5% then +13.1%, +15.3% then +32.5%, and +13.1% then
  +15.9%.
* **V at k = 4 to 5: close to costless, and it binds on the gaps Hussain means.** It misses 0.07% to
  0.27% of entries, with net between -0.13 and +0.33 bp at h = 20 (within noise of zero). At h = 5
  it is a saving of 0.06 to 1.20 bp. It binds well inside 20% on a quiet name: on a 1.5% sigma
  name, 4 sigma is a 6% cap. So it bounds the trade by its own risk, not by price.
* **O1' flat 20% (the outer limit alone).** It binds once in 13,500 and almost never on a quiet
  name, which is exactly Hussain's objection: a thin-margin trade on a low-volatility name can be
  ruined by a 10% gap that a 20% cap lets through.
* **Stop / target form: not measurable today.** No strategy declares one. Its form is fixed now so
  it can be built when one is declared: the gap may use no more than a share f of the stop distance
  (entry to stop) or of the target distance. f is not chosen here: with no declared stop on record,
  no f can be derived from data, and choosing one a priori for no consumer would be a number
  outrunning its evidence (S9).

**What step 1 leaves standing:** V(k, 20) at k in {4, 5}, inside the 0.20 outer limit, with the stop
form specified but dormant. Still owed: which k (step 3), the causal sigma window's failure modes
(a sigma read on a halted or stale series, an earnings day, a name with under 21 sessions), and
the read on the strategies' own entries rather than every day.

## 2. Step 2: the sources, graded and quoted from full text

**Four-step: step 2 of 4**

| Grade | Source | Quote | Bears on |
|---|---|---|---|
| A | SEC, Order Disapproving the Twenty-Third Amendment to the LULD NMS Plan, Release 34-101036 (16 Sept 2024), 89 FR 77203-77208, https://www.govinfo.gov/content/pkg/FR-2024-09-20/html/2024-21508.htm. Primary regulatory text, **read in full** 2026-12-24 by this session (53,085 bytes, sha256 7cc21f0dfd78; 7,553 words as text) | §II: the US price bands are FLAT percentages by tier, *"5% for Tier 1 NMS Stocks with a Reference Price more than $3.00"*, *"10% for Tier 2 NMS Stocks with a Reference Price of more than $3.00"*. Fn 51, the plan participants: *"the purpose of having different LULD tiers is to assign Price Bands that are commensurate with a security's underlying volatility"*. §IV.C, the Commission: *"volatility is an imprecise metric for determining Price Bands. This is because volatility is averaged over many days and many stocks, while the Price Bands are meant to curb extraordinary volatility (e.g., the velocity of significant price moves). Average levels of volatility, therefore, are a coarse metric in determining whether a stock can sustain tighter Price Bands."* §IV.C: tighter bands *"would unduly interrupt trading activity driven by fundamental value changes"*. Fn 73: price changes *"driven by new information rather than a temporary liquidity gap"* are *"less likely to revert"*. | BOTH WAYS. **For** the risk form: the venues' own aim is a band *"commensurate with a security's underlying volatility"*. **Against** it (the source that argues the other way): a trailing average volatility is a coarse guide to a single extraordinary move, and a band too tight cuts off moves driven by new information, which continue rather than revert. That is the missed-winner cost step 1 measured: at k = 1 to 2, the forgone 20-session continuation exceeds the overpayment avoided. **Scope:** a market-wide intraday trading-pause mechanism on US NMS stocks and ETPs, judged on about 2,000 Tier 2 ETPs; not an entry cap, not the opening auction, no measured forgone return. Whether its point carries to a 20-day sigma used as an auction cap is this note's reading, not the order's claim |
| — | Janse van Rensburg & Van Zyl, "Price Gaps and Volatility: Do Weekend Gaps Tend to Close?", J. Risk Financial Manag. 18(3):132 (2025), https://www.mdpi.com/1911-8074/18/3/132 | not read in full by this session (a research leg read it through a summarising fetch, which is not a full read under addendum 1833) | **NOT USED.** Scope noted for a later read: weekend gaps on three indices, not single stocks |
| — | Glasserman, Krstovski, Laliberte & Mamaysky, "Does Overnight News Explain Overnight Returns?", arXiv:2507.04481v1 (2025) | as above: a summarising fetch, tables not reached | **NOT USED** |
| — | the LULD Plan text and its Appendix A (PDF); Kaminski & Lo, "When do stop-loss rules stop losses?", J. Financial Markets 2014; CME Globex dynamic circuit breakers (Rule 589); Lou, Polk & Skouras, "A tug of war", JFE 2019 | not reachable as full text by this session (PDF undecodable, 403 or 405, or timed out) | **NOT USED.** To be asked of amos-assistant under addendum 1833: Kaminski & Lo bears on the dormant stop-share form; Lou, Polk & Skouras on overnight-to-intraday reversal |

**Graded leg: one A source read in full (the SEC order above).** No source read in full measures
a 20-session continuation after a large single-stock opening gap, or prices an auction cap at any
k. So that leg rests on our own store alone (step 1), and it is named as the thin leg.

**What the sources change in step 1.**
* The risk form is the venues' own stated aim (fn 51), so Hussain's direction is not novel market
  design. But the regulator's warning (§IV.C) is the exact failure mode of a TIGHT k: a trailing
  sigma is an average, and it under-reads the day news arrives. The cap must therefore not be
  tight. Step 1's k = 1 to 2 result (net cost +0.4 to +9.2 bp at h = 20) is this warning,
  measured on our names.
* Fn 73 (information-driven moves continue) is the mechanism behind step 1's largest misses
  continuing: AMD +37.5% then +13.1%, and +15.3% then +32.5%. A cap at k = 4 to 5 still binds on
  those. It is a bound on a catastrophe priced in the trade's own risk units, not a filter on
  ordinary up-gaps.
* The flat outer limit (0.20) is the shape the US venues use (5% / 10% / 20% by tier), so keeping
  `QUOTE_DECISION_BAND` as the outer net matches venue practice.
