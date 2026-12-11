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
