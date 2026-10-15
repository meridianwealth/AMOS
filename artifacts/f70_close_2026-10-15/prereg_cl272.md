# CL-272 — a split whose own bar carries an opposite move: pre-registration (prod-18, 2026-10-15)

Written and hashed BEFORE the variant is run.

**The fault.** On the witness path the chosen bar need not carry the split:
the true bar's move can be cancelled by a market move against it (planted seed
20261903: true bar +0.012 raw on a split of -0.223, a +0.236 overnight move), the
ruled +-3 / 25% match then admits a quiet bar (-0.073), the witness proves the
DAY raw, the placement guard passes on that quiet bar's small sd, and the
split is APPLIED three bars early: two false returns of the split's size.

**The gap, named (R3).** The NOISE path already refuses this - its condition 2
requires the chosen bar's own move to be nearer the factor than zero
(`resid < jump`). The WITNESS path (primary and seam) has no such condition.

**P1 (the candidate).** On the witness path, an APPLIED reading whose chosen
bar's own move is not nearer the factor than zero is refused fail-closed:
NOT_THE_RATIO, the series served as the vendor served it. Within the ruled
match nothing else changes. (P2 - placing at the record date's opening bar
instead - is NOT built: there the split stands about 2 of that bar's
deviations, under R-F70-1's ratified WITNESS_PLACE_K 8, so placing it would
be the guess R-F70-1 refuses.) In return terms P1 leaves ONE return wrong by
the split where the misplacement left TWO.

**Measures (A = the shipped code, P1), on intraday worlds with a KNOWN true
bar** (the gate's S7 generator clean and early variants, read on the full
series and as of n = 1..6 with witness lag 0..2; the gate's part_s intraday
worlds at offset 0), fresh seeds 20261911..20261920, and the real cache
(214 readings, lags 0..2):
* wrong-bar applications (APPLIED, bar not the true bar);
* exact applications; refusals served raw; holds;
* adjusted worlds applied (must stay 0);
* real: any reading that changes.

**Refutation rule, fixed now.** P1 is adopted only if ALL hold:
1. wrong-bar applications fall to 0 on the ten fresh seeds;
2. exact applications fall by no more than the wrong-bar applications
   removed plus 1% of A's exact applications (P1 may only refuse what was
   wrong, plus a stated margin);
3. adjusted worlds applied: 0 under P1;
4. real cache: no full-series reading changes, no corruption; any as-of
   change is reported row by row;
5. the F70 gate stays GREEN on the same fresh seeds wherever HEAD's is.
If any fails, P1 is dropped and CL-272 is recorded with the measurement.

---

## RESULT (appended 2026-10-15 after the run; the hash above checks)

On the ten fresh seeds A and P1 are IDENTICAL in every count (`cl272_runs/`):
one wrong-bar application in 2,400 full-series worlds (seed 20261912, part_s,
sigma 0.04, ratio 1.25), which P1 does not reach - the true bar's split was
cancelled by a +0.137 overnight move and the NEXT bar made a genuine -0.188 move
(7.4 sd, a fat tail) inside the ruled window, so the data place the split one bar
late and the chosen bar's own move AGREES with the split. Real cache: 0 changes
at lags 0..2, 0 corruptions. **Criterion 1 FAILS: P1 is NOT adopted under this
rule.**

Report only (seed 20261903, SEEN): P1 removes all 16 wrong-bar applications
there (asof 15, full 1), each one whose chosen bar's own move was nearer zero
than the split, turning each into a fail-closed refusal (one false return
instead of two); exact applications unchanged.

So CL-272 has TWO mechanisms: (a) the chosen bar's own move contradicts the
split (P1's reach); (b) a market move of the split's size inside the window
(no data-driven rule separates it; the ex-date opening bar fails too).

## P1, NARROW CLAIM — a new pre-registration, written BEFORE its run (counted)

Claim: P1 removes every mechanism-(a) wrong-bar application and changes nothing
else. On twenty seeds never run by any design, 20261921..20261940 (same worlds,
each wrong-bar row tagged (a) or (b) by its chosen bar's own move):
1. A shows at least one (a) row - otherwise INCONCLUSIVE, not adopted;
2. P1 shows 0 (a) rows;
3. P1's (b) rows equal A's (it does not touch them);
4. exact applications identical; adjusted worlds applied 0;
5. real cache unchanged (measured above: 0 changes).
Mechanism (b) is a LIMIT either way.

## NARROW CLAIM — RESULT (appended 2026-10-15 after the run; prereg_cl272_v2.sha256 checks)

Twenty fresh seeds 20261921..20261940 (`cl272_runs/`): A shows NO wrong-bar
application of either mechanism - criterion 1 is INCONCLUSIVE. And P1 REFUSES
17 applications that were EXACT (as-of 15, full series 1, part_s 1): the true
bar's own move was nearer zero than the split (a market move against it) and
the bar was nonetheless RIGHT. Criterion 4 FAILS. **P1 is refuted:** the
chosen bar's own move does not separate a misplaced split from a correctly
placed one whose bar carries an opposite move - P1 refuses right placements
about as often as it removes wrong ones (17 on these seeds against 16 on seen
seed 20261903).

**Disposition proposed (self-resolved, addendum 718's route): CL-272 is a
stated LIMIT** - within the ruled +-3 / 25% match and R-F70-1's ratified
placement standard, no data-driven rule tells a split whose own bar carries
an opposite move of comparable size from a market move of the split's size
beside it; measured at 1 in 2,400 fresh full-series worlds, 0 of 214 real
records. Re-opens on any real-cache instance.
