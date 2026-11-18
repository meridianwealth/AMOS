# R-CL730-cl832: the one-hand gate's W1 counts the ruled design as a violation; a ruling in four steps

*Session A6, worktree wt-A6, F74 / CL-832, 2026-11-18. The gate is `scripts/mc_cl730_one_hand.py` (F191 / CL-730,
A3, 0d9e3b85). CL-832's other gates are repaired (c25bcc44, 22542abb; `research/R-CL832-nine-gates.md`). This one
cannot be repaired without changing its criterion, and R3 says "Nothing about the check may be changed to
accommodate the build". The criterion is therefore asked, through Hussain's four steps, one commit each.*

## The question

W1, as pre-registered, is *"after every act no session holds more than one busy hand: 0 violations"*. The shipped
writer reads W1 = 2,272 on the fixed seeds. A3's own note (`research/R-CL730-one-hand-per-session.md`) finds
*"Every shipped violation includes a hand whose close came back red. That is G3: a session freed by a QUEUED close
takes its next hand at submit (the ruled CL-667 design), and the close then fails"*, and records W1 RED. So the gate
fails every close that selects it, on a state the vault RULED as design.

## STEP 1: each option broken alone, on the stores (2026-11-18)

**The measurement.** `research/measure_cl730_options.py` drives the gate's own `_world` unchanged: 300 worlds on each
of seeds 730 and 731, with three writers.
- `shipped` is the writer as built.
- `plant` is the gate's own plant, `busy_hands -> []`.
- `red_blind` is a MUTANT the gate does not carry: the writer ignores a hand whose close came back red, so it hands a
  third cluster to a session a red close re-busied.

For each writer it reads three gradings:
- `W1` is the gate as registered.
- `W1_hand` is A3's reported decomposition: no red-closed hand among the busy ones.
- `W1_act` is new: a hand WRITTEN after which its session holds more than one busy hand.

| Grading | shipped | plant | red_blind |
|---|---|---|---|
| W1 (as registered) | 2,272 | 21,775 | 3,897 |
| W1_hand | 0 | 16,435 | **0** |
| W1_act | **0** | **3,663** | **332** |
| hands written | 11,289 | 12,092 | 11,361 |

**The store.** The live board replayed by the gate's `--replay`: 423 hands (366 direct, 57 by the dispatcher). The
shipped rule would have refused 226 of the direct hands and 2 of the dispatcher's. 13 busy readings came from a red
close. The close queue (`data/governance/close_queue.jsonl`, 897 rows) gives two figures:
- 110 closes finished: 42 CLOSED, 51 NOT_CLOSED, 17 DIED. So a red close is common (46%), and G3 is no rare edge.
- From submit to finish, over 99 jobs: a median of 9.3 h, p25 5.4 h, p75 16.0 h, max 71.4 h.

**O1: accept W1 RED under a ruling (`accepted_reds`, the CL-444 route).** BROKEN. An accepted RED is accepted
whichever writer produced it. The plant (21,775) and the red-blind mutant (3,897) read RED exactly as shipped
(2,272) does, so the close could never again tell a broken writer from the built one. The gate keeps running and
carries no signal.

**O2: re-grade W1 to A3's decomposition (`W1_hand`) under a section 46.3 repair, with G3 reported.** BROKEN. It
separates shipped (0) from the plant (16,435), but it reads the red-blind mutant as **0**. A writer that hands to a
session a red close has re-busied is exactly the case W1_hand excludes, because it drops every state with a red
close in it. That writer bug would pass, and it matters: 46% of real closes come back red, so it would fire often.

**O3: re-open CL-667, so a session is freed at the VERDICT and not at submit.** W1 as registered would then read 0
for the shipped writer by construction, because no red close can re-busy a session that was never freed.
BROKEN on the stores. Every session would wait a median of 9.3 h (and up to 71.4 h) idle for each close's verdict
before its next hand, which is the throughput CL-667 was ruled to buy. It also re-opens a settled ruling, which is
one of the seven pre-adoption checks.

