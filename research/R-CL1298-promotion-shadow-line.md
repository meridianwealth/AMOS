# R-CL1298 — the shadow-exit line "HC.release.promotion since 2026-10-30": was it a catch?

Session A14, worktree wt-A14, F119-S28-RELEASE-FLOW / CL-1298, 2026-12-10. Taken at amos-assistant's word
("yes, take it ... answer nothing and adopt nothing"), under Hussain's hold in ledger addendum 1609 item 15:
*"yes have the checked properly and use the two way ratchet system to thoroughly check things and breaktest it
once done so we know what we are ruling on"* (LEFTOVER R-CL920-1). This note is that check for ONE of the six
lines. It answers nothing: the answer is the reader's (`tools/shadow_exit.py answer`), after Hussain rules.

**The question put to the sitting.** The shadow exit (`adaptive_apex/health/shadow_exit.py`, F246 / CL-1054,
faf8cb11) raises the key `HC.release.promotion since 2026-10-30` to its reader, amos-assistant, at each session
start. A "caught" answer passes the detector gate's hand-typed prospective check (`detector_changes.by_exit`)
and the question leaves shadow at the next nightly; a "false" answer keeps it in shadow and counts one false.

**Route (R4) for CL-1298's own defect claim.** The register row says *"Promotion has been attempted every night
since, but nothing re-reads that evidence or adopts the detector"*. Step 2 of the routing (the owner's
docstring) contradicts it: `adaptive_apex/health/shadow_exit.py` says *"`caught_by_question`: what
`detector_changes.gate` reads as the prospective check: a "caught" answer on a raised line passes it, and the
question leaves shadow at the next nightly with no flag typed."* By clause (a) the contradiction is the finding:
the re-reading exists and has raised this line since 2026-12-04; what is missing is the reader's answer, held
by ruling, and (step 1 below) any reader of the alarm once adopted.

## 1. Step 1: each option broken alone on our stores

**Four-step: step 1 of 4**

Measured on this tree against the LIVE root `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod` with
`research/measure_cl1298_promotion_line.py` (read-only there); the record is
`artifacts/cl1298_promotion_line/step1_run1.json` (reading day 2026-12-10). Derived from data, the stores
named on each line.

**The measurements.**

- **M1, is the would-be alarm TRUE each night** (`data/health/harness_ledger.jsonl`, 38 receipts of
  `HC.release.promotion`; `data/governance/promotion_acts.jsonl`, 34 attempts). 2026-10-29 reads *"no promotion
  was ever attempted"* (the attempt that night was started after the receipt was written, as the module's
  docstring says: *"Tonight's receipt therefore reads the attempt the PREVIOUS night started"*). Every one of
  the 37 nights 2026-10-30..2026-12-10 reads SHADOW *"it would read RED"*, and on each the chain's newest
  attempt before it was a `promotion_fail` or `promotion_lost`: 37 of 37 agree. Attempt kinds: promotion_fail
  32, promotion_lost 2, PROMOTE 0. The newest receipt carries 10 findings, the first *"current release
  r20261207-0ba5bb7 was built UNPROMOTED (--unpromoted) and is ADOPTED"*, and *"RED DAY: the attempt on
  c14bfb3ecda2 (2026-12-09) FAILED - 36 uncarried failure(s)"*.
- **M2, the adopted releases** (`data/governance/release_acts.jsonl`, 15 rows). Five `release_adopt` rows
  (2026-10-29, 11-11, 11-19 twice, 12-08), every one carrying "interim". The parser read no release name from
  the rows' fields (stated: the field is not named `release` or `name`); the unpromoted adoption is read from
  the receipt itself and from CL-1092's measured note (*"every adoption typed by hand on an interim basis, none
  from a promoted commit"*).
- **M3, the work-order key if adopted** (`receipt_findings.finding_id_for` on each would-RED receipt re-graded
  RED). One id for all 37 nights: `F-MECH-CAPABILITY-HC.release.promotion`. The key is the question, not the
  day, so a standing RED would be one condition, not 37.
