# R-CL1003 — the forward record charges a verdict the cost of its own day (F230 / CL-1003)

Session A9, worktree wt-A9, 2026-12-02. Row CL-1003 (vault `05-build/open-items.md`, ~line 1599, OPEN, eng,
ruling "no"), on cluster F230-REJECTED-CELL-OUTCOMES, handed to A9 2026-11-30. Claimed at 65300e7a6
(`adaptive_apex/health/forward_separation.py::follow`). The order is the assistant's: CL-1016, then the
R-CL880-1 provisional build, then this row.

## Route (R4)

**The claim, with its file and quote.** `adaptive_apex/health/forward_separation.py` `follow`, line 309:
`cost_side = float((row.get("cost") or {}).get("round_trip_bps") or 0.0) / 2e4`. A row with no `cost` block is
charged 0. The shipped paper engine refuses that (`PaperMisuse: cost_side must be positive`), so the cell is
excluded and counted.

1. **Our own cached data** answered (`research/measure_cl1003_charge.py`, read-only on the live stores, run
   2026-12-02 with --as-of 2026-12-01; output kept at the scratchpad and restated below).
   - 3,403 verdicts of record: 1,031 carry a row cost and 2,372 do not.
   - Judged rows by month, both stores: every row before 2026-10-12 lacks `cost` (5,675 rows, from August).
   - From 2026-10-12, only `buy_and_hold` rows lack it: 204 rows, 2026-10-29 at the latest. Those are the
     hold route, given the charge by CL-503 on 2026-11-03 (91ff6263).
2. **The failing thing's own docstring.** `follow` says *"Never raises: a cell that cannot be walked carries
   its reason, and is excluded AND counted by the reader."* The exclusion is declared. Clause (c) applies: the
   declaration explains why the cell is absent. It does not say the zero charge is right, and the measured
   cost of the absence is 69% of the verdicts (the row's own figure).
3. **The provenance and its scope.** The `cost` block was born in the F10 fold of 2026-10-12 (9f8f39e2,
   addendum 685). Before that fold, creation charged *"a class interim keyed on the universe BUCKET'S NAME"*,
   and *"125 fx pairs and 4 crypto paid the equity 11.02 bps"* (addendum 685). No row recorded that charge, so
   the day's charge exists only in the code of the day, and the ruling says it was wrong.
4. **Who consumes the value.** `forward_separation.separation`, the H45.live reading of the creation doors
   (CL-880), and B7's nightly writer (`build_record_nightly`, PROVISIONAL, held). Neither decides anything
   (`decides: False`).
5. **The store that records what happened.** The judged-row stores, above: absent from August to 2026-10-12.
6. **The ledger.** Addendum 685's RULINGS R-F10-1..3 were RATIFIED (*"provisional rulings are ratified"*). They
   cover what creation charges a cell going forward: registry first, then a venue-measured block, then the
   matched interim keyed on the asset class, at USD 5,000. Nothing on the record rules what a reader of an
   OLD verdict charges.

The defect claim survives the routing. It is a defect, not a declared gap.

## Check what exists (S3, S4)

- `tools/capability_inventory.py --check` with each of "reprice", "price cell", "charge of record", "cost of
  record" and "judged cost": only `health/data_need.py` matched, and only in its docstring (it is
  unrelated).
- Grep for every caller of `registry_cost(`, `kind_interim(` and `prepare_instrument(` in `adaptive_apex/`,
  `scripts/` and `tools/` found 16 files.
- **`scripts/replay_cl219_passes.py` lines 92-103 is the precedent.** It re-priced pre-fold passes at
  `cell_cost.registry_cost` as of `run_on`. Where the pass predated the schedule it used the current
  schedule, *"said on the row"*. Where the registry had no schedule it SKIPPED the row and named it, *"never
  charged a guess"*. It covers the registry leg only.
- **`scripts/mc_f12_station_rejudge.py` `_rt_function`** re-runs the interim leg (`lb.cost_blocks_for`,
  `cc.peer_round_trips`, `cc.kind_interim`) at a row's `run_on`. It is a gate, so its code is gate-local.
- **Creation's full chain** (registry, then block, then kind interim, then the F93 conversion) is inline in
  `scripts/loop_background.py` `prepare_instrument`, lines 5454-5590. No function exposes it.
