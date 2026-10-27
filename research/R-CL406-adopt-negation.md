# R-CL406: one negation reader for the adopt authority, and a test that stops failing at random (F109, CL-406 and CL-407)

Session adaptive-apex-oneclick-prod-c5, 2026-10-27. F109-ADOPT-AUTHORITY, rows CL-406 and CL-407, both logged by
prod-8a through the door on 2026-10-26 (addendum 919's LEFTOVERS).

## 1. Route (R4), and what station 1 changed

**CL-406's claim, with its file and quote.** `adaptive_apex/governance/adopt_authority.py` `_affirmed`:
`any(not _NEG.search(seg[max(0, v.start() - 30):v.end()]) for v in _VERB.finditer(seg))`, with
`_NEG = re.compile(r"\b(?:none|not|never|nothing|no)\b[^;.]{0,20}?\b(?:ruled|ratified)\s+by\s+Hussain\b", re.I)`.
The row's figure: on the CL-394 gate's held-out set, this guard reads RULED on 1,507 of 3,000 negatives.

- **Step 1, our own data: the row's harm does not hold at HEAD, and its figure measures the wrong path.** The 1,507 is
  `_NEG` ALONE over raw segments (the gate's `F109` arm). The adopt does not run `_NEG` alone: `addendum_rulings` takes
  its segments from `ruling_record.ruled_segments`, which since 55056fa applies the clause reader
  (`is_ruled_segment`), and only THEN applies `_affirmed`. The composed path is the CL-394 gate's `UNION` arm: **0 false
  RULED on T and H, and 1,523 false REFUSALS on H against the clause reader's 600.** So the false-authorise direction
  the row names was already closed by CL-394; what remains is (a) a second reader of one question, and (b) that reader
  only ever adds refusals of real rulings.
- **Step 1, the committed ledger** (HEAD 6f199556, `git show`, measured by the scratch script and by the gate's I4):
  of 140 RULINGS segments the clause reader accepts, `_NEG` refuses **0**. Across every ruled-by verb in every block,
  `_NEG` and the clause reader disagree on **one**: 888's "RULINGS: none asked — CL-367 was RULED by Hussain", which the
  clause reader's leading-none rule already refuses at segment level. `ruled_index` with and without `_affirmed`: the
  same 96 ids and the same 131 addenda, with no newest ruling moved. **Removing it moves no live reading.**
- **Step 2, the docstring.** The module docstring promises that "struck text, a negated verb ... never resolve". That
  stays true with `_NEG` gone, because the clause reader and `addendum_blocks`' strike removal carry it.
- **Step 4, the consumers.** `resolve` (called by `tools/release.py adopt` and `rollback`) and the nightly
  `adaptive_apex/health/release_authority.py`. Both read through `ruled_index`, so I4 covers both.
- **Clause (a).** Two owners answered one question and disagreed. The disagreement is the finding.

**CL-407's claim, with its file and quote.** `tests/test_adopt_authority.py`
`test_a_commit_prefix_binds_as_well_as_the_release_id` builds its near-miss as `text.replace(sha[:9], "f" + sha[1:9])`.
The fixture commit's hash depends on the time it is made. When it begins with f, the near-miss IS the prefix, and
`resolve` reads AUTHORISED. prod-8a's record under addendum 919: one failure in ten runs, fixture hash `fa34991`.
Confirmed here without git by the parametrised plant (section 5).

## 2. Gap (R3)

- **CL-406.** Missing: ONE owner of "is this ruled-by verb negated?" for the adopt. Today two readers answer it and an
  AND joins them, so the stricter reader's every scope error becomes a refused real ruling, and any future change to
  the clause reader would be silently overridden in the adopt.
  What the mechanism does that the check does not require: it removes the adopt's own copy of the question, so the
  CL-394 reader's measured behaviour, including its named residual LIMIT, is exactly the adopt's. It also pins, through
  `resolve` itself, the NOTE route, which the CL-394 gate never drove through the adopt.
- **CL-407.** Missing: a near-miss that is a near-miss for every input. Today the test is right fifteen times in sixteen.

## 3. Sources, graded

| Grade | Source | What it says | What it shapes |
|---|---|---|---|
| A | Knight & Leveson 1986, *IEEE TSE* 12(1):96-109 (abstract quoted from the paper; one replication seen, a 2026 coding-agent study, arXiv 2606.20158, 429 coincident failures against ~115 expected, CITED AND NOT QUOTED) | "the number of tests in which more than one program failed was substantially more than expected"; the reliability gain of N versions rests on "the assumption that programs that have been developed independently will fail independently" | a second regex reader of the same text is not an independent check. Its errors (scope) are the first reader's kind, so it buys no diversity |
| A | Juergens, Deissenboeck, Hummel & Wagner 2009, *ICSE* 485-495 | "nearly every second unintentionally inconsistent change to a clone leads to a fault" | two readers of one question will drift apart. The adopt's `_NEG` already had (CL-394 changed one copy) |
| A | Kapser & Godfrey 2008, *Empirical Software Engineering* 13(6) | **Argues the other way.** "as many as 71% of the clones could be considered to have a positive impact on the maintainability", but "the results of the case study identify a set of patterns that are most often harmful, namely verbatim snippets and parameterized code" | a duplicate CAN be sound design (replicate-and-specialize). Tested in section 4: the adopt's copy specializes nothing, because it catches no case the clause reader misses |
| A | Luo, Hariri, Eloussi & Marinov 2014, *FSE* 643-653 (201 flaky-test fixes in 51 projects, quoted from the paper; later studies build on its categories, CITED AND NOT QUOTED here) | Randomness: tests flaky because they "use a random number generator without accounting for all the possible values that may be generated. For example, one test fails only when a one-byte random number that is generated is exactly 0"; the fix is to "handle the boundary values that the random number can return" | CL-407 is this class exactly. The value is the hash's first digit, and the boundary value is f. Fix the construction, not the run |
| B | Google Testing Blog, "Flaky Tests at Google and How We Mitigate Them" (2016; practitioner, self-published, describing Google's own infrastructure) | **Argues the other way for CL-407:** mitigation by re-running. "Our rerun mechanism is only used for tests that are marked as flaky" | rejected for this row. A re-run hides a one-in-sixteen false failure and does not remove it, and here the cause is known and removable |

## 4. Break test of the CL-406 fix, and the scenarios the literature covers

Pre-registered before any code (`artifacts/mc_cl406_adopt_negation/preregistration.md`, SHA-1
f2e8bcd7c054457997074be5798a5b6969c64486). Gate `scripts/mc_cl406_adopt_negation.py`. D0 is HEAD's module compiled from
`git show`, and D1 is the working module, both read through `resolve` on blocks that name the release and carry a
quote. Seeds 20261027, 406 and 367, 300 worlds per class per seed, every case read with both tokens (the ruling id and
`ADD-N`). Simulated result, final run (`run_2026-10-27.json`): **GREEN, 5 of 5.**

| Set | D0 false authorised | D0 false refused | D1 false authorised | D1 false refused |
|---|---|---|---|---|
| T (CL-394 tuning) | 0 | 1,800 (`AFF_NOLONGER`) | 0 | 1,800 (`AFF_NOLONGER`) |
| H (CL-394 held-out) | 0 | 4,560 | 0 | 1,800 (`AFF_NEGCONTENT_COMMA` only) |
| NT (note heads, tuning) | 0 | 0 | 0 | 0 |
| NH (note heads, held-out) | 0 | 0 | 0 | 0 |

- T's 1,800 `AFF_NOLONGER` refusals, identical in both arms, are not negation: the template says "no longer provisional", and `is_partial` (applied after either reader) refuses the word "provisional". That is CL-413's mechanism, below.
- I2 holds: no case D0 authorises is refused by D1 (0 lost).
- I4 holds: the ledger index is unchanged.
- I5 holds: two runs are identical.
- A fresh seed (271828, 100 worlds) is GREEN.
- `--plant-open` (the clause reader blinded) is RED on I1 and I4. Its ledger arm shows `_NEG` would then have been the
  only thing refusing 644's R-F42-3: the duplicate was load-bearing BEFORE CL-394 and is not now.
- `--plant-head` (D1 := D0) is RED on I3.

**What the literature's scenarios add, checked rather than assumed.** van Es et al. 2022 (CL-394's contrary source)
put 15% of rule false positives in SPECULATION. NH carries three speculative heads (`would be CONFIRMED ... if asked`,
`awaiting being RULED`, `still OWED`) on the route CL-394's gate never drove through the adopt. All three are refused.
Kapser & Godfrey's "replicate and specialize" defence would need a case the copy catches and the original misses. On
the ledger there are 0, and in the simulation 0.

**The seven pre-adoption checks.**
- Reused holdout: H and NH were read only at the final run, and T was the CL-394 gate's own tuning set.
- Hindsight labels: the classes are the CL-394 pre-registration's plus four note classes fixed before the first run.
- Small N per cell: 1,800 cases per class.
- Uncounted trials: one design, D1. The alternative, keeping D0, is the arm it was compared against.
- Cost differences: none. No figure, venue or fee is read.
- A settled ruling re-opened: none. R-CL244/F109 option A (addendum 874) is unchanged; this reads the same rulings.
- An existing module duplicated: the fix REMOVES one.

**Found on the way, not this row:** `RR.is_partial`, applied by the adopt to the whole segment, refuses 10 RULINGS
segments on the committed ledger whose partial word sits in ANOTHER sentence ("None self-resolved." after 620's CL-26
ruling; 619's R-ECON-1; 622's R-CL-15). `ADD-620`, `ADD-622` and `ADD-623` therefore cannot authorise an adopt.
Fail-closed, a scope error of the same kind, and in `ruling_record`'s own partial reading (which the sitting's
`ledger_rules` shares). Logged through the door as **CL-413** (F35, K00:design, vault e97f75f, repo 4ca6cca), never this fold's diff.

**Agreement:** the three legs agree. The code shows the AND of two readers. The ledger (D, measured on our own stores)
shows the second reader adds nothing today. The simulation shows it only refuses real rulings. The A sources say a
same-kind copy buys no independence and drifts. The one contrary A source's defence needs a case the copy uniquely
catches, and none exists. For CL-407, Luo et al.'s randomness class is the mechanism, and the B source's re-run remedy
is rejected because the cause is removable.

## 5. CL-407: the fix and its plant

`_near_miss(prefix)` replaces the first hex digit with a DIFFERENT one (f, or e when it is f), so the near-miss can
never be a prefix of its own commit. `test_the_near_miss_is_never_a_prefix_of_its_commit_whatever_its_first_digit`
runs every first digit 0 to f with no git. The OLD construction (the plant) reads AUTHORISED exactly when the digit is
f, and the helper (the twin) reads UNBOUND on all sixteen. The original test function keeps its name and its
assertions and now uses the helper (edited by function identity). `tests/test_adopt_authority.py`: 38 collected and 38
passed before, 54 and 54 after.

## 6. Provisional, self-resolved

**R-CL406-1** (PROVISIONAL, break-tested, IN FORCE AWAITING PRESENTATION, sent to amos-assistant): the adopt
authority's negation reading is the clause reader's alone. Removing a refusal can only widen what authorises an adopt.
The measured widening is 0 on the ledger and 2,760 held-out real rulings regained, with 0 negatives admitted on either
route. One-word revert: restore `_affirmed` in `addendum_rulings` (the regex is pinned verbatim in
`tests/test_cl406_adopt_negation.py`). No HALT class: no money, venue order, universe, amendment, append-only rewrite,
external send, new decision number or mechanical cross-record edit.
