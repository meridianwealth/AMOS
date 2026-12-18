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

#: v2, 2026-11-18 (F74 / CL-832, R-CL832-1 RULED (a) by Hussain, ledger addendum 1313; session A6): W1 as
#: pre-registered counted G3, the ruled CL-667 design, and read RED at every close. The gate now grades W1_act,
#: the writer's own act, with a second plant (a red-blind writer mutant) that W1_hand cannot see. Four steps and
#: the pre-registered run: research/R-CL730-cl832-ruling.md (prereg 33ba4775, results 3fe14683).
R24 = {
    "red": ["plant assignments.busy_hands -> [] (the HEAD 977f2f47 writer, no one-hand read): W1_act RED",
            "red_blind: the writer ignores a hand whose close came back red: W1_act RED (v2)"],
    "green": ["shipped assignments.hand / busy_hands, unpatched"],
    "same_path": "assignments.hand / close / load; dispatcher.freedom / busy_hands",
    "seeds": {"fixed": [730, 731], "fresh": "--seed"},
}
ON = "2026-11-16"


def _mutate(arm: str):
    """v2 (R-CL832-1): install one arm's patch; returns its undo. `red_blind` is a WRITER mutant (it ignores a
    hand whose close came back red, so it hands into a session a red close re-busied). F2 and F3 are FINISH-path
    mutants of the one reading `dispatcher.hand_busy` / `busy_hands` (F2: a red verdict read as passing; F3: a red
    verdict also re-busies the session's other open hands), recorded, not gated."""
    real_as, real_hb, real_db = AS.busy_hands, D.hand_busy, D.busy_hands
    if arm == "plant":
        AS.busy_hands = lambda *a, **k: []
    elif arm == "red_blind":
        AS.busy_hands = lambda *a, **k: [h for h in real_as(*a, **k) if "came back" not in h[1]]
    elif arm == "F2":
        # F118 / CL-1093 (A4, 2026-12-14): `open_of` passed through, as CL-1046 (3946cd1f) gave the real one;
        # without it the gate died RED on a TypeError alone. The mutation itself is unchanged.
        D.hand_busy = lambda a, hist, jobs, open_of=None: (
            None if (w := real_hb(a, hist, jobs, open_of)) and "came back" in w else w)
    elif arm == "F3":
        def busy(session, state, jobs, open_of=None):
            out = real_db(session, state, jobs, open_of)
            if any("came back" in w for _, w in out):
                have = {k for k, _ in out}
                out = out + [(h[-1].key, " (F3: re-busied by a sibling's red close)") for h in state.values()
                             if h and h[-1].state == "OPEN" and h[-1].session == session
                             and h[-1].key not in have]
            return out
        D.busy_hands = busy

    def undo():
        AS.busy_hands, D.hand_busy, D.busy_hands = real_as, real_hb, real_db
    return undo


def _world(seed: int, idx: int, root: Path, plant: bool, arm: str = "") -> dict:
    rng = random.Random(seed * 1_000_003 + idx)
    sessions = [f"s{i}" for i in range(rng.randint(3, 8))]
    clusters = [f"F{i}-C" for i in range(rng.randint(6, 14))]
    jobs: dict = {}
    # v2 (R-CL832-1, addendum 1313): w1_act, the WRITER's own act, is the gated count: a hand WRITTEN after
    # which its session holds more than one busy hand. w1 (as registered) and w1_hand stay, reported.
    out = {"w1": 0, "w1_hand": 0, "w1_act": 0, "w2": 0, "refused": {"DISPATCHER": 0, "DIRECT": 0},
           "direct": 0}
    real = AS.busy_hands
    if plant:
        AS.busy_hands = lambda *a, **k: []
    undo = _mutate(arm) if arm else None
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
                    if len(D.busy_hands(s, AS.load(root), jobs)) > 1:
                        out["w1_act"] += 1              # v2: the writer wrote into a busy session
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
        if undo:
            undo()
    return out


ARMS = ("shipped", "plant", "red_blind", "F2", "F3")


def run(worlds: int, seeds) -> dict:
    res = {}
    for arm in ARMS:
        tot = {"w1": 0, "w1_hand": 0, "w1_act": 0, "w2": 0, "refused": {"DISPATCHER": 0, "DIRECT": 0},
               "direct": 0, "broke": 0}
        for seed in seeds:
            for i in range(worlds):
                with tempfile.TemporaryDirectory() as td:
                    try:
                        o = _world(seed, i, Path(td), arm == "plant",
                                   arm if arm in ("red_blind", "F2", "F3") else "")
                    except AS.AssignmentRefused:
                        # a finish-path mutant can drive the world into a state it cannot take (two closes for
                        # one hand): counted and printed, never silent
                        tot["broke"] += 1
                        continue
                for k in ("w1", "w1_hand", "w1_act", "w2", "direct"):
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
    sh, pl, rb = r["shipped"], r["plant"], r["red_blind"]
    d = sh["direct"] or 1
    print(f"seeds {seeds}, worlds {a.worlds} each")
    print(f"  shipped: W1_act {sh['w1_act']}, W2 disagreements {sh['w2']}, refused {sh['refused']}, "
          f"direct hands {sh['direct']} ({sh['refused']['DIRECT'] / d:.1%} refused)")
    print(f"  plant:   W1_act {pl['w1_act']}")
    print(f"  red_blind (writer mutant): W1_act {rb['w1_act']}")
    for arm in ARMS:
        x = r[arm]
        print(f"  REPORTED {arm:9s} W1 (as registered v1) {x['w1']}, W1_hand {x['w1_hand']}, "
              f"W1_act {x['w1_act']}, worlds broke {x['broke']}")
    # v2 (R-CL832-1, RULED (a) by Hussain, ledger addendum 1313): the gate is the WRITER's act. W1 as
    # registered counts G3, the ruled CL-667 design (a red close re-busies a session freed at submit), and is
    # reported. The finish path (F2, F3) is recorded, not gated: F2 is seen by no grading (stated limit).
    fails = [n for n, bad in (("W1_act", sh["w1_act"] != 0), ("W2", sh["w2"] != 0),
                              ("W3_plant", pl["w1_act"] == 0), ("W3_red_blind", rb["w1_act"] == 0)) if bad]
    print("GREEN" if not fails else f"RED: {', '.join(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":                                      # pragma: no cover
    sys.exit(main())
