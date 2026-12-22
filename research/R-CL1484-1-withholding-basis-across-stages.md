# R-CL1484-1: on which dividend basis the stages compare one holding (F68 / CL-1484)

Session A2, worktree wt-A2, 2026-12-22. Cluster F68-FORWARD-COST-BASIS #2. Row CL-1484 was logged by A10 on 2026-12-21 as
the residual of CL-1111. It re-opens a STATED LIMIT of R-CL1111-1 (W15, built PROVISIONAL at 41fe3db2, four steps in
`research/R-F14-16-rulings-1111-1217.md`):

> *Stated limit. T1's signals read the net series. On an ex-date the leg's return differs from the gross one by about
> 0.15 x yield. Creation and T0 read gross.* (`adaptive_apex/testing/withholding.py` docstring)

So the route is four steps and a ruling, not a build.

**Four-step: step 4 of 4**

## 1. The question

* **The row's claim, with its file and quote.** `adaptive_apex/testing/withholding.py` is imported only by
  `scripts/t1_paper_run.py` and its gate. `scripts/t1_paper_run.py` says *"Only the series the step books moves: T0 and
  the F16 consumed record above keep the vendor's gross bytes."*
* **The consequence.** The stages compare returns on two dividend bases under one name.
* **What is asked.** Which basis each cross-stage comparison reads, and whether a figure compared across stages must be
  on one basis.

**The options:**

| id | what each stage reads |
|---|---|
| N0 | as built: T1 net, creation and T0 gross. The limit is stated, and each cross-stage reader declares the basis it reads |
| N1 | net everywhere: creation's backtest and T0 also credit `.US` dividends net. Re-judges the library on a new basis |
| N2 | T1 books net (the account's economics) and ALSO records its gross twin return. Every cross-stage comparison reads gross against gross |
| N3 | revert T1 to gross (`WITHHOLDING = False`). Re-opens CL-1111 |

## 2. Step 1: each option broken alone on the stores

Read on 2026-12-22, on the live tree, read-only.

### 2.1 The mismatch is LATENT today (a step-1 finding)

* The loops run release `r20261207-0ba5bb7`, built from commit 0ba5bb7e (`C:\dev\AdaptiveApex\releases\current`).
* W15 is commit 41fe3db2 (2026-12-14). `git merge-base --is-ancestor 41fe3db2 0ba5bb7e` is false, so **W15 is not in the
  running release.**
* No row of `data/tester/*.jsonl` carries a `withholding` reading (grep: 0).
* **Today every stage reads gross, and the two bases arrive together at the next adoption.** The row's harm is real, but
  not yet live.

### 2.2 Who compares a T1 figure with a creation or T0 figure

| reader | what it compares | basis today | basis under W15 as built |
|---|---|---|---|
| T0 parity (`testing/t0_parity.py`; `t2_live_run._parity_streak_unbroken`) | T0's live signals against the JUDGED backtest's | gross against gross | gross against gross. **T1 is not in it**, so parity is untouched |
| decay monitor (`scripts/run_decay_monitor.py`, `testing/forward_intake.profiles_from_passes`) | T1 telemetry against creation's F28 dials, among them `bad_luck_dial_drawdown` = *"the drawdown door's value: resampled p95 envelope"* (`research/creation_feedback.py`) | gross against gross | **net against gross**: T1's drawdown carries the tax drag, and the envelope does not |
| forward feedback (`research/forward_feedback.py`) and scorecard (`reporting/scorecard_writer.py`) | forward results set beside creation's expectations | gross against gross | net against gross |
| T1 trade count against the spec's expectation (T1_exit_up) | the count of T1 signals | gross signals | net signals: an ex-date bar near a threshold can flip |

### 2.3 The size of the mismatch, derived from data (R-CL1111-1 step 1, the same caches)

* The trailing 12-month gross yields of the measured names are 0.35% to 3.32%.
* The tax is 0.15 x yield, so **0.05% to 0.5% of return a year**, arriving in quarterly steps.
* Per leg so far, the median is 1.31 bp and the maximum 42.05 bp.
* The bias is one-sided. Net makes T1 read WORSE than creation, which leans toward a false decay or bad-luck alarm and
  never toward a false pass.

### 2.4 Each option, broken alone

* **N0.** It keeps the account's economics in T1 (CL-1111's point). Every cross-stage reader in 2.2 then compares net with
  gross. The direction is conservative, but it is a spurious signal under the name of decay, and the declared basis does
  not remove it: a reader can only discount it by hand.
