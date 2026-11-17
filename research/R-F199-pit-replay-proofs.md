# R-F199 — PIT replay proofs: CL-58 (lookahead, survivorship), CL-59 (snooping), CL-57 (path)

Session A1, worktree wt-A1, cluster F199-PIT-REPLAY-PROOFS (handed 2026-11-17 by
amos-assistant). Base: `ca956e2c`. This note is built up part by part; each part
is committed as it completes. Part 1 is CL-58's LOOKAHEAD half.

The cluster's shared mechanism (addendum 1288, `research/R-CL770-open-by-status.md`
line 88): `adaptive_apex/research/pit_replay.py` `replay_judged`, called once, by
`scripts/loop_background.py` `judge_survivor` (CL-721, record-only). Four open
items named there, each re-read in the code on 2026-11-17:

| item | the code, quoted | file:line |
|---|---|---|
| `timing_skill` has no production caller | defined, called only by `scripts/mc_pit_replay.py:280` | `pit_replay.py:285` |
| `candidate_basis` is a literal | `candidate_basis="pre-registered",` | `loop_background.py:2519` |
| admissibility never gets the fix date or map version | `adm = admissibility(res, first_look_on=look_on, first_look_id=look_id)` | `pit_replay.py:516` |
| the universe half has no caller | `departures.py` reached by nothing on the loop path | `prospecting/departures.py:115` |

---

## Part 1 — CL-58, LOOKAHEAD

### Route (R4, the seven steps, stopped where answered)

**The claim, with its file and quote.** CL-58 (vault `05-build/open-items.md:656`):
*"anti-lookahead is prevented by construction and PROVEN by nothing"*, and *"No
gate plants a leaked rule into a replay and requires the replay to reject it"*.

