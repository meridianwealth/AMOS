# Seven rows verified — 2026-10-09 (read-only)

Status word: the column reading DONE is the generated `Order` column. The Status cells read CLOSED (X05, X06, X07, X13, X23) and BUILT (X24, G34), which matches the register's convention: CLOSED for a ruling or non-action, BUILT for a ratified file or code.

| Row | Required | Verdict | Evidence |
|---|---|---|---|
| X05 | sign §18 freeze block | CLOSED CORRECTLY (non-action) | STRATEGY_HISTORY.md:525-540: 6 [x] lines; the [ ] lines at 532 and 539 are superseded at 533 and 540; :2022 "fully signed"; :2033 "signed at §33" |
| X06 | J1-3 pass genuine, not vacuous | PROPERLY FIXED (residual carried) | j1 probe 11/11, session_refusal 12/12, m11 104/104; mc_j1_session_vacuity GREEN |
| X07 | effN floor reachable? | CLOSED CORRECTLY (already ruled 2026-08-07) | live gate today: nominal 147, effN 66.82 at planning ICC 0.4, measured_basis 97.75; x07 tests 12/12; mc_effective_n_floor GREEN |
| X13 | route 18 legacy rows | CLOSED CORRECTLY (routing) | all carriers exist and are OPEN (X14, X08, X01, X12); X07 closed; #38 ANSWERED by X23; the 6 re-routed rows were folded to Z3, G39, H2, D9, D10, G40 (addendum 604); #3 went to Y07 |
| X23 | buy-or-not disposition | RULING CORRECT, CONSEQUENCE HALF-HONOURED | Y02 closed as impossible (addendum 573 §5). Y03 still OPEN and was never re-scoped |
| X24 | ratify delegation interval | BUILT, LOOSE END | yaml parses: 8 HALT classes, ambiguity HALT, K=4, no AWAITING. No code reads it. The live sitting runs at batch 5 with a cap of 10 |
| G34 | vendor/venue namespace for cost blocks | PROPERLY FIXED | today: 110 published blocks, 36 direct + 74 trade_via = 110 reached; ns tests 14/14, creation_reads 14/14; mc GREEN; the code is committed (948fce9) |

Loose ends: see the handback report.
