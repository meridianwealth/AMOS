# R-F129 — the activity section on Telegram

*Session adaptive-apex-oneclick-prod-18, 2026-11-04. Cluster F129-TELEGRAM-ACTIVITY-FEED (F129#2), row
CL-514, RULED option 1 as R-CL514-1 in ledger addendum 1043, handed by Hussain ("give it", then "yes" at
this terminal). Grades: A peer-reviewed, B practitioner, C marketing or anecdote, D our own measurement,
E a priori.*

## 1. Route (R4, in order)

**The claim.** Vault `05-build/open-items.md` CL-514: *"The one channel Hussain reads, Telegram, carries
nothing about what the live release is DOING"*. The file is `adaptive_apex/alerts/rules.py`, `digest`, whose
docstring says it reads *"the nightly report's own words, the work orders by their dated ids, the watcher
heartbeat and the daemon table"*.

1. Our own data: `rules.digest` run on 2026-11-04 returned ten lines. None names the creation loop, the hunt
   or a forward state beyond the day's fill count.
2. The docstring agrees with what it does. It does not claim more.
3. Provenance and scope: `content.py` rule 3 forbids any strategy figure on this channel by construction. It
   says nothing against counts and words.
4. Consumer: Hussain. No decision path reads the digest.
5. The store: every part is measured (section 2) and printed nowhere on this channel.
6. The ledger: addendum 1043 rules what to build.

**Answered at step 6.** The claim stands and its remedy is ruled.

## 2. Check what exists

`tools/capability_inventory.py --check activity` names `reporting/crew_activity.py`, read and used. No
activity account on Telegram exists. Each line uses the record's own reader where one exists:

| Line | Hussain's words | Record | Reader |
|---|---|---|---|
| `release` | what live copy is doing | `data/governance/releases.json` | `live_root.release_state` |
| `live_bot` | what live copy is doing | `data/live_state.json` | read directly: state, symbol, order count |
| `orders` | what live copy is doing | `data/live/order_events.jsonl` | `order_event_log.read` |
| `created` | how many strategies get created | `bg_passes.jsonl`, `bg_failures.jsonl` | `creation_funnel._tail_rows` |
| `funnel` | how many strategies get created | the same two | `creation_funnel.measure_creation_funnel` |
| `record` | how many strategies get created | `data/trials/kc4_pool.jsonl` and the same two | `judgement_record.reconcile`, `counts` |
| `hunt` | where its looking | `bg_hunt_allocation.jsonl` | the newest `plan` row |
| `cells` | where its looking | `bg_progress.jsonl` | the newest 3,000 cells |
| `prospecting` | where its looking | `targeting_table.json`, `fabric_ledger.jsonl` | `crew_activity.project`, the table |
| `gaps` | where its looking | `bg_data_gap_state.json` | the state file, never `bg_parked.jsonl` |
| `admitted` | forward testing results | `data/tester/registry.jsonl` | rows counted |
| `t0` | forward testing results | `data/tester/t0_parity.jsonl` | the last row per strategy |
| `t1` | forward testing results | `data/tester/t1_state.jsonl` | the last row per strategy, trades summed |
| `t2` | forward testing results | `data/tester/t2_status.json` | `state` only |
| `exposure` | forward testing results | `data/tester/telemetry.jsonl` | `forward_exposure.exposure_of` |
| `learning` | etc | the eight mechanism records | `failure_learning.project`, key and status only |

`activity.SOURCES` is this table in code, and the gate removes each record it names.

## 3. Differential

- **Candidate A: nothing renders the activity.** Evidence: the digest's lines and the command list.
- **Candidate B: it reaches him another way and the channel is fine.** The run room serves the keys, and the
  bot's free-text tier can read them. Separating evidence: his own words are about this channel, and an ask
  costs up to USD 1 a run and must be thought of. Addendum 1043 settles it: A.

## 4. Gap

Missing: an account of what the release is doing on the one channel he reads. Today, in its absence, he asks
the bot each time, or does not know. The creation loop stopping at 16:45 on 2026-11-04 (section 8) is the
kind of thing this account exists to show.

## 5. Classification

No money, venue order, universe or compliance act. No section 51 or 46.3 amendment. No new number in a
decision path, since no decision path reads it. An external send, but on the channel already ruled, under the
content rule unchanged. **Not a stop.** One reading is provisional: R-F129-1 (section 9).

## 6. Pre-mortem

Assume this failed in a month. Likely reasons:
1. **He stopped reading it.** Ancker measured acceptance falling with repeated, low-information alerts. Hence
   one silent message a day and no alerting from this section.
2. **A word misled him.** It already nearly did: see section 8's WAITING finding, and FLOWING beside a last
   pass five days old. Hence the route split and the last-pass date on the same line.
3. **A store's shape moved** and a line went UNREAD. It says so by name, and only that line is lost.
4. **The section grew past one message.** It is 1,921 characters today and `_cut` marks a cut.

## 7. Research, graded

| Grade | Source | What it gives | How it was used |
|---|---|---|---|
| A | Endsley, *Toward a theory of situation awareness in dynamic systems*, Human Factors 37(1), 32-64, 1995 | Awareness is built in levels: perception, comprehension, projection. The display is where the first level comes from | Why an account of state is owed at all. Counts and words serve the first two levels; this section projects nothing |
| A | Bainbridge, *Ironies of automation*, Automatica 19(6), 775-779, 1983 | A monitor of an automated system holds a picture of something they no longer run, and monitoring is itself hard work | Keep it short, and make a stopped thing read as stopped |
| A | Fitz et al., *Batching smartphone notifications can improve well-being*, Computers in Human Behavior 101, 84-94, 2019 (one randomized field experiment, 237 people in India, two weeks; not replicated) | Three batches a day beat immediate delivery and beat hourly; no notifications at all raised anxiety | One batch, not a stream. The "none" arm is the case for building this rather than leaving him to ask |
| A | **Against:** Ancker et al., *Effects of workload, work complexity, and repeated alerts on alert fatigue*, BMC Medical Informatics and Decision Making 17:36, 2017 (observational, 112 clinicians, 3.5 years) | Acceptance fell 30% for each extra reminder per encounter and 10% for each 5-point rise in repeated reminders | Argues against adding lines that repeat. It shaped the design: one message a day, silent, each line a different record. A daily summary that rarely changes is still exposed to this |
| B | Ewaschuk, *My Philosophy on Alerting*, and the Google SRE monitoring chapter (Google practitioners; sells nothing directly) | Page only for urgent things; put cause and detail in dashboards. Tiers: page, ticket, dashboard | This section is the dashboard tier: silent, no action demanded. Already adopted in `research/R-ALERTS-notifications.md` |
| ruling | This estate: `content.py` rule 3 and `metric_gate.py` | No strategy figure on this channel | Unchanged. Figures are a later build |

**Decided on A, shaped by B.** The literature does not study this exact shape (one owner, one daily phone
digest of a research system). The Fitz population and Ancker's clinical setting are both distant, so this is
direction, not a number. Whether he finds it useful is E: the 👍/👎 route does not cover it, and his next
message about it is the only test.

**Own measurements, this tree, 2026-11-04 (D).** The digest alone is 3,411 characters. The section is 1,921
characters and takes about 7 seconds to compose, so 5,332 characters would not fit one 4,096-character
message. Period rows: 11,661 WAITING, 1,301 STALE, 320 QUIET, 44 ACTIVE, 9,367 unrecorded. The newest week's
35 ACTIVE strategy-days match T1's 35 paper trades, an independent check on the period reading.

## 8. Reconciliation

- **Code against ruling.** The ruling says "a section of the daily digest". The code's limit is 4,096
  characters, and the digest alone uses 3,411. Inside one message, a cut would lose the digest's tail, which
  is the shelved conditions and cost-needs lines CL-491 was built to deliver. So the section is the digest's
  second message, with its own outbox row: R-F129-1.
- **Code against docstring: WAITING.** `forward_exposure.one_per_period` keeps the LAST row of a period, and T1
  writes about 46 a data day, most of which see no new bar. Read through it, every strategy's newest word was
  WAITING and no period in the record read exposed, though 364 raw rows read ACTIVE or QUIET. The line reads a
  period by the word that saw a bar. The reader's own reduction is logged as a fault, not changed here.
- **Silent zero next door.** `l_emitter._tiers` has `reg = _count_lines(...) or 0`, so a missing registry reads
  "admitted 0" on the run room. I did not reuse it, and it is logged.
- **The record line.** On first run `judgement_record` raised `KeyError: 'batch_id'`. prod-2f fixed that under
  addendum 1062 while this build ran. It then raised `JSONDecodeError` on the pool's NUL tail, from the machine
  stop of 16:45 on 2026-11-04. The line reads UNREAD and says so, which is the mechanism working on a real fault.

## 9. Simulation and break test

No figure, threshold or policy moves, so nothing needs a Monte Carlo. `scripts/mc_f129_activity_feed.py` is a
plant gate, pre-registered in its docstring. The seed moves only the canary and the planted counts.

Result: GREEN on fixed seeds 20261104 and 7 and on fresh seed 91234. All four plants RED: `metric` on I2,
`silent-zero` on I1, `clock` on I3, `last-row` on I5.

**Defects in the gate, found by running it.** The clock plant first read NOT FIRED, because the world's planted
day was the day of writing, so a line dated by the machine's clock read correct. The planted day is now far from
any run's today. I6's first form counted every message in a second cycle and failed on a page unrelated to this
build; it now counts only the digest's and the section's heads. And I1 showed that `judgement_record` reads short
when a judged-row file is missing, so the line now refuses that.

Break test:
- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** none apply. Nothing is selected.
- **A settled ruling it re-opens:** rule 3 is unchanged. R-CL514-1's "section of the daily digest" is read as a
  second message, marked provisional.
- **An existing module it duplicates:** no reader is reimplemented. T0, T1 and T2 have no reader of their own, so
  they are read directly, last row per strategy.
- **The metric canary's limit:** it plants the keys listed in `METRIC_KEYS`. A new metric key added to a store is
  safe only because each line reads named keys, which the canary does not itself prove.
- **Prose readers:** `failure_learning`'s `failed`, `response` and `effect` texts carry search statistics, so only
  `key` and `status` are read.
- **Cost of the poll:** `/activity` blocks the poll for about 7 seconds. Acceptable on a command he types; the
  daily send is once.
- **R-F129-1 itself:** a second message could fail while the digest succeeds. Its own row retries it alone (I6).
  The watcher's digest alarm does not watch the section, so a section that never sends is visible only in the
  outbox and by its absence. Stated, not closed.

**R-F129-1, provisional, in force awaiting presentation:** the section is the digest's second message, not text
inside it. Alternatives: inside one message, losing the digest's tail on most days (measured above); or the section
first, losing the cost-needs lines instead. Recommendation: second message.

**What the mechanism does that no check requires (R3):** it says how far each record is behind, so a stopped loop
reads as stopped; it names a missing or unreadable record in place of a count; it reads a period by the word that
saw a bar.

**Agreement:** code, ruling and research agree on counts and words, once a day, silently. They disagree in two
places. The ruling's "section" against the code's message limit, resolved by R-F129-1. And the reader's last-row
reduction against its own docstring, logged rather than resolved here. The research cautions against the build in
one respect (Ancker), and nothing here measures whether he keeps reading it.
