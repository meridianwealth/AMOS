# R-CL1006-1 — a registered cost figure whose calibration bytes moved (F10, CL-1006): the four steps

Session A3, worktree wt-A3, 2026-11-30. Ask id R-CL1006-1. The routing that parked CL-1006 at drill step 6 is
`research/R-CL1005-1006-f10-knowledge-gate.md` section 1 (7cd9cf6a). No code is written before the pre-registration.

**Four-step: step 1 of 4**

## 1. Step 1 — the finding, and each option broken alone on our own records (2026-11-30)

### 1.1 What the records show

All values below are measured on this tree and the live tree, 2026-11-30 (derived from data).

- **The registered figures.** `adaptive_apex/execution/cost_registry.py` `build_default_registry()` holds two
  open-ended schedules, effective 2026-09-22: ATEYY.US `USEQ_ATEYY_IBKR_TIERED_INTERIM_UNMEASURED` with spread 56.0
  bps, and AIQUY.US `USEQ_AIQUY_IBKR_TIERED_INTERIM_UNMEASURED` with spread 14.91.
- **What they stood on.** The gate's committed record (`artifacts/f10_cost_knowledge_and_bounds_2026-10-17_cl311/result.json`,
  c282fa9b) reads I5 *"ATEYY.US@v1 ('THIN_ROLL', 56.0); ... AIQUY.US@v1 ('FLOOR_OR_CONSTANT', None)"*. The rule
  reproduced its own figure then.
- **What the rule derives today, on the live bytes, for the same closed window** [2025-09-22, 2026-09-22):
  ATEYY THIN_ROLL 47.36 (round trip 71.33); AIQUY THIN_ROLL 15.38 (round trip 24.74). AMD and CHRW read
  FLOOR_OR_CONSTANT 11.02, which is unchanged.
- **When it moved.** `data/governance/gate_verdicts.jsonl` for this gate shows GREEN up to the close of 2026-11-13
  (2e8dc1cf) and RED from the release_gate of 2026-11-17 onward. **Commit c1991be5 read GREEN on 2026-11-12 and
  RED at a close on 2026-11-24**: the same code gave two verdicts, so the input moved, not the rule. The window
  of the move is 2026-11-13 to 2026-11-17.
