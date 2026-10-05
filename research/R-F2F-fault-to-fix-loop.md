# R-F2F — The fault-to-fix loop: what the record says it is, what the literature says it should be, and what the simulation says each change buys

*Research, break tests and simulation, 2026-10-05. Hussain: "do extensive
research with two-way ratcheting and break-testing your research and your
proposals to now create the best fault to fix loop. Don't build anything."
Nothing is built. Three legs and an Agreement line.*

## 1. The loop as it runs today — measured first (R4 step 1)

| What | Measured 2026-10-05 |
|---|---|
| Work orders ever filed | 785 distinct; **1 CLOSED** (commit c32f8e6), 550 superseded by dedup, **234 OPEN**, median age 11 days, oldest 31 |
| Closure chain | 787 rows: **782 at DIAGNOSED**; `acts_applied` empty on every row; fix classes R 359, G 383, D 35, C 9, I 1 |
| Fault log | 99 rows; **97 read OPEN** — including **14 whose register row is already BUILT**; **74 name no register row at all** |
| Where fixes actually happen | a FOURTH track: register rows (118 of 168 BUILT/DONE) built by sessions and recorded as addenda; none of the three finding stores learns when a row closes |
| This session's own fixes | ~12 builds; **5 needed a follow-up correction** (K05's twin, PBO read ABSENT, a malformed intake control, CL-29 missing from a mapping, wiring 16 after I09) — every one caught by a ratchet, a pin, the benchmark or the nightly, none by a reader |

The loop is open at its last two steps: a fix closes nothing it did not
itself write, and the record of what is open is three stores plus a fourth
that disagree. Detection fills; nothing drains; the drain that exists runs
beside the stores it should empty.

## 2. Sources, graded

| Grade | Source | Contributes |
|---|---|---|
| A | Yin, Yuan, Zhou, Pasupathy & Bairavasundaram, *How do fixes become bugs?*, FSE 2011 | **14.8–24.4% of fixes are incorrect** across mature systems; the wrong fixes concentrate in concurrency and under-tested paths; reviewers of fixes are less careful than reviewers of features |
| A | Smith, Barr, Le Goues & Brun, *Is the cure worse than the disease? Overfitting in automated program repair*, FSE 2015; Qi, Long, Achour & Rinard, ISSTA 2015 | a fix validated only by the test that exposed the fault OVERFITS that test; held-out tests expose it. One-way validation admits wrong fixes; the twin is the held-out side |
| A | Śliwerski, Zimmermann & Zeller, *When do changes induce fixes?*, MSR 2005 (SZZ) | the change that introduced a fault can be located from the fix; a loop that records the fix-inducing change learns which kinds of change to guard |
| A | Leveson, *Engineering a Safer World* (CAST), 2011; Reason 1997 | analyse the CONTROL STRUCTURE that let the fault through, not the component; a fix that patches the component and leaves the structure fixes one instance |
| A | Little's law (queueing) | backlog = arrival rate × time in system; when the fixer is saturated no routing change drains the queue — only capacity, arrival, or triage does |
| A (contrary) | Kerr 1975 | a loop graded on "orders closed" closes cheap orders; a loop graded on exposure closes the ones that matter |
| B | Forsgren, Humble & Kim, *Accelerate* (2018) — DORA | the four metrics a delivery loop is judged by: lead time, MTTR, change-failure rate, deploy frequency; survey-based and selling consulting |
| B | Beyer et al., SRE — blameless postmortems with action items tracked to closure | the action item that is not tracked to closure is the one that recurs |
| B (contrary) | Lean / jidoka — "stop the line, fix at once" | speed of fix over proof of fix; our record (five corrections in twelve builds) and Yin (A) argue the other way, and Little's law says the choice is a capacity question |
| D | the record of §1; `scripts/mc_fault_to_fix_loop.py` (§4) | what the loop does and what each change buys |

## 3. Proposals, each break-tested — and what the break tests removed