- **M4, what it would freeze.** Component 50 ("Harness itself") sits in loop CROSS-CUTTING, which
  `freeze_board.SCOPE_OF_LOOP` does not scope: an adopted RED freezes nothing.
- **M5, does anything else raise it tonight.** On 2026-12-10 no adopted question raises the promotion line.
  Two receipts mention promotion and are not it: `CAP.G8.adaptive_apex/health/promotion_judge_che` (AMBER, an
  orphan module) and `HC.repeat_failure` (AMBER, *"102 station(s) failing cycle after cycle"*, read off the
  promotion record's gate return codes, not the line).
- **M6, the exit as it stands** (`data/health/shadow_exit_answers.jsonl`: 0 rows, the store has never been
  written). Raised key `HC.release.promotion since 2026-10-30`, raised 2026-10-30, 0 false. The detector gate
  on the record as it is: NOT adopted, failing check `prospective_pass` only. With a planted "caught" (never
  written): adopted. With a planted "false": not adopted.
- **M7, was the episode UNSEEN** (the gate's T3). Registered 2026-10-28 (`REGISTERED_ON`, commit 6ce4028c);
  first attempt 2026-10-29; first would-alarm 2026-10-30. Its registration evidence was *"the live reading of
  2026-10-28: SKIPPED - no promotion was ever attempted"*: the lens was written before any attempt existed, so
  the RED day it has read since could not have shaped it.
- **M8, who would READ an adopted RED.**
  (a) `order_freshness.mechanical_receipt_keeps` on an adopted RED receipt of this question: **False**. The
  receipt's checker is CAPABILITY (`release_promotion._receipt`), and the inlet keeps *"every non-CAPABILITY
  receipt, and the CAPABILITY receipts that are H41 escalations"*. No finding, no work order, so no fix-loop
  row (the fix loop opens rows from work orders).
  (b) `authority_gate.effective_outcomes` skips it: *"if r.checker == "CAPABILITY" or r.outcome not in ("RED",
  "AMBER"): continue"*.
  (c) Freeze scope: none (M4).
  (d) On 2026-12-10, 32 HC.* question families wrote CAPABILITY receipts; the two adopted ones reading AMBER,
  `HC.field_reach` and `HC.fixloop.untaken` (AMBER on each of the 9 run days 2026-12-02..12-10), carry no
  finding id, and neither appears in `data/health/findings.jsonl` or `data/health/work_orders.jsonl`.
  (e) RED question ids a day: 8 on every run day 2026-11-26..12-08 except 2026-12-01 (1), then 7 and 6. The
  L-emitter's status (`l_emitter._status`) reads "attention" on ANY RED, so it already reads "attention".
  **This is logged as CL-1382** (K04, F246-RULED-BEHAVIOUR-UNPLANTED, owner A15; vault 75885291, door lines
  46e49c4f): adoption on this checker changes the receipt's word and nothing that reaches a person.

**Option A: "caught" now (adopt).** Broken on M8: the catch is true (M1, M7) and adoption passes the gate (M6),
but the adopted RED reaches no inlet, no gate, no freeze and no changed status word. What it DOES change: the
receipt reads RED instead of SKIPPED (`crew_projection._post_health` names the day's newest RED receipt, so it
can surface there when it is the newest), and the exit line stops repeating. CL-1298's consequence (*"invisible
to every alert"*) is NOT ended by A alone. A does not break on harm: M4 and M8(b) show it can freeze or gate
nothing.

**Option B: "false" (stays in shadow, one false counted).** Broken on M1: 37 of 37 would-RED nights agree with
the promotion chain, and CL-1092's own measurement agrees (PROMOTE 0 of 34). Calling a true alarm false records
a false alarm against a correct detector, and the false count is what the exit weighs against it later.
Unbroken on nothing: no store supports "false".

**Option C: hold the line unanswered until a promotion passes, then judge.** Broken on M1 and CL-1092: no
promotion has passed in 34 attempts and the sweep that would let one pass is open (CL-1092, its nightly gate
reds). The detector exists to say exactly the state C waits out; holding it in shadow for the duration of the
condition it was built to raise inverts it. The line also keeps repeating at every reader session start (one
line, not a flood: `shadow_exit.lines` collapses a question to its oldest key).

**Option D: "caught" now, and CL-1298 stays OPEN until CL-1382 gives the adopted RED a reader.** A's act, with
the disposition split: the exit's question (was it a catch) is answered on M1/M7; CL-1298's consequence is
carried by CL-1382, which owns the inlet. Broken on: a settled ruling it re-opens? No: the hold (1609 item 15)
asks for this check before the answer, and D answers only after the ruling. An existing module it duplicates?
No code. The break that stands: D makes CL-1298's close depend on another cluster's row (F246, A15), so
CL-1298 cannot close in F119's next close unless CL-1382 lands first.

## 2. Step 2: the sources, graded and quoted

**Four-step: step 2 of 4**

Gathered by a research-leg agent on 2026-12-10, external sources only. **Stated limit on every quote below:**
each came back through WebFetch, which passes the page through a summarising model. The words in quotation
marks are what that tool returned as verbatim; they were not compared byte for byte with the raw page.
Grades: A peer-reviewed; B practitioner, self-published (what they sell named); C marketing or anecdote;
E worth pre-registering.

| Grade | Source | Verbatim quote (full text) | Bears on |
|---|---|---|---|
| B (Google SRE authors; Google sells Google Cloud operations tooling) | Beyer et al. 2016, *Site Reliability Engineering*, "Monitoring Distributed Systems", https://sre.google/sre-book/monitoring-distributed-systems/ | "Does this rule detect an otherwise undetected condition that is urgent, actionable, and actively or imminently user-visible?" and "Every page should be actionable." | the promotion criterion: undetected, actionable |
| B (same) | Beyer et al. 2016, *SRE Book*, "Monitoring Distributed Systems", https://sre.google/sre-book/monitoring-distributed-systems/ | "When pages occur too frequently, employees second-guess, skim, or even ignore incoming alerts" | standing reds, fatigue |
| B (same) | Google 2016, *SRE Book*, "Practical Alerting", https://sre.google/sre-book/practical-alerting/ | "All other alerts should be retained as informational data for status dashboards." | argues the other way from Ewaschuk: a true, non-paging condition still has value |
| B (same) | Google 2018, *SRE Workbook*, "Alerting on SLOs", https://sre.google/workbook/alerting-on-slos/ | Precision: "The proportion of events detected that were significant." Recall: "The proportion of significant events detected." Reset time: "How long alerts fire after an issue is resolved." | what 37 nights can and cannot measure |
| B (same) | Google 2018, *SRE Workbook*, "Monitoring", https://sre.google/workbook/monitoring/ | "you need to have confidence that when the metric passes a certain threshold, the correct engineers will be alerted." | an alert with no responder fails what a rule is tested for |
| B (Rob Ewaschuk, Google SRE, self-published Google Doc; sells nothing directly, employer Google) | Ewaschuk, "My Philosophy on Alerting", https://docs.google.com/document/d/199PqyG3UsyXlwieHaqbGiWVa8eMWi8zzAn0YfcApr8Q | "Every page should be actionable; simply noting "this paged again" is not an action." and "Remove or tune cause-based rules that are noisy or persistent or otherwise low-value." | **argues against promotion**: a persistent alert is to be removed or tuned |
| A (peer-reviewed, PLOS ONE; single site) | Drew et al. 2014, "Insights into the Problem of Alarm Fatigue with Physiologic Monitor Devices", https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0110274 | "Alarm fatigue occurs when clinicians are desensitized by numerous alarms, many of which are false or clinically irrelevant." | standing reds; out of scope for TRUE alarms in software |
| A (peer-reviewed systematic review) | Chromik et al. 2022, Frontiers in Digital Health, https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2022.843747/full | alarms "clinically irrelevant, i.e. technically true but not actionable." and "Solely reducing the number of alarms might not resolve the problem of alarm fatigue" | a true condition with no action is a fatigue cause, not a credit |
| A (peer-reviewed; replication of this effect not checked) | Ancker et al. 2017, BMC Med Inform Decis Mak, PMC5387195, https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5387195/fullTextXML | "With each 5% increment in proportion of BPAs that represented within-patient repeats, the likelihood of BPA acceptance dropped by 10% (IRR = 0.90; p < .001" | **argues against**: repeated alerts on one subject lose response |
| B (Elastic sells Elastic Security) | Elastic docs, "Validate and test rules", https://www.elastic.co/docs/solutions/security/detect-and-alert/validate-and-test-rules | "Use the rule preview feature to test your rule's query against a historical time range before enabling it." and "For example, a range of 7 to 14 days captures both weekday and weekend patterns." | how long a shadow run: a cycle, chosen, not derived |
| C (vendor blog about its own feature) | Panther 2025-12-18, https://panther.com/blog/introducing-a-safer-smarter-way-to-launch-detections | new detections "run silently for a minimum period" | a shadow ladder exists in practice; no figure |
| B (open community specification; nobody selling) | SigmaHQ, Sigma Rules Specification, "Status", https://github.com/SigmaHQ/sigma-specification/blob/main/specification/sigma-rules-specification.md | `stable`: "the rule is considered as stable and may be used in production systems or dashboards." | a maturity ladder with no stated graduation criterion |
| C (press interview; the monograph not read) | Vaughan, Times Higher Education 1996-03-22, https://www.timeshighereducation.com/node/7434 | "Behaviour that outsiders see as objectively deviant can become normal and acceptable to people inside the organisation." | standing reds normalised; the analogy to a red board is ours |
| ABSTRACT ONLY, **NOT USED** | Hanley & Lippman-Hand 1983, JAMA 249:1743 (the rule of three) | not quoted | would bound a false rate only for independent trials; 37 nights of one standing condition are not |
| NOT USED (not open access, not read) | Cvach 2012; Sendelbach & Funk 2013 | not quoted | n/a |
| E, NOT USED (no source found) | none found | no source measures the marginal effect of one more red on a board already showing 6 to 8 standing reds | worth pre-registering, not here |

**What the sources settle for this line.**
1. **They agree an alert's value is the action and the responder** (SRE "Every page should be actionable",
   the Workbook's "the correct engineers will be alerted", Chromik's "technically true but not actionable").
   That is CL-1382's finding in their words: adopting this question gives it no responder (step 1 M8).
