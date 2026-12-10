# R-CL1265-1: when the notifier is dead, by which route is Hussain told? The four steps

Cluster F20-HEALTH-ESTATE, row CL-1265 (ruling-held, compiled ruling 56). Session A10, worktree wt-A10,
2026-12-10. The F20 claim is refused while this ruling is open (`tools/fold_claim.py`: "F20-HEALTH-ESTATE is
ruling-blocked by CL-1265"). amos-assistant, 2026-12-10: run the four steps, claim `--provisional`, build on
the recommendation; any live act (a new bot, an e-mail account, a credential) stays unbuilt until he rules.
CL-1352 (the same watcher check is silenced by an absent heartbeat file) is an engineering row in the same
cluster, and the same section of `adaptive_apex/health/watcher.py`; it is built beside this, not decided here.

**Four-step: step 1 of 4**

## Route (R4, with file and quote)

The defect claim, with its file and quote. Vault `05-build/open-items.md`, CL-1265: *"A dead notifier is
detected only into the harness ledger, which no person reads in time: the watcher grades the alerts loop's
heartbeat RED after 30 minutes and writes a receipt, but the notifier IS the only route to Hussain"*.

Step 2 of the routing, the failing thing's own docstring, `adaptive_apex/health/watcher.py` section 1b: *"The
NOTIFIER's own liveness (CL-89 component 7, 2026-10-03): the alerts loop writes data/alerts/heartbeat.json
every poll. Absent file = the loop has never run here (nothing to grade). A heartbeat older than thirty
minutes means nothing is being sent"*. The code is `alarm('alerts.heartbeat', 'RED', ...)`, which appends a
`CheckReceipt`; `scripts/run_health_watcher.py` appends those to `HarnessLedger` and writes nothing else.
Step 3, the provenance and its scope, `config/protocol_reference.yaml` item O1.1: *"a dead-man alarm fires
when the notifier itself stops"*, grade B source SRE2016. The docstring and the protocol item agree on
DETECTION; neither names a route by which the detection reaches a person. Clause (b): silence is not an
explanation, so the claim survives. Step 5, the store, is measured below.

## Differential

- **G1, the page has no route:** the watcher detects, the receipt is written, and nothing carries it to
  Hussain. Predicts: RED `WATCH.alerts_notifier` receipts with no outbox row and no message.
- **G2, the detector shares the failure:** the watcher runs on the same machine as the notifier, so the
  failures that silence the notifier also silence the watcher. Predicts: notifier outages that coincide
  with watcher dark spells, and a RED written only on recovery.
- **G3, the exercise cannot pass:** O1.1 reads FAILING or UNEXERCISED because its exercise wants a GREEN
  `WATCH.alerts_notifier` receipt, and the watcher writes receipts only on RED. Predicts: no GREEN receipt
  for that question, ever.

The measurement (1.1) finds all three. G1 and G2 are the ruling's question; G2 decides WHICH route can work.
G3 is a reading defect in the protocol lens, not a route; it is recorded in 1.3 and does not wait for the
ruling.

## Gap

What is missing: a route, independent of the notifier AND of the machine the notifier runs on, by which a
dead notifier reaches Hussain. What the system does today in its absence: the watcher writes a RED receipt
into `data/health/harness_ledger.jsonl` once a day per key (`already_alarmed`), and only while the watcher
itself is running; a whole-machine outage writes nothing until the machine is back, and then the notifier is
usually back too.

## Classification

Alerting route to the operator: an EXTERNAL SEND, and the choice of channel is Hussain's (the row's cell:
*"is compiled ruling 56, Hussain's call"*). No money, venue order, universe, compliance, s51 or s46.3
amendment, or append-only rewrite. A new number: none is introduced; the 30-minute staleness
(`ALERTS_HEARTBEAT_STALE_S`) and the 09:00 digest deadline are existing constants and are not moved. Any
account, bot or credential the recommendation needs is a live act and stays unbuilt until he rules
(amos-assistant, 2026-12-10). Built PROVISIONAL short of that.

## Pre-mortem

