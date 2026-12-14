# R-CL1457: a standing red that no row owns is named and never drafted (F74-STANDING-REDS-UNOWNED)

- **Session:** A6, worktree wt-A6, 2026-12-14.
- **Row:** CL-1457 (K12, F74), logged by A6 through the door (vault c4bec687, door lines 909ada6c), from A9's F257 / CL-1223 step 1 (7d9fb5c0, `research/R-CL946-close-queue-backlog.md` section 43), which amos-assistant handed to F74.
- **Read at:** HEAD 909ada6c.

**Four-step: step 1 of 4**

## 1. Step 1 — the claim routed, then every option broken alone on our stores

### 1.0 Route (R4)

**The claim:** a standing red that no row owns is named and never drafted, so R-F91-7's excuse route has no input, and the same reds fail close after close.

**File and quote:**
- `adaptive_apex/governance/red_routing.py` `summary`: *"UNOWNED red: ... no carried, accepted, declaring or own OPEN row (log it through tools/log_fault.py, or name its path in an OPEN row's Where cell)"*. That is advice, and no draft is written.
- `tools/close_queue.py` `peer_drafts`: *"Write the exact-node fault draft each PEER red owes"*. The PEER label is the only one drafted.

**Step 1 (our own data):** the claim survives, measured below.

**Step 2 (the docstrings):** `red_cause`: *"a PEER label is a draft of that row, never the row"*. `red_routing`: *"It changes no verdict, excuses nothing and carries nothing"*. Neither docstring declares the UNKNOWN or UNOWNED gap, so clause (b) applies: silence is not an explanation.

**Step 6 (the ledger):** R-F91-7 was RATIFIED 2026-10-19 (under addendum 785). It excuses a red only through an exact-node OPEN row whose cluster has an OPEN holder other than the closer, and the row must be logged by someone other than the closer (`handoff_check.judge_excuse`: `NOT_EXACT`, `OWN_ROW`, `NO_HOLDER`, `HOLDER_IS_CLOSER`, `LOGGER_IS_CLOSER`). **That rule bounds every option below: none may excuse a red by itself.**

**The step that answered:** step 1. The route exists and is ratified, but nothing feeds it.

### 1.1 Measured on this tree (live close record, read-only)

Derived from data: `data/governance/close_queue.jsonl` in the live tree, through `close_queue.fold`. The scripts are `research/data/R-CL1457/step1_unknown_reds.py` (output `.txt` and `.json`) and the door row's `research/data/R-CL1223-routing-measure.txt`.

- **Cause labels over every close run on record: 983.** UNKNOWN 711, ENV 200, PEER 59, OWN 13.
- **PEER reds are drafted:** 59 drafts were written (`<job>-peerN.json`), and 55 of them name a file that some register row names. So the drafted route does reach the register.
- **UNKNOWN reds are not drafted:** 711 readings over **258 distinct reds**, of which 133 are test nodes and 125 are gates. Every file still exists.
  - **68** are named EXACTLY in an OPEN row today. For these the excuse failed on a holder or logger rule, not on a missing row.
  - **190 have no exact OPEN row.** 110 have their FILE named in some OPEN row, which is A9's NOT_EXACT class.
  - **164 recur in two or more closes, and 35 in five or more.** These are standing, not one-off.
  - **241 of 258** files have a last commit carrying a `Commit-Session` trailer (A5 52, A1 40, A6 16, A7 14, prod-2f 14; 17 carry none). That names who last TOUCHED the file, not who turned it red.
- A9's reading of the same record since 2026-11-25: 138 unowned T red readings in 38 NOT_CLOSED closes. 99 had no row naming the file, 35 were NOT_EXACT, 2 NO_HOLDER and 2 HOLDER_IS_CLOSER. Since the audit, 0 of 28 closes CLOSED.

### 1.2 R-CL1457-1, the options, each broken alone

**O1. The close writes a draft per UNKNOWN red, as it does per PEER red** (`close_queue.peer_drafts` extended to UNKNOWN).
- *Breaks:* the draft lands in front of the CLOSER, who cannot excuse with it (`LOGGER_IS_CLOSER`, `HOLDER_IS_CLOSER`), so the act lands on the wrong session.
- *Breaks:* it is one draft per close, not per red. The 711 readings would make 711 drafts for 258 reds, the same node drafted up to 13 times (`mc_cl242_sitting_reach`, `mc_cl607_heavy_gates`, `mc_cl132_sitting_route`, `mc_cl460_label_drift`).
- *Holds:* the shape is proven. 55 of 59 PEER drafts reached the register.

**O2. One draft per distinct standing red, in one queue, logged by a session that is not the closer** (the drafts keyed by node, deduplicated across closes and promotions; `red_routing`'s UNOWNED and the close's UNKNOWN both feed it; amos-assistant, which routes owners and closes nothing, logs).
- *Breaks:* the owner. UNKNOWN means no turn was located, so the draft cannot name who broke it. The last-commit session (241 of 258) names who last touched the file, which is a candidate, not a finding. The draft must say so and leave the cluster to the logger, as the door's `assign_to` already requires.
- *Breaks:* churn. A red that goes green before it is logged leaves a stale draft. It must be withdrawn when the node next reads green.
- *Holds:* R-F91-7 is untouched. The logger is never the closer, the holder must be OPEN, and the excuse stays exact-node.

**O3. The tool logs the row itself**, assigning an owner, so the excuse becomes available automatically.
- *Breaks:* it re-opens R-F91-7 (RATIFIED). An automatically logged and automatically held row would excuse any standing red with no session's judgement, which is A9's D1 (a base reading) in another form. **A settled ruling it re-opens (break-test item 6). It cannot be self-resolved, so it is dropped as a build.**

**O4. Owner by a declared key only** (`red_routing`'s CARRIED, ACCEPTED, DECLARED and OWN ROW), drafting nothing else.
- *Breaks:* this is today's behaviour, and 190 of 258 have no such key. It is the gap itself.

**O5. A nightly census to amos-assistant, names only** (no draft).
- *Breaks:* it has been tried. `red_routing`'s UNOWNED findings reach the receipt nightly, and 0 of 28 closes CLOSED since the audit. A name with no draft has not become a row.

**Step-1 reading:** O2 is the only option that survives all breaks, with two repairs stated in its own breaks: the owner field is a declared candidate, and a stale draft is withdrawn. O1's proven shape (`peer_draft`) is reused for the draft itself. O3 is dropped. Steps 2 and 3 grade the sources at the breaks (flaky or stale-red handling, owner assignment for unattributed failures) and settle the recommendation.