2. **They disagree on a true signal with no action**: SRE "Practical Alerting" keeps it as dashboard data;
   Ewaschuk says remove or tune a persistent one; Ancker measures that repeats wear response down. On our
   store the adopted receipt files ONE condition keyed on the question (step 1 M3), so it is a standing
   record, not a nightly repeat page; the repeat risk Ancker measured lands only if CL-1382's fix routes it
   as a page each night.
3. **None gives a statistical count for promotion.** 37 nights of one standing condition measure PRECISION
   (37 of 37 true), not recall, detection time or reset time (the Workbook's attributes): the condition has
   never started fresh or cleared live. Those are covered only by the detector's own planted worlds
   (`scripts/mc_git_promotion.py` arm R), which step 4 re-runs.
4. **Vaughan's normalisation reading applies to option C**: a known-true red held silent while every
   release is adopted "interim" is the pattern she names.

## 3. Step 3: the options refined, and the recommendation

**Four-step: step 3 of 4**

**Refined after steps 1 and 2.**
- **A ("caught", CL-1298 closed on it)** is dropped. Step 1 M8 shows the adopted RED reaches no inlet, and
  step 2's sources agree that an alert's value is its responder ("the correct engineers will be alerted"). A
  close on A would mark the consequence ended when it is not.
- **B ("false")** is dropped. Step 1 M1 has 37 of 37 nights true against an independent store, and no
  source treats a true condition as a false alarm. Chromik's term for it is "technically true but not
  actionable", a property of the routing, not of the detector.
- **C (hold until a promotion passes)** is dropped on step 1 (no pass in 34 attempts, CL-1092 open) and on
  Vaughan's reading in step 2: the known-true red held silent while each release is adopted "interim".
- **D is refined to D'.** The reader answers "caught" on the raised key, after Hussain's ruling and only then.
  CL-1298 stays OPEN, carried by CL-1382 (the inlet, F246, A15), and CL-1298 closes when an adopted CAPABILITY
  RED of this question files a work order on the live store. The repeat-alert risk that Ewaschuk and Ancker
  name is checked where it would arise, in CL-1382's build: one condition keyed on the question (M3), never a
  nightly page.

**RECOMMENDATION: D'.** Answer "caught" on `HC.release.promotion since 2026-10-30` once ruled, and keep CL-1298
open until CL-1382 routes the adopted RED.
**Reason:** the episode is unseen (M7) and true every night against the promotion chain (M1), so "caught" is
the truthful answer the exit's rule asks for. The answer harms nothing: it can freeze or gate nothing (M4,
M8(b)). CL-1298 is about the alarm reaching someone, and only CL-1382 can deliver that.

