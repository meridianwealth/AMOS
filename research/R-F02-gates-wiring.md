# R-F02 — wiring addendum 665's rulings for CL-65 and CL-172

*2026-10-12, session -f2, cluster F02-GATES-THAT-CANNOT-FAIL. The rulings are
Hussain's (addendum 665); this note is the research, break-test and
reconciliation for BUILDING them, and the six readings the build had to take.*

## 1. The gaps, named before the build (R3)

| Ruling (addendum 665) | What the system did on 2026-10-12, in its absence |
|---|---|
| CL-65 d1: every limit derived from L = 30% on each venue's £10,000; *"the build must read L from one dated configuration, never a literal"* | Nothing read L. The one live sizing path (`scripts/t2_live_run.py` → `estimate_budget`) ran on `capital_gbp=1000.0` and a literal `ruled_dd_limit=0.30`; no book-level drawdown existed on any live path |
| CL-172: the per-strategy ½ / ¾ rungs RETIRED; *"the book ladder from L = 30% ... protects capital"* | No live caller of the rungs (measured), and no book ladder either — the protection the retirement leaned on did not exist |
| CL-65 d2: the SESOI, per strategy, a LABEL, never a pass mark | Formula only in `scripts/mc_cl65_sesoi_v2.py` ("read by nothing"); §18's `detection_power` unproduced, *"every result carries confirmatory weight by omission"* (`governance/hypothesis_registry.py`) |
| CL-65 d3: forward costs all-in at the deployed size; *"the £25 pilot cost is a label that never decides"* | T2 (c)/(d) and T-R14 read the RATE dial at the £25 pilot; T-R7 read the paper rate; no deployed size existed |

What the mechanism does that no check requires: it sizes the book (ERC, vol
budget, gap budget, no leverage) and reads the venue's drawdown from its high
point, which nothing asked for and every ruled throttle needs as input.

## 2. Graded sources

| Grade | Source | What it says (verbatim, from the source) | Bearing |
|---|---|---|---|
| A | Grossman & Zhou 1993, *Math. Finance* 3(3) (abstract read, full text not) | "an investor who, at each point in time, wants to lose no more than a fixed percentage of the maximum value his wealth has achieved" | The drawdown constraint is on TOTAL wealth vs its running max — the book, not a strategy |
| A | Kaminski & Lo 2014, *J. Financial Markets* p.3 | "If the portfolio follows a random walk ... the stopping premium is always negative." | AGAINST per-strategy stops unless returns are serially correlated |
| A | Goldberg & Mahmoud 2017, *Math. Fin. Econ.* Prop. 3.3 | "Conditional Expected Drawdown is convex with respect to portfolio weights" | Separate per-strategy caps double-count diversification |
| A | Clare, Seaton, Smith & Thomas 2013, *J. Asset Mgmt* p.2 | "popular stop loss rules do not add value" | Per-strategy stops, replicated on trend books |
| B | Carver 2015, blog (sells *Systematic Trading*) | "The idea that you can easily improve a profitable equity curve by adding a simple moving average filter is, probably, wrong" | Shapes, does not decide: equity-curve filters per strategy |
| A | Thorp 2006, *Handbook ALM* ch.9 eq. 7.11 | "for f = cf∗, 0<c<2, Prob(V(t,cf∗) reaches yV0 before xV0) = [1 − x∧(2/c − 1)]/..." | c(L) = 0.2128 at L = 30%, δ = 5% — reproduced exactly |
| A | Busseti, Ryu & Boyd 2016, p.6 | "A drawdown of 0.3 means that our wealth dropped 30% from its initial value" | AGAINST reading c(L) as a high-water-mark bound: it bounds the fall from the START |
| A | MacLean, Thorp & Ziemba 2010 p.1 | "Errors in means versus errors in variances were about 20:2:1 in importance" | AGAINST Kelly on an estimated edge; the evidence shrink prices it, the cap does not |
| A | Magdon-Ismail et al. 2004, *J. Appl. Prob.*; Broadie, Glasserman & Kou 1997 p.1 | "β ≈ 0.5826" | Daily-monitored MDD mean 1.2533 − 2×0.5826/√252 = 1.180 vs simulated 1.178: z = 2.165 is the right DAILY figure |
| A | Rej, Seager & Bouchaud 2018 p.2 | "The Brownian model is inadequate and underestimates the probability of drawdowns" | AGAINST trusting z alone: fat tails and clustering deepen drawdowns |
| A | Lakens, Scheel & Isager 2018 (AMPPS, preprint p.7) | "The SESOI is thus independent of the outcome of the study, and should be determined before looking at the data." | The SESOI's inputs exclude the strategy's own results; the deployed size must too (R-F02-6) |
| A | Wagenmakers et al. 2012; de Groot 1956/2014; Nosek et al. 2018 (preprint p.6) | "Preregistration does not favor prediction over postdiction; its purpose is to make clear which is which." | Confirmatory = pre-specified; power is a separate property (R-F02-4) |
| A | Szollosi et al. 2020; Rubin 2020 | "Solving problems of poor statistical practice with preregistration does not compensate for weak theory." | AGAINST reading a label as quality |
| A | Harvey, Liu & Zhu 2016, *RFS* abstract | "A new factor needs to clear a much higher hurdle, with a t-statistic greater than 3.0." | Power must be computed at a multiplicity-adjusted alpha (Bonferroni over the T2 book) |
| A | Harvey & Liu 2015, *JPM* | "it is a serious mistake to use the usual 50% haircut" | AGAINST a fixed margin; recorded beside R-ECON-1's floor, not acted on (R-F02-3) |
| A | Almgren & Chriss 2001; Novy-Marx & Velikov 2016; Korajczyk & Sadka 2004 | "A reasonable estimate for ϵ is the fixed costs of selling, such as half the bid-ask spread plus fees." | All-in cost includes fixed fees and spread; rate-only understates at small size |
| B | Frazzini, Israel & Moskowitz 2018 (AQR WP; AQR sells the funds measured) | "Our methodology accounts for all costs associated with a trade" | Shapes the all-in reading |
| A | Hendershott, Jones & Menkveld 2013 quoting Perold 1988 | opportunity cost "weighted by the size of the unexecuted orders" | A cost the rule does not include — recorded as missed |
| E | IBKR paper-trading page (read 2026-10-12): fills simulated from top of book | — | AGAINST paper containment measuring the market: it measures the simulator against the registry |

