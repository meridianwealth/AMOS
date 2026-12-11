# R-CL1155 — the presence recut's outcome vocabulary, and the fourth outage it should not have

Session A13, worktree wt-A13, F10-LOOP-COST-INPUT / CL-1155, 2026-12-10.
Ruling reading: **R-CL1155-1** — how the presence map counts the creation
outcome kinds no dated section of `data/prospecting/presence_preregistration.md`
names. By that file's own rule, ruled in ledger addendum 1000 (*"changing a
criterion after a record exists is a phase re-ruling, Hussain's"*), this is
his; it is self-resolved PROVISIONALLY here and sent to amos-assistant.

**Four-step: step 3 of 4**

## 0. The claim, routed (R4)

**Claim.** `adaptive_apex/prospecting/presence_seeding.py`, `recut_from_bg_progress`:
*"raise SeedingMisuse(f"unrecognised outcome {outcome!r} — the pre-registration
enumerates the vocabulary; a new outcome kind is a re-registration, never a
silent guess")"*. `scripts/loop_fabric.py` `_presence` catches it: *"except
Exception as exc:  # refresh failure is loud, never fatal"* and writes
`presence_refresh_error` on the cycle's row.

- Step 1 (our data) answered it: the live `data/prospecting/loop_progress.jsonl`
  newest rows (2026-12-10) read *"presence_refresh_error": "SeedingMisuse:
  unrecognised outcome 'no completed round trip in the development span: no
  pilot window can count one (F198)'"*; `presence_records.json` last modified
  2026-12-08 16:45.
