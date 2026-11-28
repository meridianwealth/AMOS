# R-CL926 — a wake for idle sessions (F250-IDLE-SESSION-WAKE)

Row CL-926 (K00:design, needs a ruling). Session A14, worktree wt-A14, from
2026-11-20. Handed by amos-assistant on Hussain's word of 2026-11-20 (ledger
note 41ab5f85, *"yes for the heartbeat decision"*): design, by the four steps,
a wake for a session that ended a turn with its next step known and nobody
prompting it. **Nothing is built before he rules.** One ask goes to the
assistant at the end.

**The gap (R3).** Nothing in the estate wakes a session between messages. A
session ends its turn and stays ended until Hussain, the assistant or a peer
messages it. What the estate does today in its absence is measured in step 1.

**The options as handed, before any is broken.**

- **(a)** a timer wakes amos-assistant every N minutes to run the stall reader
  and message only sessions idle WITH a startable hand;
- **(b)** each session's own Stop hook or scheduled wake re-prompts it when its
  hand has a known next step;
- **(c)** wake on events only (a claim released, a door-line turn, a ruling
  recorded, a close finished), with no timer;
- **(d)** nothing.

## Step 1 — each option broken alone, on our own records (2026-11-20)

### Step 1.1 What was measured, and how

**An idle episode** is the time from an engineering session's end of turn to
the next thing that prompts it, when that is at least 5 minutes. Five minutes
is chosen a priori: less is a conversation's turnaround. The sessions are the
fifteen worktree sessions A1 to A15, read from their own transcripts (turn
times) since 2026-11-13T20:09Z, the coordinator block's day 0
(`coord_speed.BLOCK_DAY0`), to 2026-11-20: 6.69 days.

Each episode carries three readings:

- **kind**, from the session's OWN last words in that turn, by fixed patterns,
  first match wins: CLEAR (it says it waits to be cleared), HUSSAIN (it waits
  on him for a ruling or a word), PEER (it waits on the assistant, a named
  session, a queue or a close), NEXT (it names a next step of its own), NONE;
- **hand**, from the board and the close queue: an OPEN hand with no close
  submitted when the turn ended, or not;
- **woken by**: the assistant, a peer, its own subagent or background task, a
  restart, or a prompt typed at its terminal.

All figures below are derived from data: the transcripts under the Claude
projects folder for wt-A1 to wt-A15, `data/governance/assignments/assignments.jsonl`
and `data/governance/close_queue.jsonl` on the live tree, read on 2026-11-20
by the script at the end of this step.

### Step 1.2 The record

590 idle episodes, 1,414 session-hours, in a window of about 2,408
session-hours (15 sessions for 6.69 days). **The sessions were idle about 59%
of the time.** Median episode 18.2 minutes, p90 355.8.

