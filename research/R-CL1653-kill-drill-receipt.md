# R-CL1653 — MX-08's quarterly kill drill gets a health receipt (F20 / CL-1653)

Session A11, worktree wt-A11, 2026-12-24. Base 27fb869b4. Row logged by A3 under CL-1301's
LEFTOVERS (ledger addendum 2002).

## 1. Route (R4)

**The claim, with its file and quote:** `adaptive_apex/health/scheduled_drills.py` docstring:
*"It grades nothing and adds no health question: a drill that stops firing again is visible on
this line and the L calendar, not on a receipt (stated as a LEFTOVER of CL-1301)."*

1. Our own cached data: the live store `data/health/adversarial_runs.jsonl` holds two
   `kill_drill` rows (`KD-2026-09-16-SHADOW`, `KD-2026-12-24-SHADOW`), both PASS.
2. The failing thing's own docstring: quoted above — the module says of itself that it grades
   nothing. **Step 2 answers**: the absence is declared, and by clause (c) a declared gap explains
   the absence of a grade, not that nothing is wrong.
3. Provenance and scope: CL-1301 (addendum 2002) scoped itself to making the drill RUN.
4. Who consumes: `scripts/run_health_checker.py` prints `run_nightly_hooks`' lines;
   `reporting/l_emitter._cal` shows `calendar_line`. No CheckReceipt, so the freeze board, the
   alerts (`alerts/rules.py` reads receipts) and the fix loop never see it.

## 2. Differential

