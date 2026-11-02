# R-CL473 — the swing horizon: one fast family admitted with its trend filter, the day's range refused

*Session adaptive-apex-oneclick-prod-c5, 2026-11-02. Cluster F04-SHAPE-MAP-COVERAGE,
row CL-473. Gate: `scripts/mc_cl473_swing_families.py`. Own-data measurement:
`scripts/measure_cl473_cutoff.py`. Records: `artifacts/cl473_swing_families_2026-11-02/`.*

## 0. The gap (R3), named before the build

**What was missing.** On daily bars, no cell the creation loop can spawn tests a
1-to-10-day holding horizon. No rule can carry a long-horizon trend filter beside a
short-horizon entry. And the published fast-default swing families are absent.

**What the system did in its absence.** It asked one horizon class per bar size, so an
absence of swing-horizon passes was not evidence that no such edge exists.

**What the mechanism does that no check requires.** It adds a trend-filter ELEMENT
(`_trend_ok`) that any later rule can carry. The grid also holds the filter's OFF arm,
so whether the filter helps is a measured, counted question, not an assumption baked
into the rule.

**Station 1 re-verified.** The pool has grown: 13,396 piloted cells with a trade count,
against 6,509 when the row was written. The row's shape holds:

| Trades a year | Daily cells | Passes |
|---|---|---|
| 26 to 52 | 92 | 0 |
| 52 or more | 4 | 0 |

At 26 a year or more, across all intervals, 1,330 cells produced 0 passes. So the
swing horizon was essentially never reached on daily bars.

## 1. The three sources, reconciled

- **The code** showed the gap and a defect.
  - Every rule receives `(date, close)`.
  - `GRIDS`' fastest daily settings hold 9 to 50 bars on average: measured, see §3.
  - `r_rsi`'s docstring says Wilder's RSI and its body computes Cutler's simple
    average. That is two owners disagreeing (R4 clause (a)); it is logged as CL-485.
- **The vault** rules the route. Addendum 533 R3 (ratified 2026-10-03): a further
  variant is "a dated admission naming what it tests". CL-254 (addendum 723): the theme
  cap of 8 stands on the family false pass staying under 0.05. Addendum 533 R2: a family
  is admitted when it raises the book's effective rank by at least 0.5.
- **The literature** (§2) supports post-2000 daily index reversal at grade A, and the
  specific rules only at grade B. It argues hard the other way on snooping, decay and
  cost.
- **Where they disagreed, and why.** The row lists seven candidate families. The
  literature treats five of them as ONE hypothesis. Our own data (§3) shows four of
  those five overlap heavily, and the ratified R2 measurement keeps only one.
  - The row's list was the practitioner catalogue.
  - The reconciled picture is one family plus its filter, with the rest refused for
    stated reasons.

## 2. Literature, graded

Graded by a research pass on 2026-11-02. The full table with URLs is in the session's
research file, summarised here.

- Each practitioner's book was **CITED AND NOT QUOTED**: it was not read directly.
- The rules are the forms that secondary sources report consistently.

