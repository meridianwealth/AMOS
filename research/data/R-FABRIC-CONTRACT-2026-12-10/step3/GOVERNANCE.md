# Step 3 — GOVERNANCE tier (C-G1 to C-G22, ACTIVE parts only)

Read-only investigation, 2026-12-10. Code: `C:/dev/AdaptiveApex/wt-A6` (HEAD b9207645). Live stores:
`C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/`. Skipped: C-G6 (RETIRED), C-G3's corporate-event
half (RETIRED), C-G14's scoring half (PLAN, X2). Section 4 refinements applied (C-G2/Q8, C-G15/Q2,
C-G16/Q4, C-G20/Q20, C-G21/Q17). "Vacuous" below means the pass condition holds only because the
mechanism never acted; it is stated, not hidden.

Ledger figures are from one full stream of `data/prospecting/fabric_ledger.jsonl` (159,234 rows, 0 bad
lines, 2026-09-01 to 2026-12-10): LOOK 103,545 (sentinel 93,838, hand_off 9,707), ACQUISITION_PROPOSAL
24,644, ACQUISITION_FETCH 25,191, INDEX_VALUE 4,731, FOCUS_DECISION 968, SHADOW_CHALLENGE 122,
SHADOW_PROMOTION 31, BUDGET_REALLOCATION 2; PIN 0, PARK 0, SCREEN_VERDICT 0.

## 1. Grades

