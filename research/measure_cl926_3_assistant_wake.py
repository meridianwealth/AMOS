"""CL-926 part (3), step 1 (d): what one turn of AMOS-ASSISTANT costs, from its own transcripts. Read-only; JSON.

    py -3.14 research/measure_cl926_3_assistant_wake.py <the live tree's Claude projects folder> [since ISO]

The assistant's transcripts are the files in that folder whose text declares the session (`SESSION: amos-assistant`
or `SESSION amos-assistant`, the session-start hook's own line). A TURN runs from a prompt to the assistant message
whose stop_reason is end_turn. For each turn: the API calls it made (unique message ids), their tokens by kind, and
the minutes since the previous turn ended (a gap over CACHE_TTL_MIN means the one-hour cache had expired).

Priced with the table research/R-CL926-idle-session-wake.md step 2.2 used (R-CLEAR-PER-CLUSTER's cached Opus 5.5
list prices, USD per million tokens: input 4, cache read 0.20, one-hour cache write 8, output 20), so with that
table's limits: not fetched live, per-token billing assumed. The model of each call is reported, not repriced.
A WAKE THAT FINDS NOTHING is a turn of at most 3 calls, A14's a-priori bound, kept so the two notes compare.
"""
import collections, datetime, glob, json, os, statistics, sys

FOLDER = sys.argv[1]
SINCE = sys.argv[2] if len(sys.argv) > 2 else "2026-11-13T20:09:00Z"
CACHE_TTL_MIN = 60
PRICE = {"input": 4.0, "read": 0.20, "write": 8.0, "out": 20.0}     # USD per million, see the docstring


def ts(s):
    return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


since = ts(SINCE)
turns = []
models = collections.Counter()
for f in glob.glob(os.path.join(FOLDER, "*.jsonl")):
    with open(f, encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    if "SESSION: amos-assistant" not in raw and "SESSION amos-assistant" not in raw:
        continue
    seen, cur, last_end = set(), None, None
    for line in raw.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("isSidechain") or not r.get("timestamp"):
            continue
        t = ts(r["timestamp"])
        msg = r.get("message") if isinstance(r.get("message"), dict) else None
        if not msg:
            continue
        if r.get("type") == "user" and cur is None:
            c = msg.get("content")
            is_prompt = isinstance(c, str) or any(isinstance(b, dict) and b.get("type") == "text" for b in c or [])
            if is_prompt:
                cur = {"start": t, "gap_min": (t - last_end).total_seconds() / 60 if last_end else None,
                       "calls": 0, "tok": collections.Counter(), "ctx": []}
        elif r.get("type") == "assistant" and cur is not None:
            u, mid = msg.get("usage") or {}, msg.get("id")
            if mid and mid not in seen and u:
                seen.add(mid)
                cur["calls"] += 1
                cur["tok"]["input"] += u.get("input_tokens") or 0
                cur["tok"]["read"] += u.get("cache_read_input_tokens") or 0
                cur["tok"]["write"] += u.get("cache_creation_input_tokens") or 0
                cur["tok"]["out"] += u.get("output_tokens") or 0
                cur["ctx"].append((u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                                  + (u.get("cache_creation_input_tokens") or 0))
                models[msg.get("model")] += 1
            if msg.get("stop_reason") == "end_turn":
                if cur["calls"] and cur["start"] >= since:
                    cur["usd"] = sum(cur["tok"][k] * PRICE[k] for k in PRICE) / 1e6
                    turns.append(cur)
                cur, last_end = None, t


def q(xs, p):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 3) if xs else None


def summary(ts_):
    return {"n": len(ts_), "usd_median": q([t["usd"] for t in ts_], .5), "usd_p75": q([t["usd"] for t in ts_], .75),
            "usd_p90": q([t["usd"] for t in ts_], .9), "usd_mean": round(statistics.mean([t["usd"] for t in ts_]), 3) if ts_ else None,
            "calls_median": q([t["calls"] for t in ts_], .5),
            "context_per_call_median": q([c for t in ts_ for c in t["ctx"]], .5)}


warm = [t for t in turns if t["gap_min"] is not None and t["gap_min"] < CACHE_TTL_MIN]
cold = [t for t in turns if t["gap_min"] is not None and t["gap_min"] >= CACHE_TTL_MIN]
span_days = (max(t["start"] for t in turns) - min(t["start"] for t in turns)).total_seconds() / 86400 if turns else 0
print(json.dumps({
    "since": SINCE, "turns": len(turns), "span_days": round(span_days, 2), "models": models.most_common(3),
    "usd_per_day_all_turns": round(sum(t["usd"] for t in turns) / span_days, 1) if span_days else None,
    "all": summary(turns), "short_at_most_3_calls": summary([t for t in turns if t["calls"] <= 3]),
    "warm_gap_under_60": summary(warm), "cold_gap_60_or_more": summary(cold),
    "short_warm": summary([t for t in warm if t["calls"] <= 3]),
    "short_cold": summary([t for t in cold if t["calls"] <= 3]),
}, indent=1))