**O4 (found in this step): re-grade W1 to `W1_act` under a section 46.3 repair, the WRITER's duty at the act it
performs.** It HELD on every writer: shipped 0, plant 3,663, red-blind 332. It is the only grading of the four that
separates all three. It counts nothing the writer did not do: a red close that re-busies a session is not a
hand act. And it still counts a writer that hands into such a session. G3 stays reported, as A3's note already
reports it, and the nightly's EXTRA_HANDS still names a re-busied session to its owner (CL-667 H6).
Not yet tested: a fresh seed, and whether a hand made in the same act as a finish would be misattributed (in these
worlds one act is one kind, so it cannot be). Both go to step 4's pre-registration.

**The settled-ruling check.** O1 and O2 change no ruling. O3 re-opens CL-667 (R-CL667-1). O4 changes the gate's
criterion through section 46.3, which is its own route and its own ruling, never taken in the same act as a build
(R3).

## STEP 2: graded sources, quoted from full text (2026-11-18)

A research leg fetched each source in full in this session, and the quotes are verbatim. Papadakis et al. (2018,
ICSE) was NOT reached (403 and 404 on every copy), so it is not quoted.

| Grade | Source (full text) | Quote | What it licenses here | What it does not |
|---|---|---|---|---|
| A | Alpern and Schneider (1985), "Defining Liveness", IPL 21, section 2, p.182, and footnote 1 | *"if the 'bad thing' happens during an execution, then there is an identifiable point at which it happens"*; a property over two successive states *"should be considered a safety property"* | An ACTION (transition) property is a legitimate safety property, so O4 is a safety check and not a lesser kind | Which property is the right one for a given requirement |
| A (the other way) | Lamport, "The Temporal Logic of Actions" (DEC SRC preprint of TOPLAS 1994), section 4.1, p.9, and INV1, p.18 | *"A behavior satisfies □P iff all states in the behavior satisfy P"*; INV1: *"a [N]_f step cannot falsify I"*, where N is the disjunction of EVERY action | An invariant is proved over every action. O4 checks the writer's disjunct only, roughly I ∧ Writer ⇒ I′, and the failed-finish disjunct goes unchecked. If the ruled design re-busies a session, then □(at most one busy) is false OF THE SPECIFICATION ITSELF, and Lamport's framing replaces it with a weaker invariant that every action preserves | Nothing about mutants or sampled worlds |
| A | Just et al. (2014), "Are Mutants a Valid Substitute for Real Faults in Software Testing?", FSE, sections 3.1 and 3.2 | *"73% of real faults are coupled to the mutants generated by commonly used mutation operators"*; *"17% of real faults ... are not coupled to any mutants"*; *"Mutation analysis is context insensitive, while bugs can be context sensitive."* | Mutant detection is evidence about an oracle's power | One mutant caught (332 against 0) does not show adequacy. The study was of Java test suites, not simulation gates |
| A | Barr, Harman, McMinn, Shahbaz and Yoo (2015), "The Oracle Problem in Software Testing: A Survey", IEEE TSE 41(5), sections 2.3, 4.1.1 and 6 | *"we can, nevertheless, define and use partially correct test oracles"*; *"Behaviours abnormal for one system in one context may be normal for that system in a different context"* | W1 as registered flags ruled-legitimate behaviour (an unsound oracle under the ruling). A partial oracle is licensed | Which partial oracle to prefer |
| E | (none: an experiment) | Plant mutants in the FINISH path: re-busy the wrong hand, re-busy twice, re-busy on a passing verdict | Whether a grading misses the failed-finish disjunct is measurable | Unsourced until it is run |

The legs, so far:
- Measured on this tree (step 1, derived from data): the gate's own worlds and the live board, queue and replay.
- Simulated: `research/measure_cl730_options.py` over 600 worlds.
- The sources above.

**Agreement:** the measurement and Alpern and Schneider agree that grading the writer's act (O4) is a sound safety
check, and that it catches a mutant O2 misses. They DISAGREE with Lamport on scope. O4 leaves the failed-finish
action unchecked, and an invariant every action preserves (step 3) would check it.

## STEP 3: refine, and the recommendation (2026-11-18)