* **N1.** One basis everywhere. But it re-judges the whole creation library on a basis the judged evidence was not
  pre-registered on, a settled-ruling hazard (drill step 14). T0 parity would also need a net backtest. The largest blast
  of the four.
* **N2.** One basis per comparison (gross against gross) and the economics kept (net in the book). The cost is a second
  return series per `.US` leg in T1's record, and every reader in 2.2 must name the twin it reads. Nothing is re-judged.
* **N3.** Removes the mismatch by removing CL-1111's fix: T1 overstates every `.US` hold by 0.15 x yield a year again.
  CL-1111 was logged for exactly that.

### 2.5 What step 1 settles, and what it leaves

* **Not a question:** T0 parity. It never reads T1.
* **Not urgent:** nothing is live until the next release adoption carries 41fe3db2.
* **Left for steps 2 to 4:**
  * Is the mismatch large against what each reader in 2.2 detects? The bad-luck envelope and the decay statistics have
    their own scales, to be read at the source.
  * Do the sources say a performance comparison across stages must share a tax basis? (GIPS treatment of withholding
    taxes; the attribution literature; read in full under addendum 1833.)


**Four-step: step 2 of 4**

## 3. Step 2: graded sources, at each break

Read on 2026-12-22 under addendum 1833's rule. Each text was downloaded raw and read in the passages quoted, and its
sha256 is given. The index providers' methodologies could not be fetched, so they are NOT USED and are asked of Hussain.

| grade | source | what it says, verbatim | which break it bears on |
|---|---|---|---|
| B (CFA Institute, which owns GIPS and sells GIPS verification-related education and the CFA designation) | GIPS 2020 for Firms, https://www.gipsstandards.org/wp-content/uploads/2021/03/2020_gips_standards_firms.pdf (146 pages, pdf sha256 9c45d87dfc8b653e, text extracted with pypdf) | 2.B.5: *"Returns should be calculated net of non-reclaimable withholding taxes on dividends, interest, and capital gains."* 4.C.25: *"The firm must disclose if composite returns are gross or net of withholding taxes, if material."* 4.C.26: *"The firm must disclose if benchmark returns are net of withholding taxes if this information is available."* | **For booking T1 net** (CL-1111, kept by N0 and N2): net is the standard's RECOMMENDATION, a "should" and not a "must". |
| B, AGAINST a must-match rule (same document) | GIPS 2020, 8.C.4, https://www.gipsstandards.org/wp-content/uploads/2021/03/2020_gips_standards_firms.pdf (pdf sha256 9c45d87dfc8b653e) | *"Benchmark returns must be of the same return type (time-weighted returns or money-weighted returns), in the same currency, and for the same periods for which the composite returns are presented."* Its sample reports also set composite and benchmark side by side, both *"gross of non-reclaimable withholding taxes"*, as one disclosed choice. | **Argues against N1 and N2 being REQUIRED.** The industry standard binds return type, currency and period when a return is compared with its reference, but not the withholding basis. A mismatch is allowed and must be DISCLOSED, which is N0's form. |
| NOT USED (refused automated fetch, asked of Hussain) | S&P DJI "Index Mathematics Methodology"; FTSE Russell "Guide to Calculation Methods"; MSCI "Index Calculation Methodology" (net versus gross total-return variants) | none read | Would say how a provider defines a net return, and at which treaty rate. That would shape the size in section 2.3, not the choice between options. |

