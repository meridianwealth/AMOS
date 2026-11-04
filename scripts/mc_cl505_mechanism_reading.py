r"""THE PRE-REGISTERED GATE for CL-505 (F27): a cluster's mechanism is read
against the rows a window is handed. Research and the adoption rule, fixed
before this first ran: `research/R-CL505-cluster-mechanism-reading.md` §0.

Planted worlds are cluster HISTORIES: a formation, joins, folds and, rarely,
a rewrite of the mechanism text. They are built through the REAL door code
(`fault_intake.add_cluster`, `add_to_cluster`) on a minimal source. The oracle
replays the history: the mechanism describes the rows held when it was last
written, and the reading follows from which of those are still open. The live
arm (I5) re-derives every cluster's founding rows from `tools/fold_clusters.py`'s
own git history and compares them with the map.

    py -3.14 scripts/mc_cl505_mechanism_reading.py [--run-on 2026-11-04]
        [--worlds 300] [--skip-live] [--out PATH]
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

import tools.fold_clusters as FC                         # noqa: E402
from adaptive_apex.governance import fault_intake as FI   # noqa: E402

R24 = {
    "red": [
        "P1 ROWS-AS-FOUNDING: the mechanism read as describing every row (I1)",
        "P2 FOUNDING-ROWS-ONLY: the view prints only the founding rows (I2)",
        "P3 OVERCLAIM: the first draft's 'it describes none of the open work' (I3)",
        "P4 STATUS-QUO VIEW: the pre-fold printer, the mechanism alone (I2)",
        "P5 JOIN-MOVES-FOUNDING: a join that moves founded_on (I4)",
    ],
    "green": [
        "the shipped mechanism_reading / mechanism_lines over worlds built by "
        "the shipped door: I1-I4 on both fixed seeds and the fresh one, I5 on "
        "the live map, I6 hermetic",
    ],
    "same_path": (
        "each plant replaces ONE of (reading, lines) for its run and is judged "
        "on the same worlds by the same oracle; the oracle reads the world's "
        "history, never fold_clusters"),
    "seeds": {"fixed": [11, 505], "fresh": "the run day"},
}

EMPTY_SRC = "CLUSTERS = (\n)\n"
OLD_HEAD = "it describes none of the open work below"     # P3's claim


# --------------------------------------------------------------- the oracle

def oracle(history, live):
    """The reading a history implies. `history` is a list of events:
    ("form", rows) / ("join", r) / ("rewrite",). The mechanism describes the
    rows held at its last writing."""
    rows, described = [], ()
    for ev in history:
        if ev[0] == "form":
            rows = list(ev[1])
            described = tuple(rows)
        elif ev[0] == "join":
            rows.append(ev[1])
        elif ev[0] == "rewrite":
            described = tuple(rows)
    opened = [r for r in rows if r in live]
    if not opened:
        return "NO_OPEN_ROWS", described
    if any(r in live for r in described):
        return "DESCRIBES_OPEN", described
    return "WRITTEN_FOR_FOLDED", described


# --------------------------------------------------------------- the worlds

def world(rng, n):
    """One cluster history, with ids local to the world."""
    k0 = rng.randint(1, 4)
    ids = [str(1000 + i) for i in range(k0 + rng.randint(0, 8))]
    hist = [("form", tuple(ids[:k0]))]
    for r in ids[k0:]:
        hist.append(("join", r))
        if rng.random() < 0.05:
            hist.append(("rewrite",))
    p = rng.choice((0.0, 0.3, 0.6, 0.9, 1.0))
    live = {r for r in ids if rng.random() >= p}
    return {"n": n, "history": hist, "live": live, "ids": ids,
            "faults": {r: f"fault text of {r}" for r in ids}}


def build_through_door(w):
    """The world's cluster as the door writes it; a rewrite sets founded_on to
    the rows held then (the writer's duty the dataclass comment states)."""
    key = f"F{w['n'] + 1}-WORLD"
    src = EMPTY_SRC
    for ev in w["history"]:
        if ev[0] == "form":
            src = FI.add_cluster(src, {"key": key, "mechanism": "m",
                                       "files": ["scripts/x.py"], "tier": 3},
                                 ev[1][0])
            for r in ev[1][1:]:
                src = FI.add_to_cluster(src, key, r)
            # a multi-row formation: the founding set is the whole first set
            src = _set_founded(src, key, FI._cluster_rows(src)[key])
        elif ev[0] == "join":
            before = FI._cluster_founded(src)[key]
            src = FI.add_to_cluster(src, key, ev[1])
            assert FI._cluster_founded(src)[key] == before    # I4
        elif ev[0] == "rewrite":
            src = _set_founded(src, key, FI._cluster_rows(src)[key])
    rows = FI._cluster_rows(src)[key]
    founded = FI._cluster_founded(src)[key]
    return FC.Cluster(key=key, mechanism="m", rows=tuple(rows),
                      files=("scripts/x.py",), tier=3, founded_on=tuple(founded))


def _set_founded(src, key, rows):
    tree = ast.parse(src)
    for call in ast.walk(tree):
        if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "Cluster":
            kw = {k.arg: k for k in call.keywords}
            if ast.literal_eval(kw["key"].value) != key:
                continue
            lines = src.split("\n")
            node = kw["founded_on"].value
            li = node.lineno - 1
            lit = "(" + ", ".join(f'"{r}"' for r in rows) + ("," if len(rows) == 1 else "") + ")"
            lines[li] = lines[li][:node.col_offset] + lit + lines[li][node.end_col_offset:]
            return "\n".join(lines)
    raise AssertionError("no founded_on")


# --------------------------------------------------------------- plants

def _with_founded(c, f):
    import dataclasses
    return dataclasses.replace(c, founded_on=tuple(f))


def p1_reading_(c, live=None, index=None):
    return FC.mechanism_reading(_with_founded(c, c.rows), live, index)


def p2_lines(c, live=None, index=None, width=0):
    return [l for l in FC.mechanism_lines(c, live, index, width)
            if "[joined later]" not in l]


def p3_lines(c, live=None, index=None, width=0):
    out = FC.mechanism_lines(c, live, index, width)
    if out and "ALL FOLDED" in out[0]:
        out[0] = out[0].split(": whether")[0] + ": " + OLD_HEAD + ": " + c.mechanism
    return out


def p4_lines(c, live=None, index=None, width=0):
    return [f"mechanism: {c.mechanism}"]


def p5_door(src, key, local):
    """A door whose join also moves founded_on, past its own readback."""
    out = _REAL_JOIN(src, key, local)
    return _set_founded(out, key, FI._cluster_rows(out)[key])


_REAL_JOIN = FI.add_to_cluster

PLANTS = {"P1": ("reading", p1_reading_), "P2": ("lines", p2_lines),
          "P3": ("lines", p3_lines), "P4": ("lines", p4_lines),
          "P5": ("door", p5_door)}


def run_worlds(seed, n, reading=None, lines=None, door=None):
    reading = reading or FC.mechanism_reading
    lines = lines or FC.mechanism_lines
    rng = random.Random(seed)
    off = {"I1": 0, "I2": 0, "I3": 0, "I4": 0}
    words = {}
    real_fault = FC.row_fault
    if door is not None:
        FI.add_to_cluster = door
    try:
        for i in range(n):
            w = world(rng, i)
            FC.row_fault = lambda r, index=None, _f=w["faults"]: _f.get(r)
            try:
                c = build_through_door(w)
            except AssertionError:
                off["I4"] += 1
                continue
            truth, described = oracle(w["history"], w["live"])
            if tuple(c.founded_on) != described:
                off["I4"] += 1
            got = reading(c, w["live"])
            words[truth] = words.get(truth, 0) + 1
            if got["reading"] != truth:
                off["I1"] += 1
            ls = lines(c, w["live"])
            opened = [r for r in c.rows if r in w["live"]]
            if any(not any(l.strip().startswith(f"CL-{r}") and w["faults"][r] in l
                           for l in ls) for r in opened):
                off["I2"] += 1
            if truth == "WRITTEN_FOR_FOLDED":
                head = ls[0].lower()
                if ("describes none" in head or "does not describe" in head
                        or ("describes the open" in head and "unknown" not in head)):
                    off["I3"] += 1
    finally:
        FC.row_fault = real_fault
        FI.add_to_cluster = _REAL_JOIN
    return {"worlds": n, "off": off, "truth_words": words}


# --------------------------------------------------------------- the live arm

def _git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True,
                          check=True).stdout.decode("utf-8", "replace")


