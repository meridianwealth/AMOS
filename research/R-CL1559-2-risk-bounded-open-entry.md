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

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Recommendation: V(4, 20), a buy limit-on-open capped by the trade's own volatility inside the
ruled outer limit; exits unchanged.** When `order_session.resolve` returns NEXT_OPEN_AUCTION for an
ENTRY (a BUY), the order goes as LMT + OPG at

    limit = d x (1 + min(4 x sigma_20, QUOTE_DECISION_BAND)), rounded DOWN to the contract's increment

where d is the decision close and sigma_20 is the standard deviation of the 20 daily log returns of
the adjusted close ending on the decision day (causal, the same series the decision read). Then:
* an open at or below the limit fills at the opening price, exactly as a market-on-open would;
* an open above it is cancelled by the venue (B, NYSE Rule 13(c)(3); B, IBKR, both carried from
  R-CL1559-1), and CL-493's re-read records the MISS with the venue's word;
* **exits stay market-on-open**, as ruled (addendum 1995), and so do IN_SESSION and CONTINUOUS
  orders, which CL-1510's band checks at the send;
* **fail closed:** a series with fewer than 21 adjusted closes up to d, or a sigma that is not
  finite and positive, REFUSES the send (no order), as an unreadable `tifTypes` or increment
  already does. It never falls back to the flat 0.20.

**Provenance of each figure.**
* **k = 4: derived from data** (step 1, the live store's roster W and H and the declared set D),
  against a materiality bar chosen a priori before the gate: the cap may cost at most 0.5 bp per
  entry against market-on-open, at h = 5 and h = 20, in each of W, H and D. That is one tenth of
  the 5 bp tick of R-CL1510-1's cost reading, a cost below anything the pilot's fills can resolve.
  k = 4 is the tightest k on the measured grid {1, ..., 5} that meets it (k = 3 fails on D, +0.93
  bp at h = 20). The tightest is chosen because Hussain's direction is to protect the thin-margin
  trade.
* **n = 20: chosen a priori** (one trading month, the conventional short window), and checked by
  step 1: n = 60 reads within a few hundredths at k >= 3.
* **0.20: ruled** (`QUOTE_DECISION_BAND`, R-CL1510-1, addendum 1949), kept as the outer limit only.

**What it means in his terms.** On a quiet name (sigma_20 about 1.5%, the roster median) the cap
is about 6% above the decision price, not 20%. On a volatile one (sigma_20 3%, the roster p90) it
is about 12%. At 5% or more it is the 20% outer limit. So a 10% gap on a quiet name is refused,
which is the case Hussain named: the gap would have eaten a thin-margin trade's edge.

**The stop and target form, specified and dormant.** When a strategy declares a stop distance s
(entry to stop, as a fraction of entry), the cap becomes min(f x s, 4 x sigma_20, 0.20): the gap
may use at most a share f of the stop. Today no strategy declares one, so f cannot be derived from
data, and it is not proposed. It returns as its own ruling when the first stop is declared,
measured then on that strategy's own stops.

**What V(4, 20) does that the row's check does not require:**
* It prices the bound in each trade's own risk units, so one rule protects the quiet name and the
  volatile one alike, which a single flat band cannot.
* It keeps the trade set: it misses 0.13% to 0.27% of entries, at a measured return cost within
  noise of zero (net -0.09 to +0.33 bp at h = 20).

**Why not the others, the honest case for each:**
* *O0 (today, the default if unanswered):* the expected cost of the unbounded tail is 0.05 to 0.35
  bp per entry (R-CL1559-1). But it lets a quiet name's 10% gap through, which is Hussain's
  objection.
* *O1' flat 20%:* ruled out by addendum 1995.
* *k = 1 to 3:* costlier. On D, k = 3 forgoes +0.93 bp per entry at h = 20, and k = 1 to 2 is the
  gap logic R-CL479-2 ruled out. The SEC's warning on tight bands (step 2) applies.
* *k = 5:* also costless, and binds less often (0.07% to 0.16%). It is the fallback if Hussain
  wants the bound to bind still less.

**The settled ruling, named:** like O1', this changes item 1 of R-CL479-2 (*"market-on-open,
unchanged"*) for BUY entries only. Addendum 1995 already directs that change in kind, so it is
named, not re-asked.

**The ask for Hussain (one question):** *"For an entry sent to the opening auction, cap the price
it may fill at by the stock's own recent volatility: no more than 4 times its normal daily move
above the decision price (about 6% on a typical name, 12% on a volatile one), never more than the
20% outer limit, and never on exits. On our names' history that refuses about ~~1 entry in 500 to 1
in 750~~ 1 entry in 370 to 1 in 750 *(corrected 2026-12-24, session A3: 0.13% to 0.27% is 1 in 750 to 1 in 370)*, and the trades it refuses would, on average, have made about what they saved, so it costs
nothing measurable while stopping a big gap from eating a thin trade. When a strategy declares a
stop, the cap tightens to a share of that stop, a share you would rule then. Adopt it?"*
**Default if unanswered:** O0, today's market-on-open, unchanged.

## 4. Step 4: pre-registration of the R-CL1559-2 gate (before the gate is committed or run)

**Four-step: step 4 of 4, pre-registration.** Written and committed before
**scripts/mc_cl1559_2_vol_cap.py** exists. The gate is then committed alone and run once.

**The arms**, each a pure function of (side, decision price d, sigma_20, opening price o, the
h-session closes, tick t):
* **V4 (recommended):** a BUY fills at o iff o <= L, with L = floor(d x (1 + min(4 x sigma_20, 0.20)) / t) x t.
  A BUY with sigma_20 not finite and positive, or with fewer than 21 closes, is REFUSED (no fill,
  counted apart from misses). A SELL fills at o always.
* **O0:** every order fills at o.
* **O1':** as V4 with the cap fixed at 0.20.
* **V3 and V5:** as V4 at k = 3 and k = 5.

**The store** is step 1's: the live tree's `data/cache/*_ohlcv.csv` for T2's roster (27 of 34
series with an OHLCV cache) and the five declared auction listings, on the adjusted basis. W is
the last 500 entries per roster series, H the 500 before, D the declared set's last 1,000. Step 1
read all three, so **none is a holdout**, and the gate checks k on the store it was read from.
That is named as this design's chief weakness.

