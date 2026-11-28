# R-CL96 — the boundary owner's two stage contracts, passed by their callers (F62, session A7, 2026-11-19)

Cluster F62-BOUNDARY-OWNER-CALLERS, row CL-96 (register row L03 `CR-BOUNDARY-OWNER`). The graded
sources for the owner itself are in `research/R-CL95-96-boundary-owner.md` and
`research/R-I45-47-stage-contracts.md`. This note covers what CL-96 still owes: the callers.

## Route (R4)

The claim: the screen's span and the pilot's reservation are built and not passed. FILE and QUOTE:

- `scripts/loop_background.py`, `run_cell_pipeline`: the three `srec = ScreenRecord(` calls carry no
  `development_bars=`, and the one `pilot = run_pilot(` call carries no `reservation=`.
- `adaptive_apex/research/edge_screen.py:213-214`: `if record.development_bars is not None else " (span not stated)"`.
- The pool (step 5, the store that records what happened), `data/trials/kc4_pool.jsonl`, trial S-BG-29606,
  2026-11-19: *"holdout boundary UNVERIFIED: no reservation on record for this instrument"*. A reservation
  for VRT.US 1d WAS on record (`holdout_reservations.jsonl`, reserved 2026-11-18, boundary 1362 of 1817).
  The pilot's reason is false: the record exists and nobody handed it over.

Step 2, the owner's own docstring (`run_pilot`): *"ABSENT → the verdict says UNVERIFIED, never refused — a
loop not yet wired to reserve is not halted by the check that asks it to."* So UNVERIFIED was the declared
interim. Clause (c) applies: the declared gap explains why there is no check. It does not explain a reason
string that denies a record which exists. Step 6, the ledger: R-L02-1 (ledger 1f14895b, under addendum 1222)
RULED the reservation *"written at spawn ... RECORDING only"*, and CL-721's ruling "a" is *record first,
then decide*. That ruling bounds what the pilot half may do.

## Differential

