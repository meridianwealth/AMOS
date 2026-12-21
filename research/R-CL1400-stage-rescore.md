# R-CL1400: L01 and L04 owed their stage re-score, and L01's named re-measurement could not measure the wired loop (F262 / CL-1400)

*Session A3, worktree wt-A3, 2026-12-21. Hand F262-STAGE-RESCORE-UNRECORDED, batch B-2026-12-18 (Hussain, "approved"). Built on 60e0194f.*

## 1. Route (R4)

**The claim.** Vault `05-build/open-items.md` row CL-1400: *"no record shows either, so both items read OPEN with no carrier"*. L01's Verified-by cell owes *"the pool's kill-on-minimum share (80% of 29,168 pilot resolutions on 2026-10-05) is re-measured by `scripts/measure_pilot_trade_unit.py` after"* and *"the re-score of every scenario bearing on the pilot recorded"*; L04's owes *"the re-score of every scenario bearing on the bar-completeness path recorded"*.

**Step 3 (the provenance and its scope) answered a second claim the row did not make.** `scripts/measure_pilot_trade_unit.py` at 60e0194f, `measure_cell`: *"trips_bar_flips = flips / n_bars  # the loop's figure"* and *"window = net[w_lo_k:w_hi_k]; counted = _count_round_trips(window)"*. Those are the loop's PRE-wiring lines (`scripts/loop_background.py` strikes them: *"~~`trips_bar = (flips / len(posmap)) if posmap else 0.0`~~ was position FLIPS per bar"*). A re-run as the row asks would re-measure the old unit and label it "today".

**Step 5 (the store that records what happened).** `data/trials/kc4_pool.jsonl`, live, read 2026-12-21: every pilot resolution carries `run_pilot`'s clause *" || trades counted from {count_basis}"*. The first row reading *"counted from positions"* is dated **2026-12-08**; every pilot row from 2026-11-19 (the F198 commit) to 2026-12-07 reads *"counted from return runs (approximation)"*. The standing loops run a release (CL-244), so the wiring reached them at an adoption, not at the commit. The script split the pool by month only.

**Step 5 again, the 2026-10-05 figure.** `artifacts/measure_pilot_trade_unit.json` (dd25f057): `kills_on_minimum` 23,360 with `forms` `{"pilot kill:": 11679, "kill:": 11681}` against `continues` 5,808; 23,360 / 29,168 = 80.1%, which is L01's "80% of 29,168". The kill pattern `KILL_RE` reads both forms (`^(?:pilot kill|kill): `); the continue pattern `CONTINUE_RE = re.compile(r"^continue:")` reads one. Each pilot writes its verdict in both forms (the near-equal pairs), so the share divides two forms of kills by one form of continues. Clause (c): the figure was a measurement, and its value was wrong; nothing declared it an approximation.

## 2. Differential

