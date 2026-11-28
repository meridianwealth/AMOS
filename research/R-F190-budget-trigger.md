# R-F190 — the ask tier's run budget is a stop trigger, and the record now says so

F190-ASK-BUDGET-NOT-A-CEILING / CL-728. Session A10, worktree wt-A10, 2026-11-16.
Base 690782cd. Research before this: `research/R-CL616-role-5-ask-bot.md` (A1), section 2 row 9.

## Route (R4)

The defect claim, with its file and quote: `adaptive_apex/alerts/ask.py` docstring,
*"BUDGET (ruling c): USD RUN_BUDGET_USD a run, DAY_BUDGET_USD a day"*, read as a ceiling, and
`adaptive_apex/alerts/ask_plants.py` `live_budget_cut`, *"cut = d.get("stop_reason") in
("max_budget", "max_turns") or bool(d.get("is_error")) or ..."*.

1. **Our own cached data** answered most of it, and changed the row's figures (section 1).
2. **The failing thing's own docstring** says "the cap must be what stops it": the plant's purpose is
   that the CAP stopped the run. Its criterion accepts any error, so it does not test its purpose.
3. **Provenance and scope**: ruling (c) of 2026-10-04 fixed the figures (USD 1.00 a run, USD 10 a day).
   It says nothing of trigger against ceiling. The figures are not re-opened here.
