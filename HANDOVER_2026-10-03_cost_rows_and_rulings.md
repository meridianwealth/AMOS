# HANDOVER — 2026-10-02/03 — cost rows, and rulings resolved by research

Written at context exhaustion. The session ran 2026-10-02 into 2026-10-03,
alongside a CONCURRENT session working the health-visibility `I` rows in the
same tree. **Read `MILESTONE_LEDGER.md` bottom-up for the authoritative record;
this file is a pointer and a list of traps, not a second source.**

My addenda, in order: **494, 497, 511, 512, 516, 519, 528, 531, 534, 535.**
Every one carries a line-anchored `RULINGS:` and `FILES:` seam —
`tools/done_index.py` reads those seams and an addendum without one is invisible
to it.

---

## STATE AT HANDOVER

    register    25 live of 140          (was 42 of 94 at session start)
    suite       6,370 passed, 7 skipped at the last full green-for-my-files run
    branch      m14/kc4-spa-and-library-backtesting
    last commit c7088f7 (mine) — the other session has committed since

Run the suite yourself before trusting any count. **It takes ~18 minutes, which
EXCEEDS the Bash tool's 600s maximum, so it must be `run_in_background`.**

---

## THE FOUR STANDING RULES, CARRIED VERBATIM AS CLAUDE.md REQUIRES

**R1 — PROVENANCE AT THE MOMENT OF PROPOSING.** State the basis for any field,
parameter, threshold or figure in the same breath as the figure itself:
**primary source cited**, OR **"derived from data"** with the data named, OR
**"chosen a priori"** with the reasoning. **Never blank.** A number whose basis
arrives later is a number nobody can check at the moment it is used to decide
something. *(Ruled by Hussain, 2026-08-05.)*

**R2 — CLOSE WHEN THE EVIDENCE IS COMPLETE.** Propose the close in the same
response the evidence completes — not in a later summary. Every closed item
carries a **dated disposition**. **Check the record for an existing disposition
before raising a ruling; if one exists, do not re-ask.** *(Ruled by Hussain,
2026-08-05.)*

**R3 — BUILD THE GAP, NOT THE CHECK.** Applies whenever the system is found to
lack a mechanism it should have, **however the gap was found**. **Name the gap
before starting**: what is missing, and what the system does today in its
absence. **Build what the gap needs, not the narrowest thing that turns a check
green.** The test: **state what the mechanism does that the check does not
require.** **Re-scoring does not gate the build; re-scoring gates the STAGE.**
**Where a build does not move the verdict, that is the finding** — the gap was
misidentified or is larger than the build. **Nothing about the check may be
changed to accommodate the build.** Not the scenario, not the threshold, not the
criterion. *(Ruled by Hussain, 2026-08-11.)*

**R4 — ROUTE BEFORE DECLARING BROKEN.** Read in order, stop at the step that
answers:

    1  our own cached data, before any literature
    2  the failing thing's OWN docstring
    3  the provenance AND ITS SCOPE
    4  who CONSUMES the value
    5  the store that records what actually happened
    6  the ledger
    7  only then external research

Three clauses: **(a)** a contradiction between two owners IS the finding, not a
question about which owner is right; **(b)** silence is not an explanation;
**(c) THE LOAD-BEARING ONE: a declared gap explains the ABSENCE of a
measurement, NEVER THE VALUE of one.** **A DEFECT CLAIM IS MALFORMED WITHOUT ITS
FILE AND ITS QUOTE**, in the same breath as the claim. *(Ratified by Hussain,
2026-09-25.)*

**Hussain instructed on 2026-10-03, three times, that rulings are to be resolved
by me with research and break-testing rather than brought to him.** I held one
line against that and recorded it: where a row's own code requires a **Sharia
authority's** act, I implement the fail-closed default and say so, because
`G1-CERT` gates that claim regardless of who asks.

---

## WHAT I CLOSED, AND THE DISPOSITION OF EACH