- **What recorded the bytes.** Nothing that survives. `data/cache/ATEYY_US_15m.provenance.json` carries today's
  digests only (`content_digest` 5d1d78846ae08cd8, per-year `content_blocks`, `fetched_on` 2026-11-30). No commit
  on any ref holds `data/cache/*_US_15m.csv`, and `evidence/live-stores` holds no `_15m.csv`. The cache is
  *"disposable cache of an API fetch"* (the sidecar's own `note`) and is re-fetched whole.
- **Who consumes the figures.** T2 holds S-BG-10924 (macd, ATEYY.US) and S-BG-10696 (divergence, AIQUY.US) at
  HOLDING_AT_T1, each with `c_shortfall_contained_in_dial` among its holds. Creation charges both names from the
  registry.
- **A second discrepancy, not caused by the move.** The registry carries AIQUY's spread as 14.91, while the gate's
  `REGISTERED_US` expects AIQUY to be FLOOR_OR_CONSTANT with no spread. The record of 10-17 read FLOOR_OR_CONSTANT
  for AIQUY. So the registered 14.91 and the gate's expectation disagree. R4 (a): a contradiction between two
  owners is a finding. It is named here and carried into step 3.

### 1.2 The options, each broken alone

- **(A) Restate v1 from today's bytes.** A bitemporal correction: ATEYY 56.00 becomes 47.36 and AIQUY moves to
  THIN_ROLL 15.38, known from 2026-11-30.
  - Broken: the new figure stands on bytes that are themselves unpinned. They moved once in four days with
    nothing recording it, and they can move again. A restatement on unrecorded bytes repeats the defect.
  - Broken: ATEYY's charge falls by 8.64 bps of spread, so S-BG-10924's cost dial loosens on a vendor revision
    nobody has examined. That is the money direction.
  - Not broken: the estate has a restated-past rule for the cost registry (`POINTERS.md`, the cost section's
    dated notes), so the act itself has a route.
- **(B) Keep v1 and move I5.** I5 asserts reproduction only where the bytes a figure stood on are pinned and
  readable, and reads UNMEASURED otherwise.
  - Broken: R4 (c), *"a declared gap explains the ABSENCE of a measurement, NEVER THE VALUE of one"*. ATEYY would
    keep charging 56.00 on bytes nobody can read, and the gate would stop asking.
  - Broken: it changes the check, so it can never be taken in a build's act (R3). The gate is not a registered
    46.3 scenario, but precedents CL-218 and CL-551 handled such gate repairs as their own acts.
- **(C) Pin today's bytes.** Record the window's digest for each registered figure, so the next move is caught
  and dated.
  - Broken alone: it does nothing for today's miss. It is a companion to (A) or (B), never an answer.
  - Not broken: the per-year `content_blocks` already exist in every sidecar, so the pin can read what the
    cache writer already computes.
- **(D) Do nothing.**
  - Broken: the release lane reads this gate RED every night with no owner (gate_verdicts since 2026-11-17), and
    a gate that is always RED teaches readers to pass over it.
- **(E) Compare within a tolerance band.**
  - Broken: 47.36 against 56.00 is a 15.4% move. Any band wide enough to pass it is a new number in a check,
    chosen after the miss. That is the move R3 forbids, and it hides a real vendor revision.

**Where step 1 leaves it.** Every option alone is broken. The record makes the money question plain: the charge
for ATEYY stands on bytes that no longer exist. Step 2 researches how point-in-time data and restatement are
governed elsewhere; step 3 recommends.

RULINGS: none yet. This note will carry the ask R-CL1006-1.

## 2. Step 2 — research at each break, graded, quoted from full text (2026-11-30)

The sources were read by one research leg of this session on 2026-11-30, through a fetch tool, in full text unless
marked. Grades: A peer-reviewed or a working paper of a central bank research department; B practitioner selling
something (named); C anecdote or unrefereed. A quote marked *(summariser)* came back through the fetch tool's
summariser, was not checked word for word, and is not leaned on.

| Grade | Source | Verbatim | What it settles |
|---|---|---|---|
| A | Croushore and Stark, "A real-time data set for macroeconomists", FRB Philadelphia WP 99-4 (1999; J. Econometrics 2001), philadelphiafed.org wp99-4.pdf | "the data that should be used in these studies are not the (final, revised) data available from government statistical agencies today, but rather the original, unrevised data available to economic agents who were around at the time."; "We refer to each data set corresponding to the information set at a particular date as a 'vintage'" | A figure is a fact of its VINTAGE. The registered 56.00 was true of the bytes of 2026-09-22. That supports keeping it as registered (B) and recording vintages (C). Scope: macro aggregates revised on a published schedule |
| A | the same | "if the empirical method is one that leads to very different results for minor variations in the data, a researcher should be skeptical." | Against trusting either figure as THE spread: a 15% move from a vendor re-cut is a fragility finding about the estimator on this series, which bears on (A) and (E) |
| A, argues the other way | Croushore, "Frontiers of Real-Time Data Analysis", FRB Philadelphia WP 08-4 (2008; JEL 2011) | "The best overall measure of the 'truth' may be the latest available data, as such data presumably reflect the best economic methodology"; "Generally, revisions improve the quality of the data." | For (A): restate on the latest. Scope: an agency with better source data. Nothing read says a vendor's re-cut intraday bars are better rather than different |
| A, definitions | Jensen, Dyreson et al., "The Consensus Glossary of Temporal Database Concepts" (LNCS 1399, 1998) | "The valid time of a fact is the time when the fact is true in the modeled reality."; "as it is impossible to change the past, (past) transaction times cannot be changed." | How (A) must be recorded if taken: a correction with its own known-by date, never an overwrite. The registry's bitemporal resolution already does this. It does not say which value is right |
| A | Roll, "A Simple Implicit Measure of the Effective Bid-Ask Spread in an Efficient Market", J. Finance 39(4), 1984 | "Due to Jensen's inequality, the sample estimator (2) of spread will be biased in small samples."; "The mean spreads derived from weekly data are larger in every year and are about six times as large on average as those derived from daily data." | The estimator is biased and depends on sampling frequency. A Roll figure on vendor bars is an INTERIM estimate, which is what the registry already calls it ("TIERED_INTERIM_UNMEASURED"). Against (E): no band follows from the theory without a new number |
| C (unrefereed working paper, sells nothing) | Christopoulos, "The Absolute Roll Measure", Yeshiva University WP 2020 | "instances of positive autocovariance are frequently observed in ranges of 28% to as much as 50% in prior studies" (second-hand) | The estimator is often undefined or unstable. Not leaned on |
| A, *(summariser)* | Sandve et al., "Ten Simple Rules for Reproducible Computational Research", PLoS Comput Biol 2013 | Rule 5, *(summariser)*: "archive any intermediate result files ..."; Rule 7, *(summariser)*: "note which data formed the basis of a given plot and how this data could be reconstructed." | For (C), by analogy only. Not leaned on until checked word for word |
| NOT USED | Harris 1990 (J. Finance, JSTOR only); Hasbrouck 2009 (404); Snodgrass's book (about 500 pages, not read) | — | Not read in full text |

### 2.1 What step 2 changes against step 1

1. **The literature treats a figure as a fact of its vintage** (Croushore and Stark). The registered 56.00 is not
   refuted by today's bytes; it is a different vintage's answer. What is wrong is that the vintage was never
   recorded (C), and that the check compares across vintages without knowing it.
2. **The one source for restating on the latest (Croushore 2008) rests on revisions being improvements by an
   agency.** Nothing shows the vendor's November re-cut is an improvement. (A) has no A-grade support for THIS
   kind of revision.
3. **Roll's estimator is biased and frequency-dependent by its author's own account.** Both 56.00 and 47.36 are
   interim estimates. The sources point past both, to a direct measurement of the quoted spread. That is option
   (F), which step 1 again breaks on our records.
4. **No source supports (D) or (E).**

## 3. Step 1 again — the refined options, broken on our records (2026-11-30)

Step 2 points past both Roll figures to a direct measurement, and to recording the vintage. Measured on this
tree and the live tree, 2026-11-30.

- **(F) Measure the quoted spread directly, one regular-session day per name.** This is the route CL-286 took
  for AMD and CHRW: the registry closes their v1 at `US_EQUITY_QUOTE_EFFECTIVE` (2026-10-16) and opens a v2 on
  the account's own quote record at the p90 statistic (`US_EQUITY_QUOTE_STATISTIC`).
  - The record for these two names: `data/health/ibkr_quote_spreads.jsonl` holds one run each, 2026-09-30, both
    stopped on *"HTTPError: 401 Client Error: Unauthorized"* after 64 attempts, with `counted` 0, stamped 13:31
    UTC (before the US open). AIQUY had 15 two-sided delayed quotes (median 5.18 bps), ATEYY none. So
    `cell_cost.quote_record` reads None for both, correctly.
  - Broken: it needs the IBKR Client Portal session authorised during US hours. That is Hussain's act (CL-286 is
    his), not engineering's.
  - Broken: both are thinly traded ADRs, and AIQUY's pre-open delayed quotes were one-sided half the time. One day
    may not reach the reader's minimum (`MIN_QUOTE_SAMPLES` = 5 counted); if it does not, the name stays on the
    interim figure.
  - Not broken: it is the estate's own ruled route, and it ends the dependence on vendor bars for these figures.