No A source was found. The question is not one the peer-reviewed literature asks: academic return series such as CRSP
are pre-tax, and no paper read addresses comparing two stages of one strategy on different tax bases. So step 2 decides
nothing on a source. GIPS (B) shapes the decision in two ways: net booking is recommended, and the basis must be
disclosed rather than matched.

### 3.1 The scale of each reader, read at the source (our code, 2026-12-22)

* **Bad-luck envelope** (`research/forward_feedback.py`: `envelope_breached = observed_drawdown >= bad_luck_dial_drawdown`).
  The dial is creation's p95 drawdown, a fraction. `scripts/run_decay_monitor.py:52` stands in 0.25 where none is
  recorded. The withholding gap is 0.05% to 0.5% of return a year (section 2.3), so against a 25% envelope it is 1/50 to
  1/500 of the bar in a full year. It moves the envelope test only for a strategy already within half a percent of its
  envelope.
* **Cost dial** (`forward_feedback`, "both per round trip"). This reads costs, not dividend returns, so the gap is not in
  it.
* **Trade count against expectation** (T1_exit_up). A net ex-date bar can flip a signal only when the signal sits within
  0.15 x the quarterly dividend of its threshold. Its size is unmeasured here; step 4 measures it.
* **Forward feedback and scorecard means.** These are where the gap lands whole: a one-sided 0.05% to 0.5% a year on
  every `.US` hold.

### 3.2 What step 2 settles

* **N1 is not owed by any source.** GIPS does not require one basis across a comparison, so N1's re-judging of the whole
  library buys conformance that nothing asks for. It is dropped on step 1's blast and step 2's silence.
* **N3 goes against the one recommendation read** (2.B.5, net), and re-opens CL-1111. It is dropped.
* **N0 meets the standard's floor**: the basis is disclosed, and every cross-stage reader states it.
* **N2 meets the standard's recommendation and also removes the spurious signal.** It does more than the standard
  requires.
* So the choice is N0 or N2, and it turns on step 1's harm: a one-sided bias toward a false decay or bad-luck alarm. That
  harm is small against the envelope (3.1) and whole in the means. Step 3 recommends between N0 and N2. Step 4 measures
  the ex-date signal flips and the share of strategies within 0.5% of their envelope on the stores.


**Four-step: step 3 of 4**

## 4. Step 3: the recommendation, each option broken

### 4.1 A fact that prices N2 (read in code, 2026-12-22)

`scripts/t1_paper_run.py` hands `_step` the series returned by `withholding.for_step`, so T1's SIGNALS, equity and
drawdown are all computed on the net series. The leg's record keeps only a count (`ex_dates_taxed`), not each ex-date's
factor. A gross twin therefore cannot be read off the record. N2 needs one of two builds:
* **N2a, add-back.** Record each ex-date's factor and whether the leg was held, and rebuild a gross equity by dividing
  it back out. This is exact only where no signal flips on the ex-date bar.
* **N2b, shadow step.** Step every `.US` daily leg a second time, on the gross series, into a shadow state that books
  nothing. This is exact, but it doubles the stepping for those legs and adds a second live state that must never be
  read as the book.

### 4.2 The options, broken