## 3. Measured on our own stores (derived from data, 2026-10-12)

* **Book**: `data/forward/fills_unattributed.jsonl` newest `captured_on` is
  2026-08-28 (7 Kraken fills, all before the framework's 2026-10-09 grant);
  IBKR has none; `scripts/capture_venue_telemetry.py` is in no standing loop.
  So the venue book reads **UNMEASURED** on both venues, and the book ladder's
  multiplier is None — stated on every T2 status row, never read as a book
  at its peak.
* **Deployment** over the live tester registry (15 strategies): 7 IBKR
  strategies sized risk-only (£349 to £4,747; gross ≤ 1 binds); 5 refused as
  registry-ABSENT; MXNZAR's two refused by the seam guard (the cache's x1000
  break, CL-40 VOID); ISUS has no daily cache. Economic sizes: AIQUY £4,003,
  CHRW £2,952; three strategies' pass rows carry no F28 capture and read
  UNMEASURED there, never 0 (the first draft read them as 0 — found by
  running it).
* **The live seam guard**, measured on every cached daily series: refuses
  **67 of 1,332 (5.0%)**, almost all small-cap crypto with genuine tenfold
  days (LUNA among them) plus MXNZAR and USDMXN. It fails CLOSED (unsized,
  never mis-sized); only MXNZAR is in the tester book.
* **SESOI**: the shipped `research/sesoi.py` reproduces **128 of 128** rows
  of the ratified table exactly from their own inputs. On the live book every
  label is **EXPLORATORY**: power at the SESOI 0.7%-12.9% over the T2 gate's
  planned 30 fills, 16 to 2,998 years for 80% — addendum 665's
  "no single-instrument strategy can reach confirmatory power" reproduced.
* **No verdict moves**: T2 states before and after on 2026-10-12, **0 of 15
  changed** (every priced strategy is below the 30-fill floor).

## 4. Simulation — `scripts/mc_f02_wiring.py` (GREEN, 21 plants RED, two runs one digest)

Book paths at the framework's own vol budget (13.86%), 2,000 × 3 years, per
world; P(maxDD > L) / exposure changes a year:

| World | none | rungs only | tested melt | banded (0.10) |
|---|---|---|---|---|
| dead (−0.5 SR) | 0.593 / 0 | 0.047 / 4.7 | 0.000 / 250 | 0.000 / 5.3 |
| null | 0.293 / 0 | 0.007 / 4.3 | 0.000 / 249 | 0.000 / 6.7 |
| good (+0.5 SR) | 0.098 / 0 | 0.000 / 2.7 | 0.000 / 246 | 0.000 / 7.7 |
| t(3) tails | 0.265 / 0 | 0.012 / 3.0 | 0.002 / 249 | 0.002 / 5.3 |
| realised vol 1.25× | 0.477 / 0 | 0.044 / 6.0 | 0.000 / 249 | 0.000 / 8.3 |

