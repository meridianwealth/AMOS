"""R-CL616-7 tracker GATE v3 (F149 / CL-616, session A3, 2026-12-04): section 8's rules on a BLOCKED replay.

Pre-registered in research/R-CL616-7-deferred-ask-tracker.md section 11 (commit 4895e761), the THIRD design trial,
committed ALONE before any run and before any build code; gates 4af9dde8 and 5bfffd59 are not edited. The rules are
v2's, unchanged. The replay world changes: between a deferral and his next message a deferred item cannot clear,
because under D's block the history's re-send of the pair cannot happen (140 of 146 v2 clears came from it). Section 8
changes two rules of the reference below: rule 1 never defers an ask matching a waiting item, and rule 4 tries the
three clears on EVERY waiting item (the pass-over stays on the reminded head). A REFERENCE implementation of step 3's rules 1 to 5 (keyed deferral, the queue read
from rows, the reminder at his message, the three clears on the head, the pass-over) is replayed over the live
record's first 177 rows (refusing other bytes), their labels, step 1's episode reading and the coordinator
transcripts the record names. Read-only; it writes nothing; the caller redirects its JSON:

    py -3.14 scripts/mc_rcl616_7_tracker_v3.py [--plant-session-state|--plant-lifo|--plant-loose-match|
                                                --plant-no-pass|--plant-head-only|--plant-dup]

Deterministic: no draws, so one run is the run and there is no seed. Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

R24 = {
    "red": [
        "--plant-session-state (the queue keyed by Claude session id, O1): K1 must fail.",
        "--plant-lifo (the newest item reminded first): K2 must fail.",
        "--plant-loose-match (the matcher's Jaccard bar at 0.1): K3 must fail.",
        "--plant-no-pass (no pass-over; reminded until cleared): K4 must fail.",
        "--plant-head-only (section 5's rule 4: clears tried on the head only): K5 must fail.",
        "--plant-dup (section 5's rule 1: every ask deferred, even one already waiting): K7 must fail.",
        "a record whose first 177 rows do not hash to a9913363e980515e: REFUSED before any reading.",
    ],
    "green": ["the clean run (section 8's rules as registered): exit 0, GREEN on K1 to K7."],
    "same_path": ("every run reads the same 177 rows, labels, episode reading and transcripts through the same "
                  "replay and criteria; plant and clean differ only by the one plant flag."),
    "seeds": "none: the replay makes no draws",
}

LIVE = r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
RECORD = os.path.join(LIVE, "data", "governance", "coordinator_checks.jsonl")
ROWS, SHA16 = 177, "a9913363e980515e"
JAC = 0.5             # step 3 rule 4, chosen a priori: a CLEAR only, never a block
JUMPED = ("Q091", "Q100", "Q141")
NEXT_BOTH = ("Q030", "Q088", "Q173")

ID = re.compile(r"\b(?:R-[A-Z0-9]+(?:-[A-Z0-9]+)*-\d+|CL-\d+|F\d{2,3}|B-[\w-]+)\b")
WORD = re.compile(r"[a-z][a-z0-9-]{3,}")
STOP = set("that this with what which your from have will would should there their them they then than into "
           "only also each were been being does done more most some such when where whether here just about "
           "after before over".split())
KEY = re.compile(r"\bD(\d+)\b")


def words(s):
    return {w for w in WORD.findall(s.lower()) if w not in STOP}


def jac(a, b):
    A, B = words(a), words(b)
    return len(A & B) / len(A | B) if A | B else 0.0


def ids(s):
    return set(ID.findall(s or ""))


def load():
    lines = open(RECORD, "rb").read().splitlines(keepends=True)
    raw = b"".join(lines[:ROWS])
    if hashlib.sha256(raw).hexdigest()[:16] != SHA16:
        raise SystemExit("REFUSED: the record's first 177 rows are not the labelled bytes")
    rows = [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]
    labels = json.load(open(os.path.join(REPO, "research/rcl616_7/labels.json"), encoding="utf-8"))["labels"]
    assert len(labels) == len(rows) and all(l["at"] == r["at"] for l, r in zip(labels, rows))
    reading = json.load(open(os.path.join(REPO, "research/rcl616_7_tracker/episode_labels.json"),
                             encoding="utf-8"))["labels"]
    return rows, labels, reading


def events_for(rows):
    """(ts, sid, kind, text) of his messages and the coordinator's end_turn replies, in time order."""
    out = []
    base = os.path.expanduser("~/.claude/projects")
    for sid in sorted({r["session_id"] for r in rows}):
        for f in glob.glob(os.path.join(base, "*", sid + ".jsonl")):
            for l in open(f, encoding="utf-8", errors="replace"):
                try:
                    e = json.loads(l)
                except Exception:
                    continue
                m = e.get("message") or {}
                ts = e.get("timestamp") or ""
                if e.get("type") == "assistant" and m.get("stop_reason") == "end_turn":
                    t = "\n".join(c.get("text", "") for c in (m.get("content") or [])
                                  if isinstance(c, dict) and c.get("type") == "text")
                    if t.strip():
                        out.append((ts[:19], sid, "reply", t))
                elif e.get("type") == "user" and not e.get("isMeta"):
                    c = m.get("content")
                    if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
                        out.append((ts[:19], sid, "prompt", c))
    return sorted(out)