| kind (the session's own words) | episodes | idle hours | share of idle | median min | p90 min | over an hour | of which 23:00Z to 10:00Z |
|---|---|---|---|---|---|---|---|
| CLEAR — waiting to be cleared | 118 | 441.6 | 31% | 47.7 | 844.6 | 49 | 242.5 h |
| HUSSAIN — waiting on a ruling or his word | 56 | 295.8 | 21% | 35.0 | 871.3 | 20 | 144.7 h |
| NONE — no pattern | 162 | 341.7 | 24% | 12.6 | 134.4 | 33 | 173.5 h |
| **NEXT — a next step of its own, unprompted** | 73 | **184.1** | **13%** | 26.4 | 296.8 | 24 | 81.9 h |
| PEER — waiting on the assistant, a peer, a queue, a close | 181 | 151.1 | 11% | 11.3 | 47.8 | 11 | 56.1 h |

**The first finding, before any option: the idle this row names is the smaller
part.** NEXT is 13% of idle hours. CLEAR and HUSSAIN together are 52%, and both
wait on an act only Hussain can do. A wake of any kind cannot touch them; it
can only spend tokens on them.

**Who ends an idle today.** By hours: the assistant 1,057.6 (75%), a prompt
typed at the terminal 206.8, a restart 99.1, the session's own task 36.1, a
peer 14.5. The assistant is already the waker. What is missing is anything
that wakes the assistant, or a session, when nobody is at a keyboard: 699 of
the 1,414 idle hours fall between 23:00Z and 10:00Z.

**The board cannot tell the kinds apart.** Among episodes where the session
held an open hand with no close submitted (1,041 hours), 173 hours are NEXT,
312 are CLEAR, 292 are HUSSAIN, 183 are NONE and 81 are PEER. "Idle with a
hand" is next-step-known for 17% of its hours.

### Step 1.3 How far the readings can be trusted

- **The kind is a pattern on prose.** A seeded sample (seed 926) of 20 episodes
  of at least 30 minutes, five a class, was read against the first version of
  the patterns, which had no CLEAR class. Read by eye: of 5 NEXT, 4 were
  sessions saying they waited for Hussain to clear them; of 5 PEER, 2 were
  truly waiting on a peer, 1 on a clear, 1 named its own next step and 1
  nothing; of 5 HUSSAIN, all 5 waited on him (2 of them for a clear); of 5
  NONE, 1 waited on Hussain, 1 named a next step, 3 nothing actionable.
- **So the CLEAR class was added and everything above is the second version.**
  The first version read NEXT at 404.8 hours and HUSSAIN at 307.9. More than
  half of that NEXT was sessions waiting to be cleared. The second version was
  NOT re-sampled: its error is unmeasured. From the first sample, NONE and PEER
  each still hide some next-step-known idle (1 in 5 each, on 5).
- **The hand is read by day,** because the board dates a hand and does not time
  it. A hand given later on the same day counts as held all day.
- **Small N where it matters:** 73 NEXT episodes, 24 of them over an hour.

### Step 1.4 Each option, broken

**(a) a timer wakes the assistant every N minutes; it messages sessions idle
with a startable hand.**

- *Break a1: its signal is wrong five times in six.* "Idle with a hand" is
  next-step-known for 17% of its hours (step 1.2). The stall reader reads the
  board, the progress log, the close queue and commits (`tools/stall_reader.py`,
  its header), and none of those says whether a session waits on a clear or a
  ruling. As handed, (a) would message mostly sessions that cannot act.
- *Break a2: the most it can take back, and what that costs.* If every wake
  found every NEXT episode and the session then worked, a timer of N minutes
  takes back the part of each episode beyond N:

  | N | wakes in the 6.69 days | NEXT hours taken back, at most | PEER hours, at most |
  |---|---|---|---|
  | 15 min | 642 | 168.4 | 118.4 |
  | 30 min | 321 | 158.6 | 107.2 |
  | 60 min | 160 | 145.4 | 97.7 |
  | 120 min | 80 | 129.9 | 87.7 |
  | 240 min | 40 | 108.6 | 74.4 |

  A four-hour timer keeps 59% of what a fifteen-minute one could take back,
  on a sixteenth of the wakes. The price of a wake is NOT yet on this note's
  record: the hand relays about USD 2.1 an assistant wake at a 295k context
  (research/R-CLEAR-PER-CLUSTER.md, A10), which step 2 reads before it is used.
- *Break a3: it wakes the one session that is already the bottleneck's
  remedy.* The assistant ends 75% of idle hours today when it is awake. A
  timer makes it awake at night. It does not make Hussain awake, and 387 of
  the night's 699 idle hours are CLEAR or HUSSAIN.

**(b) each session wakes itself when its hand has a known next step.**

- *Break b1: it cannot clear itself.* The largest kind, CLEAR, is 442 hours of
  sessions that say they are done and wait to be cleared before the next
  cluster. A self-wake leaves them where they are, and under CL-692 a session
  may not start a second cluster in the same context (step 2 reads that
  ruling's words).
- *Break b2: it has nothing to read its own state from.* "A known next step"
  exists today only as prose in the session's last message. Nothing
  machine-readable says NEXT, CLEAR or HUSSAIN. A hook that wakes on "has an
  open hand" has break a1; a hook that wakes always burns tokens on 52% of
  idle.
- *Break b3: a woken session that still cannot act ends its turn again,* and
  is woken again. On HUSSAIN idle (median 35 minutes, p90 871) that is a loop
  with a cost and no product.
- *Break b4: what one wake of an engineering session costs is unmeasured.*
  Nobody has recorded it. It is not zero and not the assistant's figure.

**(c) events only, no timer.**

- *Break c1: it serves the kind that is already short.* PEER idle is 151 hours
  with a median of 11 minutes, and the assistant already ends 74% of its
  hours. Its tail is where the gain is: 11 episodes over an hour.
- *Break c2: it does nothing for NEXT.* A session with a next step of its own
  is waiting on no event, by definition. 184 hours untouched.
- *Break c3: a ruling recorded is an event, and it is the one that turns
  HUSSAIN idle into work.* 272 of HUSSAIN's 296 hours ended with a message from
  the assistant. How long a ruling sits between being given and being relayed
  is S2's question (`coord_speed`: p75 338 minutes against a guard of 300); it
  is not separated here from the wait for the ruling itself.
- *Break c4: an event needs an emitter at each place it happens.* Four are
  named; none exists as an event today.

**(d) nothing.**

- *Break d1:* 184 hours of NEXT idle in 6.69 days, about 27 session-hours a
  day, continue, with whatever of NONE and PEER hides more.
- *Break d2:* the coordinator block's own guard fails on it: S1's idle median
  reads 39.5 minutes against 14 (`tools/coord_speed.py score`, re-run
  2026-11-20).
- *What (d) does not lose:* the 52% that waits on Hussain. No option gets it
  back.

### Step 1.5 What step 1 hands to step 2

1. The largest idle is not in the row: sessions waiting to be cleared (31%).
   Whether a clear can be anyone's act but his is CL-692's ruling, which step 2
   reads in full before anything is said about it.
2. No option can work without a session DECLARING which kind of idle it is in.
   Today that is prose.
3. The price of a wake, for the assistant and for an engineering session, must
   be on record before any interval is weighed.
4. What the literature knows about polling against events, and about waking a
   worker that cannot yet act.

### Step 1.6 The measurement script, verbatim

`py -3.14 measure_cl926_idle.py <claude projects dir> <live data/governance dir>`

```python
"""CL-926 step 1: the two kinds of idle, measured on our own records. Read-only; prints JSON.

    py -3.14 measure_cl926_idle.py <claude projects dir> <live data/governance dir> [since ISO]

AN IDLE EPISODE is the time from an engineering session's end of turn (an assistant message whose
stop_reason is end_turn) to the next thing that prompts it (a user event that is not a tool result),
when that time is at least MIN_IDLE_MIN. Sessions are the worktree project folders wt-A1 .. wt-A15.

Each episode gets three readings, none of them a judgement by this script's author after the fact:
  kind      from the session's OWN last words in that turn, by fixed patterns, first match wins:
            CLEAR (it says it waits to be cleared, which is Hussain's act under CL-692),
            HUSSAIN (it says it waits on him), PEER (it waits on the assistant, a named session, a queue
            or a close), NEXT (it names a next step of its own), NONE (no pattern)
  hand      from the board and the close queue: did the session hold an OPEN hand with no close submitted
            when the turn ended (HAND) or not (NO_HAND)
  woken_by  what ended the idle: amos-assistant, a peer session, its own subagent or background task,
            a restart (the first prompt of a new transcript), or typed at its terminal (Hussain)
"""
import collections, datetime, glob, json, os, re, statistics, sys

PROJECTS, GOV = sys.argv[1], sys.argv[2]
SINCE = sys.argv[3] if len(sys.argv) > 3 else "2026-11-13T20:09:00Z"   # the coordinator block's day 0
MIN_IDLE_MIN = 5.0     # chosen a priori: under five minutes is a conversation's turnaround, not idleness

HUSSAIN = re.compile(r"\b(wait\w*|until|once|when|after|needs?)\b[^.\n]{0,90}\b(Hussain|he (?:has )?(?:rule[sd]?|typed|approve[sd]?)"
                     r"|his (?:ruling|word|typed|approval|batch|confirm))", re.I)
PEER = re.compile(r"\b(wait\w*|until|once|when|after)\b[^.\n]{0,90}\b(the assistant|amos-assistant|A\d{1,2}\b|my turn|the queue"
                  r"|close (?:result|finishes|is)|relay\w*|report(?:s|ed)?\b)", re.I)
CLEAR = re.compile(r"clear-ready|\b(after|until|once|ready (?:for|to be)|have Hussain|asked|safe to)\b[^.\n]{0,70}"
                   r"/?\bclear(?:ed|s)?\b", re.I)
NEXT = re.compile(r"\b(NEXT\b|next step|then I\b|I (?:will|land|commit|start|continue|write|run)\b|still owed|remaining)", re.I)


def ts(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def text_of(msg):
    c = (msg or {}).get("content")
    if isinstance(c, str):
        return c, True
    parts, prompt = [], False
    for b in c or []:
        if isinstance(b, dict) and b.get("type") == "text":
            parts.append(b.get("text") or "")
            prompt = True
    return "\n".join(parts), prompt


def source(text, first_of_transcript):
    m = re.search(r'<cross-session-message[^>]*from-name="([^"]+)"', text)
    if m:
        return "amos-assistant" if m.group(1) == "amos-assistant" else "peer"
    if "<agent-message" in text or "<task-notification>" in text or "SubagentHandback" in text:
        return "own task"
    if first_of_transcript:
        return "restart"
    return "typed (Hussain)"


# ---- the board, by day, and the close queue, by time
handed = collections.defaultdict(list)       # session -> [(day, cluster, 'open'|'shut')]
with open(os.path.join(GOV, "assignments", "assignments.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") == "handed":
            handed[r.get("session")].append((str(r.get("on")), r.get("cluster"), "open"))
        elif r.get("event") in ("closed", "withdrawn"):
            handed[r.get("session")].append((str(r.get("on")), r.get("cluster"), "shut"))
submitted = collections.defaultdict(list)    # cluster-number prefix -> [time]
with open(os.path.join(GOV, "close_queue.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") == "submitted" and r.get("t"):
            submitted[str(r.get("id")).split("-")[0]].append(ts(r["t"]))


def has_hand(session, t0):
    state = {}
    for day, cluster, what in handed.get(session, []):     # file order is time order
        if day <= t0.date().isoformat():
            state[cluster] = what
    for cluster, what in state.items():
        if what != "open":
            continue
        if not any(t <= t0 for t in submitted.get(str(cluster).split("-")[0], [])):
            return True
    return False


episodes = []
since = ts(SINCE)
for d in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-wt-A*"))):
    session = os.path.basename(d).rsplit("-", 1)[-1]
    if not re.fullmatch(r"A\d{1,2}", session):
        continue
    stream = []                                   # (time, 'end'|'prompt', text, first_of_transcript)
    for f in glob.glob(os.path.join(d, "*.jsonl")):
        first, last_text = True, ""
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("isSidechain") or not r.get("timestamp"):
                    continue
                msg = r.get("message") if isinstance(r.get("message"), dict) else None
                if r.get("type") == "assistant" and msg:
                    t, _ = text_of(msg)
                    if t.strip():
                        last_text = t
                    if msg.get("stop_reason") == "end_turn":
                        stream.append((ts(r["timestamp"]), "end", last_text, False))
                elif r.get("type") == "user" and msg:
                    t, is_prompt = text_of(msg)
                    if is_prompt:
                        stream.append((ts(r["timestamp"]), "prompt", t, first))
                        first = False
    stream.sort(key=lambda x: x[0])
    for a, b in zip(stream, stream[1:]):
        if a[1] == "end" and b[1] == "prompt" and a[0] >= since:
            minutes = (b[0] - a[0]).total_seconds() / 60.0
            if minutes < MIN_IDLE_MIN:
                continue
            said = a[2][-1500:]
            kind = ("CLEAR" if CLEAR.search(said) else "HUSSAIN" if HUSSAIN.search(said) else "PEER" if PEER.search(said)
                    else "NEXT" if NEXT.search(said) else "NONE")
            episodes.append({"session": session, "start": a[0].isoformat(), "minutes": minutes, "kind": kind,
                             "hand": "HAND" if has_hand(session, a[0]) else "NO_HAND",
                             "woken_by": source(b[2], b[3])})


def stat(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "hours": round(sum(xs) / 60.0, 1), "median_min": round(statistics.median(xs), 1),
            "p90_min": round(xs[min(len(xs) - 1, int(0.9 * len(xs)))], 1)}


def table(key):
    out = collections.defaultdict(list)
    for e in episodes:
        out[key(e)].append(e["minutes"])
    return {k: stat(v) for k, v in sorted(out.items())}


def night_hours(e):
    """Hours of the episode between 23:00Z and 10:00Z, the span with no commit on 2026-11-19/20."""
    a0 = ts(e["start"]); b0 = a0 + datetime.timedelta(minutes=e["minutes"]); h = 0.0
    day = a0.replace(hour=0, minute=0, second=0, microsecond=0) - datetime.timedelta(days=1)
    while day <= b0:
        lo, hi = day.replace(hour=23), day + datetime.timedelta(days=1, hours=10)
        h += max(0.0, (min(b0, hi) - max(a0, lo)).total_seconds()) / 3600.0
        day += datetime.timedelta(days=1)
    return h


KINDS = ("CLEAR", "HUSSAIN", "PEER", "NEXT", "NONE")
span_min = (max(ts(e["start"]) for e in episodes) - since).total_seconds() / 60.0
timer = {}
for n in (15, 30, 60, 120, 240):
    # a wake every n minutes ends an idle after at most n: hours it could take back, by kind
    timer[str(n)] = {"wakes_in_window": int(span_min // n),
                     "hours_back": {k: round(sum(max(0.0, e["minutes"] - n) for e in episodes if e["kind"] == k) / 60.0, 1)
                                    for k in KINDS}}

print(json.dumps({
    "window_days": round(span_min / 1440.0, 2),
    "night_hours_by_kind": {k: round(sum(night_hours(e) for e in episodes if e["kind"] == k), 1) for k in KINDS},
    "timer": timer,
    "since": SINCE, "min_idle_min": MIN_IDLE_MIN, "sessions": sorted({e["session"] for e in episodes}),
    "all": stat([e["minutes"] for e in episodes]),
    "by_kind": table(lambda e: e["kind"]),
    "by_hand": table(lambda e: e["hand"]),
    "by_kind_and_hand": table(lambda e: f"{e['kind']} / {e['hand']}"),
    "by_woken": table(lambda e: e["woken_by"]),
    "by_kind_and_woken": table(lambda e: f"{e['kind']} <- {e['woken_by']}"),
    "over_60_min_by_kind": {k: sum(1 for e in episodes if e["kind"] == k and e["minutes"] >= 60)
                            for k in ("CLEAR", "HUSSAIN", "PEER", "NEXT", "NONE")},
}, indent=1))
```

## Step 2 — research at each break (2026-11-20)

**How it was read, stated first.** Our own record was read by this session,
directly: the ledger's two dated notes ruling CL-692, and
`research/R-CLEAR-PER-CLUSTER.md` sections 1, 2, 6, 7, 10 and 11. The outside
literature was read by one research leg through a fetch tool that extracts
passages and caps a quote at about 125 characters. The sixteen outside quotes
this step leans on were then re-fetched by a separate verbatim read:
**fifteen were found word for word; one was not** (the Kubernetes node
controller's five-minute wait, which sat in a part of the page the read did not
reach) and is NOT USED. Every outside quote below is one of the fifteen.

Grades: A peer-reviewed and replicated; B practitioner text by someone selling
something (named); C anecdote or secondary; E not established, ours to measure.
A maintainer's specification of its own tool is marked "spec": it says what
the tool does, and measures nothing.

### Step 2.1 Break: the largest idle waits for a clear. What did CL-692 rule?

Read in the ledger (two dated notes under addendum 1166, 2026-11-13, session
amos-assistant) and in `research/R-CLEAR-PER-CLUSTER.md`.

- **What was ruled.** Option A: one context window may claim one cluster for
  build, refused at the claim. His words when choosing: *"yes. but if its
  refused. how wil the refusal route towards me? and can it be like a switch
  as well so if i need to automate it and let the clusters build without
  context clearing i should be able to"*. Then: *"A10's recommendation is
  accepted"*, read by the assistant as all five decisions.
- **A switch exists by that ruling.** Default ON (refuse). OFF records only,
  with a nightly listing. It is *"flipped only by a token the committed ledger
  records as his ruling and that names the switch and the state"*.
- **A second exit was named and deferred.** Option B, a launcher: *"a fresh
  process per cluster"*, for which he types nothing per cluster.
  R-CLEAR-PER-CLUSTER section 6: *"The launcher is the real answer to 'enforce
  clear', because it removes the typed act that enforcement otherwise
  multiplies."* It was recommended *"once the launcher's own tests exist"*
  (`research/R-HANDSOFF-LAUNCHER.md`, NOT READ by this session and not leaned
  on).
- **What a clear costs him, as that note measured it:** *"one `/clear` (plus
  `/build-method`) per cluster, about 12 to 24 typed acts a day, each at a
  moment a session is already waiting for him"*.
- **No session can clear itself.** Section 1: *"No hook, flag or tool can type
  `/clear`"* (the vendor's hooks and CLI reference were silent; grade B, the
  vendor documenting its own product).