| Clause | Grade | Evidence |
|---|---|---|
| C-G1 lookup order | **met** | Code: `adaptive_apex/prospecting/screening_gate.py:171-196`, `if cached is not None and cached.bucket == REJECTED_PERMANENT: return cached` → ratio shelf → `APPROVED and on <= cached.valid_until` → "3 — neither: screen NOW" → `self.buckets.put(verdict)`. Only approved/pending nodes are looked at: `emission.py:409` `if verdict.bucket in (APPROVED, PENDING): routed.append(...)`. Store: 16 `rejected_permanent` verdicts in `screen_buckets.json`, **0** sentinel LOOKs ever on any of them (`universe_buckets.py`). |
| C-G2 (Q8) screen at first touch, remember; nothing past creation without a dated PASS | **unmet** | First-touch half met: 0 of 1,187 nodes in `universe_u-2026-12-10.json` lack a verdict; 1,279 verdicts, 0 missing `screened_on`/`basis`. Q8 half: of 49 tester strategies (46 instruments), **1 confirmed violation** (BH-ISUS-001: `screening_register.jsonl` row `"instrument": "ISUS", "verdict": "FAIL", ... "screened_on": "2026-08-28"`; testing `verified_on` 2026-08-30, paper from 2026-09-01; first PASS is the ratification `"operator ruling 2026-11-19, R-CL850-1 (A)"`), **7 unmeasured** (verdict history overwritten), 41 PASS-before-move. No code at the move checks a verdict: grep for `screen_buckets|screening_register|sharia` over `adaptive_apex/testing/` and `scripts/loop_tester.py` returns no screen-verdict read. Detail in check (c). |
| C-G3 quarterly re-screen (quarterly half only) | **unmet** | Code sets the window: `run_prospecting.py:173-177` (valid_until = quarter end) and re-screens on touch when lapsed (`screening_gate.py:177`). But re-screen happens only on touch of a snapshot node, and the creation bridge ignores the window: `creation_universe_sync.py:72` `elif v.get("venue") == "ibkr" and bucket == "approved":` (no `valid_until` test). Store: **74** `approved` verdicts with `"valid_until": "2026-09-30"` (all `*.FOREX`, ibkr, screened 2026-09-09), none in today's snapshot, so never re-screened; **74 of 74** are in `instrument_universe_synced.yaml` (e.g. line 4847 `symbol: AUDEUR.FOREX`), 71 days past validity. No `rejected_ratio` verdicts exist (0), so the ratio half is vacuous; permanent never re-screened (code step 1; met). |
| C-G4 FAIL is a routing event; screening yield feeds the index | **unmet** (half) | Routing half met: route never raises ("Never raises on a FAIL", `screening_gate.py:166`); 101 daily snapshots 2026-09-01..12-10, every day ticked despite 16 FAILs. Index half unmet: `PatchEvidence` (`attention_index.py:117-137`) has no screening-yield field; **0 of 4,731** INDEX_VALUE `ev_basis` strings contain "screen" (`g7_g13.py`). |
| C-G5 pre-screener lowest priority, sub-reserve only, patch order, equities only after B1 | **met (vacuous)** | Code: `pre_screener.py:91-95` yields when any dual price > 0; patch-index order `pre_screener.py:65-69`. Store: **0** `SCREEN_VERDICT` rows ever (the pre-screener's only ledger write, `pre_screener.py:99-104`). It can never act: `run_tick` routes every snapshot node first (`emission.py:405-406` `for node in snapshot.all_nodes: verdict = gate.route(...)`), so `untouched_queue` (`gate.buckets.get(...) is None`) is always empty. Code gap: `untouched_queue` has no equity/B1 exclusion. |
| C-G7 never raise envelope; breach halts | **met** | No code writer of `envelope_phase1.json` (grep over adaptive_apex/, scripts/, tools/: readers only; file mtime 2026-09-02). `budget_governor.py:153-160` raises `EnvelopeBreach` ("Fail-closed: new looks halt"). Store Σ cost_vector all time: data_fetch_cost 903 (max 414 in one day, 2026-09-18, vs ceiling 100,000/day), pilot_capital 0.1512 vs 1,000 GBP, calendar_time 0 vs 1; 0 `acqfetch-refused` rows, so no breach ever occurred (halt half vacuous). |
| C-G8 inner ceilings re-allocated continuously, smoothed, rate-limited | **unmet** | `budget_governor.py:222` `update_dual_price` exists but nothing calls it (grep `update_dual_price` over adaptive_apex/, scripts/: only the definition and `health/benchmark.py:3060` "BudgetGovernor.update_dual_price is built and tested and no tick or sweep calls it; every dual price is 0.0 for ever" = logged CL-1142). Store: **2** BUDGET_REALLOCATION rows ever (`2026-09-02-ohlcv-refetch`, `2026-09-03-probe-gbp10`), neither an inner-ceiling move. |
| C-G9 look only above the dual price; never a fixed number | **unmet** | The reserve test runs (`budget_governor.py:162-169`, `focus_allocator.py:377`, `emission.py:288`) but `self.dual_prices = {k: 0.0 ...}` (`budget_governor.py:128`) is never updated (C-G8), so the reserve price is the fixed number 0.0 on all 968 focus decisions and every fetch; the allocator's look cost is zero too (`focus_allocator.py:375` `cost = dict(next_level_cost or {k: 0.0 ...})`). |
| C-G10 cost vector on every look | **met** (with a caveat) | Store: 0 of 103,545 LOOK rows lack `cost_vector`. Code: `emission.py:467` `cost_vector=dict(_ZERO_COST)`. Caveat (confirmed defect 6): compute/tokens are written as `0.0` while the same row's findings say "compute UNMETERED this phase (envelope draft gap), not a measured zero". |
| C-G11 zero trials at L0/L1; L2+ in the trial registry | **met (vacuous for L2+)** | Store: LOOK stages are only `sentinel` (L0, 93,838) and `hand_off` (9,707, creation's registered strategies joined from `kc4_pool.jsonl`); Σ `test_budget_trials` = 0.0. The fabric made **0** L1/L2+ looks (no other stage); `fresh_screen`/`light_scan` are imported only by `scripts/mc_edge_screen.py`. |
| C-G12 PIN/PARK any time, reason, shown on table | **unmet** | Record type exists and reason is enforced (`fabric_ledger.py:182`), and `emission.py:362-370` folds it. But no code writes a PIN or PARK (grep `FabricEvent.PIN|FabricEvent.PARK` over adaptive_apex/, scripts/, tools/: only the reader `emission.py`); a PARK is never shown, its rows are dropped: `emission.py:488` `if lane_entry is not None and lane_entry.event is FabricEvent.PARK: continue`; `TargetingRow` has `pinned`/`pin_reason` and no park field. Store: 0 PIN, 0 PARK in 159,234 rows; 0 pinned rows in today's table. |
| C-G13 decisions ledgered at decision time | **met** | Store: `recorded_on == occurred_at` for 93,838/93,838 sentinel LOOK, 4,731 INDEX_VALUE, 968 FOCUS_DECISION, 122 SHADOW_CHALLENGE, 31 SHADOW_PROMOTION, 2 BUDGET_REALLOCATION. The 9,707 hand_off LOOKs are recorded after `occurred_at` by design: they record creation's act at the next sync (`handoff.sync`), not a fabric decision. Screening verdicts are not ledgered (0 SCREEN_VERDICT; not in this clause's list). |
| C-G14 EV beside every focus decision; shadow record kept (EV half) | **met** | Code: `focus_allocator.py` appends `expected_value=iv.value, ev_basis=iv.basis`. Store: 968/968 FOCUS_DECISION rows carry a non-null `expected_value` and non-empty `ev_basis`; 122 SHADOW_CHALLENGE rows kept. |
| C-G15 (Q2) the named write set | **unmet** | See check (a): 7 store families written outside the list (data/cache, data/compliance x2-3, data/health x3-4), and 4 listed stores the fabric's code never writes (`crowding_gate.json`, `exploration_slice.json`, `envelope_phase1.json`, `fabric_run.log`). Scorecard: **0** writes (no "scorecard" in any fabric writer; only the docstring `prospecting/__init__.py:10`). |
| C-G16 (Q4) Rule A: no self-computed performance figure | **met** | See check (b). No fabric record carries a strategy return, Sharpe or P&L figure the fabric computed; ranking inputs are sentinel vol, an anomaly flag (price-tail statistic), dollar-volume capacity and creation-handed counts. Store: `presence_records.json` 8,717 records, keys are counts/dates/hashes only, 0 P&L fields. |
| C-G17 no held-out reads | **unmeasured** | Code: the fabric runs no fresh presence screens (tiers in store: recut 8,705, documented 12, fresh 0); `fresh_screen.py:26` "this module never touches a holdout and cannot know one". The store cannot show it: presence dates are recut stamps (`presence_seeding.py` note "dates span the ledger's life, stamped at recut"), not data windows. Searched: `grep -i "held.out|holdout|embargo"` over adaptive_apex/prospecting, run_prospecting.py, loop_fabric.py (no held-out calendar read anywhere in the fabric). See UNCONFIRMED 1. |
| C-G18 survivorship: never drop from sentinel history | **unmet** | Store: 1,205 instruments ever in a snapshot, **18** absent from `universe_u-2026-12-10.json`, all last seen 2026-11-19 with `"status": "listed"` (AUD.US, BRL.US, CAD.US, CHF.US, CNY.US, DFKUY.US, EUR.US, HKD.US, JPY.US, KVUE.US, MYR.US, SAR.US, SEK.US, THB.US, TWD.US, EUREUR.FOREX, GBPGBP.FOREX, USDUSD.FOREX); every node in every snapshot is `listed`. Code: `adaptive_apex/prospecting/departures.py` (the departure path, `DELISTED = "delisted"`) has no importer in adaptive_apex/ or scripts/. |
| C-G19 dual versioned taxonomy, drift recorded | **unmet** | `adaptive_apex/prospecting/taxonomy.py` has no importer (grep) and is not in the fabric's census reach (218 files); no taxonomy store in `data/prospecting/` (listing). Nodes carry one semantic `segment` (e.g. `"segment": "unclassified"` for KR equities). |
| C-G20 (Q20) catalogue metadata; WATCH floor ~10 FX, ~10 commodities | **unmet** (floor met, metadata unmet) | Floor: see check (d), 73 FX and 21 commodities watched today. Metadata: 1,187/1,187 nodes carry catalogue keys `('bar_sizes', 'research_symbol', 'source')` only; no fields, depth, fetch cost or licence. |
| C-G21 (Q17) harmony3 figures context only | **met** | grep -i harmony over adaptive_apex/prospecting, run_prospecting.py, loop_fabric.py: one docstring line (`family_coverage.py:7` "The harmony sim measured the stake: 91% vs 39%"), no threshold or gate. Ledger carries no harmony figure. Note (fact, not a grade): `adaptive_apex/research/design_sims/harmony3.py` IS on this machine (added 9836fa79, 2026-09-09), contrary to the design comment "harmony3.py not on this machine" and `design_sims/PROVENANCE.md:15` "harmony3.py seeds 0–59 (ABSENT)"; Q17's premise that it cannot be re-run here is stale. |
| C-G22 stamps never gate; judge no access | **met** | Code: stamps computed after sort and cut (`emission.py` "computed AFTER the sort and the top_n cut, so they structurally cannot gate or rank anything"); only consumer in creation is a stable re-order "NEVER a filter" (`research/creation_feedback.py` `prior_order`); `boundary_learning.py:196` reads them for weight classes. `research/judge.py` import closure (168 files, `import_closure.closure`) does not contain `condition_stamps.py` or `creation_feedback.py` (`g22.py`). |

## 2. Special checks

### (a) C-G15 — the write set against the code

Method: `store_write_census.loop_reach("scripts/loop_fabric.py")` (218 files, launches
`scripts/run_prospecting.py`) plus `write_sites`; because `write_sites` deliberately skips
`durable_replace` calls, every `_dr.write_text/_dr.write_bytes/open_append/append_line` call in the reach
was then traced from `run_prospecting.main` and `loop_fabric.one_cycle` to the ones actually called.
Store mtimes/rows confirm each.

**Written by the fabric and on the list:** targeting_table.json (`emission.py` save_table;
`run_prospecting.py:593`), fabric_ledger.jsonl, frontier.json (`run_prospecting.py:413`),
screen_buckets.json (`:486`), table_k.json (`:106`), gate_feedback.json (`:529`), universe_u-*.json
(`:253`), index_boundary_fits.jsonl (`pass_yield.py:206`), decay_flags.json / bucket_odds_v1.json
(`boundary_learning.py:252,265`, every tick), router_credits.jsonl / stamp_weights.json /
bucket_cut_v1.json (`boundary_learning.py:286,312`, `ba.save`, phase boundary only; mtimes 10-01/10-03),
presence_records.json (`loop_fabric.py` `_presence`), loop_progress.jsonl (`loop_fabric.py:192`).

**Written by the fabric, OUTSIDE the list (each a breach under Q2):**
1. `data/cache/<SYM>_CC_daily.csv` + `.provenance.json` (governed fetch, `emission.py:247` `get_daily(..., fetched_on=on)`); live: `BREV-USD_CC_daily.csv` mtime 2026-12-05 00:47 = ledger row `2026-12-05-acqfetch-BREV-USD@kraken` "fetched 340 daily bars". 775 successful fetches recorded (09-08 181, 09-09 178, 09-18 414, 10-21 1, 12-05 1).
2. `data/cache/kraken_asset_pairs.json` (`kraken_listing_feed.py:32,113`); mtime 2026-12-10 00:43 (tick time).
3. `data/compliance/kraken_listing_queue.jsonl` (`kraken_listing_feed.py:31,132`); last row `"first_seen": "2026-12-09"`.
4. `data/compliance/review_queue.jsonl` (`run_prospecting.py:245` `review_queue_path=REPO / "data" / "compliance" / "review_queue.jsonl"`, written at `screening_gate.py:546,579`); mtime 2026-10-03.
5. `data/health/lineage.jsonl` (`run_prospecting.py:483` `record_cycle("fabric.loop", ...)`); last row `"task": "fabric.loop", "tick": 20261210`.
6. `data/health/activity_stamps.jsonl` (`loop_fabric.py` `stamp_act(..., store="data/prospecting/fabric_ledger.jsonl")`); 109,645 such rows.
7. `data/health/runtime_reach.jsonl` (`loop_fabric.py` `arm("prospecting", ...)`/`cycle_done`); 205 "prospecting" rows in the last 20 MB.
8. Conditional: data/health freeze refusals (`run_prospecting.py:379` `record_refusal`, only when level_moves is frozen); `data/compliance/dossiers/futures_*.json` site exists (`screening_gate.py:448`) but no futures screener is registered in the runner's gate (not observed).

**Listed, but the fabric's code does not write them:** `crowding_gate.json` (writer
`crowding_harness.run_gate`, not in the reach, no caller in adaptive_apex/ or scripts/; mtime 2026-09-02),
`exploration_slice.json` (writer `exploration_slice.build_slice`, no caller; mtime 2026-09-04),
`envelope_phase1.json` (no code writer; operator-logged 2026-09-02), `fabric_run.log` (stdout redirect in
`scripts/daemon_manager.py:82`, not fabric code; 0 bytes, mtime 2026-09-08).