**Break-test of D' (the seven items).**
1. **Reused holdout:** none. The lens was registered 2026-10-28, before any attempt existed (M7), so the 37
   nights could not have shaped it.
2. **Hindsight labels:** the "true" label for each night is the promotion chain's own row, written by the
   attempt at the time (`promotion_acts.jsonl`). It is not a label assigned now.
3. **Small N per cell:** STANDS, stated. The 37 nights are ONE episode of one standing condition, so they
   measure precision only (step 2, point 3). Recall, detection time and reset time are unmeasured live. The
   exit's ruled rule (R-CL920-1 E-B) asks for one caught unseen instance, which is what this is. The
   start-and-clear behaviour rests on the detector's planted worlds, re-run in step 4.
4. **Uncounted trials:** one line of six is judged here. The other five stay held under 1609 item 15 and are
   not counted or answered by this note.
5. **Cost differences:** none. No money, order or venue path is touched.
6. **A settled ruling it re-opens:** none. The hold (1609 item 15) is honoured: this note answers nothing.
   E-B's "a reader's caught adopts" is applied as ruled.
7. **An existing module it duplicates:** none. No code is proposed; the inlet gap is CL-1382's, not built here.

## 4. Step 4a: pre-registration of the R-24 two-way ratchet

**Four-step: step 4 of 4 (pre-registration, committed before any gate code)**

