# R-PAPER-PARAMS-PROVENANCE — why forward paper re-derives a strategy's params and inputs instead of reading what the judge ran (R-CL486-1 and R-CL486-2)

*2026-11-11, assistant session (fork), read-only on the estate. This note was asked for by Hussain: "can you do extensive research with a two way ratchet to give benefit of the doubt to the previous build as its a really silly way to promote a strategy to paper". It was extended with the INPUTS question (R-CL486-2), so that both are decided together.*

## 1. The question

`adaptive_apex/testing/averaged_position.py` `forward_params` (line 144) decides which params a strategy admitted to T0 and T1 runs with. It reads the registry row's `judged_object` only when the row is a station (line 153, `is_station_object`). For any other row it re-derives the params from (family, instrument, interval):
- before F125, from `rs.GRIDS[family][1]`;
- since F125 (0e571f0d, addendum 1146), through `family_scope.cell_params`.

The question is whether a good reason exists for not storing the judged params and reading them back. The same question applies to the inputs (R-CL486-2): the forward rebuilds VIX, BTC closes, own volume and the low-volatility ranking live on every run.

## 2. What the record says (R4 order: our own records first)

| # | Fact | Where |
|---|---|---|
| F1 | The judge's candidate is the family CONVENTION's point. Version 1 is `GRIDS`, read and not copied. A later version exists only by Hussain's ruling. | `scripts/loop_background.py:3800` (`_fc_record.convention(family, rs.GRIDS, ...)`); R-CL50-1, addendum 1075; `config/family_conventions.yaml` reads `versions: {}` today |
| F2 | The spec hash freezes the spawn identity, including the basis text with the convention cutoff. | `adaptive_apex/testing/intake.py:122-147` |
| F3 | T0 freezes the runtime params on first sight, and a later difference is a `ParityDefect`. Its stated reason: "a later edit to a convention table cannot silently re-parameterise a running strategy". | `adaptive_apex/testing/t0_parity.py:10-14`, `freeze_params` 349-371 |
| F4 | Since F12 (4c2c6d8d, 2026-10-20) every judged row writes `judged_object`: a station's record, or `{"kind": "candidate", "params": dict(candidate)}`. | `scripts/loop_background.py:2783-2785` |
| F5 | The loop judges STATIONS: `JUDGED_OBJECT = "station"`. | `scripts/loop_background.py:2066`, call 4180 |
| F6 | A station record stores its members as param keys (for example `look=252,pct=0.9,series=trin`). The forward re-derives every member from the grid and REFUSES a record it cannot reproduce (`StationUnreproducible`). | `averaged_position.station_spec` 80-131; addendum 848 |
| F7 | Intake carries `judged_object` only for a station. A point row drops it: "a point row is written without the key, byte-identical to before". | `adaptive_apex/testing/intake.py:347, 363-364`; addendum 848 line 9 |
| F8 | F04 (addendum 694, 2026-10-13) gave scoped families per-cell params: `volume_spike`'s ticker, `low_vol_rank`, `lead_lag`'s leader, `vrp_timing`. `apply_grid` merges them into `rs.GRIDS` for the judge only. | `adaptive_apex/research/family_scope.py:481-516`; research/R-CL486-forward-aux-replay.md §1.3 |
| F9 | A T0 `ParityDefect` is printed by the T0 runner. Nothing in the T1 runner or the tester loop reads it, so T1 keeps stepping. | `scripts/t0_parity_run.py:72,124-125`; grep of `scripts/t1_paper_run.py` and `scripts/loop_tester.py` (no match) |

## 3. Measured on the live stores (read-only, 2026-11-11)

**Params.**
- `data/tester/registry.jsonl` holds 49 strategies:
  - 35 buy-and-hold;
  - 14 point strategies, from these families: breakout, ma_cross, stretch_reversion, stoch_rsi, divergence, macd, rsi_reversion and ma_crossover.
- **None of the 49 is in a scoped (F04) family.**
- All 49 were admitted 2026-08-30 to 09-25, before F12.
- For all 14 point strategies, today's `forward_params` equals the T0 frozen copy (`data/tester/t0_frozen.jsonl`): 14 of 14.
- Their pass rows predate F4's `judged_object`, so the record holds no judged params for them. Their judged point is convention v1 (F1), the same `GRIDS[family][1]` the forward runs, so the mismatch is 0.
- `data/loop_state/bg_passes.jsonl` has 57 rows. None carries `judged_object`, and the newest is dated 2026-10-29.
- `bg_failures.jsonl` has 242 rows with a judged object, all of them stations, the first dated 2026-10-28.

**Before and after F125, on admitted strategies:** 0 mismatches either way. **No strategy in paper has ever run on params it was not judged on.** F125's measured differences (7 to 1,392 bars on 8 cells, research/R-CL486-forward-aux-replay.md §7) are judged cells that were never admitted. The fault was real and LATENT.

**Inputs.**
- No aux-fed family (vrp_timing, volume_spike, lead_lag, low_vol_rank) is in paper, so the peer-set rewrite has changed **0** consumed dates.
- For comparison, T0 already records price data revisions on 3 fx strategies: S-BG-7685 45 rows, S-BG-7669 26, S-BG-7903 5 (`data/tester/t0_parity.jsonl`). Restatement is real on prices. On inputs it is unmeasured, because there is no consumer.