1. **Our own cached data.** The live replay ledger `data/trials/pit_replays.jsonl`
   DOES NOT EXIST in the live tree (searched `data/trials/` and a `find` over
   `Adaptive_Apex_OneClick_Prod/data` and `releases/`, 2026-11-17 17:2xZ). The
   current release is `r20261111-b88fad4` (`releases/current/RELEASE.json`,
   commit b88fad4a), and the wiring landed after it (`be63db59`, 2026-11-16). So
   **no replay has ever run in a standing loop.** That is not a defect of this
   cluster (the release is Hussain's adoption act), but it means nothing on our
   stores can either confirm or refute the claim. Not answered here.
2. **The failing thing's own docstring.** `pit_replay.py:58-66` says the
   lookahead double-check is two plants: `timing_skill` (REPORTED, *"never a
   gate"*) and the refusal of a `"full-series"` candidate. Neither looks at the
   rule. The refusal reads a string the caller supplies (step 4).
3. **Provenance and its scope.** `replay_window` calls the SHIPPED engine:
   `step_paper` -> `signals = _rule_signals(family, params, series)`
   (`testing/t1_paper.py:312`), and `judged_positions` -> `position_path` over
   the WHOLE series (`pit_replay.py:461-475`). **So the replay is NOT
   point-in-time by construction.** It computes every position from the full
   historical series in one pass. The live paper engine is prefix-safe only
   because the live series ends today. A replay hands the rule the future it
   is meant not to have.
4. **Who consumes the value.** The block goes onto the judged row,
   `decides: False` (`pit_replay.py:501`), and is read by no verdict (CL-721
   "a", ledger 98402954). `candidate_basis` is the literal `"pre-registered"`
   (`loop_background.py:2519`), while the judged object is the STATION
   (`JUDGED_OBJECT = "station"`, `loop_background.py:2122`), whose members are
   *"merged at 0.95 on the development span"* (`judge_survivor` docstring). So the
   literal misnames a dev-chosen object, and the full-series refusal can never fire
   from the loop.
5. **The store of what happened.** See step 1: empty.
6. **The ledger.** Addenda 454/459 ran the leak plant on the real JUDGE (36 of
   48 cells moved, 2 passes from 0). Addendum 581 built the replay. Neither
   ran a leaking RULE through the REPLAY.
7. **External research:** section "Research" below.

**Answered at step 3, and the claim SURVIVES (clause (b)).** No step returns
a mechanism that would reject a rule reading a later bar on the replay path.
The structural preventions CL-58 lists (R-TB-3, `step_paper` decide-at-t-1,
`filtered_labels`) are each real. But none of them stops a RULE FUNCTION from
indexing `s[i+1]`, because the replay hands it `s` whole.

### Check what exists (S3)

`tools/capability_inventory.py --check` run on `survivorship`, `delisted`,
`index_membership`, `point-in-time`, `departures`, `planted leak`,
`lookahead`, `truncation`, `prefix`, `future bar`, `peek` (2026-11-17). The
modules that bear on this part:

- **`adaptive_apex/research/rule_bench.py:132` `causal(fn, s, p, ...)`**: the
  estate's ONE prefix-invariance check. It recomputes the position at each
  decision bar with every later close moved (`_changed_future`, alternately
  x0.5 / x1.7) and counts bars that moved. It also has `decision_bars`
  (`:118`): *"A causality check on random cuts reads GREEN against a leak,
  because a leak moves the DECISIONS"*. Called only at rule ADMISSION
  (`scripts/run_rule_bench.py`, `mc_cl577_rule_programme.py`), never on the
  replay path. **This part reuses it; it does not write a second one.**
- `scripts/mc_cl473_swing_families.py:157-182`: the same check, written inline
  for one admission. History, not a module.
- `uu_finder.assert_causal` (`research/uu_finder.py:354`): causal check for a
  FEATURE function with a different signature. Not reusable here.
- `runtime/parameter_store.py:364/368` `data_lookahead_ok` and
  `selection_lookahead_ok`: knowledge-time checks on a stored parameter, not on
  a rule's bar reads.

### Differential (step 4)

| | candidate gap | evidence that separates it |
|---|---|---|
| **G1** | **The replay path computes positions from the whole series, and nothing on that path proves the rule ignores later bars** | `t1_paper.py:312` and `pit_replay.py:461-475` (step 3). `rule_bench.causal` exists and has no replay caller (S3) |
| G2 | The shipped rules leak, and the replay faithfully reproduces the leak | **Refuted on a random walk, measured below:** all 27 families with a grid, 20 decision-bar cuts each, **moved 0**. G1 stands without G2: the gap is the missing PROOF, not a known leak. But five families had **0 decision bars** on a price-only walk, so the walk could not see them (see Measurement) |
| G3 | The leak is in SELECTION (the candidate was chosen on the window), not in the rule | Real, and a different mechanism: addendum 454's plant. On the replay path it is guarded by the `"full-series"` refusal, which reads the caller's literal. Kept as **Part 2** (the derived `candidate_basis`), not folded into G1, because a prefix proof cannot see a selection leak and a basis check cannot see a rule leak |
| G4 | The aux inputs (volume, VIX, aux series) leak, not the price reads | Real and narrower: `station_positions` registers aux series WHOLE (`averaged_position.py:330`, `with_inputs`), so a price-only perturbation is blind to an aux read of a later date. **Folded into G1's mechanism**: the proof must cut the aux inputs at the same bar, or it is blind to these families |

`fix_loop.py diagnose` is recorded with G1 and alternatives G3, G4.

### Gap (R3)

**What is missing:** a proof, on the replay path, that the positions the replay
trades were decidable from data up to each bar. **What the system does today
in its absence:** it computes every position from the full series in one pass
(`_rule_signals` / `position_path`), labels the result "point-in-time", and
records it. A rule that reads `s[i+1]` would be replayed, recorded and
summarised exactly like an honest one. The only lookahead guard on the path
reads a string the caller supplies.

**What the mechanism does that the check does not require.** The check is
"a planted leak is rejected". The mechanism also:

- **proves each family once per CODE VERSION** (a fingerprint of the bytes of
  the module defining the rule), so an edit to a rule re-opens its proof;
- **cuts the aux inputs at the same bar**, so the families that read aux are
  proven, not passed over (G4);
- **records UNSEEN as distinct from PROVEN**: a family whose window held no
  decision bar has proved nothing, and is retried on the next cell instead of
  counting as clean (CL-58's own principle: *"a harness that cannot see
  leakage cannot guard it"*, `mc_cell_prediction.py:33`).

### Classification (step 6)

Not money, not a venue order, not the universe or compliance, not a §51/§46.3
amendment, not an append-only rewrite, not an external send. **The replay is
record-only** (`decides: False`, CL-721 "a" ratified, ledger 98402954), so a
refusal changes what the row RECORDS, never a verdict. The number of cuts K is
therefore not a number on a decision path. It is an engineering parameter of a
check, chosen by the simulation (Part 1's Simulation). **Not parked.**
Engineering's.

### Pre-mortem (step 7) — "it failed in a month: why?"

1. **It was too slow and someone thinned it to nothing.** bollinger_squeeze
   takes 105 s for 20 cuts (measured). Answer: the proof is computed once per
   (family, code fingerprint), not per cell, and is cached on a ledger.
2. **A data-dependent leak hid on the proving cell.** A rule that leaks only
   on gaps, or only on big moves, may show no moved bar on the one series it is
   proven on. Answer: the proof samples DECISION bars, not random ones
   (`rule_bench.decision_bars`). It records the series it was proven on. The
   simulation measures detection against a RARE leak, and K is set from that
   measurement, not chosen.
3. **The fingerprint missed an edit.** A rule's helper lives in another module.
   Answer: the fingerprint covers the module file of the rule function AND
   `scripts/run_specifications.py`; a station's arithmetic (`spec_ensemble`,
   `station_doors`, `averaged_position`) is proven by a test, not at runtime
   (below).
4. **Aux families read as PROVEN while unseen.** Answer: the UNSEEN state, and a
   cut of the aux inputs.
5. **The refusal broke the judge.** Answer: `replay_judged` never raises (its
   contract, `pit_replay.py:490`). A refusal is the block's state.

### Research (step 8), graded

The literature on snooping and replay is already graded and quoted in tree in
`research/R-CL57-59-pit-replay.md` §3 (Arnott, Harvey & Markowitz 2019; Bailey,
Borwein, López de Prado & Zhu 2017; White 2000; Nosek et al. 2018; Shumway 1997;
López de Prado; Masters 2020). It is cited here, not re-graded. What this part
leans on:

| Grade | Source | What it contributes here |
|---|---|---|
| A | Arnott, Harvey & Markowitz, JFDS 2019, Category #4, quoted at `R-CL57-59-pit-replay.md` §3: *"no true out-of-sample data exist; the only true out of sample is the live trading experience"* | **ARGUES THE OTHER WAY** against reading too much into this part. A lookahead proof makes a replay MECHANICALLY honest. It does not make it unseen information, and the block keeps `forward_evidence: False` (R-L02-2) |
| A | White, Econometrica 2000, quoted in the same table | the selection leak (G3) is data reuse, a different mechanism from a rule reading later bars. Supports keeping Part 2 separate |
| B (self-published; sells the book and its C++ code) | Masters 2020, *Permutation and Randomization Tests for Trading System Development* | the permutation test `timing_skill` runs. It tests timing against chance and **cannot detect lookahead**: a leaking rule shows GREAT timing. So `timing_skill` is not CL-58's lookahead plant, whatever the docstring at `pit_replay.py:58` says. It gets its caller as a REPORT, and the prefix proof is the plant |
| D | this tree's measurement (below) | the cost and the clean result that shape the design |

No external source was fetched for this part. The CL-59 four steps (Part 4)
fetch and quote their own sources, as Hussain asked.

### Reconciliation (step 9)

- **Code** (what runs): full-series signal computation on the replay path; a
  prefix check that exists and runs only at rule admission.
- **Vault** (what was ruled): CL-58 asks for two plants *"run on"* the replay.
  Addendum 581 built `timing_skill` as one of them.
- **Research** (what is known): permutation tests answer chance, not leakage
  (Masters' own framing). A prefix-invariance check is the direct test of a
  rule's causality.

**The disagreement, and why:** the vault's 581 counted `timing_skill` as a
lookahead plant. That was an **assumption the literature does not support**:
a leaking rule passes a permutation test more easily, not less. So one of
CL-58's two plants never tested lookahead at all. The reconciled design keeps
`timing_skill` as a REPORT (its caller is wired in this part) and makes the
prefix proof the lookahead plant.

### Measurement on our stores (step 10)

**Measured on this tree, 2026-11-17**, with
`C:\Users\info\AppData\Local\Temp\claude\...\scratchpad\t_causal2.py` (to be
persisted as `scripts/measure_f199_replay_causality.py` with its artifact,
by CL-60's rule). Synthetic 8,000-bar log-normal walk, seed 7.
`rule_bench.causal(rs.SINGLE[fam], s, rs.GRIDS[fam][1], max_cuts=20)` over
all 27 families with a grid:

- **moved 0 on all 27.** No shipped rule reads a later CLOSE on this walk.
- **cost of a 20-cut proof, per family:** median ~0.8 s; the tail is
  bollinger_squeeze 105.2 s, aux_trend 44.3 s, log_corridor 20.5 s,
  volume_spike 17.5 s, lead_lag 14.3 s, aux_extreme 13.9 s. One signal pass
  costs 0.001 s (ts_momentum) to 8.5 s (bollinger_squeeze).
- **five families had 0 decision bars**: dead_cat, intraday_momentum,
  low_vol_rank, nr7_close, vrp_timing. These read aux inputs or intraday
  structure a price walk does not supply. The check PASSED them by seeing
  nothing, which is the UNSEEN state above, measured.
- The live replay ledger holds **zero rows** (step 1). The live reservations
  store `data/trials/holdout_reservations.jsonl` holds 12 rows, all
  `reserved_on 2026-10-20`. The pool's REGISTERED trials run 2026-08 to
  2026-11 (113,201 rows, 963 instruments, 24 families). So every replay of an
  existing (instrument, family) reads WINDOW-CONTAMINATED: CL-59's finding,
  restated in today's numbers (Part 4).

### Simulation (step 13) — planned

`scripts/mc_f199_replay_lookahead.py`, with an `R24` literal: worlds of
random walks and drifted regimes, the real 27 families, and four leak plants
on the shipped `replay_judged` path:

- next-bar read;
- a series-end read (`s[-1]`);
- a full-series normalisation;
- a RARE leak: reads the next bar only when it moves more than 2 sigma.

Each plant must read RED (refused). Each honest twin must read GREEN
(replayed). K is set to the smallest value that catches the rare leak in every
world, on a fixed seed and a fresh one. It is then checked against the
scenarios the research covered.

### Break-test (step 14)

- **Reused holdout:** none. The proof reads no return.
- **Hindsight labels:** none.
- **Small N per cell:** the proof is per family, and UNSEEN is not PROVEN.
- **Uncounted trials:** none. A proof is not a look at performance.
- **Cost differences:** none. No cost is read.
- **A settled ruling it re-opens:** none. CL-721 "a" (record-only) stands, and
  R-L02-2 (never forward evidence) stands.
- **An existing module it duplicates:** `rule_bench.causal` is IMPORTED, not
  copied. The new code is the replay-path wrapper (aux cut, fingerprint,
  ledger, UNSEEN).

**Agreement:** the three legs agree that the rule-level leak is unproven on the
replay path and that a prefix check is the test for it: the code by its
full-series computation, the vault by CL-58's words, the research by the
permutation test's scope. **They DISAGREE on `timing_skill`**: addendum 581
counted it as a lookahead plant, and the research says it cannot be one. The
measurement adds what neither said: the shipped rules are clean on prices, and
five are unseen by a price-only check.

---

## Part 2 — `candidate_basis` derived, not declared (G3). To come.
## Part 3 — CL-58, SURVIVORSHIP: the point-in-time universe. To come.
## Part 4 — CL-59, SNOOPING: the four steps, one commit per step

### Step 1 — the frame, and each option broken ALONE (2026-11-17, session A1)

**What is already ruled, and is NOT re-asked (R2).** CL-59 raised two rulings
(`research/R-CL57-59-pit-replay.md` §7). **Ruling 2**, on whether a
contaminated replay counts as sizing evidence, is SETTLED by R-L02-2, RATIFIED
by Hussain (ledger 2e7ed7a7, quoted at `pit_replay.py:370-373`): *"a replay of
the window the strategy was selected on never counts as forward evidence for
sizing, even when ADMISSIBLE"*. R-L02-1 (1f14895b, the replay inside the judge)
and CL-721 "a" (98402954, record only until simulations show a decision should
read it) also stand. **What is open is ruling 1:** what the label
ADMISSIBLE must mean, that is, *when has a family "touched" a window?* Today
the label is read by no verdict (searched 2026-11-17: no reader of
`admissibility` outside `pit_replay.py`). It is the record a later gate would
read under CL-721 "a".

**Measured on the live stores (read-only, 2026-11-17),
`research/measure_f199_cl59_dates.py`, artifact
`artifacts/measure_f199_cl59/run_2026-11-17.json`:**

- The pool holds 6,968 (instrument, family) cells with a REGISTERED trial. **0 of
  6,968 carry a reservation.** The reservations store holds 12 rows on 5
  calibration instruments (AMD, BTC, EURUSD, SPY, XAUUSD; `reserved_on`
  2026-10-08 to 2026-10-20), and no pool cell is keyed on any of them. CL-721
  writes a reservation at a cell's first visit, but the running release
  (r20261111-b88fad4) predates it.
- **The two dates `admissibility` compares are on two different clocks.** The
  pool's `date`, which `first_look` reads as *"the date of the earliest
  registered trial"* (`pit_replay.py:143`), is the DATA's last bar:
  `cell_run_on = data_date if args.continuous else run_on`
  (`loop_background.py:5014`), and `Trial(... date=run_on ...)` (`:2237`). That
  is S8's rule, and correct for the pool. So the first look of log_corridor
  reads `"2022-01-24 03:00"` and ma_cross reads `"2022-01-16 20:00"`: the ends of
  vendor-stopped series, not looks in 2022. The calibration reservations carry
  wall dates. **R4 clause (a): a contradiction between two owners IS the
  finding.** Neither owner is wrong for its own purpose. Their comparison is.
- Each family's FIX date (the first commit carrying its grid key, git):
  the original families 2026-08-25, the widened ten 2026-08-27, lead_lag
  2026-08-27, low_vol_rank and vrp_timing 2026-10-13, rsi2_trend 2026-11-02,
  nr7_close and opex_week 2026-11-06. `config/family_conventions.yaml` holds no
  later version (`versions: {}`). The map is `shape-family-map-2` since
  2026-10-13 (`shape_family_map.py:105`). **First commit is a LOWER bound on
  the fix:** a later grid edit or a map rebinding fixes the family again.

**The options on the table.** Each is broken alone. Options formed from the
breaks belong to step 3.

| | option | where it breaks, measured or quoted |
|---|---|---|
| **O1** | AS BUILT: ADMISSIBLE iff a reservation exists and `reserved_on` <= the cell's first registered look (`pit_replay.py:137-164`) | **B1a, two clocks:** it compares a wall-dated reservation with a data-dated look (above). A stopped series' look is dated by its last bar, so a cell can read ADMISSIBLE or CONTAMINATED for reasons unrelated to order. **B1b, per cell only:** with CL-721's reservation at first visit, every NEW cell of an EXISTING family reads ADMISSIBLE, although the family was designed by sessions that had seen full histories of comparable series. That is exactly the selection CL-59 names (*"a selection at family level on the very window a replay would score"*), and O1 cannot see it. **B1c, carries nothing today:** 6,968 of 6,968 cells UNRESERVED |
| **O2** | O1, AND `reserved_on` <= the family's fix date and the map version's date (the two arguments `admissibility` accepts and is never given, `pit_replay.py:516`) | **B2a, constant label:** every reservation (earliest 2026-10-08) postdates the fix of 22 of 27 families (2026-08-25 and 08-27), so those families read CONTAMINATED for ever. A label that cannot vary records nothing. **B2b, order of records is not order of information:** a reservation fixes a BOUNDARY, it hides no bars. A designer who fixes a family after a reservation has still been able to read the reserved bars. Arnott, Harvey & Markowitz, Category #4 (quoted at `R-CL57-59-pit-replay.md` §3): *"Researchers have lived through the hold-out sample ... no true out-of-sample data exist"*. O2 makes the label stricter without making it true |
| **O3** | only bars AFTER the family's fix date count as unseen: the replay window, or the part of it a label calls ADMISSIBLE, starts after the fix | **B3a, small N:** from 2026-08-25 to 2026-11-17 is about 60 daily bars. At the record's 21.4 trades a strategy-year (`pit_replay.py:28-31`), that is about 5 trades a cell (derived from the record, not measured per cell), against the 30-trade floor. **B3b, it duplicates T1:** bars after the fix are what the forward paper record already trades. Its one gain is breadth (every judged cell, not only admitted ones), so it must be argued as breadth or dropped. **B3c, which fix:** the first commit is a lower bound. A grid edit, a convention version or a map rebinding after it means post-fix bars were partly seen by the redesign. The fix must be the LAST of these, and no store records it today except git |
| **O4** | no admissibility label at all: R-L02-2 already excludes every replay from sizing, so drop the label | **B4a, the information is lost where it will be needed:** CL-721 "a" rules record first and *"decide only once the owed simulations show it should"*. A later decision that reads replays needs the label then, and a label cannot be reconstructed after the fact from a look ledger that did not keep it. **B4b:** CL-59's own text asks for the order to be *"checked"*, not asserted. Dropping the label leaves "unseen" asserted for ever |

**What step 1 leaves standing.** No option survives whole. The breaks point at
three things a refined option must do. These are inputs to steps 2 and 3, not a
recommendation:

1. **Compare like with like.** Either both dates are data dates or both are
   wall dates. The look a family took at a window is better described by WHICH
   BARS it read (the data date of its look) than by when it ran.
2. **See the family level, not only the cell.** B1b is the defect CL-59 was
   raised for.
3. **Admit that the honest unseen span is short** (B3a). Report it as its own
   count, rather than either pretending the whole window is unseen (O1) or
   making the label constant (O2).

Step 2 researches each break, with sources fetched and quoted from full text.
Step 3 refines. Step 4 pre-registers and simulates. Nothing is built for CL-59
until he rules.

### Step 2 — research at the breaks, graded and quoted (2026-11-17, session A1)

The sources, every quote and its URL are in
**`research/R-F199-cl59-step2-sources.md`**. They were fetched and read this
session from extracted PDF text. Nothing was carried over unread. **Read in
full:** S1 (NBER working paper), S2, S3, S4 (NBER working paper), S5 (SSRN
working paper), S6, S8 (ECB working paper, decoded from a shifted font; the
restored glyphs are named in the file). **Abstract and introduction only:** S7.
One cross-check: S5's Category #4 sentence is word for word the one A2 read
independently in `R-CL57-59-pit-replay.md` §3.

| # | Source | Grade (interest named for B) |
|---|---|---|
| S1 | Lo & MacKinlay, RFS 1990 | A |
| S2 | Sullivan, Timmermann & White, JF 1999 | A (thanks a vendor for its "proprietary ~patent pending! Reality Check software") |
| S3 | McLean & Pontiff, JF 2016 | A |
| S4 | Harvey, Liu & Zhu, RFS 2016 | A |
| S5 | Arnott, Harvey & Markowitz, JFDS 2019 | B (a protocol from experience; Research Affiliates sells index and smart-beta licensing) |
| S6 | Gelman & Loken 2013, unpublished | C (argued by example; sells nothing) |
| S7 | Croushore & Stark, J. Econometrics 2001 | A (abstract and introduction only) |
| S8 | Inoue & Kilian, Econometric Reviews 2005 | A. **ARGUES THE OTHER WAY** |

The A grades mean "peer-reviewed; replication not re-checked this session".

**At each break:**

- **B1a, two clocks.** No source dates a look by the last bar it read. S7
  dates an information set by the calendar day it existed, and keeps the span
  of observations it held as a second attribute. Both clocks are kept, and
  neither replaces the other: *"For each vintage date, the observations are
  identical to those one would have seen in published sources at that
  time."* S1 and S4 compare the WALL date a hypothesis was fixed with when
  each observation became available. S1: *"decide today that size is an
  interesting characteristic, collect ten years of new data"*. S4: *"A real
  out-of-sample test needs data in the future."* **So the coherent comparison
  is a bar's MARKET time against the family's FIX time.** That is neither O1's
  reservation-against-look nor anything to do with when the replay ran
  (inference from S1, S4 and S7, flagged as such).
- **B1b, family-level selection.** All five sources that treat selection
  place it in the SEARCH, not in one cell. S2: *"Data-snooping need not be the
  consequence of a particular researcher's efforts. It can result from a subtle
  survivorship bias operating on the entire universe of technical trading
  rules"*. Its correction runs over the whole universe of 7,846 rules. S5 warns
  that the same span on a correlated market is not independent evidence. S1:
  *"5 percent tests ... may reject with probability one under the null"* with
  only a marginally correlated selection signal. **A per-cell label cannot see
  B1b. Confirmed.**
- **B2b, a boundary hides nothing.** S5, Category #4(a): *"Researchers have
  lived through the hold-out sample ... no true out-of-sample data exists"*.
  Category #4(b), on widening a model after seeing the hold-out: *"This is no
  longer an out-of-sample test. It is overfitting."* That describes the ten
  families widened on 2026-09-01 after four passes. S4: *"it is common to hold
  out some data. However, this is not genuine out-of-sample testing as all the
  data are observable to researchers."* S2 and S6 agree. **Four independent
  sources: the reserved last 25% of a history the designers saw is in-sample.
  Its place in record order does not change that. Confirmed.**
- **B3a, the short unseen span.** The sources that test a genuinely post-design
  span find decay. S2 on 1987-1996: *"scant evidence that technical trading
  rules were of any economic value"*. S3: *"Portfolio returns are 26% lower
  out-of-sample and 58% lower post-publication. The out-of-sample decline is an
  upper bound estimate of data mining effects."* Both treat the span as YEARS
  (ten in S1 and S2). S4: *"we often need years of data to do an out-of-sample
  test."* Our post-fix span is months. **Confirmed, and SHARPENED:** the
  post-fix span is the only clean one, and it is too short to carry an
  inference for years.

**Where the sources disagree.** This is what step 3 must use, not rank away.

1. **S8 against the whole direction.** *"results of in-sample tests of
   predictability will typically be more credible than results of
   out-of-sample tests"*, and *"Any out-of-sample analysis based on
   sample-splitting involves a loss of information and hence lower power in
   small samples."* It holds that both tests are accurate *"provided
   appropriate data-mining robust critical values are used"*. S4 (*"immediate
   guidance"* from multiple-testing hurdles) and S2 (the Reality Check over the
   universe) take the same side. **The remedy for B1b may be a correction over
   the whole search, not a cleaner window.**
2. **Is snooping a bias at all?** S1: *"it is not at all apparent that this
   phenomenon necessarily imparts a 'bias'"*. S6 is similar. S3 measures the
   size: decay is real, but *"We can reject the hypothesis that return
   predictability disappears entirely"*. On that average, a contaminated window
   OVERSTATES a strategy rather than inventing it.
3. **How clean is post-fix data?** S5: even new data is *"in sample in their
   own experience"*. S1 and S2 treat post-decision data as clean.

**Two experiments worth pre-registering (grade E), carried into step 3:**

- **E1 (from S3):** per family, the decay from the reserved window to the
  post-fix window. S8's low-power caution is stated before the run.
- **E2 (from S2):** a universe-level SPA over each family's whole grid on all
  instruments (`adaptive_apex/research/hansen_spa.py` exists, so it is S3's
  reuse). Count the cells where it disagrees with a per-cell ADMISSIBLE.

**What step 2 leaves for step 3.** Three of the four breaks are CONFIRMED by
A sources. B1a is answered by inference from A sources, not by a direct
quote. The opposing literature (S8, S4, S2) redirects part of the remedy,
from a window label toward a correction over the whole search. Step 3 must
therefore consider at least one option that is NOT a label: a family-level
multiple-testing reading, built on the existing SPA and trial counts.

### Step 3 — refine, and recommend BEFORE any simulation (2026-11-17, session A1)

**Three refined options**, each built from the breaks of steps 1 and 2:

| | refined option | what it takes from the breaks | where it can still break (for step 4 to test) |
|---|---|---|---|
| **R1** | **Two clocks, kept apart (S7's vintage form).** Split every replay window by each bar's MARKET time against the family's LAST FIX. That fix is the latest of: the first commit of its grid key, any later commit changing that family's grid, the effective date of any `config/family_conventions.yaml` version, and, for a spawned strategy, the date its map version took effect. Record `seen_bars` and `unseen_bars`, and the unseen span's own paper figures. ADMISSIBLE describes the UNSEEN span only. The reservation stays what it is, the BOUNDARY, and stops being read as evidence that anything was unseen | B1a: one comparison, a bar's market time against a wall fix time, as S1, S4 and S7 do. B1b: the fix is family-level, so a new cell of an old family is SEEN up to the family's fix (O1's hole). B2b: no claim that a reserved span was unseen. B3a: the short span is reported as a COUNT that grows each day, not a constant label (O2's hole) | (i) no store records the last fix today; it comes from git, and a fix git cannot see (a session's decision before any commit) makes the fix too late, never too early. (ii) Small N for months (B3a). Record-only, so it claims nothing. (iii) S5: even post-fix data is "in sample in their own experience" for markets the designers watch live. It is a floor on contamination, not a proof of none |
| **R2** | **A correction over the whole search, no label (E2; S2, S4, S8's side).** A universe-level SPA over each family's whole grid on all instruments' reserved windows, recorded beside the per-cell replay | B1b answered the way S2 corrects it. S8: in-sample evidence is credible with data-mining-robust critical values | It does not answer B2b, because the window is still one the designers saw. It is a NEW GATE-LEVEL READING: a bar a later decision reads, so it is a new number on a decision path, Hussain's under drill step 6, and not CL-59's. It risks duplicating per-cell KC4 SPA (`hansen_spa`) and `cross_rule_door`, so a duplicate check is owed first |
| **R3** | **R1, plus E1 pre-registered** (S3's decay design): per family, the decay of the replay's figures from the SEEN to the UNSEEN span, with its statistic and bar fixed before the unseen span holds data, and S8's low-power caution written in | Makes R1's short span useful as a measurement of how much the seen window overstates, which is S3's finding (26% average, an upper bound on data mining) asked of our own families | Low power for months (S8). E1 is a measurement, not a ruling. It is pre-registered so it cannot be fitted later |

**Recommendation, with its reason from steps 1-2: R3, that is R1 as the
meaning of ADMISSIBLE plus E1 pre-registered. R2 is surfaced as a separate
ask, not folded in.**

- **R1 is the only option no step-1 break survives against.** It removes the
  two-clock comparison (B1a), sees the family-level selection O1 missed
  (B1b), and claims no unseen span inside a window the designers saw (B2b,
  four sources). It reports the honest span as a growing count, not a dead
  label (B3a, O2's break).
- **E1 is added because S3 shows what the short span is FOR:** measuring decay
  from seen to unseen. That is exactly what a later gate under CL-721 "a"
  would need to know before reading a replay.
- **R2 is kept out of CL-59** because it is a new gate-level reading, a new
  number on a decision path (drill step 6, Hussain's). S8 and S4 argue for it
  seriously, so it goes to him as its own option with its argument, not as
  part of this answer.
- **Nothing settled is re-opened.** R-L02-2 stands: no replay is sizing
  evidence, ADMISSIBLE or not. CL-721 "a" stands: record only. R-L02-1
  stands. **No new number is introduced.** The fix date is derived from
  records (git, `family_conventions.yaml`, `shape_family_map.MAP_VERSION`), and
  E1's bar is pre-registered in step 4 before any data exists for it.
- **The existing modules it uses, not duplicates:** `pit_replay.admissibility`
  already takes `family_fixed_on` and `map_version` (`:137-139`) and is never
  given them. R1 gives it them and changes what they mean. `spawn.py` already
  records `binding.map_version` and `convention_cutoff` (`:294`).

**What step 4 must test (pre-registered before any code runs):** synthetic
worlds where a family is DESIGNED by choosing the best of K rules on each
world's history up to a fix date F, then replayed over a reserved window that
straddles F. For O1, O2 and R1, measure how biased the replay figure is in the
span each labels ADMISSIBLE, against the world's known truth. Also measure R1's
power at the unseen-span lengths we will actually have (60, 120, 250 bars). The
bar for "the label is honest" is fixed in the pre-registration, before the run.

### Step 4a — PRE-REGISTRATION (committed BEFORE `scripts/mc_f199_cl59_admissibility.py` exists)

**Script:** `scripts/mc_f199_cl59_admissibility.py`, with an `R24` literal.
**Seeds:** a fixed seed 20261117 and a fresh seed 20261118. Both are reported,
and a verdict must hold on both.

**Worlds.** 2,000 daily bars each, log-normal, daily sigma 0.012 (chosen a
priori: the order of an equity daily volatility; the label question does not
depend on it). Two world kinds, 200 worlds of each per seed:

- NULL: drift 0;
- EDGE: a trend regime in which ts_momentum has a true positive edge (drift
  0.0004 in alternating 250-bar up and down regimes).

The reserved window is the last 25% (bars 1500 to 1999), matching §46.9.

**Design (the selection CL-59 is about).** At fix bar F, a "designer" picks the
best of K = 12 ts_momentum lookbacks (20, 30, 40, 60, 80, 100, 126, 150, 189,
210, 230, 252) by Sharpe on bars [0, F). That is family-level selection on the
history up to F, the reserved window included. F = 2000 - U, for the unseen
lengths U in {60, 120, 250}. **Truth:** the chosen rule's Sharpe on a fresh
20,000-bar continuation of the same process (the world's known future).

**The replay figure** is the annualised Sharpe of the chosen rule's paper
returns, computed through the SHIPPED engine `pit_replay.replay_window` /
`step_paper` on the span each policy labels ADMISSIBLE, so the simulation runs
on the shipped path.

**Policies, each giving the span it labels ADMISSIBLE:**

- **O1:** the shipped `pit_replay.admissibility`, with the reservation written
  at the cell's first visit (CL-721), which is the design look. ADMISSIBLE =
  the whole reserved window.
- **O2:** O1 with `reserved_on` required to be at or before the family's fix.
  The reservation is written after the fix, as in the estate, so the span is
  empty.
- **R1:** bars after the family's LAST fix, that is [F, 2000).

**Pre-registered verdicts:**

- **V1, honesty.** A policy's label is HONEST iff, over EDGE and NULL worlds
  pooled, the mean of (replay Sharpe on its span) minus (truth) lies within
  +/- 0.10 annualised Sharpe, AND its 95% interval (mean +/- 1.96 standard
  errors) contains 0. The 0.10 is CHOSEN A PRIORI: one tenth of the 1.0 order
  of a passing cell's Sharpe (`R-CL57-59-pit-replay.md` §2's pass cells, +0.32
  to +1.21), small enough that a label passing it adds no material
  overstatement. An empty span is reported as **UNINFORMATIVE**, not honest.
- **Expected, written down so the run cannot move it:** O1 DISHONEST (biased
  upward, because selection was done on the window); O2 UNINFORMATIVE; R1
  HONEST at every U.
- **V2, power (reported, no bar):** for R1 at each U, the fraction of EDGE
  worlds whose unseen-span replay Sharpe is above 0, and the same fraction for
  NULL worlds.
- **V3, E1 sanity (reported, no bar):** the mean of (seen-span Sharpe minus
  unseen-span Sharpe) per world kind. It should be positive where selection
  happened, which is the decay S3 measures.

**Plants (each must read RED on the run):**

- **P1, a fix git cannot see:** a REDESIGN at F2 = F + U/2, re-picking the
  best lookback on data up to F2, while R1 is fed the FIRST fix F. R1's span
  then holds U/2 bars the redesign saw, and V1 must read DISHONEST. This is
  pre-mortem (i) of step 3: the case where R1's fix is too early.
- **P2, the two-clock O1:** O1 with a data-dated look on a vendor-stopped
  series (the look dated at the series' last bar, earlier than the wall-dated
  reservation). It must read CONTAMINATED for a reason that is not the order
  of design and window: the step-1 B1a defect, reproduced on the shipped
  `admissibility`.

**Green twin:** R1 with the last fix (F2) on the same P1 worlds reads HONEST.

**Scenario check after the run:** each break of steps 1 and 2 (B1a, B1b, B2b,
B3a) is checked against the worlds for whether it is represented. A break no
world represents is named as uncovered.

**Nothing in this pre-registration changes after the run.** Results are
appended as step 4b.

*Dated amendment, 2026-11-17, BEFORE any run (no result has been seen; the
script does not yet exist). Session A1, two changes:*

1. *~~200 worlds of each per seed~~ **2,500 worlds of each kind per seed.**
   DERIVED: one world's annualised Sharpe over a 60-bar span has a standard
   deviation of about sqrt(252/60) = 2.05. At 200 worlds the standard error
   (about 0.15) exceeds V1's own 0.10 bar, so V1 would read noise. At 5,000
   pooled worlds it is about 0.03.*
2. *The truth continuation is ~~20,000~~ **10,000** bars (a standard error per
   world of about sqrt(252/10000) = 0.16, averaged over 5,000 worlds). The
   figures on every span and on the truth use ONE fast implementation of the
   engine's convention: decide at the close of t-1, fill at the close of t,
   earn from t, charge the side cost on each change. **A new invariant I0
   checks it against the SHIPPED `pit_replay.replay_window` on the first 50
   worlds of each seed: the Sharpe must agree within 1e-6, or the run STOPS and
   reports.** That keeps the simulation on the shipped path at the cost of
   5,000 shipped replays a seed (measured: 0.07 s for 5,000 bars).*

### Step 4b — RESULT (appended after the run; 4a was committed in 679cd7e3 and the script in ab793e80 before it)

Artifacts: `artifacts/mc_f199_cl59_admissibility/run_2026-11-17_seed20261117.json` and
`..._seed20261118.json`. 2,500 worlds of each kind per seed. **I0 OK on both seeds** (50 checks,
max |diff| 6.6e-15 and 1.0e-14 against the shipped `replay_window`).

**V1: mean bias of the ADMISSIBLE-span Sharpe against the truth, annualised (standard error in brackets):**

| policy @ U | seed 20261117 | seed 20261118 | verdict on both |
|---|---|---|---|
| O1 @ 60 | +0.185 (0.010) DISHONEST | +0.174 (0.010) DISHONEST | **DISHONEST, as expected** |
| O1 @ 120 | +0.149 (0.010) DISHONEST | +0.141 (0.010) DISHONEST | **DISHONEST, as expected** |
| O1 @ 250 | +0.078 (0.010) DISHONEST | +0.072 (0.011) DISHONEST | **DISHONEST, as expected** (within the 0.10 but the interval excludes 0) |
| O2 @ all | empty span | empty span | **UNINFORMATIVE, as expected** |
| R1 @ 60 | −0.150 (0.033) DISHONEST | −0.120 (0.034) DISHONEST | **DISHONEST, NOT as expected** |
| R1 @ 120 | −0.058 (0.024) DISHONEST | −0.031 (0.024) HONEST | **SPLIT across seeds** |
| R1 @ 250 | +0.034 (0.016) DISHONEST | +0.042 (0.016) DISHONEST | **DISHONEST, NOT as expected** (within the 0.10 but the interval excludes 0) |

**Plants.**

- **P2: RED on both seeds, as pre-registered.** The shipped `admissibility` reads
  WINDOW-CONTAMINATED for a reservation written BEFORE the design, because the look is
  data-dated. B1a is reproduced on the shipped code.
- **P1 (R1 fed the first fix): RED at U = 120 and 250 on both seeds (+0.11 to +0.19), but GREEN at
  U = 60 on both (+0.009, +0.034).** At U = 60 the redesign falls 30 bars after F, and a 30-bar
  difference in the design history rarely changes the chosen lookback, so the plant barely moves
  the span. **The plant is insensitive at U = 60. Named, not re-run.**
- **P1's green twin (R1 fed the last fix): NOT green.** It has the same negative bias as R1
  (−0.22 / −0.14 at 60, −0.15 / −0.12 at 120, −0.05 / −0.02 at 250).

**V2, power (fraction with the unseen-span Sharpe above 0), EDGE against NULL:** at 60 bars,
0.50 / 0.52 against 0.44 / 0.43; at 120 bars, 0.55 / 0.56 against 0.43 / 0.43; at 250 bars,
0.60 / 0.61 against 0.42 / 0.43. A post-fix span of months separates an edge from none by
**about 7 to 19 points.** S4's "years" is borne out.

**V3, seen minus unseen:** EDGE −0.46 / −0.50, NULL +0.36 / +0.39. The EDGE sign is the
OPPOSITE of the decay expected. Read in the worlds: the EDGE drift alternates in 250-bar regimes
counted from bar 0, so the seen and unseen spans sit in different regimes by construction. **V3 is
an artefact of the world design, not evidence about decay, and is not used.**

**Against the pre-registration, plainly:**

1. **O1 is confirmed DISHONEST**, biased UPWARD by the selection CL-59 names (+0.07 to +0.19),
   on both seeds and every span. This is the robust result.
2. **O2 is confirmed UNINFORMATIVE.**
3. **R1 is NOT confirmed honest.** It fails V1 at 60 and 250 on both seeds and splits at 120. Its
   bias is the opposite sign of O1's: NEGATIVE at short spans (−0.12 to −0.15 at 60), crossing
   zero near 120, and small and positive at 250 (+0.03 to +0.04). R1 removes the upward selection
   bias, but its short-span figure is not unbiased against the long-run truth.
4. **A hypothesis for R1's sign, NOT tested (post hoc, labelled as such):** each R1 span starts
   FLAT and pays an entry cost the long-run truth amortises over 10,000 bars. And a span whose rule
   never trades has no Sharpe and is dropped (n falls from 5,000 to between 3,932 and 4,874), which
   is a selection on the outcome. Both are properties of a SHORT replay figure, not of the label
   rule. **They are untested here, and the verdict stands as read.**

**What the result changes in step 3's recommendation:**

- **R3 stands on DIRECTION:** O1 overstates and R1 does not.
- **It does NOT stand on the pre-registered honesty bar.** An R1 figure on a span of months is
  biased low and has little power (V2).
- R1's label is therefore only usable with its span length and its never-traded count recorded
  beside it, and with no reading of the figure below a span set by a measurement that does not
  exist yet. That measurement (a like-for-like truth: the same span length, also started flat)
  would need its own pre-registration. It is NOT run in this act, by the rule that nothing about
  the check moves to fit the result.

**Scenario check.**

- B1a: represented (P2).
- B1b: represented (design across lookbacks on the history up to F, family level).
- B2b: represented (O1, and O2's empty span).
- B3a: represented (U at 60, 120 and 250; V2).
- **Not represented, named:** several instruments per family (the worlds have one instrument
  each), and a vendor-stopped series inside a replay window.