**Plants, on seeds 1559 and 20261224 and one fresh seed recorded at the run:** 3,000 rows drawn
per seed from W. On each, the open is replaced by d x (1 + g):
* g = 6 x sigma_20 and g = 10 x sigma_20 (a gap beyond the trade's own risk, each capped at 0.19
  so the plant tests V4 and not the outer limit);
* g = 0.25 (beyond the outer limit);
* g = 2 x sigma_20 (an ordinary gap the cap must let through: the twin);
* g = -0.25 on a SELL (an exit into a crash).

Each runs on ticks t in {0.01, 0.005, 0.0001}. Two fail-closed plants per seed: sigma_20 set to
0, and to NaN.

**Hypotheses, on V4:**
* **H1 (cost):** on the real rows, V4's net cost against O0 (forgone open-to-close return minus
  the overpayment avoided, summed over misses, per entry) is at most +0.5 bp per entry at h = 5
  and at h = 20, in each of W, H and D. **Materiality, chosen a priori** (step 3): one tenth of
  R-CL1510-1's 5 bp cost-reading tick.
* **H2 (the bound):** on every real row and every plant, no V4 BUY fills above d x (1 + min(4 x
  sigma_20, 0.20)). Every 6-sigma, 10-sigma and +25% plant is a miss. Every 2-sigma plant fills.
  L lies in (cap - t, cap] on every tick.
* **H3 (exits fill):** V4 fills 100% of SELLs, real and planted.
* **H4 (fail closed):** every sigma = 0 and sigma = NaN plant is REFUSED, never filled.

**Each competing arm must turn ITS hypothesis red:** O0 reds H2 (it fills the 6-sigma and +25%
plants). O1' reds H2 (it fills the 6-sigma plants, all below 0.19). V3 reds H1 on D (step 1 read
+0.93 bp at h = 20).

