# R-CL1296 — four binding rulings with no kill, a survivor count, and an alarm that reaches nobody

Session A9, worktree wt-A9, 2026-12-21 (date -u). Cluster F256-RULED-BEHAVIOUR-RESIDUE#3, row CL-1296,
dispatched from batch B-2026-12-18. Builds on `research/R-CL920-ruled-behaviour-plants.md` (A13) and
`research/R-F256-ruled-behaviour-residue.md` (A1), read first and not repeated here.

## Route (R4)

**The claim, its file and quote.** Vault `05-build/open-items.md` row CL-1296: *"Four binding rulings have no
test proved to fail when the code that enforces them is gutted (R-COV-13, R-COV-14, R-EST-16, R-GOV-1), one of
them a regression (R-COV-13 was killed before and survives now), and 226 of 343 recorded gut plants survive
their citing tests; the receipt that reads this, `HC.arch.ruled_behaviour`, is SHADOW, so none of it is
raised"*. Its evidence quotes the receipt of 2026-12-10: *"renewal stopped: 170 plant(s) due and the nightly
renewed nothing since 2026-12-08 (window 2 run days)"*.

The row is five claims. Each routed separately, on the live tree at f6e6be7e/0a002ec7 (2026-12-21):

1. **R-GOV-1 and R-COV-14.** Step 2, the lens's own record: both are READINGS in
   `adaptive_apex/governance/declared_plants.py` (`READINGS`, A1, 2026-11-20): *"R-GOV-1 ... the ruled thing IS a
   test"*, *"R-COV-14 ... a rule for how tests are WRITTEN"* (V3, no plant can stand). The live receipt reads them
   `READ_NO_BEHAVIOUR 2 (R-GOV-1, R-COV-14)`, so the readings still stand on the links they were made on. The
   row counted them from the raw store, not the lens. **Answered at step 2: not a defect.**
2. **R-EST-16.** Step 2: `adaptive_apex/runtime/regime_forecast.py` `RegimeForecaster.forecast` carries the
   arithmetic, *"p_exit = max(0.0, min(1.0, base + haircut * (raw - base)))"*, and
   `tests/test_forecast_haircut.py` pins it (*"0.95 raw, base 0.5, haircut 0.5 -> 0.725. The arithmetic of the
   ruling, pinned"*), but no node there cites the id as its own, so the generic gut of the citing sites runs
   only the citing nodes (`tests/test_cl106_cited_owners.py`, a register-text test) and survives. Step 5, the
   store: every R-EST-16 row since 2026-12-03 SURVIVED. **Survives as a defect of LINKING (V1 in R-F256's
   differential), not of enforcement.**
3. **R-COV-13, REGRESSED.** Step 5, the store (`data/health/ruled_behaviour/reruns.jsonl`):
   `gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind` ASSERTED on 2026-11-20, -21, -28 and
   SURVIVED from 2026-12-03 on. Between f1519d91 and 781c8397 one commit touched the sites and nodes: 934635d0
   (F203 / R-CL794-1, RATIFIED addendum 1542), whose test comment says *"The live register has been empty since
   R-CL794-1 dropped G4-3's NOT_APPLICABLE label, so case 3's grouping can only be exercised on a plant"* and
   monkeypatches `universe_applicability.not_applicable_at_current_scope`. The killing nodes now plant their own
   register and never reach `_applicability_kind`, and with the live register empty nothing else reaches its
   BLOCKED branch: gutting it to `return None` changes nothing any test sees. Grep of `tests/` for
   `_applicability_kind`, `status_for` and `shared_unblocker` on 2026-12-21: four files, none planting a
   registered member through `classify`. **Survives every step: a REAL hole.** R-COV-13's ruled route
   (*"the universe-gated scenarios move NOT_APPLICABLE -> BLOCKED under SS46.3"*) is enforced by no test
   since 2026-12-03, through a ratified change that was right on its own terms.
4. **"226 of 343 survive".** Step 3, the provenance and its scope: `ruled_behaviour.py`'s docstring, *"a
   survivor is a candidate, 70% of which developers did not act on"*, sourced A in R-CL920 (Niedermayr 2016,
   Vera-Perez 2019), and A1's reading of 19 found 15 were links the citation failed to make and 1 a hole.
   Clause (c) checked: this is not a declared gap explaining a value, it is a measured base rate for what a
   survivor is. A count of survivors is not a count of holes. **Answered at step 3; nothing built on the count.**
