# R-CL1112-1 — a bad print on the forward path: what the paper step and the S1-1 bound do with a bar the data cannot vouch for

*Cluster `F18-STATISTICAL-POLICY`, rows **CL-1112** and **CL-1128**. Session A14,
worktree wt-A14, 2026-12-14, dispatched from batch B-2026-12-11c (Hussain,
2026-12-11: "yes"). Builds on `research/R-F18-statistical-policy.md`
(2026-10-07) and `research/R-CL97-1-bad-print-alter.md` (2026-12-02), whose
rulings this note does not re-open. Measuring script:
`research/measure_cl1112_1128_print_guard.py` (read-only; run against the live
tree's stores, `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod`).*

## Route (R4)

**CL-1112, the claim with its file and quote.** Vault `05-build/open-items.md`
row CL-1112: *"the paper runner reads the raw vendor series
(`scripts/t1_paper_run.py` line 360) and neither it, `adaptive_apex/testing/`,
`scripts/t2_live_run.py` nor `adaptive_apex/runtime/bar_orders.py` applies the
repair or the outlier policy, so a bad print moves paper equity, trades and
scores."*

- Step 1, our own store, answered most of it. `data/tester/t1_state.jsonl`
  carries S-BG-7900's path 0.958 (2026-10-09) to 959.10 (2026-10-10); today's
  `data/cache/MXNZAR_FOREX_daily.csv` carries 0.8963 for 2026-10-10. The vendor
  served 899.0 on one cycle and corrected it the next (ledger addendum 1728,
  A1's route). **Since the audit, F320 / CL-1397 (eabce310, addendum 1728)
  built `t1_paper._scale_break`**: a close at `budget_estimator.UNMARKED_RESCALE`
  (x10) or more of its predecessor, either way, is held and retried next cycle.
  So the realised case is now covered; the row's other sentence is not: *"a
  20-40% artefact would move a paper score with nobody noticing"*.
- Step 2, the failing thing's own docstring: `config/outlier_policy.yaml`
  says of its neighbour rule *"it is a HISTORY rule. A live feed has no
  right-hand neighbours yet: live ingest may QUARANTINE a bar ... and this rule
  decides once the bar is half_window bars old"* (`live: quarantine_until_judged`).
  The policy states a forward rule; nothing on the paper path implements it.
- Step 3, provenance and scope: `series/print_repair.py` (CL-97, R-CL97-1,
  PROVISIONAL) is scoped to *"daily series the creation loop judges, at its
  series preparation, once"*; the paper path is outside its scope by
  construction, so its absence there is not a defect of CL-97.
- Step 4, who consumes: the paper step (`t1_paper.step_paper` via
  `scripts/t1_paper_run.py`, `fs.kept`), and through `t1_state.jsonl` the
  running score, g3, the T2 budget and S1-1.
- An existing forward check was found at step 3 and is not wired here:
  `adaptive_apex/runtime/data_integrity.py` `DataIntegrityGate._check_plausibility`
  (open item #47, ruled 2026-08-06): *"`outlier_sigma`, against the symbol's
  own recent history"* — a z on the price LEVEL against the trailing mean and
  pstdev of up to `WINDOW` = 200 closes, at `config/system.yaml`
  `gates.data_integrity.outlier_sigma: 6.0`. Its callers are the runtime
  pipeline, replay and scenarios; `scripts/t2_live_run.py` and
  `runtime/bar_orders.py` import neither it nor the pipeline (grep, this tree).

**CL-1128, the claim with its file and quote.** Row CL-1128: *"S1-1 reads leg
returns as plain `e1 / e0 - 1` (`adaptive_apex/testing/forward_exposure.py`
`bar_returns`), builds the book (`book_series`) and computes the bound in
`windows` ... the only exclusion is the human VOID list."* Step 1 confirms on
this tree: `health/milestone_score.py` `s1_1_windows` passes `bar_returns`
straight to `book_series`, and the comparator reads raw cache closes
(`_closes`). Step 5, the store of what happened: 28 book dates since
2026-11-16, no complete window (M5 below), so the bound is not yet read by
anything; the defect is latent and the first window closes in about 35 book
dates.

**The claim survives** for both rows, narrowed: since CL-1397 the x10 class is
held on the paper path; a print under x10 reaches the paper step and the S1-1
book unguarded, and the live path has neither guard.

**Four-step: step 1 of 4**

## 1. Step 1 — each option broken alone on our stores

**Measured on the live tree, 2026-12-14** (derived from data:
`data/tester/consumed_bars.jsonl`, every forward daily bar as the paper stage
FIRST consumed it, with its previous bar of the same vintage, 1,863 bars in 46
series; `data/cache/*_daily.csv` and `*_1h.csv` for the same instruments;
`data/tester/registry.jsonl`; `config/outlier_policy.yaml` and
`config/system.yaml` read for every figure, none copied). Full output of the run
is reproduced by `py -3.14 research/measure_cl1112_1128_print_guard.py <root>`.

**What there is to protect, today.**

- M1: of the 1,863 consumed forward bars, the policy's neighbour band judged on
  its LEFT side only flags **0**. M4: the two-sided rule (`print_repair.repair`)
  on today's cache over every T1 leg's paper life flags **0**. No sub-x10 print
  is on the paper record today.
- M3: 20 consumed returns differ by more than 0.01 of log return from today's
  cache: 18 are BTC-USD.CC and one each 1308.HK and CHFZAR. That is the
  provisional-close class **CL-1200** already owns (R-TB-4 declares a bar
  complete while the vendor still writes it), not a print; routed there, not
  taken here.
- 1h coverage: 44 of the 45 non-void T1 instruments have a 1h cache file; ISUS
  has none. About half are current to 2026-12-11..14; the rest stop at
  2026-12-07 or 12-08, so a 1h reading for the newest bar is often missing at
  step time.
- M5: S1-1 has 28 book dates after 2026-11-16 and no complete 63-date window.

**The candidate forward rules, each measured alone.** Planted power: every one
of the 1,863 consumed forward bars has its value multiplied by (1 + m) and is
judged on its own past only. Real-move cost: the rule run over the WHOLE cached
daily history of the same 46 series (about 369,000 bars).

| Rule (all figures read from their owners) | +10% | +25% | +50% | x2 | -20% | -50% | flags over full history |
|---|---|---|---|---|---|---|---|
| L: neighbour band on log PRICE, left side only (policy k 10, window 25, min_side 12, granularity 2) | eq 6%, fx 92%, cc 0% | eq 36%, fx 100%, cc 9% | eq 69%, cc 29% | eq 86%, cc 44% | eq 34%, cc 29% | eq 90%, cc 80% | not run (L is dominated by R) |
| **R: the same band on the one-bar log RETURN, left side only** | eq 18%, fx 100%, cc 2% | **eq 75%, fx 100%, cc 80%** | eq 93%, cc 100% | eq 99%, cc 100% | eq 76%, cc 78% | eq 99%, cc 100% | **338 of 369,589 (0.09%)** |
| G: the ingest gate's rule, z on price LEVEL vs 200 trailing closes > 6.0 | eq 1%, fx 2%, cc 0% | eq 18%, fx 100%, cc 0% | eq 55%, cc 0% | eq 84%, cc 51% | eq 0%, cc 0% | eq 37%, cc 0% | 39 of 369,267 |

(eq = 1,655 equity bars, fx = 163, cc = 45 crypto bars; fx is 100% from +25%
for all three.) **Unplanted, on the 1,863 real forward bars, all three flag 0.**

R's 338 historical flags: 332 are levels that persist (the next bar undoes
less than `print_repair.SHAPE` of the move: earnings gaps and real repricings),
6 revert, and none of the 6 has a 1h day. The 19 flags since 2025-01-01 are all
persisting moves (AMD 2025-10-06 +21%, PME.AU 2026-02-12 -27%, COR, CHRW, MSFT
...), and **all 19 are CONFIRMED by the instrument's own 1h day return**
(`print_repair.REFUTE`, its one owner).

### The options, each broken alone

- **O0 — today: the x10 hold (CL-1397) and the human VOID.** Breaks: a +25%
  print passes on every class; the audit's planted test (CL-1128, V-413) moved
  a marginal S1-1 bound across zero in 9 of 3,603 books at +25% reverting and
  13 at +100%. Nothing on the record has been hurt yet (M1, M4), which is luck
  of a short paper life, not a mechanism.
- **O1 — wire the ruled ingest gate's rule (G) into the paper step.** Breaks:
  it catches -20% prints on equity and crypto **0%** of the time and +25% on
  equity 18%; a level z over 200 closes is dominated by the series' own trend.
  It is the existing module, so reusing it is the duplication item's answer,
  but it does not close the gap the row names.
- **O2 — quarantine on R alone: a flagged bar is stepped at the previous close
  ("no new price that day", the policy's `quarantine_until_judged`).** Breaks:
  on history, 332 of 338 flags are real moves; each would be marked a day late.
  About 10 flags a year across the book at today's 46 series. If the next bar
  is judged against the substituted close, a real level shift flags again every
  day (a quarantine that never ends): the rule must judge a bar on the SERVED
  series, or cap quarantine at one bar.
- **O3 — quarantine on R unless the instrument's 1h day return confirms the
  move.** Breaks: since 2025 every R flag was a real move and every one was
  1h-confirmed, so O3 alters none of them **when the 1h file is current**; at
  step time about half the 1h files lag by up to a week, so a real move on a
  lagging file is quarantined for a day. The 1h file is the same vendor's other
  product (CL-1217's single-witness common mode): a vendor fault in both reads as
  confirmed.
- **O4 — HOLD a flagged bar (retry next cycle, CL-1397's mechanism) instead
  of stepping it at the previous close.** Breaks: a held real move is stepped
  later on a series that has since been seen, with fills at closes the live
  book could not have had: a hindsight fill. And a hold on a lagging 1h file
  lasts until the file catches up (up to a week on today's record).
- **O5 — S1-1 alone: winsorize the per-date excess or the book returns.**
  Breaks a settled ruling: `config/outlier_policy.yaml` `evaluation.winsorize_pnl`
  is false (R-F18-2, form ratified addendum 1095; AHM 2019 3(d)), and the S1-1
  bound's form is RULED (334496a8). A screen that removes DATA ERRORS is inside
  the policy; one that trims P&L is not.
- **O6 — S1-1 alone: drop from BOTH sides of the book every (leg, date) whose
  return touches a bar the forward rule quarantined or would have quarantined
  on the bar as first consumed.** Breaks: on today's record it drops nothing
  (M1); it depends on `consumed_bars.jsonl`, which starts 2026-11-11, so a book
  date before a leg's first consumed bar cannot be screened; dropping both d
  and d+1 for one leg changes that date's equal weight across the other legs.
- **O7 — the live path (`scripts/t2_live_run.py`, `runtime/bar_orders.py`).**
  Any rule there changes what a real order is sized and sent on: a venue-order
  and money path. Classified STOP for the sitting (FIX_DRILL step 6), not built
  by this hand under any option.

**Four-step: step 2 of 4**

## 2. Step 2 — graded sources, quoted, at each break

The leg run 2026-12-14 (a research-leg agent with web fetch only; its report is
summarised here, its quotes carried verbatim). Rows marked STORE were read
earlier and carried in committed notes; they are cited, not re-fetched here.

| # | Source | Read | Grade | Quote | Bears on |
|---|---|---|---|---|---|
| S1 | Christensen, Oomen & Podolskij, "Fact or friction: Jumps at ultra high frequency", arXiv:2602.10925 (https://arxiv.org/html/2602.10925) | full text (first ~100k of 168k chars) | A candidate (journal not confirmed this run) | *"the user consequently risks over- or under-cleaning the data"*; *"Over a volatile episode, the trade data appear to lag the quote data significantly and, as a direct consequence, … the BNHLS filter removes most data"* | AGAINST aggressive filtering: a published two-sided rule deleted most real data in a volatile episode. Scope: tick, two-sided |
| S2 | Barndorff-Nielsen, Hansen, Lunde & Shephard 2009, "Realized kernels in practice: trades and quotes", Econometrics J. 12(3), https://doi.org/10.1111/j.1368-423X.2008.00275.x | STORE (`research/R-CL1397-t1-scale-break.md` §6a, `research/R-CL243-split-witness-window.md`) | A | *"Delete entries for which the mid-quote deviated by more than 10 mean absolute deviations from a rolling centered median"*; *"the inclusion of poor quality observations can cause more harm than good"* | FOR filtering; the k and MAD form the policy file carries. Scope: tick, CENTRED window (needs future bars) |
| S3 | Arnott, Harvey & Markowitz 2019, "A backtesting protocol in the era of machine learning", J. Financial Data Science 1(1), https://doi.org/10.3905/jfds.2019.1.064 | STORE (`research/R-CL1397-t1-scale-break.md` §6a) | A | *"Assuming the observation is based on valid data, the model should explain all data"* | AGAINST touching a valid extreme; the reason a real move must not be erased |
| S4 | Verousis & ap Gwilym 2010, J. Derivatives & Hedge Funds 15(4) | abstract only | — | — | **NOT USED** (abstract only) |
| S5 | Brownlees & Gallo 2006, CSDA 51(4) | abstract only this run | — | — | **NOT USED** this run (abstract only; its granularity term is already carried by the policy file from the 2026-10-07 read) |
| S6 | Ince & Porter 2006, J. Financial Research 29(4) | abstract only | — | — | **NOT USED** (abstract only; the only daily-frequency source found, its screens unread) |
| S7 | Pearson et al. 2016, "Generalized Hampel filters", EURASIP JASP; Liu, Shah & Jiang 2004; Falkenberry 2002 (Tick Data, a data vendor) | not obtained | — | — | **NOT USED** (unobtainable) |

**At each break of step 1:**

- **Level rule G against return rule R (O1 vs O2/O3).** No source read compares
  them on daily, one-sided data. S2's rule is a deviation from a robust centre
  in MAD units; the step-1 store measurement decides the form (R catches -20%
  prints 76% on equity where G catches 0%). Grade of the decision: D (own
  measurement), not A.
- **Quarantine at the previous close against hold or delete (O3 vs O4).** S2
  and S5 delete, two-sided, after the fact. Nothing read covers a real-time
  daily mark. **Grade E: pre-registered in step 4** (the gate scores
  carry-forward against hold on planted worlds).
- **The cost of erasing a real move (O2, O3).** S1 and S3 argue against
  aggressive filtering; S1 measured a published filter deleting most of the
  data in a volatile episode. That is the reason O3 needs a CONFIRMING reading
  to pass a flagged bar rather than a refuting one to stop it — and the reason
  quarantine is one bar, never deletion: a real move delayed one day is
  recovered at the next close; a deleted one is not.
- **No source gives a daily false-positive rate.** Our own: 338 flags in
  369,589 historical bars (0.09%), step 1.

**Four-step: step 3 of 4**

## 3. Step 3 — refine, and the recommendation

**Refinements, each from a break above:**

1. **The flag is the policy's band on the one-bar RETURN, judged on the past
   only** (step 1: R dominates L and G at every size and class; its 0.09%
   historical flag rate is the cost). k, the window, min_side and granularity
   are read from `config/outlier_policy.yaml` through its one reader; no copy.
2. **A flagged bar is passed only when the instrument's own cached 1h day
   return CONFIRMS it** (`print_repair.REFUTE`, its one owner, read the other
   way round). Unread is not confirmation (S1, S3: the asymmetry runs this way
   forward because a one-day delay is recoverable and a booked print is not:
   the engine never revisits a processed bar).
3. **The act is quarantine for ONE bar: the bar is marked at the previous
   accepted close** ("no new price that day", `outlier_policy.yaml`
   `live: quarantine_until_judged`). Never a hold (O4: steps a real move later
   on a series since seen, a hindsight fill) and never a deletion (dates kept,
   so every count-cut boundary stays, CL-941's precedent).
4. **The judgement reads the SERVED series, and a bar after a quarantined bar
   is never quarantined** (the one-bar cap). Without it a real level shift
   whose 1h file lags flags again every day against the substituted close (O2's
   break). A persisting bad level of x10 or more stays CL-1397's hold; under
   x10 it is booked from its second bar and named (a stated limit).
5. **The guard sits on the paper step's input** (`scripts/t1_paper_run.py`,
   after `consumable` and after `_record_inputs`/`_record_consumed`, so the
   stores keep what the vendor SERVED), **for bars after the leg's admission
   only**, so T0's judged history is untouched. Every quarantined bar is an
   `outlier_policy.Exclusion` record carrying the original close, the jump and
   the 1h reading, written to the leg's telemetry; a confirmed or unread flag is
   recorded too.
6. **S1-1 (CL-1128): a symmetric screen between `bar_returns` and
   `book_series`.** For each leg, the dates whose return touches a screened bar
   (the bar d and d+1) leave BOTH the book and the comparator. A bar is screened
   when the paper step quarantined it, or when the same rule flags it on the
   value the paper stage FIRST consumed (`consumed_bars.jsonl`) and the 1h does
   not confirm it (this reaches bars booked before the build). The reading names
   how many leg-dates left and why. Not a winsorization: P&L is never trimmed
   (`evaluation.winsorize_pnl: false` stands, O5 rejected).
7. **The live path is not touched** (O7, classified STOP: venue orders and
   money). It is carried as still open for Hussain.

**RECOMMENDATION: O3 + O6 as refined**, PROVISIONAL, built under the standing
direction (ledger note 0766b79b). It is the only option that stops a sub-x10
print on the paper path (step 1: +25% caught 75% on equity, 100% fx, 80%
crypto, -20% 76%) without erasing a real move the record confirms (19 of 19 real
moves since 2025 were 1h-confirmed). **What it costs:** a real move whose 1h
file lags is marked one day late; at 0.09% of bars that is about ten bars a
year over today's 46 series. **What would overturn it:** step 4's gate finding
that O3's paper mark error is not below O0's where prints are planted, that O3
alters a 1h-confirmed real move, or that O3+O6 does not reduce S1-1's bound
error against O0.

### Break-test, the seven items

- **Reused holdout:** none; no strategy is judged here. The S1-1 screen reads
  the same window; it removes leg-dates by a rule fixed before any window closed
  (28 of 63 dates exist, no window complete).
- **Hindsight labels:** the paper guard reads the past and the 1h file as cached
  at step time only. The S1-1 screen reads today's 1h file for bars consumed
  earlier: a hindsight reading, used ONLY to remove a leg-date from both sides,
  never to alter a mark. Stated.
- **Small N per cell:** step 1's 19 recent real moves is a small N; the gate's
  worlds carry the size and class grid.
- **Uncounted trials:** **one draft of the gate ran in the scratchpad before
  this step** (60 worlds a cell, seed 1112) to check it executes; its output is
  not used as evidence and its two defects (a print counted as "left" when
  quarantined; S1-1 scored by flips alone, which a downward bias passes) are
  repaired in the pre-registered criteria. Counted here.
- **Cost differences:** the guard changes a mark, not a fee; the registry rate
  on a quarantined bar is unchanged (no fill is created by it).
- **A settled ruling it re-opens:** R-CL97-1 (CL-97, creation side) is not
  touched; R-F18-2's figures are read, not changed; CL-1397's x10 hold keeps
  precedence (a scale break stops the step before the guard's mark matters);
  `winsorize_pnl: false` stands; the S1-1 bound's form (334496a8) is unchanged —
  only its inputs are screened for data errors, which the policy's own
  `data_errors` section already governs. **One it touches:** CL-39 sub-ruling 6
  ("watch-only ... it then returns to him before it may fix data") governs the
  neighbour rule; this build lets a rule alter data a decision reads — HALT
  class 7 — which is why it is PROVISIONAL and asked.
- **An existing module it duplicates:** `runtime/data_integrity.py`'s
  plausibility check (G) is the forward check that exists; step 1 measured it
  failing the row's own case (-20% caught 0%), so the build adds the return form
  to `series/print_repair.py`, the print owner, and does not fork G.

**Four-step: step 4 of 4**

## 4. Step 4 — pre-registration (fixed before the gate is committed)

**Gate:** `scripts/mc_cl1112_forward_print_guard.py`, committed ALONE after
this section, writes no file, `R24 = "R-CL1112-1"`. Deterministic per seed
(`random.Random(seed)` only).

**Worlds (chosen a priori, R1):** one leg's daily closes, 400 bars, log returns
Student-t (df 4) at the step-1 classes' daily vol (equity 1.5%, fx 0.5%,
crypto 3.5%), **200 worlds per (class, size) cell**, size m in {+10, +25,
+50, +100, -20, -50}%. Events at random bars after bar 60, at least 30 bars
apart: REAL, two persisting moves of 12-30% either sign on the true path;
PRINT, two one-bar prints of size m on the served path, the next bar back on
the true path; LEVEL, in one world of four, a served level 30% off for three
bars whose 1h reading shows the same bad move (CL-1217's common mode). Every
bar's 1h day return is available with probability 0.5 (step 1); otherwise it
reads the TRUE return plus noise of 10% of the class vol.

**Policies:** O0 (nothing), O3 (recommended, section 3 items 1-4), and as
comparisons G (the ingest gate's level rule), O2 (flag alone), O4 (hold until
the 1h file reads).

**Measures, per cell:** mark error (sum over bars of |marked log return - true
log return|); planted prints BOOKED (the served bad close stepped as the mark);
real moves altered, split by 1h read or unread; bars stepped late (O4's
hindsight fills); longest run of consecutive quarantined bars. **S1-1:** the
audit's planted test (CL-1128) — 47 legs, 63 dates, N(mu, 1.5%) book returns,
1,500 marginal books (clean lower in (-4 bps, 0]) per size m in {+10, +25,
+50, +100}%, one leg with a reverting print on both its book and comparator
returns; scored as mean |lower - clean lower| and as sign flips, for O0, O3
alone (the leg marked at the previous close, comparator raw) and O3+O6.

**Criteria, each on BOTH seeds:**

- **K1** in every class at |m| >= 0.25, O3's mark error < O0's.
- **K2** O3 alters **0** real moves whose 1h reading was available.
- **K3** in every class at |m| >= 0.25, O3 books fewer planted prints than O0.
- **K4** at every m >= 0.25, S1-1 mean |lower - clean| under O3+O6 is at most
  half O0's.
- **K5** O3's longest quarantine run is 1 bar, and O3 steps 0 bars late.

**Size floor, stated:** |m| >= 0.25 is chosen because step 1 measured the
band catching +10% prints on 18% of equity and 2% of crypto bars, so at +10%
the guard can mostly only cost; **the draft run (section 3, uncounted trials)
had also shown O3's error above O0's at crypto +10%**. +10% is reported, not
scored. This is a choice made after seeing a draft, and is said so.

**Plants, each must read RED on the criterion named:**
P-NO1H (O3 with the 1h reading ignored, = O2) on K2; P-NOCAP (no one-bar cap,
judged on the substituted series) on K5; P-HOLD (O4) on K5; P-ONEDATE (O6
dropping d only, not d+1) on K4; P-LEVELG (G in O3's place) on K3.

**Prediction:** K1-K5 GREEN on both seeds; O3 still alters real moves whose 1h
reading was unread (the stated cost), and catches the LEVEL only where its 1h
reading was unread (the common mode, a stated limit).

**Seeds:** 1112 (fixed; the draft's seed) and 20261214 (fresh, never run).
Two runs on one seed must print the same.

## 5. Step 4 — results (of the pre-registration in section 4, 0d3a098f)

Gate `scripts/mc_cl1112_forward_print_guard.py`, committed alone at 4196017c
after the pre-registration and not edited since. Records:
`artifacts/mc_cl1112/run_2026-12-14_seed1112.txt`, `artifacts/mc_cl1112/run_2026-12-14_seed20261214.txt`.

**VERDICT AS PRE-REGISTERED: NOT GREEN, on one plant only.** On both seeds:

| | seed 1112 | seed 20261214 (fresh) |
|---|---|---|
| K1 O3 mark error < O0 at abs(m) >= 0.25, every class | GREEN | GREEN |
| K2 O3 alters 0 real moves with a 1h reading | GREEN | GREEN |
| K3 O3 books fewer prints than O0 at abs(m) >= 0.25 | GREEN | GREEN |
| K4 S1-1 mean abs(lower - clean), O3+O6 <= half O0 at m >= 0.25 | GREEN | GREEN |
| K5 O3 quarantine run 1 bar, 0 bars stepped late | GREEN | GREEN |
| P-NO1H (O2) RED on K2 | RED | RED |
| P-NOCAP RED on K5 | RED | RED |
| P-HOLD (O4) RED on K5 | RED | RED |
| P-ONEDATE RED on K4 | RED | RED |
| **P-LEVELG (G) RED on K3** | **not caught** | **not caught** |

**Why P-LEVELG is not caught, and what it means (R3: the finding is recorded,
the check is not changed in this act).** K3 asks only that a policy book FEWER
prints than nothing. The ingest gate's level rule does, at every scored size
(equity +25%: G books 335 of 400 against O0's 400; O3 books 0). Its total
failure is at -20% (crypto: 400 of 400 booked, as O0), a size the pre-registered
floor leaves unscored. So the plant was mis-specified: K3 is too weak to
separate G from O3, not evidence that O3 is wrong. Read beside it, G's mark
error is above O3's in ~~every scored cell~~ *(corrected 2026-12-18 on V1's WRONG
verdict, read against both records: every scored cell but one, fx +100%, where G
is below O3 on both seeds, 102.7 against 107.1 at seed 1112 and 112.0 against
113.0 at seed 20261214, while G books 29 of 400 planted prints there and O3
books 0)* (equity +25%: 181.9 against 111.5).

**The figures the recommendation rests on (seed 1112; the fresh seed agrees
in every sign):**

- Paper mark error, O0 against O3: equity +25% 202.7 against 111.5; fx -20%
  203.7 against 101.5; crypto -20% 205.3 against 178.8. O3 books 0 of 400
  planted prints at equity +25% and fx -20%, and 242 of 400 at crypto -20%
  (the band's power on a 3.5% vol series).
- **The stated cost, measured:** O3 marks a real move a day late wherever the
  1h reading was unread: 2,547 of 7,200 real moves across all cells (2,587 on
  the fresh seed), 0 where the 1h reading was read (K2). In the worlds half the
  1h days are unread by design; on the live record since 2025 all 19 flags were
  read and confirmed (step 1).
- **The LEVEL (common mode) is caught only where its 1h day was unread** (equity
  +25%: 22 of 46): a stated limit, as predicted.
- **S1-1:** mean abs(lower - clean) at +25%: O0 0.000025, O3 alone 0.000082, O3+O6
  0.000006 (fresh: 0.000022, 0.000077, 0.000007). **O3 without O6 makes the
  bound WORSE than doing nothing** (the book is marked at the previous close
  while the comparator reads the raw print): O6 is a required companion, not
  an option. Sign flips at +25%: O0 46, O3+O6 11 (fresh: 36, 9); at +100% 376
  against 9 (fresh 354 against 12). The residual ~~8-17~~ *(corrected
  2026-12-18 on V1's WRONG verdict, read against both records: 7-17; seed 1112
  has 7 at +50%)* flips at every size are from removing two dates of one leg,
  about the same as O0's at +10%.

**One difference between the gate's O3 and the build, found after the results
by the build's own twin test, and stated:** with a print booked BEFORE the
leg's admission (or any flagged bar the guard did not quarantine), the next
bar's return to the true level is itself flagged, and O3 as pre-registered
would quarantine it at the bad level. The build widens the one-bar cap: a bar
after ANY flagged bar is never quarantined
(`tests/test_cl1112_1128_forward_print_guard.py`
`test_bars_on_or_before_admission_are_never_touched`). In the gate's worlds this
changes only a bar following a 1h-confirmed real move; it was not re-run, and
is carried as a stated limit of the gate's coverage.

**Agreement:** the store (step 1: zero false flags on 1,863 forward bars, 19 of
19 recent real moves confirmed by the 1h file), the sources (S1, S3: do not
erase valid extremes; S2: poor data does harm) and the gate (K1-K5 on two
seeds) agree on O3 + O6. They DISAGREE on one point: the gate's real-move cost
(about a third of real moves a day late) is far above the store's (none since
2025), because the worlds leave half the 1h days unread; the live cost depends
on how current the 1h files are, which step 1 measured at about half lagging.
The recommendation stands: O3 + O6, PROVISIONAL.