**Decision rule, fixed now:** GREEN iff V4 holds H1 (W, H and D, both horizons), H2 (every seed
and tick), H3 and H4, AND each competing arm reds its named hypothesis. Then V4 is presented as
recommended. Any failure is RED, and the recommendation returns to step 3 with the failing figure.

**Counted trials:** step 1 read 11 arms (O1' and V(k, n) for k in 1..5, n in {20, 60}) at three
horizons on W, H and D, exploratory, and they are counted as those 11. This gate's run is its
counted run 1. V5 is reported and not required to fail.

**What the gate cannot test, stated now:**
* the real strategies' entries: every day is read as an entry, as in step 1;
* the venue's acceptance of LMT + OPG per contract: read at the send, refusing when unread
  (R-CL1559-1);
* the official opening cross against the vendor's daily open (R-CL1559-1).

**Record:** `artifacts/mc_cl1559_2_vol_cap.json`, through `gate_report.write_record`.

## 5. Step 4: results of the R-CL1559-2 gate against the pre-registration at 94734dee (gate b2bdc5f2), run 1

**Four-step: step 4 of 4, results.** One run of `scripts/mc_cl1559_2_vol_cap.py` (the gate's
counted run 1), seeds 1559, 20261224 and the fresh 2954955149, on the live tree's store. Record
`artifacts/mc_cl1559_2_vol_cap.json`; output `research/data/R-CL1559-2/gate_run_1.txt`. Legs: W
13,500 and H 13,500 entries (27 roster series), D 5,000. **Verdict RED, as registered.**

| arm | H1 net bp/entry h=5 / h=20, W; H; D | misses W / H / D | 6/10-sigma plants filled (of 54,000) | holds |
|---|---|---|---|---|
| V4 (recommended) | -0.40 / -0.09; -0.22 / +0.33; -1.20 / -0.05 | 18 / 36 / 8 | **1,116** | H1 H3 H4 (**H2 RED**) |
| O0 | 0 / 0; 0 / 0; 0 / 0 | 0 / 0 / 0 | 54,000 | H1 H3, reds H2 as registered |
| O1' | -0.07 / -0.06; 0 / 0; -0.45 / -0.09 | 1 / 0 / 1 | 54,000 | H1 H3, reds H2 as registered |
| V3 | -0.62 / +0.18; -0.52 / +0.34; -1.37 / **+0.93** | 39 / 49 / 20 | 216 | reds H1 as registered |
| V5 | -0.27 / -0.13; -0.06 / +0.20; -0.99 / -0.09 | 9 / 21 / 6 | 2,322 | H1 H3 H4 |

The other H2 legs held for V4: 0 real buys filled above the cap, 0 of 27,000 +25% plants filled, 0
of 27,000 2-sigma twins missed, 0 limits off the grid. H3: 0 sells missed. H4: 0 of 54,000
fail-closed plants filled.

**Why H2 is red: the plant, not the bound.** The registered 6- and 10-sigma plants were capped at
a gap of 0.19 "so the plant tests V4 and not the outer limit". On a row with sigma_20 >= 4.75%,
V4's own cap, min(4 x sigma_20, 0.20), is already >= 0.19, so the capped plant lies AT OR BELOW
the cap and correctly fills. Re-read on the same three seeds (an uncounted diagnostic, stated):
**all 1,116 V4 fills are plants whose gap was at or below V4's own cap; 0 lay beyond it.** V3's 216
and V5's 2,322 have the same cause. The registered H2 cannot pass for ANY volatility-capped arm on
a high-sigma row, so it was mis-specified. This is a defect in the check, found by its run.

**What follows, by the decision rule.** RED stands for run 1, and the result is not re-scored.
Under R3 nothing about the check is changed in the same act as a verdict. The plant defect goes
to a re-registration (a new section, committed before any run 2), which draws the 6- and
10-sigma plants as a gap strictly beyond each row's V4 cap and below the outer limit, on rows
where such a gap exists. The recommendation is not presented until a registered run is GREEN.
H1, V4's cost, held on every leg and horizon: the largest net cost is +0.33 bp at h = 20 on H,
under the 0.5 bp bar.

## 6. Step 4: re-registration of the R-CL1559-2 gate for run 2 (before the gate is changed or run again)

**Four-step: step 4 of 4, re-registration.** Committed before the gate is amended and before run 2.
Everything in section 4 stands except the one plant named below; run 1's RED (section 5) stands
as recorded.

**The one change: the "beyond the trade's own risk" plants.** In place of section 4's 6- and
10-sigma opens capped at 0.19: on each drawn row, with V4's cap c = min(4 x sigma_20, 0.20), two
opens d x (1 + c + (0.20 - c)/3) and d x (1 + c + 2(0.20 - c)/3). Both lie strictly beyond V4's
cap and strictly inside the outer limit. A row with c >= 0.19 has no such gap wide enough to
resolve against a tick, so it is skipped for these two plants only, and the skipped rows are
counted and reported. **This ties the plant to the recommended arm's cap**, which is what H2
claims about V4. It does not weaken the competing-arm tests: O0 and O1' fill these opens (each is
below 0.20), so each must still red H2, and V3 misses them, as it should.

