"""CL-926 part (3), step 1: how long a build runs, how it stalls, and what the records show mid-build.
Read-only; prints JSON.

    py -3.14 research/measure_cl926_3_midbuild.py <claude projects dir> <live root> [since ISO]

A BUILD is one (session, cluster) of the engineering sessions A1..A15: it starts at the first prompt in that
session's transcripts that names the cluster in full (the hand arriving, from the assistant or the session-start
hook's own text as a prompt) and ends at that session's first close-queue `submitted` row for the cluster after it.
A build with no submit yet is OPEN and is read up to the newest transcript event.

Each build carries:
  claim_min, first_commit_min, last_commit_min, submit_min   minutes from the hand; a commit is a master commit
            whose Commit-Session trailer names the session and whose subject names the cluster's F-number
  idle_min  the sum of the session's idle episodes inside the build (an end of turn to the next prompt, at least
            MIN_IDLE_MIN), with each episode's kind read by the SAME patterns as research/R-CL926-idle-session-wake.md
            step 1 (verbatim below) and what woke it
  red_backs the close's `finished` rows with outcome NOT_CLOSED for the cluster, and the hours from submit to each

RECORDS-FIRST DETECTION (part c). At every CHECK_STEP_MIN inside a build, the TRUTH is whether the session was idle
at that instant (inside an idle episode, from its transcript). A records-first reader sees only the record signals:
the session's commits, its fix-loop progress rows (agent_events.jsonl, `on` + `at`) and its close-queue rows. It
flags a stall when the newest such signal is at least T minutes old. Reported for each T: of the instants the session
was truly idle, the share flagged (recall); of the instants flagged, the share truly idle (precision).
"""
import collections, datetime, glob, json, os, re, statistics, subprocess, sys

PROJECTS, LIVE = sys.argv[1], sys.argv[2]
SINCE = sys.argv[3] if len(sys.argv) > 3 else "2026-11-13T20:09:00Z"   # the coordinator block's day 0, as A14
MIN_IDLE_MIN = 5.0          # as A14's step 1: chosen a priori
CHECK_STEP_MIN = 5          # chosen a priori: finer than every threshold read
THRESHOLDS = (15, 30, 45, 60, 90, 120)

# A14's patterns, verbatim (R-CL926-idle-session-wake.md step 1.6)
HUSSAIN = re.compile(r"\b(wait\w*|until|once|when|after|needs?)\b[^.\n]{0,90}\b(Hussain|he (?:has )?(?:rule[sd]?|typed|approve[sd]?)"
                     r"|his (?:ruling|word|typed|approval|batch|confirm))", re.I)
PEER = re.compile(r"\b(wait\w*|until|once|when|after)\b[^.\n]{0,90}\b(the assistant|amos-assistant|A\d{1,2}\b|my turn|the queue"
                  r"|close (?:result|finishes|is)|relay\w*|report(?:s|ed)?\b)", re.I)
CLEAR = re.compile(r"clear-ready|\b(after|until|once|ready (?:for|to be)|have Hussain|asked|safe to)\b[^.\n]{0,70}"
                   r"/?\bclear(?:ed|s)?\b", re.I)
NEXT = re.compile(r"\b(NEXT\b|next step|then I\b|I (?:will|land|commit|start|continue|write|run)\b|still owed|remaining)", re.I)
#: A prompt that HANDS a cluster, not one that only names it (a resume list, a peer's report): the assistant's
#: hand wording, the dispatcher's line, or the build-method skill's own header. Chosen a priori from the words
#: these three use; a mention without them is not a hand.
HAND = re.compile(r"\bHANDED\b|\byou are handed\b|YOUR NEXT CLUSTER|\bhand(?:ed)? you\b|\byour hand\b", re.I)
CLUSTER = re.compile(r"\bF\d{1,3}-[A-Z0-9]+(?:-[A-Z0-9]+)+\b")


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


def woken(text, first):
    m = re.search(r'<cross-session-message[^>]*from-name="([^"]+)"', text)
    if m:
        return "amos-assistant" if m.group(1) == "amos-assistant" else "peer"
    if "<task-notification>" in text or "<agent-message" in text:
        return "own task"
    return "restart" if first else "typed (Hussain)"


def jsonl(p):
    out = []
    if os.path.exists(p):
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