**Who writes the two universe YAMLs: the fabric, and only the fabric.**
`instrument_universe_discovered.yaml`: `catalogue_discovery.write_discovered` (`catalogue_discovery.py:516`), whose ONLY caller is `scripts/run_prospecting.py:200`. `instrument_universe_synced.yaml`: `creation_universe_sync.write_synced` via `sync_and_report` (`creation_universe_sync.py:107,131`), only caller `run_prospecting.py:562`. Both write only on change ("same content -> no rewrite"), which is why both last changed 2026-11-20 (`# synced_on: 2026-11-20`) although the fabric ticks daily. `catalogue_discovery.py` is a library the fabric calls, not a separate writer.

### (b) C-G16 Rule A — is any performance figure in a fabric record self-computed?

No. The code that builds the ranking records:

- `rank_basis` (`adaptive_apex/prospecting/emission.py:523-526`):
  `rank_basis=(f"L0 sentinel v1 rank {i + 1}/{n}: " f"{'PINNED; ' if pinned else ''}daily vol " f"{reading.daily_vol:.5f} over {reading.bars_used} " f"bars; {ordering_note}")`, with `index_value=reading.daily_vol`; sort `emission.py:497-499` `(not r[3], patch_rank.get(r[0].patch_id, 10 ** 6), -(r[2].daily_vol or 0.0))`.
