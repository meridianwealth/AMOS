# CL-199 — the forward stop-out's repair: PRE-REGISTERED criterion

Written 2026-10-09 by session -a1 BEFORE `scripts/mc_cl199_forward_stopout.py` existed or ran. Its sha1 is
recorded in `criterion.sha1` beside it and asserted by the script before any world is built.

## The defect under repair

`forward_judge` asks R-CL-16 of each leg on the leg's OWN forward path; once that path's mean is not positive the
calculator refuses, and the judge reads a refusal as never a breach (CL-199). The peer break-test of CL-172 option
(c) (`scripts/mc_cl172_frozen_stop.py`, session verify-concern-closure-session) measures the frozen LOSS limit on
the book. This test covers only what that one does not: R-CL-16's TIME leg, the refusal routed to the estate's
size-controlled edge check, Bailey & López de Prado's implied-time-under-water boundary, and one new candidate.
Per leg only; no book.

## Arms (each a retirement day per leg; never = inf)

All arms check every `CHECK_EVERY` = 10 bars and only once the leg meets the ruled floors (30 informative,
100 steps), as `forward_judge` would.

* REFUSE_EDGE — R4 clause (c) repair: at a check where the forward mean is not positive (the calculator's
  refusal), retire iff `forward_edge_check`'s rule (as built: blocks of 3x median hold, anytime-valid
  uniform half-width, Lo inflation, RHO_CAP) reads ABSENT on the forward net returns by then.
* FROZEN_LOSS — the leg's drawdown exceeds its DEVELOPMENT R-CL-16 binding limit (peer's C_FJ arithmetic).
* FROZEN_TIME — the leg's time under water exceeds its development `time_under_water_limit_bars` (4 t*).
* FROZEN_PAIR — FROZEN_LOSS or FROZEN_TIME (R-CL-16's two ruled legs, frozen at creation).
* ITUW — the leg's log drawdown at time-under-water u exceeds -Q(u), the development AR(1) quantile line
  (Bailey & López de Prado Prop. 3 / Section 7: "enforce limits at all times"); closed form only.
* AV_CLAIM — candidate: the anytime-valid test of the ALLOCATION CLAIM — the edge check's rule with the
  development net mean per bar in place of zero (retire iff forward mean + hw < dev mean).

## Worlds

The peer's `build_world` (W_ORIG_F, W_6M, W_GRAD, W_WEAK, W_REGIME, W_FAT), imported unchanged, on seeds
61009201 and 61009202 (chosen a priori; used by neither CL-172 run), 400 paths x 5 years each. Development
statistics from the first half (2004-10-08..2015-09-01), worlds from the second.

## Conditions (pooled over both seeds; thresholds chosen a priori, R1 basis stated)

* S (size) — REAL legs retired by 5 years <= 0.05 in each of W_ORIG_F, W_6M, W_GRAD, W_FAT. Basis: R-CL-16's
  ruled 95% confidence is the appetite for false positives the ruling itself states (Bailey & López de Prado:
  "reflect the firm's appetite for false positives"). W_REGIME and W_WEAK are reported, not gated (their REAL
  legs spend years below zero by construction).
* P (power) — BROKEN legs caught (acted at or after death, before 5 years) >= 0.40 in W_ORIG_F. Basis: the
  peer's H1 floor, adopted unchanged so the two tests read one bar.
* An arm REPAIRS CL-199 iff S and P both hold. An arm meeting S only is SIZE-SAFE.

## The decision rule, written now

1. If one or more arms REPAIR, the recommended default is the repairing arm with the highest W_ORIG_F catch.
2. If none repairs, the default is the SIZE-SAFE arm with the highest catch, and the shortfall is recorded as
   the finding: within this family of rules, K01 cannot be closed without a false-retirement rate above the
   ruled 5%. Accepting that rate is a ruling (CL-172), not engineering.
3. The default is not wired until the peer's frozen-stop verdict is read (agreed with that session).

## Predictions recorded before the run

* Q1: REFUSE_EDGE is SIZE-SAFE everywhere and fails P (it is the edge check, whose B-arm catch was ~0.04).
* Q2: FROZEN_LOSS fails S in W_ORIG_F (peer's first part read REAL false 0.109 for C).
* Q3: FROZEN_PAIR and ITUW catch more than FROZEN_LOSS and fail S by more.
* Q4: AV_CLAIM fails S (development means are selection-inflated; McLean & Pontiff).

## Plants (each must read RED)

* H — REFUSE_EDGE with the refusal read as a hold (the as-built judge): P must fail.
* N — AV_CLAIM with a fixed-n half-width (no anytime correction): its REAL false rate must exceed AV_CLAIM's.
* L — limits fitted on the worlds' source half must differ from the development limits (leak visible).
* D — one small part run twice is byte-identical (an invariant, not a plant).
