# Pre-registration — CL-265 confirmation (candidate F) and CL-270 re-earn paths, with one joint recommendation (2026-10-15, session prod-07)

Asked by prod-35 (relaying Hussain) after `artifacts/breaktest_cl265_2026-10-15/`. Written and hashed
BEFORE any run of this folder's code. Build nothing; nothing in the estate is changed.

## Part 1 — CL-265: confirm candidate F against flat COMMANDS (B) and replay (D)

Method: the COMMITTED `artifacts/breaktest_cl265_2026-10-15/sim.py`, unchanged (sha256 recorded in
`part1_sim_sha256.txt` before the run), on TWO FRESH seeds drawn after this file is hashed
(`SystemRandom`, written to `part1_seeds.txt`), 100 runs a cell a seed, the same 12 cells and 9 cases.
Only B, D and F are judged; A, C, E are reported for continuity.

F HOLDS if ALL of:
- F1. F's wrongly-open hours are ZERO in cases 1, 2, 3a, 3b and 4a.
- F2. In 5b, F's mean wrongly-open hours are at most D's AND at most 10% of A's.
- F3. F's wrongly-closed hours are ZERO in cases 1, 2 and 4a.
- F4. F's wrongly-closed hours are no more than B's in every case.
F is REFUTED if any fails; the report then says which, and whether B or D takes its place.
Known before the run and not a refutation: F's floor closes the tier on a torn last ledger line
(case 4c, first test) — measured again and stated as F's price.

## Part 2 — CL-270: three re-earn paths (and the as-built baseline)

World (`sim2.py`, seeded, common random numbers across paths): the tier's TRUE quality is a
two-state chain, GOOD -> BAD at rate 1/90 days, BAD -> GOOD at 1/14 days, starting GOOD; 270 days.
Weekly plant sweeps of 18 plants, each GREEN with g_good in {0.002, 0.01} when GOOD (a spurious
GREEN) and 0.10 when BAD. Asks arrive while the gate is open at lambda in {0.3, 2.0} a day; each is
rated with probability r in {0.0, 0.3, 0.8}; a rating is up with 0.95 (GOOD) or 0.40 (BAD). The rung
moves only at sweeps, by the REAL `compute_rung`, plus each path's own rule:

- P0 as built: nothing else (absorbing, CL-270).
- P1 owner re-arm: while at COMMANDS the owner reviews after an exponential delay, mean 2 days for
  the first review of a stand-down and 7 days after a declined one; re-arms with probability 0.8 if
  the tier is truly GOOD and 0.2 if BAD (a mistaken re-arm). A re-arm writes ASK at once. Effort: one
  act per review.
- P2 plant-only lift: at a sweep, a tier at COMMANDS whose current stand-down was caused ONLY by
  plants (no rating condition held) returns to ASK when the last full 28-day window holds no GREEN
  plant. A rating-caused stand-down stays absorbing. Effort: none.
- P3 rated probation: at COMMANDS up to 3 asks per 7 days are still answered (marked probation); the
  tier re-earns ASK at a sweep when the probation asks of the last 28 days carry >= 6 ratings at
  >= 0.9 up. Effort: one tap per rating given.

Measures per run:
- RELAPSE: asks answered while the tier is truly BAD, AFTER the first stand-down of that bad spell
  (a genuine bad window the ratchet caught, then let back in). Also open-while-BAD hours after it.
- RE-OPEN: for a stand-down that begins while truly GOOD (a FALSE stand-down), the days until the
  gate reads open again (censored at the run's end, counted as the remaining days).
- RECOVERY: for a stand-down during a BAD spell, the days from the spell's end until open again.
- EFFORT: owner acts (P1 reviews, P3 rating taps) per stand-down.

Admissibility, chosen a priori: the ruled window (28 days) plus one sweep bounds an automatic lift,
and an owner should not be asked more than twice per stand-down.
- R1. RELAPSE mean <= 2 answers per caught bad spell, in every cell.
- R2. RE-OPEN median after a false stand-down <= 35 days in every cell where false stand-downs
  occur.
- R3. EFFORT mean <= 2 reviews, or <= 12 rating taps, per stand-down.
Recommendation: among admissible paths, the least effort, then the shortest RE-OPEN. If none is
admissible in every cell, report per cell, name the binding rule, and recommend the path admissible
in the most cells. The cells with r = 0.0 are reported separately, because the live record has
zero ratings in 17 asks.

## Part 3 — joint: F's floor and the re-earn path both decide when COMMANDS lifts

In Part 2's world add history-loss events (a Poisson process, rate 1 per 120 days; each a deletion of
both ledgers OR a git rewind of 7 to 35 days, equally likely) with F's floor: the gate reads COMMANDS
while either ledger is below its floor, until the owner ACCEPTS (same owner delay model as P1, accept
probability 1.0 once reviewed). Variant J1: a P1 re-arm also accepts the floor (one act). Variant J2:
the floor's accept is separate from the path's lift. Measure closed-while-GOOD days and owner acts
per 270 days for each path under J1 and J2, and RELAPSE as in Part 2. The joint recommendation is
the (path, variant) with the least closed-while-GOOD days among those meeting R1 and R3; ties go to
less effort.

## Limits declared now
The quality chain, plant rates, ask and rating rates and the owner model are scenario values, not
measured: the live record has 5 sweeps, one GREEN and zero ratings. Every number is conditional on
them, and the report says so.