5. **"SHADOW, so none of it is raised".** Step 5, the store, contradicts the row (clause (a), two owners):
   `py -3.14 tools/shadow_exit.py lines` on 2026-12-21 prints *"SHADOW EXIT HC.arch.ruled_behaviour: R-COV-13
   gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind (raised 2026-12-04, unanswered; 0
   false so far)"*. E-B (R-CL920-1, RULED addendum 1591) raises a proof alarm to amos-assistant at every session
   start, and CL-1326 (addendum 1693) puts it in the daily digest once overdue. **The alarm reached its reader
   and has gone 17 days unanswered.** That answer is the reader's act, not a build; this note gives the reading
   it needs (section "For the reader").

And one claim the routing found inside the row's own evidence:

6. **"renewal stopped" is mostly false.** The 2026-12-10 AMBER the row quotes: the receipt of 2026-12-09 reads
   `DUE 0` (live harness ledger), so nothing was due on the one night between, the starter correctly started
   nothing (`start_due_rerun`: *"nothing is due"*), and the lens called that a stop. Measured below over every
   receipt: the rule fired 8 times in 27 nights and none was a renewal that stopped.
   `renewal_stopped`'s own docstring: *"plants are due and the nightly renewed nothing in the last
   RENEWAL_WINDOW_DAYS run days"*. The renewal is DEMAND-driven (it runs only when something is due), and the
   rule reads its silence as if it were scheduled. **Survives every step: a defect in the alarm.**

## Check what exists (S3)

`tools/capability_inventory.py --check` for `ruled_behaviour`, `declared_plant`, `renewal`, `due_nights`,
`applicability_kind` (2026-12-21): the lens, the driver and the declared plants (A13, A1); `health/shadow_exit.py`
(the raised line); `health/receipt_findings.py` (AMBER persistence). No module reads the lens's prior receipts.
`shadow_exit.exit_receipts` is the precedent for reading a question's own receipts back out of the harness
ledger. `HC.nightly.task_result` owns whether the nightly ran at all.

## Own measurement (drill step 10) — measured on the live tree, 2026-12-21

Derived from data: `research/cl1296/replay_renewal_alarm.py` over the live `data/health/harness_ledger.jsonl`
(the 27 `HC.arch.ruled_behaviour` receipts, each read by its own `DUE N plant` token) and the run days of the
live `data/health/ruled_behaviour/reruns.jsonl`.