- `ev_basis` (`adaptive_apex/prospecting/attention_index.py:210-219`):
  `value = (shrunk * extract * (1.0 - crowding) ** CROWDING_EXPONENT * depletion + bonus)`; `basis = (f"shrunk yield {shrunk:.4f} (w={w:.2f} toward pool " ...)`. Its inputs (`run_prospecting.py:355-363`): `looks=looks + patch_att.get(p, 0), finds=float(finds + patch_hits.get(p, 0))`, where `finds` = sentinel `quality_passed and anomaly_flag` (|log return| ≥ `ANOMALY_SIGMA = 6.0` σ, `sentinel.py:47,209-213`: a price-tail statistic, "an attention signal, not a verdict") plus creation's recut presence hits; capacity from median dollar volume. Under `--index-terms fh300` (`pass_yield.apply`) `finds` becomes the judged-pass rate from presence `n_passes` (creation's `"judged: PASSED"` outcomes, `presence_seeding.py:83`), i.e. a figure handed back after the judge (Rule B).
- `presence_records.json`: 8,717 records; keys `data_snapshot_hash, family, first_attempt_on, instrument, last_attempt_on, n_attempts, n_hits, n_passes, note, present, source_citation, statistic_basis, tier, trial_ids`. Regex scan for sharpe/pnl/profit/return/drawdown/t_stat: only two literature titles in `source_citation` (Jegadeesh 1990, Fama-French 1992) and an instrument name containing "alpha". No P&L number.
- `targeting_table.json` (120 rows): the only "return" hits are the stamp basis text `"median |log return| share"` (120, a movement stamp computed after the cut) and one screen_ref text. No performance figure.

