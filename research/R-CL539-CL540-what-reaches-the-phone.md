# R-CL539-CL540 — what reaches the phone, and when

*Session adaptive-apex-oneclick-prod-18, 2026-11-04. Cluster F129-TELEGRAM-ACTIVITY-FEED (F129#2). Rows CL-539 and
CL-540, joined to the cluster by the door. Hussain, verbatim: "alerts on telegram are gibberish. it shouldve said clearly
it needs ibkr login", and "all the self resolved ones why is it reporting to me if nothing's needed from me. it makes a
real problem get missed". Grades as in `research/R-F129-activity-feed.md`.*

## 1. Route (R4, in order)

**CL-540, the claim.** `adaptive_apex/alerts/rules.py` `daemons_down`: *"the elevated ensure restarts it within five
minutes; this page says it did not"*. It says so on the first dead reading.
1. Our own data: `data/alerts/outbox.jsonl`, 2026-11-04: 122 daemon pages resolved, 118 within 11 minutes.
2. The docstring contradicts the behaviour: clause (a), that contradiction is the finding.
3-4. Consumer: Hussain's phone, bypassing quiet hours.
5. `data/daemon/ghost_kills.jsonl`: 38 kills, all of the current release's own loops, in bursts (12 between 17:23:56 and
   17:24:36 on 2026-11-04).
6. The ledger: addendum 626 made registration the alarm. Nothing measured the page rate.
**The row's claim survives.**