**The gates.** The gate under test is `scripts/mc_git_promotion.py`, an EXISTING gate. Its arm R is the
detector's own ratchet (plants RED or AMBER, twins GREEN), pinned here by its git blob
`d0644dfa0e74ebd3c3463a60e4461209615beaa4` and unchanged at the results commit. This test's own gate is
`scripts/mc_cl1298_promotion_line.py`, the wrapper, committed ALONE after this pre-registration and before the
results. It runs four arms. It fits nothing to data, writes nothing under the live root, and writes its record
through `gate_report.write_record` to `artifacts/cl1298_promotion_line/`.

**Seeds.** Fixed seeds 11, 23 and 47, plus the fresh seed 1298 (chosen a priori: the row's number, never run
before this pre-registration). Arm D passes the fresh seed with the pinned gate's `--seed 1298`.

**Deciding inputs:** X_worlds, L_live_receipts, D_runs, I_probes

Each input's decisions are counted by `prereg_feasibility.require` before any outcome is scored, floor 1
(FLOOR):
- X_worlds = 4 seeds x 50 worlds = 200. The count of 50 is chosen a priori: enough for each of the five world
  kinds below to appear about 10 times a seed.
- L_live_receipts = the live root's `HC.release.promotion` receipts, 38 on 2026-12-10.
- D_runs = 2 (fixed seeds, then the fresh seed).
- I_probes = 2.