Rule B caveat: see UNCONFIRMED 1 (judged outcomes read without the open-batch guard).

### (c) C-G2 / Q8 — PASS dated before the move into testing / paper / live

Population: `data/tester/registry.jsonl` (49 strategies, 46 instruments; move = `verified_on`); paper start
= first `t1_state.jsonl` row with a `last_date` (all 49). Live: `t2_status.json` shows `live_n: 0` in every
exchange-rate line, so no live move. PASS sources: `screening_register.jsonl` PASS rows, `screen_buckets.json`
approved (current verdict only), `equity_screen.TABLE` PASS rows (date parsed from the note),
`review_queue.jsonl` `admitted_on`, and the git-tracked `screen_buckets.json` history (`git show` of 7
commits 2026-09-03..10-08, read-only into the scratchpad).

- **41 strategies: PASS dated on or before the testing move** (36 from current stores; 5 more proven from git history: CHFSGD.FOREX, CHFZAR.FOREX, MXNZAR.FOREX x2 approved in 045b74be `"screened_on": "2026-09-09"`, ABBN.SW in 8534875c `"2026-09-09"`).
- **1 confirmed violation: BH-ISUS-001 / ISUS.** Only verdict on record before the move is `"verdict": "FAIL" ... "screened_on": "2026-08-28"`; testing 2026-08-30, paper 2026-09-01; first PASS `2026-11-19` (`"operator ruling 2026-11-19, R-CL850-1 (A) ... The 2026-08-28 FAIL described a different fund"`). It predates the fabric (records start 2026-09-01) and was later corrected by ruling, but on the record it moved with no PASS before it.
- **7 unmeasured** (S-BG-10385 009150.KO, S-BG-10696 AIQUY.US, S-BG-10924 ATEYY.US moved 2026-09-18; S-BG-11265 CHRW.US 09-19; S-BG-12567 DPLM.LSE 09-21; S-BG-14325 MCK.US 09-23; S-BG-15164 PSO.US 09-25). Each first entered the fabric universe on 2026-09-18 (first row `2026-09-18-s2-sentinel-<sym>@ibkr`); current basis "catalogue discovery (addendum 231): PASS-business+index" with `screened_on` 2026-10-01 (the quarter re-screen overwrote the first verdict); absent from git 7aabe53d (09-16) and no commit between 09-16 and 10-08. Three moved the same day the fabric first touched them (order unrecorded); four moved 1-7 days after first touch. Why unmeasurable: `screen_buckets.json` keeps only the current verdict and the ledger records no SCREEN_VERDICT (0 rows), so a PASS date before 10-01 is not on any store.
- Violation count: **1 confirmed, 7 unmeasured, of 49.** No FAIL-after-hand-down case exists (all 16 rejections dated 2026-09-01, first touch).

