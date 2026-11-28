"""F252 / CL-935 step 1: the clears, the wait before each, and what a fresh context costs to start.

Read-only; prints JSON.

    py -3.14 research/measure_f252_clears.py <claude projects dir> <live data/governance dir> [since ISO] [until ISO]

THE CONTEXTS are the main transcripts (one file is one session id, so one context window; a /clear
starts a new file, a compaction or --resume does not: research/R-CLEAR-PER-CLUSTER.md section 1) of
the fifteen worktree sessions wt-A1 .. wt-A15. A context is a CLEAR when one of its first records is the
/clear command, otherwise a START (a new process: a restart, a launch, a crash recovery).

Measured for every context that began in the window:
  wait_before   for a CLEAR: from the PREVIOUS context of the same session's last end of turn to the
                clear. That previous context is the one whose last end of turn is the latest before it.
  said_clear    whether that previous context's own last words say it waits to be cleared (A14's
                CLEAR pattern, research/R-CL926-idle-session-wake.md step 1.6, reused unchanged)
  submit_to_clear  for every close submit that carries its submitting context (close_queue.jsonl's
                `context` row, CL-692 C6): the time from the submit to the next new context of the same
                session, and whether that context was a clear, plus how many prompted turns the
                submitting context ran AFTER its submit (work it went on doing in the same window)
  start cost    the first turn of the new context (from its first prompt to its first end of turn):
                its API calls, the tokens they carried (input, cache read, cache write, output) and
                their price; and the same until the context's FIRST WORK ACT, the first Edit or Write
                outside the memory folder, or the first shell call that claims, commits or logs a fault
  night         the hours of a wait that fall between 23:00Z and 10:00Z (A14's span, unchanged)

PRICES (USD a million tokens), from research/R-CLEAR-PER-CLUSTER.md section 11.2, a cached list-price
table, not fetched live, and per-token billing assumed, as that note states: Opus 5.5 input 4, output
20, cache read 0.20, one-hour cache write 8; Fable 5.2 input 8, output 40, cache read 0.20 (as that
note gives it), write 16. Haiku is not priced (none expected).
"""
import collections, datetime, glob, json, os, re, statistics, sys

PROJECTS, GOV = sys.argv[1], sys.argv[2]
SINCE = sys.argv[3] if len(sys.argv) > 3 else "2026-11-13T20:09:00Z"   # the coordinator block's day 0, as A14
UNTIL = sys.argv[4] if len(sys.argv) > 4 else "2026-11-20T14:00:00Z"
PRICE = {"claude-opus-5-5": (4.0, 20.0, 0.20, 8.0), "claude-fable-5-2": (8.0, 40.0, 0.20, 16.0)}
CLEAR = re.compile(r"clear-ready|\b(after|until|once|ready (?:for|to be)|have Hussain|asked|safe to)\b[^.\n]{0,70}"
                   r"/?\bclear(?:ed|s)?\b", re.I)                       # A14's pattern, verbatim
WORK_SHELL = re.compile(r"fold_claim\.py\s+claim|safe_commit\.py|log_fault\.py")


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


def price(model, u):
    p = PRICE.get(model)
    if not p or not u:
        return 0.0
    return ((u.get("input_tokens") or 0) * p[0] + (u.get("output_tokens") or 0) * p[1]
            + (u.get("cache_read_input_tokens") or 0) * p[2] + (u.get("cache_creation_input_tokens") or 0) * p[3]) / 1e6


def is_work(block):
    if block.get("type") != "tool_use":
        return False
    name, inp = block.get("name"), block.get("input") or {}
    if name in ("Edit", "Write"):
        return "memory" not in str(inp.get("file_path", "")).replace("\\", "/").lower().split("/.claude/")[-1][:40]
    if name in ("Bash", "PowerShell"):
        return bool(WORK_SHELL.search(str(inp.get("command", ""))))
    return False


