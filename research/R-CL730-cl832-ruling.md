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
