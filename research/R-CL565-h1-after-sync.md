# R-CL565: mc_cl404's H1 read after the next sync (a section 46.3 repair, built)

*Session A7, worktree wt-A7, cluster F118-RELEASE-GATE-CLEARING, 2026-11-16. RULED by Hussain, "1" (ledger 266a429c),
on the options in `research/R-F118-station3-2026-11-16.md` section 2 (5c8dcf5b), which this note builds on and does
not repeat. This is its own section 46.3 act, never in the same act as another build (R3).*

## Route

The claim: `mc_cl404` is RED on every run. File and quote: `scripts/mc_cl404_receipt_chain_anchor.py` (before this
act) `res["H1"] = {"ok": all(m["DANGLING"] == 0 for m in even) ...}`, with `DANGLING` read at the world's end before
any sync. R4 step 2 (the gate's own record) and step 6 (the ledger, addenda 924 and 927) answered: amendment 4 of the
pre-registration says *"every cited receipt missing at a step's end was back at the next step's end"*, and 927 kept
H1's wording *"until a section 46.3 repair rules otherwise"*.

## Differential

(a) The chain loses receipts: refuted, `LOST_FOR_GOOD` = 0 on the H arm in both committed records.
(b) H1 reads a transient state that the next append heals: supported, `DANGLING_AFTER_SYNC` = 0 on the same worlds.

## Gap

The gate could not tell a receipt that was cited and healed at the next sync from one that was cited and lost. So it
was RED on every run with the chain behaving as ruled, and a real H1 regression would read as the same standing RED.
What the system did in its absence: it carried the gate by name in `config/promotion_carried.json` under CL-565.

## Classification

A section 46.3 repair of a pre-registered criterion: a STOP class. It is RULED ("1", 266a429c), so it is built here.

## Pre-mortem

Assume this repair failed in a month. Why?
1. A future change makes the end-of-world sync itself heal something the chain never had, so H1 passes a real
   loss. Guarded: `INVENTED` (H2) still counts any row on the chain that no writer wrote, and the plants lose
   receipts on the mirror too, so `LOST_FOR_GOOD` and the after-sync reading move together.
2. A world crashes before its end-of-world sync and reads clean. Guarded: `h1_verdict` fails a world without the
   measure, and an empty world list is not a pass (`tests/test_cl565_h1_after_sync.py`).
3. The repair hides a regression in the window between a rewind and the next append. Accepted by the ruling: the
   window is at most one tester cycle, and `worlds_dangling_at_end` still reports it beside the verdict.

## Graded sources

| Grade | Source | Finding | Bearing |
|---|---|---|---|
| A | Nosek, Ebersole, DeHaven & Mellor (2018), "The preregistration revolution", PNAS 115(11) | A pre-registration may be deviated from when the deviation is reported openly, dated, and the original kept | The amendment is appended, dated and ruled; amendments 1-4 and the old reading stand |
| A | Barr, Harman, McMinn, Shahbaz & Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5) | An oracle has to judge the property under test; one that judges an incidental state gives false alarms | H1's property is "no cited receipt is lost", not "none is momentarily absent" |
| A (the other way) | Kerr (1998), "HARKing: Hypothesizing After the Results are Known", Personality and Social Psychology Review 2(3) | Changing a criterion after seeing the result biases the verdict toward the hoped-for one | Real here: the reading was proposed after the RED. Mitigated, not removed: the plants still fail it, the arms still separate, and the old reading is reported |

## Reconciliation

The code (what runs) and the record (amendment 4, addendum 927) agreed that the chain heals at the next append. The
vault's CL-565 row asked the question this ruling answered. The research (Kerr) argues against post-hoc repairs, and
this one is post-hoc. What reconciles them is that the repair cannot pass either plant: the after-sync reading
still separates a lost receipt from a healed one.

## Measured

Derived from data: the gate's committed records `gate_seeds_20261027_404_7_r927.json` and
`gate_seeds_20261028_4041_77_a4.json`. H reads 24/300 and 28/300 dangling at the end, 0 after the sync, and 0 lost
for good. Measured in this act through `run_world` on seed 20261027, world 0: the `no-anchor` plant reads 14 / 14 / 14
(at the end, after the sync, lost for good), and the shipped H reads 0 / 0 / 0.

## Simulation

`scripts/mc_cl404_receipt_chain_anchor.py` is re-run with the repair, on the 3 fixed seeds x 200 worlds per arm, and
recorded as `artifacts/mc_cl404_receipt_chain_anchor/gate_seeds_20261027_404_7_a5.json`. Both H1 plants are re-run on
40 worlds. The results are in section "Result" below, written after the runs.

**Agreement:** the record, our measurement and the simulation agree that the H arm loses nothing and that both
plants lose receipts for good. They disagree on one point only: Kerr's objection to a post-hoc criterion. This act
answers it by keeping the old reading in view, not by setting it aside.

## Result (written after the runs, 2026-11-16)

Measured in this act, `scripts/mc_cl404_receipt_chain_anchor.py --record --record-tag _a5` on seeds 20261027, 404 and 7,
200 worlds each: **VERDICT GREEN**, with H1 to H5 ok. H1 reads 0 worlds failed, and `worlds_dangling_at_end` is 24, as
the r927 record had it. Arms, even worlds (dangling at the end / after the sync / lost for good): H 24 / 0 / 0, R 174
/ 174 / 0, T 299 / 299 / 299, U 300 / 300 / 300. D1: H beats R on downtime in 600 of 600 paired worlds. Plants:
`--plant-no-anchor` RED on H1 (20 worlds), `--plant-auto-accept` RED on H1 (20 worlds). The record is
`artifacts/mc_cl404_receipt_chain_anchor/gate_seeds_20261027_404_7_a5.json`.