- **(F) alone leaves I5 RED.** Even with a v2 registered, I5's v1 legs still ask today's bytes to reproduce the
  2026-09-22 vintage, and they cannot.
- **(C+S) Pin the vintage, and read a moved vintage as STATE.** Each derivation the registry rests on records
  the per-year `content_blocks` digests of its window, which the cache writer already computes. When the cache's
  digests differ from the pin, the I5 leg reads that the vintage moved, names the digests, and reports neither a
  hold nor a rule failure. This reuses the RULED CL-424 vocabulary (addendum 951): *"a gate failing while a
  live-state file it DECLARES is absent from the copy it ran on reads STATE with the file named, never FAIL;
  the release reads STATE (never PASS)"*.
  - Broken: for v1 itself there is no pin, because the bytes are gone. The first pin is today's bytes. For v1 the
    evidence that the vintage moved is the same-commit discordance (c1991be5, GREEN on 2026-11-12 and RED on
    2026-11-24), which a code reading cannot recompute. So reading v1 as STATE rests on a recorded observation,
    not a digest.
  - Broken: STATE never reads PASS, so the release still does not read PASS on this gate until v1's legs are
    retired or re-pinned. That is a check change with its own route, and the ask names it.
- **(K) Keep v1 as registered until F lands.** ATEYY: 56.00 against 47.36 is the conservative direction (it
  charges more). AIQUY: 14.91 against 15.38 under-charges by 0.47 bps of spread, small against its round trip.
  Croushore and Stark support keeping a vintage's figure as the fact of its vintage.