### (d) C-G20 — today's WATCH counts (screened AND scored daily) vs ~10 / ~10

2026-12-10: **FX 73 watched** (76 nodes, 76/76 `approved`, 76 sentinel LOOKs, 73 `quality=PASS`; patch
`forex/global/majors` has an INDEX_VALUE today, 0.2192). **Commodities 21 watched** (21 nodes, 21/21
approved, 21 LOOKs, 21 PASS; `commodity/global/physical-etf` 0.0590 and `commodity/global/spot-metals`
0.1142 scored). Floor met (73 ≥ ~10, 21 ≥ ~10). Why none reach the 120-row table: the table sorts by focus
rank, then `-daily_vol` across all unfocused patches (`emission.py:497-499`); today's 8 focused patches are
all equity, and the 73 unfocused rows are crypto with vol ≥ 0.0732, while the highest FX vol is 0.0115 and
the highest commodity vol 0.0222. An FX or commodity row can enter only if its patch is focused.

## 3. CONFIRMED DEFECTS

1. **Expired Sharia PASS verdicts are handed to creation without re-screen (C-G3).** `creation_universe_sync.py:72` `elif v.get("venue") == "ibkr" and bucket == "approved":` never reads `valid_until`, and the gate re-screens only snapshot nodes it touches. Today 74 FOREX verdicts `"valid_until": "2026-09-30"` (basis begins "approved 2026-09-09 on a PASS note in the universe files; not among the instruments addenda 136-137 ratified by name, and in neither universe file today") sit in `screen_buckets.json` as approved and 74/74 are in `instrument_universe_synced.yaml`. What the system does: creation keeps hunting 74 FX pairs whose PASS lapsed 71 days ago and that no screen will ever revisit.
2. **The move into testing/paper does not check a Sharia verdict (C-G2/Q8).** No code under `adaptive_apex/testing/` or `scripts/loop_tester.py` reads `screen_buckets.json` or `screening_register.jsonl` (grep), and the fabric's verdict store keeps no history (`screen_buckets.json` holds one verdict per instrument; 0 SCREEN_VERDICT ledger rows). Today: ISUS moved with a FAIL on record (`"verdict": "FAIL" ... "screened_on": "2026-08-28"`), and 7 strategies' PASS-before-move cannot be shown from any store.
3. **Dual prices are frozen at 0.0 (C-G8, C-G9).** `budget_governor.py:128` `self.dual_prices = {k: 0.0 for k in BUDGET_TYPES}`; `update_dual_price` has no caller (already logged as CL-1142, `health/benchmark.py:3060`). The reserve-price test therefore never refuses a look and there is no inner-ceiling reallocation (2 BUDGET_REALLOCATION rows ever, both one-off acts in 2026-09).
4. **No door for PIN/PARK, and a PARK is invisible on the table (C-G12).** No code constructs a `FabricEvent.PIN`/`PARK` entry; `emission.py:488` drops parked rows (`continue`) and `TargetingRow` has no park field. 0 PIN and 0 PARK in 159,234 ledger rows.
5. **Departures are not recorded; 18 nodes vanished with status "listed" (C-G18).** `prospecting/departures.py` has no importer; between `universe_u-2026-11-19.json` and `-11-20.json` 18 nodes disappeared (16 refused cash/self-pair symbols, plus KVUE.US and DFKUY.US), and every node-observation in 101 snapshots reads `"status": "listed"`.
6. **Unmetered costs written as 0.0 (C-G10, R4 clause c).** Every sentinel LOOK has `"compute": 0.0, ... "tokens": 0.0` in `cost_vector` while its findings read `"compute UNMETERED this phase (envelope draft gap), not a measured zero"`; `BudgetGovernor.spend_from_ledger` sums these zeros as measured spend.
7. **Sharia screening yield never reaches the index (C-G4).** `PatchEvidence` has no screening term; 0 of 4,731 INDEX_VALUE ev_basis strings mention it.
8. **The dual taxonomy is unwired (C-G19).** `prospecting/taxonomy.py` has no importer and no store.
9. **The pre-screener can never act (C-G5).** `emission.py:405-406` routes every snapshot node before `pre_screen_tick` runs, so its queue (`gate.buckets.get(...) is None`) is empty every tick: 0 SCREEN_VERDICT rows since 2026-09-01. P-R36's purpose is met by screen-on-touch instead; the mechanism itself is inert.
10. **The write set breaches the named list (C-G15).** Eight writers outside it and four listed stores not written by fabric code; check (a).
11. **Not my clause but found on the way: presence refresh has been failing.** `loop_progress.jsonl` carries 902 `presence_refresh_error` rows (first at line 896, cycle 2026-10-08), currently `"SeedingMisuse: unrecognised outcome 'no completed round trip in the development span: no pilot window can count one (F198)'"`; `presence_records.json` mtime 2026-12-08 16:45. Relevant to C-G16/C-G17 inputs and to the LEARNING tier.

