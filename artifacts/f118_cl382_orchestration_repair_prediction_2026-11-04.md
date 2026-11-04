# F118 — `mc_cl382_ruling_quote.py` Q3 and `mc_orchestration.py` I4: the §46.3 predictions, recorded before each repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04. **This file is the prediction**; each repair is a later commit. Reading of §46.3:
R-F118-1 (RATIFIED, ledger addendum 939). Both defects were found in the per-gate read of the 2026-11-03 promotion, and each has
its own row logged through the door with this file.

## `mc_cl382_ruling_quote.py` Q3

**Defect.** Q3 walks the LIVE ledger and asks that every pair the new reader changes equal its segment's own quote. Rulings transcribed since
as dated notes under old addenda (621 CL-01, 624 CL-65, 633 CL-131, 643 CL-140) are read by the shipped reader correctly, from the note, and read
`is_own_quote` false because the gate looks in the segment. Its own R24 text still reads *"43 of 49 historical pairs"*: it judged one text.

**Repair, builder only.** `run` reads the ledger at `LEDGER_AT`, 64080cf9, the gate's last re-point (R-CL413-1, addendum 957), through the
commit's history. The live ledger's non-own changes are LISTED as `live_not_own`, never scored. The Q3 and Q4 expressions are byte-identical.

**Measured before this change** over the ledger at 64080cf9: pairs 72, same 63, changed 9, not own none; the sitting's `only_old` empty and
`only_new` exactly CL-02, CL-03, CL-26, the ruled additions.

**Clauses.** 1, GREEN at the re-point. 2, the world moved through record growth. 3, the oracle is byte-identical. 4, Q1's plants read their own real
addenda, all older than the pin.

**Prediction.** GREEN, 4 of 4 invariants, with the four rows above under `live_not_own`.

## `mc_orchestration.py` I4

**Defect.** The simulated scheduler stops at `guard < 500` rounds. The gate reads the live `CLUSTERS`, now 131, so the one-at-a-time `serial`
policy runs out of rounds at 102 of 131 and I4 reads *"a policy won by not doing the work"*. Nothing was skipped: the simulator's own limit cut it off, and
the limit has been a constant while the cluster list grew.

**Repair, builder only.** The guard scales with the world: `50 * n`, at least the old 500. Chosen a priori: it is a runaway guard, never a budget, and serial
finishes 131 clusters in well under 50 rounds each. `i4_every_policy_finishes_everything` is byte-identical, and a policy that really drops clusters still reads RED.

**Clauses.** 1, GREEN at fewer clusters. 2, the stressor left through cluster growth. 3, the oracle is byte-identical. 4, the gate's plants are untouched.

**Prediction.** I4 ok, `serial` completes 131 of 131; I1, I2, I3 and I5 keep their states. The gate's bare run still reads RED on its own line *"NO PLANT RUN"*, by its
design, and that is separate: its plants run under flags, the shape of CL-509.
