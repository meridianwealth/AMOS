# R-CL926 — a wake for idle sessions (F250-IDLE-SESSION-WAKE)

Row CL-926 (K00:design, needs a ruling). Session A14, worktree wt-A14, from
2026-11-20. Handed by amos-assistant on Hussain's word of 2026-11-20 (ledger
note 41ab5f85, *"yes for the heartbeat decision"*): design, by the four steps,
a wake for a session that ended a turn with its next step known and nobody
prompting it. **Nothing is built before he rules.** One ask goes to the
assistant at the end.

**Four-step: step 1 of 4**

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
