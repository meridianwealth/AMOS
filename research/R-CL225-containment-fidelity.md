# R-CL225 — T2's cost containment: the lower side, and an error a flat fee hides (CL-225)

*Cluster `F68-FORWARD-COST-BASIS`, its one open row, taken 2026-10-14. The
three rows folded on 2026-10-13 (CL-208..210, addendum 691) are not re-opened;
this is the row their own LIMITS paragraph named.*

## 0. PRE-REGISTRATION — written before any simulation was run (2026-10-14)

This section is fixed before `scripts/mc_cl225_containment_fidelity.py` has
produced a single number. Anything below it that disagrees with it is marked
as a departure, with the reason.

**What stays as it is, by pre-commitment.** Condition (c)'s DECISION is not
changed: `contain_cost` keeps `|mean_fill| + hw_uniform <= (1 + COST_MARGIN) x
d_fill`, `COST_MARGIN` = R-F68-1's 0.5, on the ALL-IN per-fill sample at the
deployed size. Three reasons, each fixed now: the spec's words are a ceiling
("paper shortfall inside the F28 cost dial", `amos_testing_loop_v3.yaml`
T1_exit_up); CL-65 decision 3 RATIFIED that the forward stage judges all-in
cost at the deployed size (addendum 665), and a limit built on a component
would judge something else; and a gate that refused a strategy for being
CHEAPER than modelled would hold back the edges this row says are harmed. A
change to what (c) passes is a check change and is not taken in this act.

