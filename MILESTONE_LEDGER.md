# MILESTONE_LEDGER.md

Append-only record of every Stage-1 milestone's verification report, in the
order completed. Same discipline as `STRATEGY_HISTORY.md`: entries are
appended and corrected in place if genuinely wrong; **never rewritten
wholesale, never deleted.** This file is the single source of truth for
"where does the build actually stand" — a new session reads it from the
bottom up before touching any code, per `MASTER_PROMPT_Stage1_Build_Execution.md`.

Each entry follows the fixed template from that master prompt. Do not deviate
from the template's fields — a missing field is a signal the milestone wasn't
actually finished, not a formatting choice.

Status values, exactly one per entry:
- **READY FOR NEXT MILESTONE** — new tests pass, full suite at 100%, no open
  blocking questions.
- **BLOCKED** — something in "Open questions raised for the person" must be
  resolved before the next milestone starts. The next session reads this and
  does not proceed past it.

Governing plan: `AMOS_Stage1_Milestone_Plan.md`.
Governing execution rules: `MASTER_PROMPT_Stage1_Build_Execution.md`.

---

## Entries begin below. Append only.

<!--
Copy this block for every new entry. Fill in every field before appending —
do not leave a field blank; write "none" explicitly where that's the honest
answer.

## Milestone [number] — [name]
Date: [date]

Baseline suite (before this milestone): [N/N passed]
Final suite (after this milestone):     [M/M passed]
New tests added:
  - [test file::test name] — [one line: what it checks]

Files touched:
  - [path] — [one line: what changed]

Scenario codes named in this milestone's Definition of Done:
  - [code]: [CLOSED and harness-verified / code fix in place but not yet
    scenario-harness-verified, pending M__ / not applicable at current scope,
    reason: ...]

Deviations from the plan:
  - [none, or describe]

Open questions raised for the person:
  - [none, or list]

Status: [READY FOR NEXT MILESTONE / BLOCKED]
-->

## Milestone 0 — Universe and correlation measurement
Date: 2026-07-28

Baseline suite (before this milestone): 82/82 passed
Final suite (after this milestone):     82/82 passed
New tests added:
  - none — this milestone runs `stage0/universe_measurement.py` standalone,
    diagnostic only, per its own README mapping ("run standalone, not
    ported into Apex"); no Apex code changed.

Files touched:
  - MILESTONE_LEDGER.md — this entry.
  - AMOS-vault/05-build/milestone-notes/M00-notes.md — full measurement
    output, decisions, and caveats (vault, not this repo).

Scenario codes named in this milestone's Definition of Done:
  - none — no scenario in the 176-set covers this per the plan (§46.9's
    data-history minimums are the closest analogue). Substitute criterion
    met: written effective-breadth figures and Sharpe/years tables,
    reported for both the full sample and the worst stress window, for
    both the ring-fence and placeholder-universe runs. See M00-notes.md
    for full figures; headline: ring-fence (BTC-USD alone, real daily
    history, 2017-08-17→2026-05-31, ≈8.8y — corrected from an earlier
    ≈12.6y, which divided by 252 trading days/year instead of crypto's
    365) has effective breadth structurally forced to 1.00 (n=1),
    years-to-evidence 67.7/30.1/10.8/4.2 at single-stream Sharpe
    0.2/0.3/0.5/0.8 (unaffected by the years-of-history correction — that
    formula doesn't depend on it). Existing history is sufficient only at
    single-stream Sharpe ≥ 0.55. Full-prequalified-universe placeholder
    (8-instrument synthetic set in `adaptive_apex/data/markets/`) measures
    ρ̄=0.002, effective breadth 7.89/8, years-to-evidence 8.6/3.8/1.4/0.5
    at the same Sharpe assumptions — but is synthetic, independently-
    generated data, not evidence about Apex's real universe.
    By-asset-class: not applicable at current scope (n=1 per class),
    recorded as such.

Deviations from the plan:
  - The plan describes three runs against what reads as one shared
    dataset. In practice only one real price series exists (BTC-USD,
    `data/BTCUSDT_1d_full.csv`, cross-checked against
    `BTC_DATA/BTCUSDT-1d-2020-06.zip` and confirmed matching); the
    multi-instrument data (`adaptive_apex/data/markets/*.jsonl`) is a
    synthetic 5-minute-bar fixture over 90 days, not a second real
    dataset. Both "full universe" and "by asset class" are placeholders in
    a stronger sense than the plan states — no real multi-instrument data
    exists yet, not just "not yet scoped." Reported honestly as such
    rather than treated as if it were real evidence.
  - Found, incidentally, that `BTC_DATA/BTCUSDT-1d-2025-11.zip` is missing
    (only its `.CHECKSUM` is present), producing a 31-day gap in the
    consolidated daily series. Not corrected — outside this milestone's
    read-only scope; flagged in M00-notes.md for whoever maintains
    `BTC_DATA/`.

Open questions raised for the person:
  - none — this milestone is diagnostic, not a governance/operator
    decision point.

Status: READY FOR NEXT MILESTONE