def read_context(path):
    ctx = {"id": os.path.splitext(os.path.basename(path))[0], "clear": False, "first": None, "ends": [],
           "last_words": "", "prompts": [], "calls": [], "said": []}
    seen, head, first_prompt, work_t = set(), 0, None, None
    last_text = ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("isSidechain") or not r.get("timestamp"):
                continue
            t = ts(r["timestamp"])
            msg = r.get("message") if isinstance(r.get("message"), dict) else None
            if ctx["first"] is None or t < ctx["first"]:
                ctx["first"] = t
            if r.get("type") == "user" and msg:
                txt, is_prompt = text_of(msg)
                if head < 6 and "<command-name>/clear</command-name>" in txt:
                    ctx["clear"] = True
                head += 1
                if is_prompt:
                    ctx["prompts"].append(t)
                    if first_prompt is None and "<command-name>/clear</command-name>" not in txt \
                            and "<local-command-caveat>" not in txt:
                        first_prompt = t
            elif r.get("type") == "assistant" and msg:
                txt, _ = text_of(msg)
                if txt.strip():
                    last_text = txt
                u, mid = msg.get("usage") or {}, msg.get("id")
                if mid and mid not in seen and u:
                    seen.add(mid)
                    ctx["calls"].append((t, msg.get("model"), u))
                for b in msg.get("content") or []:
                    if isinstance(b, dict) and work_t is None and is_work(b):
                        work_t = t
                if msg.get("stop_reason") == "end_turn":
                    ctx["ends"].append(t)
                    ctx["said"].append(bool(CLEAR.search(last_text[-1500:])))
                    ctx["last_words"] = last_text
    ctx["first_prompt"], ctx["work_t"] = first_prompt, work_t
    return ctx


def night_hours(a0, b0):
    h, day = 0.0, a0.replace(hour=0, minute=0, second=0, microsecond=0) - datetime.timedelta(days=1)
    while day <= b0:
        lo, hi = day.replace(hour=23), day + datetime.timedelta(days=1, hours=10)
        h += max(0.0, (min(b0, hi) - max(a0, lo)).total_seconds()) / 3600.0
        day += datetime.timedelta(days=1)
    return h


def q(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 2) if xs else None


def summary(xs):
    return {"n": len(xs), "sum": round(sum(xs), 1), "median": round(statistics.median(xs), 2) if xs else None,
            "p25": q(xs, .25), "p75": q(xs, .75), "p90": q(xs, .9), "max": round(max(xs), 1) if xs else None}


since, until = ts(SINCE), ts(UNTIL)
sessions = {}
for d in sorted(glob.glob(os.path.join(PROJECTS, "C--dev-AdaptiveApex-wt-A*"))):
    s = os.path.basename(d).rsplit("-", 1)[-1]
    if re.fullmatch(r"A\d{1,2}", s):
        sessions[s] = sorted((read_context(f) for f in glob.glob(os.path.join(d, "*.jsonl"))),
                             key=lambda c: c["first"] or since)

contexts, all_calls = [], []
for s, ctxs in sessions.items():
    for c in ctxs:
        all_calls.extend(c["calls"])
        if c["first"] is None or not (since <= c["first"] < until):
            continue
        row = {"session": s, "id": c["id"][:8], "kind": "CLEAR" if c["clear"] else "START",
               "at": c["first"].isoformat(), "hour_utc": c["first"].hour}
        prev = [p for p in ctxs if p is not c and p["ends"] and p["ends"][-1] <= c["first"]]
        if prev:
            p = max(prev, key=lambda p: p["ends"][-1])
            row["wait_before_h"] = (c["first"] - p["ends"][-1]).total_seconds() / 3600.0
            row["night_h"] = night_hours(p["ends"][-1], c["first"])
            row["said_clear"] = bool(CLEAR.search(p["last_words"][-1500:]))
            k = len(p["said"])                      # the trailing run of turns that each said it waits for a clear
            while k > 0 and p["said"][k - 1]:
                k -= 1
            if k < len(p["said"]):
                row["ready_wait_h"] = (c["first"] - p["ends"][k]).total_seconds() / 3600.0
                row["ready_night_h"] = night_hours(p["ends"][k], c["first"])
            row["prev_id"] = p["id"]
        fp = c["first_prompt"]
        if fp:
            end1 = next((e for e in c["ends"] if e >= fp), None)
            first_turn = [k for k in c["calls"] if fp <= k[0] <= (end1 or k[0])]
            row["first_turn_calls"] = len(first_turn)
            row["first_turn_usd"] = sum(price(m, u) for _, m, u in first_turn)
            if first_turn:
                u0 = first_turn[0][2]
                row["first_call"] = {k: u0.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens",
                                                                  "cache_creation_input_tokens")}
                row["first_turn_cache_write"] = sum((u.get("cache_creation_input_tokens") or 0) for _, _, u in first_turn)
            if c["work_t"]:
                to_work = [k for k in c["calls"] if fp <= k[0] <= c["work_t"]]
                row["to_work_min"] = (c["work_t"] - fp).total_seconds() / 60.0
                row["to_work_calls"] = len(to_work)
                row["to_work_usd"] = sum(price(m, u) for _, m, u in to_work)
        row["context_usd"] = sum(price(m, u) for _, m, u in c["calls"])
        row["context_hours"] = ((c["ends"][-1] - c["first"]).total_seconds() / 3600.0) if c["ends"] else 0.0
        contexts.append(row)

