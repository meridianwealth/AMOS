# F118 / CL-432 — `scripts/mc_f46_register_shape.py`: the §46.3 REPAIR prediction, recorded before the repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04, measured on repo HEAD 1b1ddb4e against the live vault. **This
file is the prediction.** It lands in a commit strictly earlier than the builder change, and git's order is the
record of that. The reading of §46.3 is R-F118-1 (RATIFIED, ledger addendum 939).

## The defect, in the builder

`main` draws its worlds from `history("open-items.md")[:60]`, the NEWEST 60 committed versions of the vault's fault
register. Three plants and the residue invariant need a base carrying a row wider than its header (a literal pipe).
The window moves with every vault commit, and such rows have aged out of it, so every plant reads "no eligible
world" and the gate is RED on unchanged code (CL-432's row).

## The row's open question, answered: why a pin at the landing read 29 of 30

The row left unexplained that pinning at the vault's 6ca6d2e reads residue 29 of 30 on two seeds, which the
committed record (30 of 30, 27 bases) does not explain. **Located, derived from data:** one world (seed 20261009,
world 16) drew 6ca6d2e itself as its base, and that version carries **0** over-wide rows, against 3 in its parent
f6226fc (`_fault_table`, `_cells`). `residue`'s own comment says *"obsidian completes the table, so its delimiter
row is the wider one"*: with no over-wide row nothing is completed, the padded delimiter is a valid one, and the
restore leaves that one line padded. It is a world without the stressor, not a detector defect. The record's own
run predates 6ca6d2e: repo commit 3ac1d958 is six seconds after that vault commit.

## The repair, exactly (builder only)

1. `BASES_AS_OF = "f6226fcee051a53ce3a30f3c45eb020cfdfedbcd"`; `history` takes an optional `at`, and `main` reads
   `history("open-items.md", BASES_AS_OF)[:60]`.
2. A pin the vault does not hold reads RED by name instead of raising on an empty draw.

`judge`, `run_seed`, `leg_history`, `leg_real` and every plant function are byte-identical before and after.

## The four clauses

1. GREEN just before the first RED: the committed record, GREEN, 15 plant runs.
2. The stressor was removed from the builder's world: the window moved past the over-wide rows; the code that
   responds to them did not change (no commit to the gate or `register_shape.py` since landing).
3. The oracle text is byte-identical.
4. Every plant still reads RED.

## THE PREDICTION

| reading | now | predicted after the repair |
|---|---|---|
| verdict | RED | **GREEN (15 plant runs across 3 seeds)**, the record's verdict |
| plant eligibility | none for split_rejoin, collapse_verifier, one_width | 30 each on every seed |
| residue | 0 of 30 | 30 of 30 on seeds 20261009, 20261010 and a fresh seed |
| wrong rows, unexpected refusals | 0 | 0 |

Measured before the change by a driver over the gate's own `run_seed` with the pin passed in, seeds 20261009,
20261010, 20261104: 30 of 30, every plant RED, 0 wrong rows. `leg_history` and `leg_real` have not been run on this
pin and are predicted unchanged, because neither reads the bases.

## The dependency this leaves, declared

The pin stands on the vault's git history, which is append-only and is carried whole by the gate's vault copy. The
cost named by Sculley et al. (NeurIPS 2015, "potential staleness") is that a shape first logged after the pin is
never a base; `leg_history` still reads every committed version, so detection on the newest shapes is not lost.
