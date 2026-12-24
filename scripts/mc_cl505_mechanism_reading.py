r"""THE PRE-REGISTERED GATE for CL-505 (F27): a cluster's mechanism is read
against the rows a window is handed. Research and the adoption rule, fixed
before this first ran: `research/R-CL505-cluster-mechanism-reading.md` §0.

Planted worlds are cluster HISTORIES: a formation, joins, folds and, rarely,
a rewrite of the mechanism text. The oracle replays the history: the mechanism
describes the rows held when it was last written, and the reading follows from
which of those are still open. The live arm (I5) re-derives every cluster's
founding rows from `tools/fold_clusters.py`'s own git history and compares them
with the map.

This gate does NOT import the door: no script but the door's own gate may
(`tests/test_fault_intake.py`, HC-39d). The same worlds are built through the
real `fault_intake` code, with I4 and its plant P5, in
`tests/test_cl505_mechanism_reading.py`.

    py -3.14 scripts/mc_cl505_mechanism_reading.py [--run-on 2026-11-04]
        [--worlds 300] [--skip-live] [--out PATH]
"""
from __future__ import annotations

import argparse
import ast
import dataclasses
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

R24 = {
    "red": [
        "P1 ROWS-AS-FOUNDING: the mechanism read as describing every row (I1)",
        "P2 FOUNDING-ROWS-ONLY: the view prints only the founding rows (I2)",
        "P3 OVERCLAIM: the first draft's 'it describes none of the open work' (I3)",
        "P4 STATUS-QUO VIEW: the pre-fold printer, the mechanism alone (I2)",
        "P6 FOUNDED-ON-ALL-ROWS: the live map with founded_on set to every "
        "row (I5)",
    ],
    "green": [
        "the shipped mechanism_reading / mechanism_lines: I1-I3 on both fixed "
        "seeds and the fresh one, I5 on the live map, I6 hermetic",
    ],
    "same_path": (
        "each plant replaces ONE of (reading, lines) for its run and is judged "
        "on the same worlds by the same oracle; the oracle reads the world's "
        "history, never fold_clusters"),
    "seeds": {"fixed": [11, 505], "fresh": "the run day"},
}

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


def build(w):
    """The world's cluster as its history leaves it: `founded_on` is what the
    door and a rewriter write, proved against the real door in the test file."""
    _, described = oracle(w["history"], w["live"])
    return FC.Cluster(key=f"F{w['n'] + 1}-WORLD", mechanism="m",
                      rows=tuple(w["ids"]), files=("scripts/x.py",), tier=3,
                      founded_on=tuple(described))


# --------------------------------------------------------------- plants

def _with_founded(c, f):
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


PLANTS = {"P1": ("reading", p1_reading_), "P2": ("lines", p2_lines),
          "P3": ("lines", p3_lines), "P4": ("lines", p4_lines)}


def run_worlds(seed, n, reading=None, lines=None):
    reading = reading or FC.mechanism_reading
    lines = lines or FC.mechanism_lines
    rng = random.Random(seed)
    off = {"I1": 0, "I2": 0, "I3": 0}
    words = {}
    real_fault = FC.row_fault
    try:
        for i in range(n):
            w = world(rng, i)
            FC.row_fault = lambda r, index=None, _f=w["faults"]: _f.get(r)
            c = build(w)
            truth, _ = oracle(w["history"], w["live"])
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
    return {"worlds": n, "off": off, "truth_words": words}


# --------------------------------------------------------------- the live arm

def _git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True,
                          check=True).stdout.decode("utf-8", "replace")


def _advance(state, key, rows, mech):
    """One commit's step of the founding replay (CL-1668). A formation or a
    mechanism rewrite founds the cluster on the rows it then holds. Otherwise
    a founder that LEFT the cluster (a move-out: F85's CL-286, F360's CL-1524)
    leaves the founding set too, and where every founder has left the set is
    re-pointed to the rows that remain (the map's rule, e.g. F85's note:
    'founded_on re-pointed to CL-711, the first remaining row'; any non-empty
    prefix of them is accepted by `live_compare`). A join never widens it."""
    s = state.get(key)
    if s is None or s[1] != mech:
        state[key] = (rows, mech)
        return
    kept = tuple(r for r in s[0] if r in rows)
    if kept != s[0]:
        state[key] = (kept or rows, mech)


