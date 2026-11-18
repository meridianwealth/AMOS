# R-CL771: OPEN register items no cluster can own (F202-NON-CL-OPEN-ROWS)

- **Session:** A1, worktree wt-A1, 2026-11-17.
- **Row:** CL-771 (vault 02171b0b, repo 40740009).
- **Ask:** Hussain, 2026-11-17, "i need all of these fault rows folded into clusters".
- **Read at:** HEAD 40740009.

## Route (R4)

**The claim:** open work in the register is owned by nobody.

**File and quote:** `tools/fold_clusters.py` `open_rows`, "The fault rows still OPEN: no disposition, OR a Status cell reading OPEN". It reads `i.prefix == "CL"` only. Every board reader takes its rows from `open_rows` or `CLUSTERS[*].rows`: `coverage` and `--check`, `assignment_health.assess`, the dispatcher, and the close's leg R. A non-CL row that reads OPEN reaches none of them.

**Step 1 (our own data):** measured with `build_index()` and `status_reads_open`. 45 non-CL rows in live registers read OPEN with no open, clustered CL row under them.

**Step 4 (who consumes):** no consumer reads a non-CL row's Status.

**Step 6 (the ledger):** addendum 1288 counted 30. It asked whether a row had *no CL member at all*.

**Clause (a), a contradiction between two owners IS the finding.**
- Addendum 1288 says "17 of them have no CL member at all".
- The assistant's re-check says "the remaining unowned work is these 30 non-CL items".
- Fifteen CR rows have members, but every member is closed, because the members were FOLDED BACK INTO the reopened summary row. CR-LIVE-ORDER-PATH's Status names its unfinished items as "(b) ... CL-176; (c) ... CL-174 ...; (d) ... CL-175; (e) ... CL-179". CL-174, CL-175, CL-176 and CL-179 each read "FOLDED 2026-10-09 as `CR-LIVE-ORDER-PATH`".

So the count is 45, not 30. Raised with amos-assistant and agreed: "Proceed on all 45".

## Differential

- **G1: nothing reads a non-CL row's status.** Clusters hold CL ids only, so a summary, CP or M14 row is invisible to every board reader.
- **G2: rows filed without a CL id.** The door issues CL ids only. Older rows (CP-, M14-, GOV-) came from earlier registers.
- **G3: a fold into an OPEN summary row erases ownership.** When a disposition's target is itself OPEN and unowned, the work is folded into nothing. This is CL-770's defect one level up.

**What separates them.** G2 explains why such rows exist, and G3 explains the fifteen circular ones. Neither explains why nobody SAW them; only G1 does. Fixing G2 or G3 alone would leave the next reopened summary row invisible again.

**The build is G1:** a reader of every live register's non-CL rows. Then each of today's 45 is given an owner, which closes G2 and G3 for them.

## Gap (R3)

**What is missing:** any reading of a non-CL register row's Status when deciding whether open work is owned.

**What the system does today without it:**
- 45 OPEN items are listed in the register and nowhere else;
- `--check` says every open fault is in exactly one cluster;
- the nightly sees nothing.

## Classification

- Money, a venue order, the universe or compliance: none in the build. Rows that ARE such items are logged OPEN with their ruling cells, and nothing is acted on: CP-POSTONLY's live order, GOV-Q6's Sharia authority, CP-KRAKEN-TIER's route.
- No section 51 or 46.3 amendment.
- No append-only rewrite: the vault cells are struck, then appended to.
- No external send.
- No new number in a decision path.
- Not parked.

## Pre-mortem

*Assume this failed in a month. Why?*

1. **A new prefix appears.** `RETIRED_REGISTERS` is the only exclusion, so the new rows are read and flagged. That is the fail-closed direction, as wanted.
2. **A carrier closes while its item stays OPEN.** `unowned_items` names the item again, which is correct.
3. **`--check` fails while items are unowned, and reds peers' closes.** Mitigated by landing all 45 carriers in one coordinated act with amos-assistant. `--check` names the exact items.
4. **CARRIES drifts from the register.**
   - An entry whose qid is gone carries nothing.
   - An entry for a closed CL row owns nothing (pinned by a test).

