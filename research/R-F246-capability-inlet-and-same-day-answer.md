# R-F246 — an adopted CAPABILITY question files nothing; a same-day answer is not read; one escalation id drops the night

F246-RULED-BEHAVIOUR-UNPLANTED / CL-1382, CL-1389, CL-1421. Session A15, worktree wt-A15, 2026-12-11. Built on
1fbc6563. No ruling is read or self-resolved. The H35 class labels in `receipt_findings.HC_CAPABILITY_CLASSES`
are engineering labels, chosen a priori, on the precedent of the emitters that name theirs at the site
(`spec_scope`, `interface_questions`). CL-1326 (the exit line's delivery) is NOT built here: see Classification.

## Route

**CL-1382, the claim, with its file and quote** (vault `05-build/open-items.md` CL-1382, measured by A14 in F119 /
CL-1298 step 1, `research/R-CL1298-promotion-shadow-line.md` M8): `adaptive_apex/health/order_freshness.py`,
`mechanical_receipt_keeps`: *"The inlet's rule for a receipt: every non-CAPABILITY receipt, and the CAPABILITY
receipts that are H41 escalations"*. `adaptive_apex/health/receipt_findings.py`: *"CAPABILITY is excluded here - it
has its own inlet with gap classes"*.

Step 1 (our data): A14's M8 measured the drop. Step 2 (the owner's docstring): the exclusion's stated ground is the
CAPABILITY pass's gap-class receipts and *"the 700-finding disclaimer storm it prevents"*. Step 3 (provenance and
its scope): the spec, `amos_health_checker_v10.yaml` H34: *"Its findings are never freezes - work orders and owner
asks only."* **Clause (a): the spec says a CAPABILITY finding IS a work order, the inlet files none for an `HC.`
question on that checker. The contradiction is the finding.** The scope of the docstring's ground is the `CAP.`
receipts, not the 32 `HC.` families (measured below). Answered at step 3.

**CL-1389, the claim, with its file and quote:** `adaptive_apex/health/shadow_exit.py` module docstring:
*"`state`: ... with today's empty receipt appended so an answer given today is read."* Step 2 contradicts step 5
(A14's gate record `artifacts/cl1298_promotion_line/gate_run1.json`, arm X kind A, 40 of 40 worlds: a "false" left
its key open on the answer day). Read further at step 2: `ruled_behaviour.shadow_exit_lines` appends a receipt's
lines BEFORE it applies the answers read on that receipt (`lines.append(sorted(open_))` then the answer loop).
Answered at step 2.

**CL-1421** (logged this session through the door, vault CL-1421, K05): `receipt_findings.finding_from_receipts`
reads `lead.question_id.split(".")[2]` as the gap class; `adaptive_apex/health/learning_health.py`
`escalation_receipts` writes `question_id=f"H41.L{esc.level}.{esc.finding_class[:40]}"`. Two owners disagree on
the third segment (clause (a)). Answered at step 5: the store shows `HC.section.mechanical_findings...` ERROR on 8
run days.

## Differential

CL-1382:
- **G-a, the inlet's rule is keyed on the checker when its ground is the receipt family.** Evidence for: tonight
  83 `CAP.*` AMBER (the storm) and 3 `HC.*` AMBER share the checker; only the first have the gap-class inlet
  (`capability.capability_finding` builds `CAP.<class>` ids).