| Grade | Source | What it says | What it implies |
|---|---|---|---|
| A | Baltussen, van Bekkum & Da 2019, *JFE* (QUOTED) | Daily index serial dependence was positive until the 1990s and has been negative since the 2000s, across 20 indexes in 15 countries, tied to indexing. "Might not be exploitable … after transaction costs". | The mechanism for a daily reversal entry on equity indices. It is a REGIME, and cost is the risk. |
| A | Lo & MacKinlay 1988, *RFS* (**the other way**) | Weekly index returns were positively autocorrelated in 1962–85. | The sign has flipped before. Pre-2000 history argues against the rule. |
| A | Nagel 2012, *RFS* | Short-term reversal is the return to liquidity provision and is largest when the VIX is high. | An SMA(200) filter excludes the best episodes. Hence the filter's OFF arm in the grid. |
| A | Zaremba et al. 2021, *IRFA* (**the other way, for crypto**) | The largest coins show daily MOMENTUM, not reversal. | Crypto is out of scope (R-CL473-3). |
| A | Hsu, Taylor & Wang 2016, *JIE* | FX technical edges are temporary and found in immature markets. | FX is out of scope. |
| A | Sullivan, Timmermann & White 1999, *JF* (QUOTED, **the other way**) | After a Reality Check, the best rule's out-of-sample p is about 0.12 (1987–96). | Every look must be counted. The cross-rule door counts the admitted family. |
| A | Bajgrowicz & Scaillet 2012, *JFE* (QUOTED, **the other way**) | Performance is "completely offset by … low transaction costs". | The registry cost decides. No cost assumption is made here. |
| A | McLean & Pontiff 2016, *JF* (QUOTED, **the other way**) | Returns are 58% lower after publication. | Expect at most about half of the published edge. |
| A | Avramov, Chordia & Goyal 2006, *JF* | Reversal profits are below likely costs. | The same warning. |
| A | Moskowitz, Ooi & Pedersen 2012, *JFE* | Time-series momentum over 1–12 months. | The trend STATE that SMA(200) approximates. |
| A | Parkinson 1980; Garman & Klass 1980; Alizadeh, Brandt & Diebold 2002 | The range estimates VARIANCE 5–7 times more efficiently. | Range carries volatility information. It is not evidence that range predicts direction. |
| A | NYSE closing-auction fact sheet (primary regulatory document, QUOTED) | MOC/LOC orders "can be entered … until 3:50 p.m." | A rule decided on the final close looks about 10 minutes ahead. §3 measures how much. |
| B | Connors & Alvarez 2008 (sell books, courses, a subscription) | RSI(2) below 10 above SMA(200), exit on a close above SMA(5). Cumulative RSI(2), Double 7s and %b are variants. | The admitted rule's published form. |
| B | DeMark 1994 (licenses indicators) | TD buy setup 9; no canonical exit. | Refused: the exit would be a free parameter. |
| B | Raschke & Connors 1995 (sell courses) | Turtle Soup: a BUY STOP at the prior 20-day low, filled intraday. | Refused: it cannot be expressed in a decide-at-close engine. |
| B | Kinlay 2016 (runs a trading business, QUOTED); Pagonidis 2013 (CITED AND NOT QUOTED) | IBS below 0.2 / above 0.8; "weakening … since around 2013", negative in 2015–16. | IBS has decay evidence, and it is the range rule tested in §3. |
| B | Alvarez 2013 (sells courses and signals) | "Mean reversion is in hibernation". | Decay, raised by the rule's co-author. |
| E | The combination "a trend filter plus a 1–10-day reversal entry" | No peer-reviewed test exists. | The grid's filter-ON versus filter-OFF arms ARE the pre-registered experiment. |

## 3. Our own data, measured (grade D)

All of it is read-only, and none of it reads a return: the family was chosen before any
performance was seen, so no holdout is touched.

- **Mechanics** (`cutoff_and_mechanics_2026-11-02.json`, `scripts/measure_cl473_cutoff.py`).
  On 12 cached daily series, the last ~3,000 bars:
  - The shipped candidate RSI(2) (entry below 10) holds **3.3 to 4.7 bars**, 4.6 to
    10.2 trades a year.
  - The existing reversal candidates hold 9.3 to 50.6 bars.
  - The prototype at entry below 5, one of the grid's own points, overlapped the three
    reversal anchors at a median phi of about 0.19 (`mech_measure.json`). That figure
    is the I6 world's input.
  - **The family reaches the horizon the gap names, and it is not a copy of a
    family already run.**
- **Overlap among the candidates** (scratch prototypes, the same series), by median phi:

  | Pair | Median phi |
  |---|---|
  | RSI(2) and cumulative RSI(2) | 0.59 |
  | cumulative RSI(2) and %b | 0.71 |
  | RSI(2) and %b | 0.54 |
  | RSI(2) and Double 7s | 0.37 |
  | TD9 and every other candidate | 0.05 to 0.12 |

  Cumulative RSI(2) and %b add little that RSI(2) lacks.
