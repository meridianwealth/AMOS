# R-CL1183 — the book-level ES budget the T2 budget record claims, and the floor above the bound (F101 / CL-1183)

*Session A4, worktree wt-A4, 2026-12-10. Cluster F101-SIZER-OMITS-DEPLOYED-FLAT; the row was logged by A3 as
R04 (audit breadth, W05.06), judged UPHELD, "RISKS CAPITAL WHEN LIVE" (`audit/handbacks/judge/R10 judge scope 4
of 6.txt` line 39), and handed by amos-assistant: "judged BUILD, plus ruling 8 on floor-over-bound". The second
question is the depth report's item 20 (`audit/handbacks/depth/_REPORT_COMPILED.md` line 247): "In CL-1183's
fix, when the cost floor sits above the framework bound, should the record show 'not fundable at framework
size' or the floor?" Both are self-resolved here PROVISIONALLY (R-CL1183-1), under the standing instruction
that a ruling never parks a build; only a live act waits. Base: 0b5f87d4.*

**Four-step: step 1 of 4**

**Four-step: step 2 of 4**

## 1. Step 1 — each option, broken alone on our stores

### Measured (derived from data, 2026-12-10; `research/measure_cl1183_options.py` over the live tree, output committed as `research/R-CL1183-measure-2026-12-10.txt`)

