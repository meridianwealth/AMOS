# R-CL1137-1 — the return router's maturation window: keep the ruled max(triple-penance, family MinTRL), or shorten it? (F283 / CL-1137, session A2)

**The question for Hussain.** R-CL1134-1 (RULED, addendum 1926) matures a handed-down strategy at
max(triple-penance horizon, family MinTRL forward count). Addendum 1733 recorded the window's cost in its
limits: "no strategy matures for 2.2-3 years ... Shortening it is a change to the ruled rule, and that
is Hussain's." The question was queued (amos-assistant's 2026-12-11 handover, item 5) but never
four-stepped. amos-assistant asked for it as its own note on 2026-12-23. It does not hold F283; CL-1137
was closed as studied under addendum 1948.

## 1. Step 1 — route, what exists, every option broken on our stores (session A2, 2026-12-23)

**Four-step: step 1 of 4**

**Route (R4).**
- **Step 2, the failing thing's own docstring.** `adaptive_apex/prospecting/maturation_legs.py`: "The
  design rules maturation = max(triple-penance horizon, family MinTRL forward count)
  (`amos_edge_prospecting_v4.yaml` `return_router.what`; M-R1; Q13 "yes", 2026-12-10)".
- **Step 3, the provenance and its scope.**
  - The triple-penance leg is the pass row's R-CL-16 `time_under_water_limit_bars`, which is
    `t_star * (1.0 + PENANCE_MULTIPLE)` with `PENANCE_MULTIPLE = 3.0`
    (`adaptive_apex/research/drawdown_limit.py`, after Bailey and Lopez de Prado 2014).
  - The MinTRL leg is eq. 13 at `RETRY_TARGET_SHARPE_ANNUAL = 1.0` (R-CL774-1, ratified for the retry
    block; carried here as a scope extension, and that extension was ratified with R-CL1134-1 in
    addendum 1926), at `MINTRL_Z` = 95%.
- **Step 6, the ledger.**
  - Q13 (2026-12-10) rules the max(...) form and "no credit while a leg is unrecorded".
  - R-CL1134-1 (addendum 1926) rules the legs as built.
  - So any shortening re-opens a settled ruling. That is why this is Hussain's and is not built
    provisionally.

**What exists.**
- `tools/capability_inventory.py --check maturation`: `prospecting/maturation_legs.py`,
  `prospecting/boundary_learning.py`, `scripts/mc_r_cl1134_1b_maturation.py` (gate 2).
- No other module computes a window. Nothing is built by this note.

**Measured on our stores (derived from data).** `research/data/R-CL1137-1/m1.py` was run on the live
tree's `data/loop_state/` on 2026-12-23, read-only; output in `research/data/R-CL1137-1/m1.out`.
- 725 1d judged rows carry both legs (of 1,544 performance-bearing rows).
- **0 of them are passes:** `bg_passes.jsonl` still holds 57 rows, the last on 2026-10-29, and 0 carry a
  `performance` block.
- Banded by each row's own dev Sharpe (the triple-penance leg's input), in bars = paper days:

| dev Sharpe (annual) | n | triple-penance leg q25 / median / q75 | MinTRL at 1.0 (median) | window W0 (median) | rows whose window the TP leg sets |
|---|---|---|---|---|---|
| < 0.5 | 596 | 4,108 / 6,512 / 10,608 | 712 | 6,512 | 100% |
| 0.5 to 1 | 125 | 1,392 / 1,720 / 2,116 | 710 | 1,720 | 94% |
| >= 1 | 4 | 380 / 494 / 640 | 704 | 704 | 0% |
| all | 725 | 3,132 / 5,392 / 9,364 | 712 | 5,392 | 98% |

**The finding step 1 adds (R4 clause c: a declared figure explains the absence of a measurement, never
its value).** Addendum 1733's "2.2-3 years" is the MinTRL leg ALONE (555-778 days). On our judged rows
the triple-penance leg sets the window for 98% of them: a median of 5,392 paper days (about 21 years).
MinTRL binds only above a dev Sharpe of about 1.
- No pass carries legs, so the window a PASS would get is unmeasured. The 4 rows at a dev Sharpe of 1 or
  more are the nearest evidence: there MinTRL binds at a median of 704 days (2.8 years).
