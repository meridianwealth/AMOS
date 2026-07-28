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
