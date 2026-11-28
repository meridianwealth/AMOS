# Residue in settled register rows — verified against code, fault log and ledger (2026-10-09, read-only)

Companion data: `residue_verified.csv`, one line per item. Each line carries the code quote with file:line, the fault-log verdict with the matched cell, the ledger reference and the bucket. Working files are in `rv/`: the six parts `part_A1..A6.tsv` plus `part_X.tsv`, and `items.tsv`, the item list.

## What was re-extracted

`residue.py`'s keyword pattern selects **60 settled rows**. Of those, **24 non-fold rows** (B03 … X23) are mostly keyword false hits:
- 13 hit on prose such as *"is NOT"*, *"nothing — DONE"*, struck text, or a test name like `has_NOT_followed_yet`.
- 3 are measurements: D02, G01 and F02/G18.

They were kept as one line per row. Only C06 (2 items), X07 and F03 carry real residue, so they were split into items.

The **36 fold rows** (L03–L44) were split by their own (a)…(g) letters. Unlettered lists were split by `;`. The result is **133 items**. Total: **158 lines** = 21 whole-row hits + 137 items. The old figure of 135 came from a regex split that merged some items and split others.

Dropped from residue status, and why:
- **Struck text** (G09's "What remains", X06): the cell itself corrects it.
- **Rows whose residue was already marked DONE in the same cell** (L12.a, L14.c): kept, and graded as done since.

## Counts per final bucket (158 lines)

| Bucket | Lines | Distinct |
|---|---|---|
| (1) REAL UNTRACKED WORK — still true in code, no open CL / live Seq / FX- row, not ruled away | 43 | **38** (5 duplicates across rows) → **~31 suggested rows** |
| (2) real, tracked elsewhere | 14 | |
| (3) done since | 26 | |
| (4) deliberate non-action, correctly recorded | 24 | |
| (5) ruling owed | 25 | ~19 distinct rulings |
| (6) not work / false hit | 26 | |

The "25–30 buildable" estimate was close to the number of rows needed, but it did not identify which items they were.
- **Done since:** 26 items in fact closed later and were never marked in the row. Examples: CL-151 is fixed (addendum 652, 741be27), and CL-166 is fixed (659, 6cfdbd5).
- **Tracked elsewhere, by open faults:** CL-16, 39/40, 43, 55, 65, 120, 167, 171.
- **Tracked elsewhere, by live rows:** L21, Y03, G24, I50.

## Three findings beyond the per-item verdicts

1. **Orphaned folds.** Some residue is named *only* inside a fault row that has been dispositioned to a settled row, so `fold_clusters` and `register.py` read no open work. Examples:
   - CL-119 (L14.d = L18.e). `monitors.py:1352` still returns GREEN on "module present and batches on record".
   - CL-92's two parts. These say "named on I51", but I51 reads `BUILT … nothing — DONE` and names neither.
   - CL-29 (L28.a).
   - CL-71's zero-fill corroboration (L12.b).
   - CL-89's halt alert (L12.c).

   These are graded bucket 1.
2. **L31 `CR-TRUSTED-PREFIX` is BUILT on uncommitted code.** `scripts/loop_background.py` is ` M`. The working tree calls `trusted_reading` (`git grep` in the working tree finds 1 line). HEAD has none, and `git log -S trusted_reading -- scripts/loop_background.py` is empty.
   - `done_index` does not flag this, because the file has older commits (the TOUCH residual that L43.a names).
   - L04.a was graded "done since" on the working tree only.
3. **Most of the owed rulings are invisible to Hussain's sitting.**
   - `tools/rulings_tickets.py` reports *"No open tickets"*.
   - `alerts/rulings.queue()` holds 58 items, and of these only R-F57 (ADD-664), CL-34, CL-97 and CL-22 appear.
   - The self-resolved provisionals are seen only by the shadow receipt `HC.governance.interval`. That receipt reports *"32 of 34 provisionals awaiting confirm are INVISIBLE to the sitting"*. This is CL-105's mechanism.

## (5) Rulings owed — for Hussain

**Not carried anywhere** (no ticket, no queue item, not in the governance interval):
- L03.b — §46.9 "≥25% of the SPAN" vs the loops' COUNT split (ISUS 24.3%, MXNZAR 24.1%). `holdout.py:72-84`.
- L05.a — a ±1-step basis for the KC1/KC2 difference-scale arms (354 + 342 records read ABSENT).
- L06.c — whether the 30-calendar-day sentinel staleness gate (`sentinel.py:106 STALE_MAX_AGE_DAYS = 30`) should be per-interval. It allows 2,903 bars at 15m.
- L18.c — the unruled half of the 2026-08-19 regime-sizing ruling: the multipliers and the response to fragility.
- L22.c — registry vs fabric as the cost owner that gates a look. The same addendum (627) also leaves BH vs BHY open.
- L24.d — confirm the provisional that the regime loops belong under the daemon manager. The interval does not pick up addendum 626.
- L26.a — apply R-ECON-2's consequent, moving the haircut from 0.5 to 0.75. `config/system.yaml:186` still reads 0.5. It was raised on addendum 629's RULINGS line.
- L14.b — run the re-judge under a read-only OS account. This is the operator's act.
- L36.b — the §42 pre-registration for milestone measures 1, 5 and 6. Only health finding F-VAULT-ARCH-S42 carries it.

**Carried only by `HC.governance.interval` (shadow), not visible to the sitting:**
- R-F18-1/2 (L17.b, ADD-614)
- R-F23-1 and hand-trading a quarantined book (L19.g, ADD-615)
- R-EST-9 (L18.b, ADD-616)
- R-F28-1 (L23.a, ADD-628)
- HC-39d governs emitters (L25.d, ADD-630)
- the tier gate as a ledger entry, plus AGED_AFTER_DAYS/RERUNS (L34.b/c, ADD-654)
- the dial-CUSUM in-control run length (L40.a, addendum 651)
- R-F50-1/2/3 (L40.e, ADD-662)
- R-F53-1..3 (L36.d)
- R-F56-1 (L43.c, ADD-668)
- R-F46-1/2 (L44.d, ADD-669)

**In the sitting queue:**
- R-F57-1 and R-F57-2/3/4 (L41.a/d, ADD-664)
- CL-34's budget share (L22.b)
- CL-22, which carries L09.a (wire the live screen to `screen_core`) only indirectly.

## (1) REAL UNTRACKED WORK — one line each, with a suggested row title

**Live order path**
- L19.c + L23.b — `live_bot.py:1377` "LiveBot submits no exit (447's OCO)". "447" resolves to nothing in `id_namespace`, so an exit-design ruling may come first. → *CR-LIVE-EXIT-PATH: venue-held stop / exit for live and short fills*
- L19.d — `venue_guard.classify_outage` has no caller anywhere, and there is no neutral probe. → *CR-OUTAGE-PROBE-WIRE*
- L19.b — `reconcile_cash` is never given a `ledger_cash`, so there is no local cash ledger leg. → *CR-CASH-LEDGER-LEG*
- L12.b — nothing independently corroborates a zero fill before FLAT. This was lost when CL-71 was folded. → *CR-ZERO-FILL-CORROBORATION*
- L12.c — `alerts/rules.py:114-117` reads the lifecycle only in ENTRY_SUBMITTED, and no rule reads ERROR or HALT. → *CR-ALERT-LIFECYCLE-HALT*
- L19.e — IBKR client-id echo for lost-submit adoption. Fail-closed, so low priority. → *CR-IBKR-CLIENT-ID-ECHO*
- L23.f — OVERFILLED fills have no owner. Low priority. → *CR-OVERFILL-OWNER*
- L23.d + L23.e — two CHECK repairs. `order_race_harness.py:478` classes a WORKING partial as DIVERGED. `f23_race_triangle.py:157` matches literal strings that are now stale, so it answers both probes wrongly. → *CR-F23-HARNESS-CHECK-REPAIRS* (its own CHECK act, R3)

**Data / series cache**
- L04.b = L31.a — `bar_completeness.py:124` maps only `.US/.LSE/.L`, so .FOREX/.TO/.HK/.AU/.KO read UNDETERMINED and lose their newest bar. This moves which bars are trusted. → *CR-VENUE-SESSION-CALENDARS*
- L31.b — 134 of 135 `*_ohlcv` sidecars raise `ProvenanceMalformed`, and they never refetch (`market_data.py:238`). The fix is a one-time regeneration. → *CR-OHLCV-SIDECAR-REGEN*
- L06.a — `storage.py:118` still does tmp + `os.replace`. Measure concurrency, then use `durable_replace` or declare it safe. → *CR-STORAGE-ATOMIC-WRITE*
- L06.b — 17 cache readers sit outside the `_read_cached`/`pair_lock` door: `emission.py`, `held_book.py` and 10 scripts. → *CR-CACHE-READERS-THROUGH-DOOR*
- L03.c — no loop passes `development_bars` / `reserve_dated` for the screen span. The pilot half is on L01 and replay is on L02. → *CR-SCREEN-SPAN-RESERVE*
- L03.a — `loop_kk_queue.py:318` splits raw bars, not label-filtered returns. This moves a boundary, so it needs its own before-and-after. Low priority. → *CR-KK-QUEUE-BOUNDARY*
- L33.b — five modules read `SERIES_SPEC` by hand, held only by a ratchet. → *CR-SERIES-SPEC-MIGRATION*
- L33.c — the proxy docstring at `mc_live_edge_monitor.py:186` is stale, and its owner F42 has no open row. Trivial. → *fix the docstring*
- L41.b — which co-movement series the held book uses for ISUS. An open question; low confidence it is wanted. → *CR-HELD-BOOK-COMOVEMENT-SERIES*
- L41.c — R-F57's pre-registered experiments: weekly T1, constituents, premium vs NAV. The row names no cluster. → *CR-R-F57-EXPERIMENTS*

**Research / creation loop**
- L09.b — `screen_core.py:893 SHAPE_STATISTIC` has 7 of 11 shapes. The other 4 are SPEC SILENT and may need a spec answer first. → *CR-SHAPE-STATISTICS*
- L22.a — no loop imports `shape_hunt` or `look_ledger`. This is sequenced behind the L09.a wiring ruling. → *CR-HUNT-WIRE*
- L28.a — the timing-permutation leak reading has not been run on the sealed plant store's real pairs. It is named only in folded CL-29. → *CR-LEAK-PERMUTATION-REAL*
- L28.d = L32.c — R-CL-18's MinTRL-sized rolling holdout. `holdout_discipline.py:118` defers it to "a different open item", and no such item exists. → *CR-ROLLING-HOLDOUT*
- L32.b — retire `PBOResult.stochastic_dominance` (`pbo.py:248`), with a before-and-after. → *CR-RETIRE-STOCH-DOM*

**Regime / cross-asset**
- L24.b + L24.c — nothing grades `panel-stalled` rows, since they keep the store fresh. `seed_gap_days`, now 44–48 days and growing, is read only by the MC gate. → *CR-REGIME-INPUT-STALENESS*
- L42.b — `run_regime_proposals.py` is not scheduled. Without it no SCORED row arrives, and milestone measure 7 will go STALE. → *CR-REGIME-PROPOSALS-SCHEDULE*
- L27.c — the S&P membership cache is frozen at 2026-08-24. Low priority. → *CR-BREADTH-MEMBERSHIP-REFRESH*

**Health checker**
- L14.d = L18.e — `monitors.py:1352` grades the four batch-station questions GREEN on module existence (CL-119, orphaned fold). → *HC-BATCH-STATION-GREEN*
- L14.e — CL-92's two unreached parts. The pointer to I51 is false. → *HC-CL92-UNREACHED-PARTS*
- L14.a — aimed plants plus a healthy-copy false-alarm rate for each UNPROVEN question (`question_proof.py:50-51`). → *HC-AIMED-PLANTS*
- L14.f — surface the benchmark's per-class MISSED verdicts as a hunt list (`fold_clusters.py:611` assigns it to F20, which reads done). → *HC-BENCHMARK-HUNT-LIST*
- L26.c — `cited_values.py:215-225` scans `.py` UPPERCASE constants only, so YAML config values and call arguments are never compared with their rulings. → *HC-CONFIG-VALUE-LENS*
- L13.c — `mc_loop_stage_noop.py:703-708` reaches 10 of 19 paths, and "recorded as open work" points nowhere. Low priority. → *CR-NOOP-GATE-WORLDS*

**Governance tooling**
- L10.a = L25.a — the hand-rolled fold appliers in `tools/fold_pending/` have grown from 9 to 17 `*_apply_fold.py`. → *CR-FOLD-APPLIER-CONSOLIDATION*
- L13.a — `tools/id_namespace.py --check L11` prints "NOTHING ISSUES IT". → *REG-L-LABEL-SPACE*
- L26.b — `runtime/economics.py:116-121` still says "KC4 IS NOT BUILT" and R-ECON-2 "PENDING_TRIGGER", and a `~~` strike opened at line 95 is never closed. It can ride with L26.a. → *CR-ECONOMICS-DOCSTRING*
- L44.c — `alerts/rulings.py:177` uses `line.split(" | ")`, not `_cells`. This is latent: they agree on 163/163 rows today. → *CR-RULINGS-SPLITTER*

## Caveats

- Code verdicts were made at a moving HEAD, with other sessions committing during the run. HEAD moved from 6f6565a to 02e4fb88. The daemons are on stale commits, which was noted and not investigated.
- "Not covered" means: no open CL, live Seq row or open FX- row matches the mechanism by module or function name and key terms. A row phrased entirely differently could still be missed.
- Some bucket-1 items are low priority or may not be wanted: L33.c, L41.b, L19.e, L23.f, L13.c and L27.c. They are listed because the conservative test (still true, not covered, not ruled away) holds, not because they are urgent.