| Night | DUE | last renewal | Recorded "stopped" | Prior night(s) with DUE > 0 in window | What happened |
|---|---|---|---|---|---|
| 11-21 | 204 | none | yes | none | first night after the build: never started, not stopped |
| 11-27 | 117 | 11-21 | yes | none (11-22..26 DUE 0) | nothing was due |
| 11-30 | 34 | 11-28 | yes | 11-28 (renewed 11-28) | renewed |
| 12-07 | 9 | 12-05 | yes | 12-05 (renewed 12-05) | renewed; 12-06 DUE 0 |
| 12-10 | 170 | 12-08 | yes | 12-08 (renewed 12-08) | renewed; 12-09 DUE 0 (the row's quote) |
| 12-14 | 7 | 12-12 | yes | 12-12 (renewed 12-12) | renewed; 12-13 DUE 0 |
| 12-18 | 195 | 12-14 | yes | none (no receipts 12-15..17) | the nightly itself did not run |
| 12-21 | 7 | 12-19 | yes | 12-19 (renewed 12-19) | renewed; 12-20 DUE 0 |

The replay reproduces all 8 recorded firings (old rule: 8 of 8 matched). **None is a renewal that was due and
did not run.** The renewal store shows it ran on every night that had something due and a nightly.

R-COV-13, R-EST-16, R-LAW-2 rows: listed from both records by ruling (the table in the Route section). R-LAW-2
is new since the row (UNREACHED on 2026-12-21): its one site, `shell_law._in_trees`, is gutted and survives,
while the ruled behaviour (*"refuses the forbidden act and names the clause, report-only for one week first"*)
is `shell_law.mode_on` and is pinned by `tests/test_shell_law.py::test_the_ruled_week_reports_then_refuses`,
which does not cite the id as its own. V1, as R-EST-16.

## Differential (drill step 4)

For the four rulings:

- **H1, LINK.** A test enforces the ruling and the lens cannot see it (V1): R-EST-16, R-LAW-2. Separating
  evidence: a declared plant on the ruled line is killed by assertion by the uncited node.
- **H2, HOLE.** No test enforces it (V2): R-COV-13 since 934635d0. Separating evidence: the gut survives every
  node in `tests/` that reaches the module, and the only killing nodes were re-pointed off the function.
- **H3, NO BEHAVIOUR.** V3: R-GOV-1, R-COV-14, already read and recorded.

For the alarm:

- **A1, DEMAND-BLIND WINDOW.** The rule reads two silent days as a stop whether or not anything was due. The
  replay separates it: 7 of 8 firings follow a DUE 0 night or a first night.
- **A2, NIGHTLY ABSENT.** A firing whose cause is the nightly not running (12-18). Owned by
  `HC.nightly.task_result`, not this lens; the lens alarming on it duplicates another question.
- **A3, A REAL STOP.** A night with something due whose renewal never recorded. Zero in the replay. The rule
  must still catch it.

## Gap (R3)

**R-COV-13. Missing:** a test that puts a scenario in the applicability register and asserts `classify` routes
it BLOCKED with the shared unblocker. **Today:** the register is empty, the only killing tests plant past the
function, and deleting the BLOCKED branch fails nothing; the lens has said so since 2026-12-04.

**R-EST-16, R-LAW-2. Missing:** the link from the ruling to its enforcing test (a declared plant on the ruled
line, naming the uncited enforcing nodes). **Today:** the lens reads UNREACHED and a reader cannot tell them from
holes.

**The alarm. Missing:** the demand condition. **Today:** "renewal stopped" fires after any two quiet nights in
which something is due tonight, 8 times in 27 nights, none real, so a real stop would read like the rest.

**What the mechanism does that the check does not require.** The R-COV-13 test holds the ruled ROUTE whatever
the live register holds, so the next universe-gated scenario added is routed and checked; the check (the lens
reading ASSERTED) needs only some kill. The alarm reads the lens's own prior receipts for demand, so a stop is
named the first night after a due night that recorded nothing (one night sooner than the old rule's two), and
the nightly's absence is left to its owner.

## Classification (drill step 6)

Not a HALT class. A test, two declared plants each quoting the ruling's own words, and a health lens's alarm
rule in shadow. No money, venue, universe or compliance; no §51 or §46.3 amendment (R-COV-13's route is
re-pinned, not changed); no append-only rewrite; no external send. No new number: the window stays
`RENEWAL_WINDOW_DAYS` (2); the demand condition is a condition, not a figure. Self-resolved under Hussain's
2026-10-05 word on health-checker upgrades, provisional **R-CL1296-1** (the alarm rule). The shadow-exit
answer for R-COV-13 is the reader's (amos-assistant's, R-CL920-1), routed to it with this reading.

## Pre-mortem (drill step 7)

Assume this failed in a month:

1. The harness ledger is unreadable (a worktree, a moved store) and the alarm goes silent. Mitigation: an
   unreadable ledger is not an empty one; the rule falls back to the old window rule (plant g2).
2. The receipt's `DUE N plant` wording changes and the parser reads every night as DUE 0. Mitigation: a
   round-trip test parses `receipt_from`'s own output, shadow prefix and all (plant g3).
3. A renewal hangs with a live pid and every start is refused "a renewal is running": no rows, real stop.
   Mitigation: that is A3, a due night with no row on or after it: it fires (plant g1).
4. The R-COV-13 test passes vacuously because `classify` returns BLOCKED through another branch for the chosen
   id. Mitigation: the test asserts the shared unblocker and the register entry, and a twin node guts
   `_applicability_kind` and asserts the route is lost.
5. A declared plant's `old` text is edited away and the plant reads PLANT_UNAPPLICABLE. That is the existing
   alarm doing its job; stated, not mitigated.

## Simulation leg (drill step 13) and pre-registration (2026-12-21, A9; before any code)

No trading figure, threshold or policy moves; no `mc_` gate with an R24 literal is owed. The alarm rule is
proved on the whole population of real nights (the replay above, no seed) and on planted worlds:

- **Plants (must fire, or must read as named):**
  g1 a night P with DUE > 0 and no renewal on or after P: tonight (P+1) reads "renewal stopped";
  g2 the receipt history unreadable (None): the old window rule applies unchanged;
  g3 `due_nights` reads back the DUE count `receipt_from` wrote, in GREEN, AMBER and SHADOW form;
  p1 R-COV-13: a registered NOT_APPLICABLE scenario is classified kind NOT_APPLICABLE, route BLOCKED, register
  entry its id, unblocked by `shared_unblocker()`; under a gutted `_applicability_kind` that fails;
  p2 R-EST-16 and R-LAW-2: each declared plant applies exactly once, is not refused, and is killed by
  ASSERTION in the driver on an export (`scripts/run_ruled_behaviour.py --only R-EST-16 R-LAW-2 R-COV-13`).
- **Twins (must be silent):**
  n1 the 2026-12-21 shape: DUE 0 on the night between, the renewal ran on the last due night: no stop;
  n2 the 2026-11-27 shape: five DUE 0 nights then DUE tonight: no stop;
  n3 the 2026-12-18 shape: no receipts in the window: no stop (the nightly's absence is its own question's).
- **Population:** the replay over the 27 live nights: the new rule fires 0 times (none of the 8 old firings was
  a stop).
**Simulation leg (planted run):** tests/test_cl1296_ruled_residue.py

- **Pass, chosen a priori:** every plant and twin as stated (8 of 8 test plants and twins, p2 3 of 3 rulings
  ASSERTED on the export), and n1, n2 RED on HEAD before the change. Anything less is a FAIL and the rule is
  not changed.

## Research, graded (drill step 8)

Research leg, 2026-12-21, on the alarm rule only (the plants and the test rest on R-CL920's and R-F256's
graded tables, not re-read).

| Grade | Source (and the seller's interest) | Depth | Finding (verbatim) | Bearing |
|---|---|---|---|---|
| B | (Google staff; sells cloud services; written as principle, not measured): Beyer et al., SRE book ch. 6, sre.google/sre-book/monitoring-distributed-systems/ | full page | *"Every page should be actionable."* | a firing nobody can act on is a cost; says nothing of absence alarms |
| B | (same seller): SRE Workbook, "Alerting on SLOs", sre.google/workbook/alerting-on-slos/ | full page | *"Precision is 100% if every alert corresponds to a significant event."* / *"Recall is 100% if every significant event results in an alert."* | the old rule's precision here is 0 of 8; the fix must not buy precision with recall (g1) |
| B | (same) **argues the other way**: same page, low-traffic section | full page | *"Generate artificial traffic to compensate for the lack of signal from real users."*; low-traffic periods make alerting *"particularly sensitive to nonsignificant events"* | Google's answer to sparse demand is a steady synthetic signal, not a demand-conditioned alarm |
| B | (open-source project runbook; no seller) **argues the other way**: prometheus-operator Watchdog runbook, runbooks.prometheus-operator.dev/runbooks/general/watchdog/ | full page | *"This alert is always firing ... If not firing then it should alert external systems that this alerting system is no longer working."* | liveness should be purely time-based, whatever the demand: kept, as the nightly's own heartbeat (`HC.nightly.task_result`) |
| B | (Healthchecks.io, a paid cron-monitoring service): healthchecks.io/docs/ | full page | *"works as a dead man's switch for processes that need to run continuously or on a regular, known schedule."* | the vendor scopes time-based absence alarms to SCHEDULED jobs; the renewal is not one (by omission only) |
| B | (Prometheus project docs): prometheus.io/docs/prometheus/latest/querying/functions/ | full page | `absent_over_time` is *"useful for alerting on when no time series exist ... for a certain amount of time"* | the standard primitive is a pure time window: the old rule's shape |
| E | (peer-reviewed integrative review, scope clinical; abstract only and no replication fetched, so E by this scale, used for direction only): Cvach 2012, Biomed Instrum Technol, PMID 22839984 | abstract | *"The problem of alarm desensitization is multifaceted and related to a high false alarm rate"* | false alarms train readers to ignore the alarm: the real stop would read like the 8 false ones |
| E | the replay above | own data | the old rule 8 of 8 false over 27 nights | pre-registered population check |

No source addresses a job that runs only on demand. The leg's open question, *"whether the 'an earlier check
said work was due' condition covers a background job that should have been triggered but never was"*, is
answered by the code, not the sources: the DUE count on the receipt is computed by `due` from the tree and the
record, independently of the starter, so a night with DUE > 0 whose starter never started (or was refused, or
crashed) leaves no row on or after that night, and the next night fires (plant g1).

## Reconciliation (drill step 9)

- **Code:** the lens reads a demand-driven job's silence with a scheduled job's rule; the R-COV-13 kill rested
  on the live register's contents, which a ratified change emptied; two rulings' enforcing tests are uncited.
- **Vault:** CL-1296 reads all four as unproven and the shadow as unraised. R-CL920-1 (RULED) raises proof alarms
  to the reader; A1's readings recorded R-GOV-1 and R-COV-14 as V3.
- **Research:** time-based absence alarms are scoped to scheduled jobs (Healthchecks, Prometheus), liveness
  should stay time-based (Watchdog), and false alarms are a cost that hides real ones (SRE, Cvach).

**Where they disagree, and why.** The row and the code: the row counted two V3 readings and a raised line as
silence, because it read the raw store rather than the lens and the shadow-exit door (a stale reading of an
unbuilt-then-built intent: E-B landed after the lens). The research and the code: the time-window rule is the
literature's standard and is wrong here, because the literature's primitive assumes a schedule (an assumption
outside its scope, not overturned). Decided: demand-conditioned alarm for the renewal, time-based liveness left
to the nightly's own question, and the old rule kept as the fallback when demand cannot be read.

**Agreement:** the code (a renewal that ran on every due night with a nightly), the store (8 of 8 firings
false, R-COV-13's kill lost on 934635d0) and the research (absence alarms are for scheduled jobs; liveness is
time-based and separate; false alarms cost recall in practice) agree on the alarm change and the R-COV-13 test.
They disagree once, recorded: Google's synthetic-signal answer to sparse demand against conditioning on demand;
decided for demand because a synthetic renewal would be an hour of tests a night to prove nothing moved.

## For the reader (amos-assistant): the R-COV-13 shadow-exit line

The line *"R-COV-13 gut:adaptive_apex/scenarios/apex_harness_m11.py::_applicability_kind (raised 2026-12-04,
unanswered)"* asks whether the REGRESSED proof was a catch. The reading above says it was: the proof did not
regress because the lens misread, it regressed because the ruled route lost its last enforcing test (934635d0,
ratified and right on its own terms, emptied the register the killing tests depended on). No other check had
named that. **Recommendation: answer "caught"**, with the why *"lost enforcement: the killing nodes were
re-pointed past `_applicability_kind` when R-CL794-1 emptied the register; CL-1296 restored it with
tests/test_cl1296_ruled_residue.py"*. Its effect, by R-CL920-1 (RULED, addendum 1591): the detector gate's
prospective check for `HC.arch.ruled_behaviour` passes and the question leaves shadow at the next nightly, so
its AMBERs are raised from then on. That is why the answer is the reader's and not this build's. With CL-1472
built, the false "renewal stopped" AMBERs that would otherwise follow it out of shadow are gone (0 of 27 live
nights on the built rule).

**Break-test of the recommendation.** (1) "false" instead: the line closes, the count of false answers rises,
the lens stays in shadow, and the next real REGRESSED raises again; nothing is lost but the adoption, and a lost
enforcement would be recorded as a false alarm, which the reading contradicts. (2) "caught" before CL-1472
lands: the lens would raise a false "renewal stopped" on roughly one night in four; so the answer should follow
the build's landing, not precede it. (3) A settled ruling re-opened: none; R-CL920-1 provides exactly this door.

## Results against the pre-registration at d322fae0 (build 8a404c8c)

- **Plants and twins** (`tests/test_cl1296_ruled_residue.py`, 14 nodes): p1 3 of 3 (R-COV-13 route held, twin
  off-register, gut plant loses it); p2 2 of 2 declared plants apply and are not refused; g1 a due night with no
  renewal reads stopped the next night; g2 an unreadable history keeps the window rule; g3 the DUE count reads
  back from GREEN, AMBER and SHADOW receipts and only this question's; n1, n2, n3 silent; nothing due is never a
  stop. 11 were RED on d322fae0 before the code. **PASS.**
- **Population:** the built rule over the 27 live receipts (`due_nights` on the live harness ledger): 0 firings,
  against the old rule's 8. **PASS.**
- **p2, the driver** (`scripts/run_ruled_behaviour.py --prereg d322fae0 --commit 8a404c8c --only
  R-EST-16,R-LAW-2,R-COV-13`, 2026-12-21, recorded to `artifacts/ruled_behaviour/history.jsonl`): baseline 22
  nodes, 22 passed; 15 plants, ASSERTED 3 (the R-EST-16 and R-LAW-2 declared plants, R-COV-13's
  `_applicability_kind` gut), CRASHED 2, SURVIVED 10, no FLAKY. **3 of 3 rulings ASSERTED: PASS.**
- **The lens over this tree and both records** (2026-12-21): ASSERTED 46 (was 43), UNREACHED 0 (was 2:
  R-EST-16, R-LAW-2), REGRESSED 0 (was 1: R-COV-13), STALE 0, CRASHED 0, READ_NO_BEHAVIOUR 2 (R-GOV-1, R-COV-14,
  unchanged), NO_NODE 6, NO_SITE 22, UNCITED 34.

**Stated limits.** (1) A night with no receipt is not read as demand: three nights without a nightly then a due
night reads silent here, by design, because `HC.nightly.task_result` owns the nightly's absence. (2) `due_nights`
parses this lens's own wording; g3 pins the round trip, so a reworded receipt fails a test rather than silencing
the alarm. (3) The survivor count (226 of 343 on the row) is unchanged and is not a defect count (R-CL920's A
rows). (4) R-COV-13's kill now rests on a planted register member; it says the route is enforced for any member,
not that any member exists.

## Step 1. Each option for R-CL1296-1 broken alone on our stores (2026-12-21, A9)

R-CL1296-1 amends the window half of A1's still-provisional R-F256-1 (ledger, F256 addendum: *"PROVISIONAL
R-F256-1 ... the due rule (new, flaky, site, nodes, age)"*), so it is carried as a self-resolved reading and owes
the four steps. Each option broken alone against the 27 live `HC.arch.ruled_behaviour` receipts and the live
renewal store (`research/cl1296/replay_renewal_alarm.py`, d322fae0, the window varied by hand):

- **O1, keep the two-night window.** 8 firings in 27 nights, 0 real (the measurement table above). It names a
  real stop only on the second night. Breaks on precision: every firing so far was false.
- **O2, widen the window.** Measured: 3 nights, 3 firings; 4 nights, 3; 5 nights, 2; none real at any width.
  Every widening also delays a real stop by the same number of nights. Breaks on both precision and recall: no
  width separates a quiet night from a stopped one, because the rule never reads whether anything was due.
- **O3, make the renewal run every night (a synthetic signal, the SRE Workbook's answer to sparse demand).**
  Then O1 is sound. Cost on our store: the smallest run recorded (7 plants on 2026-12-21, `rerun.log`) still
  runs a baseline of its citing nodes in an export. Each such run re-proves plants whose bytes did not move,
  which is what the due rule of R-F256-1 exists to avoid (A1's H2: *"most of them re-proving bytes that did not
  move"*). Breaks on cost, and it re-opens a part of R-F256-1 that this row does not question.
- **O4, retire the alarm.** 0 false firings. But a renewal that hangs with a live pid is refused every night
  (`start_due_rerun`: *"a renewal is running"*), records nothing, and nothing would say so: R-CL920's pre-mortem
  item 4, *"The driver is never re-run, so every proof goes STALE"*. Breaks on recall.
- **O5, condition on demand (built at 8a404c8c).** 0 firings in 27 nights. A due night with no row on or after
  it fires the next night (plant g1). Breaks on: a night with no receipt is read as no demand (n3), which is
  `HC.nightly.task_result`'s question; a reworded receipt would read as DUE 0 (pinned by g3); an unreadable
  ledger (it falls back to O1).

## Step 2. Sources for R-CL1296-1, fetched and quoted (research leg, 2026-12-21)

Full pages fetched by the research leg; quotes verbatim. Grades as in the graded table above.

- **B, Google (sells cloud services), SRE Workbook, "Alerting on SLOs"**, sre.google/workbook/alerting-on-slos/,
  full page: *"Precision is 100% if every alert corresponds to a significant event."* and *"Recall is 100% if
  every significant event results in an alert."* Bearing: O1 and O2 have precision 0 of 8 here; O4 has recall 0;
  O5 must keep recall (g1).
- **B, the same page, arguing the other way**: *"Generate artificial traffic to compensate for the lack of signal
  from real users."* Bearing: this is O3. Its scope is low request rates on a serving system. For our renewal the
  artificial signal is an hour-class test run, which is O3's cost.
- **B, Google, SRE book ch. 6**, sre.google/sre-book/monitoring-distributed-systems/, full page: *"Every page
  should be actionable."* Bearing: none of the 8 firings had an action, because the renewal was not stopped.
- **B, prometheus-operator Watchdog runbook (open-source project, no seller), arguing the other way**,
  runbooks.prometheus-operator.dev/runbooks/general/watchdog/, full page: *"This alert is always firing ... If not
  firing then it should alert external systems that this alerting system is no longer working."* Bearing: pure
  time-based liveness is right for the thing that must always run. Here that is the nightly, and
  `HC.nightly.task_result` already holds it. Under O5 the renewal's own alarm stays demand-conditioned.
- **B, Healthchecks.io (sells cron monitoring)**, healthchecks.io/docs/, full page: *"works as a dead man's switch
  for processes that need to run continuously or on a regular, known schedule."* Bearing: the vendor scopes
  time-window absence alarms to scheduled jobs; the renewal is not one.
- **B, Prometheus project docs**, prometheus.io/docs/prometheus/latest/querying/functions/, full page:
  `absent_over_time` is *"useful for alerting on when no time series exist ... for a certain amount of time"*.
  Bearing: the standard primitive is O1's shape.
- **E, Cvach 2012 (Biomed Instrum Technol, PMID 22839984), abstract only: NOT USED** to decide; recorded for
  direction (false alarms desensitise readers).

## Step 3. Recommendation for R-CL1296-1 (2026-12-21, A9)

**Recommendation: O5, condition the renewal alarm on demand, as built at 8a404c8c**, with O1's window kept as the
fallback when the receipt history cannot be read. The reason, from steps 1 and 2:
- O5 is the only option that is both silent on all 27 live nights and names a real stop. It names it on the
  first night after a due night, one night sooner than O1.
- O1 and O2 cannot separate a quiet night from a stopped one at any width, because they never read demand.
- O3 buys O1's soundness with a nightly test run that re-proves unmoved bytes, and re-opens R-F256-1's due rule.
- O4 loses the hung renewal entirely.

The sources that argue the other way (Watchdog, synthetic traffic) are answered by scope. Time-based liveness
belongs to the thing that must always run, which is the nightly, and `HC.nightly.task_result` holds it. The
renewal runs only on demand, and Healthchecks scopes time-window alarms to scheduled jobs.

**Refined from step 1.** Three of O5's breaks are each closed by a pinned test:
- the missing-receipt night is left to the nightly's question (n3);
- the receipt wording is pinned by a round trip (g3);
- the unreadable ledger keeps O1 (g2).

The gate (step 4) must also show this holds on simulated histories beyond the 27 nights: random demand, random
nightly absences, and planted stops of random length.

## Pre-registration of the R-CL1296-1 gate (2026-12-21, A9; before the gate exists)

**Gate:** `scripts/mc_cl1296_renewal_alarm.py`, committed alone after this section and before its results.
**R24 literal** (chosen a priori): `{"N": 400, "SEEDS": (1296, 20261221), "NIGHTS": 40, "P_DUE": 0.4,
"P_ABSENT": 0.05, "STOP_LEN": (1, 5), "WINDOW": 2}`.
- P_DUE is near the live share of nights with new demand: 16 of the 27 receipts read DUE > 0.
- P_ABSENT is about the live share of nights without a nightly: 3 of the 30 calendar days from 11-21 to 12-21.

**World.** Each world is NIGHTS nights:
- A nightly runs with probability 1 - P_ABSENT.
- New demand arrives with probability P_DUE and adds to a backlog.
- A night's receipt reads DUE = backlog.
- A renewal clears the backlog and records its night, on every night with a nightly and a backlog, unless a stop
  holds.
- Half the worlds (the plants) carry ONE stop: it begins on a night with a nightly and a backlog, and lasts a
  length drawn from STOP_LEN. During the stop no renewal records.
- The other half are twins, with no stop.

**Arms.**
- C1, plants: every stop with a nightly within WINDOW nights after its first night is named by the candidate
  rule on the first such night. Stops with no nightly in that window are counted apart as unseen (n3's limit),
  not scored.
- C2, twins: the candidate fires 0 times on twin worlds, and 0 times on plant worlds outside a stop's reach.
- C3, discrimination: the old window rule fires falsely on twin worlds at least once per seed, so C2 is not
  passing on worlds where nothing could fire.
- C4, module: `ruled_behaviour.renewal_stopped` as built, fed `due_before` from the world's prior receipts,
  agrees with the candidate on every night of every world.

**Pass:** C1 100% of seeable stops, C2 0, C3 > 0, C4 100%, on both seeds. Anything less is a FAIL, and the
recommendation goes back to step 3.

## Results of the R-CL1296-1 gate (pre-registration 2d5c6aad, gate 0584b34e, 2026-12-21)

`py -3.14 scripts/mc_cl1296_renewal_alarm.py`, recorded at `artifacts/cl1296_renewal_alarm/gate_run.txt`:

| Seed | C1 caught / seeable | unseen (no nightly in window) | C2 false | C3 old rule false on twins | C4 agree / nights | Pass |
|---|---|---|---|---|---|---|
| 1296 | 181 / 181 | 3 | 0 | 2134 | 15175 / 15175 | yes |
| 20261221 | 176 / 176 | 1 | 0 | 2157 | 15191 / 15191 | yes |

**GATE GREEN.** Every arm on both seeds as pre-registered at 2d5c6aad. C3 shows the twins are worlds where a demand-blind
rule fires (about 2,100 times per seed), so C2's 0 is not vacuous. The 4 unseen stops are n3's stated limit: no
nightly ran in the window, which is `HC.nightly.task_result`'s question. **R-CL1296-1 is READY to present:**
recommendation O5 (step 3), as built at 8a404c8c.

*Dated note, 2026-12-22 (A9; the raw read addendum 1833's hand check asks for, relayed by amos-assistant):* every
web source of R-CL1296-1's step 2 was fetched RAW, its tags stripped, and each quote compared verbatim
(`research/cl1296/check_quotes_raw.py`, output `check_quotes_raw.out.txt`). **9 of 9 quotes verbatim.** The sha256
prefix of the bytes read, per source:
* SRE Workbook, "Alerting on SLOs", https://sre.google/workbook/alerting-on-slos/ — `340f148f65a7a925` (3 quotes: precision, recall, artificial traffic)
* SRE book ch. 6, https://sre.google/sre-book/monitoring-distributed-systems/ — `3117d94aca6d7422` ("Every page should be actionable.")
* prometheus-operator Watchdog runbook, https://runbooks.prometheus-operator.dev/runbooks/general/watchdog/ — `7422a6f6de0ead2f` (both halves either side of the note's ellipsis)
* Healthchecks.io docs, https://healthchecks.io/docs/ — `c29c52c01c765426` ("works as a dead man's switch ...")
* Prometheus query functions, https://prometheus.io/docs/prometheus/latest/querying/functions/ — `6cf2106b059ff0d6` (both fragments of the `absent_over_time` quote)

The SUMMARY-ONLY marks on these rows are lifted: each quote stands on the source's own bytes. No reading, option or
recommendation changes. Cvach 2012 stays NOT USED (abstract only).