**CL-539, the claim.** `adaptive_apex/alerts/content.py` `render_alert`: head, the rule's lines verbatim, tail `source ·
day · key`. Consumer: a person on a phone. The rendered bodies name record paths and ledger clauses. **Survives.**

## 2. What the ghost kills are: what was measured, and what was not

The row asks for the cause before the walker changes. **The cause is not proven, and this note does not claim it.**

- **Found in the code:** `scripts/daemon_manager.py` `_proc_create_time` returned None, "not running", on any exception,
  including a 10-second PowerShell timeout. `_alive` read that as dead. So one failed read takes a healthy loop out of the
  managed set: the walker can kill it, `ensure` can start a second copy, and the notifier reads it as down.
- **Measured against it:** the probe took 1.15 to 1.75 s over 12 calls at 17:40 with about nine closes running, and none
  was near 10 s. **So this load did not reproduce a timeout.** The bursts do follow closes starting by about 20 minutes
  (15:20 then 15:46, 17:01 then 17:24), which is a correlation over two bursts and no more.
- **Why the row's cause stayed unread:** a kill row never recorded what the pid record said. Each row now carries the pid
  record and the process's create time, so the next burst can be read rather than inferred.

The fix is sound whatever the cause, because it removes a wrong reading and a destructive act on it. **Where this does not
move the rate of kills, that is the finding**: the page window still covers the phone, and the kill rows will show why.

## 3. Differential

- **A: the page rule fires too early.** Supported: 118 of 122 pages inside the window.
- **B: the loops really are dying that often and the page is right.** Partly: the kills are real deaths. But the manager
  brings them back without him, so no act is his. A page is still wrong.
- **C (CL-539): the wording is fine and he needs a glossary.** Rejected on his own words.

## 4. Gap

Missing: a page that waits until the manager has failed, and a body written for its reader. Today a restart pages him and
then pages him again that it resolved, and every body is the estate talking to itself.

## 5. Classification

No money, order, universe or compliance act. No new number in a decision path: the window and the wording are the
notifier's. `scripts/daemon_manager.py` decides what gets killed, which is why the change only narrows it: it never kills
more than before. Two provisional readings, section 9. **Not a stop.** Live only once a release carrying it is adopted.

## 6. Pre-mortem

1. **A real outage waited 11 minutes.** Accepted: it is the row's stated trade, and a P0 with no real act in the first
   minutes loses nothing. The kill switch and a stuck entry have no such window.
2. **`_alive` reading True on a failed read hid a dead loop.** With psutil the read fails only on access refusal or a real
   fault. It would hold a restart back while that lasts: a known cost, stated in section 9.
3. **A crash loop was never paged**, because a poll caught it alive and reset the clock. Measured: I3.
4. **The plain words were wrong.** Each "means" line restates that rule's own lines. None invents a consequence.

## 7. Research, graded

| Grade | Source | What it gives | How it was used |
|---|---|---|---|
| B | Ewaschuk, *My Philosophy on Alerting*, and the Google SRE monitoring chapter (`research/R-ALERTS-notifications.md`) (Google practitioners; sells nothing directly) | Pages must be urgent, important, actionable; alert on symptoms | Sets the requirement |
| A | Ancker et al., BMC Medical Informatics and Decision Making 17:36, 2017 (observational) | Acceptance fell 10% per 5-point rise in repeated reminders, and with low information value | 210 of about 320 messages were one loop restarting |
| A | Fitz et al., Computers in Human Behavior 101, 84-94, 2019 (one field experiment) | Batching helps; no notifications raised anxiety | The self-healed count goes to the digest rather than disappearing |
| A | **Against:** Bainbridge, *Ironies of automation*, Automatica 19(6), 775-779, 1983 | The rare intervention needs a monitor who still knows the system's state; hiding routine failures can erode that | Why a self-healed restart is counted in the digest and not dropped |
| A | Endsley, Human Factors 37(1), 32-64, 1995 | Awareness starts with perception of the right elements | Why each body opens with what happened, in words |
| ruling | `R-CL251-1`, ratified | The kill switch pages on persistence | The pattern this reuses, in process, per root |

The clinical settings are distant from a one-owner phone channel, so this gives direction and no number. The window comes
from our own outbox.

## 8. Reconciliation

Code against ruling: addendum 626 says registration is the alarm. It still is: `daemons_down` is unchanged and pages what it
is shown, and `tests/test_cl123_regime_loop_lifecycle.py` passes unchanged. The window sits in front of it, in the notifier.
Code against its own body: the old body said the ensure restarts within five minutes and paged anyway. Row against store: the
row says 105 pages and 25 minutes; the store now reads 122 and 40, because of today's stop. The constant cites today's figures.

## 9. Simulation and break test

`scripts/mc_cl540_daemon_pages.py`, pre-registered in its docstring: GREEN on seeds 20261104, 540, 7 at 300 worlds each. Plants
at-once, timeout-dead and kill-named each go RED. The replay over the real outbox keeps 4 of 122 pages.

**A defect in the gate, found by running it:** I1 first read RED on its own arithmetic for which stops a poll could see.

**`scripts/mc_alerts.py`'s green plant is amended, disclosed:** it counted exactly one message on a green estate. With R-F129-1 a
green estate sends two, the digest and its section, so the literal now reads two with the section's own result checked. Its
real claim, no alert on a green estate, is untouched. All seven plants read RED after the change.

Break test:
- **Reused holdout, hindsight labels, uncounted trials, cost differences:** nothing is selected. The 660 s was chosen before the
  replay's figure changed, from two ensure cycles and a poll, and the replay reads it rather than tunes it.
- **Small N:** 122 pairs on one machine. The window is a design constant, and I2 caps it.
- **A settled ruling it re-opens:** none. R-CL251-1's pattern is reused.
- **An existing module it duplicates:** no. `process_identity` reads a process but does not separate "gone" from "unreadable",
  which is the point.
- **Holding a real restart:** `_alive` True on UNREAD holds a restart for as long as the read fails. On psutil that is an access
  refusal. A loop down under a persistent refusal would neither restart nor page, because the notifier reads the same `_alive`.
  **This is the build's real cost.** It is rarer than what it replaces, and it is not closed.
- **A page's resolution note:** kept for a real page. A person told it broke should be told it mended.

**R-CL540-1, self-resolved, provisional:** the 660 s window. **R-CL539-1, self-resolved, provisional:** the key and source tail
come off the phone copy and stay on the outbox row. This is the one preference the row said to put to him. Both IN FORCE, AWAITING
PRESENTATION.

**What it does that no check requires (R3):** a kill now records why the process read as unowned; a loop the pid record names is
never killed, whatever its create-time read says; a self-healed restart reaches him as a count in the digest.

**Agreement:** code, store and research agree that these pages should not be pages. They disagree in two places: the row's cause
for the kills, which this build does not establish and now records evidence for; and the literature's caution (Bainbridge) against
hiding routine failure, answered by the digest's count and not by proof. CL-530 (the IBKR logout never paged) is its own open row.
This build gives it a body once it has a rule, and does not fix it.