- `prospecting/cost_coverage.py` `measured_index` and `second_read` are bitemporal (*"a measurement taken
  after the as_of"* is not read), and `cost_registry` resolves by `known_by`. So the chain CAN be asked about
  a past day. The targeting table it starts from is undated, which is stated in the Pre-mortem.

## Differential

- **(a) Unrecorded charge, read as zero** (chosen). The reader has no charge for a pre-fold row, and nothing
  supplies one. It explains all 2,355 exclusions and their dates exactly: every one is a row without `cost`,
  and none is a row with it.
- **(b) The engine's positivity check is too strict.** Ruled out. A zero charge on a cell that traded is a
  wrong figure, not a strict check. The 976f85a5 measurement walked every cell only because it used a
  log-return convention that never charged at all. Changing the check to admit the build is forbidden by R3
  (*"Nothing about the check may be changed to accommodate the build"*).
- **(c) Re-price with the registry only, CL-219's precedent.** Measured and ruled out as the whole fix. The
  registry prices 4 of the 2,372 cost-less verdicts as of their own `run_on`, and 209 more only by a schedule
  registered later. The other **2,159 cannot be priced by the registry on either date**. On the day, those
  cells paid a venue block or a class interim. (c) would leave 91% of the gap open.
- **(d) Reproduce the day's own charge** (the pre-fold bucket-keyed constant, read from the code at the
  row's commit). Ruled out. It reproduces a charge addendum 685 ruled wrong (fx paid the equity 11.02 bps),
  and it would hand the reading the defect the F10 fold removed.

## Gap (R3)

**Missing:** a charge for a verdict of record whose row carries none. The charge should be the one
creation's ratified chain (R-F10-1..3) gives that cell AS OF its own day, known by that day, at the creation
notional. The cell should carry where its charge came from.

**What the system does today without it:** every judged row before 2026-10-12, and the hold route's rows to
2026-10-29, read as charge 0. The engine refuses them and the record excludes them. The doors' separation is
read on the 1,038 cells judged after October, never on the August and September refusals that are most of the
store.

## Classification (step 6)

The fix touches none of money, a venue order, the universe, compliance, a §51/§46.3 amendment, an
append-only rewrite, or an external send. Is it a NEW NUMBER in a decision path? No. The forward record
decides nothing (`decides: False`; H45: no path from a measurement to a threshold). The charge is computed
by the ratified chain, not chosen. Engineering's call, and the row says ruling "no".

**One limit is stated rather than ruled:** a cell priced after the fact is a reconstruction, not the day's
record. Every such cell says so (`charge_source`), and the separation can be read on row-charged cells alone.

## Pre-mortem

**Assume this failed in a month. Why?**
- (i) **The re-priced charge drifts from what creation would have charged.** The registry has been
  restated: XAUUSD's schedule is now known only from after 2026-10-14, a day whose row charged 14.48 bps; and
  CHFZAR v3 answers 12.31 bps for 2026-10-26, where the row charged 9.709. That is CL-779's ground (A13, the
  priced span). The guard is the equivalence measurement on the 1,031 rows that DO carry a charge: the
  re-pricer's error is measured there, not assumed.
- (ii) **The targeting table is read as it stands today.** An instrument targeted only later gets a block it
  did not have on the day. Each block is still dated by its own measurement (`measured_index`), so only
  membership leaks, and the equivalence measurement catches it where it moves a charge.
- (iii) **The extraction changes what creation charges.** Moving the inline chain into one function changes
  the live loop's code. Guard: a byte-equal pin over a grid of cells, before and after, run against the
  loop's own `prepare_instrument`.
- (iv) **A reader pools re-priced cells as if they were recorded.** Guard: `charge_source` on every cell, and
  the reading states how many cells it re-priced.
- (v) **The walk gets slower.** Pricing one cell runs the block loader once per day (it is cached per date in
  `_COST_BLOCKS`). The cost of 2,372 pricings is measured, not assumed.

## Own measurement (step 10)

Derived from data, read-only on the live stores under `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod`
(`data/loop_state/bg_failures.jsonl`, `bg_passes.jsonl`, `data/cache/*_daily.csv`), by
`research/measure_cl1003_charge.py --as-of 2026-12-01`, 2026-12-02, at 065d11ec:
- verdicts of record: 3,403; with a row cost, 1,031 (class_interim 983, venue_measurement 30, registry 18);
- without a row cost: 2,372. The registry prices 4 of them as of `run_on` (known_by on or before it), and
  209 only as of 2026-12-01. **2,159 it cannot price on either date.**