- **The claim.** `adaptive_apex/testing/budget_estimator.py` `estimate_budget`, the SIZED basis: *"the
  book-level ES budget still clamps at allocation (dynamic_envelope layer 1)"*. Nothing in production computes
  that budget: `dynamic_envelope.es_budget_fraction` and `compute_envelope` have no caller outside tests and
  `mc_`/`sim_` scripts (grep over `adaptive_apex/` and `scripts/` at 0b5f87d4, as the row measured).
  `capital_framework.book_tier(..., es_used_fraction=0.0)` is called once in production
  (`scripts/t2_live_run.py`, the framework's venue loop) without `es_used_fraction`, so the ES arm of
  `risk_switches.evaluate_risk_tier` (*"ES budget used ...: budget halved until inside"*) always reads 0.0.
- **The live records.** `data/tester/t2_status.json` as of 2026-12-10: 46 budget records (43 viable, 3 not
  viable). **2 carry a recommended range, and both make the claim.**
- **The floor above the bound, live.** Both sized rows recommend the COST FLOOR, a degenerate range:
  - S-BG-0238: evidence point GBP 4, framework bound GBP 76, floor GBP 714, recommended [714, 714] = 178.5x the
    point and 9.4x the bound.
  - S-BG-14325: point GBP 193 (the bound binds), floor GBP 363, recommended [363, 363] = 1.9x the point.
  The code that does it: `lo = max(floor, 0.5 * point)`, `hi = min(ceiling, max(1.5 * point, floor))`. When
  the floor exceeds 1.5x the point, the range collapses onto the floor. **2 of 2 live ranges are this case.**
- **The venue books (input to E-B).** `venue_book.read_book` observes equity at each FILL only. ibkr:
  UNMEASURED, 0 fills. kraken: MEASURED, 3 fills since the grant of 2026-10-09, so at most 4 equity points.
  `es_budget_fraction` returns 0.0 below `MIN_FORWARD_OBS` = 30.
- **The paper book (input to E-C).** The equal-weight mean of the 46 budgeted strategies' paper bar returns,
  each the sizer's own path (`paper_rate.restated_bar_path` at the judge day, the restart window applied):
  90 book days (2026-09-02 to 2026-12-10), 87 non-zero, mean +0.000505 a day. `es_budget_fraction` = 0.0:
  `monte_carlo.path_risk` refuses *"90 periods is too few for a drawdown distribution"* (its floor is 100,
  `research/monte_carlo.py` line 186), and the function's own docstring makes that refusal a zero.
- **Aside, not this row's:** the windowed T1 path of S-BG-7900 steps 0.96 -> 961.6 on 2026-10-10 with no
  `series_rebase` row (`research/cl1183_find_step.py`); its budget record is empty, so no sizer reads it today.
  Reported to amos-assistant for routing.

### The options for the ES claim (CL-1183's first half)

| Option | What it does | Broken on the stores |
|---|---|---|
| **E-A** make the record true: the basis says no book-level ES clamp runs, and why | no number moves; the 2 ranges stay as they are | it keeps a size input with NO book-level tail bound, the judge's "risks capital when live"; the record becomes honest but the gap the row names (no tail bound past the pilot) stays open. It is the narrow fix that turns the check green (R3) |
| **E-B** wire `es_budget_fraction` on the VENUE book's equity: cap each point at budget x capital, and feed `book_tier` `es_used_fraction` | the clamp the record claims, on the book that actually trades | today both venues read 0.0 (ibkr unmeasured; kraken 4 points against 30), so both ranges go to UNMEASURED, "pilot only". The venue book observes equity at fills, not daily, so 30 points means 29 fills: on kraken's 3 fills in 62 days that is about 600 days away. It would hold every range at pilot for that long |
| **E-C** wire `es_budget_fraction` on the PAPER book (the 46 sizer paths, equal weight): cap and feed as E-B | a tail bound measured on the evidence the sizer already reads | today 0.0 (90 days against the resampler's 100), so both ranges go to UNMEASURED; it starts measuring about 10 book days from now. An equal-weight paper book is not the book that would trade (weights, venues, the pilot's real fills): a proxy, and the bound it sets is the proxy's tail |

### The options for the floor above the bound (the depth report's item 20)

| Option | What it does | Broken on the stores |
|---|---|---|
| **F-A** today: recommend the floor | [714, 714] and [363, 363] | the record recommends 178.5x the evidence's point and 9.4x the framework's own deployed size for S-BG-0238. A reader taking the range as the size input (the judge's scenario once CL-1165 opens the ramp) deploys above the framework bound |
| **F-B** NOT FUNDABLE AT FRAMEWORK SIZE: no range when the floor exceeds the bounded point's upper end | both live ranges become None with a named state | the record no longer says what money WOULD clear the floor; it must carry the floor beside the verdict, or the operator loses the one number that says how far apart cost and evidence are |
| **F-C** keep the floor as the range but flag it ABOVE BOUND | the range stays; a flag is added | a range that a reader can act on still sits above the bound; the flag is prose beside a number, the shape CL-1183 itself is about (a record that says one thing and sizes another) |

### Breaks that hold for every option

- **Record-only today.** No order asks above the GBP 25 pilot (CL-1165, cited by the row). None of these
  options changes an order today; each changes what the record would hand the ramp.
- **The combination matters.** Under E-B or E-C both live ranges become UNMEASURED before the floor is
  reached, so F-A/F-B/F-C differ live only once the ES layer funds something. Under E-A, the floor options
  decide the live record now.
- **A settled ruling it touches.** Addendum 153 (layer 1, twice repaired) rules the ES budget's form and its
  hard zeros; none of these options changes that function. ~~Addendum 665 (capital framework) rules~~ R-F02-5 (addendum 685) rules that the
  framework's deployed size bounds the point (R-F02-5, "combined by MIN, the conservative direction"); F-A
  breaks that direction at the range; F-B and F-C are the two ways to keep it.

## 2. Step 2 — every source, graded, with the depth it was read at

Searched and read 2026-12-10 by a research leg of this session (WebSearch and WebFetch). **Full text was
reachable for HTML pages only:** every fetched PDF came back as unreadable bytes. The depth is stated per
source, and nothing below is quoted beyond what was read. Where a source was read only at abstract depth, it
shapes and does not decide.

### Q1 — a flat-fee floor above the sized point: trade at the floor, or do not trade?

| Grade | Source | Depth | What it says (quoted where read) | Scope |
|---|---|---|---|---|
| A | Morton & Pliska (1995), *Optimal portfolio management with fixed transaction costs*, Mathematical Finance 5(4) 337-356, https://ideas.repec.org/a/bla/mathfi/v5y1995i4p337-356.html | abstract | the cost is "a fixed [f]raction of his portfolio value each time he trades"; "the optimal policy entails very infrequent trading" | a cost proportional to WEALTH, not a flat per-order fee; log utility under GBM |
| A | Altarovici, Muhle-Karbe & Soner, *Asymptotics for fixed transaction costs*, Finance and Stochastics, https://arxiv.org/abs/1306.2802 | abstract | a truly flat fee, "levied on each trade regardless of its size"; ~~trading is rarer as the fee grows~~ (not in the abstract: correction 2.1) | small fees only (an asymptotic expansion) |
| A | Korn (1998), *Portfolio optimisation with strictly positive transaction costs and impulse control*, Finance and Stochastics 2(2) 85-114, https://econpapers.repec.org/RePEc:spr:finsto:v:2:y:1998:i:2:p:85-114 | abstract, via a search summary | fixed plus proportional costs: ~~make it optimal to trade only finitely often~~ the impulse-control setting, in which trading happens finitely often by construction (correction 2.1) | small-cost asymptotics; exponential utility |
| A (venue; NOT verified) | Liu (2004), Journal of Finance 59(1) 289-338 (the brief's Management Science citation was wrong), https://www.econbiz.de/Record/optimal-consumption-and-investment-with-transaction-costs-and-multiple-risky-assets-liu-hong/10005302642 | secondary only | the dollar holding stays inside two constant bands, with jumps to targets at the thresholds | CARA utility, so the bands are in dollars |
| E | Miao & Zhang, *Optimal investment and consumption strategies with general cost structure under CRRA utility*, https://arxiv.org/html/2304.07672 (preprint, not refereed; sells nothing) | primary, partial (the first 100k of 228k characters) | "the no-trade region becomes wider" as the fixed cost over wealth (k1/w) rises; at a ratio of order one "the trade is unlikely to be beneficial to the investor" | small normalised cost; the large-fee regime is outside its method |
| — | **the other way** (trade at the minimum lot, or below the fee-efficient size, because growth stays positive below 2x Kelly) | searched, not found | no source read supports it; Thorp's Kelly chapter was not reachable | — |

### Q2 — a book-level tail budget (ES or drawdown) on a short history

| Grade | Source | Depth | What it says | Scope |
|---|---|---|---|---|
| A (regulation, not evidence) | Basel Committee, MAR33, FRTB internal models (in force 2023), https://www.bis.org/basel_framework/chapter/MAR/33.htm?inforce=20230101&published=20200327 | primary HTML | **the other way: do not wait for the book's own history.** "a bank must use a 97.5th percentile, one-tailed confidence level"; "The ES measure must be calibrated to a period of stress", spanning "back to and include 2007"; a reduced factor set must "explain a minimum of 75%" of the full one; the scaling ratio "is floored at 1" | a bank trading book with long risk-factor histories: calibrated on factor (proxy) history, not the book's own P&L |
| A | Grossman & Zhou (1993), *Optimal investment strategies for controlling drawdowns*, Mathematical Finance 3(3) 241-276, https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html | abstract | the investor "wants to lose no more than a fixed percentage of the maximum value his wealth has achieved"; the risky holding is "in proportion to the" surplus over that floor | the constraint is on the REALISED running peak, so it needs no tail estimate; a discrete-time challenge exists (Klass & Nowicki 2005, not read) |
| B | Danielsson & Zhou (2016), *Why risk is so hard to measure*, DNB Working Paper 494, https://www.dnb.nl/en/publications/research-publications/working-paper-2016/494-why-risk-is-so-hard-to-measure (not refereed in this form; the authors sell nothing) | abstract | risk forecasts are "extremely uncertain at low sample sizes"; "value-at-risk is superior to expected shortfall" on estimation uncertainty | gives no minimum sample size in the abstract |
| A (NOT read) | Yamai & Yoshiba (2005), Journal of Banking & Finance; NOT USED for any decision (no text reached) | secondary only (the PDFs were 404 or unreadable) | ES "requires a larger sample size than VaR" for the same accuracy | — |

**Not reached:** Acerbi & Tasche (2002); any source on bootstrapped short-sample ES. **Unsourced:** a minimum
number of observations before ES or drawdown is usable. The estate's own floors (30 for the ES budget, 100 for
the resampler) are its own rulings (addendum 153; `research/monte_carlo.py`), not read here as literature.

### What step 2 changes in step 1

- **F-A loses its only basis.** Nothing read supports trading at a floor above the sized point. Everything
  read points the other way, with its scope stated: the no-trade region widens as the fee grows relative to
  the position, and at a fee of order the position "the trade is unlikely to be beneficial". The large-fee
  regime itself is outside every method read, so this is a direction, not a proof. That weighs for **F-B**
  (no range), carrying the floor and the point as numbers so the distance stays visible.
- **E-B's wait is not what the literature does.** MAR33 calibrates ES on a longer proxy history rather than
  wait for the book's own P&L. That supports a PROXY book (**E-C**), with the scope difference named: a
  bank's factor history is decades long, while our paper book is 90 days. It does not support
  E-C's proxy as a bound on the real book without a stated fit, which MAR33 itself requires ("explain a minimum
  of 75%").
- **Grossman-Zhou is already wired, and it needs no estimate.** The drawdown melt (`drawdown_multiplier`, and
  `book_tier`'s melt on the realised venue drawdown) runs today. CL-1183's gap is only the ES leg, the
  estimate-dependent one, and Danielsson & Zhou say that leg is the least reliable on a short sample. Under
  the hard zeros addendum 153 ruled, a missing tail estimate must read as UNMEASURED, never as no bound.

**Four-step: step 3 of 4**

## 3. Step 3 — the options refined, and the recommendation

### Where each option stands after steps 1 and 2

- **E-A** is honest and closes nothing. The record stops lying, but the ramp still has no book-level tail
  bound, and that bound is the judge's "risks capital when live". Kept only as a component: whatever is built,
  the basis must never claim a clamp that did not run.
- **E-B** is the real book, but it observes equity at fills only, so it reaches 30 points after about 600
  days at kraken's pace. MAR33 does not wait for the book's own history. Dropped as the SOURCE; kept as the
  book that `book_tier` already reads for the drawdown melt.
- **E-C** is a proxy the sizer already reads, measured today at 90 of the resampler's 100 days. Step 2 adds
  the condition MAR33 puts on a proxy: a stated fit. We have none, so the gap is stated in the record, not
  hidden.
- **F-A** has no source and breaks ~~addendum 665's~~ R-F02-5's (addendum 685) MIN direction at the range: 2 of 2 live ranges sit above the
  point. **F-C** leaves an actionable number above the bound. **F-B** fits the step-2 direction and the
  ruled MIN.

### Refinements (each repairs a break step 1 found)

1. **F-B carries its numbers.** "NOT FUNDABLE AT FRAMEWORK SIZE" is a state with the floor, the bounded point
   and their ratio beside it, so the distance between cost and evidence stays readable (F-B's own break).
2. **E-C's zero reads UNMEASURED, never "no bound".** When `es_budget_fraction` returns 0.0 because the book is
   below a floor or a machine refuses, the record says the ES budget is UNMEASURED and gives the book's day
   count against the floor. Pilot only. When the book's mean is non-positive (a measured 0.0), the record
   says that instead. Both are addendum 153's hard zeros, read as written.
3. **The clamp caps the point, before the floor test.** point <= es_fraction x capital, then the framework
   bound (as today), then the F-B test against the floor. That order keeps every bound in the MIN direction.
4. **`book_tier` is fed from the same budget.** es_used_fraction = (sum of the recommended points) /
   (es_fraction x capital) per venue, so the ladder's ES arm (`risk_switches` line 116) stops reading a
   constant 0.0 (the R09 note on this row). This edits `t2_live_run.main`, held by A3 (F176): it is built
   when that claim releases, and is not waived.

### The recommendation: R-CL1183-1, PROVISIONAL (self-resolved; Hussain's confirm or overturn)

**F-B + E-C, with refinements 1 to 4.** The book-level ES budget is computed on the paper book: the
equal-weight mean of the budgeted strategies' paths, each the sizer's own restated path. It caps every point
and feeds the book ladder. Below its floors, it reads UNMEASURED and no range is recommended. A floor above
the bounded point reads NOT FUNDABLE AT FRAMEWORK SIZE, with the numbers. **Live effect on 2026-12-10:** both
live ranges ([714, 714] and [363, 363]) become UNMEASURED (the paper book has 90 of 100 days), and nothing
places an order (pilot GBP 25, CL-1165). **What moves in about 10 book days:** E-C starts producing a
fraction, and the clamp binds from then on.

### Settled rulings it touches (checklist item 6)

- Addendum 153 (layer 1's form and its hard zeros): reused unchanged; only its caller is new.
- ~~Addendum 665~~ Addendum 685 / R-F02-5 (bounds combined by MIN): F-B is the reading that keeps the direction at the range.
- Addendum 1008 (R-CL466-1, the shrink and its 30 floor): untouched.
- No settled ruling is re-opened. The depth report's item 20 is answered here, PROVISIONALLY.

### The pre-registration's form, fixed here before step 4 runs anything

The gate is `scripts/mc_cl1183_book_es.py`: synthetic worlds of strategy paths and venue floors, through the
REAL `estimate_budget` and the REAL `es_budget_fraction`. Its invariants:
- **I1:** no recommended range lies above the bounded point x 1.5 or above the framework bound.
- **I2:** where a range exists, point <= es_fraction x capital.
- **I3:** below the floors, no range exists, and the basis says UNMEASURED and never "clamps".
- **I4, the healthy twin:** a calm book with at least 100 days and a floor below the point yields a range
  (the clamp does not zero everything).

Plants:
- F-A, the floor recommended: I1 must fail.
- E-A, the claim with no clamp: I2 or I3 must fail.

Seeds: fixed 1183 and 20261210, plus one fresh seed. The materiality and the world counts are fixed in step 4.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration of the R-CL1183-1 gate (committed alone, before the gate script and before any build)

**The gate:** `scripts/mc_cl1183_book_es.py`, committed alone after this section. It runs through the REAL
`budget_estimator.estimate_budget` (with the build's new inputs, `book_es_fraction` and `book_es_basis`) and
the REAL `dynamic_envelope.es_budget_fraction`. It reads nothing in the estate.

### Worlds (every constant chosen a priori)

- 2,000 worlds per seed. In each world:
  - a paper book of N daily returns, N uniform on 50..300 (spanning the resampler's floor of 100). Each
    return is the mean of K strategies (K uniform 3..40), each Gaussian with mu uniform on [-0.0005, 0.002]
    and sigma uniform on [0.003, 0.03]. The live paper book's mean is 0.000505 (step 1), inside this span.
  - one candidate strategy with the same N steps (its own Gaussian draw).
  - capital GBP 10,000, ceiling GBP 10,000, Kelly cap 0.213: the live framework's values (t2_status,
    2026-12-10).
  - the floor log-uniform on GBP 10 to 5,000 and the framework bound log-uniform on GBP 20 to 2,000, spanning
    the live 363 to 714 floors and the 76 to 193 bounds.
- The book's ES fraction is `es_budget_fraction(book)`, passed to `estimate_budget` with its basis.

### Invariants (per world, per seed)

- **I1:** where a range is recommended, hi <= 1.5 x the bounded point, hi <= the framework bound, and
  lo >= the floor. Where floor > hi, no range is recommended and the basis says "NOT FUNDABLE AT FRAMEWORK
  SIZE".
- **I2:** where a range is recommended, point <= es_fraction x capital + 1e-6.
- **I3:** where es_fraction == 0.0, no range is recommended; the basis says "UNMEASURED" or "non-positive",
  and never "clamps at allocation".
- **I4, the healthy twin:** every world with N >= 100, es_fraction > 0 and floor <= 0.5 x the bounded point
  has a range. At least 50 such worlds per seed are needed, or the seed is VOID.

### Plants (same worlds, same seeds)

- `--plant floor` (F-A: the range collapses onto the floor, as HEAD does): I1 must fail.
- `--plant claim` (E-A: the fraction is ignored and the basis keeps the clamp sentence): I2 or I3 must fail.

### Seeds

Fixed 1183 and 20261210, and one fresh seed drawn at run time and recorded.

### Verdicts, fixed now

**PASS:**
- I1, I2 and I3 have zero violations on all three seeds;
- I4 holds on every seed with at least 50 qualifying worlds;
- both plants read RED on both fixed seeds.

**FAIL:** any violation. **VOID:** a seed with fewer than 50 I4 worlds (that seed is re-drawn once, and the
re-draw is recorded).

### Materiality

The invariants are exact properties of the rule: one violation is a defect, so there is no tolerance. I4's 50
is chosen a priori, so that the healthy twin cannot pass on a handful of worlds.

### 4.1 Dated correction to the pre-registration, after run 1 and before run 2 (2026-12-10)

**Run 1 (gate dfcd7270, build uncommitted in wt-A4) FAILED by the letter of section 4.** I2, I3 and I4 held on both
fixed seeds (I4: 381 and 366 qualifying worlds). I1 failed in 260 worlds of seed 1183 and 270 of seed 20261210.
Outputs are committed as `research/cl1183/r1_seed1183.json` and `r1_seed20261210.json`.

**Measured, derived from data** (`research/cl1183/i1_excess.py` over the same 2,000 worlds of seed 1183, output
`research/cl1183/i1_excess_seed1183.json`): 260 violations, and the largest excesses are:
- hi over 1.5 x the point: GBP 0.0100;
- hi over the framework bound: GBP 0.0050;
- the floor over lo: GBP 0.0049.

**Why it is the check, not the build.** The record rounds every figure it writes to pennies (`round(x, 2)` on
`recommended_gbp`, `floor_gbp` and `point_gbp`). The gate compared those rounded figures against UNROUNDED
bounds, and against 1.5 x a ROUNDED point, at a tolerance of 1e-6, which is a millionth of a penny. A
half-penny rounding of hi and of the point gives at most 0.005 + 1.5 x 0.005 = GBP 0.0125. Every measured
excess is inside that limit.

**The correction:** the I1 comparisons are made at the record's own resolution, a tolerance of GBP 0.0125 (the
rounding limit derived above). I2's tolerance is unchanged; it compares the point, rounded to pennies, against
es_fraction x capital, and its 1e-6 already held on both seeds. Nothing else changes: the worlds, the seeds, I2
to I4, the plants and the verdicts stand.

**The route** (amos-assistant, 2026-12-10, under R3: the check is never changed in the build that fails it):
this correction is committed ALONE, the corrected gate is committed ALONE after it, and run 2 is a new run of
that gate. The build was not touched between run 1 and run 2.

## 5. Step 4 — results of record, run 2, against the pre-registration of section 4 (c2e31677) as corrected in 4.1 (df1bd08e), gate 3e940e57

**Simulation leg:** scripts/mc_cl1183_book_es.py

Run 2 used 2,000 worlds a seed, the build uncommitted in wt-A4 (identical to run 1's), and outputs under
`research/cl1183/r2_*.json`:

| Run | Verdict | I1 | I2 | I3 | I4 (bad / qualifying) |
|---|---|---|---|---|---|
| seed 1183 | **PASS** | 0 | 0 | 0 | 0 / 381 |
| seed 20261210 | **PASS** | 0 | 0 | 0 | 0 / 366 |
| fresh seed 2639139285 | **PASS** | 0 | 0 | 0 | 0 / 351 |
| `--plant floor`, seed 1183 | RED (caught) | 600 | 0 | 0 | — |
| `--plant floor`, seed 20261210 | RED (caught) | 621 | 0 | 0 | — |
| `--plant claim`, seed 1183 | RED (caught) | 0 | 131 | 297 | — |
| `--plant claim`, seed 20261210 | RED (caught) | 0 | 129 | 308 | — |

**The verdict, by the pre-registered rule as corrected: PASS.** I1, I2 and I3 hold on all three seeds; I4
holds on 351 to 381 qualifying worlds a seed, against the 50 required; and both plants read RED on both fixed
seeds. On seed 1183, 600 of the 2,000 worlds read NOT FUNDABLE AT FRAMEWORK SIZE where HEAD would have
recommended the floor, and 462 worlds had a zero book budget. Run 1's FAIL stands on record: section 4.1 gives
its cause and the correction route.

**Scenarios the research covered that the build might miss.**
- A fee that is large relative to the POSITION is outside every method step 2 read; the gate draws floors up to
  250x the smallest bound, so the build's behaviour there is measured, not sourced.
- A proxy book that does not fit the real book (MAR33's 75%) is NOT tested. No real book exists to fit against,
  and the record says the budget stands on the paper book.

## 6. The drill's sections for the build (FIX_DRILL steps 2 to 15)

**Route** (R4). Step 1 of this note carries the claim with its file and quote: `budget_estimator.estimate_budget`,
*"the book-level ES budget still clamps at allocation (dynamic_envelope layer 1)"*. Step 4 (who consumes the
value) is `_budget_for`, writing to `t2_status.json`, and through it the ramp once CL-1165 opens. Step 5 (the
store) answered: 2 of 2 live ranges carry the claim, and both are degenerate at the floor.

**Differential.**
- G1, the clamp was never wired: predicts no caller, and 2 of 2 records claiming it. Measured: grep finds no
  production caller.
- G2, the clamp is wired elsewhere (the scheduler, an allocator) and only the words are stale: predicts a
  consumer of `EnvelopeOutput` in production. Measured: `compute_envelope` and `scheduler_envelope` have no
  production caller. G1 stands.
- G3, the floor case is a separate defect from the ES claim: predicts floor ranges even with a budget wired.
  The gate's `--plant floor` worlds show it is independent (600 worlds). Both are built.

**Gap** (R3). Missing: a book-level tail bound on the recommended size, and an honest record of its absence.
Also missing: a refusal to recommend a size the bounds do not reach. Today: the record claims a clamp it does
not have, recommends the cost floor at up to 178.5x the evidence point, and lets its top reach 1.5x the
framework's own bound. **What the mechanism does that the check does not require:** the ES budget caps the
point by the MIN rule, a zero budget reads UNMEASURED with the book's own basis, the range's top is held to
the framework bound, and NOT FUNDABLE carries its numbers. No check required those parts.

**Classification.** A decision-path figure moves (the recommended range). It is record-only today: no order
sits above the GBP 25 pilot (CL-1165). It is self-resolved PROVISIONALLY as R-CL1183-1 under the standing
instruction; the live act (CL-1165's ramp) waits on Hussain regardless.

**Pre-mortem.**
- (a) A caller passes `book_es_fraction` from the wrong book (the venue's 4 points, or a book carrying
  S-BG-7900's x1000 step, logged by amos-assistant). Mitigation: the basis names the book, and the wiring
  reads the budgeted set only.
- (b) The paper book crosses 100 days and the budget suddenly binds hard. Intended, and visible in the basis.
- (c) A reader treats NOT FUNDABLE as NOT VIABLE. They are different states: `viable` stays True, and the
  numbers are kept.

**Reconciliation.**
- The code (no caller) and the vault (CL-1183's row, the judge's UPHELD) agree.
- The research (MAR33: calibrate on a proxy, with a stated fit) and the ruled layer 1 (addendum 153: hard
  zeros) agree once the proxy's zero reads as UNMEASURED.
- One disagreement remains, and it is stated rather than resolved: the paper book is not the real book, and
  no fit exists to measure.

**Agreement:** the three legs agree.
- Measured on the live stores: 2 of 2 ranges claim the clamp and sit at the floor.
- The simulation: PASS on three seeds, with both plants caught.
- The graded sources: no source supports a range at a floor above the point; ES is calibrated on a proxy
  rather than waited for.
They disagree in one place, the proxy's fit to a real book, which is unmeasurable today and stated in the
record.

**Break-test before adopting** (drill step 14):
- Reused holdout: none, no fit.
- Hindsight labels: none.
- Small N per cell: the live book has 90 days, which is why it reads UNMEASURED.
- Uncounted trials: none; no strategy is selected.
- Cost differences: the floor is the registry's, unchanged.
- A settled ruling it re-opens: none (section 3).
- An existing module it duplicates: none; it reuses `es_budget_fraction`.

### 2.1 Dated correction to step 2, after the re-fetch record (2026-12-10)

`tools/refetch_check.py run` (record `research/R-CL1183-book-es-budget.refetch.json`) re-fetched step 2's
sources by a checker's own run:
- VERIFIED: Morton & Pliska (S01), Miao & Zhang (S05), Grossman & Zhou (S07).
- SUMMARY-ONLY: MAR33 (S06) and Danielsson & Zhou (S08); the phrases were confirmed, without verbatim text.
- UNFETCHABLE: Liu (S04), behind an access wall. It stays at the secondary depth already stated.
- PARTIAL, two of my readings corrected:
  - **Altarovici, Muhle-Karbe & Soner (S02):** the flat-fee quote stands; "trading is rarer as the fee grows"
    is NOT in the abstract. Strike it as a reading of that source.
  - **Korn (S03):** "trade only finitely often" is a property of the impulse-control setting, not a result
    that it is optimal. Strike "make it optimal to trade only finitely often" as a reading of that source.

**What this changes in step 3:** the direction that weighs for F-B ("the no-trade region widens as the fee
grows") now rests on Miao & Zhang (E, verified) and Morton & Pliska (A, verified: "very infrequent trading"
under a fixed cost), not on S02 or S03. **F-B stands on fewer sources, and its basis there stays a direction,
not a proof,** as step 2 already said. The recommendation does not change: F-A still has no source at all.

### 3.1 Dated correction to steps 1 and 3, after the verify record (2026-12-10)

`tools/verify_claims.py run` (record `research/R-CL1183-book-es-budget.verify.json`) read two of my citations
WRONG and one figure STALE:
- **R-F02-5, the bounds combined by MIN, is ruled in addendum 685, not addendum 665.** Addendum 665 is the
  capital framework's CL-65 decision, which `budget_estimator`'s own comment cites. Read "addendum 685
  (R-F02-5)" wherever steps 1 and 3 say "addendum 665's MIN direction" or "Addendum 665 / R-F02-5". The
  argument is unchanged: F-A breaks R-F02-5's MIN direction at the range.
- **S-BG-0238's floor reads GBP 711 in the live record now,** not the GBP 714 step 1 measured on 2026-12-10.
  The registry floor is recomputed every T2 cycle. Step 1's figures are dated readings of the store, and the
  finding (floor far above the GBP 4 point and the GBP 76 bound) is unchanged.