- **G-b, the HC modules stamp the wrong checker** (as `assignment_health.py` chose ARCHITECTURE, *"so a
  CAPABILITY receipt here would file no order"*). Evidence against as the fix: H34 makes CAPABILITY findings work
  orders, so the checker is right and the inlet is wrong; restamping 32 families renames every defect key
  (`F-MECH-CAPABILITY-...`) and resets persistence on the ledger. `assignment_health`'s choice is the workaround the
  gap forced, recorded in its own docstring.
- **G-c, the authority gate is the missing reader** (`authority_gate.effective_outcomes` skips CAPABILITY). Evidence
  against: its docstring: *"Checkers with no drill suite (CAPABILITY, HARMONY, ...) have no rung: AMBER-only, which
  is the ladder operating."* That is ruled behaviour; a CAPABILITY RED filing on persistence is the ladder. Not
  touched.

Chosen: G-a. `fix_loop.py diagnose` does not apply: these are vault rows the checker never opened (`take` refuses:
*"only the checker opens rows"*), as for CL-1396.

CL-1389: G-a, the docstring is right and the read point is wrong; G-b, the rule is wrong. The rule is the gate's
proved candidate (R-CL920-1, addendum 1591, `--module` proof); changing it re-opens a ruling. Chosen: G-a, fix the
read point in `state` only.

CL-1421: G-a, the reader should not take a non-class as a class; G-b, the writer should key by class. The writer's
key is what makes two L3 reviews on the same component one condition (`defect_key`); changing it renames every
standing H41 key. Chosen: G-a.

## Gap

**CL-1382.** Missing: a route from an ADOPTED `HC.` question on the CAPABILITY checker to a finding. Today: its
RED/AMBER receipt is written with finding_id None night after night; no finding, no work order, no fix-loop row.
**What the mechanism does that the check does not require:** it gives each such finding the H35 class and H43
choice the record layer demands, from a table pinned complete over every module that stamps CAPABILITY on an HC
question, with the spec's fix class by gap class (runbook entry 19); and it leaves SKIPPED (shadow) and `CAP.`
receipts where they were.

**CL-1389.** Missing: a read point after today's answers. Today: an answer given today leaves the line raised for
the rest of the day, and the door accepts a second answer to the same key that day (measured on HEAD by the plant
`test_p1_the_door_refuses_a_second_answer_on_the_same_day`, which did not raise).

**CL-1421.** Missing: a class for an escalation keyed on a component. Today: the section raises and every mechanical
finding of the night is lost.

## Classification

CL-1382, CL-1389, CL-1421: none of money, a venue order, the universe or compliance, a §51/§46.3 amendment, an
append-only rewrite, an external send, or a new number in a decision path. The inlet reuses
`AMBER_PERSISTENCE_DAYS`. In the class table, every label is a choice among H35's own thirteen, and the level map
uses the names the inlet already gives. Engineering.

**CL-1326 is not built in this commit.** Its mechanism is an escalation of an unanswered exit line past its reader:
a new path to the notifier, which is an external send, and an age figure, which is a new number. Drill step 6:
park it for the sitting. It goes to amos-assistant with a recommendation.

## Pre-mortem

"This failed in a month: why?" (1) A new HC module writes CAPABILITY and no one classifies it. P2 fails the suite,
and at runtime the finding still files, as G11 "escalate", saying the class is owed. (2) The added orders swamp the
queue. Measured: at most 10 a day over 97 run days, and 3 a day today; WIP_CAP still caps the queue. (3) A class
is wrong. It is a label on a work order, never a freeze (H34); the order's reader reclassifies it. (4) The read
point opens a key. It carries no alarms, and the rule opens keys only from alarms (twin
`test_twin_an_unanswered_key_stays_raised_today_and_tomorrow`).

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | `amos_health_checker_v10.yaml` H34 and H35 (the governing file, G3) | CAPABILITY findings are "work orders and owner asks only"; "every CAPABILITY finding is classified into exactly one gap class G0-G12 ... before a work order is cut" | the spec this code serves |
| A | same file, runbook entry 19 | "fix_class: by gap class (G1 R / G2 D / G3-G4 C / G5-G12 G or I)" | used verbatim for the HC findings' fix class |
| A | `adaptive_apex/health/finding.py` `__post_init__` (the code that runs) | a CAPABILITY finding without a gap class or a decision raises FindingMalformed | the record layer |
| B | The other way: `order_freshness.py`'s own I24 docstring (the estate's earlier build, nothing sold) | "nothing else about the CAPABILITY exclusion moves (the 700-finding disclaimer storm it prevents stays prevented)" | met: `CAP.` receipts stay out; the replay adds no `CAP.` finding |
| B | Beyer et al., *Site Reliability Engineering* (Google, 2016), ch. 6 "Monitoring Distributed Systems" (NOT fetched this session; stated from the text's well-known rule; Google sells cloud operations) | every page should be actionable and represent a condition someone must act on | why persistence stays: an AMBER files only after AMBER_PERSISTENCE_DAYS |

## Reconciliation

Code (what runs) drops the HC family; vault (what was ruled) says, through H34, that CAPABILITY findings are work
orders; research (SRE) says alarm only on actionable, persistent conditions. Why they disagree: an **unbuilt
intent**. I24 widened the exclusion for H41 only, and the 32 HC families arrived on this checker afterwards
(`HC.reach` and `HC.field_reach` 2026-10-04, `HC.fixloop.untaken` 2026-10-14). No one revisited the exclusion.
Reconciled: keep the HC family on RED/AMBER/ERROR, with persistence. CL-1389: a **stale document**. The docstring
described a read the code never gave. CL-1421: two owners disagree on one field.

## Own measurement

Measured on this tree, derived from data: the live root's `data/health/harness_ledger.jsonl` (77,002 rows on
2026-12-11, read-only copy).
- CAPABILITY receipts: 38,496. Families tonight: `CAP.*` 83 AMBER, `REPLAY.*` 20 AMBER, `HC.*` 3 AMBER
  (`HC.field_reach`, `HC.fixloop.untaken`, `HC.reach`), 31 SKIPPED. Thirty-two HC families on the checker; 12 HC ids
  ever read bad.