**Where step 1 again leaves it:** (K) now, (F) as the measurement that supersedes the interim, and (C+S) so the next
vendor move is dated and named instead of silent. (A), (B), (D) and (E) stay broken as in step 1.

## 4. Step 3 — the recommendation, stated before any pre-registration (2026-11-30)

**Recommend K + F + C+S, in that order. Each part is for Hussain to rule, one by one.**

1. **(K) Keep ATEYY 56.00 and AIQUY 14.91 as registered.** No restatement. Basis: Croushore and Stark (A), a
   figure is the fact of its vintage. ATEYY's figure is the conservative direction. AIQUY's under-charge is 0.47
   bps of spread (derived from data, section 1.1).
2. **(F) Hussain authorises one regular-session quote-sampling day for ATEYY.US and AIQUY.US**, CL-286's route.
   On a result that meets `MIN_QUOTE_SAMPLES`, each name gets a v2 at the p90 statistic, as AMD and CHRW did. A
   name that falls short stays on (K) and says so. This is his act (an authorised venue read), and it moves a cost
   figure, so it is his ruling.
3. **(C+S) Engineering builds the vintage pin, and I5 reads a moved vintage as STATE**, never PASS and never
   FAIL, in CL-424's ruled vocabulary. It is built as its own act after his ruling, because it changes what the
   check reports. For v1, which has no pin, the leg reads STATE on the recorded same-commit discordance
   (c1991be5) until (F) supersedes it, or until he rules v1's legs retired.

**The second discrepancy goes with the ask, not into a build:** the registry carries AIQUY's spread as 14.91 while
the gate expects FLOOR_OR_CONSTANT. Which owner is right is asked, not assumed (R4 a).

**What would change this recommendation:** an (F) result far from both Roll figures would show the interim rule is
not a usable bound for thin ADRs, which is a wider question for the creation loop. A pin showing the cache moving
again within weeks would argue that vendor intraday history should never be a calibration source.

## 5. Step 4 — pre-registration (2026-11-30; committed before any gate code is written or run)

**Gate:** `scripts/mc_cl1006_calibration_bytes.py`. It is pure simulation: it reads no live store and writes only
its own record through `gate_report.write_record`.

**Worlds.** Each world is a synthetic 15-minute close series built by Roll's model: an efficient price as a random
walk, with each trade at half a planted spread from it, the side chosen at random. The planted spread is drawn
from {15, 30, 56} bps, a priori: AIQUY's and ATEYY's scale. Each world has 9,000 bars, a priori, the order of one
year of a thin ADR's regular-session 15-minute bars. A registered figure is derived over a closed window that ends
before the newest bar. Then one event happens:
- **N, nothing:** only new bars are appended after the window, as the daily re-fetch does.
- **R, a vendor revision inside the window:** a fraction q of the window's closes is re-drawn on a new side draw,
  q from {0.02, 0.10, 0.30}, a priori. Bars after the window are also appended.
- **M, a rule move:** the derivation code changes, by a window shift of 30 days or a sampling change (every
  second bar); the bytes are unchanged.

**Policies,** each reading I5's leg for the world:
- (D) strict compare to the registered figure (today's I5);
- (E) pass within ±20% of it, a priori, just wider than the observed 15.4%;
- (CS) the recommended one: a window-exact digest pin, so a moved digest reads STATE; an unmoved digest with
  the figure reproduced reads PASS; an unmoved digest with the figure not reproduced reads FAIL.

**Invariants, the criteria fixed now:**
- I1: CS reads STATE on 100% of R worlds.
- I2: CS reads FAIL on 100% of M worlds.
- I3: CS reads PASS on 100% of N worlds.
- I4: (E) reads PASS on at least one M world. This shows the band misses a rule move, step 1's break of (E),
  confirmed rather than assumed.
- I5: (D) reads the same verdict on R as on M. This shows strict comparison cannot tell a vendor revision from a
  rule move, which is today's defect.
- I6: the Roll estimate's relative move under R at q = 0.10 is reported as a distribution (median and 95th
  percentile), and its median must be at least 5%. That shows a revision of the 11-13 to 11-17 kind can move the
  figure by the observed order (15.4%). It is reported, not tuned.

