# R-CL753: the promotion's carried set follows the fold (built)

*Session A7, worktree wt-A7, F118-RELEASE-GATE-CLEARING, 2026-11-17. Row logged by amos-assistant (vault 379367f1,
repo a38fcf81), found by live-review batch 3. Eng, no ruling.*

## Route

The claim: every promotion of HEAD is refused. File and quote: `adaptive_apex/governance/promotion.py`
`carried_problems`, *"carried {node} cites {fault}, which is not an open fault"*, with open meaning no
`CL_DISPOSITION` (`handoff_check.open_fault_rows`). R4 step 5, the committed set: 13 entries cited folded faults
(CL-595 x10, folded 11-11; CL-386; CL-582; CL-630). This session's own folded rows had already been retired by hand
as each was built, which is the act nothing enforced.

## Differential

(a) The faults are not really fixed: refuted for all 13. At 7ed71b49 the 12 test nodes pass (47 passed with their
module), and `mc_f49_windowed_rho` is GREEN (129 of 129 plant runs RED).
(b) A fold changes what "open" means and nothing updates the carried set: supported, because no writer of the set
existed (`tools/capability_inventory.py`: only `tools/promote.py` and `promotion.py` read it).

## Gap

No mechanism tied a fold to the carries citing its fault. A fold silently turned the carried set into a refusal of
every promotion, and a cleared list would go stale again at the next fold.

## Classification

Eng, no ruling. The carried set's rule (only open faults, shrink-only) is unchanged; the build enforces it at fold
time.

## Pre-mortem

1. A config-only edit adds a carry citing a folded fault. The test is direct to `id_registry`, not to the config,
   so that edit's focused set misses it, while the close's full suite and the promotion still catch it. Stated
   as a LIMIT.
2. A retired carry's node still fails in a sealed lane only. The next promotion names it as a new failure, which
   is the honest signal: the fix was not a fix there, and the fault is re-opened or a new row logged.
3. A fault is re-opened after its carries were retired. The carry is added back by the seeding rule's own route.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Kim et al. (2021), FSE, on disabled and quarantined tests | Quarantine lists rot: entries outlive their reason unless something retires them | The carried set is a quarantine list |
| B | Google Testing Blog (2016), "Flaky Tests at Google and How We Mitigate Them" (Google's own practice; it sells nothing here, but is self-reported) | Quarantine entries need an owner and an exit tied to the fix | Retirement tied to the fold |
| A (the other way) | Kim et al. (2021), same | Auto-removing quarantine entries can re-expose real failures noisily | Accepted: a still-failing node SHOULD fail the promotion, by name |

## Reconciliation

The code (a check refusing stale carries), the vault (folds as the record of fixed) and the research (quarantines need
an exit tied to the fix) agree. The missing piece was the tie, now a test that every fold's focused set runs, plus a
writer.

## Measured

Measured on this tree. `tools/carried.py stale` listed 13 before and 0 after. The four `retire` acts took 33 to 23
to 22 to 21 to 20 entries, each recorded in the file's `seeded` history. `tests/test_cl753_carried_follows_fold.py`:
the rule test read RED on the committed set before the retirement (the real plant) and GREEN after, and its 5 other
tests pass. With the promotion tests, 143 passed. `test_select.direct(id_registry.py)` includes the new test.

## Simulation

No figure, threshold or policy moves. `scripts/mc_f49_windowed_rho.py` was re-run to show its retired carry is
GREEN (24 worlds).

**Agreement:** the three legs agree. The only gap left is the config-only path in the pre-mortem, covered by the
close and the promotion, not by the focused set.