- **The closing-auction cutoff** (the evidence for R-CL473-2). On eight US names with a
  15-minute cache (2020–2026), an entry decided on the final close is compared with the
  same entry decided on the 15:45 print. Entry days that differ:

  | Rule | Flipped / entry days | Share |
  |---|---|---|
  | `rsi_reversion` | 11 / 311 | 0.035 |
  | `stoch_rsi` | 42 / 1,147 | 0.037 |
  | `stretch_reversion` | 30 / 267 | 0.112 |
  | Double 7s | 55 / 470 | 0.117 |
  | RSI(2) | 36 / 253 | 0.142 |
  | **IBS** | **344 / 971** | **0.354** |

  So RSI(2) is about as cutoff-sensitive as a family already admitted, while IBS is
  three times worse.
- **Addendum 533 R2's breadth conjunct** (`tools/breadth.py admit`, at the ruled 3,300
  bars, on the reference series each family's scope admits, SPY and AMD):
  - `rsi2_trend` **+0.520**, which clears the ruled 0.5.
  - `double_seven` **+0.182**, which does not.
  - The screen leg is UNMEASURED for both: no screen look is on record yet.
  - Records: `r2_breadth_*.json`.
  - Before this build the tool refused every scope-bound family on every reference
    series. The swing family's scope is now asked per series (see §5).

## 4. Simulation — the admission (I6, pre-registered)

`preregistration.md` (sha1 in `prereg_sha1.txt`) fixed the following before the decision
run:

- **The world:** C1's W2. The old reversal variants are equicorrelated at rho 0.45. The
  new variants correlate 0.25 with them, derived from the measured phi of 0.19 and
  rounded up, and 0.37 with each other, as measured. Six other rules at 0.2. Six re-asks,
  a judged share of 0.30, an edge shift of 2.5, 4,000 reps.
- **The door:** the 95% quantile of the null maximum over every admitted statistic, the
  shipped cross-rule door's count.
- **The rule D-473:** admit if the family false pass at the admitted count has a
  one-sided 95% upper bound at or below 0.05. That is CL-254's ruled bar, not a
  "no-rise" rule.

| k_new | FWER (seed 20261102 / 41) | Upper 95% | Old-edge power | New-edge power |
|---|---|---|---|---|
| 0 | 0.0245 / 0.0222 | 0.0285 / 0.0261 | 0.418 / 0.398 | — |
| 1 | 0.0323 / 0.0238 | 0.0368 / 0.0277 | 0.403 / 0.397 | 0.411 / 0.410 |
| 2 | 0.0255 / 0.0297 | 0.0296 / 0.0342 | 0.408 / 0.383 | 0.385 / 0.390 |

- **ADMIT on both seeds,** at both k_new = 2 (as pre-registered) and k_new = 1 (as
  admitted). R2 moved the admitted count to one after the run; the dated amendment
  `preregistration_amendment.md` records why. I6's numbers were not the cause.
- **Cost to the existing variants:** an old-variant edge's power falls by at most
  0.015 / 0.001 at k_new = 1. Reported only, because the ruled bar does not read it.
- **The uncounted twin** (the bar ignoring the new variants, k_new = 2) reads FWER
  0.0372 / 0.0357. That is more than 2 se above the counted door, as pre-registered.
  It is still under 0.05, so **the ruled bar cannot detect a door that forgets two
  variants**. The gate's plant is therefore the no-door bar, which reads 0.27 and RED.
  Found by running the gate, not by reading it.

## 5. Break-testing the design, and what changed because of it

1. **The range input failed its break test, and is refused (R-CL473-2).** About 35% of
   IBS entries are not knowable at the MOC cutoff. And CL-476 says the paper twin fills
   at the NEXT close, which removes a one-day edge entirely. Admitting IBS would build a
   rule whose test cannot be made honest under any fill the estate runs. The fix was
   dropped, as the method requires.
2. **Double 7s failed R2's breadth conjunct and is refused,** after it had been built,
   tested and gated GREEN. Its reference form stays in the measurement script so the
   record reproduces, and no built rule is left uncalled.
3. **Cumulative RSI(2) and %b are near-duplicates** (median phi 0.59 to 0.71). Their
   rules were never built.
4. **The look-ahead check is real.** I1 replays every decision bar of four 700-bar
   series against a future replaced by a crash-and-spike path; the `leak` plant moves
   1,071 positions.