**What is added: a FIDELITY READING, recorded beside the verdict and deciding
nothing.** At two levels, both on the shipped anytime-valid width (each side
one-sided at alpha = 0.05, rho = 1/30, unchanged):

    level ALL-IN:     sample x = the per-fill all-in shortfall;       model d = round trip / 2
    level UNCERTAIN:  sample x - f, f = the CONTRACTUAL flat per fill at the deployed size
                      (the registry's own split, cost_dial._rate_and_size_terms);  model u = d - f

    lo = mean - hw,  hi = mean + hw      (SIGNED mean: a reading of calibration, not a ceiling)
    UNDERSTATED  lo > (1 + delta) x model          the model is proven too low
    OVERSTATED   hi < model / (1 + delta)          the model is proven too high
    CONSISTENT   model / (1 + delta) <= lo  and  hi <= (1 + delta) x model
    UNRESOLVED   otherwise;   UNMEASURED below the 30-fill floor or with no flat supplied

delta is `COST_MARGIN`, not a new parameter; the band is symmetric on the
RATIO scale (1/1.5 to 1.5), the bioequivalence form. Every reading carries the
SOURCE of its sample: on paper fills it compares the paper twin's declared
class rate with the registry (G10's open defect), model against model, and
says so; only a venue fill tests the registry against the venue.

**Worlds (chosen a priori, grade E — no real live dispersion exists).**
(i) The all-in grid of R-F68 leg M: per-fill noise normal, t(3) and
lognormal, relative sd 0.25, 0.5, 1.0 and 2.0 of d, true multiplier k on the
model. (ii) The component grid: flat share f/d in {0, 0.5, 0.75, 0.97} (0.97
is AMD at its deployed size today), noise in the uncertain part at absolute
sd 2 and 5 bps (decision 3's own) on d = 10 bps, and relative sd 0.25 and 1.0
of u; the uncertain multiplier k_u. (iii) The real T2 rows that carry a
deployed dial on 2026-10-14 (`data/tester/t2_status.json`), at sd 2 and 5 bps.
Fills arrive one at a time and the reading is re-asked after every fill, to
H = 480 fills (R-F68-1's horizon).

**Decision rule (fixed now):**
1. GATE NO-OP: on every world and every real row, the (c) verdict at every
   look is identical with and without the reading. Any difference refuses the
   build.
2. VALIDITY, ALL-IN: at k = 1, P(the reading EVER says OVERSTATED within H)
   <= 0.05 and P(EVER UNDERSTATED) <= 0.05, in every world.
3. VALIDITY, UNCERTAIN: at k_u = 1, the same two bounds, in every component
   world and every real row.
4. If 2 and 3 hold, the reading ships with delta = COST_MARGIN. If a world
   breaks validity, the remedy is to DECLARE THE DOMAIN (the reading refuses,
   named, where it cannot be valid) — never a changed alpha, a changed delta
   or a dropped world after seeing the result.

Reported beside the rule, deciding nothing: power to say OVERSTATED at
k = 0.5 (a registry twice the true cost) and at k = 0.67; power to say
UNDERSTATED on the uncertain level at k_u = 3 (the row's "3x spread error");
median fills to the first correct verdict.

**The plants, fixed now (each must go RED, each beside a GREEN twin on the
same path):** the reading removed (an overstated registry is never said);
the uncertain level computed on the all-in sample (the flat swallows a 3x
error); the fixed-n width in place of the anytime-valid one (validity fails
under re-asking); the reading allowed to decide (the gate no-op fails).

---

## 1. Station 1 — what the row said, and what is true (measured 2026-10-14, HEAD 4a86d82)

- **The acceptance region: confirmed as quoted.** `contain_cost` reads `limit = (1.0 + float(margin)) * d_fill` and calls `contain`, whose verdict is `c_u = (abs(m) + hw_u) <= cost_dial_bps`. Nothing tests a lower side.
- **"Nothing forward ever says so": HALF FALSE, by R4 step 4.** `adaptive_apex/execution/venue_fee_measure.py` already resolves the registry's FEES and QUOTED SPREADS against the venue in both directions ("EQUAL (within a stated tolerance), DRIFT (the registry is stale ...)", its docstring), and the nightly prints it. What no mechanism reads against the registry is the REALISED cost of a fill — the spread and slippage actually paid. That is the half this fold builds.
- **Not in the row: (c) only ever sees PAPER fills.** `scripts/t2_live_run.py` `_paper_fills_bps` reads the twin's telemetry rows; live shortfalls go only to the T-R8 exchange rate (`exchange_rate_wire.live_shortfalls`), and the live order path is closed behind R-CL-21 (`testing/t2_live_gate.py`). The twin charges `asset_access.SIDE_COST_BY_CLASS`, a class rate — open register row G10. So today (c) compares one model with another, and a reading on those fills must say so.
- **Not in the row: R-F68's own reason for refusing a component test misreads its evidence.** R-F68 §5 says testing the uncertain component alone "was refused by decision 3's own evidence (rate-only contains a correct AMD 0%)". In `scripts/mc_cl65_sesoi_v2.py` the "rate_today" dial is compared with an ALL-IN sample (`xs = fl + cr / 2 * (1 + err) + sd * t4(rng, 60)` against `dials["rate_today"] = cr`) — the flat is in the sample and not in the dial, so a correct AMD can never be contained. That refutes a mismatched comparison, not a component test that removes the flat from BOTH sides. R4 clause (a): two owners disagree, and the finding is the misreading, recorded here, not struck there.
- **The harm is real but small at the deployed size.** A 3x spread error on AMD is 1.14x all-in (R-F68 §5): what the P&L feels at that size is inside the margin. It matters at a LARGER size, where the flat shrinks and the spread dominates — the T-R6 ramp — and it matters to the registry, which carries a wrong figure into every later size.

## 2. Graded sources

| grade | source | what it says (quoted from source by this fold's research legs) | how it shaped the build |
|---|---|---|---|
| A | Schuirmann 1987, J Pharmacokinet Biopharm 15(6), p.661 | "operationally identical to the procedure of declaring equivalence only if the ordinary 1-2α (not 1-α) confidence interval ... is completely contained in the equivalence interval" | two one-sided bounds, each at alpha; CONSISTENT only when both sides are inside |
| A | FDA/CDER 2001, Statistical Approaches to Establishing Bioequivalence, p.2 fn.2 and p.4 | "should fall within a BE limit, usually 80-125% for the ratio"; the criterion on "the log-transformed measure ... usually, θA = ln(1.25)" (superseded by the 2026 final guidance, Federal Register 2026-10705, whose body was not read) | the band is symmetric on the RATIO scale: model / 1.5 .. model x 1.5 |
| A | FDA 2022, Multiple Endpoints in Clinical Trials (final), pp.11-12 | "The examination of the components is always necessary"; "Results for each component event should therefore be individually examined ... These analyses will not alter a conclusion about the statistical significance of the composite primary endpoint" | the decision stays on the all-in total; the uncertain component is READ, never decides |
| A | Ferreira-González et al. 2007, BMJ 334:786 — **AGAINST deciding on the composite** | "Higher event rates and larger treatment effects associated with less important components may result in misleading impressions of the impact of treatment" | the reason the component level exists at all; and the reason its non-deciding status is stated, not implied |
| A | Keim & Madhavan 1998, FAJ 54(4), p.50 | "Whereas explicit costs are associated with visible accounting charges, no such reporting of implicit costs occurs" | the contractual flat is removed as a FACT of the schedule; the uncertain part is what is read |
| A | Howard, Ramdas, McAuliffe & Sekhon 2021, Ann. Statist. 49(2), §2 p.4 (arXiv v. of 2022) | "we can always combine upper and lower confidence sequences using a union bound to obtain a two-sided confidence sequence"; valid "for all stopping times" | the shipped one-sided width on each side; re-askable every cycle |
| A | Cochran's rule, n > 25 G1², as quoted by Kott & Levine 2024, Survey Methodology 50(2), p.543 (Cochran 1977 §2.15 and Sugden, Smith & Jones 2000 CITED AND NOT QUOTED) | "the sample size n should exceed 25G1², where G1 is the skewness coefficient of the distribution from which the sample is drawn" | the reading's DOMAIN, with G1 read from the sample (measured, §3) |
| A | Kohavi, Deng, Longbotham & Xu 2014, KDD, rule 7 p.8 — **AGAINST Cochran's constant** | "355 × s² ... both two tail probabilities (nominally 0.025) are no greater than 0.03 and no less than 0.02" | measured as a sensitivity arm: no validity gained under this boundary, power lost (§3) |
| A | Hesterberg 2015, Am. Stat. 69(4) (arXiv 1411.5279 §4.5 p.41) — **AGAINST** | "requires n≥ 5000 for a 95% interval ... for an exponential population" | why a domain is needed at all; its figure is for a fixed-n t-interval, not this boundary |
| B | Frazzini, Israel & Moskowitz 2012 NBER draft (two AQR authors; AQR sells asset management; not peer-reviewed) | "actual trading costs are less than a tenth as large as ... previous studies suggest" | an OVERSTATED cost model is a documented, material failure — gap 1 is not a safe failure |

CITED AND NOT QUOTED, shaping nothing: Perold 1988 (paywalled), Sugden, Smith & Jones 2000 (abstract only), Cochran 1977, Boos & Hughes-Oliver 2000, Joanes & Gill 1998. **Correction made during the build:** the first draft of the domain cited Sugden et al. for "n > 28 + 25 G1²"; that form could not be read from any source and was REMOVED before any record was kept — the shipped rule is Cochran's verified 25 G1², with the 30-fill floor.

## 3. Simulation — `scripts/mc_cl225_containment_fidelity.py` (GREEN, 4 of 4 plants RED, seeds 2251014, 2251015 and the run day; two runs, one digest)

- **G, the decision does not move:** 9,900 of 9,900 (c) verdicts per seed identical with and without the reading, and identical to HEAD's formula; the plant that lets the reading veto moves 1,020-1,069.
- **V, all-in validity:** a correct model is EVER falsely read in at most 0.15% of paths over 480 re-asked fills (bound 5%). Power: a registry at 2x the true cost (k = 0.5) is read OVERSTATED in 81-100% of normal and t(3) worlds up to relative sd 1.0; lognormal 45-100% at sd <= 1.0 and 8-10% at sd 2.0. k = 2 and 3 are read UNDERSTATED 98-100% (normal, t(3), sd <= 1).
- **U, uncertain validity:** worst false reading 0.9% over flat shares 0 to 0.97. **Without the skew domain it is 34.6-36.4%** (the plant), on AMD's flat share with a lognormal residual — the pre-registered remedy, a declared domain, closed it.
- **R, the real rows:** worst false 1.15%. A 3x spread error on AMD's real row is contained by (c) 100% of the time and READ UNDERSTATED 96-98% at sd 2 bps, 24-30% at sd 5 bps within 480 fills; on CHFSGD and CHFZAR (contained by (c) 100%) it is read 95-98%; CHRW 98% (contained up to 95%).
- **S, said:** an overstated registry is read OVERSTATED 100% on the shipped record and 0% on the record without the reading; AMD's 3x error is read 95.5-98.5% at the uncertain level and 0% when the level is computed on the all-in sample.
- **Sensitivity, Kohavi's 355 g1²:** worst false 1.65% — no validity gained over Cochran's 25 (0.9%) — and power lost (AMD-share t(3) at sd 2: 0.97 -> 0.86; lognormal 0.34 -> 0.0).

**Live re-score (measured, R3 gates the stage):** the real T2 station re-run into the scratchpad on today's stores (as-of 2026-10-14) with the live status left byte-identical: **0 of 15 states moved, 0 of 15 (c) verdicts moved**; all 7 rows priced at the deployed size carry the reading, every one UNMEASURED (n below 30). **What the reading WILL say when paper fills reach 30**, derived from data on today's paper means: UNDERSTATED at both levels on AMD (x2), CHRW, CHFSGD and CHFZAR — the twin charges 5.51 to 29.45 bps a side against registry spread components of 0.30 to 0.92 — and OVERSTATED on ATEYY (5.51 against 28.37). That is G10's class rate, and (c) itself will refuse those four on the same arithmetic.

## 4. The reading taken, and departures from §0

- **Shipped as pre-registered:** the gate unchanged; the two-level, ratio-symmetric reading recorded beside it with its source; delta = `COST_MARGIN`.
- **DEPARTURE 1 — the domain (the pre-registered remedy class).** Leg U refuted validity on AMD's flat share with a skewed residual; §0 rule 4 named the remedy class (declare the domain). The rule, Cochran's n > 25 G1² on the sample skewness, was chosen from the literature, not fitted; its constant was not tuned to the leg.
- **DEPARTURE 2 — the fixed-width plant did not go RED.** §0 pre-registered "the fixed-n width in place of the anytime-valid one (validity fails under re-asking)". At the +/-50% ratio band in leg V it falsely read at most 1.15% — the band absorbs the fixed width's under-coverage. Its claim is TRUE where the band is narrow against the noise (leg U: 23.2%), so it is recorded beside the record, never counted; the domain plant is the discriminating one. Measured rather than argued, per the gate's own invariant.

## 5. Known gaps, stated

- **Paper is the only source today** (G10's class rate), so every reading until live fills exist compares two models — and says so on the record.
- **Nothing reads the record** — no nightly line, alert or venue-fill caller: logged as **CL-258** (K07).
- **At the band's edge on a skewed cost** the one-sided error exceeds nominal: a true cost at 0.67x (0.5% inside the edge) is read OVERSTATED in up to 9.9% of lognormal worlds. The domain bounds validity at a correct model, not at the edge.
- **Power is noise-limited on a flat-dominated name**: AMD's 3x spread error is read 24-30% within a year at sd 5 bps. The reading can only be as sharp as the fills.
- **The uncertain level keeps the contractual RATE commission** with the spread (the registry splits flat from rate, not contractual from estimated). Conservative — it can only dilute a spread error — and stated.
- **The two-sided |mean| of (c) is kept** (addendum 294's design), as pre-committed.

## 6. Defects of this build found by running it

- The record wrote numpy counts as strings ("0") through `default=str`; the gate now refuses any numpy scalar in its record.
- The fresh seed (the run day) equalled the first fixed seed, which was spelled as a date, and silently REPLACED it; fixed seeds are no longer dates, and a collision is refused.
- The suite that ran during the build caught the gate and the runner mid-edit (`TypeError: ... unexpected keyword argument 'own_flat_round_trip_bps'`) — three tests, all passing once both files landed.

**Agreement:** the legs agree that the decision belongs on the all-in total and the components are read beside it (A: FDA 2022 — "will not alter a conclusion" — against Ferreira-González's warning, which the component level answers), that a calibration reading is two one-sided bounds against a ratio band (A: Schuirmann 1987, FDA 2001; simulated: 9,900 of 9,900 verdicts unchanged, false readings at most 1.15% per side), and that an overstated model is a real failure (B: Frazzini, Israel & Moskowitz; measured: ATEYY's paper rate reads 0.19x its registry). They DISAGREE on the skew domain's constant — Kohavi and Hesterberg say a per-tail t-interval needs far more than Cochran's 25 G1² — and the simulation reconciles them for THIS boundary: the anytime-valid width is wider than a t-interval, Cochran's constant already holds validity at 0.9%, and Kohavi's buys none while costing power. Measured on this boundary, not a claim about t-intervals.

## 7. What re-opens it

The first venue fills reaching (c) (re-run leg R on their measured dispersion); G10's build (the paper source changes); CL-258's reader (what consumes the reading); or a false reading found in the field at a correct model.