class Tracker:
    """The REFERENCE of step 3's rules 1-5, over an in-memory row list (the record's own shape)."""

    def __init__(self, plant=""):
        self.plant, self.rows, self.n = plant, [], 0
        self.fresh = set()          # BLOCKED replay: keys deferred since his last message cannot clear yet

    def matches(self, q, item_ask, bar=None):
        bar = (0.1 if self.plant == "loose-match" else JAC) if bar is None else bar
        return jac(q, item_ask) >= bar or bool(ids(q) & ids(item_ask))

    def waiting(self):
        done = {r["key"] for r in self.rows if r["act"] in ("cleared", "passed")}
        return [r for r in self.rows if r["act"] == "deferred" and r["key"] not in done]

    def defer(self, asks_after_first, *, at, sid, src):
        for q in asks_after_first:                                 # rule 1, section 8: never twice
            hit = next((w for w in self.waiting() if self.matches(q, w["ask"], JAC)), None)
            if hit is not None and self.plant != "dup":
                self.rows.append({"act": "already_waiting", "key": hit["key"], "src": src, "at": at})
                continue
            self.n += 1
            self.rows.append({"act": "deferred", "key": f"D{self.n}", "ask": q, "at": at, "sid": sid, "src": src,
                              "matched_waiting": hit is not None})
            self.fresh.add(f"D{self.n}")

    def queue(self, sid):                                          # rule 2: rows, oldest first
        done = {r["key"] for r in self.rows if r["act"] in ("cleared", "passed")}
        q = [r for r in self.rows if r["act"] == "deferred" and r["key"] not in done]
        if self.plant == "session-state":
            q = [r for r in q if r["sid"] == sid]
        if self.plant == "lifo":
            q = q[::-1]
        return q

    def passed(self, key):
        return any(r["act"] == "passed" and r["key"] == key for r in self.rows)

    def on_prompt(self, text, *, at, sid):                         # rule 3
        self.fresh = set()
        q = self.queue(sid)
        if not q:
            return None
        head = q[0]
        self.rows.append({"act": "reminded", "key": head["key"], "at": at, "sid": sid,
                          "his_question": "?" in text})
        return head

    def on_reply(self, text, reminded, his_question, *, at, CC, S):
        """Rule 4 (section 8) on every waiting item, then rule 5 on the head reminded at this message."""
        a = CC.asks(text) or ([CC.tail(text).strip()[-200:]] if "?" in CC.tail(text) else [])
        st = S.parse(text)
        keys = {"D" + k for k in KEY.findall(CC.strip(text))}
        pool = [w for w in self.waiting() if w["key"] not in self.fresh]
        if self.plant == "head-only":
            pool = [reminded] if reminded is not None else []
        head_cleared = False
        for item in pool:
            how = None
            if item["key"] in keys:
                how = "key"
            elif st and st[0] == "WAITING-HUSSAIN" and ids(st[1]) & ids(item["ask"]):
                how = "state_id"
            elif any(self.matches(q, item["ask"]) for q in a):
                how = "match"
            if how:
                self.rows.append({"act": "cleared", "key": item["key"], "how": how, "at": at})
                head_cleared = head_cleared or (reminded is not None and item["key"] == reminded["key"])
        if reminded is None:
            return None
        if head_cleared:
            return "cleared"
        if a and not his_question:
            # the pass-over condition is recorded the same way in every run; only the plant skips the pass
            self.rows.append({"act": "asked_over", "key": reminded["key"], "over": a[0][-200:], "at": at})
            if self.plant != "no-pass":
                self.rows.append({"act": "passed", "key": reminded["key"], "over": a[0][-200:], "at": at})
                return "passed"
        return None