* **G1 — no receipt reads the drill store** (the row's reading). Evidence: `grep -n -i
  'kill.drill\|kill_drill\|MX-08\|adversarial_runs'` over `amos_health_checker_v10.yaml` and
  `adaptive_apex/health/*.py` finds only `scheduled_drills.py` (re-run this session at 27fb869b4).
* **G2 — an existing component-46 monitor already grades the drill, and only its input is wrong.**
  Evidence that separates: `adaptive_apex/health/monitors.py` `c46` (Q46.C1) reads
  `data/loop_state/sim_kill_switch.json` (the sandbox drill's `tripped_by`) and the switch file;
  Q46.A1 is `alive_monitor(46, "data/kill_switch.json", ...)`. Neither opens
  `adversarial_runs.jsonl`, and neither has a due rule. So G2 is false: rewiring Q46 would change
  what an existing, test-pinned monitor means (the sandbox drill is a different drill).
* **G3 — the hook's line is enough, the reader of the nightly log is missing.** Rejected: a
  printed line reaches no alert and no work order by construction (CL-114's finding for the
  freeze board, the same shape).

G1 stands.

## 3. Gap

**What is missing:** a graded receipt over MX-08's drill store with the one due rule. **What the
system does today in its absence:** a drill that stops firing or fails a leg is a line on stdout
and a date on the L calendar; nothing turns AMBER, nothing pages, the fix loop opens no row. That
is how 2026-09-16 to 2026-12-24 passed unseen (due 2026-12-15).

**What the mechanism does that the check does not require (R3):** it reads the STORE, not the
hook's lines, so a drill run by the one-touch script, by hand, or not at all is graded the same;
a failed or MISSING leg is RED by name; an unreadable date is AMBER, never a silent pass; the due
rule is shared (`scheduled_drills.drill_due_from`), so the hook and the grade cannot disagree.

## 4. Classification

None of the delegation interval's stops: no money, no venue order, no universe or compliance
change, no §51/§46.3 amendment, no append-only rewrite, no external send. **No new number in a
decision path:** the 90 days is `scheduled_drills.QUARTER_DAYS` (MX-08's "quarterly", chosen a
priori by CL-1301 and carried), and the receipt decides nothing (GATES False). Born in SHADOW
(H68), so the adoption is the detector gate's. No ruling owed.

## 5. Pre-mortem

1. *It never fires because the receipt is computed before the hook.* Pinned: the nightly
   appends it after `run_nightly_hooks` and before the ledger persist
   (`test_cl1653_nightly_appends_the_receipt_after_the_hooks`).
2. *It fires AMBER every night in a worktree or sealed copy with no store.* It reads the store
   absent as owed (AMBER) on purpose; the nightly runs on the live tree; in shadow it files
   SKIPPED "it would read AMBER". A copy without the store is an environment that cannot answer
   the question, and AMBER there is true.
3. *A drill row with a renamed leg reads GREEN.* Missing expected legs are RED by name.
4. *Shadow hides a real FAIL.* Stated LIMIT: until adopted, the FAIL is visible on the hook's
   printed line and as a would-be-alarm episode (`shadow_exit`), as for every new detector.
5. *The receipt reads the newest row in store order, not the newest date.* The writer appends
   one row per drill (`run_kill_drill.run_drill`), and `drill_due` already reads store order;
   a re-ordered store would mislead both alike (one rule, stated).

## 6. Research, graded

| Grade | Source | What it says | Bears on |
|---|---|---|---|
| A | Commission Delegated Regulation (EU) 2017/589 (RTS 6), https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R0589 — primary legal text, read in full by CL-1301's session (research/R-CL1301-kill-drill-schedule.md §6, sha256 73777e473d76); not re-fetched here | Art. 12(1) kill functionality; Art. 14(4) *"review and test its business continuity arrangements on an annual basis"*; Art. 9 annual self-assessment | the test of the kill function is itself a control that must be evidenced, not only performed |
| A (argues the other way) | Ancker JS et al., *Effects of workload, work complexity, and repeated alerts on alert fatigue in a clinical decision support system*, BMC Med Inform Decis Mak 17:36, 2017, doi:10.1186/s12911-017-0430-8 — full text, read by CL-1671's research leg (research/R-CL1671-replay-reading.md §6) | *"Likelihood of reminder acceptance dropped by 30% for each additional reminder received per encounter"* | every new alarm has a cost; a nightly repeat of a known overdue drill is a repeat alarm. Answered: one receipt a night, in shadow until adopted, and the condition ends the night a drill lands |
| A | Chromik J et al., *Computational approaches to alleviate alarm fatigue in intensive care medicine: A systematic literature review*, Front Digit Health 4:843747, 2022 — full text of the body, read by CL-1671's research leg | *"future efforts should focus more on the avoidance of clinically non-actionable alarms"* | the receipt raises only actionable states: a failed leg (fix the switch path) or an overdue drill (run it); a drill not yet due is quiet |

## 7. Reconciliation

The **code** runs the drill and prints its result; the **vault/ledger** (MX-08, addendum 283,
CL-1301's LEFTOVERS) intended a quarterly drill that is evidenced; the **research** treats the
test of a kill function as a control to evidence (RTS 6) and warns that alarms must be
actionable and not repeated without cause (Ancker, Chromik). They disagree on nothing about
WHETHER to grade; the disagreement is the alarm cost, and the build answers it with shadow, one
receipt a night, and only actionable states. The cause of the gap: an **unbuilt intent**
(CL-1301 named it as a LEFTOVER).

## 8. Own measurement

**Measured on this tree, store named:** the live tree's `data/health/adversarial_runs.jsonl`
through the shipped reader (`research/cl1653/measure_live_2026-12-24.json`): read on
2026-12-24, GREEN, `KD-2026-12-24-SHADOW` passed all 4 legs, next due 2027-03-24; read on
2027-03-24, AMBER. **Replay of the CL-1301 lapse** (`research/cl1653/replay_cl1301_lapse.json`,
store rows as of each day): 2026-12-14 GREEN; 2026-12-15 AMBER (due that day); 2026-12-23 AMBER,
8 days past. The lapse would have reached a receipt on its due day instead of nine days later by
hand.

## 9. Simulation leg

**Simulation leg (planted run):** `tests/test_cl1653_kill_drill_reading.py`, 10 nodes (plants:
failed leg RED, overdue AMBER, no drill AMBER, store absent AMBER, missing leg RED, unreadable
date AMBER, shadow cap; twin: current passing drill GREEN; the due-day boundary; the nightly
order). On HEAD 27fb869b4 the file fails at collection, the module absent
(`research/cl1653/plants_on_head.txt`); after the build all pass. No figure, threshold or policy
moves, so no `mc_` gate is owed.

## 10. Break-test

* Reused holdout, hindsight labels, small N per cell, uncounted trials, cost differences: none —
  nothing is fitted, chosen or priced.
* A settled ruling it re-opens: none — the drill stays SHADOW, the cadence stays MX-08's 90 days.
* An existing module it duplicates: none — `capability_inventory --check "kill drill"` names
  `scheduled_drills.py` (the due rule, now shared through `drill_due_from`, not copied) and
  `scripts/run_kill_drill.py` (the writer, not imported); Q46.C1/Q46.A1 read other records (§2 G2).

**Agreement:** the store, the ledger's intent and the research agree that the drill must be
evidenced on its schedule; they DISAGREE on the cost of another alarm, which the research weighs
and the ledger did not, and the build takes the research's condition (actionable only, shadow
first, one a night).

## LEFTOVERS

* The four live-lane suite tests CL-1657 names are a separate row in this cluster
  (research/R-CL1657-q41-named-skip.md).