**What this means for the row.** The 442 hours of step 1 are the price of
option A as ruled: a typed act that waits for him, 12 to 24 times a day, and
all night. No wake can pay it. The two things that can are both already his
by ruling: the switch, and the launcher.

### Step 2.2 Break: what may wake the assistant today, and what a wake costs

- **Ruled in CL-692** (same dated note): finished closes and refusals wake
  the assistant; *"SUBMITS go to his phone from the alerts layer ... not
  waking amos-assistant"*; and *"a STANDING RULE that amos-assistant's own
  context is cleared regularly, the largest lever on every wake's cost"*.
- **The assistant's wake, as A10 measured it** (R-CLEAR-PER-CLUSTER 11.2, on
  the assistant's transcript, 7 wake-like turns, which that note calls a small
  sample): *"a median of 23 API calls per wake turn"*, *"a median context of
  295,417 tokens per call"*, and *"total about $2.1 a wake"* at Opus 5.5 list
  prices *"from the Claude API skill's model table, cached 2026-11-03; not
  fetched live"*. The same note: *"Whether these sessions are billed per token
  or against a plan's usage limit is not recorded in the estate."* So USD 2.1
  is derived from a cached price table, on seven turns. It is used below as
  that and no more.
- **Waiting is free; only the wake costs.** Section 11.2: *"The waiter is an
  operating-system process blocked on the record. No model runs while it
  waits."*
