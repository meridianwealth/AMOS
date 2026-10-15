# CL-266 — the options measured, and the recommendation (2026-10-15, session prod-f77)

**The fault.** R5's never-fall reads R-F13-2's representative rank (ratified, addendum 722). That rank is
computed through a HARD cluster cut at rho 0.50, so it steps by about one bet when a pair crosses the
cut. Adding a family that bridges two clusters reads FALL (`../repcut/`).

**What any remedy must keep** (F13's own record, I8): pruning duplicates, or pruning each cluster to one
member (R3's cap), is NOT a fall; losing an independent source IS.

**Planted worlds only**: F13's `clustered` world and the repcut world, 3,300 bars, seeds 11, 7 and
20261015, 40 reps (20 for H), 100 bootstrap draws. Real reference streams were not used. That is a stated limit.

## Round 1 (pre-registered, `prereg.md`, one deviation `DEVIATION.md`; `results.json`)
| | A dup | B lost source | C one member | D prune to heads | E bridge added | E0 milder add | G two clusters lost | STEP |
|---|---|---|---|---|---|---|---|---|
| S0 status quo (cut 0.50) | 0 | 1.00 | 0 | 0 | **0.72-0.85** | **0.12-0.28** | 1.00 | **0.75** |
| S1 raw rank | 0 | 1.00 | 0 | **1.00** | 0 | 0 | 1.00 | 0.05 |
| S2 cut 0.70 | 0 | 1.00 | 0 | 0 | 0 | 0 | 1.00 | **0.49-0.52** |
| S3 cut 0.30 | 0 | **0** | 0 | 0 | 0 | 0 | **0** | **0.91** |
| S4 soft (cuts 0.30-0.70) | 0 | 1.00 | 0 | 0 | 0 | 0 | 1.00 | **0.112** |
| S5 rep AND raw | 0 | 1.00 | 0 | 0 | 0 | 0 | 1.00 | n/a |

FALL rates; bold fails a bar (B, G >= 0.90; others <= 0.05; STEP <= 0.10). Only S5 passed round 1.

## The attack on S5 (NOT pre-registered; `attack_s5.py`)
Swap the lost source for k copies (rho 0.7) of existing families: S5 reads FALL **0%** at k = 2 and 3,
S0 100%. The raw rank credits copies as partial bets, which is what the representatives exist to stop.

## Round 2 (pre-registered, `prereg_s6.md`; `s6_results.json`)
S6 clusters ONCE on the union of both memberships. It FAILS: E 0.12-0.25, E0 0.05-0.15, and the paired
delta still jumps 0.70 at the cut, although its median on E moves from -0.80 to 0.00. By the rule fixed
before the round, the pre-registered recommendation is **keep S0 and name CL-266 as its known limit.**
S0 and S6 both read FALL on 100% of the swap acts H; S5 reads 0%.

## A rule-level option, S7 (NOT pre-registered; `attack_s7.py`)
**S7: an act that only ADDS families reads HOLDS; every other act reads S0.** On every pre-registered act
it equals S0 except E and E0, which it holds by construction, so those acts are no test of it. Its own
attack, bridge-then-drop: once the bridge is admitted, dropping the source it merged reads FALL on
0-25% of reps, against 100% without the bridge. **S0 does exactly the same** on that second act, because
the act drops a family and S7 changes nothing there. That is the representative reading's own property,
not the guard's. What S7 still cannot help: a MIXED act (a bridge added AND something dropped) reads by
S0, so its false FALL can recur there.

## Recommendation
1. The statistic stays S0 (R-F13-2 as ratified), because no statistic change passed its pre-registered
   bars. Each one trades the false FALL for a hidden real fall (S1 on pruning, S5 on the swap, S3 on
   everything) or keeps the step (S2, S4, S6).
2. **Adopt S7's guard: an addition-only membership act is never a never-fall FALL**, with its raw-rank
   delta still recorded beside it. It removes CL-266's false alarm on every addition and moves no
   other act. It is post-hoc and is untested on real streams. Hussain's to rule.
3. Name the two limits that remain: the mixed act, and the bridged source that can later leave
   unnoticed (R-F13-2's own property).