**Arms and predictions.** Every prediction is all-or-nothing: one failing world fails its arm. The materiality
of each arm's fail is stated with it.
- **D, the detector ratchet (P1).** The pinned `scripts/mc_git_promotion.py` exits 0 on its fixed seeds and
  again with `--seed 1298`. Its own invariants P1-P6, arm R included, hold. *Material:* a fail means the
  detector itself misreads a plant or a twin, so "caught" would adopt a broken lens and D' is withdrawn.
- **X, the exit's two-way ratchet on synthetic histories (P2).** Each world has a registration day R and one
  of five histories, each run through `shadow_exit.state`, `detector_changes.by_exit` and
  `detector_changes.gate`:
  (U) a quiet run day after R, then would-RED nights. PLANTED ALARM: exactly one raised key,
  `"HC.release.promotion since <first would-RED day>"`.
  (S) would-RED from a day on or before R. Standing condition: no key.
  (H) healthy twin, quiet every night: no key.
  (C) an episode that clears for one quiet night and restarts: the open key names the restart day.
  (A) the answers, on a U world. "caught" on the raised key makes the gate adopt; "false" leaves it refused
  with false count 1; and `shadow_exit.answer` on a key that is not raised raises ValueError (written only
  into a temporary root).
  *Material:* a fail means the exit would adopt on a standing condition or miss a fresh one, and the line's
  "caught" would not mean what the ruling says.
- **L, live replay, read-only (P3).** On the live root, `shadow_exit.state` for `HC.release.promotion` on the
  newest receipt's day raises exactly one key, `HC.release.promotion since 2026-10-30`, unanswered with 0 false.
  Every would-RED night has a `promotion_fail` or `promotion_lost` as the chain's newest attempt on or before it
  (0 disagreements after 2026-10-29). *Material:* a fail means the line or its truth differs from step 1, and
  the recommendation is re-made.
- **I, the inlet, recorded as the break (P4).** `order_freshness.mechanical_receipt_keeps` on an adopted RED
  receipt of this question with checker CAPABILITY is False, which is CL-1382 open, predicted. The twin is the
  same receipt with checker CORRECT: True, and `receipt_findings.mechanical_findings` files it as exactly one
  finding. *Material:* a True on the CAPABILITY probe would mean CL-1382 was fixed before the results, which
  changes D' to A.

**Verdict rule.** GREEN when P1-P4 all hold as predicted. Any miss is recorded in the results as it fell and is
not repaired in the same act (R3).

## 5. Step 4b: results of the pre-registered ratchet

**Four-step: step 4 of 4 (results, against the pre-registration 0d463ca7)**

Gate `scripts/mc_cl1298_promotion_line.py`, committed alone at cedf9632, run once with `--record` on
2026-12-10 against the live root, read-only. The record is `artifacts/cl1298_promotion_line/gate_run1.json`.
Feasibility was read before scoring: FEASIBLE (X_worlds 200, L_live_receipts 38, D_runs 2, I_probes 2).

**Verdict: NOT GREEN.** P1 held, P2 failed, P3 held, P4 held. The misses are recorded as they fell and not
repaired (R3).

**Disclosure.** Before the gate was committed, a development smoke run called arms X (seed 11 only), L and I
directly, without arm D, to check for crashes. It showed both P2 misses below. The gate was then committed
unchanged and the pre-registration was not amended, so the misses stand as the pre-registered predictions
scored.

- **P1, arm D: HELD.** The pinned `scripts/mc_git_promotion.py` (blob d0644dfa, confirmed at the run) read
  "GREEN (6 of 6 invariants)" on its fixed seeds and again with `--seed 1298`, both rc 0. The detector's own
  plants read RED or AMBER and its twins GREEN.
