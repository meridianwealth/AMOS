r"""R-CL643-1, extended for CL-1553: does a background session's "peer"-sourced name hold a hand?
Gate pre-registered in research/R-CL643-1-peer-name-four-steps.md section 4 (commit e75f165d), committed alone.

Three arms over one route outcome, each a pure function written here (no estate module this ask would change is
imported for the arms):
  o0  "user", or no recorded source, is declared (today's rule);
  o1  also "peer";
  o2  also "peer" when kind == "bg" and canon(cwd) == canon(the tree the board binds to that name).
An act is REFUSED when its entry is not declared, or when another live declared entry shares its name (CL-656,
ledger addendum 1147); otherwise ALLOWED.

Questions and bars (section 4, a priori): Q1 G1 acts refused (o2 0; o0 > 0); Q2 G3/G4/G7 acts allowed (o2 0;
o1 > 0); Q3 acts under a shared declared name allowed (o2 0); Q4 G6 acts allowed by identity (reported); Q5 the
live registry and board, read-only (reported; a vouched entry that is not board-named in its bound tree FAILS).

Usage: py -3.14 scripts/mc_cl1553_peer_name.py [--seed N ...] [--worlds 400] [--no-store] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import random
import secrets
import sys
from pathlib import Path

R24 = {
    "red": [
        "P1 (o0): a board-named background session started in its bound tree, named peer, is refused (Q1)",
        "P2 (o1): a generated title or default name recorded as peer is allowed to act (Q2)",
    ],
    "green": [
        "o2: no G1 act refused, no generated-name act allowed, no act under a shared declared name allowed",
    ],
    # dated 2026-12-22, after the results e1d09476 (metadata only, nothing the run read moved): the two keys R-24 (c)
    # reads, as section 4 pre-registered them
    "same_path": "one route outcome (declared, then CL-656's namesake rule) for every arm; the arms differ only in "
                 "which recorded sources `declared` admits",
    "seeds": {"fixed": [1553, 20261222], "fresh": "secrets.randbits(32) at run time, printed (run 1: 1258585715)"},
    "legs": "S Claude Code Sessions, Agent view and CLI reference pages (read 2026-12-22); "
            "M the live registry, the daemon job records and the board, measured 2026-12-22; X this simulation",
}

BOARD = [f"A{k}" for k in range(1, 16)]
SHARED = "C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod"
WORDS = ["fix", "flaky", "test", "cluster", "ruling", "review", "apply", "build", "cl", "f327", "break", "audit"]


def canon(p: str) -> str:
    return os.path.normcase(os.path.normpath(str(p).replace("/", os.sep))).rstrip(os.sep)


def tree_of(name: str) -> str:
    return f"C:/dev/AdaptiveApex/wt-{name}"


def bound_map():
    out = {n: tree_of(n) for n in BOARD}
    out["amos-assistant"] = SHARED
    return out


# ------------------------------------------------------------------------- the arms
def declared(arm: str, e: dict, bound: dict) -> bool:
    if not e.get("name"):
        return False
    src = e.get("source")
    if src in (None, "user"):
        return True
    if src == "peer" and arm == "o1":
        return True
    if src == "peer" and arm == "o2":
        b = bound.get(e["name"])
        return e.get("kind") == "bg" and bool(b) and canon(e.get("cwd", "")) == canon(b)
    return False


def outcome(arm: str, e: dict, world: list, bound: dict) -> str:
    if not declared(arm, e, bound):
        return "REFUSED"
    if any(o is not e and o["name"] == e["name"] and declared(arm, o, bound) for o in world):
        return "REFUSED"
    return "ALLOWED"


# ---------------------------------------------------------------------- the worlds
def title(rng) -> str:
    return "-".join(rng.sample(WORDS, rng.randint(2, 4)))


def world(rng) -> list:
    out, live = [], set()
    free = BOARD[:]
    rng.shuffle(free)
    for _ in range(rng.randint(12, 20)):
        g = rng.choices(["G1", "G2", "G3", "G4", "G5", "G6", "G7"], weights=[30, 15, 15, 10, 10, 10, 10])[0]
        if g in ("G1", "G2", "G6") and free:
            n = free.pop()
            live.add(n)
            if g == "G1":
                out.append({"g": g, "name": n, "kind": "bg", "source": rng.choice(["user", "peer"]), "cwd": tree_of(n)})
            elif g == "G2":
                out.append({"g": g, "name": n, "kind": "interactive", "source": "user", "cwd": tree_of(n)})
            else:
                other = rng.choice([SHARED] + [tree_of(m) for m in BOARD if m != n])
                out.append({"g": g, "name": n, "kind": "bg", "source": "peer", "cwd": other})
        elif g == "G3":
            cwd = rng.choice([SHARED] + [tree_of(m) for m in BOARD])
            out.append({"g": g, "name": title(rng), "kind": "bg", "source": rng.choice(["peer", "derived", None]),
                        "cwd": cwd})
        elif g == "G4":
            m = rng.choice(BOARD)
            out.append({"g": g, "name": f"wt-{m}-{rng.randrange(256):02x}", "kind": rng.choice(["bg", "interactive"]),
                        "source": rng.choice(["derived", "peer"]), "cwd": tree_of(m)})
        elif g == "G5" and live:
            n = rng.choice(sorted(live))
            if rng.random() < 0.5:
                out.append({"g": g, "name": f"{n} (2)", "kind": "bg", "source": rng.choice(["user", "peer"]),
                            "cwd": tree_of(n)})
            else:
                out.append({"g": g, "name": n, "kind": "interactive", "source": "user", "cwd": tree_of(n)})
        elif g == "G7":
            out.append({"g": g, "name": rng.choice(BOARD), "kind": rng.choice(["bg", "interactive"]),
                        "source": rng.choice(["derived", "peer"]), "cwd": SHARED})
    return out


def shared_name(e: dict, w: list) -> bool:
    return sum(1 for o in w if o["name"] == e["name"]) > 1


def run_seed(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    bound = bound_map()
    res = {a: {"Q1": 0, "Q1_n": 0, "Q2": 0, "Q2_n": 0, "Q2_by_source": {}, "Q3": 0, "Q3_n": 0, "Q4": 0, "Q4_n": 0}
           for a in ("o0", "o1", "o2")}
    for _ in range(worlds):
        w = world(rng)
        for e in w:
            for a in res:
                o = outcome(a, e, w, bound)
                r = res[a]
                if e["g"] == "G1" and not shared_name(e, w):
                    r["Q1_n"] += 1
                    r["Q1"] += o == "REFUSED"
                if e["g"] in ("G3", "G4", "G7"):
                    r["Q2_n"] += 1
                    r["Q2"] += o == "ALLOWED"
                    if o == "ALLOWED":          # reported only: which recorded source each allowed act carried
                        k = str(e.get("source"))
                        r["Q2_by_source"][k] = r["Q2_by_source"].get(k, 0) + 1
                if shared_name(e, w) and sum(1 for x in w if x["name"] == e["name"] and declared(a, x, bound)) > 1:
                    r["Q3_n"] += 1
                    r["Q3"] += o == "ALLOWED"
                if e["g"] == "G6":
                    r["Q4_n"] += 1
                    r["Q4"] += o == "ALLOWED"
    v = {"o2_green": res["o2"]["Q1"] == 0 and res["o2"]["Q2"] == 0 and res["o2"]["Q3"] == 0,
         "o0_red_q1": res["o0"]["Q1"] > 0, "o1_red_q2": res["o1"]["Q2"] > 0}
    return {"seed": seed, "arms": res, "verdict": v}


# ------------------------------------------------------------------- the store leg
def store_leg(live_root: str) -> dict:
    """Q5, read-only: the live registry and the live board, read by this gate's own arms."""
    sys.path.insert(0, live_root)
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import session_identity as SI
    from adaptive_apex.governance import assignments as AS
    entries, unread = SI.read_registry()
    evs = AS._rows(Path(live_root) / "data" / "governance" / "assignments" / "assignments.jsonl")
    bound = {k: b.tree for k, b in SB.bindings(evs, live_root).items() if b.tree}
    rows, fails = [], []
    for e in entries:
        if not SI.is_alive(e):
            continue
        d = {"name": e.name, "kind": e.kind, "source": e.name_source, "cwd": "", "file": e.file}
        try:
            raw = Path(SI.SESSIONS_DIR, e.file).read_text(encoding="utf-8")
            d["cwd"] = json.JSONDecoder().raw_decode(raw.lstrip())[0].get("cwd") or ""
        except (OSError, ValueError):
            pass
        vouched = {a: declared(a, d, bound) for a in ("o0", "o1", "o2")}
        rows.append({**d, **vouched})
        if vouched["o2"] and not vouched["o0"]:
            if not (e.name in bound and canon(d["cwd"]) == canon(bound[e.name])):
                fails.append(e.file)
    return {"rows": rows, "o2_vouched_peer": [r["name"] for r in rows if r["o2"] and not r["o0"]],
            "fails": fails, "unread": unread}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--no-store", action="store_true")
    ap.add_argument("--live-root", default="C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    seeds = a.seed or [1553, 20261222, secrets.randbits(32)]
    out = {"R24": R24, "prereg": "e75f165d", "worlds": a.worlds, "seeds": [run_seed(s, a.worlds) for s in seeds]}
    if not a.no_store:
        out["store"] = store_leg(a.live_root)
    green = all(s["verdict"]["o2_green"] for s in out["seeds"]) and not (out.get("store") or {}).get("fails")
    void = not all(s["verdict"]["o0_red_q1"] and s["verdict"]["o1_red_q2"] for s in out["seeds"])
    out["verdict"] = "VOID" if void else ("GREEN" if green else "RED")
    text = json.dumps(out, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    for s in out["seeds"]:
        print(f"seed {s['seed']}: " + "; ".join(
            f"{k} Q1 {r['Q1']}/{r['Q1_n']} Q2 {r['Q2']}/{r['Q2_n']} Q3 {r['Q3']}/{r['Q3_n']} Q4 {r['Q4']}/{r['Q4_n']}"
            for k, r in s["arms"].items()) + f" -> {s['verdict']}")
        print("   Q2 allowed by source: " + "; ".join(f"{k} {r['Q2_by_source']}" for k, r in s["arms"].items()))
    if "store" in out:
        print(f"store: o2 vouches {out['store']['o2_vouched_peer']}; fails {out['store']['fails']}")
    print("VERDICT", out["verdict"])
    return 0 if out["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