- **The registry leg's equivalence, on the 18 rows whose recorded charge was the registry's:** 10 match
  exactly. MCK.US and AIQUY.US are off by up to 0.003 bps (the share price: the cache's last close against
  the cell's). CHFZAR is off by 2.6 bps (restated, v3). XAUUSD is now unpriced on its day (restated). Max
  |difference| 2.6 bps.

## Research (graded)

This is a question of imputing a missing transaction cost for an old observation, and the estate already
read the primary literature on it under F10 (`research/F10-literature-leg.md`, full text quoted there). The
rows below are quoted from that leg. They were not re-read today.

| Grade | Source | What it says, quoted from full text | Used |
|---|---|---|---|
| A | Novy-Marx, R. & Velikov, M. (2016), "A Taxonomy of Anomalies and Their Trading Costs", *RFS* 29(1):104-147 (read as NBER WP 20721, printed pp.8-9; sells nothing) | *"Each missing transaction cost observation is then replaced with the estimated cost of trading the nearest match stock for which a direct trading cost estimate is available."* / *"...the matching procedure yields similar costs ... with no obvious biases in either direction ... the difference in the estimated monthly transaction costs averages less than one basis point per month."* | **The method's shape.** A missing cost is imputed, not set to zero and not refused. The imputation is validated against the observations that carry a direct estimate. Here those are the 1,031 verdicts with a recorded charge (Own measurement, fidelity). |
| A | Detzel, A., Novy-Marx, R. & Velikov, M. (2023), "Model Comparison with Transaction Costs", *JF* 78(3):1743-1775 (abstract only, via RePEc) | *"Failing to account for transaction costs materially impacts inferences drawn when evaluating asset pricing models, biasing tests in favor of those employing high-cost factors."* | **Why the excluded cells matter.** A comparison that drops or zero-charges part of the sample is biased, not just smaller. Abstract only. |
| A | Chen, A.Y. & Velikov, M. (2023), "Zeroing in on the Expected Returns of Anomalies", *JFQA* 58(3) (read as FEDS 2020-039, printed p.17) | *"Trading costs are extremely right-skewed ... the mean spread paid by anomaly strategies in 2014 is 67 bps, more than 4 times the average NYSE spread of 16 bps."* | **Against a flat fallback.** A single class figure for the 2,159 cells the registry cannot price would understate exactly the costly tail. The chain's per-instrument blocks and matched interim are used instead. |
| D | `scripts/replay_cl219_passes.py` lines 92-103 (our own code, 2026-10-14) | the replay re-priced at the registry as of `run_on`; where the pass predated the schedule, at the current schedule *"said on the row"*; where the registry had none it SKIPPED the row, *"never charged a guess"* | **The other way.** Refuse rather than reconstruct. |

**The source that argues the other way, and why it does not carry here.** CL-219's replay refused every
instrument the registry could not price. That was right for its question: whether a door would have refused a
PASS that was about to be sized. A wrong charge there moves money. Here nothing is decided (`decides: False`).
The refusal is itself the measured bias: 69% of the verdicts, all before October. And the chain the
reconstruction uses is the ratified one (R-F10-2: *"an instrument with neither a registry schedule nor a
venue measurement is charged the matched interim"*), which is the NMV method, not a guess. Its error is
measured, not assumed (Own measurement, fidelity), and every re-priced cell says so.

## Reconciliation

- **Code (what runs):** `follow` charges the row's cost or 0. Creation's chain exists only inline in
  `prepare_instrument`, and nothing else can ask it about a past day.
- **Vault and ruling (what was intended):** CL-880 and H45 say the live half reads every daily verdict of
  record (*"the forward record of every judged daily cell"*, the module docstring). R-F10-1..3 say how a cell
  is charged. Neither says that a verdict judged before the fold may go unread.
- **Research (what is known):** impute a missing cost by the nearest measured match and validate the
  imputation on the observations that carry one (NMV 2016).

**Where they disagree, and why.** The code reads a third of what the ruling covers. That is an **unbuilt
intent**: CL-880's build met the cost-less rows after the fact (the 976f85a5 measurement walked them on a
convention that needed no charge), and the shipped engine's positivity check exposed it. It is not a stale
document, and not an overturned assumption.

### Own measurement, second leg: the re-pricer on the live stores

Derived from data, read-only, by `research/measure_cl1003_reprice.py --as-of 2026-12-01`, 2026-12-02. This
tree's `charge_for` (creation's `price_cell` underneath) ran against the live stores, with the process in
the live root and `loop_background.REPO` bound to it. Record kept at the scratchpad
(`reprice_all2.json`); its figures are restated here.

- **Reach, on the 2,372 verdicts without a row charge:** 2,371 priced (class_interim 2,362,
  venue_measurement 5, registry 4). One is not priced: SAR.US has no universe entry. It is excluded and
  counted with that reason.
