# CL-473 — dated amendment to the I6 pre-registration (2026-11-02, same day)

`preregistration.md` is unchanged and still hashes to `prereg_sha1.txt`. This file
records one change to WHICH k_new the decision reads. It was made AFTER the decision
runs on seeds 20261102 and 41, which read ADMIT at k_new = 2.

**What changed.** The admitted set fell from two families to one. The pre-registered
decision reads at k_new = 2; the gate now reads it at k_new = 1, the size of the set
actually admitted.

**Why, and what did NOT cause it.** Addendum 533 R2, Hussain's ratified admission
rule (CL-35, 2026-10-03), was measured AFTER the I6 decision runs. It uses
`tools/breadth.py admit`, at the ruled 3,300 bars, on the reference series each
family's scope admits (SPY and AMD).

| Family | Effective-rank gain | Ruled bar | Reading |
|---|---|---|---|
| `rsi2_trend` | +0.520 | 0.5 | clears |
| `double_seven` | +0.182 | 0.5 | does not |

A self-resolved provisional must not override a ratified rule, so Double 7s is
refused. **The I6 numbers did not cause the change:** k_new = 2 read ADMIT on both
seeds. k_new = 1 was measured in the same pre-registered runs, on the same world and
seeds, and it also reads ADMIT:

| Seed | k_new = 1 FWER | One-sided upper 95% | k_new = 2 FWER (pre-registered decision) |
|---|---|---|---|
| 20261102 | 0.0323 | 0.0368 | 0.0255 (upper 0.0296) |
| 41 | 0.0238 | 0.0277 | 0.0297 (upper 0.0342) |

Both read under the 0.05 bar CL-254 ruled.

**The uncounted twin** is still reported at k_new = 2, as pre-registered, and only
reported.

Written by session adaptive-apex-oneclick-prod-c5.