# ---- submit to clear, from the close queue's context rows (CL-692 C6)
by_ctx = {c["id"]: (s, c) for s, ctxs in sessions.items() for c in ctxs}
sub, ctx_of = {}, {}
with open(os.path.join(GOV, "close_queue.jsonl"), encoding="utf-8") as fh:
    for line in fh:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") == "submitted" and r.get("t"):
            sub[r.get("id")] = r
        elif r.get("event") == "context" and r.get("context"):
            ctx_of[r.get("id")] = r["context"]
s2c = []
for jid, r in sub.items():
    t, s = ts(r["t"]), r.get("session")
    if not (since <= t < until) or s not in sessions or jid not in ctx_of or ctx_of[jid] not in by_ctx:
        continue
    _, own = by_ctx[ctx_of[jid]]
    nxt = [c for c in sessions[s] if c["first"] and c["first"] > t]
    if not nxt:
        continue
    n = min(nxt, key=lambda c: c["first"])
    later = [p for p in own["prompts"] if p > t + datetime.timedelta(minutes=2)]
    s2c.append({"session": s, "job": jid, "next_kind": "CLEAR" if n["clear"] else "START",
                "hours": (n["first"] - t).total_seconds() / 3600.0, "night_h": night_hours(t, n["first"]),
                "prompted_turns_after_submit": len(later)})

# ---- A14's CLEAR idle, split by what ended it (R4 clause (a): 442 h there against the clear waits here)
said_split = collections.defaultdict(float)
for s, ctxs in sessions.items():
    starts_ = sorted(c["first"] for c in ctxs if c["first"])
    for c in ctxs:
        for e, said in zip(c["ends"], c["said"]):
            if not said or not (since <= e < until):
                continue
            nxt_p = next((p for p in c["prompts"] if p > e), None)
            nxt_c = next((t for t in starts_ if t > e), None)
            if nxt_p is not None and (nxt_c is None or nxt_p <= nxt_c):
                gap, by = (nxt_p - e).total_seconds() / 3600.0, "a prompt in the same context"
            elif nxt_c is not None:
                gap, by = (nxt_c - e).total_seconds() / 3600.0, "a new context"
            else:
                continue
            if gap * 60 >= 5:                  # A14's MIN_IDLE_MIN
                said_split[by] += gap
# ---- the refined trigger (step 1 again): a turn that SAID it waits for a clear, then idle for T minutes.
# For each T: how many such triggers fire, how many fired on a context that was later prompted again in the
# SAME context (a launch there would have cut work in flight), and the hours of clear-wait taken back.
trig = {}
for T in (15, 30, 60, 120, 240):
    fired = cut = fired_night = 0
    back = 0.0
    night_back = 0.0
    for s, ctxs in sessions.items():
        starts_ = sorted(c["first"] for c in ctxs if c["first"])
        for c in ctxs:
            k = 0
            while k < len(c["ends"]):
                e, said = c["ends"][k], c["said"][k]
                if not said or not (since <= e < until):
                    k += 1
                    continue
                nxt_p = next((p for p in c["prompts"] if p > e), None)
                nxt_c = next((t for t in starts_ if t > e), None)
                end = min([x for x in (nxt_p, nxt_c, until) if x is not None])
                if (end - e).total_seconds() / 60.0 >= T:
                    fired += 1
                    t_fire = e + datetime.timedelta(minutes=T)
                    if night_hours(t_fire, t_fire + datetime.timedelta(seconds=1)) > 0:
                        fired_night += 1
                    if nxt_p is not None and (nxt_c is None or nxt_p <= nxt_c):
                        cut += 1
                    else:
                        back += (end - t_fire).total_seconds() / 3600.0
                        night_back += night_hours(t_fire, end)
                k += 1
    trig[str(T)] = {"fired": fired, "fired_overnight": fired_night, "would_cut_a_context_later_prompted": cut,
                    "clear_wait_hours_taken_back": round(back, 1), "of_which_overnight": round(night_back, 1)}
clears = [c for c in contexts if c["kind"] == "CLEAR"]
last_sub = {}                                   # submitting context -> its last submit time
for jid, r in sub.items():
    if jid in ctx_of:
        last_sub[ctx_of[jid]] = max(last_sub.get(ctx_of[jid], ts(r["t"])), ts(r["t"]))