- **A session can be woken by its own hook.** `tools/hooks/close_rearm.py`
  quotes the hooks reference (read 2026-11-11): *"an asyncRewake hook that
  exits with code 2 wakes Claude immediately even when the session is idle"*.
  That is the session running the hook. The same file states that whether the
  Stop event accepts it *"is not documented either way"*.

**An engineering session's wake, measured for this note** (derived from data:
the `usage` block of 22,874 API calls in 1,324 turns of wt-A1 to wt-A15 since
2026-11-13T20:09Z; script at the end of this step):

- context carried per call: median 210,407 tokens (p75 280,316; p90 356,900),
  99.5% of it read from cache;
- calls per turn: median 6 (p25 3; p75 20; p90 49);
- a third of turns (443 of 1,324) took at most 3 calls, at a median context of
  282,340: the shape of a wake that finds nothing to do;
- model: claude-opus-5-5 on 20,386 calls, claude-fable-5-2 on 2,488.

Priced with R-CLEAR-PER-CLUSTER's own cached table (Opus 5.5: USD 0.20 a
million tokens read from cache, USD 20 a million out, a one-hour cache write
at twice the USD 4 input price), so with that table's limits:

- **a wake that finds nothing, cache warm:** 3 calls x 282,340 x 0.20/M = USD
  0.17 read, plus about USD 0.03 out: **about USD 0.20, before any new tokens
  written**;
- **a wake after more than an hour idle, cache expired:** the context is
  written again, 282,340 x 8/M = USD 2.26, then read: **about USD 2.4**.

The second is the common case for the idle that matters: 24 of the 73 NEXT
episodes ran over an hour, and they hold most of NEXT's hours.

### Step 2.3 Break: a timer, or events? What systems that wake workers do

| Grade | Source | Verbatim | Scope, and whether it transfers |
|---|---|---|---|
| peer-reviewed (USENIX 1996); replication not fetched | Mogul and Ramakrishnan, "Eliminating receive livelock in an interrupt-driven kernel" (static.usenix.org, proceedings text) | "During low loads, packet arrivals are unpredictable and we use interrupts to avoid latency." "Simply polling at fixed intervals, however, adds unacceptable latency to packet reception and transmission." | One kernel, wakes that cost microseconds. FOR EVENTS at low load. The shape transfers; no number does |
| peer-reviewed (OSDI 2006); replication not fetched | Burrows, "The Chubby lock service" (usenix.org) | "This suggests that an event notification mechanism would be useful to avoid polling." "Even if clients need not poll files periodically, many will; this is a consequence of supporting many developers." | Thousands of clients, cheap calls. Events were added to stop polling, and polling went on anyway |
| spec | Kubernetes community, "Writing Controllers" (github.com/kubernetes/community) | "Level driven, not edge driven." "Watches, etc, are all merely optimizations of this logic." | THE OTHER WAY, for a timer behind the events: act on the state you can read now, not on having seen it change. Their reconcile is cheap; ours is not |
| spec | controller-runtime, cache `SyncPeriod` (pkg.go.dev) | "Defaults to 10 hours if unset." | The one resync interval found. A maintainers' default with no measurement on the page, for cheap objects. It shows a resync kept far slower than the events |
| spec | Slurm scheduling configuration guide (slurm.schedmd.com) | "At less frequent intervals, defined by sched_interval, the main scheduling loop will run, considering all jobs" "The default value is 60 seconds." | A shipped hybrid: a quick pass on events, a full pass on a timer. The 60 seconds prices CPU, not dollars |
| spec | Apache Airflow, deferrable operators (airflow.apache.org) | "When it has nothing to do but wait, an operator can suspend itself and free up the worker for other processes by deferring." | The closest case to ours: a waiting task holds something costly, so it DECLARES that it waits and is resumed by a trigger |
| spec | Apache ZooKeeper Programmer's Guide (zookeeper.apache.org) | "Watches will not be received while disconnected from a server." "you cannot reliably see every change that happens to a node in ZooKeeper." | AGAINST EVENTS ALONE: a notification system whose own guide says events are missed |
| spec (standard) | POSIX.1-2017, `pthread_cond_wait` (pubs.opengroup.org) | "Spurious wakeups from the pthread_cond_timedwait() or pthread_cond_wait() functions may occur." | The standard accepts wasted wakes because re-checking is nearly free. For us the re-check IS the cost. What transfers: the woken party checks its own condition |
| spec | Linux `epoll_ctl(2)` (man7.org) | "EPOLLEXCLUSIVE is thus useful for avoiding thundering herd problems in certain scenarios." | Waking one waiter and not all is worth a kernel flag |

Read by the leg and NOT USED here: the Theory of Constraints' drum-buffer-rope
(only an encyclopedia page was reachable, grade C); Thürer et al. 2017
(abstract only); the Kubernetes node controller's intervals (not verified).

**What it supports.** Systems that wake workers on events keep a slow timer
behind them, because events are missed. Systems that polled moved to events
where an idle check was costly. A waiting worker that says it is waiting, and
is skipped until its trigger, is standard practice. **What it does not.** No
source gives an interval that transfers: the defaults found run from seconds to
ten hours and none is derived from a price per wake. No source prices waking a
worker that cannot act; every one treats the re-check as nearly free. And no
source says when a worker's own statement of its state may be trusted. That
last is grade E and is ours to measure.

### Step 2.4 Our own arithmetic at the breaks (derived, with what it rests on)

- **A timer on the assistant.** At USD 2.1 a wake (A10's figure, limits as
  above), an hourly timer is 24 wakes and about USD 50 a day, on top of the
  about USD 42 a day that note measured for finished closes. Step 1's table
  says an hourly timer takes back at most 145 NEXT hours in 6.69 days, about
  22 a day, if every wake finds every such session and each then works. That
  is about USD 2.3 a session-hour at best, before the price of waking the
  session itself. A four-hour timer: about USD 13 a day for at most 16 hours a
  day.
- **A session waking itself.** About USD 0.20 while its cache is warm, about
  USD 2.4 once it has been idle over an hour. A session that wakes itself every
  50 minutes to stay warm pays about USD 5.8 a day to do nothing; fifteen of
  them, about USD 86 a day. A session that wakes once, after hours, pays about
  USD 2.4 once.
- **Waking a session that waits on Hussain** costs the same and returns
  nothing. On step 1's shares, a waker that cannot tell the kinds apart spends
  52% of its wakes there.

### Step 2.5 What step 2 hands to step 3

1. The clear wait is not a wake's to solve and is already his to end, by the
   switch or the launcher. The row should say so and not pretend otherwise.
2. A wake needs each session's state DECLARED where a waker can read it:
   runnable, waiting on him, waiting on a named event, waiting to be cleared.
3. Events first, a slow timer behind them. No interval is on offer from any
   source; ours must be chosen a priori or measured, and said to be.