## Research (graded)

| Source | Grade | Finding |
|---|---|---|
| Reason, *Human Error* (1990), latent conditions | A | A latent failure persists when no feedback loop reads it, so visibility is the control. |
| Graber, Franklin & Gordon 2005, *Diagnostic error in internal medicine* | A | Premature closure is the commonest judgement error. Hence the differential above. |
| ITIL 4 Problem Management practice guide (Axelos; sells certification and training) | B | Every known error carries an owner and a status tracked to closure; a record with no owner is a process failure. |
| Counter-view: Lean "stop the line" (Toyota practice as published by practitioners selling Lean consulting) | B | It argues for refusing new work while any item is unowned, not only reporting it. Taken in part: `--check` FAILS (the stop). The nightly finding is AMBER, because for a non-CL item the nightly has nothing to reopen. |

Decided on A: an unread record is a latent condition, so build the reader. B shaped the rest: every item gets an owner and a status. C was not leaned on.

## Reconciliation

Each source shows something different:
- **Code** reads CL rows only.
- **Vault** reads the rows as OPEN. CR rows were reopened by addendum 665 with named residues.
- **Ledger** (addendum 1288) counted 30.

**Why they disagree:**
- An unbuilt intent. Addendum 665 reopened rows, and no reader followed them (CL-770's cause).
- A stale count. Addendum 1288 counted rows with "no member" rather than rows with "no open, clustered member".

**Reconciled:** 45 items, each read against the code. The verdicts are below.

## Own measurement (step 10)

All measured on this tree and the live stores (derived from data):
- `unowned_items(build_index())` returns 45 at 40740009.
- Each row was read against the code by five read-only readers. Their verdicts are below, each with file:line and the grep that was run.
- **Z01 was re-measured by A1** on the live tester store, through the weekly headline's own path (`trading_headline._t1_rows`, `forward_exposure.bar_path`, `evidence_sizing.evidence_sizing`). 49 legs: SIZED 1 (S-BG-0239, 48 informative, sized 0.00064, lower-95 -0.0144), UNSIZED_BELOW_FLOOR 44, NON_POSITIVE 2, NO_EVIDENCE 2.

## Simulation (step 13)

No figure, threshold or policy moves, so step 13 does not apply. The plants are the proof:
- `tests/test_cl771_unowned_items.py` pins the vault at 02171b0b.
- On the parent the reader is absent, and all 6 tests written first fail (AttributeError): **RED**. With the build: **GREEN**.
- **Twin:** HC-ARCH-DRIFT, carried by CL-92 (open, F20), is not listed in either state.
- **Scenario coverage:** the research names three cases (an unowned item is named; a closed carrier owns nothing; a retired register is not read), and each one is a test.

## Break-test before adopting

- **Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences:** not a statistical claim, so none applies.
- **A settled ruling it re-opens:** none. It enforces addendum 665's reopenings and Hussain's 2026-11-17 order.
- **An existing module it duplicates:** none. It reuses `status_reads_open` (CL-770), `build_index` and `CL_DISPOSITION`.
- **CARRIES rather than dispositions:** a disposition is a recorded fold, and `id_registry.unfolded_cl_ids` counts it as folded. Writing dispositions would make OPEN carriers read folded, which is the defect CL-770 named.
- **What breaks:** `--check` fails until all 45 are carried. Landing is coordinated with amos-assistant.

## Agreement

**Agreement:** code, vault and ledger agree that a row the register calls OPEN is unfinished work. They disagreed only on which rows the board could see.

**Where they still disagree:** the nightly finding is AMBER (shadow until the detector gate admits it), while `--check` fails hard. Both name the same items.

## Dispositions

- **Closed with evidence in the Status cell (vault d7976af5):**
  - Z01 M14-EVID: DONE. This fires G10's build trigger under ruling 737.
  - L42 CR-REGIME-PROPOSALS: FIXED in code (456cf8d9). Its live effect waits on an adopt.
- **Carried by an existing open row:** L10 CR-GOV-READINGS (a), by CL-676 (F140).
- **New CL rows into live hands (A1, vault d7976af5):** CL-772 through CL-783.
- **New CL rows into no-hand and new clusters:** the 33 drafts the door refused to A1 (OWNER_BUSY: one hand per session). They were logged by amos-assistant and pooled. The ids are recorded in the addendum.

## Per-row verdicts (read at 40740009 by five read-only readers)

G1 (HC + CR-REGISTER-SHAPE), read at 40740009:
- HC-DQ-BTC-NOV2025 (D9) OPEN: data/BTCUSDT_1d_full.csv 2025-11 = 0 bars (10=31, 12=31); readers scripts/loop_first_pass.py:101 _load_btc (imported by loop_kk_queue.py:72, loop_extended_pilots.py:34), scripts/fetch_crypto_universe.py:60. Cache BTC-USD_CC_daily.csv has 30 Nov bars. owner scripts/loop_first_pass.py; cluster F70-DATA-GAP-OPEN-ITEMS.
- HC-DQ-DECISION-KEY (D10) OPEN: artifacts/live/decisions.jsonl 12,513 rows keyless; paper 129; paper_test keyless; writer adaptive_apex/runtime/trade_recorder.py:59-60 record_decision adds no key/ts. owner trade_recorder.py; NEW cluster (decision record key).
- HC-PERSIST-ASK (I30) PARTLY: (1)(4)(5) DONE (add. 693); (2) trade count both units OPEN (bg_failures.jsonl last row no flips/round_trips); (3) w_form OPEN; (6) unverified. owner scripts/loop_background.py; (2)->F198-PILOT-TRADE-UNIT-WIRING, (3)->F12-ENSEMBLE-STATION.
- HC-BOUNDARY-EXEMPT (I32) OPEN: conftest.py:65-69 LIVE_HEALTH_EXEMPT; tests/test_l_metamorphic.py ~110-126 appends/restores live data/health/watcher_cadence.jsonl. owner tests/test_l_metamorphic.py; cluster F96-SUITE-WRITES-REPO-CACHE.
- HC-LENS-RECORD (I57) OPEN: no nightly reader of research/breaktest_record.py (only scripts/mc_breaktest_record.py, mc_effective_n_floor.py). owner scripts/run_health_checker.py; cluster F193-GATE-MEASUREMENT-UNCALLED.
- HC-LEFTOVER-GATE (I60) PARTLY: handoff_check.py:1030-1043 check_leftovers (tag + issued id) DONE (47a30072, add. 773); OPEN: RULING tag vs needs-ruling cell, FIXED tag files within diff. owner adaptive_apex/governance/handoff_check.py; F91-SESSION-ACCOUNTABILITY.
- HC-LEFTOVER-NIGHTLY (I61) PARTLY: assignment_health.py:275 verify_f on CLOSED, shadow; OPEN: per finished-row blocks, id still live (not just issued). owner assignment_health.py; F91.
- HC-DQ-SLO-WIRE (G36) OPEN: vendor_slo.aggregate (:166) no production caller (grep vendor_slo|slo_bucket|slo_count). owner scripts/run_health_checker.py; F14-VENDOR-FETCH-AND-TIME.
- CR-REGISTER-SHAPE (L44) PARTLY: (c) OPEN adaptive_apex/alerts/rulings.py:248 line.split(" | ") in _fault_rows; (d) R-F46-1/2 provisionals unconfirmed (ruling); (a)(b)(e) done/declared. owner rulings.py; F46-REGISTER-SHAPE-UNWATCHED.

G2 (GOV/M14), read at 40740009:
- GOV-Q6 (X01) OPEN-RULING (external authority appointment): add. 150 interim self-appointment; crypto_screening.py:364 CONDITIONAL S4 "not yet ratified by an appointed Sharia authority (DR02)"; add. 562 sec.5 premise false (ETH present), substance stands. owner compliance/crypto_screening.py; F71-PERMISSION-OWNERS-DISAGREE.
- GOV-Q5 (X08) OPEN-RULING: no ruling (ledger 47077 list only). owner governance/authority.py.
- GOV-G3 (X09) OPEN-RULING built-unratified: authority.py:227 gates_required=(Gate.G6,)  # D1.
- GOV-G4 (X10) OPEN-RULING built-unratified: authority.py:59 RECOVERY as environment.
- GOV-G5 (X11) OPEN-RULING built-unratified: runtime/universe_applicability.py:69 NOT_APPLICABLE_AT_CURRENT_SCOPE; add. 562 sec.4 same question as GOV-Q2; scope premise stale (traded_universe=2).
- GOV-Q2 (X12) OPEN-RULING: add. 562 sec.4 scope ruling on 5 order-only scenarios A1-3, A5-3, B3-1, J1-1, G2-4 (row says 4). F126 holds J1-1's part.
- GOV-Q7 (X14) PARTLY: (i) code collision OPEN-RULING; (ii) 80bps floor DONE (add. 405; cost_registry.py:1385 spread_spread_bps=0.0782, :1408 impact 2.2551); (iii) kill switch scopes VENUE/INSTRUMENT/STRATEGY no production consumer (grep: only scenarios/apex_harness.py:2011, mc_); GLOBAL wired run_live_loop.py:113; (iv) OBSOLETE (GOV-SIGN closed add. 562; 7/136 stale, CL-747 run 147 scenarios). owner runtime/kill_switch.py; NEW cluster (kill scope unwired).
- M14-E23 (Y03) OPEN, ruled to stay open on stated absence (add. 665 note, ledger ~80777; X23 do-not-buy add. 562; add. 573 sec.5). owner scenarios/apex_harness.py; F85-US-REALTIME-ENTITLEMENT.
- M14-EVID (Z01) DONE: re-measured by A1 (see Own measurement): 49 legs, SIZED 1 (S-BG-0239). Fires G10 build trigger (ruling 737).
- M14-E24 (Z02) OPEN, premise wrong: apex_harness.py:1251 LEGS hardcoded (ISUS §32 fills); e2_4 never reads fill store. owner apex_harness.py; F72-FILL-CAPTURE-UNSCHEDULED.
- M14-BREADTH-RESTATED (Z3) OPEN: no re-stated years-to-evidence since ledger 73175/74335. owner research/detectability.py; F13-BREADTH-AND-THEME.

G3 (CP), read at 40740009:
- CP-VENUE-IDENTITY (H2) OPEN: compliance/universe.py:21-31 InstrumentSpec no __post_init__; runtime/pipeline.py:905 venue=market_event.get("venue") -> :1834-1836 cost_model.estimate(venue=venue); compliance/sharia.py:53 venue=instrument.venue; no comparison. owner adaptive_apex/runtime/pipeline.py; NEW cluster (venue identity).
- CP-PAPER-SIG (G10) OPEN, sequenced by ruling 737 (trigger Z01's first sized row or 2026-11-30; cond.3 needs unpriceable instruments registered/ruled; CL-346 F101 first): testing/t1_paper.py:275-277 step_paper size-blind; testing/asset_access.py:134 SIDE_COST_BY_CLASS. CL-332 no code, CL-345 folded unfixed. owner t1_paper.py; F95-PAPER-FX-NOTIONAL-FREE.
- CP-RELOOK (G23) OPEN: scripts/loop_background.py:4410-4412 parks on cost abstain; research/cost_abstain.py:77-80 says relook is G23's; no relook. owner scripts/loop_background.py; F10-LOOP-COST-INPUT.
- CP-KRAKEN-TIER (X17) OPEN-RULING: cost_registry.py:650-660 ladder 80@0/60@2500; AoP route unregistered; ledger ~57132-57172 "NOT resolved". owner cost_registry.py; NEW (operator act + route choice). ruling yes.
- CP-POSTONLY (Y07) PARTLY: fill/ttf/markout DONE grade D (add. 476, execution/maker_fill_replay.py); cancel+timeout OPEN, no post-only resting order path (grep oflags 0). owner execution/live_kraken_adapter.py; NEW (maker live probe). (venue order => classification STOP for build)
- CP-GATE-NORMALISE (G35) OPEN: prospecting/screening_gate.py:512 asset = instrument.split("-")[0].split(".")[0]; compliance/crypto_screening.py:179 normalise() not called. owner screening_gate.py; F156-DISCOVERED-BASIS-MISATTRIBUTED.
- CP-PREVIEW-PENCE (G38) OPEN (row mechanism contradicts code): scripts/ibkr_cost_preview.py:59 regex reads 'C8308.00' as 8308.0 (row says None); no unit resolution. owner scripts/ibkr_cost_preview.py; F82-NON-US-EQUITY-COST.
- CP-PRICEABLE-SPAN (G39) OPEN-RULING: registry min effective_from 2026-05-31; research/backtest_costs.py:210-235 counts resolved/assumed bars. owner cost_registry.py; F128-UNPRICED-T2-REGISTRATIONS. ruling yes.
- CP-UNIVERSE-TWO-SOURCES (G40) OPEN: config/system.yaml:63-65 traded_universe; compliance/eligibility_registry.py:521-526 one-way check only. owner adaptive_apex/config.py; NEW (traded universe one source).

G4 (CR live/regime), read at 40740009:
- CR-CACHE-PAIR-WRITE (L06) PARTLY: CL-61 scope FIXED (1288); market_data.py:718-726 _publish via write_texts under pair_lock. (a) OPEN storage.py:109-118 tmp+os.replace undeclared, dormant (store_bars no caller); (b) PARTLY emission.py:207/355 read_shared_text, no pair_lock/digest; ten scripts read cache directly; (c) OPEN-RULING sentinel.py:111 STALE_MAX_AGE_DAYS=30 per-interval staleness (add.~81421). owner market_data.py; F103-CACHE-PAIR-JOINT-READ.
- CR-REGIME-STATION-WIRE (L21) OPEN: run_station only def regime_weight_test.py:374; station_footprint.py:183 "no caller". owner scripts/loop_background.py; F11-REGIME-MODULES-UNREACHED.
- CR-RULE-PROGRAMME (L98) OPEN standing: tools/rule_programme.py owed -> 8 cells short. owner config/rule_programme.yaml; F142-RULE-BREADTH.
- CR-FORWARD-EXPOSURE (L12) PARTLY: (a) DONE add.625 CL-116; (b) OPEN live_lifecycle.py:211-214 FLAT on second identical read, no trades query; (c) OPEN alerts/rules.py:160-178 stuck_entry only ENTRY_SUBMITTED, no ERROR/HALT reader. owner alerts/rules.py, runtime/live_lifecycle.py; F16-PAPER-AND-FORWARD-EVIDENCE.
- CR-LIVE-ORDER-PATH (L19) PARTLY: (b) reconciler.py:139-141 ledger_cash never passed; (c) live_bot.py:1579 no exit (CL-174 exit design owed - ruling); (d) classify_outage no caller venue_guard.py:124; (e) PARTLY IBKR cOID 7b9af242 CL-536, resting order echo undecidable; WS delta OPEN; R-F23-1 + hand-trading OPEN-RULING. owner runtime/live_bot.py; F23-TESTING-ENGINE-LOG.
- CR-LIVE-PATH-RESIDUE (L23) PARTLY: (a) R-F28-1 provisional (ruling); (b)=L19(c); (c) PARTLY lock; (d) order_race_harness.py:621-623 DIVERGED no WORKING-partial; (e) scripts/f23_race_triangle.py:156-157 stale literals; (f) partial_position.py:140-142 OVERFILLED no owner; (g) grade E. owner runtime/order_race_harness.py; F26-ORDER-RACE-CLASSIFIER.
- CR-REGIME-LIFECYCLE (L24) PARTLY: live call DONE (672); (b) panel-stalled graded by nothing; (c) seed_gap_days no reader, live regime_loop_calls newest seed_gap_days 78 despite CL-739; (d) daemon_manager.py:138 PROVISIONAL (ruling). owner scripts/regime_loop.py; F32-REGIME-LOOPS-NOT-RUNNING.
- CR-CROSS-ASSET-PANEL (L27) PARTLY: scales DONE (CL-137, 647); (c) cross_asset_panel.py:606-610 _wikitext cache Aug 24, rebuild_breadth_pit.py no scheduler. owner runtime/cross_asset_panel.py; F14-VENDOR-FETCH-AND-TIME.

G5 (CR research/gov), read at 40740009:
- CR-GOV-READINGS (L10) PARTLY: (a) OPEN but CARRIED by CL-676 (open, F140-CLOSE-COST, A9): governance/fold_apply.py step 2/5 bf628979; 46 tools/fold_pending/*apply_fold*.py. -> CARRIES CL-676 (no new row).
- CR-CHECK-CAN-ANSWER (L14) PARTLY: (a) OPEN health/question_proof.py:49-51 per-question plant not built, :186; (d) DONE monitors.py:1345 CL-349/CL-119 d1eb7982; (f) OPEN benchmark GRADES MISSED classes no standing hunt list (fold_clusters.py:661); (e) on I51/CL-92 (CL-92 open, F20 hand #6 CLOSED -> no live hand). owner health/question_proof.py; F20-HEALTH-ESTATE.
- CR-SELECTION-SHADOW (L28) OPEN: (a) selection_overfit.py:122-124 timing permutation, timing_block no caller outside module (2nd half = gate criterion ruling); (d) holdout_discipline.py:117-119 R-CL-18 MinTRL window still open (ruled). owner research/selection_overfit.py; F01-JUDGE-VALIDATION-SET.
- CR-HOLDOUT-DISCIPLINE (L32) OPEN: (b) pbo.py:248/:543 stochastic_dominance = median comparison, :255-257 CL-141 still OPEN; (c)=L28(d). owner research/pbo.py; F01.
- CR-ISUS-PROXY-FIDELITY (L41) OPEN: (b) held_book.py:57-65 SPY.US proxy, R-F57-1 unruled (t0_parity.py:132, id_registry.py:1180) ruling; (c) R-F57 three experiments not run (research/R-F57-isus-research-proxy.md:108). owner research/held_book.py; F57-ISUS-RESEARCH-PROXY.
- CR-REGIME-PROPOSALS (L42) DONE in code: scripts/loop_background.py:3456-3465 sweep_once (456cf8d9, add. 1265; CL-195 BUILT 2026-11-16); not in release b88fad4a (adopt pending). -> close FIXED with evidence (live effect waits on adopt).
- CR-DATA-GATE PARTLY: (1) measured spread before promotion OPEN (promotion_judge.py:309-346 a-f no spread); (2) decision-vs-first-tradable flip OPEN (no state); (3) PARTLY horizon_rule reason-text only (fill_convention.py:910). owner testing/promotion_judge.py; (1)(2) F03-DATA-GATE-GATES-NOTHING, (3) F131-INTRADAY-HORIZON.
- CR-DATA-ACTS (L58) PARTLY: (i) series/presample.py:92 US 1m pre-sample NOT BUILT; (ii) 105 vendor-defect series parked tools/data_acts.py:138-139 (procurement?); (iii) wait, research/data_gaps.py:84. owner series/presample.py; (ii)(iii) F70, (i) NEW.

*Dated addition, 2026-11-18 (session A6, F74 / CL-322; a restatement, not new research):* this note grades
its sources in a table whose grade sits in a later column, and `tools/r24_conformance.py` reads a grade only in a
table's FIRST column. The rows below copy this note's OWN grades, unchanged, each citing the line it restates.
No source is added and none is regraded.

| Grade | Source, as graded in this note |
|---|---|
| A | Reason, *Human Error* (1990), latent conditions (line 70) |
| A | Graber, Franklin & Gordon 2005, *Diagnostic error in internal medicine* (line 71) |
| B | ITIL 4 Problem Management practice guide (Axelos; sells certification and training) (line 72) |
| B | Counter-view: Lean "stop the line" (Toyota practice as published by practitioners selling Lean consulting) (line 73) |