- **Fidelity, on the 1,031 verdicts WITH a row charge** (the charge removed, re-priced at the row's own
  `run_on`, compared with what was recorded):

  | recorded source | n | within 0.01 bps | within 1 bps | within 10% | max abs bps | mean signed bps |
  |---|---|---|---|---|---|---|
  | registry | 18 | 16 | 16 | 16 | 3.46 | -0.05 |
  | venue_measurement | 30 | 27 | 28 | 29 | 3.00 | +0.03 |
  | class_interim | 983 | 686 | 704 | 757 | 170.88 | +4.08 |

- **By ISO week of the verdict** (all sources). Exact agreement starts once the interim rules stopped
  changing:

  | week | n | within 1 bps | max abs bps | mean signed bps |
  |---|---|---|---|---|
  | 2026-W42 | 19 | 10 | 52.31 | -0.45 |
  | 2026-W43 | 52 | 28 | 61.86 | +13.43 |
  | 2026-W44 | 87 | 50 | 49.54 | +3.33 |
  | 2026-W45 | 79 | 56 | 88.87 | +5.04 |
  | 2026-W46 | 505 | 379 | 170.88 | +4.52 |
  | 2026-W47 | 258 | 194 | 104.75 | +1.36 |
  | 2026-W48 | 21 | 21 | 0.16 | -0.03 |
  | 2026-W49 | 10 | 10 | 0.00 | 0.00 |

  **Reading.** The re-pricer reproduces creation's charge exactly where the rules have not changed since the
  verdict (31 of 31 from W48 on). Every miss before that is a verdict judged under an interim rule ruled
  later. Examples from the record: AMADY.US and 1177.HK were recorded at the old 11.02 bps constant and now
  take the US and non-US derivations of CL-284 and F82 / CL-282 (40.94 and 31.70 bps). DOGE-USD.CC
  (247.18 to 194.88) and XAUUSD (14.48 to 11.02; its registry schedule was restated, CL-779) move the other
  way. **So a re-priced charge is TODAY'S RATIFIED RULES ON THE DAY'S DATED INPUTS, never the day's own
  charge.** Before the fold the day's charge was the bucket-keyed constant, ruled wrong (addendum 685). On
  average the rules of today charge MORE (+4 bps mean on the interim cells), which is the conservative
  direction for a reading of what a door refused.
- **Time:** a median of 0.042 s per pricing, max 0.34 s, 126 s for all 3,403. The walk's 3.05 h (the row's
  figure) is the engine's, not the pricing's.

## Contract (step 11)

