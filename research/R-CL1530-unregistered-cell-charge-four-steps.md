# R-CL1530 — how should the creation station charge a cell the cost registry cannot price? (F360 / CL-1530, carrier of CL-361's remaining work; session A13, 2026-12-23)

**Four-step: step 4 of 4**

The question. CL-361's build (addendum 1291, 2026-11-17) charges a registry-priced cell per order (`cell_cost.RegistryCharge`). For every other cell it uses `spec_ensemble.ProportionalCharge`, the cell's scalar round trip charged as a rate with no flat minimum. The build recorded this as **"Provisional (S10), for Hussain through amos-assistant ... Recommendation: keep it. A minimum on an unregistered instrument would be a new number in a decision path, and the interim is declared UNMEASURED (R4 clause (c))."** The pre-registered re-judge then landed in a dated note under 1291, whose LEFTOVERS line reads: *"the S10 reading for unregistered cells (charged as a rate) is provisional with Hussain, the re-judge recommends the interim re-derived per order"*. **Two recommendations stand on the record, one at the build and one after the re-judge, and neither has been ruled.** That contradiction is the first finding (R4 (a)).

## 1. Step 1 — each option broken ALONE on our stores

Measured on the live stores, 2026-12-23, read-only. Derived from data: `data/loop_state/bg_failures.jsonl`, the station's recorded `charge.kind` per judged row. The script is `research/data/R-CL1530/charge_kinds.py` and its output `research/data/R-CL1530/charge_kinds_2026-12-23.txt`.

- **How much rides on the reading.** Since the build, judged rows carry the charge they were judged under: 2026-11 proportional 196 and registry 14; 2026-12 proportional 135 and registry 11. **331 of 356 (93.0%) were charged as a rate.** That matches the build's 94.6% of judged rows (R-F12-station-open-rows §6 M-B). Rows before 2026-11-17 record no charge.
- **How much it moved verdicts when tested.** The pre-registered re-judge (dated note under addendum 1291; `scripts/mc_f12_station_rejudge.py`, records `artifacts/mc_f12_station_rejudge_2026-11-17*.json`) read "P against I: no verdict differs", where P is proportional and I is the interim re-derived per order. The interim's KRW minimum binds on only two names: 068270.KO (MinTRL 24,664 against 44,193) and 207940.KO (5,139 against 6,646). That was 32 target rows, all class_interim.

