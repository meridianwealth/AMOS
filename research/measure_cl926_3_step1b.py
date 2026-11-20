"""CL-926 part (3), step 1 again: the readings the step-3a options (K), (K+S) and (T30o) rest on. Read-only; JSON.

    py -3.14 research/measure_cl926_3_step1b.py <claude projects dir> <live root> [since ISO]

Same builds as measure_cl926_3_midbuild.py (a hand prompt to the session's first close submit), read again:
  hung     gaps INSIDE a turn (between two consecutive transcript events with no end of turn between them) of at
           least HUNG_MIN minutes, inside a build: a tool call or a model call that ran long or hung. Part (2)'s
           Stop hook never fires on these, because the turn has not ended.
  slow     builds with no commit naming their F-number by the record's own p90 time to first commit (read from
           the same builds), and, of their idle, the share the session's own words called NEXT.
  open     the share of the window in which at least one build was open, and the mean number open at once:
           what an interval check that runs only while a build is open would pay for.
"""
import datetime, glob, json, os, re, subprocess, sys

PROJECTS, LIVE = sys.argv[1], sys.argv[2]
SINCE = sys.argv[3] if len(sys.argv) > 3 else "2026-11-13T20:09:00Z"
HUNG_MIN = 30          # chosen a priori: the 30-minute row of step 1.4's table
HAND = re.compile(r"\bHANDED\b|\byou are handed\b|YOUR NEXT CLUSTER|\bhand(?:ed)? you\b|\byour hand\b", re.I)
CLUSTER = re.compile(r"\bF\d{1,3}-[A-Z0-9]+(?:-[A-Z0-9]+)+\b")


def ts(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def rows(p):
    with open(p, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                yield json.loads(line)
            except ValueError:
                pass


since = ts(SINCE)
streams = {}
for d in glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-wt-A*")):
    s = os.path.basename(d).rsplit("-", 1)[-1]
    if not re.fullmatch(r"A\d{1,2}", s):
        continue
    ev = []
    for f in glob.glob(os.path.join(d, "*.jsonl")):
        for r in rows(f):
            if r.get("isSidechain") or not r.get("timestamp"):
                continue
            msg = r.get("message") if isinstance(r.get("message"), dict) else None
            if not msg:
                continue
            t = ts(r["timestamp"])
            if r.get("type") == "assistant":
                ev.append((t, "end" if msg.get("stop_reason") == "end_turn" else "act", ""))
            elif r.get("type") == "user":
                c = msg.get("content")
                txt = c if isinstance(c, str) else "\n".join(b.get("text") or "" for b in c or []
                                                             if isinstance(b, dict) and b.get("type") == "text")
                ev.append((t, "prompt" if txt else "tool", txt))
    ev.sort(key=lambda x: x[0])
    streams[s] = ev

subs = {}
for r in rows(os.path.join(LIVE, "data", "governance", "close_queue.jsonl")):
    if r.get("event") == "submitted" and r.get("t"):
        subs.setdefault((r.get("session"), r.get("cluster")), []).append(ts(r["t"]))
log = subprocess.run(["git", "log", "HEAD", f"--since={SINCE}",
                      "--format=%cI%x09%(trailers:key=Commit-Session,valueonly,separator=%x2C)%x09%s"],
                     capture_output=True, text=True, encoding="utf-8").stdout
commits = {}
for line in log.splitlines():
    p = line.split("\t", 2)
    if len(p) == 3 and p[1].strip():
        commits.setdefault(p[1].strip(), []).append((ts(p[0]), p[2]))

builds = []
for s, ev in streams.items():
    seen = {}
    for t, k, tx in ev:
        if k == "prompt" and t >= since and HAND.search(tx):
            for c in set(CLUSTER.findall(tx)):
                seen.setdefault(c, t)
    for c, t0 in seen.items():
        after = sorted(x for x in subs.get((s, c), []) if x >= t0)
        if not after:
            continue
        t1 = after[0]
        fn = c.split("-")[0]
        cm = sorted(t for t, subj in commits.get(s, []) if t0 <= t <= t1 and re.search(rf"\b{fn}\b", subj))
        inside = [e for e in ev if t0 <= e[0] <= t1]
        hung = []
        for a, b in zip(inside, inside[1:]):
            if a[1] != "end" and b[1] != "prompt":
                g = (b[0] - a[0]).total_seconds() / 60
                if g >= HUNG_MIN:
                    hung.append(g)
        builds.append({"s": s, "c": c, "t0": t0, "t1": t1, "first": (cm[0] - t0).total_seconds() / 60 if cm else None,
                       "hung": hung})

firsts = sorted(b["first"] for b in builds if b["first"] is not None)
p90 = firsts[int(0.9 * len(firsts))] if firsts else None
slow = [b for b in builds if b["first"] is None or b["first"] > p90]

# open-build coverage, minute by minute
t_lo = min(b["t0"] for b in builds)
t_hi = max(b["t1"] for b in builds)
minutes = int((t_hi - t_lo).total_seconds() // 60)
open_count = [0] * (minutes + 1)
for b in builds:
    i0 = int((b["t0"] - t_lo).total_seconds() // 60)
    i1 = int((b["t1"] - t_lo).total_seconds() // 60)
    for i in range(i0, i1):
        open_count[i] += 1
any_open = sum(1 for x in open_count if x) / len(open_count)

print(json.dumps({
    "builds": len(builds),
    "hung_in_turn": {"builds_with_any": sum(1 for b in builds if b["hung"]), "episodes": sum(len(b["hung"]) for b in builds),
                     "hours": round(sum(sum(b["hung"]) for b in builds) / 60, 1),
                     "longest_min": round(max((g for b in builds for g in b["hung"]), default=0), 1)},
    "p90_first_commit_min": round(p90, 1) if p90 else None,
    "slow_builds": {"n": len(slow), "of_which_no_commit": sum(1 for b in slow if b["first"] is None)},
    "open": {"share_of_window_with_a_build_open": round(any_open, 3),
             "mean_open_at_once": round(sum(open_count) / len(open_count), 2),
             "window_days": round(minutes / 1440, 2)},
}, indent=1))
