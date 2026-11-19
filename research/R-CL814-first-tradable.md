# R-CL814-1 — the first tradable price for passes judged before R-CL476-1

F03-DATA-GATE-GATES-NOTHING, row CL-814, part (h) of the row (the T2 gate's
letter (h) went to the measured spread, f9ea175a). Session A2, worktree wt-A2,
2026-11-19. Four steps, one commit each (amos-assistant, 2026-11-19).

**Four-step: step 1 of 4**

## The question

Addendum 665 (2026-10-09), RULED *"yes"*: *"a strategy that passes at the
decision price but fails at the first price we could really have traded is
never passed on bars and never refused for it. It WAITS on finer data"*.

R-CL476-1 (addendum 1019, 2026-11-02), as `research/fill_convention.py` carries
it: *"The creation judge prices each decision at the fill its VENUE can give ...
New judgements only."*

Every admitted strategy was judged before R-CL476-1. 48 of 48 pool pass rows
carry no `fill_convention` plan (`scripts/measure_cl814_t2_data_gate.py`,
f9ea175a). The question for Hussain: do the legacy passes owe the first
tradable price before T2?

## STEP 1 — each option broken ALONE on the stores

Stores read (live tree, 2026-11-19):
* the forward pool, `data/tester/registry.jsonl`: 49 strategies;
* T2 status: 47 HOLDING_AT_T1 and 2 VOID; none has passed T2;
* CL-476's own live leg, `artifacts/mc_cl476_fill_convention/run.json`
  (`live_leg`, state RAN, 2026-11-02): every non-hold single-rule strategy
  frozen at T0, replayed under each convention its series can price, with
  `fill_convention.sensitivity`'s word.

**The pool, measured by kind:**

| Kind | n | CL-476 live leg word |
|---|---|---|
| buy_and_hold | 35 | not measured (the live leg skips buy-and-hold by design) |
| single rule | 13 | ROBUST (the worst executable convention moves the holdout Sharpe by less than 1 standard error) |
| single rule | 1 | SENSITIVE: **S-BG-7900**, *"moves the holdout Sharpe -6.25 standard errors"*, which is **VOID by ruling** (addendum 665 section 1) and out of the forward book |

**Options, each broken alone:**

* **O1, status quo:** R-CL476-1's "new judgements only", so legacy passes reach
  T2 without the first-tradable check.
  * On today's stores it lets through **no** strategy that the measurement flags:
    the one SENSITIVE pass is already void.
  * **Breaks on:** (i) it rests on a measurement 17 days old that nothing
    re-reads, so a re-cached series or a new legacy admission is unchecked;
    (ii) addendum 665's wording is "never passed on bars", and under O1 that
    wording binds only new judgements by default, never by a ruling. Today that
    is an R4(a) contradiction in scope between two rulings.
* **O2, hold every legacy pass at T2 until it is re-judged at its executable
  fill.**
  * **Breaks on:** no route re-judges a legacy pass.
    `fill_convention.bound_rejudges_due` covers only rows priced under the
    declared bound, so all 48 would be held with no way out.
  * That includes the 13 the store already measured ROBUST, and the 35
    buy-and-hold strategies, for which a decision-to-fill delay is a single
    entry, not a per-trade convention.
  * A hold that cannot lift is a refusal, which addendum 665 says (h) is not
    (*"never refused for it"*).
* **O3, hold only what the store says moves:** at T2, a legacy single-rule pass
  whose `sensitivity` word is SENSITIVE or UNMEASURED waits, reading WAITS ON
  FINER DATA. A ROBUST pass and a buy-and-hold proceed.
  * Today it holds **none** (13 ROBUST; the SENSITIVE one is void).
  * **Breaks on:** (i) SENSITIVE (a 1-standard-error move in Sharpe) is not
    the ruled criterion (a pass that FAILS at the first tradable price). The
    two can disagree, one way or the other, so a ROBUST pass could still flip
    from pass to fail near the bar. (ii) Its reading is 17 days old and has
    no re-read route.

**What step 1 settles:** on the stores as they stand, **the choice moves no
strategy**: O1 and O3 hold none and O2 holds 48. What the options differ on is
the FUTURE pass and the stale measurement. Step 3 refines on that, and step 2
reads the sources on what "the first tradable price" is owed.

Own measurement: derived from data, the three stores named above. This step runs
no simulation; it owes one at step 4.
