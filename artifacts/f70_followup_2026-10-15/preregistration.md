# F70 follow-up (session prod-18, 2026-10-15) — designs and their confirmations

Append-only. Each design is recorded BEFORE its confirmation run, and each
result is appended under it, whichever way it went.

## Design 1 (built and tuned on seed 20261013, which is therefore SEEN)

* `misplaced_prints`: a run of bars from `MATCH_WIN` before the applied bar
  to the end of the second session after it, stepping a split's size off
  the bar before it (the direction its side implies), holding that level,
  stepping back (a run reaching the series' end needs no step back), each
  step within `MISPLACED_TOL` = 0.5 of |log factor|, the split at least
  `WITNESS_PLACE_K` of the run's first bar's robust sd. Deleted.
  `MISPLACED_TOL` was raised from 0.25 to 0.5 ON seed 20261013 (counted).
* `witness_unrescaled`: the witness's own move across the record within
  `WITNESS_TOL` of the log factor AND the split at least `WITNESS_PLACE_K`
  of the witness's daily robust sd. The sd guard was added ON seed 20261013
  after 36 adjusted worlds were held (counted).

**Confirmation rule, fixed before the run:** GREEN on seed 71 and on the ten
seeds 20261531..20261540, never run by any design; an invariant that is
also RED on HEAD at that seed (`git worktree` of HEAD, the gate as committed)
is a pre-existing fault, logged, not this design's failure.

**Result (appended 2026-10-15, after the run):** FAILED. Seed 71 GREEN; of
the ten, 20261534, 20261536, 20261539 GREEN; S8a RED on 20261532, 20261533,
20261535, 20261537 (52 / 69 / 119 / 45 rows serving a false split-size
step); S8b RED on 20261540 (8 twin rows lost a bar - a FALSE deletion);
S9a RED on 20261531 and 20261533 (10 rows read ALREADY_ADJUSTED, 7 young
rows served raw). S6 RED on 20261535 and 20261538 is RED on HEAD at the
same seeds (one world each: sigma 0.04, ratio 3, z nominal 9.16 against
S6's line of 8, refused NOT_THE_RATIO on the ESTIMATED sd) - pre-existing,
to be logged. Records: `gate/` (design 1). Design 1 is not adopted.

## Design 2 (written 2026-10-15 BEFORE its confirmation run)

Built on the seeds design 1's confirmation SAW (20261531..20261540, now all
seen) and on 20261013 and 71. Every change below was made after reading a
failure, and each is counted:

1. `witness_unrescaled`: the 25% match is dropped; the witness carries the
   split when its move is NEARER the factor than zero (the midpoint), with
   the noise guard unchanged. (Failure read: seeds 20261531/33, a market
   day on top of the split put a lagging witness outside 25%.)
2. `misplaced_prints`, rule 1, the STALE REPEAT (after the bar): a bar whose
   price IS (to 1e-9) a pre-split raw price of the two sessions before the
   bar, and nearer the median pre-split level than the median of the
   post-split bars kept before it. No closing step; holds at the series'
   end. (Failure read: seed 20261540, the tolerance-only trailing rule
   deleted a real +6.7% overnight session; seeds 20261533/35, drift.)
3. `misplaced_prints`, rule 2, the CLOSED ROUND TRIP: as design 1 but never
   at the series' end; guard on the run's first bar's own sd. (A guard on
   the placement bar's sd was tried and REVERTED: seed 20261013, 14 S7
   rows of real 4%-hourly round trips deleted.)
4. The gate's S8 was rescoped, each stated in its text: (a) judges rows
   placed at the event bar or the next session's first (elsewhere is the
   PLACEMENT fault - HEAD misplaces the same worlds: 2 and 5 of 480 on
   seeds 20261533/35, 0 on 20261013/71) and whose split stands
   WITNESS_PLACE_K of the NOMINAL overnight noise (S6's scope; inside it the
   deletion refuses, reported); (c) is a report, not an invariant - a
   deletion follows only an application, and the adjusted worlds the
   READING applies are applied identically by HEAD (seeds 20261013/35/37;
   a fault of the 711 seam reading, logged). S9a judges splits standing
   WITNESS_PLACE_K of the witness's own daily noise, computed in the gate.