**O5, from Lamport's INV1: a weaker invariant that EVERY action preserves.** For each session, at most one busy
hand whose close did not come back red ("non-red"), checked after every act, finishes included. This is the
invariant the ruled design does satisfy.
- Broken alone, by construction. Take the red-blind mutant's violating hand: a session with A submitted (not
  busy), A comes back red (busy again), and the mutant writes C. The session then holds {A red, C}. The legitimate
  G3 state is a session that took B at submit, after which A came back red: {A red, B}. Both are one red and one
  non-red hand. No state invariant over the busy set tells them apart, because the difference is ORDER (C was
  written after the red verdict, B before it). So O5 is blind to the mutant, as O2 measured blind (0).
- Fixing it needs a history variable: when each hand was written relative to each verdict. That is O4's act
  attribution under another name.
- O5 is NOT measured as a separate grading. That is argued here and goes to step 4's pre-registration as a
  measured arm.

**O4, refined.** Grade the writer's act: a hand WRITTEN after which its session holds more than one busy hand. Zero
is required on the shipped writer, and the plant and the red-blind mutant must each read more than zero. Then two
further things:
- **report** G3 (W1 as registered and A3's decomposition, unchanged), so the residual stays visible;
- **add** step 2's grade-E finish-path plants (re-busy the wrong hand, re-busy twice, re-busy on a PASSING verdict)
  as a RECORDED arm. That arm states what O4 leaves unchecked, which is Lamport's objection made a measurement
  instead of an assumption.

What O4 does that the check did not require: it attributes each violation to the act that made it, so a writer
regression is named, not drowned in G3's counts.

**Recommendation: O4, as refined, through section 46.3 (a re-registered v2 of the gate; W1 as registered stays
reported).** The reasons, from steps 1 and 2:
- It is the only grading that separates shipped (0), the plant (3,663) and the red-blind mutant (332).
- O1 carries no signal.
- O2 and O5 are blind to the mutant.
- O3 costs a median of 9.3 h of idle wait per close, and re-opens CL-667.
- Alpern and Schneider license an action property as safety.
- Lamport's objection is answered by recording the finish path rather than leaving it unchecked.

The stated limit: O4 does not GATE the finish path. A fault there (the dispatcher misreading a verdict) is seen by
the recorded arm and the nightly's EXTRA_HANDS, and is not refused at the close.

**Agreement:** the measurement (step 1), the simulation and the sources agree on O4 for the writer. They DISAGREE
on the finish path, where Lamport requires every action and O4 checks one. That disagreement is kept as a recorded
arm and a stated limit, not resolved by assumption.

## STEP 4a: PRE-REGISTRATION, committed before any code or run of the arms below (2026-11-18)

The simulation extends `research/measure_cl730_options.py` (the gate's `_world` stays unchanged). Every clause
names its materiality, chosen a priori.

- **Worlds and seeds:** 300 worlds per seed. Fixed seeds 730 and 731 (the gate's own). Fresh seed 20261118, chosen
  a priori as the date and drawn before any run on it.
- **Writers:** shipped; the plant (`busy_hands -> []`); red-blind (step 1's mutant).
- **Finish-path mutants, a NEW recorded arm**, each a patch of the reading `dispatcher.hand_busy` makes of a
  finished close. Each one runs with the shipped writer:
  - F1, a PASSING verdict read as red (re-busies a session that finished cleanly);
  - F2, a red verdict read as passing (the hand is never re-busied);
  - F3, a red verdict re-busies the session's OTHER open hand instead of its own.
- **Gradings, per writer and mutant:** W1 as registered; W1_hand; W1_act (O4); W1_nonred (O5, more than one non-red
  busy hand after any act).

**Pass criteria for O4** (all must hold, on every seed):
- **P1:** shipped W1_act = 0. Material: any single violation is the writer handing a second busy cluster, which is
  the rule CL-730 ruled.
- **P2:** plant W1_act > 0 and red-blind W1_act > 0. Material: a grading that cannot see either is the
  blindness O2 showed.

**Predictions, recorded whichever way they go:**
- **Q1:** red-blind W1_nonred = 0 (O5 blind, as argued in step 3). If it reads > 0, step 3's construction is wrong
  and O5 is re-opened.
- **Q2:** under F1 to F3, W1_act equals the shipped writer's (0), because O4 does not see the finish path. W1 as
  registered moves.
  - Material: an F-mutant that MOVES W1_act would mean O4 sees more than claimed, and the limit is restated.
  - If it does not move, the limit stands as stated.

**Decision rule:** O4 goes to Hussain as recommended only if P1 and P2 hold on all three seeds. If either fails on
the fresh seed, the recommendation is withdrawn and the failure is the finding (R3).

## STEP 4b: the simulation, run after 33ba4775 (2026-11-18)

`research/measure_cl730_options.py`, 300 worlds per seed. A world a finish-path mutant drives into a state the
gate's world cannot take (two closes for one hand) is counted as `broke` and named: F3 broke 26, 24 and 17 worlds.

| Seed | Writer | W1 | W1_hand | **W1_act (O4)** | W1_nonred (O5) |
|---|---|---|---|---|---|
| 730 | shipped | 1,052 | 0 | **0** | 0 |
| 730 | plant | 11,048 | 8,400 | **1,841** | 15,614 |
| 730 | red-blind | 2,040 | 0 | **181** | 0 |
| 730 | F2 | 0 | 0 | 0 | 0 |
| 730 | F3 | 2,079 | 0 | 0 | 1,012 |
| 731 | shipped | 1,220 | 0 | **0** | 0 |
| 731 | plant | 10,727 | 8,035 | **1,822** | 15,072 |
| 731 | red-blind | 1,857 | 0 | **151** | 0 |
| 731 | F2 | 0 | 0 | 0 | 0 |
| 731 | F3 | 2,728 | 0 | 0 | 996 |
| 20261118 (fresh) | shipped | 1,122 | 0 | **0** | 0 |
| 20261118 (fresh) | plant | 10,497 | 7,549 | **1,737** | 14,234 |
| 20261118 (fresh) | red-blind | 1,956 | 0 | **156** | 0 |
| 20261118 (fresh) | F2 | 0 | 0 | 0 | 0 |
| 20261118 (fresh) | F3 | 2,381 | 0 | 0 | 856 |

**As pre-registered, on every seed:**
- **P1 HOLDS:** shipped W1_act = 0.
- **P2 HOLDS:** the plant and red-blind W1_act are both > 0.
- **Q1 HOLDS:** red-blind W1_nonred = 0, so O5 is blind to it, as step 3 argued.
- **Q2 HOLDS:** F2 and F3 leave W1_act at 0, so O4 does not see the finish path. F1 was not run: in these worlds a
  CLOSED verdict closes the hand in the same act, so it has no reach. That is stated, not faked.

By the decision rule, O4 goes to Hussain as recommended.

**Two findings the pre-registration did not name, declared POST HOC:**
1. **O5 catches F3** (1,012, 996 and 856) where O4 reads 0, and O5 reads 0 on shipped. So O4 AND O5, both gated,
   separate the plant, red-blind and F3 from shipped. That is Lamport's objection partly answered by a measurement.
   It was not pre-registered, so if it is chosen it needs its own pre-registration before it gates.
2. **F2 drives W1 as registered to 0.** A finish path that never re-busies a red close reads GREEN on the gate as
   registered today. No grading here can see F2: it removes the very states the rule is about. F2 is a stated
   limit of every option, and it belongs to the finish path's own tests (CL-667's), not to this gate.

**Agreement:** the measurement, the simulation (three seeds, fresh included) and the sources agree that O4 is a sound
and sufficient gate for the WRITER. They disagree only on the finish path, where the data now shows O5 covers F3
and nothing covers F2.

**THE ASK (one, through amos-assistant):**
- (a) O4: re-register mc_cl730_one_hand as v2, gating W1_act = 0 on the shipped writer, with the plant and
  red-blind > 0. W1 and G3 stay reported, and F2 and F3 are a recorded arm. **Recommended**, as the pre-registered
  option that held.
- (b) O4 + O5 both gated. O5 adds F3, but it is post hoc, so it needs its own pre-registration first.
- (c) O1, accept the RED as it is (not recommended: no signal).
