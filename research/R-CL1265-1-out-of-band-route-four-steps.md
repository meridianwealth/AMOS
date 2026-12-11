# R-CL1265-1: when the notifier is dead, by which route is Hussain told? The four steps

Cluster F20-HEALTH-ESTATE, row CL-1265 (ruling-held, compiled ruling 56). Session A10, worktree wt-A10,
2026-12-10. The F20 claim is refused while this ruling is open (`tools/fold_claim.py`: "F20-HEALTH-ESTATE is
ruling-blocked by CL-1265"). amos-assistant, 2026-12-10: run the four steps, claim `--provisional`, build on
the recommendation; any live act (a new bot, an e-mail account, a credential) stays unbuilt until he rules.
CL-1352 (the same watcher check is silenced by an absent heartbeat file) is an engineering row in the same
cluster, and the same section of `adaptive_apex/health/watcher.py`; it is built beside this, not decided here.

**Four-step: step 4 of 4**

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
  cadence has 3 gaps over 15 minutes, 1 over 30 (the 11-05 one) and 0 over 60: most reboots are short.
  *(Corrected 2026-12-10: first written as 4, 2 and 1, which counted the cadence's 1970 seed row; the
  original is at 043ebc4c.)*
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

## 2. Step 2: sources at the breaks, fetched and quoted

Fetched 2026-12-10 by a research-leg agent (session A10). Its caveat is carried: the quotes came through the
fetch tool's reader, so `tools/refetch_check.py` re-fetches each before this note is called READY.

| # | Source | Grade (and what is sold) | Quote | Bears on |
|---|---|---|---|---|
| S1 | Prometheus docs, Alerting practices, "Metamonitoring" and "Black-box", https://prometheus.io/docs/practices/alerting/ | B: the project's own guidance for its open-source tool; nothing sold | "It is important to have confidence that monitoring is working." External black-box monitoring "also serves as a fallback in case internal systems completely fail." | For O5: a check that survives total internal failure |
| S2 | kube-prometheus runbook, Watchdog, https://runbooks.prometheus-operator.dev/runbooks/general/watchdog/ | B: nothing sold | "an alert meant to ensure that the entire alerting pipeline is functional"; if it stops it "should alert external systems that this alerting system is no longer working." | For O5: the receiver of the dead-man is outside the pipeline |
| S3 | Beyer et al., Site Reliability Engineering (2016), ch. 10 Practical Alerting, https://sre.google/sre-book/practical-alerting/ | B: practitioners; the book is free | "relying solely upon white-box monitoring means that you aren't aware of what the users see" | Weak for O5: names black-box, does not require an independent path |
| S4 | SRE Workbook, Monitoring, https://sre.google/workbook/monitoring/ | B | "Your monitoring system is as important as any other service you run." "We recommend keeping the components of your monitoring system loosely coupled." | Against O1 to O4: same host is tight coupling |
| S5 | healthchecks.io docs, https://healthchecks.io/docs/ | B: SELLS hosted heartbeat monitoring ($0 to $80 a month) | it "works as a dead man's switch for processes that need to run continuously" and "raises an alert as soon as a ping does not arrive on time." | O5 exists as a product, with a free tier; a description, not a measurement |
| S6 | Chromik et al. (2022), Frontiers in Digital Health, systematic review of 69 studies, https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2022.843747/full | A (peer-reviewed review) | "Alarm fatigue occurs as a result of an overwhelming amount of alarms." "ICU staff experiencing alarm fatigue might delay or dismiss alarms" | AGAINST adding channels: duplicate or frequent pages get dismissed (pre-mortem 2) |
| S7 | Prometheus docs (S1's page), https://prometheus.io/docs/practices/alerting/ | B | "Aim to have as few alerts as possible." | AGAINST duplicate routes |
| S8 | InfoQ on Nanit (2022), https://www.infoq.com/news/2022/05/monitoring-monitoring/ | C: journalism | the old monitor-of-monitors "also contained a single point of failure in the design"; the fix: "the system being monitored sends a heartbeat to another monitoring system." | Both ways: a meta-monitor has its own single point; the cure is a heartbeat to an outside system |

Not obtained (named so nobody cites them from this note): IEC 61508's common-cause method and LOPA's
independence requirement (the primary texts returned 403 or unreadable PDFs). The common-mode argument here
rests on our own measurement (1.1), not on those standards.

What the sources settle and what they do not. The only route the A and B sources support is O5, and they
support it for the reason 1.1 measured: the alarm about a failed pipeline must not share the pipeline's
failure. No source supports O1 to O4 on the same host. The contrary source (S6, grade A, clinical) does not
show that one rare heartbeat page causes fatigue; it does show that frequent or duplicate pages get dismissed,
which bears on two things this note must settle: the grace period (16 machine-down events in 83 days, most of
them short reboots), and whether O4 runs BESIDE O5 (two pages for one event). No source measures any route's
reliability; that would be grade E, and our 83 days are its input.

## 3. Step 3: refined options and the recommendation

### 3.1 What step 1 missed, found while refining

- **One mechanism can cover four failures.** If the on-machine side pings the receiver only when the
  WATCHER's cycle completed AND the NOTIFIER's heartbeat is fresh (the watcher's existing 30-minute bound,
  `ALERTS_HEARTBEAT_STALE_S`), then the pings stop when the machine, its network, the watcher or the
  notifier stops. The receiver needs to know nothing about the estate. This also answers the half of
  CL-1353 that the nightly cannot: *"nothing else pages on a dead watcher"*.
- **The fatigue cost can be read from our own record.** A receiver expecting a ping every 5 minutes with a
  grace G pages on every dark spell longer than about G + 5 minutes. The receiver model replayed over `watcher_cadence.jsonl` (83 days, section 5) reads
  1 page at grace 30 (2026-11-05, the unclean reboot) and 2 at grace 15. *(Corrected 2026-12-10: this
  line first gave dark-spell counts that included the cadence's 1970 seed row and read them as pages;
  replaced by the replay's figures, the original is in this note's history at a2391e99.)* Derived from data; the period and the
  grace are set on the receiver, by its account holder, and are not a number in any decision path here.
- **The ping must carry nothing.** A bare request to a URL. The URL is a secret (whoever holds it can silence
  or fake the switch), so it lives in `.env` beside the bot token, is read through `secret_env`, and is
  scrubbed from every log line as `telegram.scrub` does (S11).

### 3.2 The refined options

- **R-a, status quo plus a same-host page (O4: the watcher sends through the existing bot).** Covers a
  notifier dead with the machine up: no case on record. Covers none of the 16 machine-down events. Adds a
  second sender to the one chat.
- **R-b, an off-machine dead-man, pinged by the watcher while the notifier is fresh.** Covers the machine,
  the network, the watcher and the notifier. The live act is Hussain's: an account with a receiver (S5's
  free tier is one; the choice of receiver is his), its period and grace, and the URL in `.env`. Until then
  the seam reads UNCONFIGURED on the nightly, never GREEN.
- **R-c, R-b and R-a together.** Two pages for a notifier death with the machine up; S6 and S7 argue against
  duplicates, and R-a adds coverage of no measured case.
- **R-d, a second bot, e-mail or an OS notification (the row's three named routes).** Each shares the host
  (1.2: O1, O2, O3); each needs a live act; none covers a measured case.

### 3.3 Break-test before adopting (addendum 411's seven items)

- **Reused holdout:** nothing is fitted. The 83 days that motivated R-b also give its page count; the gate
  (step 4) replays the same days, so its page count is a description of them, not a forecast. Stated.
- **Hindsight labels:** the 11-05 outage is labelled machine-wide by the System log's own Kernel-Power 41,
  written at the time, not by us.
- **Small N per cell:** 1 dark spell over 30 minutes and 1 notifier RED, the same event. *(Corrected 2026-12-10 from "2 dark spells", which counted the 1970 seed row.)* No rate is claimed from them;
  the claim is structural (a same-host sender is down when the host is) and holds at N = 1.
- **Uncounted trials:** six routes considered (O0 to O5); all are in this note.
- **Cost differences:** S5's free tier costs nothing; SMS or phone delivery is paid. The ping is one HTTPS
  request every 5 minutes.
- **A settled ruling it re-opens:** CL-89 component 7 ruled a dead-man on the notifier; R-b extends it off
  the host and does not change it. Content rule 3 (R-CL514-1): the ping carries no content. Addendum 1134
  (asks go to his phone): the receiver's page goes where he chooses, his act. None is re-opened.
- **An existing module it duplicates:** the watcher's notifier check (section 1b) is reused for the
  freshness condition, not copied; `alerts/telegram.py` is not touched. `governance/backup.py` pushes off
  the machine but pages nobody. Nothing pings an external receiver today
  (`tools/capability_inventory.py --check "dead man"` names only `runtime/venue_guard.py`, the venue's).

### 3.4 The recommendation

**R-b**, to be built PROVISIONAL short of the live act if its gate adopts it: a pinger that reads its URL
from `.env`, pings only when the watcher cycle completed and the notifier heartbeat is fresh, records each
attempt's outcome (never the URL), and reads UNCONFIGURED while no URL is set; and a nightly receipt that
never reads GREEN while it is unconfigured. *(Corrected 2026-12-10: first written as "Built
PROVISIONAL"; the gate did not adopt R-b in either run, section 7.1, and nothing for it was built. The
original is at a2391e99.)* R-a is NOT built (S6,
S7: a duplicate page for no measured case). **For Hussain:** whether to adopt R-b, which receiver, and its
grace ~~(this note's data: 30 minutes would have paged twice in 83 days, 15 minutes four times)~~ *(struck 2026-12-10: the replay reads 1 page at grace 30 and 2 at grace 15, section 5)*. Until he
does, the estate is exactly as covered as today, and says so every night.

## 4. Step 4: pre-registration (committed BEFORE its gate `scripts/mc_cl1265_deadman.py` exists)

### 4.1 The world

The watcher's own cadence, `data/health/watcher_cadence.jsonl` on the live tree (path as argv; its sha256 and
row count printed by the gate), from its first real cycle (epoch after 2026-01-01; the 1970 seed row is
dropped). Each row is a completed watcher cycle on the host. The notifier is taken as fresh at every cycle
except where a plant says otherwise (no notifier heartbeat history is stored; the one RED on record falls
inside a watcher dark spell, section 1.1). Read in memory; nothing is written; no clock (every time is a
cadence epoch).

### 4.2 The mechanisms under test (carried in the gate, moved unchanged into the library by the build)

- `should_ping(cycle_completed, notifier_heartbeat, at)`: True only when the watcher cycle completed AND the
  notifier heartbeat is a JSON object whose `last_cycle_epoch` is a number no older than
  `ALERTS_HEARTBEAT_STALE_S` (30 minutes, the watcher's existing bound) at `at`. Absent, torn, non-object or
  non-numeric reads False.
- A receiver model, standing in for the third party (not built; the gate's only): it expects a ping every
  `period` seconds and pages once when no ping has arrived for `period + grace`; it pages again only after a
  ping has arrived (one page per dark spell). `period` = 300 s (the watcher's cycle). `grace` is the
  receiver's setting, Hussain's: the gate reads 15, 30 and 60 minutes and decides at 30 (the watcher's own
  notifier bound, chosen a priori so the off-host page and the on-host RED agree on what "dead" means).
- R-a's model for comparison: a sender ON the host, which can send only at a completed watcher cycle, sends
  when the notifier has been stale for 30 minutes.

### 4.3 The arms

Plants (each must PAGE, read RED, at grace 30, within `period + grace + period` of its start):
P-MACHINE, the measured 2026-11-05 13:21Z dark spell, replayed from the cadence itself; P-NOTIFIER, the
notifier stale for 60 minutes from a seeded cycle, the host and watcher up; P-WATCHER, the watcher's cycles
removed for 60 minutes from a seeded point; P-TORN, the notifier heartbeat unreadable for 60 minutes from a
seeded cycle. Twins (must NOT page, GREEN): T-HEALTHY, a seeded 7-day stretch with no cadence gap over 15
minutes, unplanted; T-SHORT, the notifier stale for 10 minutes from a seeded cycle (under the grace).
Comparison (deciding nothing): R-a under P-MACHINE and P-WATCHER (predicted: no page, the section 1.2 break);
R-b's page count over the whole record at grace 15, 30 and 60.

### 4.4 Seeds

Fixed 1265 and 20261210 (where a plant or twin starts); one fresh seed passed as `--seed`, distinct from
both, chosen when the gate is run and printed with the results.

### 4.5 The decision rule (fixed now)

**R-b ADOPT** if, on all three seeds, every plant pages within its bound and neither twin pages. Otherwise
DO NOT ADOPT, and CL-1265 stays open on this reading. Reported, deciding nothing: R-a's pages under
P-MACHINE and P-WATCHER, and the whole-record page counts at grace 15, 30 and 60 (section 3.1 read 4, 2 and 1
dark spells; the gate's counts must agree with the cadence or the discrepancy is reported).

No decision count is drawn from a time series that a feasibility block would bound: the cadence is replayed
whole, and the plants are placed, not sampled for a rate.

### 4.6 What is NOT claimed

The receiver is modelled, not tested: its own availability, delivery latency and phone delivery are not
measured, and nothing here grades any vendor. The notifier is assumed fresh outside the plants, because its
heartbeat history is not stored; a real notifier death on the record would have shown as a
`WATCH.alerts_notifier` RED, and there is one, inside a machine-dark spell.

## 5. Step 4 results, against the pre-registration at 80d02f5b (gate committed alone at 241affb8)

Run 2026-12-10 ~22:40Z by `py -3.14 scripts/mc_cl1265_deadman.py --seed 48611 --out
artifacts/mc_cl1265_deadman/run1.json` (fresh seed 48611, distinct from 1265 and 20261210). Cadence sha256
846a957739ba8d36, 23,701 cycles, 2026-09-19T10:46Z to 2026-12-10T21:46Z.

| Arm | seed 1265 | seed 20261210 | seed 48611 |
|---|---|---|---|
| P-MACHINE | RED | RED | RED |
| P-NOTIFIER | MISSED | MISSED | MISSED |
| P-WATCHER | RED | RED | RED |
| P-TORN | RED | RED | RED |
| T-HEALTHY | GREEN | GREEN | GREEN |
| T-SHORT | GREEN | GREEN | GREEN |

Reported, deciding nothing: R-a (a sender on the host) sent 0 messages during P-MACHINE's spell and 0 during
P-WATCHER's outage, as section 1.2 predicted. Whole record: grace 15, 2 pages (2026-11-04T14:36Z,
2026-11-05T13:41Z); grace 30, 1 page (2026-11-05T13:56Z); grace 60, 0.

**VERDICT by the rule fixed at 80d02f5b: DO NOT ADOPT.** R-b stays unadopted on this reading.

### 5.1 Why, and what it does to R-CL1265-1

- **P-NOTIFIER is missed by the design, not by chance.** The notifier's heartbeat stops advancing at the
  plant's start, but `should_ping` keeps it fresh for `ALERTS_HEARTBEAT_STALE_S` (30 minutes); only then do
  the pings stop, and the receiver waits its own period plus grace (35 minutes) before paging. A dead
  notifier therefore pages about 65 minutes after it stopped, and the plant lasted 60. The pre-registered
  bound (`period + grace + period` from the plant's start) was the bound for a machine or watcher death,
  wrongly applied to a notifier death. That is my error in section 4.3, recorded here, not corrected there.
  P-TORN pages within the bound because an unreadable heartbeat is not fresh at once.
- **Section 3.1's page count was wrong.** It read "over 30 minutes, 2" from the cadence's gaps, but the
  receiver pages only after period plus grace (35 minutes): the 2026-11-04 spell (0.49 h, 29.4 minutes) does
  not reach it. One page in 83 days at grace 30, on the unclean reboot. Struck by this note, not edited above.
- **What stands.** A same-host route sent nothing in either host or watcher outage (R-a: 0 and 0), the
  structural break of section 1.2, now measured on the replay. R-b paged on the machine, the watcher and a
  torn heartbeat on all seeds, and never on a healthy week or a blip.
- **What follows.** A second run with its own pre-registration (section 6): the same mechanism, its
  notifier-death latency stated as what the design does (stale bound, then period plus grace), and plants
  long enough to test that latency rather than a bound it never claimed.

## 6. Step 4 pre-registration, run 2 (committed BEFORE its gate `scripts/mc_cl1265_deadman_run2.py` exists)

Run 1's results (section 5) are read; this run is a NEW trial and is counted as one (two runs of this gate in
all). The world (4.1), the mechanism `should_ping` and the receiver model (4.2) are unchanged and imported
from `scripts/mc_cl1265_deadman.py` at 241affb8; nothing in them is edited.

### 6.1 What changes, and why

- **The latency each plant is held to is the one the design states**, not one bound for all: a host or
  watcher death, and a torn heartbeat, stop the pings at once, so they must page within `period + grace +
  period` of the plant's start (35 + 5 = 40 minutes at grace 30, as run 1). A notifier whose heartbeat stops
  advancing keeps the pings going for `ALERTS_HEARTBEAT_STALE_S`, so it must page within `STALE_S + period +
  grace + period` of its start (30 + 40 = 70 minutes at grace 30).
- **The notifier plant lasts 90 minutes** (P-NOTIFIER-90), longer than its stated latency; P-MACHINE,
  P-WATCHER and P-TORN keep run 1's form. A new plant, P-NOTIFIER-60, repeats run 1's 60-minute notifier death
  and must NOT page (it is shorter than the stated latency): it pins the limit run 1 found as a stated
  property, so a later change to the latency is seen.
- Twins unchanged (T-HEALTHY, T-SHORT).

### 6.2 Seeds

Fixed 1265 and 20261210; one fresh seed passed as `--seed`, distinct from both and from run 1's 48611,
chosen when the gate is run and printed with the results.

### 6.3 The decision rule (fixed now)

**R-b ADOPT** if, on all three seeds, P-MACHINE, P-NOTIFIER-90, P-WATCHER and P-TORN page within their
stated latency, P-NOTIFIER-60 does not page, and neither twin pages. Otherwise DO NOT ADOPT, and CL-1265 stays
open on this reading with no third run on the same mechanism. Reported, deciding nothing: each plant's
latency in minutes, and the whole-record page counts at grace 15, 30, 60 (must equal run 1's).

### 6.4 What is NOT claimed

As 4.6. And: a notifier-only death shorter than about 65 minutes at grace 30 pages nobody off the host. That
is a stated limit of R-b, which Hussain can shorten by choosing a shorter grace on the receiver (at grace 15:
about 50 minutes, and 2 pages in 83 days instead of 1, run 1's whole-record counts).

## 7. Step 4 results, run 2, against the pre-registration at 91d105c5 (gate committed alone at 8e25bbde)

Run 2026-12-10 ~22:55Z by `py -3.14 scripts/mc_cl1265_deadman_run2.py --seed 73907 --out
artifacts/mc_cl1265_deadman/run2.json` (fresh seed 73907, distinct from 1265, 20261210 and 48611). Cadence
sha256 8d6bab271878f933 (the live store had grown by one cycle since run 1), 23,702 cycles.

| Arm (latency in minutes) | seed 1265 | seed 20261210 | seed 73907 |
|---|---|---|---|
| P-MACHINE (<= 40) | RED (35) | RED (35) | RED (35) |
| P-NOTIFIER-90 (<= 70) | RED (60) | RED (60) | RED (60) |
| P-WATCHER (<= 40) | RED (30) | RED (30) | RED (30) |
| P-TORN (<= 40) | RED (30) | RED (30) | RED (30) |
| P-NOTIFIER-60 (must not page) | SILENT | PAGED | PAGED |
| T-HEALTHY | GREEN | GREEN | GREEN |
| T-SHORT | GREEN | GREEN | GREEN |

Whole record: grace 15, 2 pages; grace 30, 1; grace 60, 0, equal to run 1's.

**VERDICT by the rule fixed at 91d105c5: DO NOT ADOPT.** By that rule there is no third run on this
mechanism, and CL-1265 stays open on this reading.

### 7.1 Why, and what it does to R-CL1265-1

- **The mechanism did what it is for, every time; the twin I set was on the boundary.** With pings only at
  5-minute cycles, the last fresh ping after a notifier stops is at 25 minutes (the 30-minute cycle reads 30
  minutes plus the notifier's last stamp, stale), and the receiver pages 35 minutes after that: 60 minutes,
  not the 65 section 6 stated. A 60-minute notifier death ends exactly at the page time, and cycle jitter of
  under a second decides it. Both runs failed on my statement of the notifier-death latency, not on a
  missed outage: P-MACHINE, P-WATCHER, P-TORN and P-NOTIFIER-90 paged on all six seeds of the two runs, and
  no twin paged on a healthy week or a blip.
- **So there is no ADOPTED recommendation to build on.** Nothing is built for R-b. What Hussain is given is
  the measured picture, each part of it from the record, none of it a recommendation this note may call
  adopted:
  - a route on the host (a second bot, e-mail, an OS notification, or the existing bot from the watcher)
    sent nothing in the one outage on record, nor in a replayed watcher outage (run 1, R-a: 0 and 0);
  - an off-machine dead-man, pinged by the watcher while the notifier is fresh, paged on every machine,
    watcher, torn-heartbeat and long notifier plant in both runs (latency 30 to 35 minutes; 60 for a
    notifier death), and never on a healthy week, at 1 page in 83 days at grace 30 (2 at grace 15);
  - its live act is his either way: a receiver account, its grace, the URL in `.env`.
- **Step that was skipped (drill step 23):** step 13's "check it misses no scenario" was run on the
  mechanism, but the latency the plants were held to was derived by hand twice instead of being read off
  the replay first. A third pre-registration would have to be written after looking at the latency, which is
  exactly the reuse of results this rule forbids.

### 7.2 Graded sources, summary (the full table is section 2)

| Grade | Source | Bears on |
|---|---|---|
| A | Chromik et al. 2022, alarm-fatigue systematic review | against duplicate or frequent pages |
| B | Prometheus alerting practices, metamonitoring | for an external check surviving total internal failure |
| B | kube-prometheus Watchdog runbook | for an external receiver of the pipeline's dead-man |
| B | SRE Workbook, Monitoring | loose coupling of the monitoring's parts |

**Simulation leg:** scripts/mc_cl1265_deadman_run2.py (run 2, record artifacts/mc_cl1265_deadman/run2.json;
it imports run 1's gate of section 4 unchanged, whose record is artifacts/mc_cl1265_deadman/run1.json); both
runs NOT ADOPTED.

**Agreement:** the three legs agree that a same-host route cannot report the outage on record: the
measurement (a whole-machine unclean reboot), the replay (R-a sent 0 in both outages) and the sources (S1,
S2, S4: the alarm on a failed pipeline must sit outside it). They disagree on whether to add an off-host
route: the sources and the replay support it, the alarm-fatigue source (S6, grade A) argues against
frequent pages, and our record says the page would have been rare (1 in 83 days at grace 30). The gate did
not adopt it, for the reason in 7.1, so the disagreement goes to Hussain unresolved, with the figures.

## 8. Built as RULED (Hussain, 2026-12-11, "yes", ledger addendum 1710; session A10)

The ruling takes R-b over the gate's NOT ADOPTED verdict. It names healthchecks.io's free tier and a 30-minute
grace, and the account and check URL are his act. Built:

- `adaptive_apex/health/deadman.py`:
  - `cycle` pings a bare GET only while the notifier heartbeat is FRESH (`watcher.notifier_reading`, the
    watcher's 30-minute bound).
  - Each attempt is recorded as PINGED, FAILED, WITHHELD or UNCONFIGURED in `data/health/deadman_state.json`,
    written whole through `durable_replace`. The URL is never written, and exception text is scrubbed.
  - `deadman_receipt` is the nightly's reading, `HC.deadman.ping`. It reads SKIPPED "UNCONFIGURED" while
    `DEADMAN_PING_URL` is absent from `.env`, and is never GREEN. It reads AMBER on a failed last ping or on
    no success within the grace, and GREEN on a success within the grace.
- `scripts/run_health_watcher.py` calls `cycle` after the heartbeat is written, so only a COMPLETED cycle
  pings, inside a never-raise guard.
- `scripts/run_health_checker.py` appends `deadman_receipt` beside the notifier's.

**Still Hussain's act, named and unbuilt:**
- create the healthchecks.io check: period 5 minutes, grace 30 minutes, his chosen alert route;
- put its ping URL in `.env` as `DEADMAN_PING_URL`.

Until he does, the switch is UNCONFIGURED on every cycle and on every nightly.

**What it does that the check does not require:** the plants asked for a page on four outages. The state
file also names a switch that cannot reach its receiver on the machine (AMBER), so a receiver outage or a
revoked URL is not read as health.

**Plants:** `tests/test_cl1265_deadman.py`
- 7 on HEAD: 7 failed (the module is absent and the watcher does not call it).
- 7 on the build: 7 passed.
- The twin: a recent success reads GREEN.