- **O1, keep the rate (`ProportionalCharge`, as built; the build's recommendation).**
  - BREAKS: on a flat-fee venue the rate undercharges small partial steps. That is exactly CL-361's defect, and it stays for 93% of judged rows. The judge therefore credits averaged stations with fills a real per-order minimum would tax, most where notional is small. The size of that on today's rows is not measured here (to be measured at step 4).
  - Not fixable within the option, but bounded: the re-judge found no verdict difference on its 32 rows.

- **O2, re-derive the declared interim per order (the re-judge's recommendation).**
  - The registry already declares an interim schedule for these venues (class_interim). The station would resolve it per order as it does a registered one, so the interim's own flat minimum is charged at the order's size. No new number is introduced: the interim's figures are already declared.
  - BREAKS:
    - **(a) the interim is declared UNMEASURED.** R4 clause (c): a declared gap explains the absence of a measurement, never the value of one. Charging its flat minimum per order puts an unmeasured figure into the judge's per-order arithmetic, where O1 uses it only as a scalar.
    - **(b) it changes verdicts on small cells in principle** (the two KO names above), so it moves a decision path.
  - (a) is the load-bearing break. (b) was measured as no flip on the re-judge's set.

- **O3, impose a flat minimum on unregistered cells from a chosen figure.**
  - BREAKS: a new number in a decision path, with no measurement behind it (FIX_DRILL step 6). **Dropped.**

- **O4, refuse to judge a cell the registry cannot price.**
  - BREAKS: it removes 93% of judged rows from the hunt, a universe-scale act decided by a cost-registry gap. **Dropped.**

Steps 2 to 4 (graded sources from full text, the refined recommendation, a pre-registration and a gate measuring how much the per-order interim moves on today's 331 rows) follow in their own commits.

## 2. Step 2 — sources, quoted from full text

Read in full in this session by a read-only research leg (2026-12-23; rule 1833). The PDFs were read as extracted text, so page numbers may be off by one. The R1/V1 refetch runs before this note is presented. Store checked first: `research/F10-literature-leg.md` (2026-10-12), whose quotes were not reused; every quote here was fetched again.

| Grade | Source | Verbatim, scope | Bears on |
|---|---|---|---|
| A | Barber and Odean, "Trading Is Hazardous to Your Wealth", J. Finance 55(2) 2000, https://faculty.haas.berkeley.edu/odean/papers%20current%20versions/individual_investor_performance_final.pdf | "The average round-trip trade in excess of $1,000 costs three percent in commissions and one percent in bid-ask spread." Including trades under USD 1,000, "results in a round-trip commission cost of five percent on average". US discount-broker households, 1991 to 1996 | The commission share rises as trade size falls. Against O1, which charges a small step the same rate as a large one |
| A | Altarovici, Muhle-Karbe and Soner, "Asymptotics for Fixed Transaction Costs", arXiv 1306.2802 (preprint read; journal version not verified) | "fixed costs can be neglected by large institutional entities, yet play a key role for small private investors" and "a fixed cost corresponds to a larger proportional cost if rebalancing trades are small". A CRRA model, not a measurement | Both ways. Against O1 at the estate's small notionals, for O1 at scale. The cost FORM changes the optimal trading, not only the level |
| A | Novy-Marx and Velikov, "A Taxonomy of Anomalies and their Trading Costs", RFS 29(1) 2016 (author's version), https://mysimon.rochester.edu/novy-marx/research/ToAatTC.pdf | "Each missing transaction cost observation is then replaced with the estimated cost of trading the nearest match stock", and the difference "averages less than one basis point per month." US equities; commissions not modelled in the passages read | A route none of O1 to O4 names: a missing cost is IMPUTED from a measured, characteristic-matched neighbour and validated, not charged as a flat rate or a chosen minimum |
| A | Chen and Velikov, "Zeroing in on the Expected Returns of Anomalies", FEDS WP 2020-039 (JFQA 2023), https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf | "the mean spread paid by anomaly strategies in 2014 is 67 bps", against "the average NYSE spread of 16 bps" | A search selects into the costly tail, so an average figure understates the cost of the cells that pass. Against reading an unmeasured rate as conservative |
| B | Frazzini, Israel and Moskowitz, "Trading Costs of Asset Pricing Anomalies", 2012 draft, https://conference.nber.org/conf_papers/f68262/f68262.pdf (Frazzini and Israel are AQR staff; AQR sells the factor funds whose viability this concludes). **ARGUES THE OTHER WAY** | "The models employed are typically too conservative and overestimate price impact costs." Scope, in their own words: "not those facing the average investor in the market, but rather those of an arbitrageur" | Against inflating an unmeasured figure: an over-charged judge kills real strategies. That is a case against O3, and against O2 where the interim minimum is overstated |

**Disagreement:** the sources split on SCALE (minimum costs dominate small accounts, but are negligible for institutions). Novy-Marx and Velikov call their spread measure "an upper-bound", while Chen and Velikov call the same kind of measure "a lower bound". No source tests an unmeasured flat minimum against an unmeasured proportional rate head to head, so the literature does not settle O1 against O2 (grade E: worth pre-registering, which is step 4's gate).

NOT USED (full text not readable this session; ask amos-assistant for a copy): Detzel, Novy-Marx and Velikov 2023, "Model Comparison with Transaction Costs", JF 78(3) (no open full text; the source nearest the misspecification question); NMV NBER WP 20721 (403; the author's version used instead); Frazzini, Israel and Moskowitz 2018 final (no open full text); IBKR's commission page (403; our F10 leg quotes it from 2026-10-12).

## 3. Step 3 — options refined, and the recommendation

**Recommendation: O1 now, the rate as built, ruled as a stated limit rather than left provisional. Alongside it, add a route none of the options named: impute an unregistered cell's per-order cost from its nearest MEASURED registered schedule (O5, Novy-Marx and Velikov's method), adopted only after step 4's gate shows its effect.**

Reasons:
- **O2 is not recommended now, although the re-judge proposed it.** It charges the interim's flat minimum per order, and the interim is declared UNMEASURED. R4 clause (c) says a declared gap places no bound on the error of the figure. Per-order charging multiplies that unmeasured minimum by the order count, so on high-turnover cells it is the dominant term, and Frazzini et al. (B, the source arguing the other way) warn that over-charged judges kill real strategies. The re-judge found no verdict difference on its 32 rows, so O2 buys nothing measured.
- **O1 is honest about what it is:** a rate, no invented number. Its known bias is UNDER-charging small partial steps on flat-fee venues (Barber and Odean, A; Altarovici et al., A). That bias is a stated limit, the same one CL-361 fixed for registered cells.
- **O3 and O4 stay dropped** (a new number, a universe-scale act).
- **O5 is where the literature points.** A missing cost is imputed from a measured, matched neighbour and the imputation is validated, rather than charging a flat rate or a chosen minimum. In the registry's terms, an unregistered cell borrows the per-order schedule of the nearest registered schedule of its venue and class, labelled imputed. No new number is introduced, only a mapping, which step 4 must show is close to the cells that ARE registered.

Refinements:
1. **The ruling asked of Hussain is narrow:** confirm the rate for unregistered cells as a stated limit (O1). The build stays as it is.
2. **O5 is engineering's to build only if step 4's gate shows the imputation tracks registered cells** (a leave-one-out on the registered schedules). Otherwise it is dropped and the limit stands.
3. **The record's two recommendations are reconciled here.** The re-judge's "interim re-derived per order" is superseded, for the reason above (R4 clause (c)), and that supersession is itself part of the ask.

## 4. Step 4 — pre-registration (committed before any gate code)

The gate is `scripts/mc_cl1530_imputed_charge.py`, committed ALONE after this section and before its results. It reads `execution/cost_registry.build_default_registry()` and changes nothing. It tests step 3's condition for O5: does a per-order cost imputed from a measured neighbour track the truth better than the rate does, on schedules where the truth is KNOWN?

- **The world:** every registered schedule current on 2026-12-23 (`effective_to` open or later) whose venue and `asset_class` have at least one OTHER current schedule. The truth for a schedule is its own `price(side, size)` total, in bps per side.
- **Leave-one-out:** each such schedule is held out. Its **O5 imputation** is the per-side bps of the nearest other current schedule of the same venue and asset class at the same size, where nearest means the smallest absolute difference in `spread_bps`. Ties take the lower `schedule_id`.
- **Its O1 rate** is the held-out schedule's own per-side bps at USD 5,000 (the creation notional), applied unchanged at the smaller size: a rate charged at a size it was not computed at.
- **Sizes:** USD 5,000 (the creation notional) and USD 1,000 (a 0.2 partial step of a 5-member station, CL-361's case), buy side.
- **K1 (the condition):** median absolute error, in bps, at USD 1,000. O5 PASSES when its median is below O1's.
- **K2 (reported):** the same at USD 5,000, where O1 is exact by construction, and the share of schedules O5 leaves within 5 bps.
- **K3 (coverage, reported):** how many current schedules have a same venue and class neighbour at all. O5 cannot impute where none exists.
- **P1 (plant):** a held-out schedule with a planted USD 2.00 flat minimum and its twin without: O1's error at USD 1,000 must be about 40 bps larger on the plant (2.00 / 1,000 is 20 bps a side, charged against a rate set at 5,000). That shows the metric sees the minimum.
- **T1 (twin):** a schedule with no flat component reads the same O1 error at both sizes, within 1 bp, apart from impact.
- **Seeds:** the replay is deterministic. A bootstrap over schedules reports K1's median difference with a 95% interval on fixed seeds 1530 and 15301 and one fresh `--seed`, and decides nothing.
- **Materiality:** if K1 fails (O5 no better than O1 at USD 1,000), O5 is dropped and the recommendation is O1 alone, a stated limit.

## 5. Results (gate 9c4790e5 with run-2 fix 1d5e9724, pre-registration 92cb7aca)

**Simulation leg:** scripts/mc_cl1530_imputed_charge.py

`py -3.14 scripts/mc_cl1530_imputed_charge.py --seed 23122031` gave **VERDICT GREEN** on run 2. Record: `artifacts/mc_cl1530_imputed_charge/run2_2026-12-23.json`. Derived from data: the 50 current schedules of `build_default_registry()`.

**Deviations, disclosed:**
- (1) The pre-registration said P1 shows "about 40 bps"; the arithmetic is 20 bps a side at USD 1,000 less 4 at USD 5,000, so 16 bps. The gate checks at least 15.
- (2) Run 1 errored on P1, because the gate planted a minimum on Kraken's bps-commission schedule, whose fee form takes none. Run 2 builds the same plant on a per-share schedule. K1's logic is unchanged.

**The scored legs:**
- P1: the planted USD 2.00 minimum gap is **16.0 bps**. T1: the twin gap is 0.0.
- K3: 49 of 50 schedules have a same-venue, same-class neighbour; `METAL_XAUUSD_IBKR_INTERIM_UNMEASURED` has none.
- K1 PASS: median error at USD 1,000 is **O1 2.80 bps, O5 0.385 bps**; bootstrap median difference 1.785 to 2.715 on every seed.
- K2: O5's median error at USD 5,000 is 0.27 bps, and 31 of 49 schedules come within 5 bps at USD 1,000.

**But the "truth" is mostly not measured, and that decides the reading.** Of the 49 scored schedules, **46 are interim and unmeasured by their own ids** (`..._INTERIM_UNMEASURED`). ~~Only three are measured (KRAKEN_BTC_USD_SPOT_TAKER, KRAKEN_XRP_USD_SPOT_TAKER, ISUS_IBKR_MEASURED), and none carries a flat minimum, so both errors are 0 there.~~ *(Corrected 2026-12-23, same session, on tools/verify_claims.py's WRONG verdict against the record:)* Only three are measured: `KRAKEN_BTC_USD_SPOT_TAKER` and `KRAKEN_XRP_USD_SPOT_TAKER` (no flat component; both errors 0) and `ISUS_IBKR_MEASURED`, which DOES carry a flat fee. There, **O1's error at USD 1,000 is 4.715 bps and O5's is 6.32 bps**: on the one measured schedule with a flat fee, the imputation does WORSE than the rate. My first reading took the median of the three (0) for each row. K1 therefore shows that **O5 reproduces the registry's own interim fee FORM, not that it tracks real costs.** R4 clause (c) applies exactly: a declared gap explains the absence of a measurement, never the value of one. Imputing a per-order minimum from an interim neighbour is O2's defect at one remove. The pre-registered condition holds on its terms and fails on its premise ("a MEASURED neighbour"), and the premise was the load-bearing part (step 3, refinement 2).

**The recommendation after the gate: O1 alone, ruled as a stated limit.** The rate stays for cells the registry cannot price, and its known bias (under-charging small partial steps on flat-fee venues) is named. **O5 is dropped for now**, to be revisited when measured schedules carry flat minimums (`execution/per_instrument_cost.py` measures costs without placing orders). The re-judge's O2 stays superseded for the same reason.

**Agreement:** the code charges a rate for 93% of judged rows (step 1). The record holds two unruled recommendations (the build's O1, the re-judge's O2). The research says minimum costs dominate small notionals (Barber and Odean; Altarovici et al.) and that missing costs should be imputed from MEASURED neighbours (Novy-Marx and Velikov). The three agree that the rate under-charges small steps. They DISAGREE on the remedy, and the gate settles it on our store: no measured neighbour with a flat minimum exists yet, so every remedy available today rests on unmeasured figures. O1, named as a limit, is the honest state until a measurement exists.

**READY state:** read by `tools/ask_readiness.py` on this note at its results commit.
