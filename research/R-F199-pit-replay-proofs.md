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

---

## Part 3 — CL-58, SURVIVORSHIP: the point-in-time universe (written 2026-11-18, session A1)

*This part answers the "To come" heading above. It is appended rather than inserted, so the parts
already committed keep their bytes.*

### Route (R4, the seven steps, stopped where answered)

**The claim, with its file and quote.** CL-58 (vault `05-build/open-items.md:656`) says *"the
point-in-time universe half (F04/F05) is not built, so a replay today still trades names it could
not have known would survive"*. `pit_replay.py:84` says the same of itself: *"NOT DONE HERE,
NAMED: the universe half"*.

1. **Our own cached data**, measured 2026-11-18 on the live tree.
   - `data/prospecting/universe_u-*.json`: **79 snapshots and 0 observations with any status
     other than `listed`**. The newest, `universe_u-2026-11-18.json`, has 1,205 nodes: crypto 556,
     equity 549, forex 79, commodity 21. By venue, kraken has 556 and ibkr 649.
   - `data/trials/holdout_reservations.jsonl`: each holdout is the most recent 25% or more of the
     span and ends at the series end. Examples: AMD from 2017-06-26, SPY from 2018-05-02, BTC from
     2022-08-21. **Every replay window ends at the last bar of a name that is listed today.** Every
     replay is therefore conditioned on survival through its whole window.
   - `artifacts/breadth_pit_cache`, CL-481's store: 802 names, EODHD adjusted closes from
     2010-01-04 to 2026-08-21, departed names included. Of the S&P roster on 2014-01-02, 499 are
     priced, and **97 have series that end before 2026**. The same count is 81 of 503 for the 2016
     roster, 62 of 503 for 2018 and 45 of 503 for 2020.
   - So the bias's inputs exist on our own store. Its SIZE for a timing family has never been
     measured; CL-481 measured the HOLD route only.
2. **The failing thing's own docstring.** `pit_replay.py:84` declares the half open and names
   F04/F05. `prospecting/departures.py` (F04) says *"Today it cannot [leave], and the data cannot
   tell you which"*. `data_vendors/delisted_join.py` (F05) is the join, and it has no replay caller.
3. **The provenance and its scope.** `research/hold_selection.py` (CL-481) is the estate's
   survivorship label. It reads POINT_IN_TIME only when the instrument was in the universe on or
   before its holdout began, and HINDSIGHT otherwise. **Its scope is hold verdicts.** Its callers
   are `premium_stage.py:144` and `forward_holds.py:167`; neither the timing judge nor
   `replay_judged` calls it. By its own rule every timing replay would read HINDSIGHT, because the
   first universe record is dated 2026-09-01 and every holdout began years before that.
4. **Who consumes the value.** The replay block is `decides: False` (CL-721 "a"). But the judge's
   own holdout verdict reads the SAME survivor-conditioned bars (`series[dev_end_i:]`,
   `loop_background.py:2490`). **The bias is not the replay's alone. It is in every timing pass
   the judge writes**, which reaches further than the row CL-58 wrote.
5. **The store that records what happened.** The departure path has never executed: all 79
   snapshots are `listed`.
6. **The ledger.** CL-481 measured the hold route on this cache
   (`research/R-CL481-hold-selection.md` §3).
   - Backward: NOW − PIT nomination +15.0 points, CI [+9.0, +20.6]; the final pass is NOT MATERIAL.
   - Forward: an inflation of +0.195 over five years at δ = −0.30, CI [−0.024, +0.413].
   - The breadth series (`sp500_breadth_daily_pit.csv.provenance.json`) measured the bias as
     directional and small.
   - **No ledger entry measures a TIMING family.**
7. **External research:** see Research below.

**Answered: the claim SURVIVES under clause (b).** No step returns a mechanism that prices,
labels or bounds survivorship on a timing replay. Under clause (c), *"not built"* explains why no
measurement exists; it does not tell us how big the bias is.

### Check what exists (S3)

`capability_inventory --check` returned 21 modules for survivorship, 10 for delisted, 32 for
membership and 3 for point-in-time universe. Those that bear on this:

| module | what it already does | used here as |
|---|---|---|
| `data_vendors/index_membership.py` | gives the S&P roster on any date since 2011, keeping departed names | the PIT roster (US large caps only) |
| `data_vendors/delisted_join.py` | fetches departed names' bars with outcome SERVED, NOT_FETCHED, VENDOR_GAP or OUT_OF_WINDOW | the price join for departed members |
| `prospecting/departures.py` | derives listed/delisted from the venue's own listing | the universe half's live seam (never executed) |
| `research/hold_selection.py` | labels POINT_IN_TIME or HINDSIGHT from the admission date against the holdout date | the per-row label, to REUSE rather than rebuild |
| `scripts/rebuild_breadth_pit.py` | `load_prices()` and `membership()` over the cache, offline | the measurement's loaders |
| `scripts/mc_f199_cl59_admissibility.py` `fast_sharpe` | the paper engine's convention, I0 to 6.3e-15 | the measurement's engine, re-checked by I0 |

**Nothing exists for crypto.** No module holds a point-in-time Kraken listing roster or a source of
dead-coin prices. A grep of `adaptive_apex/`, `scripts/` and `research/` for
`kraken.*delist|delist.*kraken|dead coin|coinopsy` found only a compiled `.pyc`. Its source,
`expect_delisting`, is EODHD equities only (`eodhd_adapter.py:152`). This is an absence claim, and
the search behind it is on record.

### Differential (step 4)