5. **The published form is checked against an independent reference,** whose Wilder
   RSI is carried from the first bar, with no truncation. The `cutler` plant shows that
   a simple average trades differently on 357 to 568 bars per configuration. That is
   the same defect CL-485 finds in `r_rsi`.
6. **The pre-admission checklist:**
   - Reused holdout: none (no return read before admission).
   - Hindsight labels: none.
   - Small N per cell: the judge's sample door decides. RSI(2) makes 4.6–10.2 trades a
     year, so many cells will be refused by it. That is expected and is the honest
     outcome.
   - Uncounted trials: the door counts the admitted family, and the four-point grid is
     its SPA set.
   - Cost: the registry decides.
   - A settled ruling re-opened: none. R3's route, CL-254's bar and R2's measurement are
     each followed.
   - A module duplicated: none. `capability_inventory` and a search found no RSI(2),
     no Wilder RSI and no trend-filter element.
7. **A defect claim that turned out to be inside this diff.** `tools/breadth.py`
   refused every scope-bound family on every reference series. That was right for the
   feed-reading families and wrong for a closes-only family in scope on SPY and AMD.
   Fixed inside this build, for the swing family only.

## 6. Self-resolved rulings, PROVISIONAL

Each was made under Hussain's delegation of 2026-11-02 ("solve any rulings you may need
to solve on your own with proper research"). Each is IN FORCE, AWAITING PRESENTATION
(addendum 718), and goes to amos-assistant.

- **R-CL473-1 — which fast families to admit.** Admit Connors & Alvarez's RSI(2)
  (`rsi2_trend`) beyond the short-term-reversal pair, by a dated admission naming what
  it tests. Refuse the others:
  - Double 7s: R2 breadth +0.18.
  - Cumulative RSI(2) and %b: near-duplicates.
  - TD Setup 9: no published exit.
  - Turtle Soup: an intraday stop entry.
  - IBS: R-CL473-2.
- **R-CL473-2 — may rules read the day's range? NO, for a directional entry, for now.**
  The range channel adds a cutoff look-ahead three times larger than any admitted
  family's, and a one-day edge cannot survive the paper twin's next-close fill.
  - **What re-opens it:** CL-476 rules a fill convention whose decision bar ends before
    the order cutoff, AND a range source exists for the history.
  - The range as a VOLATILITY input is supported (grade A). It is not built, because no
    family asks for it, and building an unused input would be a change, not a fix.
- **R-CL473-3 — scope.** Daily bars and equities only (stocks and ETFs, any listing).
  Crypto and FX are excluded on grade-A evidence against.
- **R-CL473-4 — the mechanism table.** `rsi2_trend` is time_series, so mech-v5. Baskets
  stay refused.

## 7. Limits

- The practitioner books were not read. The rule is the form secondary sources agree on.
- RSI(2)'s trade rate is modest (4.6–10.2 a year), so the judge's sample-sufficiency
  door will refuse many single-instrument cells. **This admits the horizon; it does not
  promise passes.**
- R2's screen leg is UNMEASURED until the family has screen looks.
- A commodity ETF listed as an equity (GLD) is inside the scope, because the asset class
  is the vendor's, read and never guessed.
- The cutoff measurement uses 15-minute CLOSES. The true intraday high and low are not
  cached, so the IBS figure is a proxy, identical on both sides of the comparison.

**Agreement:**

- **Where the legs agree:**
  - The literature (grade A post-2000 index reversal, grade B practitioner form) and the
    measurements (a 3.3–4.7-bar hold, low overlap with existing families, an R2 breadth gain
    of +0.52) agree that RSI(2) with its filter is a distinct, swing-horizon bet worth
    one counted family on daily equity cells.
  - The simulation agrees that admitting it keeps the family false pass under the ruled
    0.05 on both seeds.
- **Where they disagree:**
  - On Double 7s, the literature's grade-B form and the gate's GREEN were overruled by
    R2's measurement.
  - On the range input, the literature's support for range as volatility information
    does not carry to a directional entry, which the cutoff measurement refuses.