- So the stated 2.2-3 years is a floor that holds only for strong strategies. It is not the window
  typical of what creation produces.

**Every option, broken alone on these stores.** Each is measured on the same 725 rows (m1). W1, W2 and
W3 change the window only where MinTRL binds: the 4 rows at a dev Sharpe of 1 or more.

- **W0 — keep the ruled rule** (max of the two legs, at 1.0 annual and 95%).
  - Window: median 704 days where MinTRL binds; the TP leg otherwise (1,720 to 6,512 days median).
  - Break: today's 10 handed-down strategies on paper have pass rows written before F09, so both legs
    are UNRECORDED and they never mature (addendum 1733's stated limit).
  - So nothing matures until a pass written after F09 reaches paper and runs its window. No pass has
    been written since 2026-10-29. At the estate's rate, the first matured outcome is 2029 or later.
- **W1 — MinTRL at a higher target, 2.0 annual.**
  - Window: 704 falls to 494 days on the dev Sharpe 1+ rows (TP then binds); no change on the other 721.
  - Break: a new number in a decision path, and it re-opens R-CL1134-1's ratified target (step 6).
    It buys about 30% on the strongest rows and nothing elsewhere.
- **W2 — MinTRL at 80% confidence in place of 95%.**
  - Same measured effect as W1 (494 on the 1+ rows, 0 elsewhere).
  - Break: `MINTRL_Z` is cited as the paper's 95%, not chosen, and changing it re-opens a cited
    constant.
- **W3 — triple-penance leg only** (drop MinTRL).
  - Same as W1 on these rows; it never shortens a TP-bound window.
  - Break: re-opens Q13's max(...) directly.
  - For a high-Sharpe, low-drawdown strategy it would allow maturation before the sample can separate
    its Sharpe from zero, which is MinTRL's whole purpose.
- **W4 — interim credit: credit an immature strategy's partial window, weighted by the share of the
  window seen.**
  - Shortens time to first credit to the first boundary after paper starts.
  - Break: re-opens Q13 ("no credit while immature"; `MaturedOutcome`'s guard).
  - Gate 2 measured the closest proxy: O1, the 63/30 proxy, credited early and read +1.8 to +3.1
    bp/day above the truth (`artifacts/R-CL1134-1/gate2_healthy.json`, note R-CL1134 section 5).
    Early credit is the chasing the maturation rule exists to prevent.
- **W5 — not a window change: recompute the legs of the 10 legacy handed-down strategies** from their
  pass-time records, so they can mature at all.
  - Break: the pass rows hold no `performance` block (0 of 57), so the inputs are not on record and
    would have to be re-derived by re-running the judge on pass-time data. That is a new computation
    over old data, and its fidelity to the pass is unproven.
  - Even done, it gives 10 strategies over 5 patches, at most 4 in one: below the 13 the CL-1137
    tripwire uses, and below the counts at which T1 (R-CL1134 note section 7) says ranks separate.
  - Engineering's, not the window's. Recorded here because it is the only lever that moves the date of
    the first matured outcome without re-opening Q13.

**Differential.**
- (A) The window is too long, so the router cannot learn.
- (B) The binding constraint is the rate of passes reaching paper with recorded legs, which is zero
  since 2026-10-29. The window only sets when, after that, an outcome matures.
- What separates them: W1 to W3 shorten nothing for 721 of 725 judged rows, and 30% for the 4 strongest.
  W4 alone moves the date materially, and it carries gate 2's measured bias.
- **(B) is the reading.** A shorter window cannot produce an outcome from a pass that does not exist.

**Gap (R3), for the record.** No mechanism is missing. The rule is built and ruled. This note answers a
cost question about a ruled rule: what shortening would buy, and what it would cost.

**Classification.** Re-opening Q13 and R-CL1134-1 is a ruling Hussain holds. Nothing here is built
provisionally.

**Pre-mortem of keeping W0.** Assume keeping it failed in a year: why? Passes resumed, the strategies
matured after 2.8 years, and the edge they credited had decayed in the meantime: the staleness
argument, to be read in full text at step 2. That is the one way keeping W0 is wrong, and step 4
measures it.

## 2. Step 2 — graded sources on how long to watch an outcome before crediting it, and what waiting costs (session A2, 2026-12-23)

**Four-step: step 2 of 4**

One research leg ran on 2026-12-23. **Every quote came through a fetch summariser**: it read the text, but
quotes are capped at about 125 characters and are not byte-checked against the PDF. The R1/V1 checkers
(`tools/refetch_check.py`, `tools/verify_claims.py`, standing spend under addendum 1809) are owed on
this note before it is presented.

| Grade | # | Source | Quote (location), depth | Bears on | Scope | Used |
|---|---|---|---|---|---|---|
| A | S1 | Bailey and Lopez de Prado 2012, The Sharpe Ratio Efficient Frontier, J. Risk 15(2); preprint https://www.davidhbailey.com/dhbpapers/sharpe-frontier.pdf | "it allows us to establish the track record length needed for rejecting the hypothesis that a measured Sharpe ratio is below a certain threshold with a given confidence level" (s1); "valid under the more general assumption of stationary and ergodic returns" (s2); "The moments inputted in Eq. (13) must be computed on longer series for CLT to hold." (s4). FULL TEXT, author preprint PDF sha256 7a756315dc645e34, 46 pages, extracted locally with pypdf | the MinTRL leg: a significance test that the true Sharpe exceeds a threshold, not a skill guarantee | assumes a constant true Sharpe over the whole record; silent on decay; asymptotic; monthly hedge-fund examples | USED |
| A | S2 | Bailey and Lopez de Prado 2015, Stop-outs under serial correlation and the triple penance rule, J. Risk 18(2), doi:10.21314/jor.2015.317; preprint https://www.davidhbailey.com/dhbpapers/stop-out.pdf | "realized MaxQL and TuW exceeding certain limits are taken as sufficient evidence (for a certain confidence level) that the PM is not living up to the expectations which granted him a capital allocation" (s1); "it takes three time longer to recover from the maximum quantile-loss than the time it took to produce it" (s6); "we will assume that 𝜇 > 0" (s3). FULL TEXT, author preprint PDF sha256 266989d161f99200, 35 pages, extracted locally with pypdf | the triple-penance leg: the paper uses time under water as a STOP-OUT ceiling, the horizon within which a falsified manager is caught, not as a minimum wait before crediting skill | assumes a known positive mean; IID or AR(1) shocks; hedge-fund risk budgets | USED |
| A | S3 | Garivier and Moulines, On Upper-Confidence Bound Policies for Non-Stationary Bandit Problems, arXiv 0805.3415v1 (ALT 2011 as ...Switching Bandit Problems) | "Standard soft-max and UCB policies are not appropriate for abruptly changing environments" (s1); "instead of averaging the rewards over all past with a discount factor, sliding-window UCB relies on a local empirical average of the observed rewards, using only the τ last plays" (s1). FULL TEXT, arXiv v1 PDF https://arxiv.org/pdf/0805.3415v1 sha256 d1eedd17f96810a4, 24 pages, extracted locally with pypdf | ARGUES THE OTHER WAY: under change, old observations bias the estimate, and the best memory shortens as change points multiply | regret, not a false-credit rate; bounded rewards; piecewise-constant means; its tuning needs the change rate | USED |
| A | S4 | McLean and Pontiff 2016, Does Academic Research Destroy Stock Return Predictability?, J. Finance 71(1):5-32, doi:10.1111/jofi.12365; mirror https://www.gwern.net/doc/economics/2016-mclean.pdf | "Portfolio returns are 26% lower out-of-sample and 58% lower post-publication." (abstract); "The decay in portfolio returns is larger for predictor portfolios with higher in-sample returns and higher in-sample t-statistics." (abstract); "We are unaware of theories on how long the decay should take or on the functional form of the decay." (s II). FULL TEXT, journal PDF mirror sha256 dda200d819c3091d, 28 pages, extracted locally with pypdf | ARGUES THE OTHER WAY: edges decay after discovery, the strongest most, so a long wait credits a partly decayed edge | 97 published US cross-sectional anomalies to 2013; decay driven by publication; no half-life for daily timing strategies | USED |

*Dated note, 2026-12-23 (session A2, after R1):* `tools/refetch_check.py` could not read any of S1 to S4
verbatim. The three PDFs came back as compressed binary, and S3 gave its abstract page only
(`research/R-CL1137-1-maturation-window.refetch.json`). Under addendum 1833 (full text or NOT USED),
all four are marked NOT USED, and their full texts are asked for through amos-assistant with
Crossref-checked DOIs. Until they arrive, the decision rests on our own stores (step 1) and our own
simulation (sections 4 and 5), both grade D. The sources' text is NOT used for it.

~~Graded leg: none read in full~~ *(struck 2026-12-23: all four were then read in full, see the dated correction below)*

*Dated correction, 2026-12-23, same day (session A2, amos-assistant's direction):* R1's UNFETCHABLE verdict on S1, S2 and S4 read "PDF returned compressed binary" as unreadable. Compressed PDF bytes ARE the full text. Each PDF was downloaded to an isolated folder and extracted locally with pypdf (`py -3.14 -I`). Every quote in the table above was then checked verbatim against the extracted text, whitespace-normalised. S3 was fetched as its arXiv v1 PDF and read the same way. Each source is cited by its PDF's sha256 prefix. All four are now USED at full text. One quote the summariser gave for S1 ("serially-conditioned") was NOT found in the extracted text and is not used.

**Grading the decision.**
- **Decide on A.** S1 and S2 are the provenance of the two legs (R4 step 3, scope).
  - **S1.** MinTRL answers whether the record has shown the Sharpe exceeds the threshold at 95%, on a
    stationary record. Applied to crediting, it is the right question: a credit should not move a
    decision before the outcome can be told from zero at the target.
  - **S2's framing is a finding of scope.** Its time-under-water bound is the horizon in which a
    STOP-OUT can fire. The design's use of it as a maturation leg reads it as "wait until the stop-out
    could have caught a falsified strategy". That is a consistent reading of the design, not the
    paper's own use, and it explains step 1's measurement: for a weak strategy the stop-out horizon is
    decades, because the paper's bound grows as the Sharpe falls (S2 s6).
  - **S3 and S4 argue the other way.** Under change, a long window credits a stale edge (S3), and
    measured decay is 26-58%, larger for the strongest edges (S4). Neither measures the false-credit
    cost of a SHORTER window. S3's tuning needs a change rate we have not measured, and S4's figure is
    for published equity anomalies, not ours.
- **Let B shape.** No B source.
- **Never lean on C.** None.
- **E, to pre-register.** The trade-off no source measures is the bias from crediting early (S1's
  question unanswered) against the bias from crediting late (S3 and S4's staleness) in a world with
  decay. Step 4 simulates it on gate 2's world with a decay term added.
- **Unsourced.** No source found measures both costs together. The search was these four only, so that
  absence is not established.

## 3. Step 3 — the options refined, and the recommendation (session A2, 2026-12-23)

**Four-step: step 3 of 4**

**Refined with step 2.**
- W1 (target 2.0) and W2 (80%) differ only in which constant moves. Both shorten the MinTRL leg alone,
  so both reach the 4 of 725 rows where MinTRL binds. They are the same option for this question and
  are carried as **W1/2**.
- W3 (TP only) drops S1's question entirely. A strategy could mature before its record separates its
  Sharpe from zero, the one thing S1 exists to stop. Step 1's break stands and S1 confirms it. Dropped.
- W4 (interim credit) is the only option that moves the first credit materially. It is also the option
  S3's sliding window resembles, but S3 has no false-credit term, and gate 2 measured an early-credit
  proxy at +1.8..+3.1 bp/day above the truth. Carried to step 4 as the strongest form of "shorter",
  so that the staleness side of the trade-off is tested at its best.
- W5 is engineering's (legs for the 10 legacy strategies), not a window. Recorded, not recommended
  here: at most 4 outcomes in a patch, under the tripwire's 13.

**Recommendation: W0 — keep the ruled window**, and correct the record's description of it.
- **Why, from step 1.** Shortening buys nothing for 98% of judged rows, because the triple-penance leg
  sets their window, and about 30% (704 to 494 days) for the strongest. Nothing matures under any
  window until passes written after F09 reach paper, and none has since 2026-10-29. The binding
  constraint is that rate (step 1, differential (B)).
- **Why, from step 2.** S1 makes MinTRL the right question for a credit. S2 makes the TP leg the
  horizon in which a falsified strategy is caught, so a shorter window credits strategies whose
  stop-out could not yet have fired. S3 and S4's staleness is real, but no source measures it against
  early-credit bias. Step 4 does, and if W4 beats W0 on total error in a world with decay, this
  recommendation falls.
- **The correction.** Addendum 1733's "no strategy matures for 2.2-3 years" is the MinTRL leg's floor.
  The window is at least that only where the dev Sharpe is above about 1. Elsewhere the TP leg makes
  it years to decades (median 5,392 paper days on 725 judged rows). This goes on the record by dated
  note when the ask is presented, not before.

**What Hussain is asked.** "Keep the ruled maturation window (W0), knowing it is 2.8 years for strong
strategies and longer for weak ones, and that nothing matures before passes resume?" The alternative
put beside it is W4, interim credit, with its measured bias from step 4.

**Break-test of the recommendation (step 14's seven).**
- **Reused holdout:** none read.
- **Hindsight labels:** none. The window is fixed at hand-off (R-CL1134-1, F1).
- **Small N per cell:** 4 rows at a dev Sharpe of 1 or more. The 704-day figure for a pass is thin, and
  it is stated as such.
- **Uncounted trials:** six options (W0 to W5), all listed.
- **Cost differences:** none; paper returns are net.
- **A settled ruling it re-opens:** none for W0. Every other option re-opens Q13 or R-CL1134-1, which
  is why the ask is his.
- **An existing module it duplicates:** none; nothing is built.

## 4. Step 4 — pre-registration, committed alone before the gate and before any run (session A2, 2026-12-23)

**Gate:** `scripts/mc_r_cl1137_1_window.py`, committed alone after this section and before any scored run.

**World.** It is gate 2's world (`scripts/mc_r_cl1134_1b_maturation.py`), unchanged except for the
decay term:
- 20 patches. Hand-offs arrive at one per 120 days per patch for 4 years, over a 7-year horizon.
- Patch quality q is drawn from U(0.1, 0.9). A strategy is real with probability q.
- A real strategy's true annual Sharpe is U(0.5, 1.5); a false one's is -0.2.
- The creation-time dev series is 504 days long, put through the shipped `drawdown_limit.calculate`.
  That gives the TP leg and the stop-out loss. A refused series is redrawn and counted.
- The MinTRL leg is `mintrl_at_target(252, 0, 3, target)`.
- Daily SD is 0.01. Half of strategies are buy-and-hold.

**What this gate adds: the decay term.** From hand-off, a strategy's daily mean is
mu(age) = mu0 x 2^(-age / H). It runs in three decay worlds:
- H = infinity (no decay);
- H = 3 years;
- H = 1 year.

H is **chosen a priori**: S4 measures 26-58% lower returns after discovery and gives no half-life
(its words: "We are unaware of theories on how long the decay should take"). One year and three years
bracket a halving inside and outside the ruled window.

**Rules compared.**
- **W0**, the ruled rule: window = max(TP, MinTRL at 1.0). The credit is the mean of the window's
  returns, intention to treat, with days after a stop-out counting 0.
- **W1/2:** the same at MinTRL target 2.0 annual.
- **W4**, interim credit: at the first quarterly boundary on or after 63 paper days, the credit is the
  mean of the returns seen so far, intention to treat.

**Two truths per credit.**
- **T1:** the mean of the strategy's true daily mean over the credited span, with 0 after a stop-out.
  This is what the credit estimates.
- **T2:** the strategy's true daily mean on the day the credit is applied, 0 if stopped out. This is
  what a decision made at that moment needs.

**Metrics, per rule and world.**
- The credited mean minus T1's mean, and minus T2's mean, in bp/day.
- Credits per patch at years 3, 5 and 7.

**Criteria, fixed now.**
- **(a)** In the no-decay world, W0 is within 0.5 bp/day of T1 on every seed. This replicates gate 2's
  (b) on this gate's code.
- **(b) The recommendation falls if** W4's |bias vs T2| is smaller than W0's by more than 0.5 bp/day in
  BOTH decay worlds on every seed, AND W4 is within 0.5 bp/day of T1 in the no-decay world on every
  seed. If (b) holds, W4 is put to Hussain as the recommendation in place of W0. Otherwise W0 stands.
- **(c)** W1/2 and W4: bias vs T1 and T2, and credits per patch at years 3, 5 and 7, reported on every
  seed with no bar. They inform the ask; they do not decide it.

**RED.** `--plant-survivors`: W0 credits only strategies not stopped out before their window ends
(gate 2's O2 bias). Criterion (a) must FAIL on at least one seed.

**Seeds.** Fixed: 1137 and 2026. Fresh: the run day as YYYYMMDD. Each seed runs 8 worlds per decay
setting.

## 5. Step 4 results (session A2, 2026-12-23)

The results are read against pre-registration 5c147c103 (section 4). The gate is
`scripts/mc_r_cl1137_1_window.py` (d3a1613a, committed alone), run on seeds 1137, 2026 and 20261223.

Records:
- `artifacts/R-CL1137-1/gate_healthy.json`: PASS.
- `artifacts/R-CL1137-1/gate_red_survivors.json`: RED-AS-EXPECTED.

There were 1,858 creation redraws over the healthy run, as gate 2's world does (counted).

Each cell below gives the bias against T1 and against T2 in bp/day, then credits per patch at years
3, 5 and 7.

| seed | decay | W0 (ruled) | W1/2 (target 2.0) | W4 (interim) |
|---|---|---|---|---|
| 1137 | none | -0.003 / +0.424; 0.45, 3.45, 6.52 | -0.020 / +0.865; 2.48, 5.51, 6.52 | +0.009 / +0.697; 5.47, 8.19, 8.19 |
| 1137 | H 3y | -0.029 / +0.300; 0.33, 3.37, 6.34 | -0.051 / +0.698; 2.53, 5.29, 6.34 | -0.457 / +0.261; 5.61, 8.13, 8.13 |
| 1137 | H 1y | +0.040 / +0.326; 0.41, 3.36, 6.64 | +0.079 / +0.818; 2.53, 5.58, 6.64 | +0.183 / +0.896; 5.64, 8.45, 8.45 |
| 2026 | none | -0.035 / +0.309; 0.34, 3.45, 6.58 | -0.101 / +0.680; 2.40, 5.49, 6.58 | -0.294 / +0.290; 6.04, 8.65, 8.65 |
| 2026 | H 3y | -0.061 / +0.247; 0.42, 3.80, 7.06 | -0.159 / +0.590; 2.80, 5.92, 7.06 | -0.222 / +0.455; 6.22, 9.00, 9.00 |
| 2026 | H 1y | -0.033 / +0.256; 0.44, 3.38, 6.53 | -0.004 / +0.715; 2.49, 5.37, 6.53 | -0.094 / +0.578; 5.69, 8.47, 8.47 |
| 20261223 | none | -0.002 / +0.343; 0.40, 3.59, 6.44 | +0.030 / +0.807; 2.58, 5.53, 6.44 | -0.024 / +0.637; 5.79, 8.26, 8.26 |
| 20261223 | H 3y | -0.047 / +0.317; 0.44, 3.43, 6.53 | -0.118 / +0.719; 2.43, 5.37, 6.53 | -0.109 / +0.651; 5.67, 8.28, 8.28 |
| 20261223 | H 1y | -0.041 / +0.232; 0.28, 3.62, 6.54 | -0.046 / +0.655; 2.61, 5.60, 6.54 | +0.022 / +0.728; 5.80, 8.34, 8.34 |

**Criteria.**
- **(a) PASS, every seed.** W0 is within 0.065 bp/day of T1 in the no-decay world. Gate 2's (b)
  replicates on this gate's code.
- **(b) does NOT hold, so the recommendation stands.** W4's bias against T2 is not smaller than W0's
  by 0.5 bp/day in any decay world on any seed. It is LARGER in 7 of 9 cells (0.26 to 0.90 against
  0.23 to 0.42).
- **(c), reported.**
  - W1/2 is the worst against T2 in 7 of 9 cells, at +0.59 to +0.87. W4 is worse at seed 1137, H 1y (+0.896 against +0.818), and at seed 20261223, H 1y (+0.728 against +0.655). *(Dated correction 2026-12-23, after V1: the first text said all nine cells.)* It credits earlier than W0 (2.4 to
    2.8 credits per patch at year 3, against 0.3 to 0.45), and the same strategies by year 7.
  - W4 credits most: 5.5 to 6.2 per patch at year 3, and 8.1 to 9.0 at year 7. It stays within 0.5 of
    T1 everywhere (-0.457 at its worst). So interim credit is not badly biased in this world, but it
    is not more current either.
- **RED: caught on every seed.** Survivors-only W0 credits 1 to 6 strategies per decay world, at +3.3 to +8.8 bp/day against T1. (a) fails on all three seeds. *(Dated correction 2026-12-23, after V1: the first text read the no-decay world only.)*

**What the result says.**
- Under decay at a one- or three-year half-life, crediting earlier does not give a credit closer to the
  edge at the moment it is applied. W4's early read is short and noisy. W0's long read averages over
  the decayed span, but most of its error against T2 comes from strategies stopped out before credit,
  and that error is common to all rules.
- What W4 buys is COUNT: 12 to 21 times more credits per patch at year 3 (5.47-6.22 against 0.28-0.45). *(Dated correction 2026-12-23, after V1: the first text gave a single rounder ratio.)* Against CL-1137's tripwire
  (13 per group) no rule reaches it inside 7 years in this world (W4 at most 9.0).
- So the binding constraint stays the hand-off rate (step 1). Window length moves timeliness, not
  accuracy against the current edge.

**Stated limits of the gate.**
- Gate 2's world is richer than the estate's (hand-offs every 120 days per patch). Its TP legs are short
  because its creation Sharpe is high (median above 1), unlike step 1's measured judged rows.
- Almost every strategy stops out before its window ends (survivors-only credits 1 to 6 of about 1,000), so
  intention-to-treat zeros dominate T2 for every rule. That is gate 2's world's property, stated by
  A13, and it is not changed here (R3).
- H is a priori.

**Agreement:**
- The three legs AGREE on keeping W0:
  - the code: the rule is built and ruled (R-CL1134-1, addendum 1926);
  - the stores: shortening reaches 4 of 725 judged rows (step 1);
  - the research and simulation: S1 grounds MinTRL as the credit's question, and the gate finds no rule
    that is more current against a decaying edge.
- They DISAGREE on cost: S3 and S4 say a long window credits a stale edge. The gate shows that staleness
  is real but that early credit does not remove it here: W4 is no closer to T2. Earlier credit buys
  count, and count, not window, is what the reader needs (CL-1137's tripwire).

**Simulation leg:** scripts/mc_r_cl1137_1_window.py

**Disposition, by section 4's rule: W0 stands.** The ask to Hussain is a confirm with one stated
alternative: "Keep the ruled maturation window (W0); it is 2.8 years for strong strategies and longer
for weak ones, and nothing matures before passes resume? The alternative, interim credit (W4), gives
12 to 21 times more credits per patch at year 3 at no gain in accuracy against a decaying edge, and
re-opens Q13." The record's "2.2-3 years" is corrected by dated note when he answers.
