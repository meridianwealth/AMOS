r"""MC gate for F191 / CL-730: one hand per session, enforced at the writer.

    py -3.14 scripts/mc_cl730_one_hand.py [--worlds 300] [--seed N] [--replay]

PRE-REGISTERED 2026-11-16, before the first run (session A3, wt-A3; research/R-CL730-one-hand-per-session.md):
  Worlds: 3-8 sessions, 6-14 clusters, 40-120 acts. Each act, in a seeded order, is one of:
    hand     a random session is handed a random cluster nobody holds OPEN, by one of two routes, equally likely:
             DISPATCHER (reads `dispatcher.freedom` first and hands only when free) or DIRECT (the CLI, the door,
             `ruling_record.assign`: calls `assignments.hand` with no freedom read);
    submit   a random busy hand's owner submits its close (a QUEUED job naming the hand, CL-668);
    finish   a random QUEUED close finishes CLOSED (p 0.8; `assignments.close` follows) or NOT_CLOSED (p 0.2).
  Every hand goes through the shipped `assignments.hand` on a temp board per world, with the world's queue.
    W1  safety: after every act no session holds more than one busy hand (`dispatcher.busy_hands`): 0 violations;
    W2  no false refusal: every hand the writer refuses is to a session `dispatcher.freedom` reads NOT free, and
        every DISPATCHER hand freedom allows is written: 0 disagreements;
    W3  the plant fires: with the HEAD 977f2f47 writer (`busy_hands` reads nothing) W1 reads RED (> 0).
  REPORTED, not gated: hands refused by route, the share of DIRECT hands refused.
  --replay reads the LIVE board and close queue READ-ONLY and counts, in board order, the hands the shipped
  rule would have refused with the queue as it stood (jobs submitted on or before the hand's date; a date
  carries no time, so a same-day close counts as before - the lenient reading), split by who handed.
No clock is read; a world is determined by (seed, index). Exit 0 when W1-W3 hold, 1 when one fails (named).
"""
from __future__ import annotations

import argparse
import random
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS          # noqa: E402
from adaptive_apex.governance import close_queue as CQ          # noqa: E402
from adaptive_apex.governance import dispatcher as D            # noqa: E402

R24 = {
    "red": ["plant assignments.busy_hands -> [] (the HEAD 977f2f47 writer, no one-hand read): W1 RED"],
    "green": ["shipped assignments.hand / busy_hands, unpatched"],
    "same_path": "assignments.hand / close / load; dispatcher.freedom / busy_hands",
    "seeds": {"fixed": [730, 731], "fresh": "--seed"},
}
ON = "2026-11-16"


def _world(seed: int, idx: int, root: Path, plant: bool) -> dict:
    rng = random.Random(seed * 1_000_003 + idx)
    sessions = [f"s{i}" for i in range(rng.randint(3, 8))]
    clusters = [f"F{i}-C" for i in range(rng.randint(6, 14))]
    jobs: dict = {}
    out = {"w1": 0, "w1_hand": 0, "w2": 0, "refused": {"DISPATCHER": 0, "DIRECT": 0}, "direct": 0}
    real = AS.busy_hands
    if plant:
        AS.busy_hands = lambda *a, **k: []
    try:
        for n in range(rng.randint(40, 120)):
            st = AS.load(root)
            kind = rng.choices(["hand", "submit", "finish"], [0.5, 0.3, 0.2])[0]
            if kind == "hand":
                s = rng.choice(sessions)
                free_c = [c for c in clusters if not (st.get(c) and st[c][-1].state == "OPEN")]
                if not free_c:
                    continue
                c = rng.choice(free_c)
                route = rng.choice(["DISPATCHER", "DIRECT"])
                free = D.freedom(s, st, jobs)[0]
                if route == "DISPATCHER" and not free:
                    continue
                out["direct"] += route == "DIRECT"
                try:
                    AS.hand(c, s, by=route, on=ON, rows=[], root=root, jobs=jobs)
                    if not free and not plant:
                        out["w2"] += 1                  # written to a session freedom reads busy
                except AS.AssignmentRefused:
                    out["refused"][route] += 1
                    if free:
                        out["w2"] += 1                  # refused a session freedom reads free
            elif kind == "submit":
                busy = [(s, k) for s in sessions for k, _ in D.busy_hands(s, st, jobs)]
                if busy:
                    s, k = rng.choice(busy)
                    jid = f"J{n}"
                    jobs[jid] = CQ.Job(jid, k.split("#")[0], s, None, f"{ON}T00:00:{n % 60:02d}Z",
                                       state=CQ.QUEUED, hand=k)
            else:
                q = [j for j in jobs.values() if j.state == CQ.QUEUED]
                if q:
                    j = rng.choice(q)
                    ok = rng.random() < 0.8
                    j.state, j.outcome = CQ.DONE, (CQ.CLOSED if ok else CQ.NOT_CLOSED)
                    if ok:
                        AS.close(j.cluster, by=j.session, on=ON, verdict={"passed": True}, root=root)
            st = AS.load(root)
            for s in sessions:
                b = D.busy_hands(s, st, jobs)
                if len(b) > 1:
                    out["w1"] += 1
                    # decomposition (added after the first run, reported not gated): a violation with NO hand
                    # whose close came back red is one the HAND route made
                    out["w1_hand"] += not any("came back" in why for _, why in b)
    finally:
        AS.busy_hands = real
    return out