since = ts(SINCE)
# ---- transcripts: per session, a time-ordered stream
streams = {}
for d in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-wt-A*"))):
    s = os.path.basename(d).rsplit("-", 1)[-1]
    if not re.fullmatch(r"A\d{1,2}", s):
        continue
    ev = []          # (t, 'end'|'prompt'|'act', text, first_of_transcript)
    for f in glob.glob(os.path.join(d, "*.jsonl")):
        first, last = True, ""
        for r in jsonl(f):
            if r.get("isSidechain") or not r.get("timestamp"):
                continue
            t = ts(r["timestamp"])
            msg = r.get("message") if isinstance(r.get("message"), dict) else None
            if r.get("type") == "assistant" and msg:
                tx, _ = text_of(msg)
                if tx.strip():
                    last = tx
                ev.append((t, "end" if msg.get("stop_reason") == "end_turn" else "act", last, False))
            elif r.get("type") == "user" and msg:
                tx, is_prompt = text_of(msg)
                if is_prompt:
                    ev.append((t, "prompt", tx, first))
                    first = False
    ev.sort(key=lambda x: x[0])
    streams[s] = ev

# ---- idle episodes per session
idles = collections.defaultdict(list)
for s, ev in streams.items():
    for a, b in zip(ev, ev[1:]):
        if a[1] == "end" and b[1] == "prompt":
            m = (b[0] - a[0]).total_seconds() / 60
            if m >= MIN_IDLE_MIN:
                said = a[2][-1500:]
                kind = ("CLEAR" if CLEAR.search(said) else "HUSSAIN" if HUSSAIN.search(said) else "PEER" if PEER.search(said)
                        else "NEXT" if NEXT.search(said) else "NONE")
                idles[s].append((a[0], b[0], kind, woken(b[2], b[3])))

# ---- hands: first prompt naming a cluster in full
hands = {}
for s, ev in streams.items():
    for t, k, tx, _ in ev:
        if k != "prompt" or t < since or not HAND.search(tx):
            continue
        for c in set(CLUSTER.findall(tx)):
            hands.setdefault((s, c), t)

# ---- records
cq = jsonl(os.path.join(LIVE, "data", "governance", "close_queue.jsonl"))
id_cluster = {r["id"]: r.get("cluster") for r in cq if r.get("event") == "submitted"}
submits = collections.defaultdict(list)
for r in cq:
    if r.get("event") == "submitted" and r.get("t"):
        submits[(r.get("session"), r.get("cluster"))].append(ts(r["t"]))
reds = collections.defaultdict(list)
for r in cq:
    if r.get("event") == "finished" and r.get("outcome") == "NOT_CLOSED" and r.get("t"):
        reds[id_cluster.get(r.get("id"))].append(ts(r["t"]))
close_sig = collections.defaultdict(list)
for r in cq:
    if r.get("t") and r.get("session"):
        close_sig[r["session"]].append(ts(r["t"]))
prog = collections.defaultdict(list)
for r in jsonl(os.path.join(LIVE, "data", "health", "fix_loop", "agent_events.jsonl")):
    if r.get("session") and r.get("on") and r.get("at"):
        try:
            prog[r["session"]].append(ts(f"{r['on']}T{r['at']}"))
        except ValueError:
            pass
# The commits are read from the tree this script runs in, at HEAD: the live tree's checked-out branch is not the
# integration line (measured 2026-11-20: it is an old milestone branch), and a session's worktree synced to the
# integration head carries every landed commit.
log = subprocess.run(["git", "log", "HEAD", f"--since={SINCE}",
                      "--format=%cI%x09%(trailers:key=Commit-Session,valueonly,separator=%x2C)%x09%s"],
                     capture_output=True, text=True, encoding="utf-8").stdout
commits = collections.defaultdict(list)          # session -> [(t, subject)]
for line in log.splitlines():
    parts = line.split("\t", 2)
    if len(parts) == 3 and parts[1].strip():
        commits[parts[1].strip()].append((ts(parts[0]), parts[2]))

