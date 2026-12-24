# R-CL1658 — the release build prints NEW failures without the outcome the comparison recorded

Session A8, F352-RELEASE-GATE-KEPT-KINDS hand #2, 2026-12-24. Row CL-1658 (logged by A5 through the door;
FAULT_CLASS K05). Owner eng, no ruling (the row's own `needs_ruling: no`).

## Route (R4, in order; the claim with its FILE and QUOTE)

The claim: `tools/release.py` `cmd_build` prints
`f"...; NEW failures: {g['new_failures'] or 'none'}"` (line 525 at d7ebd8760), and `_gate_body` builds
`new = [x["item"] for x in compared["regressions"]]` — names only — while
`adaptive_apex/governance/suite_compare.py` records each regression as
`{"item": k, "candidate": now, ...}` with `now = cand.get(k, MISSING)`.

1. Own cached data: RELEASE.json of r20261223-7f9cd1f (below) — the stamp carries the outcome in
   `gate.comparison.regressions[].candidate` and drops it from `gate.new_failures`. Answers the claim: true.
2. The failing thing's docstring: `gate` says "no new test failure since the last release"; it does not
   say a missing test is a failure, `suite_compare`'s module docstring does ("a test GREEN at base that
   SKIPPED or went MISSING at candidate was not ..." — counts as a regression, CL-370). So the COUNT is by
   design; only the reason is dropped.
3. Provenance and scope: CL-370 (R-CL244-12) made a missing test count so a deleted test is never silent.
   Its scope is the verdict; it says nothing about the printed line. Not an explanation of the drop.
4. Consumer: the adopting human, through amos-assistant's relay of the build line. The row records the
   cost: a wrong count relayed on 2026-12-23.
Answered at step 4: a two-owner contradiction (clause (a)) — the comparison knows the outcome, the
printed and stamped list does not.

## Differential

- G1 (taken): the print and the stamped list drop an outcome the comparison already holds. Evidence:
  the stamp has it under `comparison.regressions`, not in `new_failures`.
- G2: the comparison itself should not count a removed test (re-open CL-370). Rejected: that is a settled
  ruling (R2, break-test item 6) and the row says the count is by design.
- G3: the comparison cannot tell a removed test from one that crashed unreported, so a tag "missing" is
  not enough for the reader. Taken INTO G1: the build also reads whether the candidate's own source still
  defines the test — the evidence that separates "removed/renamed" from "present but unreported".

## Gap (R3)

Missing: the build's verdict line and stamp carry no per-name outcome, and nothing says whether a
`missing` test is still in the candidate's source. Today, in its absence, a reader sees N names and must
open RELEASE.json (and the commit history) to tell a deletion from a regression.

What the mechanism does that the check does not require: it separates `missing` into **gone from source**
and **still in source** (the latter is the dangerous case: a test that exists and did not report), stamps a
tally by outcome on RELEASE.json for any later reader, and prints an untagged older stamp as untagged
rather than inventing a tag.

## Classification (drill step 6)

Display and stamp only: no money, order, universe, compliance, amendment, append-only rewrite, external
send, or new number in a decision path. `status` and `new_failures` are unchanged (twin test). Eng.

## Pre-mortem — "this was built and failed within a month: why?"

- A reader takes "gone from source" as "deliberate". Guard: the line says it still counts (CL-370) and to
  read the commit; the text never says "deliberate" (plant 2 asserts it).
- A parametrised or class-nested id is misread. Guard: the function name is taken after the last `::`
  with the `[...]` id stripped; plant 1 uses `TestKeep::test_still_here[a-1]`.
- A consumer of `new_failures` breaks on a new shape. Guard: the shape is untouched; new fields beside it.
- A test file renamed but the function kept elsewhere reads "gone from source" — correct for that node id.

## Measured on our stores (derived from data, read-only, 2026-12-24)

RELEASE.json of `C:/dev/AdaptiveApex/releases/r20261223-7f9cd1f`: gate FAIL, 10 NEW, regressions 6
`failed` + 4 `missing`. Run through the new `outcome_tagged` over that release's own source:
4 `missing (gone from source)` — exactly the four A5 named as removed or renamed on purpose
(a915cae0 CL-946, 5b803fce CL-1458 twice, d69aa54f CL-1367) — and 6 `failed`.
Record: `research/data/R-CL1658/real_stamp_r20261223-7f9cd1f.txt`.

## Research, graded

| Source | Grade | Finding |
|---|---|---|
| `adaptive_apex/governance/suite_compare.py` line 46 (`PASSED, FAILED, ERROR, SKIPPED, MISSING`) and line 152 (`now = cand.get(k, MISSING)`) | D (our code, read 2026-12-24) | "missing" is the comparison's word for a node with NO candidate result; it is not an outcome the test produced, so a removed test and one that crashed unreported both land on it. The source read is the only evidence that separates them |
| Argues the other way: CL-370's own reasoning (R-CL244-12, `tools/release.py` struck comment in `_gate_body`) | D (our record) | a stamped-names reading "could not see GREEN->SKIP, a missing test"; a deletion must never be silent — so the tag must not make a missing test LOOK harmless; kept: it still counts and the line says so |

Source awaited, unread by this session:

| Grade | Source | Status |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov 2014, "An empirical analysis of flaky tests", FSE, doi 10.1145/2635868.2635920 (scope: Java, 51 Apache projects, flaky failures, not missing tests) | NOT USED: not read in full by this session; A14 read it in full and quoted section 4 in research/R-CL1676-1-replay-population.md line 64 (a non-passing rerun "may be a real deterministic failure or might be still a flaky test"), which bears only by analogy |

**Graded leg: none read in full** (Luo 2014 is NOT USED above; no external source is needed for a printed tag).

No A source decides this display question directly (no external literature found or needed for a
printed tag); the decision rests on the D legs: carry the comparison's own word, never downgrade the count.

## Reconciliation

Code (what runs): the comparison records outcomes, the print drops them. Vault (what was ruled): CL-370
counts missing tests as new. Research (D, the comparison's own constants): a node with no candidate
result has no outcome of its own. They agree; the
disagreement was only between the two owners in the code (stale display, an unbuilt intent of CL-370's
"never silent").

## Simulation leg and agreement

**Simulation leg (planted run):** tests/test_cl1658_release_new_failure_outcomes.py

No figure, threshold or policy moves: no `mc_` gate owed (drill step 13 applies "where a figure,
threshold or policy moves"). The real-stamp replay above is the measurement leg.

**Agreement:** code, ruling and measurement agree that the count stands and the outcome must travel
with it; the one disagreement (a removed test vs. an unreported one, both "missing") is resolved by
reading the candidate's own source, and the line says that reading does not prove intent.

## Break-test before adopting (drill step 14)

Reused holdout, hindsight labels, small N, uncounted trials, cost differences: n/a (display, no
estimate). Settled ruling re-opened: none — CL-370's count is unchanged (twin). Module duplicated:
`tools/capability_inventory.py --check new_failures` (2026-12-24) matched `batch_close` (gate-level, not
test outcomes) and `tools/release.py` itself; `--check "missing test"` matched nothing. `suite_compare` owns
the outcome word; this reads it and adds the source check, duplicating nothing.

## Contract (drill step 11)

Quiet: the next release build's line names each NEW failure with its outcome. Unmoved: gate `status`,
`new_failures`, the stamp digest's inputs other than the two new fields. By: the next `release.py build`.

## Tests

`tests/test_cl1658_release_new_failure_outcomes.py`: 4 RED on HEAD d7ebd8760 + 2 twins green
(`research/data/R-CL1658/plants_on_head_d7ebd8760.txt`); all 6 green on the fix with
`test_suite_compare.py` and `test_adopt_authority.py` (`research/data/R-CL1658/plants_on_fix.txt`).