1. **The callers do not pass two built contracts** (the row's reading). Evidence: the code above. Zero
   production callers for `development_bars` and `reservation=`.
2. **The reservations do not exist, so passing them would change nothing.** Measured and ruled out for the
   code now running. Since 2026-11-18, 910 of 1,179 resolved pilots have no reservation for their
   (instrument, interval). The cause is located: release r20261111-b88fad4 was current until
   2026-11-19 10:01 (`data/governance/release_acts.jsonl`, the ADD-1325 adoption), and it does not contain
   be63db59 (CL-721's write; `git merge-base --is-ancestor` says it lacks). The run on the adopted release,
   bg-20261119T103233Z-13164, reserved **29 of 29** piloted cells (`bg_progress.jsonl` against the store).
   So this is not a defect. The 910 are pilots run by pre-CL-721 code.
3. **The screen already reads only the span, so `development_bars` is cosmetic.** Partly true. The screen
   computes on `dated[:dev_n]` (`fold_refit.screen`). But the record's basis says "(span not stated)", and
   the I45 bound (window ≥ span → refused) is never applied. Neither is cosmetic: the basis is what a
   later reader audits.

## Gap (R3)

What is missing: the creation loop hands neither stage the boundary owner's record. The screen's
registered basis cannot say which span it read, and no window/span bound applies. The pilot's verdict
says "no reservation on record" when one exists, and nothing compares the pilot's boundary with the
reserved one.

What the system does today: every screen basis reads "(span not stated)", and every pilot reads
UNVERIFIED, whatever the store holds.

What the mechanism does that the check does not require:
- the pilot's reason states the TRUE reservation state: VERIFIED, MISMATCH with both boundaries named,
  or UNVERIFIED only when the store really has none;
- a MISMATCH is RECORDED, not refused (`reservation_mode="record"` in `run_pilot`). This is R-L02-1's
  record-only use, so the evidence for the deciding ruling accumulates on every pilot from now on;
- a screen whose window cannot fit its development span is refused at the screen and marked on the cell,
  instead of being computed on a slice the window does not fit.

## Classification

Inside the delegation interval. No new number: `dev_n` is §46.9's existing boundary from `boundary_for_dated`,
and the I45 bound admits any window shorter than the span (its own docstring). It is not a venue order,
money, universe or compliance. **Making a MISMATCH refuse the pilot is a deciding use** of a record that
R-L02-1 ruled record-only. It is therefore NOT built. It is surfaced as R-CL96-1, with the measurement below.

## Pre-mortem

- *The screen bound starts refusing cells that ran before.* Measured: the smallest development span of any
  spawned cell on the pool is 702 bars (CEG.US 1d). The largest screen window is 504 (`log_corridor`).
  The bound binds only below that, on cells that the data gate mostly stops first. A refusal is marked
  with its reason, so it shows up in the record rather than being silent.
- *A first-visit VERIFIED is a tautology.* The reservation is written moments before the pilot, from the
  same `dated`. It verifies ORDER (the record predates the pilot) and nothing more, which is what
  `check` says of itself ("order and boundary verified, not purity"). On a revisit it is a real check
  against the first visit's boundary.
- *A1's F198 (CL-37/38, `in_sample_positions`) edits the same `run_pilot` call.* Both are keyword
  additions to one call. The claim serialises them, and whoever lands second rebases the call by hand.

## Research (graded)

| Grade | Source | Finding |
|---|---|---|
| A | Arnott, Harvey & Markowitz 2019, "A Backtesting Protocol in the Era of Machine Learning", JFDS, category 3 | the test sample is fixed ex ante; the reservation is that fix, recorded |
| A | Sullivan, Timmermann & White 1999, J. Finance | a lookback of L yields N − L evaluable bars on a span of N, so L ≥ N cannot be computed inside the span (I45's bound) |
| A | Dwork et al. 2015, "The reusable holdout", Science 349 | each adaptive look at a holdout spends it; a boundary that rolls forward re-exposes bars an earlier look already used |
| A, AND IT ARGUES THE OTHER WAY | Szollosi et al. 2020, "Is preregistration worthwhile?", Trends in Cognitive Sciences | a pre-registration proves order, not purity. A VERIFIED reservation does not prove nothing peeked, which is why this build records and does not gate |
| B | the estate's ruling R-L02-1 (ledger 1f14895b; self-published, the estate sells nothing) | the reservation is record-only until a deciding ruling |
| E | whether the boundary is FIXED at the first reservation (development frozen, holdout grows) or ROLLS with the series (re-reserved per series end) | pre-registered as R-CL96-1's question, not taken here |

## Reconciliation

- **Code** runs a rolling boundary: `dev_n = boundary_for_dated(dated)` on every visit, 75% of today's series.
- **Vault and ledger** ruled a reservation written once per (instrument, interval) and never re-written
  (R-L02-1), and I46's `check` refuses any boundary other than the reserved one.
- **Research** (Dwork; Arnott-Harvey-Markowitz) says a test window fixed ex ante must not be re-exposed.

They disagree, and the reason is an **unbuilt intent**: the reservation was built as a fixed record for a
loop whose boundary rolls. Enforced, the fixed record would refuse almost every revisit. Unenforced, the
rolling boundary reads bars that were holdout at the first visit. Which one gives way is §46.9's
question, and it is Hussain's.

## Measured on our stores (2026-11-19, live root `data/`)

- Reservations: 169 rows, 161 (instrument, interval) keys, `data/trials/holdout_reservations.jsonl`.
- Pilots since 2026-11-18 replayed against the store: 243 boundaries match the newest reservation, 26 do
  not (all same-day ordering: the pilot ran before that day's reservation, e.g. MU.US 15m, 29,491 against
  29,530), and 910 have no reservation (pre-CL-721 release, above).
- **The revisit exposure, which decides R-CL96-1:** for the 125 daily reservations with a cache file, the
  daily cache has new bars past the reserved series end. The boundary today, int(0.75 × grown total),
  differs from the reserved boundary for **120 of 125**. Enforced, the pilot would be REFUSED on about 96%
  of daily revisits now, rising toward all of them as the series grow. Derived from data: the daily cache
  files under `data/cache/` against the store. This is an approximation, because cache bars are not the
  label-filtered `dated`, but the growth since the series end is what moves the index.

## Simulation and break-test

No figure, threshold or policy moves in what is built: the screen bound is I45's, and the pilot change is
record-only. So no MC is owed for the build. The deciding question R-CL96-1 is a policy, and its
simulation is OWED with the ruling (fixed against rolling boundary: the leak per revisit against the cells
refused). It is not run here, because the build does not depend on it.

Break-test of the build:
- **Reused holdout.** The build adds no look; it reads the reservation store, not the holdout.
- **Hindsight labels.** None.
- **Small N.** Not applicable.
- **Uncounted trials.** A refused screen registers no trial, because it is refused before `open_screen`.
- **Cost differences.** None.
- **A settled ruling re-opened.** R-L02-1 is kept (record-only). Enforcement is asked, not built.
- **An existing module duplicated.** None: it uses `holdout_reservation.lookup`/`check` and I45's field.

**Agreement:** code, ruling and research agree that the reservation must reach the pilot and that the
screen must state its span. They DISAGREE on what a revisit's moved boundary means: the code rolls it,
the record fixes it, and the literature sides with fixing it. That disagreement is R-CL96-1, Hussain's.
