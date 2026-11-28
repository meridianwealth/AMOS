# R-CL459 — the presence recut refused the holdout judge's outcome kind (F15, CL-459)

Session adaptive-apex-oneclick-prod-f7, 2026-10-29. The row was logged by the live-review session with Hussain. It was inherited by prod-f7's open F15 hand, ruled option (C) in ledger addendum 1000, and built under this note's addendum.

## 0. The question, in plain terms

`adaptive_apex/prospecting/presence_seeding.py` `recut_from_bg_progress` rebuilds the presence map from creation's progress record. It reads the outcome LABELS the pre-registration (`data/prospecting/presence_preregistration.md`) names: a MISS, a HIT or an EXCLUDED non-look. It refuses any other label rather than guessing. On 2026-10-08, `adaptive_apex/research/holdout_discipline.py` (addendum 649) began writing `holdout discipline: <DECISION>` for a cell it would not judge again. The recut has refused that label on every fabric cycle since. `data/prospecting/presence_records.json` was last written 2026-10-08 14:41, and the bucket odds and the coverage quota have read a frozen map for 21 days.

**The gap (R3, named before the build):** the pre-registered vocabulary has no reading for a refusal to look again. Today the whole map stops: the refusal is correct per row and fatal for the store. What the build does beyond the check: it records the change as a dated phase re-ruling in the pre-registration, counted once in the KC4 pool, and it rewrites the map from the source.

## 1. Sources, graded

| Grade | Source | What it says (read) | Used for |
|---|---|---|---|
| A | CONSORT 2010 statement, item 6b (Schulz, Altman, Moher; BMJ 2010;340:c332) | report "any changes to trial outcomes after the trial commenced, with reasons" | a change after records exist is allowed only declared, dated and reasoned, so it is a dated section and never a code edit alone |
| A | Nosek, Ebersole, DeHaven, Mellor, "The preregistration revolution" (PNAS 2018;115(11):2600) | deviations from a preregistration are expected and must be reported transparently; the plan's value is that changes are VISIBLE | the fourth dated section, beside the three before it |
| A | the estate's own rule, `data/prospecting/presence_preregistration.md` lines 3-5 | "Changing any criterion after a record exists is a phase re-ruling, KC4-countable (R-CL-17)" | the trial `PHASE-RERULING-PRESENCE-2026-10-29` of type `phase re-ruling` in the KC4 pool |
| A | Chan, Hróbjartsson, Haahr, Gøtzsche, Altman, "Empirical evidence for selective reporting of outcomes in randomized trials" (JAMA 2004;291(20):2457) | 62% of trials had at least one primary outcome changed, introduced or omitted; changed outcomes favour significant results | **COUNTER-SOURCE**: a definition changed after the data exist is a known route to bias |

**Reconciling the counter-source.** Chan et al.'s harm is a change chosen by the RESULT it produces. Two things make this change different. First, the class was decided by what the row MEANS. A `holdout discipline:` row is written when the judge refuses to read a held-out window again (`scripts/loop_background.py`, the `mark(cell, f"holdout discipline: {_hd.decision}")` call), so it asks no presence question. Second, the measurement below shows the change moves no count the map already held. Option (A), counting the refusal as a hit, is the change Chan et al. warn about: it would add up to 405 hits on cells already counted. Option (B) adds as many misses. Hussain ruled (C).

**What each source leg contributes.** The code shows the refusal and where it is raised. The vault row (CL-459) and addendum 1000 say what was intended: a refusal is not a look. The research says a post-hoc change is admissible only declared and counted, and is dangerous when it moves the measured quantity.

## 2. Own measurement (D, derived from data on this machine)

Read 2026-10-29 from `data/loop_state/bg_progress.jsonl` as LABELS only (P-R35). Re-run in the session scratchpad before and after the recut:

- The frozen map carries the snapshot `sha256:0f083ffb3c977555`. That is the hash of the source's first 227,419 lines, and the recut over them reproduces the frozen map EXACTLY: 7,478 of 7,478 (family, instrument) records, attempts and hits equal.
- After them: 405 `holdout discipline:` rows (`FAIL_OF_RECORD_STANDS`, first on 2026-10-07 for `USDJPY.FOREX|value|@4h`; `UNDECIDABLE`; `PASS_STANDS`). No other label the vocabulary does not name occurs in a row the recut reads. The `vendor-blocked` rows carry no family field and are skipped by the recut's existing cell rule.
- The recut with the exclusion, run 2026-10-29 and saved: 7,535 recut records plus 12 documented, which equals the frozen map plus the later rows' `screen:`, `judged:` and `pilot:` outcomes, exactly.

**Why no Monte Carlo.** Nothing here is sampled or estimated: the recut is a deterministic count over one store, and the check is equality over the WHOLE store, not a draw from it. A simulation would resample a quantity that has no sampling error.

## 3. Break test

- **Plant** (`tests/test_presence_seeding.py` `test_plant_a_holdout_discipline_row_changes_no_count`): every member of `holdout_discipline.DECISIONS` is planted on three cells, and the counts equal the unplanted ledger's. A cell with only refusals gets no record. It is RED on HEAD's vocabulary (`SeedingMisuse` on `holdout discipline: FIRST_READ`) and GREEN on the new one.
- **Twin** (`test_twin_the_exclusion_is_that_prefix_only_and_the_vocabulary_still_refuses`): `holdout review: PASS_STANDS`, `holdout discipline PASS` (no colon) and a capitalised spelling are still refused. Exactly one prefix moved. It is GREEN on both vocabularies.
- **Reused holdout, hindsight labels, small N, uncounted trials, cost:** none applies to a label rule. The trial count is honoured (one `phase re-ruling` trial, registered before the recut and resolved after). No settled ruling is re-opened; this is addendum 1000's own. No duplicate module: the map has one writer, the fabric's `_presence`, and this rewrite used the same two functions in the same order.

## 4. Limits

- The standing loops run a RELEASE. Until a release carrying this module is adopted, the fabric's hourly refresh keeps raising and keeps writing its `presence_refresh_error` row. It does not overwrite the map, which saves only on success, so the map written here stands until the next successful refresh.
- A later new outcome kind will refuse again. That is the pre-registration's rule, and it stays.
- No reader yet turns the fabric's own `presence_refresh_error` row into a named cause. For 21 days the health estate graded the map's AGE and never said why. That is proposed with this build as a separate row.

**Agreement:** the three legs agree. The A sources admit a post-hoc change only declared, dated and counted, and warn against one that moves the measured quantity. The code and the ruling class the row as a non-look. The D measurement shows the rebuilt map is exactly the frozen map plus the real looks since, so no count the estate already held moved. The counter-source's danger is real for options (A) and (B) and absent for (C).
