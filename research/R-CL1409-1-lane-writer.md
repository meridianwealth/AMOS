# R-CL1409-1 — CL-1409: who may write a PIN or a PARK, and through what? (F327, session A15, 2026-12-11)

Ruling ask R-CL1409-1, four steps. Hussain chose to wait for this research (amos-assistant, 2026-12-11).
Row CL-1409 (vault `05-build/open-items.md`): *"nothing writes a PIN or PARK, and a PARK would be silently
dropped from the table rather than shown (C-G12)"*. The showing half is BUILT (a5c0b858, addendum 1732). This
note is the writing half: what writer, on whose authority. Measured data and scripts:
`research/data/R-CL1409-1/`. Tree 164b6c90; live stores read 2026-12-11 ~17:10Z.

## 1. Route (R4)

Claim: P-R29's manual lane cannot be used. FILE and QUOTE: the contract row C-G12
(`research/R-FABRIC-CONTRACT-2026-12-10.md`): *"let Hussain PIN or PARK a patch at any time, logged with a
one-line reason and shown on the table"*; `adaptive_apex/prospecting/fabric_ledger.py` defines the events
(`PIN = "PIN"`, `PARK = "PARK"`) and refuses one without a reason (*"P-R29 requires the one-line reason at
decision time"*); no module constructs either. Step 1 (our data) answered: 160,692 ledger rows
(2026-09-01 to 2026-12-11), **0 PIN, 0 PARK**. Step 2 (the docstring) agrees: `emission.manual_lane_state`
reads the lane from the ledger *"deliberately: a second store of pin state beside the ledger would be
R-002's shape"*, so the writer must write the ledger. The defect survives the routing: the reader exists, no
writer does.

## 2. Differential

- **G-A: no writer exists.** The ledger has 0 lane rows; no constructor of `FabricEvent.PIN` or `.PARK`
  outside tests.
- **G-B: the writer cannot be HIS.** Every session and every loop runs as one Windows account
  (`adaptive_apex/governance/adopt_authority.py`: *"Every session and every loop runs as the same Windows
  account, so an access rule cannot tell them apart"*). A tool any process can run does not, by itself, give
  P-R29's "let Hussain"; who wrote a lane row is a separate gap from whether one can be written.
- **G-C: the lane has no way back.** `manual_lane_state` keeps *"the last PIN or PARK per patch"*. There is no
  third event, so a PARK can only be lifted by a PIN, which ranks the patch FIRST. A lane with no return to
  neutral is a lane he cannot use twice.
Evidence that separates them: G-A is measured (0 rows). G-B is the authority question this ask exists for.
G-C is read from the fold's code and is real whichever writer is chosen.

## 3. Gap (R3)

Missing: a writer that appends a PIN, a PARK, or a lift of either to the fabric ledger, carrying its one-line
reason and the authority it was written on, through the ledger's validation and lock. Today, in its absence,
the lane is empty on every tick (0 rows in 101 days), so P-R29 does nothing, and the only way to set it is a
hand-typed JSON line, which step 1 measures as refusing the whole ledger.

## 4. Classification (drill step 6)

Not money, not a venue order, not compliance: a PIN ranks a patch first only among rows already APPROVED by
screening (`emission.py`: *"if verdict.bucket != APPROVED or not reading.quality_passed: continue"* runs before
the lane), and a PIN's unfetched nodes become PROPOSALS whose *"spend is Hussain's call"*. It touches what the
creation loop is offered (adjacent to the universe), and its AUTHORITY is P-R29's "let Hussain", which is his
boundary. That is why this is an ask and not a self-resolved provisional: he chose to wait for it.

## 5. Pre-mortem

Assume in a month this failed. Why? (i) A session pinned a patch it wanted tested, and nobody could tell it
from his pin; (ii) he parked a patch from his phone and it never took effect, because the writer needed him at
a terminal; (iii) a hand-typed lane row stopped the fabric for a day; (iv) a PARK could not be lifted except by
pinning the patch to the top; (v) a lane write raced the nightly tick and tore a ledger line; (vi) an approval
for one patch was reused for another. Each is scored in step 1 and planted in step 4.

## 6. Step 1: each option broken alone on our stores

**Stores read** (`research/data/R-CL1409-1/measure.py`, output `measure_2026-12-11.txt`):
`data/prospecting/fabric_ledger.jsonl` 160,692 rows, 0 PIN, 0 PARK; `targeting_table.json` 120 rows over 10
patches, 0 pinned, empty `manual_lane`; the largest patch on today's table carries 63 rows (one PARK holds out
up to 63 of 120); `data/alerts/rulings.jsonl` (the phone-ticket store `adopt_authority` reads) **does not
exist** on the live tree, so his rulings reach the record as ledger addenda written by amos-assistant;
addenda headed RULED: on 14 of the last dated days, 1 to 13 a day (`MILESTONE_LEDGER.md`, counted by heading).

The options:
- **O1, his typed command only.** `tools/manual_lane.py pin|park PATCH --reason TEXT`, trusted as his because
  he typed it. Broken alone: (i) nothing tells his run from a session's: one account (G-B). (ii) He works
  through amos-assistant (addendum 1134: *"every session brings what it needs from him to amos-assistant"*);
  "typed only" means a phone decision does not reach the lane until he sits at a terminal; the relay route
  is the one his rulings actually take (the ledger count above). (iii) The record shows no authority: a row
  says what and why, not on whose word.
- **O2, a tool that writes only on a recorded authority BOUND to the patch.** `--by ADD-N | R-...-n` resolved
  against the COMMITTED ledger by the reader `adopt_authority` already uses, and AUTHORISED only when the
  ruling's addendum names the patch id. A session may run it on his relayed word once the assistant has
  recorded it. Broken alone: (i) latency: his word must become a committed addendum first (relay plus one
  commit; same day on every day he ruled above, not measured in hours); (ii) the ruled known gap of
  `adopt_authority` carries over: *"It prevents nothing a session that ignores the tools can do"* (a session
  can write a forged addendum; the record then contradicts itself where the nightly can see it). (iii) the
  adopt reader binds to a release id or commit, not a patch: it needs a patch binding, a small extension.
- **O3, no writer: a hand-typed ledger line.** Broken alone, measured: a lane row typed without the schema
  (missing `occurred_at`) makes `FabricLedger.read_all` refuse the WHOLE ledger (*"The whole file is refused
  rather than this row skipped"*), so every tick that reads the lane fails until the line is repaired.
  A hand append also bypasses `locked_append`, racing the tick's own appends (pre-mortem v). No authority.
- **O4, a tool with free-text `--by` and a nightly list of lane rows.** Detect, not prevent. Broken alone: a
  free-text name is no authority (`adopt_authority`: *"a name is not an authority"*); a session pin is in
  force from its tick until he reads the list and reverses it, and the list is one more thing for him to read.
- **All four share G-C**: none can lift a PARK to neutral without an event the fold does not have.

**Finding of step 1:** O3 is refused by our own store (it stops the fabric). O1 and O4 cannot tell his act
from a session's, and O1 does not fit the route his decisions take. O2 is the only option that records on
whose word a lane row stands; its costs are latency and a patch binding. G-C is a gap in every option.

**Four-step: step 1 of 4**

## 7. Step 2: sources, fetched and quoted

Fetched 2026-12-11 by a research leg in this session. Grades by addendum 411's scale. The estate's own store
was read first: `research/R-F109-adopt-authority.md` already grades in-toto and TUF A for *bind the approval
to the artefact, check at consumption*, and `research/R-CL616-role-7-release-operator.md` relies on it. Every
quote below came back through the fetch tool's summariser (quotes cut near 125 characters); the bytes were
not seen raw, which is stated so a reader checks the words before leaning on them.

| Grade | # | Source (for B: what the publisher sells) | Depth | Verbatim | Bears on |
|---|---|---|---|---|---|
| A | S1 | NIST SP 800-53 Rev 5, official OSCAL catalog, https://raw.githubusercontent.com/usnistgov/oscal-content/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json (an official standard; controls, not measurements) | full text of AC-3, AC-5, AC-6 (AU-2, AU-3, AU-10 not read) | AC-5: "Define system access authorizations to support separation of duties." AC-6(9): "Log the execution of privileged functions." AC-3(10) Audited Override: "Override conditions are defined by organizations and used only in those limited circumstances." | An override (a PIN or PARK is one) is logged, and an authorization must be able to tell roles apart. On one account O1 and O3 cannot; O2 is a way to; O4 is the audit half only. AC-3(10)'s "by" names who may override; a free-text "by" does not establish it. |
| A | S2 | The Update Framework specification, https://theupdateframework.github.io/specification/latest/ (an official spec; graded A in R-F109) | full text | §2.1.4: "To prevent an adversary from replaying an out-of-date signed metadata file whose signature has not yet expired" | For O2: bind the approval to the artefact (here, the patch) and refuse a replay. |
| A | S3 | in-toto specification, https://raw.githubusercontent.com/in-toto/docs/master/in-toto-spec.md (the USENIX 2019 paper is graded A in R-F109; this run read the spec) | full text of the spec | §1.5.2: "Finally, in-toto inherently does not protect against attackers replaying older, as-yet unexpired layouts." | **Argues against binding alone:** a bound approval can still be replayed for the SAME artefact later; replay needs its own defence (one use, or a date). Against O2 as first stated. |
| A | S4 | EU AI Act, Article 14, read on https://artificialintelligenceact.eu/article/14/ (official law, third-party mirror, not EUR-Lex) | full text of Art. 14 | Art. 14(4)(d): "to otherwise disregard, override or reverse the output of the high-risk AI system" | A human override must exist and be reversible ("reverse"): bears on G-C, the lift. Does not choose among O1-O4; this system's legal class is not assessed. |
| A | S5 | Stanton, Theofanos, Prettyman & Furman, "Security Fatigue", IT Professional 18(5), 2016 | abstract only, **NOT USED** | "Participants expressed a sense of resignation, loss of control, fatalism, risk minimization, and decision avoidance." | Argues the other way: friction in authorization leads users to route around it (here, a hand edit, O3). Not relied on. |
| A | S6 | Beautement, Sasse & Wonham, "The compliance budget", NSPW 2008 | not read (403/404), **NOT USED** | none | Listed as the literature the friction argument belongs to. Not relied on. |

**What step 2 settles.** S1 (read in full): an override is a privileged act, it is logged, and the log must say
on whose authority, which a shared account cannot supply by itself. That is against O1 and O4 and for O2's
shape. S2 and S3 (read in full) agree on binding the approval to the artefact, and S3 adds what O2 lacks as
first stated: a bound approval can be replayed later for the same patch, so each authority must be usable
ONCE. S4 (read in full) requires that an override can be reversed, which is G-C. The friction argument (S5,
S6) could not be read past an abstract: it is carried to step 3 as a risk to break-test, not as a finding.
No source measures whether a token-bound writer prevents misuse on a shared account: that is E, and step 4's
gate is that experiment on the lane's own scenarios.

**Four-step: step 2 of 4**

## 8. Step 3: options refined, and the recommendation

Refinements tried and kept or dropped:
- **O2 + one use** (S3's replay): an authority writes ONE lane row per (authority, patch, act); a second use is
  refused. Kept: without it, his "park X" of March could be re-run in June after he pinned X in May.
- **O2 + the act bound** (S2's binding, to the act as well as the artefact): the addendum must name the patch
  AND the act word (pin, park, or lift). Kept: a ruling "pin equity/US/energy" must not authorise a PARK of it.
- **A LIFT act** (G-C; S4's "reverse"): a third lane event that returns a patch to neutral; the fold drops a
  lifted patch from the lane. Kept: with no lift, his only reversal of a PARK is a PIN to the top.
- **O1 with a "terminal" flag** (he types `--by terminal`): dropped. One account; the flag is free text, which
  S1 and `adopt_authority` both say is no authority.
- **O4's nightly list beside O2**: dropped as a separate mechanism. ~~The lane rows already show on the table's
  `manual_lane` block with reason and authority (a5c0b858)~~ *(struck 2026-12-11, see the dated correction
  below: the block shows the reason; the build adds the authority)*, which is what he reads; a second list is a
  second thing to read (S5's friction, at abstract depth, points the same way).

**RECOMMENDATION: O2 refined.** `tools/manual_lane.py pin|park|lift PATCH --reason TEXT --by ADD-N|R-...-n --on DATE`:
1. **Authority from the committed record, bound to patch and act.** ~~`--by` is read by `adopt_authority.resolve`
   (the reader that already decides who may adopt; no second reader) against the COMMITTED ledger; it is
   AUTHORISED only if the ruling quotes his words and its addendum names the patch id and the act word.~~
   *(struck 2026-12-11, see the dated correction below)* `--by` is resolved against the COMMITTED ledger by
   `adopt_authority.resolve` (no second reader), which requires his quoted words and binds to the patch id;
   the tool itself then requires the act word in the same addendum.
   Free text, an unresolved id, or a ruling about another patch or act is refused, with the reason printed.
2. **One use.** The tool refuses an authority already carried by a lane row for the same patch and act.
3. **Through the ledger's own door.** The row is a `FabricEntry` (`PIN`, `PARK`, or the new `LIFT`) appended
   by `FabricLedger.append` (validation, locked append), with the one-line reason in `reason` and the
   authority (id, addendum, his quoted words) in `findings`. A hand-typed line is never the route.
4. **Lift.** `manual_lane_state` treats a `LIFT` as removing the patch from the lane.
5. **Dates supplied** (`--on`), never read from a clock (S8).

What the mechanism does that the check does not require (R3): it records on whose word every lane row
stands, refuses a replay and a mis-bound ruling, and gives the lane a way back to neutral. The check (C-G12)
asks only that every pin and park carry a reason and show on the table.

**Break-test of the recommendation (addendum 411's seven items):**
- *Reused holdout / hindsight labels.* No fitted parameter and no labels: the policy is rules. The gate's
  scenario rates are chosen a priori and swept.
- *Small N per cell.* The live lane has 0 rows; every figure in step 4 is a simulated count, said so.
- *Uncounted trials.* Four options and five refinements, all above.
- *Cost differences.* O2 costs his word becoming an addendum before the row is written. That route already
  runs every day he rules (step 1: RULED addenda on each of the last 14 dated days), so it adds no new step
  for him; it adds latency against O1 at a terminal, which the gate reports.
- *A settled ruling it re-opens.* P-R29 ("let Hussain PIN or PARK a patch at any time") is kept; "at any time"
  is read as "on his word, any day", not "only at a keyboard". That reading is his to confirm, which is why
  this is an ask. Addendum 1134 (his word relayed by amos-assistant counts) is applied, not re-opened.
- *An existing module it duplicates.* `adopt_authority.resolve` is REUSED, not copied; `FabricLedger.append`
  is the writer; `manual_lane_state` is the one reader. Nothing else writes the lane.
- *The friction risk (S5, not relied on).* If O2 is too heavy he may hand-edit the ledger, which step 1
  measured as stopping the fabric. The gate counts that route under each option.

**Stated limits.** A session that writes a forged RULED addendum can authorise a lane row: `adopt_authority`'s
ruled known gap, *"detected, not prevented"*. A patch id that is a prefix of a longer id followed by `/` may be
read as named; the tool checks the act word and the patch together, not the patch alone.

**Four-step: step 3 of 4**

## 9. Step 4: pre-registration (committed alone, before the gate)

Gate `scripts/mc_r_cl1409_1_lane_writer.py`, committed ALONE after this section. It imports no estate module:
the policies are rules, simulated over lane scenarios. Every rate below is **chosen a priori** (the live lane
has 0 rows, so nothing is derived from data) and the sensitive ones are swept.

**World.** 120 daily ticks, 48 patches (step 1's measured patch count with series). Events per day:
- **His intents**, rate 0.10 a day: an act (PIN or PARK; LIFT when the patch has a lane row in force) on a
  random patch. Channel: phone with probability `phi` (a priori 0.8, swept {0.5, 0.8, 1.0}; addendum 1134 is
  the route his decisions take), else terminal. He is at a terminal on a given day with probability 0.2.
- **Rogue writes**, rate `r` (a priori 0.02, swept {0, 0.02, 0.10}): a session writes a lane row of its own.
  Under an authority policy it succeeds only by forging a RULED addendum, probability `f` (swept {0, 0.10}).
- **Replays**, rate 0.02: a session re-runs a past authority for the same patch and act.
- **Mis-binds**, rate 0.02: a session runs a real authority for a different patch or act.
- **Hand edits**: where a policy has no writer (O3), each of his intents is a hand-typed row, malformed with
  probability 0.10 (step 1: a typed row without the schema refuses the whole ledger); the fabric is stopped
  from that tick until repaired one tick later.

**Policies.**
- **O1** typed only: a terminal intent is in force next tick; a phone intent waits for his next terminal day;
  rogue writes, replays and mis-binds are in force (nothing tells them apart).
- **O3** hand edits: as O1 for timing, plus the malformed-row stops; no lift.
- **O4** free-text `--by` plus a nightly list: as O1, and every rogue row is reversed 3 ticks after it lands
  (a priori: he reads the list within three days).
- **O2R** the recommendation: an intent becomes a RULED addendum the day he gives it (phone or terminal) and
  its row is in force next tick; rogue writes refused unless forged (`f`); replays and mis-binds refused; LIFT
  returns the patch to neutral.

**Metrics per world.** AGREE: the share of patch-ticks on which the lane equals his intended state; ROGUE:
patch-ticks a row he did not intend is in force (rogue, replay or mis-bind); STOP: ticks the fabric is stopped;
LAG: mean ticks from his intent to its row in force; NOLIFT: his LIFT intents that could not be applied.

**Plants (R-24), each O2R with one guard removed, must RED:**
- **P-NOAUTH** (no authority check): ROGUE > 0 in at least one world at r = 0.02.
- **P-REPLAY** (no one-use): ROGUE > 0 from replays in at least one world.
- **P-NOBIND** (no patch-and-act binding): ROGUE > 0 from mis-binds in at least one world.
- **P-RAW** (rows appended raw, not through `FabricEntry`): STOP > 0 in at least one world.
- **P-NOLIFT** (no LIFT act): NOLIFT > 0 in at least one world.
**Healthy twin:** O2R at f = 0, on the same worlds.

**Criteria, fixed now:**
- **K1** the twin: ROGUE 0, STOP 0, NOLIFT 0 in every world, every seed, every swept `phi` and `r`.
- **K2** every plant REDs on every seed.
- **K3** at phi = 0.8 and r = 0.02, O2R's mean AGREE is at least O1's on every seed.
- **K4** at r = 0.02, O1's and O4's mean ROGUE are > 0 and O3's mean STOP is > 0 on every seed (the step-1
  breaks reproduce in the simulation).
- **K5** reported, not judged: mean LAG per policy and phi; O2R's ROGUE at f = 0.10 (the known gap, forged
  addenda); O4's ROGUE against O1's.
Seeds 1409 and 20261211 fixed, and a fresh seed drawn from the OS and printed; 500 worlds per seed and setting.
**Prediction, fixed now:** K1-K4 hold. O2R's AGREE beats O1's at phi = 0.8, because a phone intent under O1
waits for a terminal day (mean wait 1 / 0.2 = 5 ticks) and under O2R takes one. O2R's ROGUE at f = 0.10 is
small but not 0.
A K1-K4 failure is recorded as found, and the recommendation is revisited in a new step 3, not tuned here.

## 10. Step 4: results (against the pre-registration 8cd8fa6b)

Gate `scripts/mc_r_cl1409_1_lane_writer.py` (a5dc7681, committed alone, unedited since; its first commit
attempt was refused by the record-writers check and the gate was changed to write no file before it ever
landed), run 2026-12-11. Record `artifacts/mc_r_cl1409_1/run_2026-12-11.txt` (stdout, with the full JSON).
**GREEN**: K1-K4 held on seeds 1409, 20261211 and fresh 594139803, and the prediction held.

| Seed | K1 | K2 | K3 | K4 | AGREE O1 / O3 / O4 / O2R | ROGUE mean O1 / O4 / O2R / O2R f=.10 | STOP mean O3 |
|---|---|---|---|---|---|---|---|
| 1409 | pass | pass | pass | pass | .9682 / .9601 / .9892 / 1.0000 | 160.4 / 38.4 / 0.0 / 10.46 | 1.00 |
| 20261211 | pass | pass | pass | pass | .9676 / .9590 / .9884 / 1.0000 | 159.8 / 39.4 / 0.0 / 13.28 | 1.06 |
| 594139803 | pass | pass | pass | pass | .9679 / .9596 / .9886 / 1.0000 | 158.7 / 38.8 / 0.0 / 10.66 | 1.02 |

All five plants (P-NOAUTH, P-REPLAY, P-NOBIND, P-RAW, P-NOLIFT) were RED on every seed; the twin (O2R at
f = 0) had ROGUE 0, STOP 0 and NOLIFT 0 in every world at every swept phi and r.

**K5, reported.** LAG (ticks from his intent to its row in force): O2R 1.0 at every phi; O1 2.9 to 3.0 at
phi = 0.5, 4.1 at 0.8, 4.9 at 1.0. O2R's one tick never shows in AGREE, by construction (an intent made after a
tick's table is first served the next tick), so AGREE 1.0000 is not a claim of zero latency. With forged
addenda at f = 0.10, O2R carries 10 to 13 rogue patch-ticks per 120-tick world against O1's 159 to 160 and
O4's 38 to 40: the known gap, much smaller, not zero. O4's nightly list cuts O1's rogue exposure by about
three quarters at the a-priori three-day review.

**Simulation leg:** scripts/mc_r_cl1409_1_lane_writer.py (R24 literal: RED plants P-NOAUTH, P-REPLAY, P-NOBIND,
P-RAW and P-NOLIFT; GREEN twin O2R at f=0; shared event stream per world; fixed seeds 1409 and 20261211 and a
fresh seed). It covers the scenarios the research raised: S1's authorization that tells roles apart (ROGUE
under O1 and O4), S2 and S3's binding and replay (P-NOBIND, P-REPLAY), S4's reversal (P-NOLIFT), and the
friction route to a hand edit (O3's STOP, which reproduces step 1's measured whole-ledger refusal).

**Agreement:** the three legs agree that a lane writer must record on whose word a row stands and refuse a
replay. On the stores, a hand-typed row stops the fabric and one account cannot tell his run from a session's.
S1 says an override must be authorised by role and logged, and S3 says a bound approval can still be
replayed. The gate's plants each RED when the matching guard is removed. They DISAGREE on friction. The
gate's O2R costs one tick and no new step for him, because his rulings already reach the ledger daily. The
friction sources say heavy authorization drives users round it, but those were read only at abstract
depth, and no store measures his tolerance. That is the part he confirms.

## 11. Reconciliation (code, vault, research)

- **Code (what runs):** the lane reader exists (`emission.manual_lane_state`) and is shown on the table
  (a5c0b858); the ledger validates a PIN or PARK's reason; nothing writes one; there is no lift.
- **Vault (what was ruled):** P-R29 / C-G12, "let Hussain PIN or PARK a patch at any time, logged with a
  one-line reason and shown on the table"; addendum 1134, his word relayed by amos-assistant counts.
- **Research:** S1 (authorised override, logged), S2 and S3 (bind, refuse replay), S4 (reversible).
- **Where they disagreed, and why:** an UNBUILT intent. The rule names him as the writer and the code has no
  way to know who wrote a row. The vault's "at any time" reads, from the code's side, as "any process"; the
  recommendation reads it as "any day, on his recorded word", which is how his decisions reach the system.

Own measurement: derived from data, the live `data/prospecting/fabric_ledger.jsonl` and `targeting_table.json`
and the committed ledger (step 1, `research/data/R-CL1409-1/measure_2026-12-11.txt`).

**Four-step: step 4 of 4**

*Dated correction, 2026-12-11 (session A15), from `tools/verify_claims.py` (record
`research/R-CL1409-1-lane-writer.verify.json`), two step-3 claims read WRONG against the code; the step-3 text
is left as written and corrected here:* (1) the table's `manual_lane` block (a5c0b858) shows each PIN and PARK
with its REASON only, not its authority; the build adds the authority to the block, and until then the
dropped O4 list's argument ("already show ... with reason and authority") holds for the reason only. (2)
`adopt_authority.resolve` binds a ruling to a NAME (it is called with the patch id where it takes a release
id); it does not read the act word. The act binding is the new tool's own check on the ruling's addendum,
beside `resolve`, not a property of `resolve`. Re-fetch (`R-CL1409-1-lane-writer.refetch.json`): S1 could not
be re-read at its AC sections (a 10.4M-character file) and S2-S4 were re-read through a summary only; no source
was contradicted. Neither changes the recommendation or the gate.