def history_founding():
    """Each cluster's rows at its formation commit, or at the last commit that
    rewrote its mechanism text (whitespace aside). Written here, from git."""
    log = [l.split() for l in _git("log", "--reverse", "--format=%H", "HEAD", "--",
                                   "tools/fold_clusters.py").split("\n") if l.strip()]
    state = {}
    for (sha,) in log:
        try:
            tree = ast.parse(_git("show", f"{sha}:tools/fold_clusters.py"))
        except (SyntaxError, subprocess.CalledProcessError):
            continue
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Cluster"):
                continue
            kw = {k.arg: k.value for k in node.keywords}
            try:
                key = ast.literal_eval(kw["key"])
                rows = tuple(ast.literal_eval(kw["rows"]))
                mech = " ".join(ast.literal_eval(kw["mechanism"]).split())
            except Exception:
                continue
            s = state.get(key)
            if s is None or s[1] != mech:
                state[key] = (rows, mech)
    return {k: v[0] for k, v in state.items()}, len(log)


def run_live():
    try:
        founding, commits = history_founding()
    except (OSError, subprocess.CalledProcessError) as e:
        return {"UNMEASURED": f"no repository history: {e}"}
    live = FC.open_rows()
    mismatch = {c.key: [list(c.founded_on), list(founding.get(c.key, ()))]
                for c in FC.CLUSTERS
                if c.key in founding and tuple(c.founded_on) != founding[c.key]}
    missing = [c.key for c in FC.CLUSTERS if c.key not in founding]
    oracle_stale = sorted(c.key for c in FC.CLUSTERS if c.key in founding
                          and any(r in live for r in c.rows)
                          and not any(r in live for r in founding[c.key]))
    with FC.one_read():
        tool_stale = sorted(c.key for c in FC.CLUSTERS
                            if FC.mechanism_reading(c, live)["reading"]
                            == "WRITTEN_FOR_FOLDED")
    return {"commits": commits, "clusters": len(FC.CLUSTERS),
            "founded_on_mismatch": mismatch, "not_in_history": missing,
            "written_for_folded_oracle": oracle_stale,
            "written_for_folded_tool": tool_stale,
            "I5": not mismatch and oracle_stale == tool_stale}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--skip-live", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    seeds = list(R24["seeds"]["fixed"])
    if a.run_on:
        seeds.append(int(a.run_on.replace("-", "")))
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    outside: list = []

    def _hook(event, args):
        if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
            mode = args[1] if len(args) > 1 else "r"
            flags = args[2] if len(args) > 2 else 0
            writing = (isinstance(mode, str) and any(ch in mode for ch in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT))
            if writing:
                p = os.path.normcase(os.path.realpath(os.fsdecode(args[0])))
                if not p.startswith(tmp_root):
                    outside.append(p)
    sys.addaudithook(_hook)
    out = {"gate": "mc_cl505_mechanism_reading", "seeds": seeds, "planted": {},
           "plants": {}}
    green = True
    for sd in seeds:
        r = run_worlds(sd, a.worlds)
        again = run_worlds(sd, 30) == run_worlds(sd, 30)
        out["planted"][str(sd)] = {"shipped": r, "deterministic": again}
        ok = not any(r["off"].values()) and again
        green = green and ok
        print(f"seed {sd}: {r}  deterministic {again}")
    for name, (slot, fn) in PLANTS.items():
        r = run_worlds(seeds[0], a.worlds, **{slot: fn})
        red = any(r["off"][k] for k in (("I4",) if slot == "door"
                                        else ("I1", "I2", "I3")))
        out["plants"][name] = {"red": red, **r}
        green = green and red
        print(f"plant {name}: {'RED' if red else 'NOT RED'} {r['off']}")
    if not a.skip_live:
        live = run_live()
        out["live"] = live
        if "UNMEASURED" in live:
            green = False
            print(f"live: {live}")
        else:
            green = green and live["I5"]
            print(f"live: {live['clusters']} clusters over {live['commits']} commits; "
                  f"mismatch {len(live['founded_on_mismatch'])}, not in history "
                  f"{live['not_in_history']}; written-for-folded tool "
                  f"{len(live['written_for_folded_tool'])} oracle "
                  f"{len(live['written_for_folded_oracle'])}; I5 {live['I5']}")
    out["I6_hermetic"] = not outside
    print(f"I6 hermetic: {out['I6_hermetic']}" + (f" {sorted(set(outside))[:5]}" if outside else ""))
    green = green and out["I6_hermetic"]
    out["verdict"] = (("GREEN" if green else "RED")
                      + f" - {len(seeds)} seed(s), {len(out['plants'])} plant(s) run")
    print(out["verdict"])
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(out, indent=2, sort_keys=True, default=str), a.out)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