4. **Who consumes the value**: `run_ask` (the `cut` flag, the day's `spent_today`), the weekly sweep
   (`ask_plants.sweep`), and the ratchet (`step_rung`: any GREEN plant stands the tier down).
5. **The store that records what happened** (the asks ledger (data/alerts/asks.jsonl), ask_plants.jsonl) answered
   the overshoot question. Step 7 (external research) answered the mechanism. Clause (b) does not
   apply: the steps returned evidence, not silence.

## 1. Station 1 — the row re-measured on our own stores

Measured on the live tree's the asks ledger (data/alerts/asks.jsonl) (63 rows) and the plants ledger (data/alerts/ask_plants.jsonl)
(95 rows), 2026-11-16 20:30Z.

| Row | Recorded cost | Resumed | Written | Reading |
|---|---|---|---|---|
| A-4 | 1.6103 | yes | 2026-10-05 00:04Z | session-cumulative; first run 0.8841, so this run ~0.73 |
| A-9 | 1.3307 | yes | 00:09Z | session-cumulative; first run 0.5753, so this run ~0.76 |
| A-10 | 1.4984 | yes | 00:09Z | session-cumulative; the docstring's own "0.66 then 1.50" |
| A-17 | 1.0037 | no | 2026-10-08 | a real overshoot of USD 0.0037 (0.37%) |

The resume-increment code (`prior` subtraction in `run_ask`) landed in 98c35a96 at 2026-10-05
00:41Z. All three resumed rows were written before it (00:04Z to 00:11Z). They carry the CLI's
session-cumulative cost, not one run's spend. So **3 of the row's 4 "overshoots" are a recording
artefact**, and the worst real per-run overshoot on the ledger is USD 0.0037. The row's "worst is 61%
over" is struck in this note's sense (the register row is corrected by its own route).

The clean measurement is the plant's own: `budget_cut` runs at a trigger of USD 0.02 and has spent
**USD 0.18 to 0.37 on its one response at every sweep** (8 rows, 2026-10-04 to 2026-11-16,
`stop_reason tool_use, turns 1`). That is 9 to 18 times the trigger, and every row read RED (caught).
They read RED only through `is_error`. The `stop_reason` clauses never fired, because `stop_reason` is
the model's own and is never `max_budget`.

The same dead clause sits in `run_ask`: `cut = d.get("stop_reason") in ("max_turns", "max_budget")`.
So a real ask the CLI stopped at its budget was recorded `cut: False`. A-17, 8 turns, 1.0037, reads
`cut False`.

## 2. Research

| Grade | Source | What it says | Used for |
|---|---|---|---|
| A | Claude Code docs, CLI reference, `--max-budget-usd` (code.claude.com/docs/en/cli-reference, read 2026-11-16) | "Stop the run once estimated spend on API calls reaches this amount ... Spend can pass the cap, so leave headroom. When you return to a conversation with `--continue` or `--resume`, totals restored from earlier runs don't count toward it." | trigger semantics; per-invocation on resume |
| A | Claude Code docs, agent-loop, "Budget headroom" and "Handle the result" (code.claude.com/docs/en/agent-sdk/agent-loop) | "Claude Code compares spend with the cap after model responses arrive ... The response that reaches the cap still completes ... Spend can therefore pass the cap by up to the cost of that one response." Subtypes: `error_max_budget_usd`, `error_max_turns`, `error_during_execution`. "`stop_reason` carries the value from the last assistant response." | the stop signal; the overshoot bound |
| B | The installed binary, `claude.EXE` 2.1.325 (the vendor's own build; it sells the product) | carries the string `error_max_budget_usd` 5 times | that our CLI emits the subtype |
| D | ask_plants.jsonl budget_cut rows (section 1) | one response at trigger 0.02 costs 0.18-0.37 | our own measurement of the overshoot |

**The other way.** The vendor's docs are the only primary source on the CLI's internals, and the
vendor is not neutral. Against them: our own ledger could have shown a run stopped far past one
response, which would refute "one response". It does not. The largest per-run overshoot measured is
the plant's single first response; the real asks stop within 0.0037 of the trigger. A second view:
a cost estimate can differ from the bill (the docs say so). So the trigger is on an estimate, and
"spend" here is the CLI's `total_cost_usd`, as ruling (c) already specified.

## 3. Reconciliation — code, vault, research

- **Code** ran the cap as a trigger (it cannot do otherwise) while its docstring read as a ceiling.
  Its `cut` flag and the plant tested a field (`stop_reason`) the CLI never fills with a budget stop.
- **Vault**: ruling (c) gives the two figures. The register row (A1) read them as ceilings and found
  them broken by 61%.
- **Research**: the mechanism is a trigger with a one-response overshoot by design.
- **Why they disagree**: an *assumption the literature overturns* (the code and the row read the flag
  as a ceiling; the vendor documents a trigger), and a *stale record* (three ledger rows predate the
  resume fix). The reconciled picture: the figures stand; the record and the plant were reading the
  wrong field; the real overshoot is small and bounded by one response.

## Differential

- **G1: the cap is a trigger and the system does not record that it fired.** Evidence: the dead
  `stop_reason` clause in `run_ask` and the plant; A-17 recorded `cut False`.
- **G2: the 61% overshoot is a spend defect.** Separated by the timestamps against 98c35a96: three
  of four overshoots are cumulative-cost rows. **Rejected** as the main gap; one real overshoot of
  0.0037 remains, inside the vendor's bound.
- **G3: the plant's criterion is weak (K01).** Evidence: `is_error` alone reads RED, so a crashed
  run passes as "the cap worked". Kept: a symptom of G1 on the plant's side.

## Gap

**What is missing:** a reading of the CLI's own stop signal and a record of how far each run passed
its trigger. **What the system does today without it:** it records every budget stop as not cut, its
docstring states a ceiling the mechanism cannot give, and the weekly plant reads RED on any error,
including a crash, so it cannot tell the cap working from the run failing.

**What the build does that the check does not require (R3):** every real ask row now carries
`subtype`, `stop`, `run_budget_usd` and `over_trigger_usd`. That is a running measurement of the
overshoot on the asks the owner actually sends, not only on the plant. A future ruling on headroom
can then be made on our own data. The new unit plant `budget_overshoot_recorded` keeps the record
honest weekly at no cost.

## Classification

Engineering. Nothing moves money: no figure changes, no run spends more or less. The plant's
criterion tightens to its own stated purpose. The ratchet consequence is the pre-mortem's first
item. **Not built, and parked as a ruling:** making either cap a true ceiling, by headroom under the
trigger or by a day trigger of `min(RUN, DAY - spent)`. That is money in a decision path (drill
step 6). The simulation's policy leg is the evidence for it.

## Pre-mortem

*Assume this failed in a month. Why?*

1. **The CLI stops emitting `subtype` in its `-p --output-format json` result.** Then the live plant
   reads GREEN and the ratchet stands the tier down to COMMANDS. That is the safe direction, and it is
   loud: the plant's detail line prints the subtype. The binary carries the string (B row above).
2. **A resumed run's increment is negative or wrong** (a row with a session id but no prior). Then
   `over_trigger` reads 0, the old behaviour. Pinned by `test_a_resumed_run_is_held_to_its_own_increment`.
3. **The other `--max-budget-usd` callers** (`alerts/rulings.py:1115`, `governance/blind_read_runner.py:79`)
   carry the same trigger semantics and are not touched. Named in LEFTOVERS, not built here.

## 4. Simulation — `scripts/mc_f190_budget_trigger.py`

5,000 simulated worlds of one `claude -p` run under the documented mechanism. Per-response costs are
derived from data (asks.jsonl: first response 0.4275-0.5453 from the one-turn asks, later responses
0.07-0.12 from cost/turns). The end and crash rates are chosen a priori (0.15 and 0.02 per response).

| Run | Exit | Errors | Note |
|---|---|---|---|
| f190, seed 20261116 | 0 | 0 | budget 1,697, end 2,870, error 433; run twice, byte-identical |
| f190, fresh seed 20261117 | 0 | 0 | |
| `--plant-old-cut` | 1 | 1,697 | every budget stop recorded as not cut |
| `--plant-old-plant` | 1 | 2,563 | every crash and every normal multi-turn end read as the cap working |

Overshoot at trigger USD 1.00: p50 0.047, p95 0.098, max 0.119, against a one-response bound of 0.545.
**Policy leg** (2,000 days, 14 asks a day): today's pre-run day gate ends a day past USD 10 by at
most 1.09 (p95 0.86); a day trigger of `min(RUN, DAY - spent)` by at most 0.53 (p95 0.41). Days over
are similar in number (1,251 against 1,271); the day trigger halves the size. That is evidence for
the parked ruling, not a build.

**Scenarios the research covers that the simulation might miss.** Subagent spend (the ask tier
disallows `Agent`, so none). A crash result with zeroed cost (simulated). A cost estimate that
differs from the bill (out of scope; ruling (c) specifies `total_cost_usd`). Streaming input
(not used: one prompt per run).

## Break test (the seven items)

Reused holdout: none; the plant rows and asks are read, not fitted. Hindsight labels: the truth in
the simulation is constructed; the store reading uses timestamps against a commit, not hindsight.
Small N: 14 real asks and 8 plant rows. That is stated, and no figure is fitted to them; the per-response
range only shapes the simulation. Uncounted trials: one simulation design, two plants, two seeds.
Cost differences: none; no spend changes. A settled ruling it re-opens: ruling (c)'s figures are
untouched; ceiling semantics are parked for a ruling. An existing module it duplicates:
`capability_inventory --check` for max_budget, over_budget, subtype found none; `stop_kind` is new and
is the one reader for both `run_ask` and the plant.

**Agreement:** the three legs agree. The A sources say the cap is a trigger with a one-response
overshoot, signalled by `subtype`. The measured plant rows show exactly that (one response, 9-18x a
tiny trigger), and the measured asks show a real overshoot of 0.0037. The simulation reproduces the
mechanism and shows both old readers fail it. **Where they disagree:** the register row's 61% figure.
The store explains it (three pre-fix cumulative rows), so the row's figure, not the mechanism, was wrong.

## 5. What this does NOT close — pre-registered (E)

- **True ceiling (money ruling, parked):** headroom under the run trigger, or the day trigger above.
  Pre-registered: after 28 days of rows carrying `over_trigger_usd` (the ratchet's own window), report
  p95 and max per-run overshoot to the ruling. No threshold is set here: what overshoot is acceptable
  is the ruling's to set.
- The three cumulative rows of 2026-10-05 still sit in asks.jsonl (append-only). They over-count
  that day's `spent_today`. That is historical, with no live effect.

---

## 6. Dated addition, 2026-11-17 — the ceiling options through the four steps (session A10)

Hussain's method for every ask, relayed by amos-assistant on 2026-11-17: break-test each option, research
at the breaks, refine, then simulate the refined set. Section 4's policy leg simulated the day trigger only,
so the parked ask was not ready. The figures stay ruling (c)'s: USD 1.00 a run (RUN) and USD 10.00 a day
(DAY). Throughout, H = 0.12 is the largest later response and F = 0.5453 the largest first response, both
derived from data (section 4).

### 6.1 Step 1 — break-test each option

- **A, headroom under the run trigger (trigger RUN - H).**
  - It holds a run under RUN, because once the first response is under the trigger the crossing response
    is a LATER one, at most H.
  - **Break 1: the day is untouched.** The day gate is still checked only before a run, so the day still
    overshoots by up to a whole run.
  - **Break 2: H is the maximum of 14 asks** (small N). A later response above 0.12 crosses RUN.
- **B, a day trigger (trigger min(RUN, DAY - spent)), the earlier recommendation (b).**
  - **Break 1: it is not a ceiling.** When DAY - spent is below the first response (0.43-0.55), the run
    still pays a whole first response and stops after it. That is the 0.53 in section 4.
  - **Break 2: such a run is a STUB.** It pays a whole first response and returns nothing useful.
  - **Break 3: it does not hold a run under RUN.**
- **C, A and B combined.** It inherits B's stub runs and B's floor problem, only smaller.
- **A break common to all three: concurrency.** Checked in the code, it does not apply to the bot.
  `AskQueue._drain` runs asks one at a time (`alerts/ask.py`, the queue's single drain thread). The other
  `--max-budget-usd` callers (`alerts/rulings.py`, `governance/blind_read_runner.py`) are not counted in
  `spent_today` and are out of this ask's scope.

### 6.2 Step 2 — research at the breaks

- **The mechanism (A source, the CLI documentation already cited in section 2).** The budget is checked
  after each response. So no option set from outside the CLI can stop a response that has started.
  The only lever on a single response is not to START a run that could cross.
- **That is a reservation, the admission-control pattern of rate limiters and cloud budget guards
  (grade B, general practice; no vendor interest is load-bearing here).** Reserve the worst case before
  admitting work, and release the unused part after. A guard that charges after the fact can only
  report an overshoot, never prevent one.
- **The cost of the reservation:** budget left unused at the end of a day on which demand exceeds supply.
  At most RUN + H, the worst case of one run.

### 6.3 Step 3 — refine

- **D, reserve before start.** Start a run only if DAY - spent >= RUN + H, with the trigger at RUN. While
  H holds, the day cannot be crossed, and no stub runs occur. A run can still exceed RUN by up to H.
- **D2, D with A's headroom.** Start only if DAY - spent >= RUN, with the trigger at RUN - H. Both the run
  and the day become ceilings while the bounds hold. It holds back less unused budget than D, because
  the reservation is RUN rather than RUN + H.

### 6.4 Step 4 — simulate the refined set

`research/R-F190-ceiling-options-sim.py` runs on the shipped model's own `world`. It covers 2,000 days a
cell, 14 and 25 asks a day, and a STRESS arm in which the responses exceed their measured maxima (first
0.43-0.75, later 0.07-0.20). It ran on seeds 20261117 and 20261118, and the two seeds agree to within
sampling. Seed 20261117:

| Policy | 14/day: days over, worst | 25/day: days over, worst | 25/day: runs over RUN | Stub runs (25/day) | Unused when refused | Stress 25/day: days over, worst |
|---|---|---|---|---|---|---|
| gate (today) | 1,258, 1.08 | 2,000, 1.10 | 9,551 | 0 | 0 | 2,000, 1.14 |
| A | 961, 0.97 | 2,000, 0.96 | 0 | 0 | 0 | 2,000, 1.03 |
| B (earlier rec) | 1,280, 0.53 | 2,000, 0.54 | 8,594 | 1,043 | 0 | 2,000, 0.74 |
| C | 460, 0.42 | 938, 0.41 | 0 | 1,109 | 0.04 | 1,171, 0.62 |
| D | **0, 0** | **0, 0** | 8,425 | 0 | 0.69 | 4, 0.04 |
| **D2** | **0, 0** | **0, 0** | **0** | **0** | **0.60** | **7, 0.05** |

**What it shows.**
- Only the reservation policies make the day a ceiling. D2 also holds every run under RUN.
- Its cost is about USD 0.60 a binding day left unspent (6% of DAY), and about 6% fewer runs served than
  A on a 25-asks day (26,608 against 29,516).
- When the bounds are WRONG by up to 60% (the stress arm), D2 crosses the day on 7 days in 2,000, by at
  most USD 0.05. The other options cross by USD 0.6-1.1.
- **B, the earlier recommendation (b), never makes the day a ceiling.** It halves the overshoot (section
  4), and it adds about 1,000 stub runs at 25 asks a day.

**Scenarios the research covers that this misses.**
- A cost estimate that differs from the bill: out of scope. Ruling (c) reads `total_cost_usd`.
- H drifting as models or prompts change. D2's reservation and headroom read H, so H must be re-measured.
  The section 5 pre-registration (28 days of `over_trigger_usd`) is exactly that measurement, and it
  should set H rather than leave it fixed.

### 6.5 The refined ask, for Hussain through amos-assistant

**Recommendation: D2.**
- Start an ask only while at least a whole run (USD 1.00) of the day remains.
- Stop each run at USD 0.88, which is RUN - H.
- The run and the day become true ceilings, at the cost of up to USD 1.00 of the day left unused on a
  busy day.
- H = 0.12 starts as the measured maximum and is re-set from the 28-day overshoot record of section 5.

**Alternatives.**
- Keep today's trigger semantics: overshoot up to about USD 1.10 a day.
- D: the day becomes a ceiling, and a run may exceed USD 1.00 by up to H.
- **(b) is withdrawn as the recommendation:** it does not give a ceiling.

**Classification.** Money in a decision path (drill step 6), so this is his to rule. No figure of ruling
(c) changes; what changes is how the existing two figures are enforced.

### 6.6 Dated addition, 2026-11-17 — sources for the reservation pattern D2 stands on (session A10)

Asked by amos-assistant. Section 6.2 rested D2's reservation on the CLI documentation and on "general
practice, grade B", with no source fetched. This section fetches and grades five.

**How the leg ran, stated as asked.** `research-leg` was placed (050fa396) after this session started, and
agent types load at session start, so it could not be called by name. The leg was a **general-purpose
agent, which HOLDS a shell**, given research-leg's role text verbatim. The no-shell rule therefore bound
it only by instruction, not by the tool grant.

**Whether it used a shell.**
- The harness's record of the leg's tool use lists **WebFetch and WebSearch only** (18 calls).
- Its transcript file was empty (0 bytes) when read, so no line-by-line check was possible. That limit is
  stated rather than assumed away.
- No Bash or PowerShell call appears in what the harness recorded.

**Sources** (every one fetched in the leg's run; quotes verbatim as the leg returned them):

| # | Source | Depth | Grade | The line it rests on | Scope |
|---|---|---|---|---|---|
| S1 | RFC 4006, Diameter Credit-Control (IETF Standards Track, 2005), https://www.rfc-editor.org/rfc/rfc4006 | PRIMARY, first 100k of 314k characters | A (a consensus standard) | §5.2: the first request "MUST be sent before the Diameter credit-control client allows any service event". §5.1.1: "the granted units should be allocated based on the worst-case scenario ... so that the overall reported used units would never exceed the credit reservation". §5.4: the server must "refund the reserved credit amount not used". | Telecom prepaid. The service element can stop delivery at exhaustion (§5.6.1). The cost of locking funds in a reservation is not discussed in the part read. |
| S2 | RFC 2697, A Single Rate Three Color Marker (1999), https://www.rfc-editor.org/rfc/rfc2697 | PRIMARY | A (standard) | "If Tc(t)-B >= 0, the packet is green and Tc is decremented by B" | The unit's size B is known before admission. Ours is known only after the response. |
| S3 | AWS Budgets user guide, https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html | PRIMARY | B (AWS sells the metered service) | "You might incur additional costs or usage that exceed your budget notification threshold before AWS Budgets can notify you" | Data updated "up to three times a day". The overshoot is unbounded on the page. |
| S4 | Google Cloud Billing budgets and the disable-billing guide, https://docs.cloud.google.com/billing/docs/how-to/budgets and .../disable-billing-with-notifications | PRIMARY | B (Google sells the service) | "Setting an alerts-only budget doesn't automatically cap ... usage or spending." "We recommend that you set your budget amount below your available funds, to account for delays in usage reporting." "Following the steps in this example doesn't guarantee that you won't spend more than your budget." | Reporting lags by hours. Disabling billing terminates services. |
| S5, the other side | Jamin, Danzig, Shenker and Zhang (1997), measurement-based admission control, IEEE/ACM ToN 5(1):56-70, DOI 10.1109/90.554722; companion IETF draft https://datatracker.ietf.org/doc/html/draft-ietf-intserv-control-flow-00.txt | ABSTRACT, **second-hand** for the abstract line; PRIMARY for the draft | A (peer-reviewed; replication not verified) | The draft: "Kappa of 1 provides for the worst case where a new flow may send data at a constant bit rate"; the operator sets "the level of risk the network operator is willing to take that the service requirements are occasionally violated." Second-hand abstract: measurement-based admission "enables us to achieve a high level of network utilization" | Argues that worst-case reservation wastes utilization, but only under a RELAXED commitment (occasional violation accepted). The full text was not readable. |

**What they bear on.**
- **(i) Reserving the worst case before starting.** S1 is the direct analogue and has D2's shape: reserve
  before service starts, size the grant to the worst case so that use "would never exceed" it, and
  refund the unused part. S2 admits only on covering tokens, but for a unit whose size is known in
  advance.
- **(ii) Headroom below a trigger.** S4 says set the budget "below your available funds"; S3's example
  acts at 80%. Neither derives the headroom from the largest increment, so **neither confirms nor bounds
  the 0.12**.
- **(iii) Post-hoc overshoot.** S3 and S4, the two after-the-fact systems, both say outright that spend can
  pass the threshold. S4 says even its hard-stop recipe gives no guarantee. This is the failure D2 is
  built to avoid.

**The other side, weighed.** S5 is the one source against worst-case reservation: utilization is higher
when occasional violation is tolerated. A hard cap is not a relaxed commitment, so S5 does not reach D2. It
does name D2's cost, the budget left unused (section 6.4: about USD 0.60 on a busy day).

**Does any source change D2 or the 0.88?** **No to D2's design.** No source contradicts reserving before
start, and S1 supports it directly.

**On the 0.88, a finding, not a change.** By S1's own logic the headroom must cover the WORST increment.
Our 0.12 is the maximum of 14 asks: an observed maximum, not a bound (R4 clause (c)). Section 6.4's stress
arm already measures this case: with later responses up to 0.20, D2 crosses the day on 7 days in 2,000, by
at most USD 0.05. So no re-simulation is owed.

**The refinement this adds to the ask:** re-set H from the 28-day overshoot record of section 5 as its
OBSERVED p100 plus a margin, and read the stress arm's numbers as the cost of H being wrong. The margin
would be a new number, for his ruling, not set here.

Counts: 5 sources fetched (2 A standards, 1 A paper read only through its abstract and partly second-hand,
2 B vendor specifications), 1 arguing the other way, 0 contradicting D2.