- Step 2 (the failing thing's docstring) says the refusal is DESIGNED: the
  module refuses rather than guesses. So the defect is not the refusal.
- Step 6 (the ledger): addendum 1000 LEFTOVERS: *"a later new outcome kind will
  refuse again by design — `LIMIT — the refusal is the pre-registration's rule
  and stays, and the fabric's error row is the signal`"*. **Clause (a), a
  contradiction between two owners, is the finding:** the ledger names the
  error row as the signal, and the audit (R16, W08.02, on this row) measured
  that *"presence_refresh_error's only reference outside tests is its writer"*
  — the signal has no reader. And addendum 1302 (CL-839) added
  `cost abstain (R6 NOT SURE)` to the exclusions with *"RULINGS: none asked"*,
  while addendum 1000 says a vocabulary change is a phase re-ruling.

## Step 1 — every option broken ALONE on our stores

Measured 2026-12-10 on the live tree's `data/loop_state/bg_progress.jsonl`
(537,282 rows) against the frozen `data/prospecting/presence_records.json`
(2026-12-08 16:45), by `research/measure_cl1155_options.py`, outcome LABELS
only (P-R35). Derived from data.

**Two unnamed kinds are on the store, not one.** The register row names F198's;
the recut stops at the first unnamed row, so the second was hidden behind it:

| kind | rows | records | first row |
|---|---|---|---|
| `screen refused before the look: ...` (F08 / CL-22, CL-76) | 57 | 49 | 533,804, 2026-12-08T22:25Z, FANG.US\|short_term_reversal\|@15m |
| `no completed round trip in the development span ...` (F198) | 25 | 12 | 533,328, 2026-12-08T16:53Z, MU.US\|dead_cat\|@15m |

The writer (`mark()` in `scripts/loop_background.py`, the store's one writer)
can write three more cell kinds no section names, with 0 rows today:
`screen refused: ...` (the screen's own development-span refusal),
`hunt-config: N trips/yr over the cap`, `frozen: judge skipped (health freeze board)`.

Per kind, four options:

- **(A) attempt and hit.** 61 records move; 6 records exist only because of an
  unnamed row; 9 records flip absent to PRESENT. Breaks: every one of these rows
  is written BEFORE the screen looks (the F198 refusal before the toll gate,
  the screen-refused-before-the-look refusal before a trial is opened), so a
  hit is presence nobody observed — the laundering P-R35 bans.
- **(B) attempt and miss.** 61 records move; 6 exist only because of an unnamed
  row; 0 flips. Breaks: a miss is the screen ANSWERING "absent"; these rows are
  the screen not asked. It pushes the fabric away from 49 + 12 records on
  answers that do not exist.
- **(C) excluded.** 8,709 records against the frozen 8,705: 0 lost, 0 whose
  attempts or hits went down; the difference is the real `screen:`, `judged:`
  and `pilot:` rows written since 2026-12-08. Breaks: nothing on today's rows.
  Its risk is a FUTURE kind that is written after the screen said yes
  (`frozen: judge skipped` is one: the screen and pilot passed before the
  freeze board stopped the judge), where exclusion loses a hit. Exclusion can
  never manufacture presence, the pre-registration's own stated reason for its
  first exclusions.
- **(D) refuse (today).** The recut raises on every fabric cycle; the map has
  been frozen since 2026-12-08 16:45 (50 failed cycles by 2026-12-10, measured
  on `data/prospecting/loop_progress.jsonl`). Breaks: the fabric's odds and
  targeting learn nothing from creation; the third outage of this mechanism
  (CL-459: weeks 41-45; CL-839 pre-empted; CL-1155).

And for the MECHANISM, three options, each broken alone:

- **(M1) a contract at the writer**: a test that every cell outcome `mark()`
  can write classifies. Breaks: an outcome whose text is built at run time
  cannot be read statically; measured, all 13 `mark(cell, ...)` calls start
  with a literal prefix today (6 instrument-level `mark(iv_key, ...)` calls
  carry no "|" and the recut skips them).
- **(M2) quarantine at run time**: the recut counts an unknown kind as excluded
  and reports it. Breaks: it re-opens addendum 1000's ruled *"refusing rather
  than guessing"*, and on `frozen: judge skipped` it would silently drop hits.
- **(M3) a reader for the signal**: a health receipt that reads the fabric's
  `presence_refresh_error`. Breaks alone: it shortens an outage, it does not
  prevent one; on the live tree today it reads RED, "FAILED on the last 50
  cycle(s), since the cycle of 2026-12-08".

## Step 2 — sources, fetched and quoted from full text

Fetched 2026-12-10 by a research-leg agent; grades on addendum 411's scale.
None of them speaks to a new label INSIDE a counted classification, which is
our case; each is scoped below.

| # | Source | Grade | Verbatim | Bears on |
|---|---|---|---|---|
| S1 | Thomson & Schinazi, RFC 9413 "Maintaining Robust Protocols" (IAB, June 2023), https://www.rfc-editor.org/rfc/rfc9413.html | A by analogy (IETF/IAB consensus review; not an empirical study, nothing sold) | §4.2: "Tolerating unexpected input instead conceals problems, making it harder, if not impossible, to fix them later." §2.2: "relying on implementations to consistently handle unexpected input is not a good strategy for extensibility." | against M2 (run-time tolerance); new values only through a declared extension route, which is the dated section |
| S2 | Postel, RFC 761 §2.10 (1980), https://www.rfc-editor.org/rfc/rfc761.html; Braden (ed.), RFC 1122 §1.2.2 (1989), https://www.rfc-editor.org/rfc/rfc1122.html | A by analogy (IETF standards) — **the source that argues the other way** | RFC 761: "be conservative in what you do, be liberal in what you accept from others." RFC 1122: "the software must not break when a fifth code shows up." | for M2: keep running on an unnamed code. Scope: packet interoperability on hostile networks, where the receiver does not COUNT the code |
| S3 | Robinson, "Consumer-Driven Contracts: A Service Evolution Pattern" (martinfowler.com, 2006), https://martinfowler.com/articles/consumerDrivenContracts.html | B — practitioner text on the site of Thoughtworks' chief scientist; Thoughtworks sells consulting; nothing measured | "By going a little further and introducing unit tests that assert each expectation, we can ensure that contracts are described and enforced in a repeatable, automated fashion with each build." | for M1: the consumer's expectation run as a test against the producer, at build time |
| S4 | Fowler, "TolerantReader" (bliki, 2011), https://martinfowler.com/bliki/TolerantReader.html | B — same seller as S3; close to C | "only take the elements you need, ignore anything you don't." | for M2, but only for elements the reader does not use; our recut USES the outcome |
| — | Lakens (2024) "When and how to deviate from a preregistration", Collabra: Psychology 10(1) | abstract-only, NOT USED (HTTP 403 on every copy) | — | — |
| — | Nosek et al. (2018) "The preregistration revolution", PNAS 115(11) | abstract-only, NOT USED (403, reCAPTCHA, no text extract) | — | — |

**Read against our case.** S2 is the opposing view and it does not survive
the scope: Postel's receiver forwards or ignores an unknown code, while the
recut must put each row in a count, and any guess moves a count (Step 1: A and
B each move 61 records). S1 holds that intolerance is right where the
specification is silent and that new values come through a declared
extension; the pre-registration's dated section is that extension. S3 moves
the failure from run time to build time, which is M1. Decided on S1, shaped
by S3; S2 and S4 recorded and not leaned on for a counted field.

## Step 3 — refined options and the recommendation

**Recommendation: option (C), EXCLUDED, for all five unnamed cell kinds,
written as the pre-registration's FIFTH dated section; mechanism M1 + M3;
M2 rejected.**

- **Why C.** Each of the five is written where the screen did not look
  (F198's no-round-trip and the trips-a-year cap before the toll gate; the
  screen's two refusals before a look), or, for `frozen: judge skipped`, where
  the freeze board stopped the judge and the cell is asked again once the
  freeze clears. Exclusion is the pre-registration's own stated rule for a
  non-look (*"Excluding them from the denominator is conservative: they can
  never manufacture presence"*), it is addendum 1000's reading of the holdout
  refusals, and on today's store it loses no record and lowers no count
  (Step 1). A and B each put an answer the screen never gave into 61 records.
- **Refinement from Step 1.** `frozen: judge skipped` is the one kind written
  AFTER the screen said yes, so C can lose a hit there while a freeze lasts.
  It is kept in C rather than A because a hit counted at the freeze would be
  counted again when the cell is judged after it; the gate (Step 4) bounds
  the loss by the freeze rate. 0 such rows on the store today.
- **Why M1 + M3, not M2.** S1 (RFC 9413 §4.2) and addendum 1000 both reject
  silent tolerance of an unnamed value; S3 moves the failure to the build
  that adds the kind. M1 makes the next new kind fail its own build's tests;
  M3 makes any kind M1 cannot read (an outcome built at run time) RED on the
  nightly the same day instead of a field nobody reads. Neither changes a
  criterion.
- **The record's contradiction, carried to the ruling.** Addendum 1302
  (CL-839) added `cost abstain (R6 NOT SURE)` with *"RULINGS: none asked"*;
  addendum 1000 makes a vocabulary change a phase re-ruling. This ask treats
  the change as the re-ruling it is and asks Hussain to rule the fifth
  section, which also covers CL-839's kind after the fact.
- **What waits.** The live act: the code reaches the fabric only when a
  release carrying it is adopted. Until then the map stays frozen.

## Pre-registration (step 4), committed before the gate exists

**Gate:** `scripts/mc_cl1155_presence_vocab.py` (written after this commit and
committed alone). **What it tests:** the READING (options A, B, C for the
unnamed kinds), not the build; it imports no module of the build.

**World (chosen a priori):** 400 (family, instrument) records, 30% truly
present, 6 rows each; a row is an ex-ante unnamed refusal with q_ex 0.15;
otherwise the screen looks with hit 0.80 if present and false hit 0.05 if not;
a "yes" is written as `frozen: judge skipped` with q_frozen 0.05, else as a
`judged:` or `pilot:` row. TRUTH is the pre-registration's own count over the
looks taken: attempt = a look, hit = the screen said yes.

**Invariants and pass criteria, fixed now:**
- I1: under C, every record with no frozen row equals truth exactly.
- I2: under A, at least one record absent in truth reads present.
- I3: under B, the mean per-record hit rate is below truth's.
- I4: under C, hits lost over truth's hits <= 0.075 (the freeze rate 0.05
  times 1.5, a priori sampling margin).

**Plants, each must turn its invariant RED:** `--plant-exante-as-hit` (I1),
`--plant-no-exante` (I2), `--plant-frozen-heavy` (I4, q_frozen 0.30).
**Seeds:** fixed 20261210 and 20261211; fresh 777001 (chosen now).
**Decision rule:** C is SUPPORTED if I1-I4 are GREEN on the fixed and the
fresh seed and each plant turns its own invariant RED; otherwise the
recommendation is restated or withdrawn in the results.
**Materiality:** a record differing from truth is a wrong count on the
fabric's map; I4's bound states the most hits C may cost.

## Results (step 4), against the pre-registration at 27a9e74b

Gate `scripts/mc_cl1155_presence_vocab.py` as committed alone at c77ed791,
run 2026-12-10, unedited since. Simulation (grade D, our own).

| run | I1 records off | I2 made present (A) | I3 hit rate truth / B | I4 loss (C) | verdict |
|---|---|---|---|---|---|
| fixed 20261210 | 0 | 180 | 0.2287 / 0.1792 | 0.0487 | all GREEN |
| fixed 20261211 | 0 | 123 | 0.2956 / 0.2313 | 0.0625 | all GREEN |
| fresh 777001 | 0 | 139 | 0.2798 / 0.2267 | 0.0653 | all GREEN |
| --plant-exante-as-hit | 270 / 230 | — | — | — | I1 RED only |
| --plant-no-exante | 0 | 0 / 0 | — | — | I2 RED only |
| --plant-frozen-heavy | 0 | — | — | 0.3063 / 0.278 | I4 RED only |

**Decision rule met: option C SUPPORTED.** C reproduces truth exactly on
every record with no post-screen row; A manufactures presence on 123-180 of
400 records; B pulls the hit rate down by 0.05-0.07. C's cost is the
post-screen kind alone, and it tracks the freeze rate (0.049-0.065 against
q_frozen 0.05), inside the pre-registered 0.075.

**What the simulation adds beyond Step 1's full count of the live store.**
Step 1 measured that C changes no record on today's rows, but the store has
no truth to compare against, and no `frozen:` row. The gate supplies both: a
known truth, and the size of C's one weakness.

**Limits, stated.** The world is a priori, not fitted. I3 stayed GREEN under
`--plant-no-exante` because B also counts frozen rows as misses; I3 had no
plant of its own in the pre-registration. I4's margin is close on the fresh
seed (0.0653 of 0.075), as expected when the loss IS the freeze rate.

**Simulation leg:** scripts/mc_cl1155_presence_vocab.py
**Simulation leg (planted run):** tests/test_cl1155_presence_vocabulary.py

**Agreement:** the three legs agree. The store (Step 1: C loses no record and lowers no count; A and B move 61), the sources (S1 against run-time tolerance, S3 for a build-time contract) and the gate (C equals truth; A and B do not) all point to C with M1 + M3. They disagree in one place. S2 (Postel) would keep the recut running on an unnamed kind. That reading is rejected for a counted field, and the disagreement is recorded rather than resolved by the gate.

*Dated note, 2026-12-10 (session A13), on the re-fetch record:* `tools/refetch_check.py` returned SUMMARY-ONLY for S1-S4, because its fetcher saw each quote only through a model summary. Each quote was then checked against the source's raw bytes: `curl` of rfc9413.txt, rfc761.txt, rfc1122.txt and the two martinfowler.com pages, whitespace collapsed, and an exact `grep -F` on the quoted sentence. All six quotes in the Step 2 table are present verbatim. RFC 1122's sentence reads in full "...the software must not break when a fifth code shows up". The checker's record is committed as it ran, unedited.

*Dated note, 2026-12-10 (session A13): the Step 2 sources indexed grade-first, for `tools/r24_conformance.py`, which reads a grade only in a table's first column. No source, grade or quote changes.*

| Grade | Source | Step 2 row |
|---|---|---|
| A | RFC 9413 (by analogy: IETF/IAB consensus review) | S1 |
| A | RFC 761 / RFC 1122 (by analogy: IETF standards), the opposing view | S2 |
| B | Robinson 2006, Thoughtworks consulting | S3 |
| B | Fowler 2011, Thoughtworks consulting | S4 |

## Break-test record (FIX_DRILL step 14, the lens record)

### Break test F10-LOOP-COST-INPUT#1
*2026-12-11, session A13, at c519092d (live store data/loop_state/bg_progress.jsonl, 538,678 outcome rows). Scripts committed beside this note.*
- attack the check's own claim :: `py -3.14 research/cl1155_bt/bt_keys.py`: the claim is that every CELL outcome on the store classifies; 18,200 rows classify None, all instrument-level (key without a bar, skipped by the recut), 0 at cell level. The claim holds on today's store.
- include files I did not write :: `py -3.14 -m pytest tests/test_presence_seeding.py tests/test_presence_records.py -q`: 16 passed, 1 deselected, on the fabric's own tests (d580002e, not mine).
- vary the world size :: `py -3.14 research/cl1155_bt/bt_cl1155.py`: the recut on today's larger store gives 8,712 records (8,709 at the build), no raise; hit 15,928, miss 6,960, excluded 497,590.
- try the obvious fix and show it is wrong :: `py -3.14 research/cl1155_bt/bt_old_and_obvious.py OLD`: defaulting an unnamed kind to EXCLUDED would silently drop 7,376 of 15,928 cell hits if one hit prefix (judged:) were renamed; the strict refusal plus the writer contract fails the build instead.
- run it where I did not write the tests :: `research/cl1155_bt/bt_cl1155.py` run on the LIVE tree's store, not on a test fixture; same result as item 3.
- reproduce on the unchanged code first :: `git show 1973bd47^:adaptive_apex/prospecting/presence_seeding.py` loaded by `research/cl1155_bt/bt_old_and_obvious.py`: the pre-build recut on today's store still raises SeedingMisuse on the F198 outcome.
- walk it on the AST, not on a string :: adaptive_apex/prospecting/presence_seeding.py:128 `writer_outcome_prefixes`: 20 mark() calls in scripts/loop_background.py, one with a run-time prefix (line 6046, key iv_key, instrument-level, so outside the contract by design) and 0 attribute-style .mark( calls. LIMIT: the walk sees only a bare-name call named mark; a writer that renames or aliases it is not seen.