- The inlet replay, day by day over all 97 run days 2026-09-04..2026-12-11, old rule against new: errors 0 (HEAD:
  8 nights raised, CL-1421), findings lost 0, added at most 10 on any day, on 62 days, all `F-MECH-CAPABILITY-HC.*`
  (`field_reach` 60 days, `reach` 57, `fixloop.untaken` 52, `protocol.*` and `components.vetted` in October).
- `HC.section.mechanical_findings...` ERROR on 2026-10-11, 10-18, 10-25, 11-01, 11-08, 11-22, 11-29, 12-06.

## Simulation

**Simulation leg (planted run):** tests/test_cl1382_capability_inlet.py

And `tests/test_cl1389_shadow_exit_same_day.py`. No mc_ gate. No figure or threshold moves. The policy that moves
(which receipts the inlet keeps) is replayed on every recorded night of the real ledger above, which covers more
than a simulated world could. On HEAD 1fbc6563, P1 and its RED variant failed at the dropped receipt and P2 at the
missing classifier. The CL-1421 plant raised FindingMalformed. The four CL-1389 P1 plants failed against HEAD's
module (loaded from `git show`). Every twin passed on HEAD.

## Break-test before adopting

Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: n/a, because no estimate is
made. The replay is a full census, not a sample. **A settled ruling it re-opens:** none. R-CL920-1's rule
(`ruled_behaviour.shadow_exit_lines`) is unchanged and pinned by
`test_twin_the_gates_rule_still_records_lines_before_answers`. The authority ladder is unchanged. I24's storm
exclusion holds. **An existing module it duplicates:** `tools/capability_inventory.py --check "gap class"` and
`--check gap_class` name no question-to-class map. `capability.capability_finding` builds `CAP.` findings from a
gap pass, not from receipts. **A peer's record it moves:** A14's `scripts/mc_cl1298_promotion_line.py` arm I pins
`capability_kept is False` as the defect. Rerun, it now reads True, which is the outcome its option D waits on. A14
is told through amos-assistant.

## Follow-up (not built here)

CL-1326, parked for the sitting (Classification). The CL-1389 row's second clause (a cleared episode's key stays
raised beside a restart's) is stated design in `shadow_exit.lines`, unchanged. The fault door raises KeyError
instead of refusing when a shared-locus draft has no `related` (`row_relations.relation_text`), seen while logging
CL-1421.