4. The price of a wake depends on whether the cache is warm. Any design that
   wakes sessions rarely pays the cold price each time.

### Step 2.6 The wake-cost script, verbatim

`py -3.14 measure_cl926_wakecost.py <claude projects dir>`

```python
"""CL-926 step 2: what one wake of an ENGINEERING session costs in tokens. Read-only; prints JSON.

    py -3.14 measure_cl926_wakecost.py <claude projects dir> [since ISO]

Reads each assistant API call's own `usage` block in the transcripts of wt-A1 .. wt-A15: the context
it carried (input + cache read + cache write tokens) and its output, the model it ran on, and how many
calls each turn took (a turn runs from a prompt to the assistant message whose stop_reason is end_turn).
A WAKE THAT FINDS NOTHING TO DO is taken as a turn of at most 3 calls; that bound is chosen a priori.
"""
import collections, datetime, glob, json, os, re, statistics, sys

PROJECTS = sys.argv[1]
SINCE = sys.argv[2] if len(sys.argv) > 2 else "2026-11-13T20:09:00Z"


def ts(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


since = ts(SINCE)
ctx, out_tok, models, per_turn = [], [], collections.Counter(), []
short_ctx, short_calls = [], []
cache_read_share = []
for d in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-wt-A*"))):
    if not re.fullmatch(r"A\d{1,2}", os.path.basename(d).rsplit("-", 1)[-1]):
        continue
    for f in glob.glob(os.path.join(d, "*.jsonl")):
        calls, seen = [], set()
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                msg = r.get("message") if isinstance(r.get("message"), dict) else None
                if r.get("type") != "assistant" or not msg or r.get("isSidechain") or not r.get("timestamp"):
                    continue
                if ts(r["timestamp"]) < since:
                    continue
                u = msg.get("usage") or {}
                mid = msg.get("id")
                if mid and mid not in seen and u:
                    seen.add(mid)
                    c = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) \
                        + (u.get("cache_creation_input_tokens") or 0)
                    if c:
                        ctx.append(c); out_tok.append(u.get("output_tokens") or 0)
                        cache_read_share.append((u.get("cache_read_input_tokens") or 0) / c)
                        models[msg.get("model")] += 1
                        calls.append(c)
                if msg.get("stop_reason") == "end_turn":
                    if calls:
                        per_turn.append(len(calls))
                        if len(calls) <= 3:
                            short_calls.append(len(calls)); short_ctx.extend(calls)
                    calls = []


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else None


print(json.dumps({
    "since": SINCE, "api_calls": len(ctx), "turns": len(per_turn), "models": models.most_common(4),
    "context_tokens_per_call": {"median": int(statistics.median(ctx)), "p25": q(ctx, .25), "p75": q(ctx, .75), "p90": q(ctx, .9)},
    "output_tokens_per_call": {"median": int(statistics.median(out_tok)), "p90": q(out_tok, .9)},
    "cache_read_share_of_context_median": round(statistics.median(cache_read_share), 3),
    "calls_per_turn": {"median": statistics.median(per_turn), "p25": q(per_turn, .25), "p75": q(per_turn, .75), "p90": q(per_turn, .9)},
    "short_turns_at_most_3_calls": {"n": len(short_calls), "share_of_turns": round(len(short_calls) / len(per_turn), 3),
                                    "median_context": int(statistics.median(short_ctx)) if short_ctx else None},
}, indent=1))
```

## Step 3a — the refined set (2026-11-20; no recommendation yet)

Steps 1 and 2 split the ask in two layers.

**Layer 1 — the clear wait (31% of idle). Not a wake.** No session can clear
itself and no wake can do it for it (step 2.1). The exits are already his, by
CL-692, and are named here so the measurement reaches him, not to be designed:

- **(L0)** as ruled: he clears, 12 to 24 times a day.
- **(L1)** CL-692's switch flipped to record-only, by his ruling naming it.
- **(L2)** the launcher: a fresh session per cluster.
  `research/R-HANDSOFF-LAUNCHER.md` (read today: sections 4, 7, 8 and 9)
  recommended to *"Measure the residual notice delay for a week"* and then
  *"If overnight or long-absence idle is material, build variant A first"*.
  Step 1 is that measurement.

**Layer 2 — the wake proper, for the idle a wake can reach** (NEXT, 13%; the
tail of PEER, 11%; and whatever NONE hides). The handed options, refined by
steps 1 and 2:

- **(W1) DECLARE. New, and a precondition of every option below.** At the end
  of a turn a session writes its state to a record a waker can read: RUNNABLE
  (a next step of its own), WAITING on Hussain (the id), WAITING on an event
  (which), WAITING to be cleared, or DONE. Step 1 found the board cannot tell
  these apart; step 2.3 found the declared waiting state is standard practice.
- **(W2) NO STOP WHILE RUNNABLE.** Refines (b). A session that declares
  RUNNABLE is sent straight back to work by its own Stop hook, while its cache
  is warm, at most K times in a row. After K it is named to the assistant.
- **(W3) EVENTS TO THE DECLARED WAITER.** Refines (c). When a claim is
  released, a door-line turn comes, a ruling is recorded or a close finishes,
  the sessions whose declared wait names that event are told, and nobody else.
- **(W4) A SLOW TIMER BEHIND.** Refines (a). Every N hours the assistant is
  woken, reads the declared states, and messages only sessions that are
  RUNNABLE and idle, or whose awaited event has happened and was missed. It
  never messages a session waiting on Hussain or on a clear.
- **(d)** nothing.

(W1) to (W4), and (L1) and (L2) as they bear on this row, are new since step
1. Each is broken on the stores in the next commit, before any recommendation.

## Step 1 again — the options step 3a added, each broken on our records (2026-11-20)

**One more measurement, made for this step.** For every idle episode of step
1, the number of API calls in the turn that the wake started; a turn of at
least 5 calls is taken as work done. Five is chosen a priori. Derived from
data: the same transcripts, read again on 2026-11-20 (595 episodes by then; the
window grows as sessions run).

| kind | episodes | median calls after the wake | share of wakes followed by work |
|---|---|---|---|
| CLEAR | 118 | 7 | 57% |
| HUSSAIN | 56 | 12.5 | 70% |
| NEXT | 74 | 10 | 69% |
| NONE | 163 | 7 | 61% |
| PEER | 184 | 6 | 54% |

**What it shows, and it is a limit: the record cannot price a blind wake.**
Work follows 54% to 70% of wakes whatever the session said it was waiting for.
That is because today's wakes are not blind. They are messages that carry
something: a ruling, a hand, a release. A timer's wake would carry nothing.
What a session does when woken with nothing new is not on any record we hold.

### Step 1b.1 (W1) DECLARE

- *Break: nothing shows a session would declare truly.* The only evidence is
  step 1.3's sample of the prose: the first patterns called 5 episodes NEXT and
  4 were waits for a clear. A session's own last words and its real state
  disagreed in the pattern's reading four times in five. A declared field is
  not prose, and a session asked to choose one of five words may do better.
  That is grade E: unmeasured, and step 4 must carry a misdeclaration rate.
- *Break: a declaration goes stale.* A session that declared WAITING on Hussain
  and is then ruled for stays WAITING until something tells it. Step 2.3's
  sources read a state as known only while it is fresh.
- *Break: one more thing every session must do at every turn's end,* enforced
  by nothing unless the Stop hook refuses a turn that ends undeclared.

### Step 1b.2 (W2) NO STOP WHILE RUNNABLE