**Unchanged:** the arms, the store and legs, the +25% plant, the 2-sigma twins, the sell plant,
the fail-closed plants, H1 to H4 as stated, the decision rule and the competing arms' named reds.
**Seeds for run 2:** 1559, 20261224 and one new fresh seed recorded at the run. **Counted trials:**
run 1 (RED, section 5), its uncounted diagnostic re-read, and run 2.

## 7. Step 4: results of the R-CL1559-2 gate, run 2, against the pre-registration at 94734dee as re-registered at 11912215 (gate a18d1191)

**Four-step: step 4 of 4, results.** One run of `scripts/mc_cl1559_2_vol_cap.py` as amended (the
gate's counted run 2), seeds 1559, 20261224 and the fresh 2327972422, on the live tree's store.
Record `artifacts/mc_cl1559_2_vol_cap_run2.json` (run 1's record is kept unchanged); output
`research/data/R-CL1559-2/gate_run_2.txt`. Legs as run 1. **Verdict GREEN.**

| arm | H1 net bp/entry h=5 / h=20, W; H; D | misses W / H / D | beyond-cap plants filled (of 52,896; 552 rows skipped, cap >= 0.19) | holds |
|---|---|---|---|---|
| V4 (recommended) | -0.40 / -0.09; -0.22 / +0.33; -1.20 / -0.05 | 18 / 36 / 8 (0.13% / 0.27% / 0.16%) | **0** | H1 H2 H3 H4 |
| O0 | 0 / 0; 0 / 0; 0 / 0 | 0 / 0 / 0 | 52,896 | reds H2 as registered |
| O1' | -0.07 / -0.06; 0 / 0; -0.45 / -0.09 | 1 / 0 / 1 | 52,896 | reds H2 as registered |
| V3 | -0.62 / +0.18; -0.52 / +0.34; -1.37 / **+0.93** | 39 / 49 / 20 | 0 | reds H1 as registered |
| V5 | -0.27 / -0.13; -0.06 / +0.20; -0.99 / -0.09 | 9 / 21 / 6 | 3,414 (beyond V4's cap, within V5's) | H1 H3 H4 |

For V4: 0 real buys filled above its cap; 0 of 27,000 +25% plants filled; 0 of 27,000 2-sigma
twins missed; 0 limits off the grid; 0 sells missed; 0 of 54,000 fail-closed plants filled.

**Decision, by the rule of section 4:** V4 is presented as recommended.

**Break-test, the method's seven items (addendum 411):**
* **Reused holdout:** step 1 read W, H and D before k was chosen, and the gate checks k on the
  same store (sections 4 and 6 say so). No leg is a holdout. k = 4 was chosen against an a-priori
  cost bar, not fitted to maximise anything, and V3 failing that bar on D is the binding fact.
* **Hindsight labels:** none. A gap, a trailing sigma and a later close are prices on dates. The
  sigma is causal, ending on the decision day.
* **Small N per cell:** the misses are 18, 36 and 8. The cost figures' sign is not reliable at that
  N, which is why the bar is a ceiling of +0.5 bp and not a claim of saving. The thin cell is named:
  D has 8 misses.
* **Uncounted trials:** step 1's 11 arms are counted. Gate runs 1 (RED) and 2 (GREEN) are
  counted. Run 1's diagnostic re-read is stated as uncounted, and it changed no hypothesis or bar,
  only the plant that could not test one.
* **Cost differences:** a missed LOO costs no fee (the venue cancels it). Its cost is the forgone
  return, measured at h = 5 and h = 20 with AMD-type continuations counted, as Hussain asked.
* **A settled ruling it re-opens:** R-CL479-2 item 1 for BUY entries only, as addendum 1995
  already directs. R-CL1510-1's 0.20 is re-used, not re-opened. R-CL286-1 (the realtime feed) is
  untouched: V4 reads only the daily closes the decision already read.
* **An existing module it duplicates:** none. Nothing bounds the auction price today (R-CL1559-1).
  The trailing sigma would be computed from the decision's own series. Whether an estate module
  already computes a causal close-to-close sigma is checked at build (`capability_inventory
  --check volatility`) and re-used if one exists.

**Does it miss a scenario the research covered?**
* SEC, LULD Amendment 23 order §IV.C, on average volatility under-reading an extraordinary move:
  the cap fails closed on a sigma it cannot read, and the 0.20 outer limit holds when sigma is
  stale-high. It does not cure a sigma read low the day before news. That residual is named; it
  is why k is 4 and not 1 to 2.
* Information-driven moves continue (fn 73): measured as the forgone continuation (H1), and still
  within the bar at k = 4.
* NYSE Rule 15's delayed open and 13(c)(3)'s *"opens on a quote"* behave as under R-CL1559-1: a
  LOO waits like a MOO, and a cancellation is a recorded MISS.
* Not covered, named: the strategies' own entries (every day is read as an entry), and whether
  IBKR accepts LMT + OPG per contract (read at the send, refusing when unread).

**Simulation leg (planted run):** scripts/mc_cl1559_2_vol_cap.py, run 2. Opens beyond V4's cap
RED O0 and O1' (52,896 filled). The real entries' cost RED V3 on D (+0.93 bp). The real entries
of W, H and D, the +25%, 2-sigma, sell and fail-closed plants GREEN on V4.

**Own measurement:** derived from data on the live tree's `data/cache/*_ohlcv.csv` for T2's
roster and the five declared auction listings (step 1 and both runs).

**Agreement:** the store (V4 costs at most +0.33 bp per entry and binds on 0.13% to 0.27% of
entries, the quiet name's 10% gap among them), the regulator's text (bands commensurate with
volatility are the venues' own aim, and too tight a band cuts off information-driven moves) and
the code (one session decision, a cancellation already recorded as a MISS) agree on a
volatility cap at k = 4 inside the 0.20 outer limit. **They disagree on the instrument:** the SEC
calls average volatility a coarse metric, and our cap uses exactly a 20-day average. The store
says the coarseness costs nothing measurable at k = 4 and a great deal at k = 1 to 2. That
disagreement, and the change to market-on-open for buys, is what Hussain is asked to rule.

## 8. Step 4: re-registration for run 3, the strategies' ACTUAL entries with a held-back period (Hussain's send-back, addendum 2044; before the gate is written or run)

**Four-step: step 4 of 4, re-registration.** Session A3, 2026-12-24. Committed before
**scripts/mc_cl1559_2_entries.py** exists; that gate is then committed alone and run once.
Sections 1 to 7 stand as recorded. Run 2's GREEN is not re-scored.

**Why this run exists.** Hussain sent R-CL1559-2 back (addendum 2044) on the weakness section 7
named: *"this weaknessis a bit costly if it doesnt follow the strategy's entries??"* Entries cluster
on momentum days with bigger opening gaps, so the cap may bind more often there and block the
continuation. Runs 1 and 2 read every day as an entry, and on a store that step 1 had already read.
This run reads only the days a T2 strategy's own frozen rule enters, and it reads them on a period
that k = 4 never saw.

**The held-back period.** Step 1 and runs 1 and 2 read the last 1,000 entries of each roster
series (W, H) and of each declared series (D). The earliest bar any of them read, counting each
entry's 20-day sigma window, is **2022-11-29** (AAPL.US). **Holdout = entries whose decision day
is before 2022-11-29.** Entries on or after it are the in-sample leg, reported only. I computed the
cutoff and the entry counts below before writing this section. No miss, gap or return was read.

**The strategies (set A, the gating set):** every T2 strategy in `data/tester/t2_status.json` that
trades a listed equity and has an OHLCV cache with opens, with its frozen family and params from
`data/tester/t0_frozen.jsonl`. Entries come from `held_book._rule_signals` on the adjusted close.
An entry is a day whose signal is True while the position is flat. The decision price d is that
day's adjusted close, and the open o is the next session's adjusted open. sigma_20 and the
h-session closes are as in section 4.

| strategy | family | instrument | holdout entries | in-sample entries |
|---|---|---|---|---|
| S-BG-0238 | breakout (N 20, M 10) | AMD.US | 168 | 23 |
| S-BG-0239 | ma_cross (N 200) | AMD.US | 102 | 15 |
| S-BG-10696 | divergence | AIQUY.US | 92 | 17 |
| S-BG-10924 | macd | ATEYY.US | 192 | 47 |
| S-BG-11265 | rsi_reversion | CHRW.US | 73 | 14 |
| S-BG-14325 | stoch_rsi | MCK.US | 309 | 45 |
| S-BG-15164 | stretch_reversion | PSO.US | 138 | 20 |

**Excluded, named:**
* the FOREX strategies (S-BG-7669, -7685, -7900, -7903): a currency pair has no opening auction;
* S-BG-8878 (ABBN.SW), S-BG-10385 (009150.KO) and S-BG-12567 (DPLM.LSE): their caches carry closes
  only (`date,value`), so no open exists to test;
* the buy_and_hold strategies: one entry each, not a family of entries.

**Set B, the family breadth (gating per family):** each of set A's seven frozen rules, applied to
every listed-equity series the gate can read with opens. That is the run-2 roster with an OHLCV
cache, the declared set, and set A's own instruments, holdout entries only. This set gives each
family, breakout above all, enough entries to read a miss rate. It answers whether the family's
entry days carry bigger gaps, not only one instrument's.

**Set P, the paper record (reported only):** each set-A strategy's entries in
`data/tester/t1_state.jsonl` (a `held` change from 0 to 1, decision day `last_date`). It is all
in-sample and few, so it gates nothing.

**The baseline, for Hussain's exact question:** on the same holdout, for the same instruments, the
miss rate with every day read as an entry. The ratio of the entry-day miss rate to the every-day
rate says whether the cap binds more often on entries. It is reported per family.

**Arms:** V4 (recommended), V5 (the fallback), V3, O1' and O0, as in section 4, on tick 0.01.
Exits are not tested: they stay market-on-open in every arm.

**Hypotheses on V4, holdout only:**
* **H5 (binds rarely on entries):** in set B, for each family, V4's miss rate on entries is at
  most **1.0%**. Materiality is chosen a priori. 1% is about four to eight times the every-day rate
  measured in run 2 (0.13% to 0.27%), so a family past it is one where the cap binds materially
  more often on entry days, which is the concern. The Clopper-Pearson 95% upper bound is reported
  beside each rate.
* **H6 (costs nothing measurable on entries):** V4's net cost against O0 is at most **+0.5 bp per
  entry** at h = 5 and at h = 20, measured three ways: in set B per family, in set B pooled, and in
  set A pooled. Net cost is the forgone open-to-close_h return of each miss, minus the overpayment
  avoided, per entry, as in H1. This is H1's bar, unchanged.
* Each set-A strategy's misses are listed one by one (date, gap, sigma_20, forgone at h = 5 and
  h = 20), so a costly miss is visible however small the cell.

**Decision rule, fixed now:** GREEN iff V4 holds H5 for every family in set B and H6 on all three
readings at both horizons. Then V4 is re-presented with these figures. If V4 fails and V5 holds
every leg, V5 is re-presented as the recommendation, with V4's failure stated. If neither holds,
the verdict is RED, and the recommendation returns to step 3 with the failing family and figure.
In that case the default stays O0, market-on-open, as addendum 1995 holds.

**Small N, named now:** set A's cells hold 73 to 309 entries, and a single miss with a large
continuation can move a cell's cost by several bp. That is why the per-family gate reads set B,
and why set A gates only pooled. A set-B family with fewer than 300 holdout entries is reported as
thin, with its Clopper-Pearson bound, and it still gates.

**Counted trials:** step 1's 11 arms, runs 1 and 2 of `mc_cl1559_2_vol_cap.py`, and this gate's
counted run 3. There is no sampling: every entry is enumerated, so no seed applies. The five arms
are read once.

**What this run cannot test, stated now:** entries the venue would have refused for other reasons;
whether a missed entry is re-sent at the next open (CL-493's re-read records the miss, and the cost
here assumes the whole h-session continuation is lost, as in H1, which is the conservative
reading); and the opening cross against the vendor's daily open (R-CL1559-1).

**Record:** `artifacts/mc_cl1559_2_entries.json`, through `gate_report.write_record`; output
`research/data/R-CL1559-2/gate_run_3.txt`.

## 9. Step 4: results of run 3 against the re-registration at 8ca222ea (gate 779e267d, bound fix bb2c074c)

**Four-step: step 4 of 4, results.** One counted run of `scripts/mc_cl1559_2_entries.py` on the
live tree's store. The record is `artifacts/mc_cl1559_2_entries.json` and the output is
`research/data/R-CL1559-2/gate_run_3.txt`. A first attempt crashed in the Clopper-Pearson bound
(an overflow on the every-day baseline) before it printed any figure or wrote any record. Its
traceback is kept at `gate_run_3_crash.txt`. The bound was moved to log space in bb2c074c, with no
arm, set, hypothesis, bar or cutoff changed, and the run was then made once. The cutoff
re-derived as 2022-11-29, as registered.

The legs: set A has 7 strategies with 1,074 holdout entries and 181 in-sample entries. Set B
has 41,041 holdout entries on 35 listed series. The baseline has 250,572 holdout days.
**Verdict RED, as registered: V4 holds H5 and fails H6; V5 fails H6 as well.**

**H5, the frequency Hussain asked about, holds.** On the strategies' actual entry days the cap
binds no more often than on an ordinary day, and on breakout it binds less often:

| family (set B, holdout) | entries | V4 misses | V4 miss rate (CP95 upper) | ratio to every-day 0.218% | V4 net bp h=5 / h=20 | V5 net bp h=5 / h=20 |
|---|---|---|---|---|---|---|
| breakout | 6,020 | 8 | 0.13% (0.26%) | 0.61 | -0.30 / +0.35 | -0.14 / +0.23 |
| divergence | 4,203 | 8 | 0.19% (0.38%) | 0.87 | -0.01 / **+0.73** | +0.05 / **+0.76** |
| ma_cross | 4,019 | 6 | 0.15% (0.33%) | 0.68 | -0.75 / -0.03 | -0.22 / +0.40 |
| macd | 10,506 | 16 | 0.15% (0.25%) | 0.70 | -0.14 / **+0.65** | -0.17 / **+0.60** |
| rsi_reversion | 2,682 | 4 | 0.15% (0.38%) | 0.68 | -0.33 / -0.44 | +0.07 / +0.12 |
| stoch_rsi | 9,075 | 21 | 0.23% (0.35%) | 1.06 | -0.15 / +0.24 | -0.27 / +0.05 |
| stretch_reversion | 4,536 | 12 | 0.26% (0.46%) | 1.22 | -0.31 / **+1.71** | -0.50 / **+1.14** |
| **B pooled** | 41,041 | 75 | 0.18% | 0.84 | -0.24 / **+0.502** | -0.19 / +0.45 |

The every-day baseline on the same 35 series and period: V4 545 of 250,572 (0.218%), V5 274
(0.109%).

**H6, the cost, fails at h = 20.** The h = 5 cost is negative (a saving) in every family. At
h = 20 the entries the cap refuses go on to rise by more than the overpayment it avoided, by
+0.65 to +1.71 bp per entry in divergence, macd and stretch_reversion. B pooled is +0.502 bp,
just over the bar. Hussain's concern is borne out in COST, not in frequency: the cap does not
bind more often on entries, but when it binds on an entry, the trade it blocks tends to run.

**Set A, the strategies themselves (holdout):** 2 V4 misses in 1,074 entries. Pooled net is
-1.37 / **+1.15** bp at h = 5 / h = 20 (V5 -1.18 / +1.33). The two misses, one by one:
* S-BG-10696 (divergence, AIQUY.US), 2017-04-24: gap +6.2% against a cap of 2.7% (sigma_20 0.68%).
  The forgone return was +37 bp at h = 5 and **+542 bp at h = 20**.
* S-BG-15164 (stretch_reversion, PSO.US), 2022-02-25: gap +10.2% against a cap of 5.3% (sigma_20
  1.33%). The forgone return was **-681 bp at h = 5** and **+1,517 bp at h = 20**.

The breakout strategy (S-BG-0238, AMD.US): 0 misses in 168 holdout and 23 in-sample entries. In
set A, 1 in-sample miss (S-BG-10924, macd). **Set P (paper):** 19 entries across the 7
strategies, all readable, 0 V4 misses.

**What the decision rule gives.** RED: neither V4 nor V5 holds every leg. The recommendation
returns to step 3 with the failing figures: divergence, macd and stretch_reversion at h = 20, and
set A pooled at +1.15 bp. **Opening-auction buys stay O0, market-on-open, as addendum 1995 holds.**
Run 3 is not re-scored.

**Break-test of this run:**
* **Reused holdout:** none. Every gating figure is dated before the first bar any earlier run read.
* **Hindsight labels:** none. Entries are the frozen rules' own signals, sigma is causal, and h is
  forward.
* **Small N per cell:** the h = 20 costs rest on 8 to 16 misses per failing family, and set A on 2.
  One miss with a large continuation (PSO, +1,517 bp) moves a cell by bp. The sign at h = 20 is
  consistent across five of seven families and across V4 and V5, which is why it is read as a
  finding and not as noise. Its size is not precise.
* **Uncounted trials:** none. One counted run; the crashed attempt produced no figure.
* **Cost differences:** as H1, a missed entry pays no fee. The cost assumes the whole h-session
  continuation is lost (no re-send at the next open), which is the conservative reading named in
  section 8.
* **A settled ruling it re-opens:** none. Addendum 1995's O0 stands.
* **An existing module it duplicates:** none. The fill rule is imported from the run-2 gate, and the
  entries come from `held_book._rule_signals`.

**Simulation leg (planted run):** scripts/mc_cl1559_2_entries.py, run 3. Entry days in set B
are GREEN on H5 for every family. V4 and V5 go RED on H6 at h = 20 in divergence, macd and
stretch_reversion and in set A pooled. The every-day baseline is the twin.

**Own measurement:** derived from data. The sources are the live tree's `data/cache/*_ohlcv.csv`,
`data/tester/t0_frozen.jsonl`, `data/tester/t2_status.json` and `data/tester/t1_state.jsonl`.

**Agreement:** the store and Hussain's reading agree that the cap is costly where it binds on an
entry. On frequency they disagree, and the store answers his first worry: entries do not gap past
the cap more often than ordinary days do. Step 3 is reopened on that basis. The open question is
what the cap would need, if anything, to let an information-driven continuation through. One
candidate is a re-send at the next open after a miss, which this run did not model. Until then,
the default is O0.