for c in clears:
    full = next((x for x in by_ctx if x.startswith(c.get("prev_id", "~"))), None)
    if full in last_sub:
        c["from_submit_h"] = (ts(c["at"]) - last_sub[full]).total_seconds() / 3600.0
        c["from_submit_night_h"] = night_hours(last_sub[full], ts(c["at"]))
starts = [c for c in contexts if c["kind"] == "START"]
waits = [c["wait_before_h"] for c in clears if "wait_before_h" in c]
idle_s2c = [x for x in s2c if x["prompted_turns_after_submit"] == 0]
ctx_per_call = [(u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                + (u.get("cache_creation_input_tokens") or 0) for t, _, u in all_calls if since <= t < until]
span_days = (until - since).total_seconds() / 86400.0

print(json.dumps({
    "since": SINCE, "until": UNTIL, "window_days": round(span_days, 2), "sessions": sorted(sessions),
    "contexts": {"CLEAR": len(clears), "START": len(starts),
                 "clears_a_day": round(len(clears) / span_days, 1),
                 "clears_by_hour_utc": dict(sorted(collections.Counter(c["hour_utc"] for c in clears).items())),
                 "clears_by_session": dict(sorted(collections.Counter(c["session"] for c in clears).items()))},
    "wait_before_clear_h": summary(waits),
    "wait_before_clear_said_clear_h": summary([c["wait_before_h"] for c in clears if c.get("said_clear")]),
    "wait_before_clear_night_h": round(sum(c.get("night_h", 0) for c in clears), 1),
    "trigger_said_clear_then_idle_T_min": trig,
    "said_clear_idle_h_by_what_ended_it": {k: round(v, 1) for k, v in said_split.items()},
    "ready_wait_h": summary([c["ready_wait_h"] for c in clears if "ready_wait_h" in c]),
    "ready_wait_night_h": round(sum(c.get("ready_night_h", 0) for c in clears), 1),
    "from_last_submit_h": summary([c["from_submit_h"] for c in clears if "from_submit_h" in c]),
    "from_last_submit_night_h": round(sum(c.get("from_submit_night_h", 0) for c in clears), 1),
    "longest_clear_waits": sorted(({k: (round(v, 2) if isinstance(v, float) else v) for k, v in c.items()
                                    if k in ("session", "at", "wait_before_h", "ready_wait_h", "from_submit_h")}
                                   for c in clears), key=lambda c: -c.get("wait_before_h", 0))[:8],
    "submit_to_next_context": {"n": len(s2c), "next_is_clear": sum(1 for x in s2c if x["next_kind"] == "CLEAR"),
                               "hours_all": summary([x["hours"] for x in s2c]),
                               "idle_after_submit_n": len(idle_s2c),
                               "hours_idle_after_submit": summary([x["hours"] for x in idle_s2c]),
                               "night_h_idle_after_submit": round(sum(x["night_h"] for x in idle_s2c), 1)},
    "start_cost": {
        kind: {"first_turn_calls": summary([c["first_turn_calls"] for c in grp if "first_turn_calls" in c]),
               "first_turn_usd": summary([c["first_turn_usd"] for c in grp if "first_turn_usd" in c]),
               "first_call_cache_write": summary([c["first_call"]["cache_creation_input_tokens"]
                                                  for c in grp if "first_call" in c]),
               "first_call_cache_read": summary([c["first_call"]["cache_read_input_tokens"]
                                                 for c in grp if "first_call" in c]),
               "first_turn_cache_write": summary([c["first_turn_cache_write"] for c in grp if "first_turn_cache_write" in c]),
               "to_work_min": summary([c["to_work_min"] for c in grp if "to_work_min" in c]),
               "to_work_calls": summary([c["to_work_calls"] for c in grp if "to_work_calls" in c]),
               "to_work_usd": summary([c["to_work_usd"] for c in grp if "to_work_usd" in c])}
        for kind, grp in (("CLEAR", clears), ("START", starts))},
    "warm_context_tokens_per_call": summary(ctx_per_call),
    "context_usd": {k: summary([c["context_usd"] for c in contexts if c["kind"] == k]) for k in ("CLEAR", "START")},
    "context_hours": {k: summary([c["context_hours"] for c in contexts if c["kind"] == k]) for k in ("CLEAR", "START")},
    "usd_a_day_all_15": round(sum(price(m, u) for t, m, u in all_calls if since <= t < until) / span_days, 1),
    "clear_rule_refusals": collections.Counter(json.loads(l).get("event") for l in open(
        os.path.join(GOV, "clear_rule", "refusals.jsonl"), encoding="utf-8") if l.strip()),
}, indent=1, default=str))