Assume in a month this failed. Likeliest reasons: (1) the route was built on the same machine, the next
outage was the machine again, and nothing paged (the measured case, 1.1); (2) the route paged, but so often
(every reboot for Windows Update) that Hussain muted it, and the real outage went unread; (3) the external
receiver was never configured, so the seam sat UNCONFIGURED and read as built; (4) the out-of-band sender
itself broke silently, because nothing exercised it (O1.1's own defect, G3, repeated one level up).

## 1. Step 1: break each option alone, on our stores

Measured by `research/R-CL1265-gate/step1_measure.py` (read-only, live tree's stores as argv), run
2026-12-10 ~21:50Z, output `research/R-CL1265-gate/step1_run.log`; and the Windows System event log, output
`research/R-CL1265-gate/step1_events.log` (command in its header). Derived from data.

### 1.1 What the stores show

- **The notifier has been reliable at its own job.** `data/alerts/outbox.jsonl`: a digest went out on every
  one of the 69 days from 2026-10-03 to 2026-12-10, none missing; 583 sends, 3 failed.
- **One notifier outage is on record, and it was the whole machine.** The harness ledger holds exactly one
  `WATCH.alerts_notifier` RED (2026-11-05, *"alerts loop heartbeat 51 min old"*) and no `WATCH.alerts_digest`
  receipt at all. The watcher's own cadence (`data/health/watcher_cadence.jsonl`, 23,707 cycles from
  2026-09-19) is dark from 13:21Z to 14:11Z that day, and the System log records Kernel-Power 41 (*rebooted
  without a clean shutdown*) at 14:09:33, amid Windows Update activity (event ids 19, 43, 44). The RED was
  written by the watcher's first cycle AFTER the reboot. A second unclean reboot followed at 14:49.
- **Machine-down events since 2026-09-19 (83 days): 16.** 12 clean shutdowns (event 6006; 14 initiated,
  event 1074) and 4 unclean (event 41: 2026-11-04 16:47, 11-05 14:09, 11-05 14:49, 11-18 15:47). The watcher's
  cadence has 4 gaps over 15 minutes, 2 over 30 and 1 over 60 (the 11-05 one): most reboots are short.
- **No outage confined to the notifier process is on record.** The manager's `ensure` restarts a dead loop
  (the watcher's own text: *"the manager's ensure should have restarted it"*), and none has lasted 30
  minutes with the machine up.
- **O1.1 cannot pass.** Its exercise (`config/protocol_reference.yaml`) wants `WATCH.alerts_notifier`
  GREEN; the watcher appends receipts only on RED (`run_health_watcher.py`: *"Quiet cycles append nothing to
  the ledger"*), so the item has read UNEXERCISED or FAILING on every nightly (G3).

### 1.2 The options, each broken alone

- **O0, status quo (detection into the harness ledger).** Broken: the one outage on record reached no
  person; the receipt was written after the machine came back.
- **O1, a second Telegram bot, sent by the watcher.** Broken: the watcher shares the machine, so it would
  have sent nothing during the one outage on record and nothing during any of the 16 machine-down events.
  It covers a dead or banned FIRST bot token, of which there are no cases on record. Needs a new bot and a
  new credential (a live act).
- **O2, e-mail, sent by the watcher.** Broken for the same reason (same machine, same network); also a new
  account and credential (a live act), and SMTP from a home connection is often refused or spam-filtered.
- **O3, a Windows notification.** Broken twice: it is seen only by someone at the machine, and the asks of
  Hussain go to his phone (addendum 1134); and when the machine is down there is no notification.
- **O4, the watcher sends through the EXISTING bot from its own process.** Found while measuring:
  `Telegram.from_env` reads the same token and chat id, and a send from a second process needs no new
  credential. Broken: same machine, so the same zero coverage of the measured outages. It does cover a hung
  or crashed notifier with the machine up, which `ensure` normally heals within a poll.
- **O5, an off-machine dead-man's switch: the estate pings an external receiver on a schedule; the receiver
  pages when the pings stop.** The only option independent of the machine, its power and its network.
  Breaks: (a) a new account with a third party (a live act); (b) every reboot longer than the grace period
  pages, and Windows Update reboots are routine (pre-mortem 2); (c) the receiver is a new dependency and a
  new single point of failure; (d) the ping leaves the estate, so its content must be nothing but the ping
  (content rule, `adaptive_apex/alerts/content.py`). None is fatal: (b) is a grace period, (c) fails loud
  (a missing receiver means no page, the same as O0), (d) is a URL with no payload.

### 1.3 Found while measuring, not the ruling's question

- G3: O1.1's exercise is unpassable while the watcher writes no GREEN. Engineering, in this cluster.
- CL-1352: an absent or unreadable notifier heartbeat silences both notifier checks. Engineering, in this
  cluster.