newest = max(ev[-1][0] for ev in streams.values() if ev)
builds = []
for (s, c), t0 in hands.items():
    if not re.fullmatch(r"A\d{1,2}", s):
        continue
    sub = sorted(t for t in submits.get((s, c), []) if t >= t0)
    t1 = sub[0] if sub else newest
    fnum = c.split("-")[0]
    cm = sorted(t for t, subj in commits.get(s, []) if t0 <= t <= t1 and re.search(rf"\b{fnum}\b", subj))
    ide = [(max(a, t0), min(b, t1), k, w) for a, b, k, w in idles[s] if b > t0 and a < t1]
    builds.append({"session": s, "cluster": c, "t0": t0, "t1": t1, "submitted": bool(sub),
                   "span_min": (t1 - t0).total_seconds() / 60,
                   "first_commit_min": (cm[0] - t0).total_seconds() / 60 if cm else None,
                   "last_commit_min": (cm[-1] - t0).total_seconds() / 60 if cm else None,
                   "n_commits": len(cm),
                   "idle": ide, "idle_min": sum((b - a).total_seconds() / 60 for a, b, _, _ in ide),
                   "red_backs_h": [round((r - t1).total_seconds() / 3600, 1) for r in reds.get(c, []) if sub and r >= t1]})


def q(xs, p):
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 1) if xs else None


def dist(xs):
    xs = [x for x in xs if x is not None]
    return {"n": len(xs), "p10": q(xs, .1), "p25": q(xs, .25), "median": q(xs, .5), "p75": q(xs, .75), "p90": q(xs, .9)}


done = [b for b in builds if b["submitted"]]
# ---- (b) mid-build idle, by kind and waker
mid = collections.defaultdict(list)
for b in done:
    for a, e, k, w in b["idle"]:
        mid[k].append((e - a).total_seconds() / 60)
mid_w = collections.Counter()
for b in done:
    for a, e, k, w in b["idle"]:
        mid_w[(k, w)] += (e - a).total_seconds() / 3600

# ---- (c) records-first detection
res = {}
for T in THRESHOLDS:
    tp = fp = fn = tn = 0
    for b in done:
        s = b["session"]
        sig = sorted([t for t, _ in commits.get(s, [])] + prog.get(s, []) + close_sig.get(s, []) + [b["t0"]])
        t = b["t0"]
        while t < b["t1"]:
            idle_now = any(a <= t < e for a, e, _, _ in b["idle"])
            last = max((x for x in sig if x <= t), default=b["t0"])
            flag = (t - last).total_seconds() / 60 >= T
            tp += flag and idle_now; fp += flag and not idle_now; fn += (not flag) and idle_now; tn += (not flag) and not idle_now
            t += datetime.timedelta(minutes=CHECK_STEP_MIN)
    res[str(T)] = {"recall": round(tp / max(1, tp + fn), 3), "precision": round(tp / max(1, tp + fp), 3),
                   "flagged_instants": tp + fp, "idle_instants": tp + fn, "all_instants": tp + fp + fn + tn}

print(json.dumps({
    "since": SINCE, "newest_event": newest.isoformat(), "builds_found": len(builds), "builds_submitted": len(done),
    "a_span_hand_to_submit_min": dist([b["span_min"] for b in done]),
    "a_hand_to_first_commit_min": dist([b["first_commit_min"] for b in done]),
    "a_hand_to_last_commit_before_submit_min": dist([b["last_commit_min"] for b in done]),
    "a_active_min_(span_minus_idle)": dist([b["span_min"] - b["idle_min"] for b in done]),
    "a_idle_share_of_span_median": q([b["idle_min"] / b["span_min"] for b in done if b["span_min"] > 0], .5),
    "a_commits_per_build": dist([b["n_commits"] for b in done]),
    "a_builds_with_no_named_commit": sum(1 for b in done if not b["n_commits"]),
    "b_midbuild_idle_by_kind": {k: dict(dist(v), hours=round(sum(v) / 60, 1), over_30=sum(1 for x in v if x >= 30))
                                for k, v in sorted(mid.items())},
    "b_midbuild_idle_hours_by_kind_and_waker": {f"{k} <- {w}": round(h, 1) for (k, w), h in sorted(mid_w.items())},
    "b_red_backs": {"builds_with_red": sum(1 for b in done if b["red_backs_h"]),
                    "hours_submit_to_red": dist([h for b in done for h in b["red_backs_h"]])},
    "c_records_first_detection": res,
    "open_builds": [(b["session"], b["cluster"], round(b["span_min"])) for b in builds if not b["submitted"]][:40],
}, indent=1, default=str))