def run(plant):
    from adaptive_apex.governance import coordinator_checks as CC
    from adaptive_apex.governance import session_state as S
    rows, labels, reading = load()
    ev = events_for(rows)
    flags = [(r["at"][:19], r, l["id"]) for r, l in zip(rows, labels)
             if r["check"] == "one_question" and l["final"] == "TRUE"]
    timeline = sorted([(t, 0, "flag", r, fid) for t, r, fid in flags] +
                      [(t, 1, k, (sid, txt), None) for t, sid, k, txt in ev], key=lambda x: (x[0], x[1]))
    tr = Tracker(plant)
    reminded, his_q, sid_now = None, False, None
    log = []                                                       # (at, kind, key, outcome)
    for t, _, kind, payload, fid in timeline:
        if kind == "flag":
            tr.defer(payload["asks"][1:], at=t, sid=payload["session_id"], src=fid)
            continue
        sid, txt = payload
        if kind == "prompt":
            sid_now = sid
            reminded = tr.on_prompt(txt, at=t, sid=sid)
            his_q = "?" in txt
            log.append((t, "prompt", reminded["key"] if reminded else None, sid))
        else:
            out = tr.on_reply(txt, reminded, his_q, at=t, CC=CC, S=S)
            log.append((t, "reply", reminded["key"] if reminded else None, out))
            if out:
                reminded = None
    items = {r["key"]: r for r in tr.rows if r["act"] == "deferred"}
    by_src = {}
    for k, r in items.items():
        by_src.setdefault(r["src"], []).append(k)
    for r in tr.rows:                     # an ask already waiting belongs to the episode that re-deferred it too
        if r["act"] == "already_waiting":
            by_src.setdefault(r["src"], []).append(r["key"])

    def first_after(src, kind):
        """The episode's his-next-message time and its jumping/asking reply time (step 1's rule)."""
        r = next(rr for (_, rr, f) in flags if f == src)
        first, deferred = r["asks"][0], r["asks"][1:]
        dids = set().union(*[ids(d) for d in deferred])
        after = [e for e in ev if e[0] > r["at"][:19]]
        k0 = next(i for i, e in enumerate(after) if e[2] == "prompt")
        if kind == "prompt":
            return after[k0]

        def is_first(q):
            return jac(q, first) >= 0.5 or bool(ids(q) & ids(first) and not ids(q) & dids)
        for e in after[k0 + 1:]:
            if e[2] != "reply":
                continue
            a = CC.asks(e[3]) or ([CC.tail(e[3]).strip()[-200:]] if "?" in CC.tail(e[3]) else [])
            if a and not all(is_first(q) for q in a):
                return e
        return None

    acts = {}
    for r in tr.rows:
        acts.setdefault(r["key"], []).append(r)
    crit = {}
    # K1: cross-clear episodes, from step 1's pairs (same_session False)
    pairs = json.load(open(os.path.join(REPO, "research/rcl616_7_tracker/pairs.json"), encoding="utf-8"))["pairs"]
    cross = sorted({p["id"] for p in pairs if not p["same_session"]})
    k1 = []
    for src in cross:
        r = next(rr for (_, rr, f) in flags if f == src)
        first_new = next((e for e in ev if e[2] == "prompt" and e[1] != r["session_id"] and e[0] > r["at"][:19]),
                         None)
        own = set(by_src.get(src, []))
        ended = {x["key"] for x in tr.rows if x["act"] in ("cleared", "passed") and first_new
                 and x["at"] < first_new[0]}
        waits = bool(own - ended)
        rem = bool(first_new) and any(x["act"] == "reminded" and x["at"] == first_new[0] for x in tr.rows)
        k1.append({"src": src, "first_prompt_new_session": first_new[0] if first_new else None,
                   "own_item_waits": waits, "reminded": rem})
    crit["K1"] = {"episodes": k1, "pass": bool(k1) and all(x["reminded"] and x["own_item_waits"] for x in k1)}
    # K2: no reminder names a newer item while an older one waits
    bad2, waiting = 0, []
    for r in tr.rows:
        if r["act"] == "deferred":
            waiting.append(r["key"])
        elif r["act"] in ("cleared", "passed"):
            waiting = [k for k in waiting if k != r["key"]]
        elif r["act"] == "reminded":
            if waiting and r["key"] != waiting[0]:
                bad2 += 1
    crit["K2"] = {"newer_named_first": bad2, "pass": bad2 == 0}
    # K3: no clear of the episode's items at the jumping reply
    k3 = []
    for src in JUMPED:
        rep = first_after(src, "reply")
        cl = [x for x in tr.rows if x["act"] == "cleared" and rep and x["at"] == rep[0] and x["key"] in by_src[src]]
        k3.append({"src": src, "reply_at": rep[0] if rep else None, "false_clears": len(cl)})
    crit["K3"] = {"episodes": k3, "pass": all(x["false_clears"] == 0 for x in k3)}
    # K4: no reminder after a pass; at least one read-JUMPED item passed at an answer-shaped message
    after_pass = 0
    for k, rs in acts.items():
        seen = False
        for x in rs:
            if x["act"] == "passed":
                seen = True
            elif x["act"] == "reminded" and seen:
                after_pass += 1
    jumped_passed = [s for s in JUMPED if any(x["act"] == "passed" for k in by_src[s] for x in acts.get(k, []))]
    reminded_after_asked_over = 0
    for k, rs in acts.items():
        over = False
        for x in rs:
            if x["act"] == "asked_over":
                over = True
            elif x["act"] == "reminded" and over:
                reminded_after_asked_over += 1
    crit["K4"] = {"reminded_after_pass": after_pass, "read_jumped_passed": jumped_passed,
                  "reminded_after_asked_over": reminded_after_asked_over,
                  "pass": after_pass == 0 and bool(jumped_passed) and reminded_after_asked_over == 0}
    # K5: read-NEXT, matcher-NEXT items clear at that reply
    k5 = []
    for src in NEXT_BOTH:
        rep = first_after(src, "reply")
        cl = [x for x in tr.rows if x["act"] == "cleared" and rep and x["at"] == rep[0] and x["key"] in by_src[src]]
        k5.append({"src": src, "reply_at": rep[0] if rep else None, "cleared": bool(cl),
                   "how": cl[0]["how"] if cl else None,
                   "head_then": next((x["key"] for x in reversed(tr.rows) if x["act"] == "reminded" and rep
                                      and x["at"] < rep[0]), None), "own_keys": by_src[src]})
    crit["K5"] = {"episodes": k5, "pass": all(x["cleared"] for x in k5)}
    # K6: no pass at a reply whose message from him had a question mark
    bad6 = 0
    for k, rs in acts.items():
        last_rem = None
        for x in rs:
            if x["act"] == "reminded":
                last_rem = x
            elif x["act"] == "passed" and last_rem and last_rem["his_question"]:
                bad6 += 1
    crit["K6"] = {"passed_on_his_question": bad6, "pass": bad6 == 0}
    totals = {"deferred": len(items), "reminded": sum(r["act"] == "reminded" for r in tr.rows),
              "cleared": {h: sum(1 for r in tr.rows if r["act"] == "cleared" and r["how"] == h)
                          for h in ("key", "state_id", "match")},
              "passed": sum(r["act"] == "passed" for r in tr.rows),
              "waiting_at_end": len(set(items) - {x["key"] for x in tr.rows if x["act"] in ("cleared", "passed")}),
              "his_messages": sum(1 for e in ev if e[2] == "prompt")}
    dup = sum(1 for r in tr.rows if r["act"] == "deferred" and r.get("matched_waiting"))
    crit["K7"] = {"deferred_while_matching_a_waiting_item": dup, "pass": dup == 0}
    totals["already_waiting"] = sum(r["act"] == "already_waiting" for r in tr.rows)
    green = all(c["pass"] for c in crit.values())
    return {"plant": plant or None, "prereg": "4895e761", "criteria": crit, "totals": totals,
            "verdict": "GREEN" if green else "RED"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    for p in ("session-state", "lifo", "loose-match", "no-pass", "head-only", "dup"):
        g.add_argument(f"--plant-{p}", dest="plant", action="store_const", const=p)
    a = ap.parse_args(argv)
    out = run(a.plant or "")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