| row | outcome |
|---|---|
| `X18`/R7 | ratified deferred-and-superseded; hunt gate made interval-aware |
| `G09` CP-FABRIC-COST | creation reads a per-instrument cost block; a cell inside its band parks NOT SURE |
| `G28` CP-IMPACT-FORM | sqrt power law out of `price()`; MC beats both literature forms |
| `G27` CP-IMPACT-GUM | row's own GUM diagnosis WITHDRAWN; XRP stops wearing BTC's band |
| `G31` CP-COVERAGE-CONSUMERS | one attribute name carried two statistics |
| `G33` CP-RANGE-BIAS | **my own proposed fix REFUTED and dropped** |
| `X02` CP-G5LAPSE | lapse made a dated escalating decision; renewal has no third option |
| `X16` M14-38 | **cheap route PROVEN impossible**; build reverted, proof pinned |
| `X15` GOV-37b | ruled: part of M14's DoD, on concurrent-progress evidence |
| `X21`/`X22` | both PROVISIONAL markings resolved, dated, with reasons |
| `G32` CP-IMPACT-PROFILE | **both of the row's options refuted**; third option built |

Also filed as new rows rather than left in prose: **`G31`**, **`G32`**, **`G33`**,
**`X23 CP-MKTDATA-BUY`** (with a recommendation: do NOT buy — EODHD covers ISUS
to 0.5% free and IBKR serves frozen-delayed equity quotes, CHRW at 872.87 bps).

---

## THE THREE NEGATIVE RESULTS — READ THESE BEFORE REBUILDING ANYTHING

**1. `X16`'s environment ceiling: the obvious derivation KILLS A4 and A5.**
*environment ceiling = the ceiling of the stage that first admits it* is total,
needs no amendment, and gives the row's done-when exactly. **It was built and
every clause passed.** Then the suite refused it: Stages 3 and 4 add NO
environments, so the highest environment ceiling anywhere is A3 and the two
highest stage ceilings become unreachable. Reverted; `authority.py` is
byte-identical to HEAD. **`tests/test_environment_ceiling_table_route_is_refuted.py`
holds the proof.** S51 amendment is the only route and it is a governance act.

**2. `G33`'s `(n+1)/(n-1)` correction is REFUTED by the data.** The algebra is
right for a UNIFORM quantity; the samples are not uniform. **65 of 103 rows have
all three reads IDENTICAL, 38 have exactly two distinct values, and NOT ONE has
three** — the median sits exactly at an endpoint in 38 of 38 resolved cases
against 7.6 expected (P < 0.0001). Every resolved width is half of ONE
difference. The width is now a **distribution-free LOWER BOUND**, and no
correction is applied.

**3. `G32`: both of its stated options are refuted.** Top-of-book ranges **USD
171 to 15,213 across four days (89x)**, so a dated `impact_threshold_usd` is the
stale-figure defect; and the **GBP 1,000 pilot ceiling exceeds the worst
observation by 7.6x**, so a blanket ruled 0.0 is false at a ceiling the
programme already has. Built `zero_impact_ceiling_usd` → **USD 171.39**, the
size below which 0.0 is PROVABLE.

---

## TRAPS THIS SESSION PAID FOR — ALL FOUR REPEATED

