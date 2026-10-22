# PRE-REGISTRATION — CL-243, the restart (session prod-18)

*Written 2026-10-14 ~20:30 by session `prod-18`, which took F70 after the
machine crash. The earlier `preregistration.md` beside this file belongs to
the crashed session and is left as it was. Its design (W2-FALLBACK, a
three-DAY seam window) was REBUILT from HEAD, not continued, on Hussain's
instruction relayed in session and confirmed in this one ("Yes, replace").
The crash residue is preserved byte for byte under `crash_residue/`.*

## 0. Order, stated honestly

The REAL-DATA census (`scripts/measure_cl243_split_window.py`) was run
BEFORE this file was written, on four designs: HEAD, the crash residue, a
bar-pooled seam reading (B), and B plus a fail-closed hold (C). Its figures
are therefore not a confirmation and are reported as a measurement. **The
PLANTED criteria below are fixed before the planted gate (S7) is run.**

| design | raw-jump record-days at witness lag 0 / 1 / 2 | corruptions |
|---|---|---|
| HEAD | 180 / 225 / 268 | 0 |
| crash residue (3-day seam window) | 90 / 135 / 180 | 0 |
| B (bar-pooled seam, 3 bars a side) | 0 / 45 / 90 | 0 |
| C (B + hold while the witness lags) | **0 / 0 / 0** | 0 |

C holds 45 / 90 record-days on real splits, and 4 / 8 on records that never
apply (GSK.US 2022-07-22, KAOOY.US 2026-06-30, both intervals), each released
within the lag. Full-series verdict, bar and reading identical to HEAD on all
214 real readings.

## 1. The planted gate, S7 — fixed before running

Worlds: the gate's own intraday worlds (`_world`, 7 bars a session, the
session-open bar at 3x sigma), `SIGMAS` x ratios (0.5, 1.128, 1.25, 2, 5, 10)
x `REPS`. Each world in three VARIANTS: `clean`; `stale` (the event day's LAST
bar carries the day before's last price — VWDRY.US 2021-05-07); `early` (the
post-split price prints on the PREVIOUS session's last bar — SMERY.US
2026-06-22 20:00). Each read as of n = 1..6 sessions at or after the event,
with the witness lagging by L = 0, 1, 2 sessions. The reference is the
reading on the FULL series with the full witness.

* **S7a** — an ADJUSTED world is never APPLIED and its values never change;
  at L = 0 it is never PENDING (nothing is held where the witness is current).
* **S7b** — a RAW world whose reference is APPLIED NEVER serves the raw jump:
  at every (variant, n, L) it is APPLIED at the reference bar and exact, or
  PENDING with the series cut at or before the reference bar.
* **S7c** — no RAW world whose reference is APPLIED reads ALREADY_ADJUSTED.
* **S7d** — liveness: at L = 0, every RAW world whose reference is APPLIED
  and whose variant is `clean` or `early` is APPLIED from n = 1.

Plants, each of which must turn its named invariant RED:
`no_hold` (the hold disabled) -> S7b; `seam_never` (the seam reading never
admitted) -> S7b; `last_bar_seam` (the seam read from each day's LAST bar,
one day enough — the crashed session's refuted first form) -> S7c;
`cut_after` (the cut keeps the matched bar) -> S7b.

Seeds: the two fixed (20261013, 71) and ten unseen (20261411..20261420).

**Adoption rule.** S7a-S7d hold on all twelve seeds and every plant reads
RED on the first fixed seed, or the design is DROPPED and recorded as dropped
— not tuned. S1-S6, P1-P2 must stay as they were.

## 2. RESULT — design C DROPPED by its own criteria (appended ~20:50)

Seed 20261013, unplanted: **S7 RED** — S7b 3 rows served the raw jump, S7d 1
row not applied at lag 0. All four are ONE world (sigma 0.02, ratio 1.25,
variant `early`, rep 3): the session after the split drifted ~10% from open
to close, so the one-session bar median measured against that day's CLOSE
read -0.281 against a true -0.223, outside the 25% tolerance; the reading was
neither raw nor adjusted, fell to the noise rule (UNDISCRIMINATED, log 1.25 <
log 1.5) and the series was served raw. C held only where the witness LAGGED,
and here it did not. **C is dropped as pre-registered; no constant of it was
re-run or tuned.** S1-S6, P1-P2 stayed GREEN. The real-data census figures
for C in §0 stand as a measurement of a dropped design.

## 3. Design D — pre-registered now, after C's failure was seen

The failure is structural: a single session's median cannot separate a
small split from that session's own drift, and no tolerance proportional to
|log factor| fixes that. D keeps B's seam reading and moves the HOLD from
"the witness lags the series" to **"the primary witness cannot read YET"**:
the record is PENDING (series cut before the matched bar) where the primary
witness returns None because its AFTER side is short (its before side is
full), AND no witness reading decided the record (seam absent, thin, or
inconclusive), AND the noise rule does not apply it. The primary reads after
`WITNESS_GAP` + 3 witnessed sessions, so a hold lasts at most that plus the
witness lag; it releases by itself.

Criteria, fixed now, before D runs on any seed:
* **S7a'** an adjusted world is never applied or changed; it is held only
  while the primary witness cannot read (n - lag < `WITNESS_GAP` + 3).
* **S7b** unchanged. **S7c** unchanged.
* **S7d** is replaced, with the reason stated: C's liveness bar is what C
  failed, and D answers it by holding, not applying. It becomes a REPORTED
  rate (applied at lag 0 from n = 1), not a bar. Changing it is recorded here
  as a change of criterion made after seeing a failure, so D's confirmation
  rests on S7a', S7b and S7c alone.
* Real-data census: zero raw-jump record-days at lag 0/1/2, zero corruptions,
  full-series parity with HEAD; the held cost reported.
* Seeds: the two fixed (20261013 is now SEEN), and ten never run:
  20261421..20261430. All plants RED on 20261013.
* If D fails any of these it is dropped, and CL-243 is recorded as NOT closed
  by this session.