- **P2, arm X: FAILED, on two of the five kinds, in every world of those kinds.** Seeds 11, 23, 47 and 1298,
  50 worlds each, 10 per kind.
  - **Held, 40 of 40 each:** U (an unseen episode raises exactly one key), S (an episode from the registration
    day raises none), H (the healthy twin raises none), and in A both "caught adopts on the answer day" and
    "an unraised key is refused".
  - **C, 40 of 40 missed.** The prediction was that the open key names the restart day. The exit keeps BOTH
    keys open, the cleared episode's and the restart's. That is the module's stated design
    (`shadow_exit.lines`: *"naming its OLDEST such key and how many more wait: one "caught" adopts the whole
    question"*). The prediction was wrong about the module, not a fault in it.
  - **A "false", 40 of 40 missed.** The prediction was that a "false" leaves no key open. With the answer
    given on a day that already has a receipt, the false is counted (false = 1) and the gate stays refused, as
    predicted, but the key is still open that day. A probe outside the gate shows it clears from the next run
    day, while a "caught" adopts the same day. This contradicts the module's own docstring (*"with today's
    empty receipt appended so an answer given today is read"*): the empty receipt is appended only when today
    has no receipt. The cost is that the line repeats for the rest of the answer day. Routed to amos-assistant
    as a candidate fault, not logged here.
- **P3, arm L: HELD.** On the live root, 38 receipts, reading day 2026-12-10: one open key, `HC.release.promotion
  since 2026-10-30`, 0 false. All 37 would-RED nights have a failed or lost attempt as the chain's newest on or
  before them, 0 disagreements.
- **P4, arm I: HELD as the break.** An adopted CAPABILITY RED of the question is NOT kept by the work-order
  inlet (CL-1382 open, as predicted). The CORRECT twin is kept and files exactly one finding.

**What the results do to the recommendation.** D' stands. The two misses are about what the exit shows AFTER
an answer or a restart. Neither touches the four things D' rests on: the detector reads its plants and twins
right (P1); the exit raises an unseen episode and not a standing one, and adopts on "caught" (P2's held kinds);
the live line is the one step 1 measured and is true every night (P3); and the adopted RED reaches no inlet
until CL-1382 is built (P4), which is why CL-1298 stays open under D'.

**Agreement:** code (the detector's plants and the exit's held kinds), store (37 of 37 nights against the
promotion chain) and research (step 2: an alert's value is its responder) agree on "caught" as the truthful
answer, and agree that adoption alone does not reach a person. They DISAGREE in one place: my pre-registered
reading of the exit's post-answer behaviour, which the code contradicts (P2 C and A-false). That disagreement
is recorded above, not repaired.

RULINGS: none taken here. The answer on the line is Hussain's to rule under addendum 1609 item 15, and is
presented by amos-assistant.

## 6. Step 4a: pre-registration of the replication (the G1 and F2 repair)

**Four-step: step 4 of 4 (pre-registration of a replication, committed before its gate)**

**Why.** `tools/ask_readiness.py` read section 5 NOT READY on G1, because section 4 named
`scripts/mc_git_promotion.py` and its blob on two different lines, so the pin was not read. It also failed F2,
because the gate's feasibility block used `require`, not the o4e form `prereg_feasibility.require_inputs`.
Neither can be cured by editing a gate after its results. Only a replication can: the section-5 gate re-run
unchanged under this pre-registration, by a wrapper that reads its inputs in the o4e form first.

**The gates under test, each pinned on its own line:**

`scripts/mc_cl1298_promotion_line.py` at blob `186bfd5266778e31d65fc57a89bff6e05cb24384`

`scripts/mc_git_promotion.py` at blob `d0644dfa0e74ebd3c3463a60e4461209615beaa4`

**This replication's own gate** is `scripts/mc_cl1298_promotion_line_rep.py`, committed ALONE after this
section and before its results. It confirms both blobs at HEAD and builds an o4e entry per input
(`prereg_feasibility.times_entry`, counted from each arm's own decisions, floor 1). It calls
`require_inputs` before scoring, then runs the pinned gate's arms D, X (seeds 11, 23, 47, 1298, 50 worlds
each), L and I exactly as section 4 defined them. It writes its record through `gate_report.write_record`
to `artifacts/cl1298_promotion_line/rep_run1.json`.

**Deciding inputs:** X_worlds, L_live_receipts, D_runs, I_probes

**Prediction (all-or-nothing): the replication REPRODUCES section 5.**
- P1 holds.
- P2 fails with exactly 10 kind-C key misses and 10 kind-A "false" misses on each of the four seeds, and no
  other miss.
- P3 holds with the one open key `HC.release.promotion since 2026-10-30` and 0 disagreements.
- P4 holds.

**Material:** any other outcome means section 5 does not reproduce. The recommendation is then re-made from
the replication, not from section 5. The live arm L may legitimately differ if a nightly receipt lands
between the runs; such a difference is recorded, not excused.

## 7. Step 4b: results of the replication

**Four-step: step 4 of 4 (results, against the pre-registration 8e635b55)**

Gate `scripts/mc_cl1298_promotion_line_rep.py`, committed alone at 1d7362d2, run once with `--record` on
2026-12-10, read-only against the live root. The record is `artifacts/cl1298_promotion_line/rep_run1.json`.
Both pins held at the run (186bfd52, d0644dfa). The o4e block was read before scoring: FEASIBLE, with entries
X_worlds 200, L_live_receipts 38, D_runs 2 and I_probes 2, each `count_from` decision_times.

**Verdict: DOES NOT REPRODUCE, on P1 alone.**
- **P2: reproduced exactly.** On each of seeds 11, 23, 47 and 1298: 10 kind-C key misses, 10 kind-A "false"
  misses, no other miss. (The "false" miss is now logged by amos-assistant as CL-1389, F246.)
- **P3: reproduced.** 38 receipts, the one key `HC.release.promotion since 2026-10-30`, 0 disagreements.
- **P4: reproduced.** The CAPABILITY probe was not kept; the CORRECT twin was kept with one finding (CL-1382).
- **P1: NOT reproduced.** The pinned `scripts/mc_git_promotion.py` read "GREEN (6 of 6 invariants)", rc 0, on
  its fixed seeds. With `--seed 1298` it exited **rc 1 with nothing on stdout**: it ended before printing its
  verdict, so no invariant was scored as missed. The wrapper recorded stdout only. That is a limit of this
  gate: the run's stderr is lost, and the cause cannot be read from the record.

**What the P1 miss is, and is not.** It is not a plant misread. A misread prints the gate's JSON with its
misses and then exits 1, while this run printed nothing. It is consistent with **CL-1096** (logged 2026-12-05,
OPEN). That row names `scripts/mc_git_promotion.py` among five git-heavy gates that *"fail on their own scratch
repository's git under promotion load: exit 128 on `git add`/`git commit` ... so a harness failure reads RED"*.
This run was made in the evening, beside other sessions' closes and gates. Consistent is not proven: with no
stderr the attribution is **UNATTRIBUTED, CL-1096 named as the likely carrier**. A diagnostic rerun of the same
command with stderr captured, outside any gate (scratchpad, not a record), read GREEN 6 of 6, rc 0. Counting
section 5's run, the fresh seed has read GREEN 2 times in 3, and the third run produced no verdict.

**The recommendation, re-made from the replication as the pre-registration requires: D' unchanged.**
- The detector's reading of its plants and twins is GREEN on every run that produced a verdict, fixed seeds
  and fresh: 3 fixed and 2 fresh, 0 misses.
- The exit's ratchet (P2's held kinds), the live line (P3) and the inlet break (P4) reproduce exactly.

The stated limit carried with D': the detector's own gate has an intermittent harness failure (CL-1096), so
"the detector ratchet holds" rests on the runs that completed.

**Agreement:** section 5 and this replication agree on P2, P3 and P4 byte for byte in their tallies. They
DISAGREE on P1, as a run that produced no verdict, not one that produced a different verdict.

RULINGS: none taken here. The line's answer is Hussain's to rule under addendum 1609 item 15; amos-assistant
presents it.