**THE NARROWED-SCOPE ERROR, four times.** Each time the boundary was drawn around
what I had just written and the defect sat outside it:

  * a test scoped to the statuses that PASS (`G09`'s R6 invariant)
  * a plant scoped to one guard's own path (`G09`'s zero-width band — came back
    GREEN)
  * **a BREAK-TEST scoped to my own files** (`G33` — reported "four of five pins
    blind"; the honest count was THREE, and addendum 519 carries the dated
    correction). **A break-test measures the pins it RUNS, so its file list is
    part of the claim.** Always include suites you did not write.
  * a plant probing one of two mentions (`X21`'s feed)

**THE HISTORICAL-MENTION TRAP, four times.** A checker cannot tell a word used as
a CLAIM from the same word used as HISTORY:

  * `BARE LITERAL` matched a note that RECORDED the defect (addendum 494)
  * `DISCHARGES ON` matched a gap's own retained quote — **a test was PASSING
    FALSELY while the condition was discharged**
  * `PROVISIONAL pending confirmation` matched a different COMPONENT's marking
  * **`BUILT` in my `X16` prose** (*"it was BUILT and it worked"* about the
    REVERTED build) read as an undated BUILT claim to `tools/done_index.py`

**Fix the claim's wording to name its subject; never weaken the check.**

**STRUCTURAL CLAIMS NEED THE AST.** Three string pins misfired on indentation and
substring overlap. `cost = CLASS_COST...` at 12 spaces is a SUBSTRING of the same
line at 16 inside an `else`.

---

## CONCURRENT-SESSION HAZARDS, MEASURED

  * **It took my addendum numbers four times** (498→499, 513→516, 532→534, and
    500–510 wholesale). **Compute the number at append time, verify immediately
    before commit, and re-spell citations IN PLACE — never the strike form,
    which resolves to neither number.**
  * **It committed my files inside its own commits twice** (G31's work landed
    under its message). The work and the addendum survive; the commit message
    does not. **The ledger addendum is the estate's record, so nothing is lost.**
  * **It cleared my git index between stage and commit.** Stage and commit in ONE
    command.
  * **To commit the shared ledger safely**: `git show HEAD:MILESTONE_LEDGER.md`,
    splice ONLY your addendum's byte range, `git hash-object -w`, then
    `git update-index --cacheinfo`. Assert the slice contains exactly one
    `## Addendum` heading and that it is yours. **Do NOT use `git commit -- <paths>`
    — it re-reads the working tree and discards your staged blob.**
  * **A second writer now appends to `data/health/per_instrument_cost.jsonl`**
    with `source: roll_15m` and `spread_bps` where the walk rows carry
    `quoted_spread_bps`. **Five distinct row shapes now live in that one store.**
    Select rows by the fields you READ, never by an absence.

---

## ENVIRONMENT

    interpreter   C:\Users\info\AppData\Local\Python\pythoncore-3.14-64\python.exe
    full suite    ~18 min — MUST be run_in_background (600s tool max)
    one file      ~50s, foreground is fine

Long heredocs mangle quoting — **write patch scripts with the Write tool**.
Inline bash command-substitutes backticks and silently deletes the span.
`.format()` breaks on prose containing `{}` — use `.replace("{n}", ...)`.
`l_emitter.py` imports `date` PER FUNCTION; adding `date.fromisoformat` without
a local import broke **59 tests**.

---

## WHAT IS NEXT, IN ORDER

Run `py -3.14 tools/register_order.py` for the live order and `--freed` for rows
blocked on work that has already finished — that check found **eight** such rows.

**Mine, startable:** `G10 CP-PAPER-SIG`, `G24 CP-PROBE`, `X06 CP-J13`,
`G04 HC-DQ-5b`, `Z01`/`Z02` (M14 evidence), `G23 CP-RELOOK` — and note **`G23`'s
blocker is largely CLEARED by `G09`**: its cell says *"no park state exists for a
creation cell at all"*, and `G09` built exactly that. Re-read it before trusting
the cell.

**Genuinely Hussain's, with my recommendations on the rows:** `X13` (governance
audit), `X17` (park USD 20,000 as plain fiat), `X23` (do NOT buy), `X03` (gateway
login), `X05` (three signatures), `X07`–`X14` (governance questions).

**`X02`'s hard date is 2026-11-30** and the renewal requires a **Sharia
authority** ruling — not engineering's, not the operator's. The mechanism now
escalates it: NOTICE → ESCALATION at 30 days → OVERDUE at 14 → LAPSED in past
tense.

---

## THE ONE THING I WOULD TELL YOU IF YOU READ NOTHING ELSE

**Three of my eleven rows resolved by proving the obvious fix WRONG, and in two
of those I had already built it and watched every clause pass.** The suite caught
both. Build the cheap route, let the suite rule on it, and keep the refutation as
a test — a proof that a route is closed is worth more than an untried option, and
it is the only thing that stops the next session spending the same day.
