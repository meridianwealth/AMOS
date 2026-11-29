r"""Monte Carlo gate for F119 / CL-643: does the route tell WHO runs an act, and does the start hook stop
binding a session to a name Claude Code generated for it?

    py -3.14 scripts/mc_cl643_session_identity.py [--seed N] [--worlds N] [--out PATH]

THE WORLDS. Each world is a planted machine: a session registry (`~/.claude/sessions/<pid>.json` in the shape
measured 2026-11-11), a process table, a board of names holding hands, and a stream of route ACTS, each run by
a process somewhere under one Claude Code session (or under none: a plain terminal). Every world draws, from
the seed:
  * 3..12 live sessions named by `-n` (declared), 0..3 started without it (a GENERATED name: the project folder
    plus two hex characters, drawn from the same 256 the board's 19 prod names came from, so a draw can land on
    a board name — the incident's mechanism);
  * 0..2 SECOND windows run under a declared name already live (the two prod-75 windows of the fault row);
  * 0..3 STALE registry entries whose pid now belongs to an unrelated process (pid reuse; `procStart` differs);
  * 20..60 acts, each declaring the acting session's own board name, ANOTHER live name, or a board name it was
    printed at start (a generated session takes the board name its generated name collides with);
  * acts at depth 1..8 below their session, and some from no session at all.

THE ARMS.
  legacy  what ran before the fix: the start hook takes the registry name whatever its source; the route reads
          only the --session the act declares and observes nothing.
  cl643   `session_identity.reading` on the planted machine, and `shell_law.declared_session` for the hook.

THE MEASURES (pre-registered; a fail is RED):
  Q1 every act by a GENERATED session is refused under cl643 (the incident class; legacy refuses none)
  Q2 no act by a declared session declaring its own name, with no live namesake, is refused or detected
  Q3 every act declaring ANOTHER name is detected, never refused (28.F(iii) stays detection for it);
  Q3b every act under a name another live session also holds is REFUSED on the route (CL-656, RULED by Hussain
     in ledger addendum 1147, amending 28.F(iii); before that ruling Q3 required detection here)
  Q4 no stale entry on a reused pid is ever the observed session
  Q5 no act from no session is refused (an unobserved act is allowed and named)
  Q6 the hook binds no generated name (declared_session returns None for every generated entry)
  Q7 the planted legacy arm reads RED on Q1 and Q6 (the gate can see the fault)
Plus the measured exposure: the share of fresh unnamed starts whose generated name is a board name holding an
open hand (16 of 256 on the board as read 2026-11-11), and the Wilson bounds on Q1..Q5 rates.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import session_identity as SI  # noqa: E402

R24 = {
    "red": [
        "P1: a session started without -n whose generated name is a board name acts under that name (legacy lets it)",
        "P2: the start hook reads a generated registry name as the session's declared name (legacy binds it)",
    ],
    "green": [
        "a declared session acting as itself, with no namesake, is neither refused nor detected",
        "an act from no Claude Code session (a plain terminal) is allowed, unobserved",
        "a stale registry entry whose pid was reused is never the observed session",
    ],
    "legs": "S Claude Code CLI reference (-n, /rename, --resume; read 2026-11-11); "
            "M the registry, process ancestry and board measured on this machine 2026-11-11; X this simulation",
}
PREFIX = "adaptive-apex-oneclick-prod-"
#: The board's prod-XX names holding OPEN hands, as read 2026-11-11 (research note, measured leg): 16.
BOARD_OPEN_SUFFIXES_MEASURED = 16
SUFFIXES = 256                                  # two hex characters (every prod name read was hex)


def wilson_upper(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 1.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c + m) / d


def world(rng: random.Random):
    """(entries, alive set {pid: start}, table {pid: ppid}, acts, board_open_names)."""
    pid = [1000]

    def new_pid():
        pid[0] += rng.randint(1, 50)
        return pid[0]

    board = {PREFIX + f"{x:02x}" for x in rng.sample(range(SUFFIXES), BOARD_OPEN_SUFFIXES_MEASURED)}
    entries, alive, table, sessions = [], {}, {}, []
    for i in range(rng.randint(3, 12)):
        p, st = new_pid(), rng.randint(1, 10**9)
        e = SI.Entry(f"{p}.json", p, f"A{i + 1}", "user", f"sid-{p}", st)
        entries.append(e); alive[p] = st; table[p] = 1; sessions.append(("declared", e))
    for _ in range(rng.randint(0, 2)):          # a second window under a live declared name
        src = rng.choice([e for k, e in sessions if k == "declared"])
        p, st = new_pid(), rng.randint(1, 10**9)
        e = SI.Entry(f"{p}.json", p, src.name, "user", f"sid-{p}", st)
        entries.append(e); alive[p] = st; table[p] = 1; sessions.append(("duplicate", e))
    for _ in range(rng.randint(0, 3)):          # started without -n
        p, st = new_pid(), rng.randint(1, 10**9)
        e = SI.Entry(f"{p}.json", p, PREFIX + f"{rng.randrange(SUFFIXES):02x}", "derived", f"sid-{p}", st)
        entries.append(e); alive[p] = st; table[p] = 1; sessions.append(("generated", e))
    stale = []
    for _ in range(rng.randint(0, 3)):          # an exited session whose pid was reused
        p = new_pid()
        e = SI.Entry(f"{p}.json", p, PREFIX + f"{rng.randrange(SUFFIXES):02x}", rng.choice(["derived", "user"]),
                     f"sid-{p}", 7)
        entries.append(e); alive[p] = 8; table[p] = 1; stale.append(e)
    acts = []
    live_names = sorted({e.name for k, e in sessions if k in ("declared", "duplicate")})
    for _ in range(rng.randint(20, 60)):
        roll = rng.random()
        if roll < 0.12 or not sessions:
            top, kind, s = (rng.choice(stale).pid if stale and rng.random() < 0.5 else 1), "none", None
            declared = rng.choice(live_names) if live_names else "A1"
        else:
            kind, s = rng.choice(sessions)
            top = s.pid
            if kind == "generated":
                declared = s.name           # it was printed its generated name's binding
            elif rng.random() < 0.15:
                declared = rng.choice([n for n in live_names if n != s.name] or [s.name])
            else:
                declared = s.name
        cur = top
        for _ in range(rng.randint(1, 8)):
            child = new_pid(); table[child] = cur; cur = child
        acts.append({"kind": kind, "session": s, "declared": declared, "leaf": cur})
    return entries, alive, table, acts, board, stale


def run(seed: int, worlds: int, arm: str) -> dict:
    rng = random.Random(seed)
    c = {k: 0 for k in ("gen_acts", "gen_refused", "clean_acts", "clean_flagged", "other_acts",
                        "other_detected", "other_refused", "dup_acts", "dup_detected", "dup_refused",
                        "stale_observed", "none_acts", "none_refused", "gen_entries", "gen_bound",
                        "fresh_starts", "fresh_on_board")}
    for _ in range(worlds):
        entries, alive, table, acts, board, stale = world(rng)
        alive_f = (lambda live: (lambda e: e.pid in live and live[e.pid] == e.proc_start))(alive)
        for e in entries:
            if e.name_source == "derived" and e not in stale:
                c["gen_entries"] += 1
                c["fresh_starts"] += 1
                c["fresh_on_board"] += e.name in board
                if arm == "legacy":
                    c["gen_bound"] += 1                    # the old hook took the registry name whatever
                else:
                    from adaptive_apex.governance import shell_law as SL
                    import tempfile, os
                    with tempfile.TemporaryDirectory() as d:
                        Path(d, "x.json").write_text(json.dumps(
                            {"pid": e.pid, "name": e.name, "nameSource": e.name_source,
                             "sessionId": e.session_id}), encoding="utf-8")
                        c["gen_bound"] += SL.declared_session({"session_id": e.session_id}, {}, d)[0] is not None
        for a in acts:
            if arm == "legacy":
                refused, detected, obs = False, False, None
            else:
                r = SI.reading(a["declared"], entries, SI.ancestors(a["leaf"], table), alive_f,
                               refuse_namesakes=True)          # the route's setting (CL-656)
                refused, detected, obs = bool(r.refusal), bool(r.detections), r.observed
            if obs is not None and obs in stale:
                c["stale_observed"] += 1
            s, k = a["session"], a["kind"]
            namesakes = [e for e in entries if e.name_source == "user" and s is not None and e.name == a["declared"]
                         and alive_f(e) and e.pid != s.pid]
            if k == "generated":
                c["gen_acts"] += 1; c["gen_refused"] += refused
            elif k == "none":
                c["none_acts"] += 1; c["none_refused"] += refused
            elif a["declared"] != s.name:
                c["other_acts"] += 1; c["other_detected"] += detected; c["other_refused"] += refused
            elif namesakes:
                c["dup_acts"] += 1; c["dup_detected"] += detected; c["dup_refused"] += refused
            else:
                c["clean_acts"] += 1; c["clean_flagged"] += (refused or detected)
    return c


def judge(c: dict) -> list:
    f = []
    if c["gen_refused"] != c["gen_acts"]:
        f.append(f"Q1: {c['gen_acts'] - c['gen_refused']} of {c['gen_acts']} generated-session acts not refused")
    if c["clean_flagged"]:
        f.append(f"Q2: {c['clean_flagged']} of {c['clean_acts']} clean acts refused or detected")
    if c["other_detected"] != c["other_acts"] or c["other_refused"]:
        f.append(f"Q3: other-name acts {c['other_detected']}/{c['other_acts']} detected, {c['other_refused']} refused")
    if c["dup_refused"] != c["dup_acts"]:
        f.append(f"Q3b: namesake acts {c['dup_refused']}/{c['dup_acts']} refused (CL-656, addendum 1147)")
    if c["stale_observed"]:
        f.append(f"Q4: a stale entry on a reused pid was observed {c['stale_observed']} times")
    if c["none_refused"]:
        f.append(f"Q5: {c['none_refused']} of {c['none_acts']} acts from no session refused")
    if c["gen_bound"]:
        f.append(f"Q6: the hook bound {c['gen_bound']} of {c['gen_entries']} generated names")
    return f


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=643)
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = {"R24": R24, "seed": a.seed, "worlds": a.worlds, "arms": {}}
    for arm in ("legacy", "cl643"):
        c = run(a.seed, a.worlds, arm)
        out["arms"][arm] = {"counts": c, "fails": judge(c)}
    legacy, new = out["arms"]["legacy"], out["arms"]["cl643"]
    q7 = [x for x in legacy["fails"] if x.startswith(("Q1", "Q6"))]
    fails = list(new["fails"])
    if len(q7) < 2:
        fails.append("Q7: the planted legacy arm did not read RED on both Q1 and Q6")
    c = new["counts"]
    out["exposure"] = {"fresh_starts": c["fresh_starts"], "on_board": c["fresh_on_board"],
                       "rate": round(c["fresh_on_board"] / max(1, c["fresh_starts"]), 4),
                       "expected": round(BOARD_OPEN_SUFFIXES_MEASURED / SUFFIXES, 4)}
    out["wilson_upper"] = {"Q2_clean_flagged": round(wilson_upper(c["clean_flagged"], c["clean_acts"]), 4),
                           "Q5_none_refused": round(wilson_upper(c["none_refused"], c["none_acts"]), 4)}
    out["fails"] = fails
    out["verdict"] = "GREEN" if not fails else "RED"
    print(f"seed {a.seed} worlds {a.worlds}")
    for arm in ("legacy", "cl643"):
        print(f"  {arm:7s}", json.dumps(out["arms"][arm]["counts"]))
        for x in out["arms"][arm]["fails"]:
            print(f"    {arm} fail: {x}")
    print("  exposure", json.dumps(out["exposure"]), "wilson", json.dumps(out["wilson_upper"]))
    print("VERDICT", out["verdict"], *fails, sep="\n  ")
    if a.out:
        from adaptive_apex.governance import gate_report
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        gate_report.write_record(json.dumps(out, indent=1, default=str), a.out)
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