**P1 — one record.** The finding, the order, the register row and the fault-log
row are four owners of one fact (R-002's shape); 14 fault rows read OPEN
under a built fix. Proposal: the register row IS the order; closing it
closes the finding and the fault row mechanically. **Break test:** the
simulation (§4) says this changes the backlog by 3% — because the fixer is
SATURATED (Little's law), the queue is not drained by better plumbing. It
survives as an honesty fix (the record stops lying), not a throughput fix,
and is stated as such.

**P2 — the plant before the fix, two-way.** Write the RED plant and the GREEN
twin BEFORE touching the code (test-first, with the held-out side Smith 2015
asks for). **Break test:** it costs capacity — closes fall 37% on a saturated
fixer and the backlog grows — but wrong fixes shipped fall from 74 to **0**
and exposure-days nearly halve, because a wrong fix never re-enters with the
human's twelve-day exposure. Survives, paired with P3.

**P3 — triage by exposure, not by count.** Kerr: a loop graded on closures
closes cheap orders. Order the queue by exposure × money-path (the
work-order `money_path` flag exists; the order's age is its exposure). Not
simulated (the model has one fault kind) — stated as E, to pre-register with
the triage rule written down before it is applied.

**P4 — every human-found fault becomes a planter.** The benchmark already
does this for the fault log's classes. Proposal: make it the loop's LAST
step for every fault a human finds. **Break test:** the simulation's largest
single effect — exposure-days fall 71% against today, and the human-found
share falls from 0.54 to 0.11 over a year — because early detection, not
faster fixing, is what removes exposure. Its failure mode is on record:
K05's first twin was wrong and would have "fixed" a correct detector; the
twin rule (R-24 (a)) is the guard.

**P5 — the control structure, not the component (CAST).** Of this session's
five corrections, four were the SAME structure failing — a claim made before
the record was read (R4 step 6 skipped twice; a glob staged by pattern; a
twin written from two owners when three existed). A loop that records WHICH
step of R4 was skipped for each correction learns the structure; one that
records the fix alone learns nothing. Cheap: a field on the addendum's
correction note. Not simulated; D-grade from this session.

**P6 — capacity is the constraint, and it is one agent.** All four designs
close what the fixer can close. The loop's throughput is the session's; the
sitting (R-GOV) and the WIP cap (8, exists) are the only levers on it. Any
proposal that promises to drain 234 orders without more fixer-days or fewer
arrivals is refuted by Little's law before it is built.

**What was dropped:** "auto-close findings when their receipt turns GREEN"
— refuted by the record (I10 charged six false alarms in one night; a GREEN
after an AMBER is as often a false alarm cleared as a fix landed; H10's
cleared-without-change is a finding, not a closure).

**Checked before adopting:** no reused holdout; no hindsight labels; N
stated (40 worlds × 365 days; the record's 785 orders); no uncounted trial;
**settled rulings re-opened: none — H38a/b (the checker may not fix) stands
untouched; P1–P4 are the SESSION's loop, not the checker's**; duplicate
module: the benchmark's planter rule (P4), fix-blast (I41, "nothing else
moved") and the ratchet (`regressions()`) already exist — the loop names
them as steps rather than building seconds.

## 4. Simulation — `scripts/mc_fault_to_fix_loop.py` (R24; both plants RED)

365 days × 40 worlds; faults arrive at 1.2/day; 45% found by humans at 12
days' exposure, the rest by the checker at 1 day; one fixer-day a day; a fix
is wrong with p = 0.2 (Yin); a two-way proof costs half a day.

| design | backlog at day 365 | detect→close days | wrong fixes shipped | exposure-days | human-found share, last 30 days |
|---|---|---|---|---|---|
| TODAY (four stores, separate queue, one-way) | 151 | 54 | **74** | 2,484 | 0.54 |
| ONE_QUEUE (P1) | 148 | 52 | 74 | 2,465 | 0.52 |
| TWO_WAY (P1 + P2) | 213 | 87 | **0** | **1,374** | 0.48 |
| LEARNING (P1 + P2 + P4) | 215 | 88 | 0 | **709** | **0.11** |

Plants: TWO_WAY without the twin ships wrong fixes at the one-way rate →
RED; ONE_QUEUE without propagation keeps today's backlog → RED. Parameters
are a priori where stated; the exposure figures are the record's (median
open age 11 days).

## 5. The loop, as the evidence shapes it (findings, not a build)

DETECT (two-way, earned) → FILE (one row, keyed on the defect; the finding IS
the register row) → ROUTE (R4's seven steps before "defect" is said; the step
skipped is recorded when the claim was wrong) → CLASSIFY (fix class; the HALT
list; exposure × money-path) → TRIAGE (by exposure, not count; WIP cap) →
RESEARCH (graded, a contrary source, measured on our stores) → **PLANT** (RED
plant and GREEN twin written first, fresh seed) → FIX (the gap, not the check
— R3) → PROVE (plant RED→GREEN, twin GREEN, fix-blast "nothing else moved")
→ RATCHET (the pin stays; `regressions()`) → RE-SCORE (the stage) → RECORD
(R1 provenance; the one row closes; the fault row closes with it) → SIT (a
provisional ruling to the capped sitting) → **LEARN** (a human-found fault
becomes a planter class; the correction's skipped step is written down).

The two steps in bold are the ones the simulation prices highest; the one
record is what makes the loop honest; capacity is what bounds it.

## 6. Agreement

**Agreement:** the three legs agree. Yin and Smith (A) say a fifth of fixes
are wrong and one-way tests let them through; the record (D) shows five
corrections in twelve builds, all caught by ratchets, and a loop open at its
last two steps with four disagreeing owners of "what is open"; the
simulation shows the twin removing shipped wrong fixes entirely at a
throughput cost, and early detection — every human-found fault made a
planter — removing most exposure. **Where they disagree, the finding:** the
proposal that FELT largest (one queue) buys 3% because the fixer is
saturated (Little), and the one that felt smallest (write the plant first)
buys the most; the loop's bottleneck is not where the faults are kept but
how early they are found and whether the fix is proved both ways before it
ships.

## 7. Dated addition, 2026-10-05 — the build, and what reconciling code, vault and research changed in it

**Vault vs proposal.** The session's proposal had the checker append rows to
the register. The vault and the code already ruled otherwise: HC-39d —
*"The register is governance and no tool edits it"* (`health/register_rows.py`).
The proposal is the one that moved: the checker writes its OWN event log and
closes in the store it owns (a CLOSED row on the work-order stream); the fold
renders the agent's inbox and a block of proposed register rows in the
register's own schema for a person to commit. No settled ruling re-opened.

**Code vs proposal — three defects found by the dry run on the live stores,
before any test:** (1) 145 open events for 75 rows — several open orders share
one condition, so the row opens once per condition per night; (2) exposure
restarted at one day on the loop's first night — it now runs from the
condition's FIRST FILING, so the record's 11-day median age survives the
loop's birth; (3) a reopen was missed when a newer order's own finding row was
absent — findings are now looked up by CONDITION, the row's own key.

**Research vs proposal.** "Quiet" needed a rule: GREEN on each of the last 3
run days — the persistence that opens an order closes it (receipt_findings'
AMBER_PERSISTENCE_DAYS, derived); a SKIPPED night is neither quiet nor firing
(R4 clause c: a missing measurement places no bound on a fault). The untaken
alarm is bounded to the WIP cap (8) so a backlog is one condition (Kerr: a
loop graded on count closes cheap rows; this one is triaged by exposure).

**Agreement (the build):** the vault's ruling, the break test's three
conditions and the literature's two-way proof agree on the shape built; where
the session's first proposal disagreed with the vault, the vault was right.