## UNCONFIRMED

1. The presence recut counts `"judged: PASSED"` outcomes (`presence_seeding.py:83,177`) with no open-batch check, while `return_router.bucket_vindication` refuses any outcome without `batch_closed` ("the fabric never reads current held-out results"). Whether `bg_progress.jsonl` holds judged outcomes from still-open held-out batches was not measured (not streamed). If it does, that is a P-R39 timing breach under Rule B.
2. The creation loop's arm table counts "forex@1d 154" (`bg_hunt_allocation.jsonl`, last plan) against 76 FX nodes in the fabric snapshot, consistent with the 74 expired FX approvals in defect 1 being hunted. Not joined row by row.
3. `pre_screener.untouched_queue` has no equity/B1 exclusion; harmless only while the queue stays empty.

## 4. Helper scripts and commands

All in `research/data/R-FABRIC-CONTRACT-2026-12-10/step3/gov/`, run as `py -3.14 <script>` from wt-A6; read-only.

- `reach.py` — `loop_reach("scripts/loop_fabric.py")` + `write_sites` (output `reach_files.txt`, 218 files).
- `ledger_stats.py` — event/stage counts, decision timing, focus EV completeness, PIN/PARK, pre-screen rows.
- `g7_g13.py` — Σ cost per budget type, per-day fetch spend, ACQUISITION_FETCH kinds, ev_basis "screen" count, hand_off lag, BUDGET_REALLOCATION rows.
- `universe_buckets.py` — snapshot history (drops, statuses, catalogue keys), verdict stats, 12-10 looks by class, looks on rejected instruments.
- `g3_g20.py`, `g3_synced.py` — expired approvals vs snapshot and synced YAML; FX/commodity INDEX_VALUE today.
- `g16_scan.py`, `g16b.py` — presence/table field and performance-word scans.
- `g2_q8.py` — PASS-before-move over the tester registry; `g2_git.py` over `git/sb_<commit>.json` (made by `git show <c>:data/prospecting/screen_buckets.json` for d580002e 045b74be 94af8244 8534875c b0ee3059 7aabe53d 346b10c3).
- `g22.py` — judge import closure vs condition_stamps.
- Greps cited inline (capability inventory `--check "sharia pass before testing"`: no module; `--check screen`: 162 modules, none a tester-side verdict gate).
