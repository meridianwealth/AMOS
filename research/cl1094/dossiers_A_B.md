# CL-1094 per-gate dossiers, groups A and B (session A4, 2026-12-21)

Compiled by two read-only research agents of session A4 over wt-A4 at 17232239 and today's
outputs in `research/cl1094/red_runs/`. Spot-checked by A4: ledger line 117044 (addendum 1542
item 15, R-CL1006-1 ratified) and 112301 (R-CL99-3 RULED), commit 6e3edae2 (CL-910 fresh results).
Facts as reported; each is re-read at build time before an entry cites it.

| Gate | Kind | Row state | Recorded run (commit) | Recorded RED | Today RED | Verdict |
|---|---|---|---|---|---|---|
| cl1006_calibration_bytes | step-4 result | CL-1006 FIXED 1484, R-CL1006-1 RATIFIED 1542 item 15 (register text still says PROVISIONAL: stale) | artifacts/cl1006_calibration_bytes_2026-11-30/result.json (1de1c64b) | I2_CS_fail_on_every_rule_move, I6_revision_moves_figure_by_observed_order | same (sha1 de51494bfb9a identical) | ELIGIBLE |
| cl780_regime_stall | crash (LedgerMisuse component_no 0, since its first commit bcb352d6) | CL-780 BUILT PROVISIONAL 1584; R-CL780-1 ruled in 1609 item 2 | none: R-CL780 note s.12-13.2 "superseded and never cited for a result"; scored gate is mc_cl780_regime_stall_r2 (record 74aa4ba4) | - | crash | NOT: superseded file; route retirement (CL-1218) or repair |
| cl910_fresh_step4 | step-4 result | CL-910 FIXED 1441; R-CL99-1..5 RULED under 1422 | artifacts/cl910_fresh/gate_fixed_seeds.json (6e3edae2) | J3_c6_label_carries_information (seed 1910) | same | ELIGIBLE |
| cl910_registration_options | step-4 result | CL-910 FIXED 1441 | artifacts/cl910_options/gate_fixed_seeds.json (89a25e86) | I1_5b_kN_closes_the_book, I7_bonferroni_z_rejects_true_edges | same | ELIGIBLE |
| cl946_slot_trial | refuses on a state ("trial rows exist") | CL-946 FIXED PROVISIONAL 1637; R-CL946-2, -5 unruled | none for default mode | - | refusal | NOT: row provisional; route retire or repair under CL-946's rulings |
| cl946_verdict_first | step-4 result over LIVE record | CL-946 PROVISIONAL; R-CL946-1 withdrawn | none committed (note R-CL946 s.7, df4cdaad: H1, H4, H5 FAIL) | H1, H4, H5 | same | NOT: row provisional, no committed record |
| cl955_turnover_basis | step-4 result | CL-955 FIXED 1617 (R-CL955-1 ruled 1609) | artifacts/mc_cl955_turnover_basis.json (01849034) | C1, C2 | same | ELIGIBLE (reads hard-coded live cache; OS fresh seed) |
| cl964_1_tif_fresh_window | refusal: `raise SystemExit("REFUSED: --sha256 ...")` rc 1, not seen by signal_of/_arg_refusals | CL-964 DONE PROVISIONAL 1497 | run1 record (68806b28) reads rc 0, no RED | none | refusal | NOT: the RED is a harness misread of an argument refusal (CL-956 shape, SystemExit form) |
| cl973_1_extent | step-4 result | CL-973 FIXED, R-CL973-1 RULED 1585 | research/cl973_1/gate_run_2902255142.json (6daad618) | J2 | same (writes a new record into its tree each run) | ELIGIBLE |
| cl993_reach_two_tiers | step-4 decision over the SHIPPED module | CL-993 FIXED 1487 | research/R-CL993-2-gate-run-20261201.json (d2addf1f) GREEN | none | C6 0 -> FAIL (likely eb6ea4bf's SKIPPED-without-previous-report) | NOT: recorded run GREEN; stale instrument after the build it decided |

Format notes for readers (from the dossiers):
- cl1006: `  OK|FAIL <name>` x6, then `CL1006 GATE (GREEN|RED): N of 6 invariants hold; seeds [...]; sha1 X`.
- cl910 x2: one JSON line per seed `{"seed": N, "plant": null, "invariants": {...}, ...}`, last line `PASS|FAIL`; null counts as a fail.
- cl955: `VERDICT <GREEN|RED|VOID> {criteria} plants [b, b, b]`.
- cl973_1: a JSON record (J1..J3 `holds`, `plants.*.fails_as_required`, `verdict`), last line `<PASS|RED>: record <path>`; two early refusals print `RED: ...` with no JSON.

## Group C (third read-only agent, same day)

| Gate | Kind | Row state | Recorded run | Recorded RED | Today | Verdict |
|---|---|---|---|---|---|---|
| cl994_nested_count | pre-build step-4 gate; R2 arm wraps the shipped reader | CL-994 FIXED; R-CL994-1 RATIFIED 1542 item 7 (register text stale PROVISIONAL) | research/cl994/gate_run_fixed.json + fresh (a1e4ed9c) PASS | none | RED I2/I3 on R2 "by construction" after 9c64a5a5 (addendum 1529 says so, LEFTOVER "gate wraps the shipped reader") | NOT: record PASS; check defect after the build it decided |
| rcl978_1_walk_forward_basis | plant-unsound round 1 | CL-978 FIXED 1477, R-CL978-1 PROVISIONAL (held, add. 1557) | research/R-CL978-1-gate/run_counted.json (523f2976) GATE UNSOUND | no verdict | identical | NOT: superseded by mc_rcl978_1_round2 (record 29be24a8) |
| rf193_readings | superseded v1 with a known T3 count defect | CL-748, CL-781 FIXED 1342; R-F193-1/2 RULED 1609 | none of v1 committed; v2 records artifacts/mc_rf193_readings_v2/ GREEN | (smoke: T3) | T3 | NOT: superseded by v2 ("read by no verdict", note s.5) |
| s13_neff | step-4 result | no CL row (F53 S1-3 item); no ruling on its s.6 ask | research/R-F53-S1-gate/mc_s13_neff_run1_ac44f1fa.log (a040c38e) | H2 | identical | NOT: no row (R-CL958-1 reason holds) |
| r_cl1021_1_s1_break | blob-pinned replay of mc_f12_station | CL-1021 FIXED, R-CL1021-1 RULED 1609 item 10 | artifacts/mc_r_cl1021_1_s1_break_2026-12-03/ (7ca39deb) GREEN | none | REFUSED K4 since 65678327 | NOT: blob-pinned, answered GREEN |
| cl894_world_inputs | step-4 + text-pinned replay of mc_loop_stage_noop | CL-894 FIXED 1391; R-CL894-1 PROVISIONAL | research/cl894_1/ (e058dd8a) PASS | none | FAIL (J unknown; calls 228 -> 192 after 5a72378c, 9c06f151); ~2 h | NOT: a new red; needs a sealed run naming the J |