## 4. The ratchet

**Round 1, the case for the build.** For the strategies the design was built for, it is coherent, not silly.
- A point strategy's params WERE fully determined by (family, convention version) (F1).
- The convention is frozen in the spawn identity (F2).
- T0 freezes the params and names any later drift (F3).
- Storing a second copy beside `GRIDS` would have made a second owner of the same values (R-002).
- When the judged object grew richer (stations), the build DID store it and checks it on re-derivation (F4, F6). That is option (c) already.
- Keeping point rows byte-identical (F7) was a deliberate minimal-change choice.

**Round 2, the attack.**
- (a) F04 broke the premise that the family determines the params. Scoped cells carry per-cell params that `GRIDS[family][1]` does not hold (F8), and nobody updated `forward_params`. That is an oversight, and F125 is its fix.
- (b) T0's freeze guards drift AFTER admission, not correctness AT admission. It freezes whatever the forward derives on first sight, so a wrong derivation becomes the frozen truth.
- (c) The judged params exist on the judged row since F12 (F4), and intake throws them away for a point row (F7).
- (d) `forward_params` reads `GRIDS[family][1]`, not the convention VERSION. A ruled v2 would run new spawns on v1.
- (e) A detected drift does not stop T1 (F9).

**Round 3, the reply.**
- On (a): conceded. But no scoped strategy ever reached paper (§3), so it is latent, and fixed by F125.
- On (b): conceded for candidates only. Stations, which are every judgement since 2026-10-28, are checked against their stored record at admission (F6).
- On (c): moot while `JUDGED_OBJECT = "station"`. It is live again on a one-word revert.
- On (d): latent, because `versions: {}`.
- On (e): conceded, not answered.

**Neither side moves further.** The design was sound for the August point strategies, and the station path stores and checks already. Three gaps remain, and all are latent today:
1. a point row's judged params are dropped at intake and never compared;
2. the forward reads `GRIDS` and not the convention version;
3. a T0 drift defect does not stop T1.

The "silly" reading is right only about F04's unhandled per-cell params, which F125 fixed.

## 5. Options, break-tested by plant (reasoned against the code paths above; no simulation needed, because every case is a key comparison)

| Plant | (a) re-derive (F125) | (b) store at admission, re-derive as named fallback | (c) b plus a compare that refuses or flags |
|---|---|---|---|
| A scope edit after admission | T0 names it, but T1 trades the new params (F9) | Runs the stored params; the edit is invisible | Flags, and T1 holds the row |
| An old row with no stored params | Re-derives | Fallback, named | Fallback, named; the compare reads UNRECORDED |
| A station | Stored members are checked (F6) | Same | Same |
| Buy-and-hold | `{}` | `{}` | `{}` |
| A hand-admitted strategy | Re-derives | No judged row, so fallback | Fallback, UNRECORDED |
| A wrong derivation at admission | Frozen as truth | Avoided | Refused at intake |

(a) fails 2 of 6. (b) fixes the admission and drift cases but hides a scope edit. (c) holds all 6.

**Inputs (R-CL486-2):**
- (i) A live rebuild with the rewrite named is right for TODAY's decision: today's peer set is the point-in-time set for today. The paper P&L already recorded is never recomputed. Only T0's re-check of past signals sees the rewrite, and T0 cannot tell it apart from a vendor restatement.
- (ii) Freezing inputs at admission is refused. VIX, BTC and volume would stop updating, and a frozen peer set is survivorship in the other direction.
- (iii) Recording the input values first consumed, as F16's consumed-bars record does for prices (`adaptive_apex/testing/holder_restatement.py`, `STORE_CONSUMED`, line 63), and extending live, holds. It lets T0 say "the peer set changed" rather than "data revision". It is shadow-only and decides nothing, as R-CL480-1 does for prices. Its value is zero until an aux-fed strategy is admitted.

## 6. Recommendation and size

- **Params:** (c), scoped to the real gaps.
  1. Intake carries a candidate's `judged_object.params` and halts when `forward_params` disagrees at admission.
  2. `forward_params` reads the convention version, not `GRIDS` directly.
  3. A frozen-params defect holds the row in T1.

  About 0.5 session-day. Comparable: F102 (addendum 848), about one session-day for the whole station path including the engine.
- **Inputs:** (i) as built, plus (iii) as a shadow consumed-inputs record beside F16's. About 0.5 session-day, reusing the shape of `holder_restatement`. F16 itself (addendum 1025) was about one session-day for prices from scratch.
- **Correction to the assistant's earlier framing:** a later scope edit would not change a paper strategy SILENTLY. T0 freezes and names the drift (F3). The real gap is that T1 does not stop on it (F9).

## 7. Limits

- Every check in §5 is reasoned against the code and was not executed. A build owes plants for each row.
- The convention-version gap (d) and the candidate drop (c) are latent; neither has a live instance.
- Input rewrites are unmeasured because no aux-fed strategy is in paper; the 0 is "no consumer", not "no rewrite".
- I did not check whether T2 reads T0 defects.