**Agreement:** code, vault and research agree once the exclusion is read at its own scope: the spec makes a
CAPABILITY finding a work order, the code dropped a family the exclusion was never about, and SRE practice keeps
the persistence rule that guards against noise. They disagree on one thing, which stays open: whether these HC
questions should sit on CAPABILITY at all (G-b). That is left as built, because H34 fits them.

## Dated addition, 2026-12-11 (same session, after the clear): CL-1326 BUILT as RULED, and the S1 red of f7c4de8c cured

**Ruling.** CL-1326 RULED by Hussain, ledger addendum 1693, *"yes"*: an exit line unanswered after
AMBER_PERSISTENCE_DAYS reaches him as one line in the existing alerts digest. The Classification above (an
external send and a new number) is answered by that ruling: the digest is the existing channel, and the age is
the estate's own figure, reused (`receipt_findings.AMBER_PERSISTENCE_DAYS` = 3, chosen a priori there: "one day a
pause, two a coincidence, three a condition"). No new number.

**Gap.** An unanswered exit line reached only its reader's session start (`tools/hooks/session_start`), with no
age, so a line the reader kept not answering was seen by no one else. Measured on the live stores 2026-12-11: 6
exit lines raised, all 6 unanswered for 7 to 52 days (`HC.governance.assignments` since 2026-10-20, 1100 more
keys behind it).

**Mechanism.** `shadow_exit.overdue_lines` / `digest_lines`: one line per exit line (per question, its oldest
key, the unit `lines` already shows), once its age reaches the figure, carrying its age, the count of keys
behind it, the false count and its reader. `alerts.rules.digest` appends them; a failure to read is named
(`shadow exit: UNREAD`), never silent. It reads the same `state` the session start reads, so the two can never
disagree. What it does that the check does not require: it ages the line, names how many keys wait behind it and
who owes the answer, and names its own read failure.

**Plants.** `tests/test_cl1326_shadow_exit_digest.py`: P1 and P1b RED on 0dc82f75 (absent), twins (younger,
answered, one line per question, the figure is the estate's, an empty store adds nothing) green; 7/7 after.

**S1 red of f7c4de8c (found by A10, relayed by amos-assistant).** `HC_CAPABILITY_CLASSES` wrote eight families
as quoted prefixes ending in a dot; `detector_changes.unclaimed_questions` reads every quoted `HC.` literal in
the health package as an ASKED question, so the census saw eight unclaimed questions and three tests went red
(`test_health_detector_changes`, `test_protocol_lens`, `test_question_proof`). A family is not a question: they
are now written `HC.x.*`, and `hc_capability_class` reads `.*` as "this node or its subtree", the same matching
as before. No test changed. Drill step skipped: step 18's focused set was run without `--scanners`, which is
what selects those three; this build ran it with them.

**Agreement:** code (the digest has carried every other "seen by no one" condition as a line: closes, disk,
self-healed loops), vault (addendum 1693) and the SRE rule already graded above (a page must be actionable;
persistence before escalation) agree. No disagreement found.

**The focused set's own finding (2026-12-11, first run with `--scanners`, 1704 passed, 1 failed).**
`tests/test_cl544_nul_tail_readers.py::test_no_standing_loop_reads_a_row_store_unguarded` named four per-line
parses the digest's standing loop now reaches: `detector_changes.load_history`, `ruled_behaviour.read_history`,
`shadow_exit.read_answers`, `shadow_exit.read_rows`. OWN, and a real gap, not the census's quirk: on a hard
stop's NUL tail the first would raise (the digest would print `shadow exit: UNREAD` every day until the store
was repaired) and the other three would drop the row a restarted loop glued onto the NULs (CL-544's I3/I7).
All four now read through `governance/jsonl_rows` (`rows` for the strict one, keeping its raise on a whole
non-JSON line; `lines` for the three that skip a bad line, keeping their policy). On an undamaged store
`lines` is the identity, so nothing read today changes. The census's declarations were not touched.