1. **The re-score was simply never run** (the row's own reading). Evidence for: no addendum names one. Evidence that it is not the whole gap: running the named script would not have measured the wired loop (§1, step 3).
2. **The measurement instrument is stale against the wiring** — it models the pre-wiring arithmetic and cannot split the pool by the unit actually used. Separated from 1 by reading the script against the loop: confirmed.
3. **The 80% figure is itself mis-measured** (continue form missed). Separated by recounting the pool with both forms: confirmed (§4).
4. **A scenario module reaches the pilot or the bar-completeness path and was not re-scored.** Separated by the reach search (§9): the pilot, none; bar completeness, the J1 family through the shared `runtime/session_calendar.py`.

## 3. Gap (R3)

**What is missing:** an instrument that measures the pilot as the loop now runs it, and splits the pool's resolutions by the unit each was counted in; and a recorded re-score for both items. **What the system does today in its absence:** L01 and L04 read OPEN with no carrier, blocking F198's close (CL-961), and the only re-measurement anyone could run would report the pre-wiring unit as current and a kill share inflated by a one-form continue count.

**What the build does that the check does not require:** the check (L01's cell) asks for one re-run. The build makes every future re-run honest: each cell carries the wired window through the loop's own one-copy functions, each pool row is attributed by its own `count_basis` clause, so a later wiring change reached at a later release is attributed correctly with no edit; continues are counted in both forms, with the old one-form figure kept so 2026-10-05 stays reproducible; and a run writes a dated artifact rather than overwriting the last (S6).

## 4. Classification

Evidence and a read-only measurement script. Not money, a venue order, the universe or compliance; no §51 or §46.3 amendment; no external send; no new number in a decision path (the script decides nothing; MIN_TRADES = 30 is the loop's, carried). Within the delegation interval.

## 5. Pre-mortem: assume it failed in a month; why?

- The loop's count clause changes wording and `BASIS_RE` stops matching: rows fall to `unstated` and read as the old unit. Mitigation: the per-basis date span is printed, so a basis whose `last_date` stops advancing is visible; the plant pins the current clause.
- `wired_window` drifts from the loop when the loop changes its lines: it calls the same `pilot_test` functions the loop calls (`rule_positions`, `dev_trade_unit`, `trade_unit`, `window_bars_for`), so only the glue can drift. The loop drops unlabelled bars before sizing; this script does not (stated in HONEST LIMITS, unchanged).
- A reader takes the post-wiring kill share as the unit fix's EFFECT. It is not a controlled comparison: the post-wiring pool is a different set of strategies, nightly re-pilots of the same strategy are not independent, and the funnel upstream changed too (the F198 ex-ante refusal of cells with no completed development trip). Stated in §10 and the addendum.

## 6. Research, graded

| Grade | Source | Finding | Use |
|---|---|---|---|
| A | Hernán & Robins, *Causal Inference: What If* (2020), ch. 22 (per-protocol vs intention-to-treat); field standard, peer-reviewed | Effect under the treatment actually RECEIVED needs the received treatment recorded per unit; assignment time is a proxy that is biased when adherence is incomplete | Attribute each resolution by its recorded `count_basis`, not by the commit date (the "assignment") |
| A | Montori & Guyatt, "Intention-to-treat principle", CMAJ 165(10) 2001 | **Argues the other way:** analyse by assignment, because as-treated splits invite selection bias when units choose their treatment | Reconciled in §7: here no unit chooses; the basis is set by which release ran, so the as-received split carries no selection by outcome |
| B | Kohavi, Tang & Xu, *Trustworthy Online Controlled Experiments* (CUP 2020), ch. 3 and 21 (sample ratio mismatch, exposure logging); practitioner-measured at Microsoft, Google and LinkedIn, whose interest is the experimentation platforms and consulting the authors' practice sells | Mismatched numerator and denominator populations are the commonest silent metric error; log exposure at the unit | The one-form continue count is exactly a numerator/denominator population mismatch |
| ruling | R3 (Hussain, 2026-08-11) | A mechanism built and never re-scored is an assertion | The stage gate this row owes |

Read at chapter or abstract level; no figure here rests on them.

## 7. Reconciliation

Code (what runs): the loop counts from positions since F198, and the live pool shows it from 2026-12-08. Vault (what was ruled): L01 asks for a re-measure "after" the wiring, which read naturally as after the commit. Research: attribute by what was received. They disagree on the date only because the vault's "after" predates the release model (CL-244) — a stale document, not an overturned rule. The reconciled reading: "after the wiring" = the rows the wired code produced, which the row itself records.

## 8. Break test (the seven items)

- Reused holdout: none; the script reads the development span only for the wired window, as the loop does.
- Hindsight labels: none read.
- Small N per cell: the post-wiring pool is two weeks; distinct strategies are reported beside counts.
- Uncounted trials: the script registers nothing in the pool.
- Cost differences: the wired window uses no cost; the toll gate is not replayed (stated).
- A settled ruling it re-opens: none; MIN_TRADES, the window rule and the count are unchanged.
- An existing module it duplicates: none; it imports the loop's one copies. `capability_inventory --check rescore` names `scripts/rescore_fault_log.py` (the health benchmark's re-score, a different object) and `--check re-score` nothing that measures the pilot.

**Agreement:** all three legs agree that "after the wiring" must be read off what each resolution was counted in, and that a share needs both forms in its numerator and its denominator. They DISAGREE on the date: the vault's "after" read as after the 2026-11-19 commit; the code (a release model) and the store put the change at 2026-12-08. The store governs; the vault cell gets a dated note.

## 8a. Measured on our stores (own measurement, derived from data)

`py -3.14 scripts/measure_pilot_trade_unit.py --cache <live>/data/cache --pool <live>/data/trials/kc4_pool.jsonl`, 2026-12-21, on this build; output `research/data/R-CL1400/measure_run_2026-12-21.txt`, artifact `artifacts/measure_pilot_trade_unit_2026-12-21.json` (the 2026-10-22 artifact is kept as it was).

**The pool, by each row's own count basis** (kill = `kill:` or `pilot kill:` on the minimum; continue = `continue:` or `pilot continue:`):

| count basis | dates | kills | continues | kill share | median N/M of kills | distinct strategies |
|---|---|---|---|---|---|---|
| unstated (pre-clause, old unit) | 2022-01-16..2026-10-05 | 23,360 | 11,616 | 66.8% | 0.567 | 17,489 |
| return runs (old unit, clause stated) | 2026-10-02..2026-12-08 | 19,770 | 9,496 | 67.6% | 0.567 | 14,633 |
| **positions (wired)** | **2026-12-08..2026-12-21** | **388** | **670** | **36.7%** | **0.933** | **529** |

Whole pool: 43,518 kills against 21,782 continues of both forms, 66.6%. With continues of one form (the old count), 43,518 against 10,891 = 80.0%: the old figure's arithmetic, reproduced. **L01's "80% of 29,168" is 66.8% like-for-like** on the same rows (23,360 / (23,360 + 11,616)).

**The cells** (6 instruments x every spawnable family, the loop's arithmetic, 147 cells, 33 skipped for no positions): pre-wiring arithmetic kills 133 of 147 (2026-10-05: 103 of 117); the wired arithmetic stops 30 before a pilot (window longer than the development span, ex ante), pilots 117 and kills 37 on the minimum. CL-37's figure on the 24 named-family cells under the OLD window: completed trips 13..22, none at 30 (2026-10-05: 11..23). CL-38's counted/true ratio 0.737..2.13 (2026-10-05: 0.733..2.148).

**Simulation leg (planted run):** tests/test_cl1400_pilot_remeasure.py

No figure, threshold or policy moves (the script is read-only and decides nothing), so no `scripts/mc_` gate is owed; the planted run is `tests/test_cl1400_pilot_remeasure.py`: 6 plants RED on 60e0194f (`research/data/R-CL1400/plants_on_head_60e0194f.txt`), 2 twins GREEN there; 8 of 8 on the build. L01's existing gate `scripts/mc_pilot_trade_unit.py` covers the unit itself and is untouched.

## 9. Re-score (R3, the stage gate)

**Run.** `py -3.14 scripts/m14_gate_score.py` (no `--run-date`, writes nothing), on 60e0194f plus this build, 2026-12-21; output `research/data/R-CL1400/m14_rescore_2026-12-21.txt`. GATE PASSED = False; nominal N 147; central rate 0.9864; lower 95% bound 0.9595 (floor 0.75); effective N 66.82 (floor 80); per-scenario floor E2-3, E2-4; class 1 = 0. **Identical** to the live tree's recorded `data/gate/m14_gate_run_2026-12-18.json` on every headline field. The failures are not this hand's rows (E2-3/E2-4 and effective N are open elsewhere).

**Which scenarios bear on each path** (searched 2026-12-21: `adaptive_apex/scenarios/*.py` for `pilot_test`, `run_pilot`, `window_bars_for`, `trade_unit`, `bar_completeness`, `trusted_series`, `trusted_prefix`, `load_trusted_bars`, `session_calendar`, `kc4_pool`; vault `02-scenarios/` for pilot, bar completeness, trusted prefix, unclosed bar, round trip):

- **L01, the pilot:** no scenario module imports or reads any of the pilot's functions or the pool; no vault scenario names it. Nothing to re-score beyond the gate run above, recorded either way.
- **L04, bar completeness:** no scenario imports `bar_completeness` or the trusted series. But `bar_completeness` reads `runtime/session_calendar.py`, and L04's venue work extended that calendar (CL-62's KRX calendar, acc626a2, 2026-11-19; CL-1115's LSE closing-auction bound, 338b3066, 2026-12-11). The **J1** family reads the same calendar (`apex_harness_m11.py`, J1-4's builder: `build_default_session_calendar().for_venue("ibkr")`). J1-2, J1-3 and J1-4 read 1.0 on every recorded run: 2026-08-08, 11-24, 12-01, 12-08, 12-18, and this one. J1-1 ("The market is closed") is declined; `decline_staleness.py`'s 2026-10-05 re-read of `bar_completeness` records why it does not move (*"the session calendar already exists and already reports CLOSED; this module CONSUMES it"*), and the venue registrations since add calendars for KRX and refine LSE, which J1-1's decline does not turn on.

**Verdict, recorded whichever way it goes:** neither item's mechanism moves a scenario verdict. That is consistent with both being data-path mechanisms the Stage-1 suite does not exercise (R3: a build that does not move the verdict is a finding; here the finding is that the suite has no scenario on the pilot's unit or a bar's closure, stated so a later reader does not read the unchanged gate as coverage).

## 9a. L04's other clause, measured (and a carrier)

L04's Verified-by cell also asks that *"`scripts/measure_barclose.py` reads 0 cache sidecars UNDECLARED where it read 3,087 of 3,087"*. Run on the live cache 2026-12-21 (the script's functions with CACHE pointed at the live `data/cache/`, written to `research/data/R-CL1400/measure_barclose_live_2026-12-21.json`, the tracked artifact left as it is): 3,681 of 3,695 sidecars carry the whole `_REQUIRED` schema; **14 do not**. All 14 were last written 2026-08-30..2026-09-25 and nothing fetches them again: four delisted US names (ATVI, FRC, SIVB, TWTR), the LSE names HSBA, ISUS and SGLN under the old underscore file naming (daily and 1h), and BABA, DBA, JO, TCEHY, VALE daily. L04's premise (c), that addendum 132 makes this *"a matter of time rather than a migration"*, holds only for series something refetches. So L04 cannot close; CL-1477 (cluster F353-LEGACY-SIDECARS-NEVER-REFETCHED, owner amos-assistant) is logged through the door as its carrier, and `CARRIES` names it. L01's clauses are all met (§8a, §9; the data-gate clause by CL-937, addendum 1413), so L01 closes DONE.

## 9b. Proof

- `tests/test_cl1400_pilot_remeasure.py`: 8 collected; on 60e0194f 6 failed (the plants) and 2 passed (the twins); on the build 8 passed. With `tests/test_pilot_trade_unit.py` and `tests/test_pilot_test.py`: 33 passed.
- `tests/test_one_register.py` with the fold: 20 passed.
- Focused (`tools/suite_time.py focused --scanners --run --paths` the two changed paths; 47 files, the store-write census included): 743 collected, 742 passed, 1 failed: `tests/test_f48_cited_evidence_unstaged.py::test_cl173_the_stager_names_the_deletion_and_every_uncited_one`, on a temp repo's `git commit` (*"unable to write file .git/objects/76/... Permission denied"*). That file names neither changed file and passes alone, 24 of 24: environment, under parallel load. Live lane: 4 collected, 4 passed. Output `research/data/R-CL1400/focused_build.txt`.

## 10. Limits

- The post-wiring pool is two weeks, 1,058 resolutions over 529 strategies; nightly re-pilots of one strategy are not independent. The drop from ~67% to 36.7% is the wired unit's record, not a controlled estimate of its effect: the strategies piloted, the upstream funnel (F198's ex-ante refusal; 30 of 147 cells now stop before a pilot) and the period all changed.
- The cell table keeps every bar; the loop drops unlabelled bars before sizing (HONEST LIMITS, unchanged).
- The pool rows come in near-equal pairs (`pilot kill:`/`kill:`); shares are unaffected, counts are doubled. Not investigated here.
- The Stage-1 suite has no scenario on either path (§9). Building one is not this row's.