| candidate gap | evidence that separates it |
|---|---|
| G1 **A label is missing**: the replay does not SAY it is survivor-conditioned | `hold_selection` exists and is not called on the timing path. Every replay would read HINDSIGHT, which is true but has no size. |
| G2 **A measurement is missing**: nobody knows the inflation for a timing family, so nobody can tell whether a label is enough | CL-481 measured the hold route only. A timing rule can exit a declining name before it dies, so the hold figure does not transfer. Sign and size are E-grade (below). |
| G3 **A companion is missing**: the family's replay population leaves out the departed members | buildable for US equities, where the roster and the join exist; not for crypto, which has no roster |
| G4 **The universe store never departs anything** (F04's live seam) | true, but it belongs to the prospecting track, and it cannot help a window that started before 2026-09-01 |

**G2 comes first, because it decides between G1 and G3.**
- If the inflation is below materiality, G1 (the label, reusing `hold_selection`, with the
  measured bound) closes the half honestly.
- If it is material, G3 is owed for the families where it is, and crypto stays declared.
- G4 is real but not this row's: it governs windows that start after the universe began
  recording, and no replay window does.

### Gap (R3)

**What is missing.** A measured bound on how far survivorship inflates a TIMING replay, by family,
on real point-in-time data. Also missing is a mechanism on the replay that carries that bound:
either the label with the bound, or a departed-member companion where the bound is material.

**What the system does today without it.** Every replay and every timing holdout is computed on
today's listed names only, and nothing on the row says so.

### Classification (step 6)

- **The measurement is research.** It involves no money, venue, universe or compliance act, and
  puts no new number in a decision path, because the replay is record-only.
- **The build that follows is inside the interval.** It writes a field onto a record-only block
  and decides nothing.
- **What would leave the interval, flagged now:** using the measured inflation to discount or
  refuse a JUDGE pass, which is the holdout verdict. That is a new number in a decision path and
  goes to Hussain.

### Pre-mortem (step 7): "it failed in a month. Why?"

1. **The S&P large-cap roster understates the bias of our real universe.** That universe is 549
   equities, many non-US, plus 556 Kraken coins, and Ammann et al. put the crypto bias in small
   coins (0.93% value-weighted against 62.19% equal-weighted). **Answer:** the result is stated as
   a bound for US large caps, and crypto as UNMEASURED with the E-grade direction. Under clause
   (c), UNMEASURED is never read as zero.
2. **δ decides the answer.** **Answer:** report δ ∈ {0, −0.30, −1.0} and decide at −0.30
   (Shumway, A). Say where the verdict flips across the bounds: mergers (δ ≈ 0 or positive) and
   failures cannot be told apart on this cache.
3. **An index removal is read as a death.** **Answer:** survival means the series runs to the data
   end (still trading), not that the name is still in the S&P. That is the condition our universe
   actually applies.
4. **The defaults are not the judged candidates.** **Answer:** use each family's GRIDS candidate
   (its primary-sourced default, `run_specifications.py:1610`), chosen on no data. The result is
   stated as being about the family's rule shape, not about a judged station.
5. **A departed name with a short life gives a noisy Sharpe.** **Answer:** add a second statistic,
   the window's net return, which takes every name. Sharpe needs at least 20 window bars, and the
   count excluded is reported.

### Research (step 8), graded

The sources come from the 2026-11-18 research leg (abstracts) plus the estate's notes (full text).
The grade is of the external SOURCE.

| G | source | finding, quoted | scope, and what it does not cover |
|---|---|---|---|
| A | Brown, Goetzmann, Ibbotson & Ross 1992, *RFS* 5(4) | *"this relationship gives rise to the appearance of predictability"* in a sample *"truncated by survivorship"* | Mutual funds. It gives the mechanism, not a size for timing rules. |
| A | Carhart, Carpenter, Lynch & Musto 2002, *RFS* 15(5) | *"the annual bias increases from 0.07% for 1-year samples to 1% for samples longer than 15 years"* | Funds, mean return. **Argues SMALL for short samples.** Our windows run 4 to 9 years, in the middle of that range. |
| A | Shumway 1997, *JF* 52(1), full text in R-CL481 | *"omitted delisting returns that average about -30 percent"* (p.340) | NYSE/AMEX performance delistings. The basis for δ. |
| A | Shumway & Warther 1999, *JF* 54(6) | *"a corrected return of −55 percent"*; the Nasdaq size effect disappears after correction | Nasdaq, cross-section. Shows the bias can create an effect. |
| A | Bessembinder 2018, *JFE*, in R-CL481 | survival alone raises the share of stocks beating bills from 42.6% to 60.1% | CRSP lifetimes, buy-and-hold, not timing |
| not on the scale | Ammann, Burdorf, Liebi & Stöckl 2022, a working paper, not refereed. The estate's notes disagree: R-CL34 grades it A, R-CL733-1 grades it B. The repository marks it not refereed, so it is NOT A. | *"an annualized survivorship bias of 0.93% (62.19%)"*, value-weighted (equal-weighted) | 3,904 coins, 2014-2021. Portfolios, not single-coin timing. **Argues SMALL when value-weighted.** |
| B | Wealth-Lab blog, 2022. Quantacula LLC sells Wealth-Lab and its delisted-inclusive datasets, which is the product the test favours. | RSI-14 rule: +1,438% on today's Nasdaq 100 against −17.19% on point-in-time members | A timing rule close to our `rsi_reversion`, but on a rotating basket and run once. **It shapes H2; nothing is decided on it.** |
| E | how much a single-instrument long/flat timing Sharpe is inflated over a 5-year window, by family | no source measures it | pre-registered below (3a) |

**The sources that argue the other way** are Carhart et al. (short samples) and Ammann et al.
(value-weighted). Both say the bias sits in long samples and small names. Ours are large caps over
5 years, so **a small result is live, and the pre-registration must be able to show it.**

### Reconciliation (step 9)

- **Code** (what runs): every replay and every timing holdout is on today's listed names, and no
  field says so.
- **Vault** (what was ruled): CL-58 names the universe half as part of the double-check, and
  CL-481's label stands for holds.
- **Research** (what is known): the bias is real and directional, grows with sample length, and
  sits in the names that died.

The disagreement is that the vault treats the universe half as a BUILD (wire F04/F05), while the
research says its SIZE depends on family and asset class. **Why: an unbuilt intent that nobody
sized.** F04/F05 were built for breadth and for the universe, never sized for a timing replay. The
reconciled order is therefore:
1. measure (3a);
2. build the label with its bound, or the companion;
3. declare crypto.

### Step 3a — PRE-REGISTRATION of the measurement (committed BEFORE `research/measure_f199_cl58_survivorship.py` exists)

**Question.** On real point-in-time S&P data, does conditioning on *still trading today* inflate a
long/flat timing family's replay figure? By how much? Is the inflation larger for reversion than
for trend?

**Data.** `artifacts/breadth_pit_cache`, read through `scripts/rebuild_breadth_pit.py`
(`load_prices`, `membership`), read-only. The only thing written is the artifact folder
`artifacts/f199_cl58_survivorship/`.

**Families and candidates** (derived from data and primary-sourced; nothing chosen on results).
- The six price-only families with the most trials in `data/trials/kc4_pool.jsonl` (census
  2026-11-18, 230,651 rows): stretch_reversion (34,500), breakout (25,342), ma_cross (24,126),
  rsi_reversion (24,107), ma_crossover (13,178), ts_momentum (11,916).
- Each runs at its GRIDS candidate (`run_specifications.py:1610`, the family's own default)
  through `rs.SINGLE`.
- REVERSION = {stretch_reversion, rsi_reversion}; TREND = the other four.

**Dates and window.** T ∈ {2014-01-02, 2016-01-04, 2018-01-02, 2020-01-02}, and the window runs
from T to T+5 years. These are CL-481's forward dates and length. They were chosen a priori there
and are reused so the two results compare and no new choice is made. Positions are computed from
2010 onward, so the 252-bar warmup is complete before T.

**Arms, for each T.**
- **PIT:** the S&P roster on T (`members_on`), every priced member.
- **ALIVE:** the PIT members whose series runs to the data end (ending on or after 2026-08-01).
  This is the selection our universe applies: listed today.
- **NOW:** today's roster (`_current`) applied backward, the names priced at T.

**Departures.** A name whose series ends inside its window is DEPARTED. If the rule holds it at its
last bar, that bar's return is multiplied by (1 + δ). δ takes the values 0, −0.30 and −1.0. The
DECISION δ is −0.30 (Shumway 1997, A, cited).

**Engine.** The convention of `fast_sharpe`, copied from `scripts/mc_f199_cl59_admissibility.py`.
- **Side cost: 0.001 per side**, chosen a priori as the order of a liquid US large cap's registry
  spread plus commission. Every arm uses the same figure, so a difference between arms does not
  depend on it.
- **Invariant I0:** on the first 20 PIT names at T = 2014, the engine's Sharpe at δ = 0 must match
  the SHIPPED `pit_replay.replay_window` to 1e-6. If I0 fails, nothing is read.

**Statistics, for each family and T.**
- **S1:** the mean annualised Sharpe over names with at least 20 window bars; the count excluded is
  reported.
- **S2:** the mean window net return over every name.
- **Inflation:** ALIVE − PIT is the primary, because it is our universe's condition. NOW − PIT is
  the secondary.
- Results are pooled over the four T. The 95% CI comes from 5,000 bootstrap draws resampling names
  within each T, seed 20261118.

**Materiality bar, chosen a priori and stated now: an S1 inflation of at least 0.10 annualised
Sharpe.** Reasoning: 0.10 is the low end of the bias this cluster already called dishonest (CL-59's
O1, +0.07 to +0.19, step 4b). A survivorship bias at least that large is as big as one we already
refuse. CL-481's 5-year excess floor is also 0.10; that is a coincidence of value on a different
statistic, and it is noted as such.

**Hypotheses and readings.**
- **H1, per family.** MATERIAL if the pooled ALIVE − PIT S1 inflation at δ = −0.30 is at least 0.10
  and its CI excludes 0. NOT MATERIAL if the CI's upper end is below 0.10. NOT INFORMATIVE
  otherwise. The same reading is shown at δ = 0 and δ = −1.0, flagged wherever it flips.
- **H2, direction** (E-grade, shaped by the B source). The mean inflation of REVERSION exceeds that
  of TREND. SUPPORTED if the pooled CI of the difference excludes 0 on the positive side; REVERSED
  if it excludes 0 on the negative side; NOT SHOWN otherwise.

**What each reading decides, fixed now.**
- **Any family MATERIAL:** the build adds a departed-member companion to that family's replays for
  US equities (G3), and puts the label (G1) on every replay.
- **No family MATERIAL, every family NOT MATERIAL:** the label alone (G1), carrying the measured
  bound.
- **NOT INFORMATIVE anywhere:** the label with the bound, and that family's figure is stated as not
  shown.
- **In every case:** crypto is declared UNMEASURED, because it has no roster and no dead-coin source
  (clause (c)). The label reads `HINDSIGHT, magnitude unmeasured` for crypto.

**Not represented, named:** non-US equities, small caps, crypto, the judged stations (the defaults
are untuned), and long/short families (all six are long/flat).

### Step 3b — RESULT (appended after the run; 3a committed in a9173084 and the script in af8d0cd3 before it)

**Run.** `py -3.14 research/measure_f199_cl58_survivorship.py --out
artifacts/f199_cl58_survivorship/run1.json`, 2026-11-18, seed 20261118, 5,000 bootstrap draws.

**Invariant I0: OK.** The maximum absolute difference was 3.0e-15 against the shipped
`pit_replay.replay_window`, over 19 names.

**Arms, per T:**

| T | PIT | ALIVE | NOW | departed in window |
|---|---|---|---|---|
| 2014-01-02 | 476 | 382 | 452 | 40 |
| 2016-01-04 | 486 | 408 | 462 | 42 |
| 2018-01-02 | 497 | 433 | 471 | 39 |
| 2020-01-02 | 502 | 453 | 480 | 36 |

**S1, annualised Sharpe, pooled over the four T, at decision δ = −0.30:**

| family | PIT | ALIVE − PIT [95% CI] | H1 (pre-registered, on ALIVE) | NOW − PIT [95% CI] (secondary) |
|---|---|---|---|---|
| stretch_reversion | +0.204 | +0.015 [+0.004, +0.026] | NOT MATERIAL | +0.061 [+0.038, +0.082] |
| breakout | +0.074 | +0.041 [+0.030, +0.053] | NOT MATERIAL | **+0.127 [+0.100, +0.156]** |
| ma_cross | +0.171 | +0.052 [+0.040, +0.065] | NOT MATERIAL | **+0.144 [+0.116, +0.172]** |
| rsi_reversion | +0.328 | +0.023 [+0.012, +0.033] | NOT MATERIAL | +0.078 [+0.054, +0.100] |
| ma_crossover | +0.174 | +0.053 [+0.042, +0.064] | NOT MATERIAL | **+0.139 [+0.112, +0.166]** |
| ts_momentum | +0.154 | +0.052 [+0.041, +0.063] | NOT MATERIAL | **+0.150 [+0.122, +0.178]** |

- **Across δ, H1 stays NOT MATERIAL for every family at δ = 0, −0.30 and −1.0. It does not flip.**
  At δ = 0, ALIVE − PIT is about zero for the four trend families (+0.001 to +0.006, every CI
  spanning 0). **So the ALIVE inflation is almost entirely the delisting haircut.** A long/flat
  rule that is flat when a name dies loses nothing to its death.
- **H2: REVERSED** at δ = −0.30. Reversion minus trend is −0.031, CI [−0.044, −0.019]. It is
  REVERSED at δ = −1.0 (−0.045) and NOT SHOWN at δ = 0. **Trend families are inflated MORE than
  reversion families, not less.** The B-graded source's reversion example did not predict our
  direction, and nothing was decided on it.
- **S2** (window net return, every name) agrees in sign throughout. On NOW − PIT it runs from
  +0.084 (stretch_reversion) to +0.268 (ts_momentum) over five years.

**The pre-registered reading, as fixed in 3a:** no family is MATERIAL and every family is NOT
MATERIAL, so the decision is **the label alone (G1), carrying the measured bound.**

### Step 3b, continued — THE PREMISE WAS WRONG, and the correction (found after the run, marked post-hoc)

3a stated that ALIVE *"is the selection our universe applies: listed today"*, and pre-mortem item 3
repeated it. **For equities that is false.** `prospecting/catalogue_discovery.py`, its docstring:
*"EQUITIES — candidates from the certified-index holdings SNAPSHOT
(data/cache/catalogue_spus.json, verification-dated): membership in a board-screened index IS the
screen"*. CL-481 also notes that the hand universe is fifty equities *"screened on 2026-08-30"*.

So the estate's equity universe is **today's index membership applied backward. That is the NOW
arm, not ALIVE.** NOW selects on survival AND on having been promoted into today's index, which
means on success.

- **The step that was skipped:** R4 step 4 asks who consumes the value, and its mirror asks who
  PRODUCES the universe. The producer, `catalogue_discovery`, was not read before 3a named the
  primary arm. Recorded for drill step 23.
- **What is NOT done about it:** no bar, arm or criterion is moved. The pre-registered primary
  stays ALIVE, and its reading stands: NOT MATERIAL.
- **What the secondary arm shows, as measured** (pre-registered as secondary, with its CI computed
  by the pre-registered bootstrap): read through H1's own rule, breakout, ma_cross, ma_crossover
  and ts_momentum would read **MATERIAL**. Each has a NOW − PIT point at or above 0.10 with a CI
  lower end at or above 0.100. stretch_reversion and rsi_reversion would read NOT MATERIAL. At
  δ = 0, ts_momentum reads +0.101 [+0.072, +0.130] (NOT INFORMATIVE), and the other trend families
  read +0.087 to +0.094.
- **The scope of that reading:** NOW here is the current S&P 500 roster. Our snapshot is a
  certified (screened) index's holdings, a subset of the large-cap market, so it is the same KIND
  of selection but not the same list. Non-US members are not represented.

**What this means for the build (the provisional default, S10), and what goes to Hussain.**
- The pre-registered decision is G1, the label with the bound. **Its premise is refuted.** The
  pre-registered rule keyed the companion (G3) to the arm that matches our selection, and that arm
  turned out to be NOW.
- I do NOT resolve this alone. Choosing between "the label, carrying both bounds (ALIVE: about
  0.02-0.05; NOW: about 0.06-0.15)" and "the label plus a PIT companion for the trend families on
  US equities" is a choice the pre-registration did not anticipate. It goes to Hussain through
  amos-assistant, with a recommendation:
  - **G1 now, record-only:** each replay names its selection, `NOW (index membership today)` for
    equities, and carries the measured NOW − PIT bound for its family.
  - **G3 for the four trend families on US equities**, built once its claim is granted.
  - **Crypto declared UNMEASURED.**
- The replay is record-only either way (CL-721 "a"). The ruling-sized question is the one already
  flagged in the Classification: **the JUDGE's own holdout reads the same NOW-selected bars, and
  its trend passes are inflated by about 0.13-0.15 Sharpe on this measurement.** Discounting or
  refusing a judge pass on that basis is a new number in a decision path, and it is Hussain's.

**The honest limits.**
- One dataset (US large caps, 2014-2025 windows), and the defaults rather than judged stations.
- "Departed" means the series ends early, so mergers and failures are pooled; δ spans both.
- NOW − PIT bootstraps NOW independently of PIT, so its CI ignores the overlap between the two
  rosters. That makes it conservative in width but not in sign.
- The NOW arm is a proxy for the certified snapshot, not the snapshot itself.

### Step 3c — RULED, and the build design (2026-11-18, session A1)

*Dated note, 2026-11-18 (session A1) — CL-58 survivorship RULED.* Hussain ruled option (b),
*"recommendation taken for f87-1,58,722,737-h1"*, relayed by amos-assistant in ledger note abc46336
(under addendum 1299). Each replay row carries its selection label and its family's measured bound.
Beside it, for the four trend families on US equities, sits a point-in-time COMPANION replay over the
index members at window start, including those later delisted or removed (`index_membership`,
`delisted_join`). Build the label (a) first, in the same build, record-only under CL-721 "a". The
judge-holdout discount is NOT ruled and is not opened. `record_ruling.py --addendum 1299` refuses,
because the note's head does not name CL-58. The ruling therefore binds through this build's own
addendum, whose RULINGS line names CL-58. The build waits on the F199 claim, which is still blocked by
CL-59.

**Design, before any code (drill step 17), each part reusing what exists.**

1. **The label (a), in `replay_judged`'s block, always written:**
   - `selection`: `INDEX_TODAY` for an equity admitted through `catalogue_discovery` (certified-index
     snapshot), `LISTED_TODAY` for crypto (Kraken listing feed), and `HAND` for the hand file. It is
     read from the instrument's asset class and its universe record, not declared by the caller.
   - `selection_reading`: `hold_selection.classify(instrument, window_start)`, reused. It reads
     HINDSIGHT on every replay today, by its own rule.
   - `survivorship_bound`: the family's measured inflation from `artifacts/f199_cl58_survivorship/run1.json`.
     It is NOW − PIT for `INDEX_TODAY` and ALIVE − PIT for `LISTED_TODAY` equities, at δ = −0.30, with
     the CI, the artifact path, and the commit that produced it. It reads `None` with the reason
     *"unmeasured: no point-in-time roster"* for crypto and for a family the measurement did not run.
     This is clause (c): an unmeasured bound is never a zero.
   - A pinned constant table derived from the artifact, not read at run time. A test re-derives it
     from the committed artifact, so the two cannot drift.
2. **The companion (b), for `breakout`, `ma_cross`, `ma_crossover` and `ts_momentum` on a US equity:**
   - **Its key is (family, the candidate's params, window_start, window_end), not the instrument.**
     The point-in-time population figure is the same for every US name judged on one window, so it is
     computed once per key and read by every row that shares it. That keeps the creation loop from
     replaying about 500 names per judged row.
   - Roster: `index_membership.SP500Membership.members_on(window_start)`. The S&P 500 stands in for
     the certified index, and the row says so: there is no point-in-time roster of the certified index.
   - Prices: the members' bars through `delisted_join.join(...)`. A departed member is SERVED to its
     last bar, a VENDOR_GAP is counted and named, and nothing is silently narrowed
     (`assert_not_narrowed` is reported, not raised, because the companion is a record).
   - Engine: the shipped `replay_window` per member. The block carries the population's mean
     Sharpe, the count of members and of departures, and the δ = −0.30 haircut on a departed member
     held at its last bar, the same as 3a.
   - Store: an append-only companion ledger beside the replay ledger, keyed as above, with one look
     per key. It is never a decision-time store (`_refuse_decision_time_store`).
   - Never raises. A missing roster or a failed fetch is the block's `state`, as in `replay_judged`.
3. **What the mechanism does that the check does not require (R3):**
   - it labels EVERY replay with its selection, crypto included, rather than only trend equities;
   - it carries the bound's provenance (artifact and commit) so a reader can recompute it;
   - it names the proxy (S&P for the certified index) on the row;
   - its key is shared, so a later judge-holdout question, which stays unruled, can read the same
     population figure without a second computation.

**Pre-mortem, specific to this build.**
- **The data source goes stale.** The live run needs window-start rosters and bars to TODAY, and
  `artifacts/breadth_pit_cache` ends 2026-08-21. So the companion's fetch path is the vendor's,
  through `delisted_join`'s seam, under the loop's existing vendor budget. Where the budget refuses,
  the state is `deferred`, never a narrowed population.
- **A replay window shorter than the warmup of a late-listed member.** It is handled as in 3a: the
  member trades once it is warm, and the count is reported.
- **The label table goes stale when a family's default moves.** The test pins the table to the
  artifact. A changed GRIDS default leaves the table describing the OLD candidate, so the label names
  the candidate it was measured on.

**Plants owed (drill step 12), written before the fix:**
- RED: a replay of a trend family on a US equity whose block lacks `selection`,
  `survivorship_bound` or `companion`.
- RED: a companion whose population omits a member that departed inside the window (built on a
  planted roster with a planted delisting, through `delisted_join`'s seam).
- RED: a crypto replay whose `survivorship_bound` reads `0` instead of `None`.
- GREEN twin: the same paths, healthy.

---

## Part 2 — `candidate_basis` DERIVED, not declared (G3) (written 2026-11-18 16:25Z, session A1)

Research and design only. No code is written until the F199 claim is taken, and the claim is
blocked by CL-59. This Part opens no ruling.

### Route (R4), with each claim's file and quote

1. **The claim.** The replay's selection-leak guard reads a value the caller asserts. It does not read
   the selection that happened. `scripts/loop_background.py:2559` passes
   `candidate_basis="pre-registered",` for every judged row, the station rows included.
   `pit_replay.replay_window` then refuses only when that literal is `"full-series"`
   (`adaptive_apex/research/pit_replay.py:236`). So the guard can never fire on the loop's own path.
   **Answered at step 2 (the docstring):** `pit_replay.py`'s own module text says *"a replay
   must carry where its candidate came from"*, and a literal does not carry it.
2. **Where the replayed candidate comes from, read from the code.** (a) A POINT is
   `fs.cell_convention(rs, family, sym, hunt_iv, _conventions()).candidate`
   (`loop_background.py:4156`): the convention in force, fixed before this judgement. (b) A STATION
   is `station_doors.build` over the convention's whole grid. Its merge reads *"the members' GROSS
   label-filtered returns on the DEVELOPMENT span (ruled)"* (`station_doors.py:152-153`, and
   `span = dev_n if merge_span == "development" else len(filtered_dates)` at :196). The replayed
   station is therefore **dev-chosen**: its bets are a function of development returns. It is not
   "pre-registered" as the loop's literal says.
3. **A second finding (clause (a), two owners contradict).** `spec_ensemble.Station.record()`
   writes `"merge_window": "development",` and `"merge_line": MERGE_LINE,` as CONSTANTS
   (`adaptive_apex/research/spec_ensemble.py:355-356`). `station_doors.build` does accept
   `merge_span="full"` and `line=`, and `scripts/mc_f12_station.py:108` plants `k["merge_span"] = "full"`.
   A full-span station's record would therefore still say "development". The fact a derived
   basis would read is itself a declaration, not a measurement. Live exposure today: none
   (`merge_span="full"` appears only in the F12 gate's plant, by Grep over `*.py`). The derivation
   below must not stand on that constant.

### Check what exists (S3)

`tools/capability_inventory.py --check candidate_basis` names only `research/pit_replay.py`.
`creation_form.py:111` and `judge.py:133` use the same WORD for a different object: the §E form's
provenance and g4's return basis. They are not reused, and that collision is noted so the build does
not conflate them.

### Differential

- **G3a: the literal is wrong for stations.** The evidence is item 2(b). If this were all, mapping
  station→"dev-chosen" would close it.
- **G3b: the guard cannot see a selection leak at all, whatever the literal says,** because nothing
  links the basis to the object that was selected. The evidence is item 3: even the station's own
  record states its window as a constant.
- **What separates them:** a planted full-span station. Under G3a alone it passes as
  "dev-chosen". Under a derivation from the BUILD's own span it is refused. G3b is the gap, and G3a
  is one symptom of it.

### Gap (R3)

**Missing:** a derivation of the replayed candidate's basis from the selection actually
performed. **Today:** every replay row says "pre-registered". The `"full-series"` refusal is
unreachable from the loop, and a station selected on the full span would be recorded as a
development-span, pre-registered object.

**What the mechanism does that no check requires:** it makes the basis a fact about the object
replayed, carried from the build into the record, rather than a declaration. The station record's
`merge_window` and `merge_line` stop being constants.

### Design (no code before the claim)

1. `station_doors.StationBuild` carries `merge_span` and `merge_line` as built.
   `Station.record()` writes them from the build, not from constants. The defaults are unchanged,
   so every existing record's bytes are unchanged for a development build.
2. `pit_replay.derive_basis(candidate, *, station_record, convention_candidate)` returns:
   - `"dev-chosen"` for a station whose record says `merge_window == "development"`;
   - `"full-series"` for a station whose record says anything else. `replay_window` already
     REFUSES this;
   - `"pre-registered"` for a point equal to the convention-in-force candidate;
   - `UNDERIVABLE` (refused, the block's state) for a point that is NOT the convention candidate.
     No basis can be asserted for it.
3. `replay_judged` derives the basis and takes no literal. The loop's `candidate_basis=` argument
   is retired by identity. The block records `basis_derived_from` (the record field or the
   convention version it read).
4. **Record-only stays (CL-721 ruling kept).** Nothing in the block decides.

**Kept OUT, deliberately.** WHEN the convention was fixed relative to the window is CL-59's
admissibility (R1, with Hussain). The basis says HOW the candidate was chosen, and admissibility says
WHEN. Folding one into the other would re-open CL-59 inside a build (break-test item: a settled
ruling it re-opens).

### Classification, pre-mortem, plants

- **Classification:** record-only. There is no new number in a decision path, no money, venue,
  universe or compliance impact, and no append-only rewrite. Inside the delegation interval.
- **Pre-mortem:** (i) a station built elsewhere (a gate or an MC) records `merge_window` from
  the build, and a test pinning the old constant moves. Find those first by Grep over `merge_window`.
  (ii) A point candidate legitimately differs from the convention candidate through a scope merge
  (CL-671), and UNDERIVABLE then fires on healthy rows. `fs.cell_convention` is already the scoped
  candidate (`loop_background.py:4156`), so compare against that and never the pristine book.
- **Plants (written before the fix, run on HEAD to fail):** RED: a `merge_span="full"` station is
  replayed, and HEAD records "pre-registered" and replays it. RED: a point off the convention is
  replayed as "pre-registered". RED: `Station.record()` of a full-span build says "development".
  GREEN twins: a development station → "dev-chosen", and the convention point → "pre-registered".

### Research leg

Graded sources are already in this note, Part 1's table. White (2000), *Econometrica*, is grade A:
*data reuse* is a selection mechanism distinct from a rule that reads later bars, which is why G3 is
kept apart from G1. Addendum 454's measurement is grade D, our own: a full-series candidate moved 36 of
48 cells and took 2 passes from 0. No new external claim is made here. The derivation is bookkeeping,
not a statistical choice, so no simulation is owed (drill step 13: no figure, threshold or policy moves).

**Agreement:** the code (the station merges on development returns), the vault (CL-58's ruled
lookahead proof and CL-721's record-only ruling) and the research (White: selection is its own leak)
agree that the basis must be stated. They DISAGREE on where it lives. The code states it as a constant
in two places, the loop literal and the record constant, and those are the gap.

---

## Part 5 — CL-851, the engine that hides future candles: the four steps, one commit per step

### Step 1 — the frame, and each option broken ALONE on our stores (2026-11-18, session A1)

**The row.** CL-851 (K03), logged at Hussain's yes and relayed by amos-assistant. His specification:
*"a replay engine that hides future candles and steps forward one bar at a time"*. **The claim,
with its file and quote:** `adaptive_apex/testing/t0_parity.py` `_rule_signals` calls
`fn(series, i, params, pos)` with the WHOLE series (`fn = rs.SINGLE[family]`, :226). So does
every other engine loop (`rule_bench.positions`, `run_specifications.single_returns`). A non-causal
family would therefore see the future in every backtest, holdout and replay. `rule_bench.causal`
catches a price leak, but it runs only at a family's admission and never across all of
`rs.SINGLE`.

**What is already on record (R2, not re-asked).** Part 1 (39ff4975) measured the census once:
*"moved 0 on all 27"* on one synthetic 8,000-bar walk, with five families at 0 decision bars. It was
run with a scratchpad script that was never persisted. CL-58's ruled design (Part 1, step 3c) puts a
per-family, per-code-fingerprint prefix proof on the replay path. Nothing below re-opens that.

**Measured on this tree, 2026-11-18,** by `research/measure_f199_cl851_options.py`. The artifact is
`artifacts/f199_cl851/step1_run1.json`. Inputs: every family in `rs.SINGLE` (28, now including
`abnormal_fall_fx`), each at its candidate `rs.GRIDS[fam][1]`; the REAL SPY daily series from
`rs.load_prices()` (2,500 bars, 2016-09-09..2026-08-20); a seeded log-normal walk (seed 851,
2,500 bars); 20 cuts; and the prefix and view legs on the first 1,200 walk bars.

**The options, each broken alone:**

- **O1, a census test (`rule_bench.causal` over all of `rs.SINGLE`).**
  - *Result:* 0 moved of 21-29 cuts on every family that decided, on both series.
  - *Breaks:* (i) **Cost:** 107 s for 28 families at 20 cuts, dominated by bollinger_squeeze
    (35.8 s real) and aux_extreme (14.1 s real). That is too slow for the focused set unless the
    cuts or the bars are reduced, and fewer cuts is less power against a RARE leak (Part 1's plant
    list). (ii) **UNSEEN:** dead_cat, intraday_momentum, low_vol_rank, nr7_close and vrp_timing
    made 0 decisions on BOTH series, so the census passes them by seeing nothing. aux_extreme,
    aux_trend, lead_lag and volume_spike decided on the real series and not on the walk. A census
    on a walk alone leaves 9 of 28 unseen. (iii) **Aux blind:** aux inputs are read by DATE through
    `_aux_at` / `_aux_before` (`run_specifications.py:259`, :285), and `_changed_future` changes
    only closes. A leak in an aux read would pass. (iv) It proves today's code only; a new family or
    an edit is unproven until the census runs again.
- **O2, an engine that hands the rule `series[:i+1]`.**
  - *Result:* 0 positions differ on all 28. No family's decision depends on bars after i.
  - *Breaks:* (i) **Cost is quadratic where a rule caches a whole-series path:** vrp_timing ×365,
    macd ×18 and ts_momentum ×11.5 at 1,200 bars. `_ema` and `_vrp_path` serve their cache only for
    the same list object with the same length (`_series_slot`, `run_specifications.py`, CL-297 and
    CL-655), so a fresh slice every bar misses every bar. At the 8h and 4h series lengths the
    creation loop reads, the ratio grows with n. (ii) **Aux blind**, exactly as O1: hiding future
    closes does not hide future aux rows, so the specification's *"hides future candles"* holds for
    candles only. (iii) **Silent, not loud:** a leak would change positions without saying so. O2
    makes a leak impossible on prices; it does not record that a family WOULD have leaked.
- **O3 (appears now): a read-only view that RAISES on any read past bar i.**
  - *Result:* refused exactly macd and vrp_timing, both at `len()` (on bar 252). Both use `len(s)`
    to key a cache of a CAUSAL path, so these are false refusals.
  - *Breaks:* (i) It needs those two caches re-keyed before it can run; that edit is not a no-op,
    because CL-297's and CL-655's cache rules are pinned by their own tests. (ii) Aux blind, as O1
    and O2. (iii) It has O2's quadratic cost only if the caches are dropped, and none if they are
    re-keyed by bar. It is loud: a peek raises and names the bar.
- **O4 (already designed, CL-58 step 3c): a per-family, per-code-fingerprint causal proof on the
  replay path, run once per fingerprint and recorded.**
  - *Breaks:* (i) It inherits O1's UNSEEN and aux blindness unless the proof's inputs supply aux and
    intraday structure. (ii) It covers the replay; the backtest and holdout loops would read a
    recorded proof but not run one.
- **O5 (appears now): an aux-aware cut, which moves aux rows after the cut as well as closes.** This
  is O1 or O4 with `_changed_future` extended to the registered aux store.
  - *Breaks:* not yet measured. It needs a registered aux store for each aux family (the CL-699
    hermetic seam exists: `t0_parity.hermetic_aux`). The five families with 0 decisions stay UNSEEN
    until an input makes them decide. That is the work, not a defect of O5.

**What the measurement settles, and what it does not.** On prices, at these candidates, no
shipped family reads the future: O1 and O2 agree, 0 of 28. The specification's risk is therefore
latent (a future or edited family), not present. **Not settled:** the 9 families a walk leaves
unseen and the aux channel, which every price-only option misses.

**Limits stated:** one candidate per family (grid points untested); one real series; prefix and
view legs on the walk only, at 1,200 bars.

NEXT: step 2, graded sources quoted from full text (backtest-engine lookahead: an event-driven
"one bar at a time" engine against vectorised full-series computation; prefix-invariance
testing), committed alone.

### Step 2 — graded sources, quoted (2026-11-18, session A1; fetched by a research-leg agent and checked against the brief)

**Already on record and not re-fetched:** Arnott, Harvey & Markowitz 2019, and Masters 2020 (Part 1:
a permutation test cannot detect lookahead). The aux and point-in-time notes
`R-CL486-forward-aux-replay.md` and `R-CL817-headline-point-in-time.md` are not repeated here.

**Not reached:** we have NO grade-A source on the lookahead MECHANISM. AFML and Bailey et al. cover
leakage between CV folds and overfitting, not a rule reading bar i+1. "Seven Sins" (Luo et al.
2014) returned 404, and Banz & Breen 1986 gave an unattributed snippet only. **We therefore decide
on our own measurement (D, step 1), and B and E sources shape the decision only.**

| Source | Grade | Seller | Quote (verbatim) | Location | Scope against ours |
|---|---|---|---|---|---|
| QuantConnect LEAN, Time Modeling | B | cloud backtest/live platform + data | "To avoid look-ahead bias, you can only access data from before this Time Frontier." | quantconnect.com/docs/v2/writing-algorithms/key-concepts/time-modeling/timeslices, "Time Frontier" | O2's design, enforced by the engine. A design CLAIM, not a measurement |
| QuantConnect, announcement 17380 (J. Broad) | B | same | "Markets close at different times, and ignoring this introduces look-ahead bias." / "Custom data like CBOE does not have market hours." | quantconnect.com/announcements/17380 | **The aux channel.** Even an engine that steps bar by bar does not align CBOE (VIX) data to the close |
| Zipline (reloaded) tutorial | B | maintainer sells the ML4T book | "Stream-based: Process each event individually, avoids look-ahead bias." | zipline.ml4trading.io beginner-tutorial | O2 as a claim |
| Quantopian forum archive | C | — | "For the 1d history call, it's using the daily close for the current day - a look-ahead bias problem, for sure." | quantopian-archive.netlify.app, "current price with history" thread (search snippet) | **The other way, anecdote:** a stream engine leaked through its own history API. Not leaned on |
| Backtesting.py API | B | open source, nothing sold | indicators precomputed in `init()` on data "available in full length"; `self.I` is "revealed gradually in `Strategy.next()`" | kernc.github.io/backtesting.py, Strategy.I | **The hybrid** our cached `_ema` and `_vrp_path` already are: compute the whole series, reveal bar by bar. A reveal hides values; it cannot see an indicator computed from t+k |
| Backtrader Cerebro | B | open source | `runonce`: "Run Indicators in vectorized mode to speed up the entire system." | backtrader.com/docu/cerebro, parameters | The "event-driven" engine is vectorised by default. Its safety rests on each indicator being causal |
| vectorbt features | B | author sells vectorbt PRO | "local extrema require future observations to confirm a turning point" | vectorbt.dev/getting-started/features | Names the leaks and supplies no test (read via an extraction summary) |
| Freqtrade lookahead-analysis | B | open source | "lookahead-analysis can only verify / falsify the trades it calculated and verified." / "Signals that are not triggered will not have been verified." | freqtrade.io/en/stable/lookahead-analysis, Caveats | **O1 in production, with its stated limit:** exactly our 5 families that make 0 decisions and the 9 unseen on a walk |
| Fonseca 2026, arXiv:2607.04958 | E | — (preprint, not replicated) | "a detector reports the leaks it happens to trigger and certifies nothing by its silence." (§1); "incorrect source stamps are out of scope" (§4.3) | arxiv.org/html/2607.04958 (read to 100k of 185k chars) | **Argues against a test alone (O1/O4) being sufficient.** It separates reference time from AVAILABILITY time. Its detector miss counts are second-hand and are NOT used |
| Tradevo Data, dev.to | B | point-in-time fundamentals API, $29/mo | fundamentals public "an average of 66 days after the fiscal period ended" | dev.to/tradevodata (2026-07-23, 283,363 rows) | The size an availability gap can reach. 10-K data, not ours |

**What the sources say, reconciled with step 1:**
1. "Stepping one bar at a time" (Hussain's specification, O2) is the vendors' own stated design.
   Every statement of it is a seller's claim (B), and none is a measurement.
2. Shipped stream engines are mostly HYBRIDS that compute whole series and reveal them bar by bar,
   which is what our cached paths do. So O2's quadratic cost (step 1) is the cost the industry
   avoids by not slicing.
3. A test (O1/O4) has a stated blind spot: signals that never trigger. That is our UNSEEN set. The
   preprint dissent (E) says silence certifies nothing.
4. **Aux:** every engine's safety rests on a correct AVAILABILITY stamp. LEAN says CBOE data is not
   aligned for you, and the preprint puts wrong stamps outside even a sound checker. Our
   `_aux_before` (strictly before, used for the VIX) is our stamp rule. **No option in step 1 checks
   that a stored aux date is the date the value became knowable.** That is a sixth gap, O6
   (availability stamps), and it is named here so step 3 can weigh it.
5. Nothing was found on O3 (raising on a future read) beyond the Quantopian anecdote. It is left E,
   worth pre-registering.

### Step 3 — refine, then recommend (2026-11-18, session A1)

**The refinement, O7: a stepping VIEW, not a slice.** The engine hands the rule one object per
bar, `s` as it stood at bar i, without copying it:
- `len()` is i+1;
- a negative index counts back from bar i;
- an index past i RAISES;
- a slice is clipped to bar i.

Only the two whole-series CAUSAL caches (`_ema`, `_vrp_path`) compute on the underlying series,
through one declared unwrap. This is the hybrid that step 2's B sources describe (Backtesting.py
`init()` then `next()`; Backtrader `runonce`), made explicit: compute the whole path once, then
reveal it one bar at a time.

**O7 broken alone, on our stores** (`research/measure_f199_cl851_options.py --leg stepview`,
artifact `artifacts/f199_cl851/step3_o7_run1.json`; all 28 families at their candidates; 2,500
bars of the seed-851 walk and of real SPY):
- **0 positions differ on all 28, on both series.** There were no refusals and no errors.
- **Cost is linear:** 0.4x to 2.8x the whole-series loop. The worst is ts_momentum at 2.8x, which
  is cheap in absolute terms. Compare O2's x365 (vrp_timing) and x18 (macd).
- **Breaks, each stated with its fix:**
  - (i) The two cached paths read the whole series, so the view does NOT hide the future from
    them. *Fix:* those paths, and ONLY those, carry a recorded per-code-fingerprint causality proof
    (O4, `rule_bench.causal` on the path itself). A census test keeps the list of whole-series
    readers closed: any new reader of the unwrap fails the census until it is declared and proven.
  - (ii) A rule could reach `s._base` itself. *Fix:* the same census forbids the unwrap outside
    the declared paths. A static read is enough, because the rules are one module (`rs.SINGLE`).
  - (iii) **Aux blind**, as every price option is. *Fix:* O5, the aux-aware cut (aux rows after the
    cut moved as well as closes), inside O4's proof for the aux-fed families.
  - (iv) **UNSEEN:** 5 families make 0 decisions on both series. The view still guards them
    structurally, because a read past i raises whether or not a signal fires. That is what a view
    adds over a test (step 2: Freqtrade's *"Signals that are not triggered will not have been
    verified"*). Their cached paths and aux reads remain proof-only, and their proof states UNSEEN
    until an input makes them decide.
  - (v) O6, availability stamps: no option here can check that an aux row's date is the date the
    value became knowable (LEAN: *"Custom data like CBOE does not have market hours"*). This is a
    separate gap, logged through the door as its own row, NOT built here.
- **The seven checks:**
  - **Reused holdout and hindsight labels:** none; positions only, no return read.
  - **Small N:** one candidate per family. Step 4 covers the grids.
  - **Uncounted trials:** none.
  - **Cost differences:** none.
  - **Settled rulings:** CL-297 and CL-655 (the cache keys) are KEPT, because the caches stay keyed
    on the underlying series object. CL-721 stays record-only. CL-58's step 3c (the
    per-fingerprint proof) is the same mechanism as O4 and is reused, not re-opened.
  - **An existing module duplicated:** none. `rule_bench.causal` is reused as the proof.

**RECOMMENDATION: O7 + O4/O5, with O6 logged separately.**
- The stepping view becomes the ONE engine loop for every place a rule is stepped: `t0_parity`,
  `rule_bench.positions`, `run_specifications.single_returns` / `trades_for`, the station members,
  and the replay.
- The two cached paths are declared whole-series readers, each with a recorded per-fingerprint
  causality proof that includes an aux-aware cut.
- A census keeps that list closed.

**Reason:** this is Hussain's specification ("hides future candles, steps forward one bar") at
linear cost (O2 is quadratic). It is LOUD where a test is silent: a peek raises and names the bar.
It guards the families no test can see. It leaves the narrow whole-series exception to a proof,
which is exactly where the sources say a reveal-only engine is blind.

**Not recommended:**
- O1 alone: silent, the unseen families, its cost.
- O2: quadratic, silent.
- O3 as built: it falsely refuses the two causal caches.

**Pre-mortem (assume O7 failed in a month):**
- A rule copies `list(s)` and indexes it at a later bar. Iteration is clipped to bar i, so this
  cannot reach the future, but the copy makes it O(n) per bar.
- A third whole-series cache is added without being declared. The census refuses it.
- A positional consumer outside `rs.SINGLE` (basket rules, `lead_lag`'s leader series) passes a
  second series that is NOT viewed. **Step 4 must measure the second-series reads.**

NEXT: step 4. Pre-register (committed before any code): byte-identical positions on every family
and every grid point, on two seeds and the real series; the plants (a next-bar read, an `s[-1]`
read, a full-series normalisation, a rare >2-sigma peek, a planted cached path that peeks, a
planted future aux row, a second-series peek) each RED; and linear cost. Then simulate.

### Step 4a — PRE-REGISTRATION (committed before any gate code; 2026-11-18, session A1)

**Gate:** `scripts/mc_f199_cl851_stepview.py`, with an `R24` literal. **Seeds:** 851 (fixed) and
20261118 (fresh). **Series:** two seeded log-normal walks of 2,500 bars, plus the real SPY daily
(`rs.load_prices()`, last 2,500 bars). **Engine under test:** the StepView of step 3, with the two
declared whole-series readers (`_ema`, `_vrp_path`) unwrapped. In the gate this is the
measurement script's leg; the build replaces it with the shipped engine and the gate is re-pointed
to that.

**Invariants (each chosen a priori, the reason stated):**
- **I1 identity.** For every family in `rs.SINGLE` and every point of `rs.GRIDS[fam][0]`, on all
  three series, the O7 positions equal the whole-series loop bar for bar. **Bar:** 0 differences.
  A causal engine must not move a causal rule, so any difference is either a peek or a dependence
  on whole-series `len()`, and either one stops adoption.
- **I2 cost.** The O7 time is at most 4x the whole-series loop for each family. *Chosen a priori:*
  step 3's worst was 2.8x, and 4x gives headroom for timer noise on sub-millisecond families; it is
  floored at 0.05 s of absolute cost. **Linearity:** ratio(2,500 bars) is at most 1.5 x
  ratio(1,250 bars). A quadratic engine would double it.
- **I3 census.** A planted third whole-series reader that is not declared is REFUSED by the
  census, and the two declared readers pass.

**Plants: each must read RED.** RED means O7 raises `FutureRead`, OR it NEUTRALISES the leak (O7
positions equal the plant's causal reference while the whole-series loop differs from it), OR,
for P5 and P6, the O4/O5 proof reports `moved > 0`. Each plant is first shown to LEAK under the
whole-series loop. A plant that does not leak there is void and is reported, never counted.
- **P1:** next-bar read (`s[i+1]`).
- **P2:** an end read (`s[-1]` / `s[len(s)-1]`), the history-API leak in step 2's grade-C anecdote.
- **P3:** a full-series normalisation (a close divided by `max` over `s`).
- **P4, a RARE peek:** it reads `s[i+1]` only after a past move of more than 2 sigma. This must be
  caught in EVERY world where the condition fires; the fired count is reported per world.
- **P5:** a declared whole-series cache that peeks (a centred moving average). The view cannot
  see it, and O4's `rule_bench.causal` on the path must read `moved > 0`.
- **P6:** a future aux row (an aux rule reading `_aux_at` at the NEXT bar's date). The O5
  aux-aware cut must read `moved > 0`, and a price-only cut is shown to miss it (the reason O5
  exists).
- **P7:** a second-series peek (a leader series read at i+1, the shape of `lead_lag` and the
  baskets).

**Twins: each must read GREEN.** Every plant's honest version runs on the same path with no raise
and identical positions, and the O4/O5 proof on it reads `moved = 0`.

**Overturn rules, fixed now:**
- **I1 fails on a shipped family:** O7 is NOT adopted as the engine until that family is routed
  (R4). It is reported as a finding, not tuned away.
- **I2 fails:** the recommendation narrows to O7 on the replay path only.
- **P7 reads GREEN:** O7 must also view every second series the engine passes, and the build is
  scoped to include it. This is a stated expansion, not a silent one.
- **P5 or P6 reads GREEN:** O4/O5 is not a proof, and the recommendation falls back to forbidding
  whole-series readers outright (O3 with the two caches rebuilt incrementally).

**Scenario coverage after the run.** Each scenario the step 2 sources raise is mapped to the plant
that covers it: untriggered signals → P4 and the UNSEEN families; history-API leak → P2;
centred indicator / local extrema → P5; CBOE timing → P6 (DATE leak only). The O6 availability
stamp has no plant and is stated as uncovered.

### Step 4b — RESULTS (2026-11-18, session A1)

**Gate:** `scripts/mc_f199_cl851_stepview.py`, run on the pre-registration of bae1fd7b. Records:
`artifacts/f199_cl851/gate_seed851.json` (207 s) and `artifacts/f199_cl851/gate_seed20261118.json`
(168 s). **GREEN on both seeds.** Each seed's run covers its own walk plus the real SPY (2,500 bars,
2016-09-09..2026-08-20). Together the two runs cover the two pre-registered walks and the real
series.

- **I1 identity:** 258 checks per seed (129 family × grid points × 2 series), **0 differences, 0
  errors.** No shipped family at any grid point moves under the view.
- **I2 cost:** every family is within 4x and linear. The worst is ts_momentum at 2.39x and 2.69x.
- **I3 census:** the two declared readers pass, and a planted undeclared reader is REFUSED.
- **P1 next-bar, P2 end read, P4 rare peek:** RED in 20 of 20 worlds per seed, and twins GREEN in 20
  of 20. P4 fired 51 to 96 times per world. **Stated:** that is not rare (a 2-sigma move on a
  fat-free walk occurs at about 5% of bars, over 549 bars). The every-world requirement held, but
  this plant does not test a leak firing once.
- **P3 full-series normalisation:** RED in 16 of 16 leaking worlds; 4 of 20 worlds are VOID (the
  plant did not leak there) and are reported, not counted. Twins GREEN in 20 of 20.
- **P5 peeking declared cache:** the view saw it in 0 of 20, as designed. The O4 proof read RED in
  20 of 20, and the twin proof GREEN in 20 of 20.
- **P6 future aux row:** the price-only cut MISSED it in 20 of 20, and the O5 aux-aware cut read
  RED in 20 of 20. Twins GREEN in 20 of 20. **This is the measured reason O5 must ride with O4.**
- **P7 second-series peek:** with the leader passed WHOLE, the view MISSED it in 20 of 20. With the
  leader VIEWED it is RED (neutralised) in 20 of 20, and twins GREEN.
  **Overturn rule applied, as pre-registered:** the build views EVERY second series the engine
  passes (leaders and basket members), not only the rule's own series.

**One correction made during the run, recorded:** the first smoke run's P7 judge counted only a
RAISE as RED. The pre-registration defines RED as a raise OR a neutralised leak, so the judge,
not the criterion, was fixed before either record run.

**Scenario coverage:**
- untriggered signals → the view guards structurally (I1 shows 0 movement); the UNSEEN families
  are guarded on price reads, and their cached and aux reads are proof-only;
- history-API leak → P2;
- centred indicator / local extrema → P5;
- CBOE timing (a DATE leak) → P6.
- **Uncovered and stated:** O6, aux availability stamps (whether a stored date is the date the
  value became knowable). This is to be logged as its own row.
- **Also not covered:** a leak that fires once (see P4).

**RECOMMENDATION STANDS, widened by P7:** O7 is the one engine loop, and it views the rule's own
series AND every second series. `_ema` and `_vrp_path` are the only declared whole-series
readers, each with a per-fingerprint O4 proof that includes the O5 aux-aware cut. A census keeps
the declared list closed. O6 is logged separately.

**Is this Hussain's call?** His specification is a series that hides future candles and steps one
bar at a time. O7 meets it except for the two declared causal caches, which compute on the whole
series and are PROVEN rather than hidden. That exception is the decision, and it goes to him.

### Step 4c — SENT BACK by Hussain, before ruling: the fresh run, fixed BEFORE it is made (2026-11-18, session A1)

**The send-back, relayed by amos-assistant:** the gate script landed in the same commit as its
results (d4ae7816), so nothing proved it was fixed before the run. He asked for a fresh record run on
seeds never used, with the results committed separately. If it reads differently, that is the
finding, and the script is not adjusted.

**What happened, stated plainly.** The script was edited TWICE after the pre-registration bae1fd7b
and before d4ae7816:
- (1) the P7 judge was changed so that a neutralised leak counts as RED, which is the
  pre-registered RED form;
- (2) the view was carried into the gate file, because `scripts/` may not import `research/`
  (CL-533).

Both edits are in the step 4b note. The first record runs were made on an uncommitted script, which
is the defect he named.

**The fix, committed in THIS commit, before any fresh run:**
- **The gate is frozen at blob `ef4d4278df189f9a361a19ef60c6d27909cb12f0`**
  (`git rev-parse d4ae7816:scripts/mc_f199_cl851_stepview.py`). It is unchanged at this commit's
  base. The same bytes cannot be committed again, so this pin is the proof. A run whose script blob
  differs is not a record run of this step.
- **Fresh seeds, chosen now and never used before:** **5851** and **77851**. Used so far: 851 and
  20261118 (`grep '"seed"' artifacts/f199_cl851/*.json`), plus the smoke runs, which used 851.
  Chosen a priori: the step's id with fresh leading digits, nothing more.
- **The records go to** `artifacts/f199_cl851/gate_seed5851.json` and
  `artifacts/f199_cl851/gate_seed77851.json`, committed separately with the run's blob hash checked.
- **The criteria are bae1fd7b's, unchanged.** Any reading that differs from step 4b is reported as
  the finding.

**Step 2, strengthened:** the Quantopian thread (grade C, read via a search snippet) and the
vectorbt features page (B, read via an extraction summary) are re-fetched in full, or marked NOT
USED. Done in the next commit, before the run's results.

### Step 2, strengthened (2026-11-18, session A1; asked for in the step 4c send-back)

Both weak sources were re-fetched IN FULL with WebFetch, from the page itself, not a search snippet.
The tool returns its quotes through an extraction model, so they are quotes of the full page, with
that caveat kept.

- **Quantopian forum archive, "current price with history"**
  (quantopian-archive.netlify.app/forum/threads/current-price-with-history-quantopian-bug). The
  sentence is the platform's OWN STAFF's: Dan Dunn (Quantopian staff): *"For the `1d` history call,
  it's using the daily close for the current day - a look-ahead bias problem, for sure."* The
  mechanism, from Blue Seahawk: *"at market open it is tomorrow's forward-filled closing price."*
  The fix, from Josh Payne: *"The fix for this problem has shipped and is available."* Rich Frank:
  *"Indeed there was a bug with the original fix that we didn't catch."* No dates are shown.
  **Re-graded C → B** (seller: Quantopian's hosted backtest platform). It is a vendor admitting a
  defect in its own stream engine, which is against its interest. **What it shows:** a
  bar-by-bar engine leaked through a side API, twice, the second time through its own fix.
  **Used**, as the scenario P2 covers (an end or forward-filled read), not as a measurement.
- **vectorbt features** (vectorbt.dev/getting-started/features), full page. The sentences on
  lookahead are:
  - *"Signals are shifted one bar so a close observed today cannot trigger a fill at that same
    close."* (Data, robustness testing)
  - *"local extrema require future observations to confirm a turning point."* (same section)
  - *"backward filling prices would introduce information from later observations."* (Pandas)
  - *"Inspect each indicator's warmup requirements rather than filling missing values with
    information from later bars."* (Indicators)

  **Grade B** (seller: the author sells vectorbt PRO). **Used** only as the scenario list behind P3
  and P5 (full-series fills, centred extrema). It contains no measurement.

Nothing in the step 2 table now rests on a search snippet. The ~7-hour figure for LEAN's midnight
timestamp was second-hand and was never in the table; it stays **NOT USED**.

### Step 4d — FRESH RUN RESULTS on the pinned gate (2026-11-18, session A1)

**The gate blob was checked before AND after both runs:** `git hash-object` gave
`ef4d4278df189f9a361a19ef60c6d27909cb12f0`, the blob pinned in 2033f834. The seeds were 5851 and
77851, never used before. Records: `artifacts/f199_cl851/gate_seed5851.json` (181.8 s) and
`artifacts/f199_cl851/gate_seed77851.json` (180.0 s).

**GREEN on both fresh seeds. The reading is the same as step 4b; nothing differs in kind.**
- **I1:** 258 checks per seed, 0 differences.
- **I2:** the worst is ts_momentum at 2.93x and 2.98x, inside 4x and linear. This is slightly above
  step 4b's 2.39-2.69x, which is timer noise on a family that takes under a millisecond. **Stated:**
  the highest ratio measured on this view is now 2.98x, against the pre-registered 4x.
- **I3:** passes.
- **P1, P2, P4:** RED 20 of 20 per seed, twins GREEN.
- **P3:** RED 16 of 16 and 15 of 15 leaking worlds; 4 and 5 worlds are VOID and not counted.
- **P5:** proof RED 20 of 20; the view 0 of 20, as designed.
- **P6:** the price-only cut missed 20 of 20, and the aux cut caught 20 of 20.
- **P7:** the whole leader missed 20 of 20, and the viewed leader was RED 20 of 20. The overturn
  stands: the engine views second series.
- **P4** fired 42 to 93 times per world. The stated limit stands: a leak that fires once is untested.

**The recommendation is unchanged and comes back with this run, as asked.** (a) O7 + O4/O5, viewing
every second series. O6 (aux availability stamps) is asked separately, as a door row.

## Part 6 — CL-969, the family fix register fails CLOSED when stale (written 2026-11-29, session A1)

### Route (R4, the seven steps, stopped where answered)

**The claim, with its file and quote.** `tools/family_fixes.py`, its docstring: *"`check`
re-derives it and fails when the register is stale, and `tests/test_f199_family_fixes.py` runs
`check`. A grid edit therefore cannot land without its fix being recorded."* 016c6e5f
(2026-11-20T11:54:35Z) admitted `abnormal_rise_fx` and `abnormal_day_momentum` in
`adaptive_apex/research/rule_library.py` and the register was not re-derived until a3dc09de
(17:47:24Z, A3, by hand). Step 1 (our own data): `git log -- config/family_fixes.json` names two
commits ever, 63191c33 (birth) and a3dc09de (the cure). Step 2 (the failing thing's own
docstring) answered: it claims an enforcement nothing performs, and the commit history, the
second owner, shows an unrecorded landing. R4 clause (a): a contradiction between two owners IS
the finding. A second docstring, `adaptive_apex/research/family_fixes.py`: *"this errs toward
fewer admissible bars, never more"*, read against `last_fix`, which returns the register's date
whatever the source now says. A CHANGED family's older date is returned, so bars between the two
fixes are counted UNSEEN: "more", not "never more". Step 4 (who consumes):
`pit_replay.replay_judged` through `_default_register` (read once per process, from the release
export where the loops run, CL-244), into `admissibility_r1`.

### Check what exists (S3)

`tools/capability_inventory.py --check vintage`, `--check kept_blocks`, `--check "series as of"`
(run the same session for CL-972), and a read of `tools/suite_time.py focused` and
`adaptive_apex/governance/test_select.py` `direct`. No module verifies a derived register
against its sources at read time. `test_select.direct` already treats a path named in a test's
string constant as an edge (`direct_edges`, the `_PATH_IN_STRING` branch), so the selection half
needs no new mechanism, only a test that names the sources. Nothing in `tools/release.py`,
`tools/safe_commit.py` or `tools/close_queue.py` reads `family_fixes` (grep, this tree).

### Differential (step 4)

1. **The guard is not selected** (the row's own reading): the landing session's focused set held
   no `tests/test_f199_*` (114 files over 016c6e5f's paths, measured by A1 2026-11-20). Against it
   being the WHOLE gap: a selected red test only tells the lander. It cannot make the register
   current in the same commit (item 2), and it does nothing for a release built in between.
2. **The register cannot be current in the commit that changes a grid.** A fix's time is that
   commit's own committer time (`_commits`, `%cI`), so the commit cannot carry it. The register
   ALWAYS trails by one commit, and a release built from the grid commit ships a register that is
   wrong about the family. Evidence: `derive` reads committed history only.
3. **The reader trusts a register it could check.** The release export carries the three source
   files, and the VALUES the dates belong to are re-derivable from them with no git; only the
   dates need git. Evidence: `specs_values` / `library_values` / `map_value` are pure AST functions.

(2) and (3) separate it: (1) alone leaves a stale register in force; (3) makes any stale register
harmless wherever it is read, including the one-commit gap (2) guarantees.

### Gap (R3)

**Missing:** a read-time check that a register entry's date still belongs to the value in force.
**What the system does today in its absence:** for a CHANGED family it returns the older date and
the replay labels ADMISSIBLE window bars the family was designed with in view (fails OPEN); for a
NEW family it returns None (FIX_UNKNOWN, closed); for a moved map version under a spawned
strategy, the old map date still decided (fails OPEN).
**What the mechanism does that the check does not require:** it protects every reader of the
register in every tree, the release included, whether or not any test ran, and it covers the
one-commit gap that no pre-commit check can close.

### Classification (step 6)

Not money, not a venue order, not the universe or compliance, not an amendment, not an
append-only rewrite (the register is a derived config file; the two wrong docstring sentences are
struck and dated in place), no external send. **No new number in a decision path:** the label is
record-only (CL-721 "a"; `replay_judged`: "RECORDS ONLY: nothing in the block is read by a
verdict"). K05, engineering; no ruling.

### Pre-mortem (step 7): "it failed in a month. Why?"

- **A family reads FIX_UNKNOWN for days because nobody re-derives.** Closed, so safe, but labels
  are lost. The reason sits in the loaded register's `stale` block; `test_twin_committed_register_is_current`
  still reds the next close, and the new test file is selected by every source (pinned).
- **The digest flips on a formatting-only edit.** No: the value is an `ast.dump`, as before, and
  one function writes and verifies.
- **The extraction rules drift between the tool and the reader.** Removed by construction: one
  definition, in `adaptive_apex/research/family_fixes.py`, imported by the tool.
- **A source file is missing in some tree.** Read as empty, so its families fail closed (stated).
- **Cost:** one AST parse of three files per process (`_default_register` caches the load).

### Research (step 8), graded

Fetched by a research-leg agent 2026-11-29 and quoted from the pages. The prose of *Build Systems
à la Carte* and Adams & Sasse 1999 could NOT be read (403 / unreadable PDF) and is not cited.

| # | Source | Grade | Finding, quoted | Scope |
|---|---|---|---|---|
| 1 | Saltzer & Schroeder 1975, §I.A.3(b), https://www.cs.virginia.edu/~evans/cs551/saltzer/ | A (design principle, long accepted; no measurement) | a permission-based mistake *"tends to fail by refusing permission, a safe situation, since it will be quickly detected"*; an exclusion-based one *"tends to fail by allowing access, a failure which may go unnoticed in normal use."* | Access control; gives no cost of refusing. Our use is an analogy, stated as one. |
| 2 | Shake 0.19.9 `Change`, https://hackage-content.haskell.org/package/shake-0.19.9/docs/Development-Shake.html | B (the tool's own spec; open source, sells nothing; no figure measured) | ChangeDigest: *"a file has changed if its digest changes"*; *"Use this mode if modification times on your file system are unreliable."* | Rebuildable targets; silent on what to do once staleness is found. |
| 3 | build-1.1 `Build.Trace` (companion code to Mokhov, Mitchell & Peyton Jones), https://hackage.haskell.org/package/build-1.1/docs/Build-Trace.html | B (as 2) | verifying traces decide up-to-date given *"a function to compute the hash of a key's current value"* against recorded hashes | A model; the paper's prose not read. |
| 4 | Herley 2009, NSPW, abstract, https://www.microsoft.com/en-us/research/publication/so-long-and-no-thanks-for-the-externalities-the-rational-rejection-of-security-advice-by-users/ | A (peer-reviewed; abstract only) | **Argues the other way:** *"the burden of following the security advice"* / *"is actually greater than the direct losses caused by the attack."* | Human-facing advice; reaches a machine-read record-only label only through alarm fatigue, and FIX_UNKNOWN raises no alert. |

Decided on A (1); shaped by B (2, 3: verify the VALUE by digest, the verifying-trace shape, not
an order or a time); (4) answered: the burden is hours of UNKNOWN on a record-only field with no
human in the loop. **E:** count FIX_UNKNOWN-hours once anything reads the label (nothing does today).

### Reconciliation (step 9)

The code trusts the register and trails it by a commit by design. The vault (CL-969, OPEN) names
the selection half. The research says verify by content and refuse on doubt. **Why they
disagree:** the docstring's "cannot land" was an assumption that never held, because a commit
cannot carry its own time; the row was written from the symptom (a red test nobody saw), so it
named selection. Reconciled: build read-time verification AND selection.

### Measured on our stores (step 10)

`research/measure_cl969_register_staleness.py`, record `artifacts/cl969_register_staleness/run1.json`,
measured on this tree over every commit since the register's birth (63191c33) touching it or its
three sources: **6 commits read, 2 stale spans, both NEW** (`abnormal_day_momentum`,
`abnormal_rise_fx`, 016c6e5f 2026-11-20T11:54:35Z to a3dc09de 17:47:24Z, 5 h 53 min), **0
CHANGED**. The open direction is shown by the plant, not by history. **Live exposure today:
none:** the loops run release 9af1181e (`releases/current/RELEASE.json`), which predates R1
(63191c33 is not its ancestor) and carries no register; exposure begins at the next adoption.
Small N, stated.

### Simulation (step 13)

Not required: no figure, threshold or policy in a decision path moves. The label is record-only,
and the change turns a wrong date into an unknown one; the plants carry the evidence.

### Plants (step 12), run on the base before the fix

`tests/test_cl969_register_fails_closed.py`, 11 collected. On the base (9270eb7c): 5 failed, 6
passed. The grid plant returned `LastFix(family='ma_cross', fixed_on='2026-08-25', ...)` where
None was required; the map plant returned the map's 2026-10-13; the digest-less and end-to-end
tests failed the same way; `compare` did not exist. The twin passed. After the fix: 22 of 22 with
`tests/test_f199_r1_admissibility.py` (11, unchanged).

### Break-test (step 14)

Reused holdout, hindsight labels, small N per cell, uncounted trials: not applicable (no
statistic is computed). Cost differences: none. **A settled ruling it re-opens:** R1 (addendum
1316) ruled what ADMISSIBLE means and that FIX_UNKNOWN is never admissible; this routes a stale
entry to the ruled FIX_UNKNOWN, so nothing ruled moves. **An existing module it duplicates:**
none; the extraction rules MOVED into the reader so there is one copy.

**Agreement:** the code, the vault and the research agree the register must not be trusted past
its sources. They DISAGREE on scope (the vault names selection; the code's docstring claimed
enforcement); the build takes the research's fuller reading and keeps the selection half. History
has 0 CHANGED spans, so the open-failure case rests on the plant alone, stated as the limit.

## Part 7 — CL-972, the strict as-of leg: route and measurement (written 2026-11-29, session A1)

**The ruling, quoted.** Ledger note 905f4bc5, decision 3, taken as recommended (*"yes for items
12"*): *"A strict as-of leg for the PIT replay. Recommend yes, record-only. The replay is live
(67 rows) but reads today's series, so the verdict-change share cannot be measured. (S1-2)"*.

### Route (R4)

Step 1 (our own data): `data/trials/pit_replays.jsonl`, 201 rows on 2026-11-29. Step 2 (the
docstring): `pit_replay.replay_judged` replays *"exactly the holdout it just read"*, in the
judge's own act (`scripts/loop_background.py`, the CL-721 call): the replay already reads the
bars the judge read, so "as-of the judging" is met by construction for every new row. Step 3 (the
provenance and its scope): the question the ruling serves is LF01.10
(`governance/question_register/families/LF01.json`): *"rerun with strictly as-of data (delisted
names included, prices as first published, corporate actions applied only from their effective
date). How much of the result survives?"* That is as-of EACH BAR, prices as first published, not
as-of the judging. Live-review's B4 sample (`answers/r20261118-9af1181-run5.jsonl`,
B4-asof-verdict-share) used "restated after judging" as a proxy because, in its own words,
*"Restatement size is UNKNOWN: ledgers keep digests only"*. Step 5 (the store of what
happened): the vintage ledger, `data/cache/vintages/<stem>.jsonl`, one row per publish, since
about 2026-10-14, digests and year blocks only; `series/kept_blocks.py` (R-F14L-1, 3096c90a)
keeps replaced year blocks from now on, but the running release 9af1181e predates it and no
`kept/` folder exists in the live cache. The daily files hold the vendor's `adjusted_close`, so
every dividend back-adjusts the whole history (`BACK_ADJUSTED`, 505 of the first 400 daily
ledgers' rows).

### Measured on our stores (step 10)

`research/measure_cl972_first_print_coverage.py --live-root` the live tree, record
`artifacts/cl972_first_print_coverage/run1.json`, every replay row's window classified bar by
bar against its cache file's ledger (year grain, erring toward RESTATED):

| Class | Bars | Share |
|---|---|---|
| PRE_LEDGER: already in the file at the ledger's first row; first print never recorded | 529,419 | 91.4% |
| RESTATED_LOST: arrived later, year since restated, nothing kept | 30,181 | 5.2% |
| FIRST_PRINT: arrived later, never restated: today's value IS the first print | 19,616 | 3.4% |
| RESTATED_KEPT | 0 | 0 |

**2 of 201 rows** have a window wholly first-print or rebuildable; 108 have any first-print bar.
Of the bars that arrived after the ledger began, 61% were later restated (year grain).

### The finding (R3: where a build does not move the verdict, that is the finding)

The ruling's premise reads the obstacle as the replay reading today's series. The measurement
says the obstacle is that **our stores never kept first prints for history**: no as-of leg built
on them can measure the verdict-change share for more than about 1% of today's replays, and
coverage of a multi-year window grows only as fast as bars arrive after `kept_blocks` goes live
(a three-year window is fully covered about three years after adoption). The ruled leg can still
be built honestly, as record-only, by never substituting a restated value and saying UNKNOWN
where the first print is gone. What it would deliver, against what the ruling expected, is an owner
question.

**Options to break in the four steps (step 1 next, each on these stores):** (a) build the leg as
ruled, record-only: per replay, the coverage classes above, and an as-of replay and verdict only
where coverage is complete; (b) (a) plus a raw-close and corporate-action path, so that
BACK_ADJUSTED stops counting as lost (corporate actions applied from their effective date, as
LF01.10 asks), which needs the vendor's unadjusted field and an action ledger; (c) a vendor
point-in-time (as-first-published) dataset for history, which is a spend and Hussain's; (d)
record the coverage only and retire the verdict-change share as unmeasurable for history.

## Part 8 — CL-961's orphan register items left by A1's closed clusters (F43, F198), read against the code (2026-11-29, session A1)

Session A1, worktree wt-A1, 2026-11-29. Handed by amos-assistant from CL-961 (addendum 1439):
CR-BARCLOSE-OWNER (L04), CR-TRUSTED-PREFIX (L31), CR-PILOT-TRADE-UNIT (L01), HC-PERSIST-ASK (I30),
listed by `py -3.14 tools/fold_clusters.py --check` at 4d8a87ee with every carrier closed.

| Item | Reading | Disposition |
|---|---|---|
| L31 CR-TRUSTED-PREFIX | every done-when clause met (addenda 648, 1048, 1334, 1338); 0 of 441 `_ohlcv` sidecars raise on `load_provenance`; (a) = L04 (b), registered; (c) done since (L33) | **DONE**, vault 89cb4f33 |
| I30 HC-PERSIST-ASK | (1)(4)(5) addendum 693; (2) CL-786 FIXED (1367); (3) CL-783 FIXED (1291); (6) `run_cell_pipeline`, L13 (618). The hand-back's benchmark re-run had not run since 2026-10-04 | DONE once the re-run is recorded (`scripts/run_health_benchmark.py`, run by A1 2026-11-29) |
| L01 CR-PILOT-TRADE-UNIT | wiring done: CL-37, CL-38 (F198, 1367), CL-895 (F240, 1403). Its own Verified-by: *"the re-score of every scenario bearing on the pilot recorded"*, which no addendum records | OPEN, needs a carrier: the draft below |
| L04 CR-BARCLOSE-OWNER | calendars for .FOREX, .TO, .HK, .AU and .KO registered (CL-72, CL-62); trusted-prefix consumer built (L31). Owes *"the re-score of every scenario bearing on the bar-completeness path recorded"*, and *"the unregistered venues are registered or the conservative default is accepted on the record"*: `.SW`, `.AS`, `.PA`, `.CO` and `.XETRA` keep the withhold (`bar_completeness.py` 132-137) | OPEN, needs a carrier: the draft below |

**The carrier draft** (the door refused it only for OWNER_BUSY: A1 holds F211; whom it goes to is amos-assistant's to decide):

```json
{
 "fault": "**[EVIDENCE]** Two register items whose mechanisms are built and whose carrier rows are all closed, L01 `CR-PILOT-TRADE-UNIT` and L04 `CR-BARCLOSE-OWNER`, still owe their own Definition of Done's scenario re-score (R3: re-scoring gates the STAGE), and L04 also owes a recorded disposition for the five venue suffixes still withheld (`.SW`, `.AS`, `.PA`, `.CO`, `.XETRA`); no record shows either, so neither item can close and both read OPEN with no carrier (CL-961)",
 "where": "`adaptive_apex/scenarios/gate_scorer.py` (the production scorer a re-score runs on); vault `05-build/open-items.md` rows L01 and L04 (their Verified-by cells: *\"the re-score of every scenario bearing on the pilot recorded\"*, *\"the re-score of every scenario bearing on the bar-completeness path recorded\"*, *\"the unregistered venues are registered or the conservative default is accepted on the record\"*); `adaptive_apex/data_vendors/bar_completeness.py` (EQUITY_SUFFIX_VENUE comment: the five suffixes \"keep the withhold\")",
 "today": "L01's wiring is done (CL-37, CL-38 FIXED by F198, addendum 1367; CL-895 FIXED by F240, addendum 1403) and L04's calendars for .FOREX, .TO, .HK, .AU and .KO are registered (CL-72, CL-62), but neither addendum 580, 588, 1367 nor 1403 records a scenario re-score, and the five European suffixes lose their newest bar on every run by the conservative default without that default being accepted on the record",
 "evidence": "read 2026-11-29 by A1 at 4d8a87ee: `py -3.14 tools/fold_clusters.py --check` lists CR-PILOT-TRADE-UNIT (last carriers CL-37, CL-38) and CR-BARCLOSE-OWNER (CL-62, CL-83, CL-182) among 12 UNOWNED OPEN ITEMS; a search of addenda 580, 1367 and 1403 for re-score/rescore/scenario finds only 580's own Definition of Done; bar_completeness.py lines 124-137",
 "why": "R3 makes a mechanism built and never re-scored an assertion that its gap is closed, not evidence of it; and the close's R check now refuses any hand whose fold leaves an item with no open carrier (CL-961, addendum 1439), so these two items block every future close that folds near them",
 "owner": "eng",
 "needs_ruling": "no",
 "fault_class": "K05",
 "class_comment": "a built mechanism's owed stage re-score and venue disposition never recorded, so its register item cannot close",
 "owner_module": "adaptive_apex/scenarios/gate_scorer.py",
 "new_cluster": {
  "key": "F262-STAGE-RESCORE-UNRECORDED",
  "mechanism": "R3's stage gate: every scenario bearing on a mechanism built during a stage is re-scored and recorded before the stage is declared finished; for L01 (pilot trade unit) and L04 (bar completeness) no re-score was recorded",
  "files": [
   "adaptive_apex/scenarios/gate_scorer.py",
   "adaptive_apex/data_vendors/bar_completeness.py"
  ],
  "tier": 3,
  "note": "logged 2026-11-29 by A1 from the CL-961 orphan list (amos-assistant's hand-off of F43/F198's last-carried items)"
 },
 "not_joined": {
  "F06-TRIAL-REGISTRY-BLANK-SLOTS": "its mechanism is blank trial-registry slots; this is an owed scenario re-score, sharing pilot_test.py only by the proposal's path",
  "F153-BROKER-BAR-CUTOVER": "its mechanism is the broker bar cut-over; this is the bar-completeness item's owed re-score and venue disposition",
  "F198-PILOT-TRADE-UNIT-WIRING": "its wiring rows are built and its close is queued; the owed re-score spans two items (L01 and L04) and is a stage-gate act, not the wiring",
  "F43-TRUSTED-PREFIX-UNENFORCED": "its mechanism is the trusted-prefix exclusion reaching the loop, which is built; this row is an owed scenario re-score across two items and a venue disposition"
 },
 "assign_to": {
  "session": "A1",
  "handed_by": "amos-assistant"
 }
}
```

## Part 9 — CL-972 BUILT: the strict as-of leg as (a′), record-only (written 2026-11-30, session A1)

**The ruling, quoted.** Ledger addendum 1445 (277796f9), R-CL972-1, Hussain: *"yes to each"*:
(i) the leg is built as (a′), record-only, gating nothing; (ii) decision 3's expectation is
corrected to "measurable only for bars published after `kept_blocks` reaches the running
release". The four steps are `research/R-CL972-1-strict-asof-ask.md` (READY), and the gate this
build reproduces is `scripts/mc_cl972_first_print_leg_r2.py` (eec8d357, GREEN 20 of 20 on both
seeds, 3038b726).

### Route (R4)

**The claim, with its file and quote.** `adaptive_apex/research/pit_replay.py`, `replay_judged`:
*"the paper engine over exactly the holdout it just read"*. Step 1 (our own data) and step 5 (the
store of what happened) answered in Part 7: the replay reads today's file, the vintage ledger
records digests only, and about 90% of window bars predate it. Step 6 (the ledger): R-CL972-1
ruled the build. Nothing in the routing explains the gap away; it is the ruled build.

### Check what exists (S3)

`tools/capability_inventory.py --check first_print` (only the two gates), `--check kept_blocks`
(`series/kept_blocks.py`, the writer, and the gates), `--check rebuild_vintage` (none), `--check
as-of` (28 modules, none reading a kept block; `series/split_adjust.py` read for the per-bar
transform the as-of series keeps). A grep for `kept/` and `"kept"` across `adaptive_apex/` and
`scripts/` finds the writer (`market_data._record_vintage`, `kept_blocks.keep`) and no reader.
**No module rebuilds a kept vintage or classifies a bar's first print; this build adds the one
reader, `adaptive_apex/research/first_print.py`.** The served file is asked of the data layer
through a new `market_data.served_path` (None where this process served no file), beside
`source_identity`. The first wiring re-derived `cache_path` in `prepare_instrument`, and the
focused run caught it red: `tests/test_f29_restated_caches.py`
`test_plant_the_loop_asks_the_data_layer_and_opens_no_live_sidecar_itself` (*"assert
'cache_path' not in seg"*), F29's I5 rule. That was corrected before landing. The step skipped
was S3's read of the consumers of `source_identity`.

### Differential (step 4)

1. **The replay reads today's series** (decision 3's premise). Against it being the whole gap:
   the replay runs in the judge's act on the judged bars (Part 7), so "as of the judging" already
   holds; changing what it reads changes nothing without a record of first prints.
2. **The estate keeps no first prints** (Part 7's finding, R-CL972-1 step 1). This is the gap the
   ruling answered: a classifier that never reads a restated, backfilled or flipped bar as a first
   print, and a rebuild from what `kept_blocks` keeps. Evidence that separates them: the run-2
   measurement, 0 of 201 windows complete whatever the replay reads.

### Gap (R3)

**Missing:** a per-replay record of which window bars are first prints, and a replay on the
series as first published where that series exists. **What the system does today in its
absence:** every replay figure is on today's file; whether a value was ever restated is not
recorded on the replay, and no as-of figure exists. **What the mechanism does that the check does
not require:** it says WHY each window cannot be replayed as-of (the class counts and the reason),
it records the served vintage it read, and from the day `kept_blocks` runs in the release it
replays rebuilt vintages with no further build; the plants require only the classes and the
rebuild.

### Classification (step 6)

Not money, a venue order, the universe or compliance, an amendment, an append-only rewrite or an
external send. **New number:** `LAG_DAYS` = 7, CHOSEN A PRIORI (R-CL972-1 step 1, run 2;
sensitivity 3 and 14 recorded there), shapes a record field only; the block is `decides: False`
and `replay_judged` is read by no verdict (CL-721 "a"). Ruled; K05.

### Pre-mortem (step 7): "it failed in a month. Why?"

- **A COMPLETE window whose as-of figure is wrong because the file was republished between serve
  and replay.** Closed: the leg reads the file's digest and is UNKNOWN unless it equals the served
  digest (`test_plant_file_republished_since_served_is_unknown`).
- **A transform on read (split, seam) differs on the as-of data.** Not re-decided: the as-of
  series keeps today's per-bar transform by ratio. Stated in the module and on the record.
- **Intraday windows read COMPLETE on a date-grain truncation.** Intraday is never kept
  (`KEEP_SUFFIXES`), so a restated intraday year is LOST and an all-first-print window has today's
  values by construction (SAME and EXTENDED never change an existing block); no rebuilt value
  differs.
- **A ledger row was lost** (a failed append; `_record_vintage` never raises). A missing EXTENDED
  row makes bars look SEEN_LATE (closed, UNKNOWN); a missing restating row would leave a bar read
  as FIRST_PRINT. Stated as the limit: the leg is as complete as the ledger.
- **Cost:** measured below, about 12 ms a row.

### Research (step 8), graded

The step-2 sources of `research/R-CL972-1-strict-asof-ask.md` stand and are not re-researched:

| Grade | Source | Bears on |
|---|---|---|
| A | Schwarz, Walter & Weiss, "Rewriting CRSP's History", JFQA 2026 (peer-reviewed, one study, not replicated) | restatements move cyclical results; **the other way:** the averages mostly not |
| B | EODHD, "Data Methodology" (our vendor; sells the data) | no vintages are kept and corrections overwrite, so snapshots are the only route |

Decided on A: whether vintage matters depends on the method, so it is measured, never assumed
small. B shapes the design (keep dated snapshots).

### Reconciliation (step 9)

The code kept replaced years with no reader; the vault (decision 3, as corrected by R-CL972-1)
asks for the as-of leg record-only; the research says dated snapshots are the only route. **They
disagreed** on decision 3's expectation, and the ruling corrected it. Reconciled: the reader is
built, and history before `kept_blocks` stays UNKNOWN.

### Measured on our stores (step 10)

`research/measure_cl972_built_leg.py --live-root` the live tree, record
`artifacts/cl972_built_leg/run1.json`, measured on the live stores read-only, derived from data:
the BUILT `first_print.reading` over every live replay row as if judged today. **203 of 203 rows
UNKNOWN**; bars PRE_LEDGER 543,243, RESTATED_LOST 24,721, SEEN_LATE 11,842, FIRST_PRINT 17,124,
RESTATED_KEPT 0 (no `kept/` folder exists under the running release). **Time per row: median
0.012 s, p95 0.039 s, max 0.067 s** (3.06 s for all 203), the figure R-CL972-1 section 3 owed. It
agrees with step 1's run 2 (0 of 201).

### Simulation (step 13)

**Simulation leg:** scripts/mc_cl972_first_print_leg_r2.py (pre-registered 38bd5f90, amended
acf15c67, GREEN 20/20 both seeds, 3038b726). The build carries its classifier and rebuild in
`first_print.classify` and `first_print.rebuild`, read on the date part of each stamp and on the
row's observation time; the tests below run its plants through the built code and the estate's
own writer.

### Plants (step 12), run on the base before the fix

`tests/test_cl972_first_print_leg.py`, 14 collected: P1 backfill (SEEN_LATE, none FIRST_PRINT),
P2 correction with nothing kept (LOST, UNKNOWN), P3 correction kept (the as-of series equals the
first-printed series bar for bar) and its truncation rule, P5 field flip, the
republished-since-served and no-ledger plants; twins T1 daily appends (COMPLETE), T2 identical
republish, T3 rebuild of an unrestated file; end to end through `replay_judged`: a kept
correction's as-of figures equal the paper engine's on the first-printed series and differ from
today's, a lost one records UNKNOWN and no figure, no source records its reason; and the judge's
call passes `first_print_source`; `market_data.served_path` answers only for a served file. **On
the base 24840555 (an export of it with the first 14 tests copied in): 14 failed, 0 passed** (no
module, no argument; the twins test the same new mechanism). The 15th test, `served_path`, was
added with the correction above and fails on the base by construction (no such function).
**Built: 15 of 15 passed.**

### Break-test (step 14)

Reused holdout: the as-of replay reads the same window in the same act, one more paper run, never
a new look on the replay ledger (it writes only into a temporary store). Hindsight labels: the
same FILTERED labels as today's replay. Small N per cell: no statistic is formed from the leg.
Uncounted trials: none; nothing selects on the as-of figure. Cost differences: the same
`cost_side`. **A settled ruling it re-opens:** none; it is R-CL972-1 as ruled, and record-only per
CL-721 "a". **An existing module it duplicates:** none (S3 above); the gate's reference code moves
into one module and the gate stays as committed.

**Agreement:** the code (the built reader over the estate's own writer), the vault (R-CL972-1 as
ruled, decision 3 as corrected) and the research (no vendor vintages; snapshots the only route)
agree: the leg is honest and is UNKNOWN for every live window today. **Where they disagree:**
nowhere left on the build. The one open point is outside it: `kept_blocks` (R-F14L-1,
provisional) is not in the running release, so RESTATED_KEPT stays 0 until it is.