`fix_loop.py diagnose` REFUSED this row (*"CL-1003 is not a live row in the queue (state absent); only the
checker opens rows"*): it is door-logged, as CL-1016 was. So the contract is written here and scored by hand
at the close.
- **Goes quiet:** the forward record's `excluded_and_counted` key *"PaperMisuse: cost_side must be
  positive"*. 2,355 on the 2026-11-29 measurement; expected 0 on the next record built from the release.
  The remaining exclusions are named: no forward bar yet, and "no charge at the verdict's day" (SAR.US, 1).
- **Must not move:** every cell whose row carries a charge (`charge_source` "row", byte-equal `cost_side`).
  Creation's own charge (`price_cell` is a lift; the fold into `prepare_instrument` is pinned equal). The
  R-CL880-1 B7 nightly tests (`tests/test_rcl880_1_nightly_forward.py`) and the CL-880 tests.
- **By:** the first forward record written after this lands and the nightly's live act is allowed
  (R-CL880-1's ruling holds `NIGHTLY_WRITES`). Until then, by the next hand-run `scripts/forward_follow_record.py`.

## Plant and twin (step 12)

`tests/test_cl1003_forward_charge.py`, 5 nodes, written before the fix and run on HEAD 065d11ec's
`forward_separation.py`. Three plants RED there (`TypeError: follow() got an unexpected keyword argument
'specs'`); the fourth is RED by construction (no `price_cell` on HEAD).
- `test_cl1003_plant_a_costless_verdict_is_walked_at_its_own_days_charge`
- `test_cl1003_plant_the_reprice_reads_no_bar_after_the_verdict`
- `test_cl1003_plant_an_unpriceable_verdict_is_excluded_with_its_own_reason`
- `test_cl1003_plant_price_cell_answers_the_registry_for_a_registry_instrument`

The twin `test_cl1003_twin_a_row_charge_is_used_unchanged_and_never_repriced` calls `follow` exactly as
before. Its first run on HEAD failed on the plant file's reference to a new constant, which I fixed in the
twin, so it now runs on HEAD; after the fix it makes the loop's pricer raise if it is reached.

## Simulation (step 13)

**Simulation leg (planted run):** tests/test_cl1003_forward_charge.py

No threshold, door or decision figure moves. The charge is computed by the ratified chain (R-F10-1..3), not
chosen, and the forward record decides nothing. So no Monte Carlo is owed. Synthetic worlds could not show
whether the reconstruction tracks creation's real charge. The validation is on the store: fidelity on the
1,031 recorded charges, exact on all 31 verdicts judged since the rules last changed. **Scenario coverage
against the research:** NMV validate the imputation against direct estimates (done, by source and by week).
Detzel et al.'s bias from a dropped subsample is closed by reach (2,371 of 2,372). Chen & Velikov's
right-skewed tail: the chain prices per instrument, and the max re-priced charges sit in that tail
(DOGE-USD.CC 194.88 bps).

## Break-test before adopting (step 14)

- **Reused holdout:** none. Nothing is fitted; the charge is computed.
- **Hindsight labels:** one, bounded and named. The rules are TODAY'S, applied to dated inputs. The registry
  resolves by `known_by` and blocks by measurement date, but the targeting table's membership and the
  universe's `trade_via` are read as they stand. The fidelity table measures what that costs: exact from W48
  on, up to 170.9 bps on single cells before it. Every re-priced cell carries `charge_source
  "repriced_at_verdict"` and its basis, so a reading can be taken on recorded charges alone.
- **Small N per cell:** registry n=18 and venue n=30 are small and stated. The interim n=983 carries the
  claim.
- **Uncounted trials:** two measurement runs, both kept (`reprice_all.json` and `reprice_all2.json`, the
  second adding the by-week split; identical in every shared figure).
- **Cost differences:** this IS a cost change for 2,371 cells, from refused (no walk) to the chain's charge.
  The re-priced cells charge more on average than their recorded neighbours would have (+4 bps), the
  conservative side.
- **A settled ruling it re-opens:** none. R-F10-1..3 are applied as ruled. CL-219's skip-unpriced rule was
  for a sized PASS, which decides money, and this reading decides nothing (Research, the other way). CL-779's
  restated registry is A13's and is not touched.
- **An existing module it duplicates:** none, after the fold-in. `price_cell`'s body IS `prepare_instrument`'s
  inline F10 block, MOVED: 163 lines byte-equal to that block at d955ce73 (checked line by line, CRLF
  normalised), with `prepare_instrument` now calling it. A2 released the function after landing F18 at
  d955ce73. The interim draft of this build carried a condensed copy beside the inline block. The focused
  set caught it: `tests/test_cl282_non_us_equity_cost.py::test_the_creation_loop_opts_in_at_both_calls`
  counts exactly two opted-in interim calls in the file, and the copy made three. That test was not touched;
  the fold-in restores two.
  `universe_specs` composes the library's own `merge_universes` in `main`'s precedence; `main`'s copy is A3's
  claim and is not touched.

## Triangulation (step 15)

**Agreement:** the code (the zero charge at `follow` line 309), the store (every row before the fold lacks
`cost`; 2,355 exclusions, all of them cost-less rows) and the research (impute by the matched chain,
validated on direct observations) agree on the gap and the fix. **They disagree on one thing, and it is
recorded:** the reconstruction is not the day's charge. The store shows the interim rules changed under the
verdicts of W42-W47, and the fidelity table shows the size of that. The research's validation standard
(NMV: under one basis point a month) is met only where the rules stood still (W48 on).

## The build (step 17)

- `scripts/loop_background.py` `price_cell` and `CellPrice`: creation's F10 chain moved verbatim out of
  `prepare_instrument` into one function, asked as of a day; `prepare_instrument` calls it with the same
  arguments the block read (`sym`, `spec`, `cls`, `run_on`, its fetched `series`).
- `adaptive_apex/health/forward_separation.py`: `charge_for` (the row's charge, else `price_cell` as of the
  verdict's day on the bars up to it); `universe_specs` (the root's merged universe); `follow` takes
  `specs`/`pricer` and records `charge_source` and `charge_basis`; `build_record` prices from its own root's
  universe; `follow_windowed` passes its keywords through. The B7 nightly calls are unchanged (they run from
  the release, whose REPO is the root).
- **What it does that the check does not require:** the plants need a cost-less verdict to be walked at a
  supplied charge. The build makes that charge creation's own, as of the verdict's day, through the same
  code that charges a new cell. It also says on every cell where its charge came from, so a reading can
  separate the recorded from the reconstructed.
