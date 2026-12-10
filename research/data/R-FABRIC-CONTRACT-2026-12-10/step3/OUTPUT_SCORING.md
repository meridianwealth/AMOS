# OUTPUT and SCORING tiers (C-O1 to C-O14): step-3 grading, 2026-12-10

Read-only. Code: `C:/dev/AdaptiveApex/wt-A6` (HEAD b9207645). Stores: `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/`
(the table's `ledger_ref` `C:\dev\AdaptiveApex\releases\r20261207-0ba5bb7\data\...` is a JUNCTION to this same dir, checked with `dir`).
All 14 clauses are ACTIVE (section 4.2.1). Refinements applied: C-O2 = the seven RULED fields; C-O4 P-R34 in force;
C-O5 "high value" = inside the daily cut; C-O8 short-leg-only = exactly 0.

## 1. Grades

| Clause | Grade | Evidence |
|---|---|---|
| C-O1 table is the data gate's SOLE instrument source | **unmet** | Code: `scripts/loop_background.py:3697` "a reordering, never a filter (coverage, timeframes, reask floors"; the creation universe is `config/instrument_universe.yaml` merged with synced/discovered files (`:3617-3644`); `:995 _fx_targeting_rows` adds fx from the hand file ("no fx row has ever come from a machine file"). Store: of 24 `REGISTERED` episode rows dated 2026-12-10 in `data/trials/kc4_pool.jsonl`, **21 are on instruments not on today's table** (7 FOREX, 9 crypto e.g. `BTC-USD.CC` x7, AU 2, US 2 incl. `SPUS.US`, SW 1); `data/loop_state/bg_data_gate.json` holds 4,539 records, **4,114 on instruments not on today's table**. |
| C-O2 seven provenance fields on every row | **unmet** | 120 rows; per-field shares in special check (d). Fields (5) code identity, (6) data identity and (7) row-level ledger pointer are carried by 0/120 rows; several figures (`index_value`, `bucket_weight`, `liquidity_tier`, `vol_regime_label`) carry no basis field. |
| C-O3 five condition stamps, stamped_on <= 1 day | **met** (presence) | Code `adaptive_apex/prospecting/condition_stamps.py:59-93 stamps_for`. Store: all 5 fields present 120/120; declared unmeasured: `spread_tier` 120, `liquidity_tier` 91; `stamped_on` = 2026-12-10 on 120/120 (age 0). Content caveat under UNCONFIRMED (vol_regime_label is a cross-sectional tertile). |
| C-O4 P-R34 labels, >=1.0x toll, 5-day flip hysteresis | **unmet** | Label agrees with its own recorded basis on 120/120 (0 disagreements). But hysteresis is not wired: `apply_hysteresis` (timeframe_labels.py:59) has NO caller in `adaptive_apex/` or `scripts/` (grep `apply_hysteresis` returns only its def); stamps call `raw_label` only (condition_stamps.py:84). Only one bar is labelled: condition_stamps.py:88 `stamps["timeframe_labels"] = {"1d": {"label": label, "basis": why}}`. Store: 120/120 rows carry only `1d` (SUITABLE 29, UNMEASURED 91). No per-day label history is stored, so flips cannot be counted. Forex/commodity toll falls back to 320 bps: emission.py:513 `_rt_cost = {"crypto": 2 * 80.0 / 1e4, "equity": 2 * 5.51 / 1e4}`, :536 `_rt_cost.get(node.asset_class, 0.032)`. |
| C-O5 costed acquisition proposal where availability blocks a high-value patch | **unmet** | Proposals exist (P-R9 reported) but none is costed. Code emission.py:448-460: the `ACQUISITION_PROPOSAL` FabricEntry sets no `cost_vector`, `reason="data absent without a costed fetch"`. Store: 2026-12-10, 230 proposals, `cost_vector: null` on **230/230**; all-time **24,644/24,644 uncosted**. Proposals are also raised for every unfetched node regardless of the cut (181 of today's 230 in `crypto/global/board-admitted`), so "below the cut, recorded not proposed" is not distinguished. |
| C-O6 attention at every hierarchy level | **unmet** | Code `adaptive_apex/prospecting/universe_graph.py:72-73` `def patch_id(self): return f"{self.asset_class}/{self.market}/{self.segment}"` is the only patch form. Store: all 45 distinct `patch_id` values in `fabric_ledger.jsonl` are depth 3 (`grep -o '"patch_id": "[^"]*"' | sort -u | awk -F/ '{print NF}'` -> `45 3`); 0 class-, market- or instrument-level patches. (Coverage figure itself OPEN, CL-1392.) |
| C-O7 index from the design's inputs; table order follows the index | **unmet** | Index rows record their inputs (43/43 INDEX_VALUE rows on 2026-12-10 carry `ev_basis`). Inputs present: edge concentration/anomaly (finds = quality-passed anomaly flags, run_prospecting.py:280-285), screening yield (presence recut hits/attempts, :311-349). Absent from `attention_index.py`, `focus_allocator.py`, `run_prospecting.py`: regime weight, cost-registry extractability priors, semantic/demand priors (grep `regime_weight|semantic_prior|demand_prior|cost_registry` over the three: 0 hits); crowding fixed 0.0. Table order: only patches in FOCUS get index order; run_prospecting.py:423 `ranks = {p: i for i, p in enumerate(result.focus)}` and emission.py:500 `patch_rank.get(r[0].patch_id, 10 ** 6),` then `-(r[2].daily_vol or 0.0)`. Today 73/120 rows (ranks 48-120) are ordered by raw daily vol, from patches whose index (board-admitted 0.0714, spot-route 0.0301) is BELOW unlisted forex/majors 0.2192 and commodity/spot-metals 0.1142. Row `index_value` is daily vol, not the index: emission.py:529 `index_value=reading.daily_vol` (120/120 rows equal the vol in their own rank_basis). |
| C-O8 long-leg share only; short-leg-only = exactly 0 | **unmet** | attention_index.py:179 `for name in ("long_leg_share", "life_remaining", "diversification",` -> :150 `gaps.append(f"{name}=1.0 neutral prior (unmeasured, grade E)")`. No producer: `long_leg_share` appears only in attention_index.py (grep over adaptive_apex/, scripts/); inventory `--check long_leg_share` 0 modules. Store: `long_leg_share=1.0 neutral prior` in 43/43 INDEX_VALUE rows 2026-12-10. A short-leg-only effect therefore scores its full value, not 0 (R4 (c): the declared gap explains the absence of the measurement, not the value 1.0). |
| C-O9 life remaining after measured latency | **unmet** | `life_remaining=1.0 neutral prior` on 43/43 index rows. `gate_feedback.json.pipeline_latency` holds first-seen DATES per stage, no duration, and is not fed to the index. Its hand_off marks are wrong-dated: handoff.py:78 takes the pool's `"date"` and :147 `occurred_at=s["date"] or on`; 54 hand_off rows have `occurred_at` in 2022-2025 (e.g. `2026-09-18-s2-handoff-S-BG-6843-unmeasured` "spawned 2022-02-16 03:00"), so `crypto/global/board-admitted` shows `hand_off "2022-02-16 03:00"` before `sentinel "2026-09-08"`. |
| C-O10 x (1 - downside correlation to the book) | **unmet** | `diversification=1.0 neutral prior` on 43/43 index rows; no producer outside attention_index.py (grep `diversification=` in prospecting/ and run_prospecting.py: 0). |
| C-O11 capacity ceiling | **met** | run_prospecting.py:296-301 `min(1.0, 0.01 * reading.median_dollar_volume / 1000.0)` ("1% of ADV / £1,000 envelope"), median per patch -> `capacity=capacity_of.get(p)` (:361). Store: measured on 37/43 patches (6 carry `capacity=1.0 neutral prior`); extractability 1.000 on 42, 0.721 on 1. |
| C-O12 depletion curve in the index | **met** (PROVISIONAL) | attention_index.py:200 `depletion = 1.0 / (1.0 + evidence.trials_in_cluster / scale)`; scale 300 (`pass_yield.py:55 DEPLETION_SCALE_MEASURED = 300.0`, PROVISIONAL R-CL729-1). Store: depletion term in 43/43 ev_basis; `index_boundary_fits.jsonl` row fitted_on 2026-12-09 "depletion scale 300 derived from data". |
| C-O13 crowding penalty in the index | **unmet** | run_prospecting.py:302 "Crowding stays UNMEASURED in the index"; attention_index.py:185-187 sets `crowding = 0.0`. Store: `crowding=0.0 (unmeasured` in 43/43 index rows, although `crowding_gate.json` records `"passed": true` (2026-09-02). No tilt toward low-crowding patches exists. |
| C-O14 active = top-k patches, others L0 | **met** | run_prospecting.py:161 `--top-k` default 8 -> `allocate_attention(... top_k=args.top_k`. Store: every tick has exactly 8 FOCUS_DECISION rows (100 days; multi-tick days are 8 per tick id). 2026-12-10: 941 sentinel LOOKs + 230 proposals = 1,171 = universe 1,187 minus 16 rejected_permanent. (k OPEN, CL-1392. Note the allocator's k=8 patches is distinct from the table cut k=120 rows in `table_k.json`.) |

## 2. Special checks

### (a) Why the 2026-12-10 table has no forex and no commodity row

Trace (EURUSD.FOREX, XAUUSD.FOREX):
1. Universe `universe_u-2026-12-10.json`: forex 76 (all `forex/global/majors`), commodity 21 (17 `physical-etf`, 4 `spot-metals`), all `listed`, venue ibkr.
2. Screen `screen_buckets.json`: forex 76/76 `approved` ("hand-ruled screening (addenda 136-137, ratified): PASS-ratified-spot-conditions"), commodity 21/21 `approved` ("PASS-physical-route"), screened_on 2026-10-01.
3. Sentinel: ledger `2026-12-10-sentinel-EURUSD.FOREX@ibkr` "bars=9752 vol=0.00663 quality=PASS"; `...XAUUSD.FOREX@ibkr` "bars=9621 vol=0.01011 quality=PASS". Candidates (approved and quality PASS): forex 73, commodity 21, crypto 226, equity 475 = 795.
4. Index (INDEX_VALUE 2026-12-10): forex/global/majors 0.2192 (rank 31 of 43), commodity/spot-metals 0.1142 (37), physical-etf 0.0590 (41). FOCUS = top 8 patches, all equity (JP/tech 2.5956 ... US/payments 1.1986).
5. **The drop** (emission.py:497-502): `rows.sort(key=lambda r: (not r[3], patch_rank.get(r[0].patch_id, 10 ** 6), -(r[2].daily_vol or 0.0)))` then `rows = rows[:top_n]` with top_n 120 from `table_k.json` (`"k": 120`). Only FOCUSED patches get a rank (run_prospecting.py:423). Every unfocused patch ties at 10**6 and is ordered by raw daily vol. Focused equity patches fill ranks 1-47. Ranks 48-120 go to the highest-vol unfocused instruments, which are 73 crypto rows; the 120th is RLC-USD at vol 0.0732. The best commodity (PALL.US 0.0222) is position 488 and the best FX is lower still. No class filter exists: no `asset_class` test sits between screening and the cut.
6. Reconstruction from ledger + screen_buckets + FOCUS rows reproduces today's 120-instrument set exactly (`match actual table set: True`), crypto 73 / equity 47.

So forex and commodity rows enter the table ONLY when their patch is in the top-8 FOCUS. Otherwise their low daily vol puts them below any crypto, even though their attention index exceeds that of the crypto patches filling 66 of the rows.

History:
- Git snapshots of `data/prospecting/targeting_table.json` (tracked until 2026-10-12): 2026-09-03 (25 rows, equity 25), 2026-09-09 x3 (53), 2026-09-11 (53), 2026-09-16 (64, crypto 60 / equity 4), 2026-10-08 (82, crypto 74 / equity 8). **0 forex, 0 commodity** in all 7 readable snapshots.
- Since then the table is overwritten daily and "The fabric keeps no history of past tables" (handoff.py:28-29). Two independent records show FX WAS on the table on **2026-11-22, 2026-12-01 and 2026-12-03**: (i) forex/global/majors was FOCUSED only on those 3 of 100 focus days, each by an applied SHADOW_PROMOTION over equity/DK/unclassified; (ii) 3,476 forex hand_off rows were written exactly on those dates (3,140 / 273 / 63), and handoff.sync writes a row only when `_bare(inst)` is on the current table. Reconstruction gives forex 73 rows on each of those days.
- Commodity: **never** focused (0 of 100 days), never in a git snapshot, no hand_off row. As far as the record reaches, it has never been in a table.

### (b) K4 screening coverage (screened = approved or rejected, not pending; eligible = universe nodes)

Today (u-2026-12-10 vs screen_buckets.json): **1,176 / 1,187 = 99.1%**. By class: commodity 21/21, forex 76/76, crypto 552/556 (4 pending: DOGE, ICP, RENDER, SUI, "Group B: research-only"), equity 527/534 (511 approved + 16 rejected; 7 pending: BABA, MA, MCD, SBUX, TCEHY, V, VALE).
Trend, from git-tracked screen_buckets.json against the same-date universe:

| date | screened/eligible | by class |
|---|---|---|
| 2026-09-03 | 118/129 (91.5%) | crypto 50/54, equity 68/75 |
| 2026-09-09 (first commit) | 728/765 (95.2%) | commodity 21/21, crypto 552/556, equity 76/109, forex 79/79 |
| 2026-09-11 / 09-16 | 754/765 (98.6%) | equity 102/109 |
| 2026-10-08 | 1,194/1,205 (99.1%) | equity 542/549 |
| 2026-12-10 | 1,176/1,187 (99.1%) | equity 527/534, forex 76/76 |

After 2026-10-12 the file is out of git. Recomputing from the current file's screened_on dates is a lower bound (a re-screen overwrites the date): it gives 0.976 from 10-01 and 0.991 from 11-20. The same 11 instruments have stayed pending from 2026-09-03 to today (98 days). Since 2026-09-09 coverage has been limited by those 11, not by growth. The universe shrank 1,205 -> 1,187 on 2026-11-20 (F133 withdrawals). The B1-gate split is not computed here.

### (c) K9 data-readiness yield

Store `gate_feedback.json` (on 2026-12-10), basis verbatim: "ready rates over 33062 verdict(s); P-R9 proposals count as not-ready — data absent is the strongest not-ready". My recomputation from the ledger reproduces every per-patch figure exactly (os_k9_yield.py). The store's figure is ready / (ready + not-ready + every ACQUISITION_PROPOSAL row). Proposals repeat once per unfetched node per tick, so a patch's rate falls daily while data stays absent (board-admitted: 828 ready over 828 + 760 + 19,752 = 0.0388).
- **K9 as defined (ready / handed-down, hand_off rows, final measured state per strategy):** 7,513 ready / 8,418 measured = **0.8925**; plus 49 unmeasured; 8,467 strategies handed down.
- Per patch: forex/global/majors 3,474/3,476 = 0.999; crypto/spot-route 678/699 = 0.970; lookthrough-admitted 160/281 = 0.569; board-admitted 828/1,588 = 0.521; commodity-gold 0/1; all 15 equity patches with hand-offs = 1.000 (HK 467, US/semis 861, KR 360, ...; FR 27 ready + 31 unmeasured). Eleven patches have proposals only and no hand-off (equity/JP/unclassified 1,898, US/unclassified 66, ...), so their yield is unmeasured, not zero.
- `gate_feedback.json` `"use"`: "the index term is a ruled-formula change, not taken here". The yield is recorded but does not enter the index.

### (d) C-O2: share of today's 120 rows carrying each RULED field

| # | Ruled field | Row field(s) | Non-blank |
|---|---|---|---|
| 1 | instrument and venue | `instrument`, `venue` | 120/120, 120/120 |
| 2 | why listed, at what rank | `rank_basis` ("L0 sentinel v1 rank i/120: daily vol ... over N bars; allocator focus order ...") | 120/120. For 73 rows the stated order basis is not the one applied (see Defect 3) |
| 3 | Sharia screen and its date | `screen_status`, `screen_ref` (date in parentheses) | 120/120 (all `approved`); date present 120/120 |
| 4 | date row made | `recorded_on` | 120/120 |
| 5 | which code wrote it | none at row level; table-level `spec_version: "amos_edge_prospecting_v4"` names the DESIGN, not code/commit/release | **0/120** |
| 6 | which data it stood on | only a bar count inside `rank_basis` ("over 9303 bars"); no vendor, series file or fingerprint | **0/120** data identity (120/120 bar count) |
| 7 | pointer to its fabric_ledger decision record | none at row level; table-level `ledger_ref` is a FILE path, no entry_id | **0/120** |
| - | every figure carries its basis | `movement` -> `movement_basis` 120/120; timeframe label `basis` 120/120; `index_value`, `bucket_weight` (9/120 non-null), `liquidity_tier`, `vol_regime_label`: no basis field | partial |

Other row fields: `patch_id`, `asset_class`, `index_value`, `pinned`, `stamps` 120/120; `bucket_id`/`bucket_weight` 9/120; `pin_reason` 0/120 (no row pinned).

## 3. CONFIRMED DEFECTS

1. **The table cut ignores the attention index for unfocused patches.** emission.py:500 `patch_rank.get(r[0].patch_id, 10 ** 6),` with run_prospecting.py:423 `ranks = {p: i for i, p in enumerate(result.focus)}`. Only the 8 focused patches carry a rank; all others tie and are ordered by `-(r[2].daily_vol or 0.0)` before `rows = rows[:top_n]` (emission.py:502). Today 73/120 rows (61%) are placed by raw volatility. 66 of them come from patches whose index is below forex/majors (0.2192) and commodity/spot-metals (0.1142), and FX/commodity are excluded on any day their patch is not focused (97 of 100 days for FX, 100 of 100 for commodity). This is why the table carries no FX or commodity row against the C-G20 watch floor.
2. **`index_value` on every row is daily volatility, not the index.** emission.py:529 `index_value=reading.daily_vol`. 120/120 rows carry the vol number from their own rank_basis. Creation's `attention_order` ranks "by the table's own index" (loop_background.py:3696), so it orders by volatility.
3. **rank_basis misstates the ordering for 73 rows.** emission.py:516-518 writes the same `ordering_note` "allocator focus order across patches (attention index v1, grade E), vol tie-break within a patch" on every row, including the 73 unfocused rows that were ordered by vol alone.
4. **No acquisition proposal is costed.** In emission.py:448-460 the ACQUISITION_PROPOSAL entry has no cost_vector. The store has `cost_vector: null` on 24,644/24,644 proposals (230 today), so Hussain has no costed spend decision in front of him (C-O5 as ruled).
5. **Three extractability factors are constants, including the Sharia long-leg term.** attention_index.py:179/150 write `long_leg_share=1.0`, `life_remaining=1.0` and `diversification=1.0` "neutral prior (unmeasured, grade E)" on 43/43 index values, and no module produces any of them. A short-leg-only effect scores in full, against the ruled hard zero (C-O8).
6. **Crowding is 0.0 in every index value.** run_prospecting.py:302 "Crowding stays UNMEASURED in the index"; attention_index.py:187 `crowding = 0.0`. This holds on 43/43, so no crowding penalty or tilt exists (C-O13).
7. **P-R34 hysteresis is not wired, and only the 1d bar is labelled.** `apply_hysteresis` has no caller, and condition_stamps.py:88 labels `"1d"` only. Labels are one day's raw read.
8. **Forex and commodity would be labelled against a 320 bps toll.** emission.py:513 `_rt_cost` has only crypto and equity, and :536 falls back to `0.032`. EURUSD's median move (~0.0066) is below that, so an FX row with vetted volume would read UNSUITABLE. This is confirmed in code; no row is affected today.
9. **Creation takes instruments from outside the table.** loop_background.py:3697 says "a reordering, never a filter". On 2026-12-10, 21/24 REGISTERED episode rows are off today's table, and 4,114/4,539 `bg_data_gate.json` records are off it (C-O1).
10. **Hand-off rows carry the trial's bar date as the spawn date.** handoff.py:147 `occurred_at=s["date"] or on`. 54 rows are dated 2022-2025, so `pipeline_latency` shows hand_off before sentinel (board-admitted `"2022-02-16 03:00"` vs `"2026-09-08"`), and no latency duration is computed (C-O9).
11. **Attention is allocated at one level only.** universe_graph.py:73 builds every patch_id as `class/market/segment`, and 45/45 ledger patch ids are depth 3 (C-O6).
12. **No table history is kept** (handoff.py:28-29: "The fabric keeps no history of past tables"). Past table composition and K6 churn can be reconstructed only indirectly. The FX history above rests on FOCUS and hand_off rows.

## UNCONFIRMED

- condition_stamps.py:68 `"vol_regime_label": (_tertile(vol, universe_vols)` is a cross-sectional tertile of today's universe vols. It does not look like a per-instrument filtered regime "never revised backward". I have not checked how the design defines the label.
- The K4 trend after 2026-10-12 is a lower bound from overwritten `screened_on` dates. The figures before 2026-10-12 come from git snapshots.
- The table reconstructions for past days (11-21 to 12-04) use today's screen_buckets and an assumed k of 120. The class shares are indicative; only 2026-12-10 was checked against the real table.
- The 2026-12-10 spawn count matches instruments by bare symbol (`.CC` and `.FOREX` suffix stripped, the same rule as handoff.py `_bare`).

## 4. Helper scripts and commands (all read-only; folder `research/data/R-FABRIC-CONTRACT-2026-12-10/step3/`)

- `os_reconstruct_cut.py <prospecting dir> [day]`: rebuilds the cut from ledger LOOK, FOCUS_DECISION and screen_buckets. Used for check (a), run for 2026-12-10 and 11-21 to 12-04.
- `os_k4_coverage.py <prospecting dir>`: K4 against universe snapshots using current verdicts.
- `os_k4_git.py <day> <prospecting dir>` with stdin from `git show <c>:data/prospecting/screen_buckets.json`, looped over `git log --format=%h --all -- data/prospecting/screen_buckets.json`.
- `os_k9_yield.py <prospecting dir>`: K9 per patch; reproduces gate_feedback.json.
- `os_co2_fields.py <targeting_table.json>`: per-field shares, stamps, label-vs-basis check, and index_value = vol check.
- Inline: event counts `grep -o '"event": *"[A-Z_]*"' fabric_ledger.jsonl | sort | uniq -c`; FOCUS history and INDEX ranks (py over `grep FOCUS_DECISION` / `INDEX_VALUE`); ev_basis term counts over 2026-12-10 INDEX_VALUE rows; proposal cost_vector counts; hand_off by class and date; git table snapshots `git show <c>:data/prospecting/targeting_table.json` for the 8 commits; kc4_pool 2026-12-10 REGISTERED episode rows vs table; bg_data_gate.json records vs table.
- Absence searches: `py -3.14 tools/capability_inventory.py --check` for long_leg_share, life_remaining, semantic prior, apply_hysteresis, table history, acquisition proposal cost (0 modules each) and hysteresis (7 modules, none a caller of apply_hysteresis). Grep `apply_hysteresis`, `long_leg_share`, `regime_weight|semantic_prior|demand_prior|cost_registry`, `diversification=` over adaptive_apex/ and scripts/.