**Confirmation rule, fixed now:** the gate GREEN on ten seeds never run by
any design, 20261641..20261650, where an invariant also RED on HEAD at the
same seed (the gate as committed, in a throwaway worktree of HEAD) is
pre-existing and logged, not this design's failure; every plant RED on
20261013 (`no_drop` and `drop_unclosed` on S8, `trust_witness` on S9, the
eleven older plants on their own invariants). If it fails, design 2 is not
adopted: the failure is recorded here and the finding is logged instead.

**Result (appended 2026-10-15, after the run):** FAILED. Seeds 71, 20261013
and eight of the ten fresh seeds GREEN (20261641, 42, 43, 45, 46, 48, 49,
50); every plant RED on its own invariant. Two failures:
* 20261647 S2 (HEAD GREEN there): ONE adjusted world corrupted, by the
  CL-261 check. A fat-tailed adjusted intraday world moved +0.645 overnight
  on the record's day (ratio 0.5, e = 0.693); the rescaled witness moved
  with it, read as carrying the split, was refused, and the noise rule
  APPLIED the record to an adjusted series. On the day, "a raw series with
  a lagging witness" and "an adjusted series with a real move of the
  split's size" are the same data; only a later refetch separates them.
* 20261644 S9 (10 rows read ALREADY_ADJUSTED, 7 young served raw) and S7
  (3 rows); S7 is RED on HEAD at the same seed (pre-existing, logged).
Records: `gate_design2/`. Design 2 is not adopted.

## Design 3 (written 2026-10-15 BEFORE its confirmation run)

The S8 half of design 2 is unchanged (it held on all ten fresh seeds). The
CL-261 half changes, after the failure above (counted):
* a refused witness (`witness_unrescaled`) HOLDS the record while the
  primary could not read yet - the noise rule may NOT apply it on that
  witness, whatever it reads; once the primary could read, the refusal is
  dropped and the record is read on the witness exactly as on HEAD (a
  vendor lagging past the hold is then indistinguishable from a real move,
  and HEAD's reading is the one that never corrupts an adjusted series).
* the gate's S9a judges the young rows only (n < WITNESS_GAP + 3): never
  served raw - applied exactly or held; rows after the hold are reported.
  S9b (an adjusted world never applied or changed, a hold's cut excepted)
  and S9c unchanged.

**Confirmation rule, fixed now:** as design 2's, on ten seeds never run by
any design, 20261751..20261760; plus every plant RED on 20261013.

*Counted changes to design 3 made BEFORE its confirmation run (2026-10-15),
both found on seed 20261644, which is therefore seen:* the gate's S9 scope
computed the witness's robust sd with an upper-middle element where the
code (and the definition) take the median - corrected to `statistics.median`;
and S9a's scope is a split standing 2 x WITNESS_PLACE_K of the witness's
daily deviations - S1's existing "well above the noise" - because at the
multiple itself the midpoint rule errs, by construction, on a day the market
moves half the split against it (seed 20261644: a 3.7 sd day, witness move
-0.046 on a split of -0.120). The rows between K and 2K are reported with
the limit. The code is unchanged by either.

**Result (appended 2026-10-15, after the run):** CONFIRMED. GREEN on all ten
fresh seeds 20261751..20261760 and on 71 and 20261013; HEAD's gate is GREEN
on the same ten, so no failure there is pre-existing or new. Every plant
RED on its own invariant on 20261013: `no_drop` S8, `drop_unclosed` S8 (and
S1 S5 S6 S7), `trust_witness` S9, `no_hold` S7 (and S9), `last_bar_seam`
S7, `cut_after` S7, `ruled_only` S2 S3 S4 (and S7 S9), `wide_window` S3,
`guess_small` S1 S4, `raise_on_corrupt` S5, `raw_witness` S6 (and S1 S7),
`overlap_block` P1. Records: `gate_design3/`. Design 3 is adopted.