- *The most it can take back:* NEXT's 184 hours in 6.69 days, about 27
  session-hours a day, at about USD 0.20 a re-prompt (step 2.2, warm cache),
  if the declarations are true.
- *Break: a wrong RUNNABLE loops.* A session that declares RUNNABLE while it in
  fact waits on a clear or a ruling is sent back K times and stops K times.
  On step 1.3's sample that is most of what the prose called NEXT. The cap K
  bounds the cost at K re-prompts an episode.
- *Break: the mechanism is half documented.* `research/R-F151-hook-upkeep.md`
  names *"a synchronous Stop hook that blocks the turn"* by exit code 2 as a
  thing Claude Code does, and dropped it for another purpose. Whether an
  `asyncRewake` hook runs on Stop is recorded as undocumented in the ledger
  (addendum 1135's LEFTOVERS) and has no confirmation on record. The vendor's
  page was not re-read today.
- *Break: under CL-692 a RUNNABLE session whose next step is a NEW cluster
  cannot start it.* Its claim is refused until it is cleared. So "next step
  known" must mean a step inside the same cluster.

### Step 1b.3 (W3) EVENTS TO THE DECLARED WAITER

- *The most it can take back:* 119 hours, the part of PEER idle beyond 15
  minutes of each episode. PEER's median is already 11 minutes.
- *One emitter already has its list.* The claims board records who waits on
  whom: today it read *"WAITING A14 F245-AUTHORITY-LADDER-NEVER-STEPS on
  A1/F242-REGISTER-ORDER-STARTABLE-BLOCKER"*. A release knows its waiters.
- *Break, measured today on this session's own claims:* a waiting claim does
  not convert when its holder releases. After A1 released, the board still
  read WAITING on A1, and it took a new claim to convert it. So an event
  wake for a claim must make the waiter claim again, not only tell it.
- *Break: events are missed* (step 2.3, ZooKeeper's own guide). An
  events-only design has no way back from a lost message.
- *Break: a ruling recorded and a close finished already reach the assistant,*
  which relays them. The event exists; what is slow is the relay when the
  assistant is asleep, which is (W4)'s ground, not (W3)'s.

### Step 1b.4 (W4) A SLOW TIMER BEHIND

- *The most it can take back, by N* (step 1.4's table): at 4 hours, 109 NEXT
  hours and 74 PEER hours in 6.69 days, on 40 wakes; at 1 hour, 145 and 98, on
  160 wakes.
- *Its price* (step 2.4): 6 wakes a day at 4 hours, about USD 13 a day at
  A10's figure; 24 a day at 1 hour, about USD 50. Each session it then messages
  after hours of idle pays its own cold wake, about USD 2.4.
- *Break: it is only as good as (W1).* Without declared states it is option
  (a) as handed, wrong five times in six (break a1).
- *Break: it changes what CL-692 ruled may wake the assistant.* That ruling
  names finished closes and refusals. A timer is a third cause, and it is his
  to add.
- *Break: at night it finds mostly sessions it must not wake.* 387 of the
  night's 699 idle hours are CLEAR or HUSSAIN (step 1.2).

### Step 1b.5 (L1) and (L2), as they bear on this row

- *(L1) the switch to record-only* ends the clear wait by ruling, at once and
  for free in typed acts. *Break:* contexts then grow across clusters, and
  every call's price grows with the context (step 2.2: 99.5% of a call's
  context is re-read each call). R-CLEAR-PER-CLUSTER measured why the rule
  was wanted; this note does not re-open it.
- *(L2) the launcher* was deferred pending exactly the measurement step 1
  made. *Break:* it is unbuilt, its own note says *"No launch was performed"*
  and that its saving was *"a priori, grade E"*, and it needs six decisions of
  his (its section 8). It is a programme, not a wake.
- *What they are worth:* 442 hours in 6.69 days, 243 of them at night. That
  is 2.4 times everything (W2) could take back.

## Step 3b — the recommendation, stated before any pre-registration (2026-11-20)

**Two answers, because step 1 found two problems.**

### Step 3b.1 For the row as written (layer 2): (W1) + (W2) + (W4), with (W3) for claims only

1. **(W1) Every session declares its state when a turn ends,** one of
   RUNNABLE, WAITING on Hussain (with the id), WAITING on an event (named),
   WAITING to be cleared, DONE. The Stop hook refuses a turn that ends
   undeclared.
2. **(W2) A session that declares RUNNABLE is sent back to work at once by its
   own Stop hook, at most twice in a row.** K = 2 is chosen a priori: one
   re-prompt forgives one stop made by mistake, and a second stop after it is
   a loop, which is named to the assistant and not paid for a third time.
3. **(W4) A slow timer wakes the assistant every 4 hours** to read the declared
   states. It messages only a session that is RUNNABLE and idle, or whose
   named event has happened. It never messages a session waiting on Hussain
   or on a clear. N = 4 hours is chosen a priori, from step 1.4's table: it
   keeps about three quarters of what an hourly timer could take back (109 of
   145 NEXT hours) on a quarter of the wakes.
4. **(W3) only where the emitter needs no model:** a claim's release tells the
   sessions the claims board records as waiting on it. The other three events
   already reach the assistant.

**The reasons, each from a step above.**

- No option works without (W1): the board is right about the kind of idle for
  17% of the hours it flags (step 1.2, break a1).
- (W2) is the cheapest wake there is, about USD 0.20 against about USD 2.4,
  because it acts while the cache is warm (step 2.2). It is aimed at exactly
  the idle the row names.
- (W4) is there because events are missed and declarations go stale (steps 2.3
  and 1b.1). The literature keeps a slow timer behind its events and offers no
  interval, so ours is a stated choice and step 4 must be able to fail it.
- (W3) beyond claims would build emitters for events that already have a
  relay; its whole ceiling is 119 hours in 6.69 days (step 1b.3).

**What it costs, with the basis of each figure.**

- (W4): 6 assistant wakes a day, about USD 13 a day at USD 2.1 a wake (A10's
  figure: seven turns, a cached list-price table, per-token billing assumed;
  step 2.2).
- (W2): about USD 0.20 a re-prompt (measured here on 22,874 calls, the same
  price table). At 74 NEXT episodes in 6.69 days and at most 2 re-prompts
  each, at most about USD 4.4 a day.
- A message from (W4) to a session idle for hours costs that session's cold
  wake, about USD 2.4.

**What it changes in CL-692's ruling, exactly.** One thing. That ruling names
two causes that may wake the assistant: finished closes and refusals. This
adds a third, a timer, 6 times a day. Nothing else moves: the clear rule, its
switch, submits going to his phone, and the standing rule that the assistant's
context is cleared regularly all stand, and that last one lowers this timer's
price as it lowers every wake's.

**What is his to rule.** Who is woken (the assistant by timer; a session only
by its own hook or by a message); the interval (4 hours recommended); and the
cost cap (recommended: a daily ceiling on timer wakes and re-prompts, in
dollars, that he names; this note proposes none of its own).

**Why not the others.** (a) as handed is wrong five times in six without (W1).
(b) on a timer pays about USD 86 a day to keep fifteen caches warm (step 2.4).
(c) alone has no way back from a missed event. (d) fails the coordinator
block's own guard.

### Step 3b.2 For the larger problem (layer 1): put the measurement to him, and build nothing

**Recommended: show Hussain that the launcher's own trigger is met, as a
separate decision.** `research/R-HANDSOFF-LAUNCHER.md` section 7 said: measure
for a week; *"If overnight or long-absence idle is material, build variant A
first"*. Measured: 442 session-hours in 6.69 days waiting to be cleared, 243 of
them between 23:00Z and 10:00Z. That is 31% of all idle and 2.4 times what
(W2) could take back.

This note does NOT recommend between (L0), (L1) and (L2). (L1) is one sentence
of ruling and re-opens why CL-692 was wanted. (L2) is a programme with six
decisions of his own. Either is his, and neither is this row's build. What this
note owes is that the number reaches him and is not buried under a wake that
cannot touch it.

### Step 3b.3 What step 4 will test, so the recommendation can fail

Pre-registered in the next commit, before any code:

- that with true declarations the recommended set wakes no session that waits
  on Hussain or on a clear;
- that it takes back more of the reachable idle than a timer alone, for fewer
  dollars, on every seed;
- how wrong declarations may be before it stops being worth it: the
  misdeclaration rate at which its spend per hour taken back passes a timer's;
- that on the live episodes of step 1, read with their own kinds as the
  declaration, the policy's hours and dollars reproduce exactly, twice.

If the recommended set wakes a blocked session under true declarations, or
loses to a timer alone, the recommendation falls back to (W1) + (W4).

## Step 4 pre-registration (2026-11-20; committed before any gate code is written or run)

**What is simulated.** Four policies over the same drawn weeks of idle
episodes. Nothing is built in the estate; a policy is arithmetic in the gate
script over episodes.

- **D** nothing.
- **A** the timer as handed: the assistant is woken every 4 hours and messages
  every idle session (the board cannot tell the kinds apart, step 1.2).
- **F** the fallback, (W1) + (W4): the same timer reads the declared states and
  messages only sessions declared RUNNABLE, or declared WAITING on an event
  that has happened.
- **R** the recommended set, (W1) + (W2) + (W4): as F, and a session that
  declares RUNNABLE is re-prompted at once by its own hook, at most K = 2 times
  an episode. (W3) for claims is not simulated: it is a tool act with no model
  cost and is left out of both hours and dollars.

**The gate.** `scripts/mc_cl926_idle_wake.py`, with an `R24` literal, committed
ALONE after this section and before any scored run. Results are committed
separately and cite this pre-registration's commit.

**Seeds.** Fixed: 926 and 20261120. Fresh: one drawn at run time, never run
before, printed with the results.

**Worlds.** 1,000 a seed at each misdeclaration rate m in 0, 0.1, 0.2, 0.3,
0.5. A world is one week of 15 sessions with 40 idle episodes each (derived
from data: 590 episodes for 15 sessions in 6.69 days, step 1.2).

- *True kind* of an episode: CLEAR, HUSSAIN, NONE, NEXT or PEER, with shares
  drawn around step 1.2's shares of EPISODES (118, 56, 162, 73, 181 of 590),
  each multiplied by a lognormal factor of sigma 0.25 and renormalised. Sigma
  is chosen a priori: the shares are one week's and will move.
- *Duration* lognormal by kind, fitted to step 1.2's median and p90 for that
  kind (derived from data), floored at 5 minutes.
- *A PEER episode's event* happens at a fraction of its duration drawn uniform
  from 0.2 to 1.0. Chosen a priori: nothing on record times the event inside
  the wait.
- *Declared kind:* the true kind with probability 1 - m, otherwise one of the
  other four, uniformly.

**What a wake does.** A session truly NEXT that is woken works: the rest of
its episode is taken back. A session truly PEER that is woken after its event
works likewise. Any other woken session stops again and nothing is taken back.
Step 1b's limit stands: what a real session does on a blind wake is unmeasured,
and this is the favourable assumption for EVERY policy alike.

**Prices** (each with its basis in step 2.2): a session's wake USD 0.20 if it
has been idle under 60 minutes, USD 2.40 otherwise; an assistant wake USD
2.10. The 60 minutes is the cache's lifetime as R-CLEAR-PER-CLUSTER states it.

**Leg L (the live record).** Policy R is applied to the live episodes that
ENDED by 2026-11-20T12:00:00Z, with each episode's step-1 kind taken as both
its true and its declared kind, PEER left out (its event is not timed). Run
twice.

**Invariants, each with what a failure changes.**

| | Invariant | Bar, stated now | If it fails |
|---|---|---|---|
| I1 | At m = 0, R wakes no session that is truly CLEAR or HUSSAIN | exactly 0 such wakes in every world | R does not keep off blocked sessions even with true declarations: fall back to F, and if F fails too, to (d) with the layer-1 measurement only |
| I2 | At m = 0, R takes back more hours than A and spends fewer dollars, summed over the worlds | both, on every seed | the declared-state design is not better than the timer as handed: the recommendation is withdrawn and (a) is put with its measured error |
| I3 | At m = 0, R takes back more hours than F, summed over the worlds | more, on every seed | (W2) adds nothing over the timer: drop (W2), recommend F |
| I4 | Under every m, R re-prompts a session at most K = 2 times in one episode | at most 2, in every world | the loop is not bounded: (W2) is dropped |
| I5 | Leg L gives the same hours and dollars twice | identical | the replay is not reproducible: its figures are struck from the ask |
| I6 | Reported, NOT a bar: for each m, hours back, dollars, dollars per hour back and blocked-session wakes for A, F and R; and the smallest m on the grid at which R's dollars per hour back exceeds A's | none | none: it is the answer to "how wrong may declarations be" |

**Plants (each must make the gate FAIL).**

- `--plant-no-declare`: R and F treat every idle session as RUNNABLE. I1 must
  fail.
- `--plant-no-cap`: K is unlimited (a session misdeclaring RUNNABLE is
  re-prompted until its episode ends, every 10 minutes). I4 must fail.
- `--plant-w2-waits`: (W2) acts only when the timer fires. I3 must fail.

**What is not tested, stated before the run.** Whether sessions would declare
truly: m is a grid, not a measurement. What a session does on a blind wake.
Whether a Stop hook can re-prompt in this version of Claude Code (step 1b.2).
The billing basis of every dollar figure (step 2.2). Layer 1, which is not
simulated at all.

**Break-test of this pre-registration (drill step 14).**

- *Reused holdout:* the live week shaped the options. It enters the worlds
  only as stated parameters (shares, medians, p90s) and enters leg L as a
  reproducibility check, not as a bar on any outcome.
- *Hindsight labels:* a world's true kinds are drawn before its declarations
  and are read by no policy.
- *Small N per cell:* 1,000 worlds of 600 episodes at each m.
- *Uncounted trials:* one design. N = 4 hours and K = 2 were stated in step 3b
  before this section. A bar changed after a run is a new trial.
- *Cost differences:* the three prices are the same for every policy.
- *A settled ruling it re-opens:* none. CL-692 is read, not changed; the one
  change the recommendation asks for is named in step 3b.1.
- *An existing module it duplicates:* none; the gate imports nothing of the
  estate's but the row reader for leg L.

## Step 4 results (2026-11-20; these results answer the pre-registration committed at 6c0d94b7)

Order: pre-registration 6c0d94b7, gate alone 1b9b495e, these results. Gate
`scripts/mc_cl926_idle_wake.py`, blob `ccae75b4dbc048d5e22b7d44ef182eab955ce442`,
unchanged since its commit; compiled and not run before it. Run by A14 on
2026-11-20, `--projects` the Claude projects folder, read-only. Fixed seeds 926
and 20261120; fresh seed 25290644, drawn at run time from the operating system
and never run before. No bar was changed.

| | Invariant | Bar | seed 926 | seed 20261120 | fresh 25290644 | Holds |
|---|---|---|---|---|---|---|
| I1 | at m = 0, R's wakes of a session truly CLEAR or HUSSAIN | 0 | 0 | 0 | 0 | yes |
| I2 | at m = 0, R against A: hours back a world-week; dollars | more; fewer | 184.8 v 130.4; 108 v 1,294 | 204.6 v 150.5; 108 v 1,357 | 204.7 v 150.0; 108 v 1,282 | yes |
| I3 | at m = 0, R against F: hours back a world-week | more | 184.8 v 130.4 | 204.6 v 150.5 | 204.7 v 150.0 | yes |
| I4 | R's re-prompts in one episode, any m | at most 2 | 2 | 2 | 2 | yes |
| I5 | leg L twice | identical | identical | identical | identical | yes |

**Verdict: PASS on all three seeds.**

**The plants, each on both fixed seeds, each FAILS.**

- `--plant-no-declare`: I1 fails, 357,258 and 356,450 wakes of blocked
  sessions over the 1,000 worlds.
- `--plant-no-cap`: I4 fails, 23,482 and 600,501 re-prompts in one episode.
- `--plant-w2-waits`: I3 fails (R equals F to the decimal). I2 fails with it,
  which was not named in advance: R's hours then equal A's.

**I6, reported, not a bar** (per world-week of 15 sessions; seed 926, the
other two seeds within 12%):

| m, the share of wrong declarations | A: hours back, USD, USD an hour, blocked wakes | F | R |
|---|---|---|---|
| 0 | 130, 1,294, 9.93, 480 | 130, 121, 0.93, 0 | 185, 108, 0.59, 0 |
| 0.1 | 143, 1,360, 9.49, 506 | 130, 145, 1.11, 11 | 180, 112, 0.62, 9 |
| 0.2 | 144, 1,337, 9.30, 497 | 114, 174, 1.53, 24 | 158, 115, 0.73, 18 |
| 0.3 | 140, 1,305, 9.30, 481 | 100, 198, 1.98, 35 | 138, 118, 0.85, 26 |
| 0.5 | 142, 1,317, 9.29, 489 | 72, 240, 3.33, 55 | 100, 124, 1.25, 44 |

R's dollars per hour taken back never pass A's on this grid: at half the
declarations wrong it is USD 1.25 against USD 9.29.

**Leg L**, policy R on the live episodes that ended by 2026-11-20T12:00Z:
72 NEXT episodes, 183.74 hours taken back, USD 98.32 (72 warm re-prompts and 6
assistant wakes a day over the window), the same on both runs.

### Step 4.1 What the results say

1. **The timer as handed spends most of its money on sessions that cannot
   act.** About 480 to 505 wakes of a blocked session a week, about USD 1,300
   a week, for 130 to 150 hours back. This is break a1 at scale.
2. **Declared states are what makes any wake affordable.** F spends a tenth of
   A for the same hours when declarations are true.
3. **The no-stop rule is the part that earns its place.** R takes back about
   40% more than F for fewer dollars at m = 0, and its lead holds across the
   grid. Reason 2 of step 3b.1 stands.
4. **Wrong declarations cost hours, not much money.** From m = 0 to 0.5, R's
   hours back fall by about half and its spend rises by about USD 16 a week.
   The cap of two is why.

### Step 4.2 What the results do NOT show, and one flaw found in the gate after the run

- **Every dollar rests on a cached price table and per-token billing** (step
  2.2), and every hour rests on the assumption that a woken runnable session
  works. Both favour every policy alike; neither is measured.
- **Flaw, found reading the plant's output and NOT fixed:** episode lengths are
  drawn from a lognormal with no upper limit, so a few drawn episodes run far
  longer than the week they sit in (one took 600,501 re-prompts at ten minutes
  each under the no-cap plant). The invariants do not depend on it: I1, I4 and
  I5 are counts and identities, and I2 and I3 compare policies on the same
  draws. The hours and dollars of I6 are inflated for all three policies by
  the same tail. They are a comparison between policies, not a forecast of a
  week. Truncating the draw and re-running would be a new trial; it is not
  done here, and leg L is the figure to quote for a real week.
- **m is a grid, not a measurement.** Nothing here says how truly sessions
  would declare.
- **Layer 1 is not simulated.** The 442 hours of waiting for a clear stand as
  step 1 measured them.

### Step 4.3 Sources by letter grade, and where the three legs agree

| Grade | Source | What it carries here |
|---|---|---|
| A | Mogul and Ramakrishnan 1996, "Eliminating receive livelock in an interrupt-driven kernel"; its design shipped as Linux NAPI (step 2.3) | events when work is rare, a poll once work exists |
| B | Claude Code hooks reference, the vendor documenting its own product, as quoted in `tools/hooks/close_rearm.py` (step 2.2) | a session can be woken by its own hook |
| B | `research/R-CLEAR-PER-CLUSTER.md` section 11, A10's measurement on a cached vendor price table (step 2.2) | USD 2.1 an assistant wake |
| spec | Kubernetes, Slurm, Airflow, ZooKeeper, POSIX, epoll (step 2.3) | a slow timer behind events; a declared waiting state |
| E | how truly a session declares its state; what it does on a blind wake | ours to measure, after a build |

**Agreement:** the code, the record and the research agree that a wake needs
to know which sessions can act: the board cannot say (step 1.2, 17%), CL-692's
own design routed submits to his phone and not to a model for the same reason
(step 2.2), and the systems read keep a declared waiting state (step 2.3). The
simulation agrees on direction and size: declared states cut the timer's spend
tenfold, and the no-stop rule adds about 40% more hours. **They disagree with
the row as it was handed in one place:** the row asks for a wake, and the
record says the largest idle (31%) is a wait no wake can end. That
disagreement is step 1's first finding and is why the ask below has two parts.

### Step 4.4 The ask as it now stands (for the assistant to present; nothing is built)

**R-CL926-1. A wake for idle sessions.** Plain terms: sessions sit idle 59% of
the time; a wake can reach about a quarter of that.

- **(R), recommended:** every session declares its state when a turn ends; a
  session declaring itself runnable is sent straight back by its own Stop
  hook, at most twice; a timer wakes the assistant every 4 hours to read the
  states and message only the runnable or the event-missed; a claim's release
  tells its recorded waiters. For him to rule: who is woken (as written), the
  interval (4 hours), and a daily dollar ceiling he names. It adds one thing to
  CL-692's ruling: a third cause that may wake the assistant, 6 times a day,
  about USD 13 a day at A10's figure.
- **(F):** the same without the Stop-hook rule. About 30% fewer hours back.
- **(A):** the timer as handed. Not recommended: about ten times the spend,
  most of it on sessions that cannot act.
- **(d):** nothing.

Break-test: each option broken alone on the record, twice (steps 1 and 1
again); gate PASS on three seeds, three plants RED; one flaw in the gate's
draw stated above.

**R-CL926-2. The larger idle, as a separate decision.** 442 session-hours in
6.69 days were sessions waiting to be cleared, 243 of them between 23:00Z and
10:00Z. `research/R-HANDSOFF-LAUNCHER.md` section 7 said to build its variant A
*"If overnight or long-absence idle is material"*. This note recommends only
that the measurement be put to him as meeting that condition. It recommends
nothing between leaving CL-692 as ruled, flipping its switch, and the
launcher.
