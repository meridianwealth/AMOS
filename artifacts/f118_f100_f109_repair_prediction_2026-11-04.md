# F118 — `mc_f100_vault_readers.py` and `mc_f109_adopt_authority.py`: the §46.3 predictions, recorded before each repair

Session adaptive-apex-oneclick-prod-f7, 2026-11-04. **This file is the prediction**; each repair is a later commit. Reading of §46.3:
R-F118-1 (RATIFIED, ledger addendum 939).

## `mc_f100_vault_readers.py` — I3, I5 and plant P1 read false, on no test at all

**Defect, located.** The gate's probes live under the system temp folder, and in a release export the repository does too. Pytest's common
ancestor of its arguments is then `%TEMP%` itself, its session collector lists that folder, and a peer's temporary folder removed in between raises
`FileNotFoundError: ... AppData\Local\Temp\tmpcgmc5r36`, which aborts the whole collection. Reproduced in the export of 78e15506: rc 2, six
"ERROR collecting test session". The junit then holds one nameless case, which is `s0_fails {"::"}` and `tests_per_run` of 1 in every state, so
nothing the gate reads was tested: no flip could appear, and I3, I5 and P1 read false. On the first 3 of its files alone, with no probe path: 69 passed.

**Repair, builder only.** The probes go in a temporary folder beside the repository (`dir=REPO.parent`), removed afterwards, so the common ancestor is
no longer a folder every process on the machine churns. `judge`, `flips` and the plants are byte-identical.

**Clauses.** 1, GREEN at its landing record. 2, the stressor (a run that reaches the tests) was removed by running in an export under temp, not by a change to
the vault readers. 3 and 4, the oracle and plants are unchanged.

**Prediction.** `tests_per_run` in the hundreds in every state, `s0_fails` free of the nameless case, I1 to I7 true, and P1, P2, P3 red as required.

## `mc_f109_adopt_authority.py` — M4

**Defect.** M4 checks that seven ids do NOT resolve, read against the live ledger. `R-CL378-1` to `R-CL378-4` and `R-F108-1` were provisional at the gate's landing and were
RATIFIED by Hussain afterwards (addenda 893 and 898 to 901), so they now read UNBOUND where the gate wants UNRESOLVED, a correct reader on a record that moved.

**Measured before this change.** `adopt_authority.resolve` over the ledger at the gate's last commit b05b0862's own text: every negative UNRESOLVED, R-CL244-10 AUTHORISED. At HEAD: the five read UNBOUND, R-CL244-10
AUTHORISED.

**Repair, builder only.** `arm_real` reads the ledger at `REAL_LEDGER_AT`, b05b0862, by that commit's history, never `committed_ledger(HEAD)`. The M4 expression and the NEGATIVES tuple are byte-identical.

**Clauses.** 1, GREEN at its landing. 2, the stressor was removed by later rulings on the record. 3, the oracle is unchanged: a re-point under R-F118-2 is not needed. 4, the worlds and
plants read no ledger here.

**Prediction.** GREEN, 5 of 5 invariants, 400 worlds over 2 seeds.
