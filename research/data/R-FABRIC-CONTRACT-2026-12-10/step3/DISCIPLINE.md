# Step 3, DISCIPLINE tier (C-D1 to C-D14), graded 2026-12-10

Read-only. Code is wt-A6 HEAD (b9207645). Stores are `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/`. The running release since 2026-12-08 is r20261207-0ba5bb7 (`loop_progress.jsonl` `release` field). It contains F208 (5d1055b0), F183 (f78a2f37) and F170 (7b5b0979), checked with `git merge-base --is-ancestor`.
Short names: FA = `adaptive_apex/prospecting/focus_allocator.py`, RP = `scripts/run_prospecting.py`, LF = `scripts/loop_fabric.py`, FL = `data/prospecting/fabric_ledger.jsonl` (152,234 rows, 2026-09-01 to 2026-12-10).

## 1. Grades

| Clause | Grade | Evidence |
|---|---|---|
| C-D1 daily tick | **met** (with a caveat) | **Code:** LF:151-157 runs `run_prospecting.py --as-of on --allocate` once per data day (`if _ticked(on): return None`). **Store:** `loop_progress.jsonl` has exactly 1 `full_tick: true` with `tick_rc: 0` on 98 of 101 days (2026-09-04 to 2026-12-10), and no day has 2. The 3 days without one (09-01, 09-02, 09-03) come before the loop existed: its first row is 2026-09-03 with `tick_rc: 1` (`FabricLedgerMisuse ... already in the ledger`). On those days FL still has LOOK rows (09-01: 200; 09-02: 600; 09-03: 100) and FOCUS_DECISION rows (09-02, 09-03), so every calendar day carries a tick. 09-01 was L0-only, because the allocator did not exist yet. **Caveat:** "level moves" are not part of the tick (see C-D3). The presence refresh that feeds the index had **zero successful runs on 35 days**: 2026-10-09 to 11-10, plus 12-09 and 12-10. Each of those days carries `presence_refresh_error`; see defect D7. Missed days tolerated: OPEN (CL-1392). Script: `disc_cadence.py` |
| C-D2 weights frozen in a phase | **unmet** | The index terms changed **inside phase 2026-Q4** (`phase_calendar.py`: "A phase is a calendar quarter"; Q4 began 2026-10-01). `index_boundary_fits.jsonl` has the row `"fitted_on": "2026-12-09", "phase": "2026-Q4"`, with basis `"fh\|300 PROVISIONAL (F208 / CL-729, R-CL729-1 unruled ...)"`. The FL ev_basis on 2026-12-08 reads `depletion ... (scale 24.0 a priori)`; on 2026-12-09 it reads `(scale 300.0 derived from data (CL-729 M6), PROVISIONAL)`, and the yield term became the fh judged-pass yield. The code permits this: `pass_yield.py:210` says `"fitted now (the first tick of the phase, or the adoption tick)"`. No store of P-R1 objective weights was found, so that half of the clause is unmeasured |
| C-D3 one level per tick | **unmet** | The ladder is not in the running path. **Code:** `attention_index.level_move` (P-R24, hysteresis 0.15) has **zero callers** (grep `level_move` over adaptive_apex/ and scripts/ finds only the def). `light_scan.py` is L1 and has zero callers (`scripts/mc_edge_screen.py:12`: "`prospecting/light_scan.py`, zero callers"). RP:408 passes no `next_level_cost`, so FA:375 `cost = dict(next_level_cost or {k: 0.0 for k in BUDGET_TYPES})` checks every focus against a zero cost step. **Store:** the LOOK.stage vocabulary in FL is {sentinel: 93,838; hand_off: 9,707}. There are 0 rows at L1, L2 or L3. Focus entries per tick reached 8 (2026-09-02b, 09-04b) |
| C-D4 level cost ratio measured | **unmet** | Every one of the 103,545 LOOK rows has an all-zero `cost_vector`; the findings say `"compute UNMETERED this phase (envelope draft gap), not a measured zero"`. The only non-zero costs are `data_fetch_cost` on 775 ACQUISITION_FETCH rows and 2 BUDGET_REALLOCATION rows. No code computes a ratio between levels: `capability_inventory --check cost_ratio` returns "No module matches", and grep for `cost_ratio\|ratio between levels\|10x` over prospecting/ and RP returns nothing. No L1-L3 levels exist to take a ratio between. Script: `disc_cost.py` |
| C-D5 availability probe before L2 | **unmet** | There is no L2, so no probe runs before one. `gate_feedback.json` is folded after the fact from creation's verdicts, and its own field says `"use": "P6 / data_gate_feedback: recorded; the index term is a ruled-formula change, not taken here"` (RP:530-532). INDEX_VALUE extractability is `1.000` on 4,689 of 4,731 rows (`disc_misc.py`) |
| C-D6 MVT leaving rule | **unmet** | The fabric never calls `attention_index.mvt_should_leave`. Its only caller is `research/hunt_allocation.py:310`, on creation arms. Leaving focus is rank only (FA:340-342, `focus = indexed[:top_k]`). **Store:** FOCUS_DECISION `reason` is `"top-k by attention index"` on 965 rows and an F170 application on 3. No exit row exists. The frontier note cites rank, not rate against average: `"not focused (rank past top-8)"` |
| C-D7 shadow (as refined: shadow_preregistration.md + 2026-11-17 section) | **unmet** (cap and comparator met; slice and rotation not) | **Cap met:** 31 SHADOW_PROMOTION rows over 121 allocating ticks, at most 1 per tick, and 31 of 31 name `displaced_patch_id`. **Comparator met:** FA:136 has `D_PROB = 0.80`. The 21 challenges in the d era (from 2026-11-20) include 3 with P ≥ 0.80 (0.825, 0.810, 0.812), and those gave exactly 3 promotions (11-21, 11-30, 12-02). 2 were UNMEASURED and promoted nothing, as ruled. **Slice unmet:** the pre-registration says `"10% of L0/L1 looks per tick"`, but FA:399 is `n_shadow = max(1, int(SHADOW_SLICE * len(focus)))`. That is 10% of the 8 focused *patches*, giving 1 patch. No looks are allocated to it; the challenge re-reads existing evidence. Measured share of the day's L0 looks on the shadow patch: median 1.81%, min 0.10%, max 75.6%; ≥ 10% on 18 of 100 days. **Rotation unmet:** the pre-registration says `"seed = tick ordinal"`, but RP:411 is `rotation_seed=sum(ord(c) for c in tick)`. Of the 25 patches that were passive on all 84 days since 2026-09-18, **10 were never challenged**. Scripts: `disc_ticks.py`, `disc_slice.py` |
| C-D8 frontier, nothing silently dropped | **met** (with a caveat) | **Code:** FA:441-447 puts every non-focus patch on the frontier, saved each tick (RP:413). **Store:** `frontier.json` has 35 entries, which equals the 43 patches indexed on 2026-12-10 minus the 8 focused. All have `last_look_on` 2026-12-10 and 0 have a blank `ev_note`. **Caveat:** `last_look_on=on` is stamped from the tick date (FA:443), not read from the patch's own last LOOK. That is true here only because L0 sweeps every indexed patch daily. 11 universe patches are never indexed and so never reach the frontier: `equity/JP/unclassified` (22 nodes; recorded daily as 22 ACQUISITION_PROPOSAL rows, so not silent) and 10 small ones (see UNCONFIRMED). Phase length: OPEN |
| C-D9 density floor | **met** (the unit differs) | **Code:** `budget_governor.py:59` has `GRID_FLOOR_LOOKS_PER_PATCH = 30.0`, and `authorise_grid_expansion` refuses below it. It is called from `scripts/loop_background.py:185`. **Store:** all 435 of 435 plans in `data/loop_state/bg_hunt_allocation.jsonl` carry `quota.density_gate`, and all are `authorised: true` (e.g. `"density 10468.1 clears the floor 30.0"`). **Caveat:** "active patch" here means a creation *arm* (e.g. `crypto@15m`), not a fabric patch. The fabric never calls the gate, and the refuse-and-queue path has never been exercised. Window: OPEN |
| C-D10 ≥ 1 spawn per untried family per phase | **unmet** | `bg_hunt_allocation.jsonl`, phase 2026-Q4: all 363 of 363 plans carry pending quota rows (16 families on 2026-12-10, e.g. `{"family": "ma_crossover", "bucket": "ebkt-000", "odds": 0.5, ...}`). `already_spent_this_phase` never rises above 0, and all 181 of 181 Q4 `sweep_end` rows have `"quota_spent": []`. Q3 spent at most 2. The quota is spent only when a queued cell matches `(effect, bucket)` (`loop_background.py:4810-4834`); in 71 days that never happened. Script: `disc_quota.py` |
| C-D11 grid report per phase; split 50/35/15 | **unmet** (grid not reported; split held) | FA:449-454 builds `tier_grid` and returns it. RP never reads `result.tier_grid`, and no store holds one (grep `tier_grid` over data/prospecting/*: 0 hits; `capability_inventory --check tier_grid`: no module). The split stays 50/35/15 in force (`bg_tier_rerule.json` `"split": {"known_known": 0.5, "known_unknown": 0.35, "unknown_unknown": 0.15}`; the re-ruling was refused). The realised spawn is `known_known 3798, known_unknown 6104, unknown_unknown 0` (`"UU has no lane in this loop"`) |
| C-D12 DQ probe before an anomaly enters the index | **met** | **Code:** `sentinel.py:93-97` makes `anomaly_flag=True` with `quality_passed=False` impossible to construct ("P-R30 forbids chasing bad ticks"). RP:283-285 counts a find only `if (reading.quality_passed and reading.anomaly_flag)`. **Store:** the 75,186 sentinel LOOKs with `anomaly=True` all carry `quality=PASS`; 0 anomalies lack a PASS. The probe is the sentinel's own quality verdict and has no separate event kind |
| C-D13 cold start (one-time) | **unmet** | See special check (b) |
| C-D14 change detector, AMBER only | **unmet** | `change_detector.page_hinkley_flags` has **zero callers** (grep `page_hinkley_flags\|change_detector` over adaptive_apex/ and scripts/: only the module itself and a name string at `health/full_assurance.py:360`). `derived_discount` is never fed breakpoints. `decay_flags.json` (`"flags": {}`) holds the router's decay lessons, not patch-yield change points. "Never gates" holds only because the detector never runs |

## 2. Special checks

### (a) The five-patch swap on 2026-12-09

FOCUS_DECISION sets (`disc_focus.py`, `disc_ticks.py`):
- **2026-12-08:** US/payments, BR/materials, CN/tech, crypto/commodity-gold, JP/tech, EU/staples, DK/unclassified, UK/energy.
- **2026-12-09:** JP/tech, HK/unclassified, EU/semis, KR/unclassified, DK/unclassified, US/semis, NL/unclassified, US/payments. 2026-12-10 is identical.
- **Left (5):** equity/BR/materials, equity/CN/tech, crypto/global/commodity-gold, equity/EU/staples, equity/UK/energy.
- **Entered (5):** equity/HK/unclassified, equity/EU/semis, equity/KR/unclassified, equity/US/semis, equity/NL/unclassified.

**What moved them: a change of index definition when release r20261207-0ba5bb7 was adopted.** It was not a promotion, not a re-cut and not a table_k change.
- The release's first tick was 12-09 (`loop_progress` first shows `"release": "r20261207-0ba5bb7"` on 2026-12-08, after that day's tick).
- RP:157 makes `--index-terms` default to `"fh300"`. The first fh300 tick froze its fit (`index_boundary_fits.jsonl`, `fitted_on 2026-12-09`, `beta 10.75`).
- Both index terms changed at once for all 43 patches. The yield became the fh judged-pass yield, and the depletion scale went from 24 to 300. Depletion is 1/(1+trials/scale); this checks out against HK's 237 attempts in the fit report: 1/(1+237/24) = 0.092 on 12-08 and 1/(1+237/300) = 0.559 on 12-09.
- Entrants, 12-08 to 12-09:
  - HK: yield 0.7967 → 3.3664; depletion 0.092 → 0.559; index 0.170 → 1.977. The fit report says `0 passes in 237 attempts, 3.27 expected`.
  - US/semis: 0.7034 → 3.7815; 0.039 → 0.334; 0.091 → 1.327.
  - KR: 0.162 → 1.476.
  - EU/semis: 0.389 → 1.876.
  - NL: 0.364 → 1.211.
- Leavers dropped: BR 1.061 → 0.888; CN 1.011 → 0.813; gold 0.911 → 0.736; EU/staples 0.444 → 0.775; UK/energy 0.410 → 0.693.
- Recombining the recorded terms, neither change alone lifts any entrant to the 12-09 cut-off (8th place, US/payments 1.1986). The scale change alone gives 0.30 to 0.79, and the yield change alone gives 0.21 to 0.75.

Checked against `shadow_preregistration.md`:
- No SHADOW_PROMOTION was recorded on 12-08 or 12-09. The 12-08 challenge says `"comparator d: P(shadow > weakest) 0.139 vs bar 0.80: does not beat"`; the 12-09 one says `"comparator d: UNMEASURED (weakest has no pass count): no promotion"`. The preregistration's `"promotions per tick | at most 1, displaced patch named in the ledger"` was respected, and no promotion should have been recorded.
- It is not a table_k change: `table_k.json` has `"ruled_on": "2026-12-07", "k": 120`, and it sizes table rows, not focus. Focus k is RP's `--top-k` default 8, unchanged.
- It is not a re-cut: `bucket_cut_v1.json` mtime is 2026-10-03, and LF says it "DELIBERATELY DOES NOT ... re-cut buckets".
- The code treats focus allocation as the level move (RP: `"I27 HC-FREEZE ...: level moves are the focus allocation"`). So formally it is 10 one-level moves in one tick, but they were caused by the definition change, not by evidence.

The preregistration governs only shadow parameters (`"Changing any value after a tick has used it is a phase re-ruling, KC4-countable (R-CL-17)"`), so the swap is **outside the shadow contract**. It falls under **C-D2**: a mid-phase change of index terms, PROVISIONAL with R-CL729-1 unruled. It also ran on a stale presence store: the last successful refresh was 2026-12-08, and `presence_records.json` mtime is Dec 8 16:45.

### (b) C-D13 cold start against P-R28
Design (`amos_edge_prospecting_v4.yaml:159-161`): "the first phase is seeded from the known-knowns inventory ... plus broad L0/L1 coverage everywhere". **Not met:**
1. **L0 on 2026-09-01:** 200 sentinel LOOKs on 100 distinct instruments of the 129-node universe (`universe_u-2026-09-01.json`: crypto 54, equity 75, 35 patches), covering 22 of 35 patches, plus 26 ACQUISITION_PROPOSAL rows. That is broad, but not "everywhere".
2. **L1 coverage: none, ever.** There are 0 light_scan LOOKs in FL, and `light_scan.py` has zero callers.
3. **The known-knowns seed missed the first allocated ticks.** `cold_start.py` was added in commit d580002e (2026-09-03). Its own docstring says: `"The first allocated tick (2026-09-02) showed the degeneracy the spec anticipated: with empty ledgers every patch's finds are zero ... focus lands by patch SIZE"`. The 6 allocating ticks on 09-02 were unseeded. The presence store's 12 `documented` rows (`data_snapshot_hash: "published:known_knowns_inventory"`) first appear in the 09-03 commit.
4. **The seed is never recorded.** `cold_start.seed_note()` has no caller, and 0 INDEX_VALUE or FOCUS_DECISION rows from 09-02 to 09-05 mention a seed (`disc_misc.py`-style scan).
5. **Forex is unseeded (defect D1).** `EFFECT_CLASS_MAP` uses `"fx"`, but patch ids use `forex`. `py -3.14 -c "from adaptive_apex.prospecting.cold_start import seed_weight_for_class as s; ..."` gives `{'crypto': 1.5, 'equity': 5.5, 'forex': 0.0, 'fx': 1.5, 'commodity': 1.5}`. Forex (79 nodes) and commodity entered on 2026-09-09, which is the Q18 re-arm condition ("a whole new asset class enters"). Commodity got its seed; forex got none. The presence `documented` rows use `class:fx` as well.

### (c) K6 churn
**What history exists:** there is no per-day targeting-table history. The ledger says so itself: `"join on the CURRENT table (no table history kept)"` (FL hand_off LOOK findings). Git holds 7 snapshots from 2026-09-03 to 2026-10-08; the stores left git at 10411783 (2026-10-12).
- Row churn between those snapshots (`disc_table_git.py`): 25→53 rows (53 in / 25 out); 3/3; 9/9; 0/0; 17/6; 23/5.
- Live 2026-12-10 against the 10-08 snapshot: 120 rows, 46 in / 8 out.
- **Row churn per tick cannot be measured.**

**Focus-set churn per tick** is the available proxy, from FL FOCUS_DECISION over 121 allocating ticks:
- Patches entering per tick: median 0, max 8, with 93 of 120 transitions at zero.
- Per calendar day (last tick of each day): 99 transitions, median 0, max 8, **79 zero-churn days**. Distribution {0: 79, 1: 11, 2: 4, 3: 1, 5: 2, 6: 1, 8: 1}.
- Since 09-18 (one tick a day): 83 transitions, median 0, max 5 (2026-12-09), 68 zero.

**Shadow promotions:** 31 in total. Per tick, max 1 (31 ticks with one). Per day, median 0 and max 5 (2026-09-09, 11 ticks), with 73 of 100 days at zero. None since 2026-12-02.

### (d) C-D1 cadence (`loop_progress.jsonl`, 2,456 rows)
- Full ticks per day from 2026-09-01 to 2026-12-10 (101 days): {0: 3, 1: 98}. All 98 full ticks have `tick_rc 0`, and no day has more than one.
- Days with no full tick: 2026-09-01, 09-02, 09-03. These predate the loop; its first row is 09-03, with rc 1. FL shows manual ticks on those days.
- There were 12 non-full rows with rc 1 (09-03 ×1, 09-08 ×11).
- Separately, there are 35 days with zero successful presence refreshes (see defect D7).

## 3. CONFIRMED DEFECTS
- **D1, forex is never seeded at cold start.** `adaptive_apex/prospecting/cold_start.py` `EFFECT_CLASS_MAP = {"trend": ("crypto", "equity", "fx", "commodity"), ...}`, while patch ids carry `forex/...` and the seed's class is `ev.patch_id.split("/", 1)[0]`. The function itself returns `seed_weight_for_class('forex') == 0.0`. Today, every forex patch (e.g. `forex/global/majors`) enters the index with no P-R28 prior, while crypto, equity and commodity get one. The same mismatch exists in the presence `documented` rows (`class:fx`). Searched `research/` and `MILESTONE_LEDGER.md` for `EFFECT_CLASS_MAP|seed_weight_for_class`: no record, so it is probably not logged.
- **D2, index terms changed mid-phase.** `adaptive_apex/prospecting/pass_yield.py:210` fits "the first tick of the phase, **or the adoption tick**". The store shows `index_boundary_fits.jsonl` `"fitted_on": "2026-12-09", "phase": "2026-Q4"`. The effect today: on release adoption the yield and depletion terms switched mid-quarter and replaced 5 of 8 focus patches in one tick (special check a). That breaks C-D2's "zero weight changes inside a phase". It is PROVISIONAL under R-CL729-1, which is unruled.
- **D3, the shadow slice is 1 patch, not 10% of looks.** FA:399 `n_shadow = max(1, int(SHADOW_SLICE * len(focus)))`, against the preregistration's `"10% of L0/L1 looks per tick"`. Today one patch per tick is compared on existing evidence. No look budget goes outside focus; L0 covers everything regardless. The median share of the day's L0 looks on the shadow patch is 1.81%.
- **D4, the shadow rotation seed is not the tick ordinal.** RP:411 `rotation_seed=sum(ord(c) for c in tick)`, against the preregistration's `"seed = tick ordinal"`. Today 10 of the 25 always-passive patches were never challenged in 84 days, e.g. equity/US/energy, equity/UK/health and equity/TW/semis.
- **D5, the attention ladder above L0 does not run.** `attention_index.level_move` has 0 callers, `light_scan.py` has 0 callers, and RP passes no `next_level_cost` (FA:375 defaults it to zeros). Today LOOK.stage is only `sentinel` or `hand_off`. Focus is top-8 by index with no cost step and no hysteresis. C-D3, C-D4 and C-D5 cannot be met.
- **D6, the family-coverage quota is never spent in Q4.** In `data/loop_state/bg_hunt_allocation.jsonl`, all 363 of 363 Q4 plans have pending quota rows, `already_spent_this_phase` max is 0, and all 181 of 181 Q4 `sweep_end` rows have `"quota_spent": []`. Today 16 never-tried (family, bucket) rows have waited since 2026-10-01 with no spawn.
- **D7, the presence refresh has been failing since 2026-12-08.** Its error is not fatal. `loop_progress.jsonl` (rows on 12-08, 12-09, 12-10): `"presence_refresh_error": "SeedingMisuse: unrecognised outcome 'no completed round trip in the development span: no pilot window can count one (F198)' ..."`. This has occurred 53 times, with zero successful refreshes on 12-09 and 12-10. An earlier run, 2026-10-08 to 11-11, failed 850 times with `'holdout discipline: FAIL_OF_RECORD_STANDS'`. Today the daily index, the fh fit and comparator d read a `presence_records.json` frozen at 2026-12-08 16:45. LF:179 calls the failure "loud", but it appears only in this progress row.
- **D8, the change detector never runs.** `change_detector.page_hinkley_flags` has 0 callers. Today `derived_discount` gets no breakpoints, and the index never forgets (the module's own gap statement).
- **D9, the tier grid is computed and discarded.** FA:449-454 builds `tier_grid`, which RP never persists. Today no grid report exists for any phase.
- **D10, the fabric has no MVT leaving.** `mvt_should_leave` is called only by `research/hunt_allocation.py:310`. Today a fabric patch leaves focus by rank alone, and no exit is recorded.

## UNCONFIRMED
- **Comparator d cannot fire under the current focus.** The weakest focused patch on 12-09 and 12-10 (equity/US/payments) has `UNMEASURED passes`, so d cannot promote anything while it stays weakest. That is as ruled, but it leaves the challenge inert. It is held in focus by an exploration bonus of 0.456.
- **HK's rank comes from the beta fit, not from passes.** equity/HK/unclassified ranks #2 with 0 passes in 237 attempts, lifted by the fit's beta 10.75 on hit yield. This belongs to the LEARNING tier.
- **10 small patches are never indexed and never on the frontier.** They are EU/alcohol, EU/luxury, UK/alcohol, UK/financials, US/defense, US/financials, US/gambling, US/media, US/tobacco and SG/unclassified, all `status: listed`, with 0 sentinel looks. They are probably screen-rejected, but I did not verify that.
- **Whether D2 to D10 are already in the fault log** was not checked, except the search for D1.

## 4. Helper scripts and commands
All scripts are in `research/data/R-FABRIC-CONTRACT-2026-12-10/step3/` and are read-only. Each takes the store path as its argument (`L` = `.../data/prospecting/fabric_ledger.jsonl`):
- `disc_perday.py L`: events and LOOK stages per day.
- `disc_focus.py L 2026-12-08,2026-12-09,2026-12-10 FOCUS_DECISION,SHADOW_CHALLENGE,SHADOW_PROMOTION 900`
- `disc_index.py L 2026-12-08,2026-12-09 <10 patch ids>`
- `disc_ticks.py L`: per-tick focus churn, promotions and d verdicts.
- `disc_daychurn.py L`: per-day churn and promotions.
- `disc_slice.py L`: shadow share of L0 looks and rotation coverage.
- `disc_cost.py L`
- `disc_misc.py L`: quality/anomaly tallies and extractability.
- `disc_cadence.py .../loop_progress.jsonl`
- `disc_quota.py .../data/loop_state/bg_hunt_allocation.jsonl`
- `disc_table_git.py <prod repo> .../targeting_table.json`: uses `git show` only.

Plus inline `py -3.14 -c` reads of `universe_u-*.json`, `presence_records.json`, `frontier.json`, `bg_tier_rerule.json`, and `cold_start.seed_weight_for_class`.

Absence searches:
- `capability_inventory.py --check` for change_detector, page_hinkley, light_scan, tier_grid, cost_ratio and leaving_rule.
- grep over adaptive_apex/ and scripts/ for `level_move`, `page_hinkley_flags`, `mvt_should_leave`, `authorise_grid_expansion`, `tier_grid`, `seed_note` and `cost_ratio`.
- grep of `tier_grid` over data/prospecting/.