| id | holds | breaks |
|---|---|---|
| N0+ | T1 books net (GIPS 2.B.5's "should"). Each cross-stage reader (forward feedback, scorecard, decay monitor) writes a `return_basis` field: "T1 net of 15% `.US` withholding against creation gross", which is GIPS 4.C.25's disclosure. No second series. | The spurious drift stays. It is about 1/50 to 1/500 of the drawdown envelope a year (3.1), but it lands whole in the forward means. A reader can discount it only by hand. Signal flips on ex-date bars stay unmeasured. |
| N2a | One basis per comparison, at the cost of two fields per ex-date. | It is wrong exactly where it matters most: a flipped signal. It is a model of the gross path, not the path. |
| N2b | One basis per comparison, exactly, flips included. | Twice the T1 stepping on `.US` legs. A second state store, which is a new live store and a misread hazard. It is the largest build. |

### 4.3 Recommendation: N0+, with N2b as the alternative, and step 4 deciding between them on a pre-registered materiality bar

**Basis.** Chosen a priori (R1), on three grounds:
* GIPS (B) asks for disclosure, not matching (section 3).
* The harm measured so far is small against the one reader with a stated scale, the envelope (3.1).
* N2b's cost is a new live store.

N0+ is the GIPS floor plus the reader-side field. **N2b is recommended instead if step 4 finds the gap MATERIAL.** The
bar is fixed here, before step 4 runs, and chosen a priori:
* **M1, signal flips.** Over the stores' `.US` daily T1 legs, the share of ex-dates on which the gross and net series
  give a different signal exceeds 1%. Reasoning: at 1% the trade-count reading moves by more than T1_exit_up's own
  rounding of the count.
* **M2, envelope proximity.** Any live T1 strategy's observed drawdown lies within its leg's measured withholding drag
  of its bad-luck dial. Reasoning: there, the basis alone could decide "decay" against "bad luck".

Either one makes the gap material, and N2b is then recommended. N2a is not recommended either way: its error falls on
the flips, which are the very case M1 measures.

**What this does not do.** It does not reopen CL-1111 (T1 stays net), and it does not re-judge the library (N1 is
dropped).


**Four-step: step 4 of 4**

## 5. Step 4: pre-registration (committed before the gate exists)

**Simulation leg:** scripts/mc_cl1484_withholding_basis.py

**The gate** is `scripts/mc_cl1484_withholding_basis.py`. It is committed ALONE after this section and is not edited
before the results. It has two legs.

**Store leg (deterministic, read-only on the live tree).** It covers every row of `data/tester/registry.jsonl` whose
instrument is a `.US` symbol (29 of 49 on 2026-12-22). For each:
* params come from the SHIPPED `averaged_position.forward_params`, and the gross series is the cached daily
  `adjusted_close` (`market_data.get_daily`).
* The net series is the SHIPPED `withholding.for_step`.
* Signals come from the SHIPPED `t0_parity._rule_signals(family, params, series)`, run on gross and on net.
* A leg that raises at any of these steps is counted UNMEASURED, with its reason, and is not dropped.

This replays the RULE, not T1's whole path: baskets, the averaged position and delayed fills are not modelled. That
limit is stated with the results.

**Metrics:**
* **M1** = (post-admission ex-dates, from `verified_on`, on which the gross and net signals differ) / (all
  post-admission ex-dates), pooled over the measured legs. Also reported, deciding nothing: the share of ALL
  post-admission bars whose signal differs.
* **M2.** For each measured leg:
  * drag = 1 − Π(net/gross ratio steps) over its post-admission bars. This is an upper bound, as if the leg were always
    held.
  * Its T1 observed drawdown is read from `data/tester/telemetry.jsonl`, and its bad-luck dial from the F28 profile
    (`forward_intake.profiles_from_passes`, the decay monitor's reader).
  * The leg is "near" when (dial − observed drawdown) ≤ drag. M2 = the count of near legs. A leg with no dial or no
    drawdown is UNMEASURED.

**Planted leg (seeded, fixed seeds 1484 and 20261222, plus one fresh `--seed`).** It runs the shipped functions on
synthetic `.US` worlds of 500 bars:
* **P-FLIP, plant, must be RED.** A breakout rule whose close sits just above its threshold on a planted ex-date, with
  a 3% dividend. The gross and net signals MUST differ on that date, and M1 on the world must be above 0. This proves
  the gate can see a flip.
* **T-NODIV, twin, must be GREEN.** The same world with no dividend: M1 = 0 and drag = 0.

**Bars, fixed in step 3 (section 4.3), restated here:**
* **MATERIAL if M1 > 1%, or if M2 ≥ 1.** Then N2b is recommended.
* **Otherwise not material,** and N0+ is recommended.

**What follows each outcome, fixed now:**
* **Not material.** R-CL1484-1 goes to Hussain with N0+ recommended and N2b as the alternative. Nothing is built before
  he rules.
* **Material.** It goes to him with N2b recommended and its cost stated (a second state store).
* **Either way,** the UNMEASURED count is stated beside the result. If more than half the legs are UNMEASURED, the
  verdict is "not measured", not either outcome.
* **A plant reads GREEN, or the twin RED.** The gate is broken. It is repaired under a new pre-registration before any
  result is read.


## 6. Step 4: results (against the pre-registration aa45eeb9; gate a8f0222c)

**Run.** Seeds 1484, 20261222 and fresh seed 7731484, on the live tree, read-only, 2026-12-22. The record is
`artifacts/mc_cl1484_withholding_basis/results_2026-12-22.json` (sha256 01bab92f60ed94c1). **Verdict: NOT MEASURED.**

**Plants.** P-FLIP is RED and T-NODIV is GREEN on all three seeds, so the gate can see a flip.

**Two corrections made to the gate before it was committed and before any store run, found by reading the rule.** The
breakout params are `N`/`M`, not `lookback`. And a close at 1.001x the prior high breaks out on both series, so the
plant parks the raw close in [1 − y, 1 − 0.85y) of the high, with no position held the bar before. The
pre-registration's declared deviation stands: the gross series is read through `withholding._ohlcv_rows` (cache only),
not the API-first `get_daily`.

**Store leg** (29 `.US` T1 strategies):
* **M1.** Measured on all 29: **0 flips on 18 post-admission ex-dates**, and 0 differing signals on all 1,267
  post-admission bars. But 22 of the 29 are buy-and-hold, whose signal is 1 on every bar and cannot flip, and 16 of the
  18 ex-dates fall on them. **The 7 rule-driven legs hold only 2 ex-dates between them** (S-BG-11265 rsi_reversion,
  S-BG-14325 stoch_rsi; 3 of the 7 are ADR exceptions credited gross). 0 of 2 cannot show a rate below the 1% bar: the
  rule-of-three bound on 0 of 2 is about 100%. Under the pre-registration M1 reads 0 and "not material". In substance it
  is NOT MEASURED, small N per cell (drill step 14).
* **M2.** Measured on 5 legs, 0 near. The smallest margin, dial minus observed drawdown, is 0.32 (S-BG-10924), against a
  largest drag of 0.0044 on any leg. **24 of 29 are UNMEASURED: they have no bad-luck dial**, and 22 of those are the
  `HOLD-*` buy-and-hold legs, which carry no F28 block.
* By the pre-registered rule (more than half UNMEASURED), the verdict is **NOT MEASURED**.

### 6.1 What the results say, including what they say against the recommendation

* **The harm cannot reach the envelope reader on 24 of 29 legs.** `forward_feedback` skips a leg with no dial by name
  (*"dial never measured at creation"*). ~~Where the dial exists, the gap is about 1/70 of the closest margin.~~ (struck 2026-12-22, see the dated note below) This
  supports N0+.
* **Against N0+:** M1 is not measured where it matters. The rule-driven legs have too few ex-dates. A step-3 bar that
  the stores cannot yet reach is a bar that has not cleared, not one that was passed.
* **Latent (step 1, 2.1):** W15 is not in the running release, so no harm is live today.
* **So the recommendation stays N0+, chosen a priori (R1), and is NOT strengthened by data.** N2b is the alternative. A
  re-measure is owed once the rule-driven `.US` legs reach 30 post-admission ex-dates between them. ~~At about 2 a year
  per leg over 7 legs, that is roughly 2 years~~ (withdrawn 2026-12-22, section 7): a dated trigger for the decay record, not a reason to wait.

**Agreement:** the three legs AGREE that no harm is live now. Code: W15 is not in the release, and the envelope reader
skips legs with no dial. ~~Ruled intent: CL-1111 keeps T1 net.~~ (struck 2026-12-22, section 8) Source: GIPS (B) asks only for disclosure. They DISAGREE
on certainty: the stores cannot yet measure the flip rate the step-3 bar names, so the choice between N0+ and N2b rests
on a priori reasoning plus GIPS, not on data.


## 7. Dated note, 2026-12-22 (A2): two step-4 figures corrected, and the GIPS text read raw

`tools/verify_claims.py` (record `research/R-CL1484-1-withholding-basis-across-stages.verify.json`) read one claim
WRONG and one UNVERIFIABLE. Both are corrected here from the results record's per-leg rows.

* **"about 1/70 of the closest margin" was WRONG, and is struck above.** It set the largest drag on ANY leg (0.0044,
  on a leg with no dial) against the closest margin (0.32, S-BG-10924, whose drag is 0, an ADR exception). On the legs
  that HAVE a dial, the largest drag is 0.00065 (S-BG-11265: dial 0.459, observed drawdown 0.138, margin 0.321). That is
  **about 1/500 of its own margin.** The conclusion is unchanged, and stronger: the gap cannot move the envelope reader
  on any measured leg.
* **"At about 2 a year per leg over 7 legs, that is roughly 2 years" was UNVERIFIABLE, and is withdrawn.** From the
  record: of the 7 rule-driven legs, 3 are ADR exceptions (credited gross, never taxed), and 2 (S-BG-0238 and
  S-BG-0239) took no ex-date in 79 bars. Only S-BG-11265 and S-BG-14325 took one each, in 65 and 62 bars, which is
  quarterly. So about **8 taxed ex-dates a year**, and the re-measure trigger of 30 is about **3.75 years** away at
  today's legs. It comes sooner as rule-driven `.US` dividend payers are admitted. The trigger is the count, not the date.
* **GIPS read raw.** `tools/refetch_check.py` read both GIPS rows UNFETCHABLE (*"PDF returned only compressed
  streams"*). The PDF was downloaded raw and its text extracted with pypdf (146 pages, sha256 9c45d87dfc8b653e). Every
  quoted provision (2.B.5, 4.C.25, 4.C.26, 8.C.4 and the sample-report disclosures) is kept verbatim, with its line
  number in the extracted text, in `research/cl1484/gips2020_excerpts.txt`. The rows are read in full, not from a
  summary (addendum 1833).


## 8. Dated note, 2026-12-22 (A2): CL-1111's net booking is PROVISIONAL, not ruled

The second `verify_claims` run read *"Ruled intent: CL-1111 keeps T1 net"* WRONG, and it is struck above. The ledger
records R-CL1111-1 W15 as *"PROVISIONAL W15 (15% treaty rate, exception list, rounding floor) ... Hussain confirms or
reverts"*, and as *"PROVISIONAL — R-CL1111-1 W15 built at 15 percent, Hussain confirms the W-8BEN-E or sets 30"*. Its
addendum of 2026-12-14 lists R-CL1111-1 among the rulings that *"stay PROVISIONAL"*.

**What this changes in the ask.** Every option here takes T1's net booking as given. That is a provisional of
Hussain's, not a ruling. So R-CL1484-1 is put to him AFTER, or together with, R-CL1111-1. If he reverts W15, N3 holds
by his act and CL-1484 closes with no build. **Agreement, corrected:** code (W15 is built but not in the release) and
source (GIPS: net is a "should") agree. The vault does not yet rule the intent.

The results record's full sha256 is 01bab92f60ed94c1af5401be9c19d7a45ccb11e6331024f2bc894cf0156eed89.