**Plants, each of which must turn the gate RED:**
- **no-pin:** CS ignores the digest, so I1 fails.
- **year-block-pin:** the pin is per calendar year, as the sidecar's `content_blocks` are, so appends inside the
  window's last year read as moved and I3 fails.
- **tolerance:** CS compares within ±20%, so I2 fails.

**Seeds:** fixed 1006 and 20261130, plus one fresh seed recorded at run. **Worlds:** 200 per cell, a priori.
**Materiality:** the gate decides only whether the recommended mechanism separates the three events. It does not
decide any cost figure.

## 6. Step 4 results (2026-11-30; these answer the pre-registration committed at 02f57467, gate alone at 9d749fe0)

**Simulation leg:** scripts/mc_cl1006_calibration_bytes.py

Runs, with their outputs copied to `research/cl1006_1/`:
- Fixed seeds 1006 and 20261130: **RED, 4 of 6 invariants hold**, sha1 de51494bfb9a.
- Fresh seed 631706937, run with the fixed seeds: RED, 4 of 6, sha1 a1d1d742aa54.
- Each plant reads RED.

| Invariant (as pre-registered) | Result |
|---|---|
| I1 CS reads STATE on every revision | **holds**: 1.0 at q 0.02, 0.10 and 0.30 (3,600 worlds) |
| I2 CS reads FAIL on every rule move | **FAILS**: 0.9733. 2.67% of the 30-day window shifts reproduce the registered figure within 0.01 bps (D reads the same) |
| I3 CS reads PASS on every append | **holds**: 1.0 (1,200 worlds) |
| I4 the ±20% band passes a rule move | **holds**: the band passes 100% of rule moves AND 100% of revisions |
| I5 strict compare cannot tell R from M | **holds**: D reads {PASS, FAIL} on both, failing 94-99% of each |
| I6 a q = 0.10 revision moves the figure by at least 5% (median) | **FAILS**: median 0.66%, p95 2.2% (1,200 worlds; 1,800 with the fresh seed) |

Plants: **no-pin** RED (I1 fails: revisions read FAIL); **year-block-pin** RED (I3 fails: appends read STATE);
**tolerance** RED. Tolerance's own target, I2, already fails unplanted, so this plant is not separable on I2: under
it CS passes 100% of rule moves, against 2.67% unplanted, which is the plant's effect.

**The verdict, by the pre-registered rule: RED.** The rule is not changed after the fact. What each failure
shows, NAMED:
1. **I2's 100% was too strict, and the miss is a property of any output check.** A rule move that leaves the
   figure within 0.01 bps cannot be seen from the figure. CS still separates the two events it is for:
   revisions read STATE on 100% of worlds, against the strict check's FAIL on 94-99%.
2. **I6 is the substantive finding.** Re-drawing trade sides inside the window, even 30% of them, moves Roll's
   figure by about 1%. The observed move of 15.4% (ATEYY, 56.00 to 47.36) is far outside that, so the vendor's
   November change was structural, not a resampling of the same market. The sidecar's `cut` (clock-v1) and
   `native_interval` (5m) name a construction step that a structural re-cut would touch. This strengthens
   (F), a direct measurement of the quoted spread, against any figure derived from vendor bars, and it is
   **why the recommendation does not change.**

**Agreement:** the code (I5's figures on today's bytes; same-commit discordance c1991be5), the record (registry
v1 and the 10-17 record) and the research (a vintage's figure is its own fact; Roll's estimator is biased and
frequency-dependent) agree that the registered figures cannot be re-proved from today's bytes and that the next
move should be dated. The simulation agrees that a digest pin separates a revision from a rule move (I1, I3), and
that a band hides both (I4). **They disagree in two places:** the gate is RED on its own pre-registered I2 and I6,
and I6 says the move was not noise. So the honest reading is that the recommendation's mechanism (C+S) is sound
for what it claims, while the fragility of Roll on vendor bars is larger than a tolerance or a restatement could
fix. That points to (F).

RULINGS: R-CL1006-1 to Hussain via amos-assistant: (1) K, keep v1; (2) F, authorise one regular-session quote day
per name; (3) C+S, built in its own act; plus the AIQUY 14.91 versus FLOOR_OR_CONSTANT question.