Median growth: banded equals or beats the melt in every world (good: +4.18%
vs +4.06% a year). **Three of the gate's own claims were false and were found
by running it:** "P(maxDD > L) = 0" (a daily mark lets a t(3) day overshoot;
the framework's own claim is ≤ δ); the fresh seed equalled a fixed one; and
the intake test could pass vacuously (fewer than 10 periods emit nothing).

## 5. The readings taken (self-resolved, PROVISIONAL, each revertible in one word)

* **R-F02-1 — the book ladder's form: the BANDED melt.** The ratified text
  names rungs; the break-test that earned the ratification ran min(melt,
  rungs). Rungs alone breach L in 0.7-4.7% of paths; the melt changes
  exposure every day. The 0.10 band keeps the melt's breach rate, never
  exceeds a ruled rung, and changes exposure 5-8 times a year. The ruled
  words hold (≤ ½ at ½L, ≤ ¼ at ¾L, 0 at L). `BOOK_LADDER_FORM`.
* **R-F02-2 — the per-strategy Grossman-Zhou melt (addendum 151 layer 2) is
  KEPT.** CL-172's ruling retired layer 3's rungs; its evidence never measured
  this melt (`research/R-RISKFIT-per-strategy-throttles.md`: "not re-read").
  The literature leans against per-strategy de-risking (Kaminski & Lo, A),
  but retiring it would re-open a settled ruling without our own evidence.
  **Pre-registered (E):** melt on vs off under the book ladder, measuring
  growth and dead-strategy capture, before anyone retires it.
* **R-F02-3 — the SESOI carries R-ECON-1 as ratified, 25 bps floor included**,
  with the 4x-only figure beside it as a sensitivity. The formula put to
  Hussain included it; the floor's own ruling stays owed (addendum 665).
* **R-F02-4 — the label is two fields and §18's merge.** `pre_registered`
  and `power_at_sesoi`, CONFIRMATORY only with both. It applies to existing
  strategies too: a demotion in the open is not HARKing; a forward block
  judged by a gate fixed before it began is pre-registered.
* **R-F02-5 — the two sizing routes combine by MIN** (evidence-shrunk Kelly
  capped at c(L), and the framework's deployed size × the book multiplier):
  the conservative direction, "which can only reduce size".
* **R-F02-6 — the deployed size is the RISK-ONLY framework size**, the
  ratified SESOI's own non-circular rule, so a strategy's results never choose
  the cost it is judged against. Its economic size rides beside it.
* **Before the first framework version the pre-framework basis is in force**
  (rate dial at the pilot) — bitemporal, as the cost registry resolves a
  superseded schedule; a version in force that leaves a venue blank HALTS.

## 6. Contradictions and leads — recorded, not resolved here

* **§18 vs the ruling (R4 clause (a)).** §18: an exploratory result
  *"cannot promote an edge through section 19"*; the ruling: the SESOI label
  is *"never a pass mark"*. Wired together they would close promotion for the
  whole book (every label EXPLORATORY). Nothing reads the label. §51's route.
* **c(L) bounds the fall from the START, the framework's stop is from the
  HIGH.** At SR 1, P(peak-to-trough ≥ 30%) is 33% over five years with no
  ladder (research sim) — the ladder, not the Kelly cap, is what bounds the
  high-water-mark loss, and F3 measures it doing so.
* **Three leads addendum 665 owed the fault door**, logged by this fold:
  containment compares a per-fill shortfall with a round-trip dial (~2x
  slack; T-R7's cost channel has the same per-side vs round-trip pairing);
  "SESOI" names two quantities (`forward_edge_check.sesoi_per_bar` is T-R14's
  break-even); `cost_floor_gbp` still feeds T2's budget block.
* **What decision 3's rule misses (research leg C):** the restated fee
  cancels inside containment, so T2 never tests the fee itself; nothing
  checks the deployed size against top-of-book depth; opportunity cost of
  unfilled orders is not in "all-in".

**Agreement:** the three legs agree that drawdown control belongs at the
BOOK (Grossman–Zhou, A; Goldberg–Mahmoud, A; F3's rungs-vs-melt result, D),
that z = 2.165 is the right daily figure and is optimistic under fat tails
(Broadie–Glasserman–Kou and Rej et al., A; F3's t(3) world, D), and that the
SESOI's inputs must exclude the strategy's own results (Lakens, A; the
reproduced 128 rows, D). They DISAGREE in one place, recorded rather than
resolved: the literature argues against per-strategy de-risking, and our own
evidence has never measured the per-strategy melt, so it is kept (R-F02-2)
and the experiment is pre-registered.