def history_founding():
    """Each cluster's founding rows replayed from git: its rows at its
    formation commit, or at the last commit that rewrote its mechanism text
    (whitespace aside), less any founder that later left the cluster
    (`_advance`). Written here, from git."""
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
            _advance(state, key, rows, mech)
    return {k: v[0] for k, v in state.items()}, len(log)


def live_compare(clusters, founding, live, reading):
    """I5 over one map. The door writes one row at a time, so a draft that
    forms a cluster and joins a second row in ONE commit leaves `founded_on`
    a non-empty PREFIX of the rows that commit shows (F133's shape): that is
    finer than git can see, never a disagreement. Anything else is one,
    including a `founded_on` that still names a founder which has left the
    cluster: `history_founding` drops it (CL-1668)."""
    mismatch, oracle_stale = {}, []
    for c in clusters:
        hist = founding.get(c.key)
        if hist is None:
            continue
        f = tuple(c.founded_on)
        if not f or hist[:len(f)] != f:
            mismatch[c.key] = [list(f), list(hist)]
            continue
        if any(r in live for r in c.rows) and not any(r in live for r in f):
            oracle_stale.append(c.key)
    tool_stale = sorted(c.key for c in clusters
                        if reading(c, live)["reading"] == "WRITTEN_FOR_FOLDED")
    return {"founded_on_mismatch": mismatch,
            "written_for_folded_oracle": sorted(oracle_stale),
            "written_for_folded_tool": tool_stale,
            "I5": not mismatch and sorted(oracle_stale) == tool_stale}


def run_live():
    try:
        founding, commits = history_founding()
    except (OSError, subprocess.CalledProcessError) as e:
        return {"UNMEASURED": f"no repository history: {e}"}
    live = FC.open_rows()
    clusters = list(FC.CLUSTERS)
    with FC.one_read():
        out = live_compare(clusters, founding, live, FC.mechanism_reading)
        # P6, I5's own plant: a map whose founded_on is the whole of `rows`
        # on every cluster that has grown (the reading P1 assumes)
        planted = [dataclasses.replace(c, founded_on=tuple(c.rows))
                   for c in clusters]
        p6 = live_compare(planted, founding, live, FC.mechanism_reading)
        # the door's finer grain must NOT read as a disagreement
        grown = [c for c in clusters if len(founding.get(c.key, ())) > 1]
        finer = [dataclasses.replace(c, founded_on=founding[c.key][:1])
                 if c in grown else c for c in clusters]
        fine = live_compare(finer, founding, live, FC.mechanism_reading)
    out.update({"commits": commits, "clusters": len(clusters),
                "not_in_history": [c.key for c in clusters
                                   if c.key not in founding],
                "P6_red": not p6["I5"],
                "P6_mismatches": len(p6["founded_on_mismatch"]),
                "prefix_accepted": not fine["founded_on_mismatch"]})
    return out


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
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
        red = any(r["off"].values())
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
            green = (green and live["I5"] and live["P6_red"]
                     and live["prefix_accepted"])
            print(f"live: {live['clusters']} clusters over {live['commits']} commits; "
                  f"mismatch {len(live['founded_on_mismatch'])}, not in history "
                  f"{live['not_in_history']}; written-for-folded tool "
                  f"{len(live['written_for_folded_tool'])} oracle "
                  f"{len(live['written_for_folded_oracle'])}; I5 {live['I5']}; "
                  f"P6 RED {live['P6_red']} ({live['P6_mismatches']} clusters); "
                  f"door prefix accepted {live['prefix_accepted']}")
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