def run(worlds: int, seeds) -> dict:
    res = {}
    for arm in ("shipped", "plant"):
        tot = {"w1": 0, "w1_hand": 0, "w2": 0, "refused": {"DISPATCHER": 0, "DIRECT": 0}, "direct": 0}
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    o = _world(seed, i, Path(td), arm == "plant")
                for k in ("w1", "w1_hand", "w2", "direct"):
                    tot[k] += o[k]
                for r in o["refused"]:
                    tot["refused"][r] += o["refused"][r]
        res[arm] = tot
    return res


def replay() -> dict:
    """The live board, read-only: hands the shipped rule would have refused, by who handed. The close queue is
    folded from its event rows up to the hand's moment, so an outcome known only later is not read back: a
    DISPATCHER hand is made at a close submit whose id the `by` names, and the cutoff is that submit's own
    time; any other hand carries a date only, and the cutoff is that day's end (the lenient reading)."""
    import re
    events = AS._rows(AS.ledger_path())
    rows = CQ.read(CQ.record_path())
    sub_t = {r["id"]: r["t"] for r in rows if r.get("event") == "submitted" and r.get("t")}
    seen, refused, total, why = [], {}, {}, {}
    for e in events:
        if e.get("event") == "handed":
            st = AS.fold(seen)
            m = re.search(r"close submit (\S+)", str(e.get("by", "")))
            by = "dispatcher" if m or D.DISPATCH_TAG in str(e.get("why", "")) else "other"
            cut = sub_t.get(m.group(1)) if m else None
            cut = cut or f"{e.get('on', '')}T23:59:59Z"
            jobs = CQ.fold([r for r in rows if str(r.get("t", "")) <= cut])
            total[by] = total.get(by, 0) + 1
            b = D.busy_hands(e.get("session", ""), st, jobs)
            if b:
                refused[by] = refused.get(by, 0) + 1
                for _, w in b:
                    k = (by, "red close" if "came back" in w else "no close")
                    why[k] = why.get(k, 0) + 1
        seen.append(e)
    return {"hands": total, "would_refuse": refused, "busy_hand_reasons": {f"{a}/{b}": n for (a, b), n in
                                                                            sorted(why.items())}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--replay", action="store_true")
    a = ap.parse_args(argv)
    if a.replay:
        print("REPLAY", replay())
        return 0
    seeds = a.seed or R24["seeds"]["fixed"]
    r = run(a.worlds, seeds)
    sh, pl = r["shipped"], r["plant"]
    d = sh["direct"] or 1
    print(f"seeds {seeds}, worlds {a.worlds} each")
    print(f"  shipped: W1 violations {sh['w1']}, W2 disagreements {sh['w2']}, refused {sh['refused']}, "
          f"direct hands {sh['direct']} ({sh['refused']['DIRECT'] / d:.1%} refused)")
    print(f"  plant:   W1 violations {pl['w1']}")
    print(f"  decomposition (reported, added after run 1): W1 with no red close among the busy hands - "
          f"shipped {sh['w1_hand']}, plant {pl['w1_hand']}")
    fails = [n for n, bad in (("W1", sh["w1"] != 0), ("W2", sh["w2"] != 0), ("W3", pl["w1"] == 0)) if bad]
    print("GREEN" if not fails else f"RED: {', '.join(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":                                      # pragma: no cover
    sys.exit(main())
