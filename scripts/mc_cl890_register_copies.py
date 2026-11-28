r"""MC gate for F238 / CL-890: which copy of the register may decide a hand, when the two can disagree.

    py -3.14 scripts/mc_cl890_register_copies.py [--worlds 400] [--seed N] [--rate 0.15]

PRE-REGISTERED 2026-11-20, before the first run (session A15, wt-A15; research/R-CL890-register-copies.md):
  Worlds: 4-10 clusters of 1-3 fault rows, every row disposed (so only its Status cell decides), in a random
  build order, all in one approved batch. Each row has a TRUE state (open with p 0.5) and starts with both copies
  reading it. Then, per row, at most one of four events, each with the world's own rate drawn from 0-0.15:
    residue    the working copy is put back to the row's OLD, opposite cell (a crash-recovery restore, CL-292's
               case): the committed copy is right;
    in_flight  the truth has just changed and only the working copy has it (a cell edit before its commit):
               the working copy is right;
    door       the row exists in the working copy only (a door row before its commit): the working copy is right;
    dropped    the row is missing from the working copy (a restore of an older file): the committed copy is right.
  Three readers pick the next cluster with the shipped `dispatcher.pick_next`:
    WC     the working copy alone (the code at 74aece14, the plant);
    HEAD   the committed copy alone (the alternative the differential weighed);
    BUILT  the shipped `fold_clusters.register_copies` over the two planted copies, `open_either`, and
           `pick_next(disputed=...)`, as `dispatcher.read_world` composes them.
  GATED:
    G1  BUILT hands no phantom: a picked cluster has a truly open row, in every world: 0 phantom hands;
    G2  BUILT reads no truly open cluster done: 0;
    G3  BUILT names every planted disagreement and nothing else: named rows == planted rows, in every world;
    G4  the plant fires: WC hands a phantom in at least one world (RED);
    G5  no-op where the copies agree: in every world with no event, BUILT's pick == WC's pick.
  REPORTED, not gated: HEAD's phantom hands (it is wrong on in_flight and door), and BUILT's price: worlds where
  it hands nothing, or a later cluster, while a disputed cluster was truly open.
ADDED AFTER THE FIRST RUN, and said so (2026-11-20, same session): at rates 0-0.15 only 33 of 800 worlds had no
event, so G5 stood on few worlds and the price was read at a rate far above the measured one (one disputed row
of 923 on 2026-11-19, none on 2026-11-20). `--rate` sets the top of the range; the gate also runs at 0.01. No
gate, world rule or reader was changed, and the first run's figures are kept in the note.
No clock is read; a world is determined by (seed, index, rate). Exit 0 when G1-G5 hold, 1 when one fails (named).
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                   # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D            # noqa: E402

FC = D._tools_module("fold_clusters")

R24 = {
    "red": ["WC: the working copy alone decides the hand (dispatcher.read_world at 74aece14): G4 counts its "
            "phantom hands, > 0"],
    "green": ["BUILT: shipped fold_clusters.register_copies + dispatcher.pick_next(disputed=...), unpatched"],
    "same_path": "fold_clusters.register_copies / status_reads_open; dispatcher.pick_next",
    "seeds": {"fixed": [890, 891], "fresh": "--seed"},
}
EVENTS = ("residue", "in_flight", "door", "dropped")


def _index(cells: dict):
    return SimpleNamespace(issuances=tuple(
        SimpleNamespace(prefix="CL", local=k, is_active=True, cell=lambda name, s=v: s) for k, v in cells.items()))


def _cell(is_open: bool) -> str:
    return "OPEN" if is_open else "FIXED 2026-10-16 (commit 8020622)"


def world(seed: int, idx: int, rate: float = 0.15) -> dict:
    rng = random.Random(seed * 1_000_003 + idx)
    rates = {e: rng.uniform(0.0, rate) for e in EVENTS}
    clusters, truth, wc, head, planted = [], {}, {}, {}, {}
    rid = 100
    for n in range(rng.randint(4, 10)):
        rows = []
        for _ in range(rng.randint(1, 3)):
            rid += 1
            r = str(rid)
            rows.append(r)
            truth[r] = rng.random() < 0.5
            wc[r] = head[r] = _cell(truth[r])
            for e in EVENTS:
                if rng.random() < rates[e]:
                    planted[r] = e
                    if e == "residue":
                        wc[r] = _cell(not truth[r])
                    elif e == "in_flight":
                        head[r] = _cell(not truth[r])
                    elif e == "door":
                        del head[r]
                    else:
                        del wc[r]
                    break
        clusters.append(SimpleNamespace(key=f"F{n:02d}", rows=tuple(rows)))
    rng.shuffle(clusters)
    return {"clusters": clusters, "truth": truth, "wc": wc, "head": head, "planted": planted}


def _pick(w: dict, open_rows: set, disputed: dict):
    keys = [c.key for c in w["clusters"]]
    finished = {c.key for c in w["clusters"] if all(r not in open_rows for r in c.rows)} - set(disputed)
    batch = D.Batch("B-MC", "2026-11-20", tuple(keys), "yes", D.BATCH_WRITER)
    waves = [[k] for k in keys if k not in finished]
    return D.pick_next(batch, waves, blocked={}, finished=finished, held={}, known=set(keys),
                       disputed=disputed), finished


def read(w: dict, reader: str):
    disp = {r: "FOLDED" for r in w["truth"]}
    if reader == "BUILT":
        copies = FC.register_copies(_index(w["wc"]), _index(w["head"]), commit="0" * 40, disposition=disp)
        pick, finished = _pick(w, set(copies.open_either), copies.by_cluster(w["clusters"]))
        return pick, finished, set(copies.disputed)
    cells = w["wc"] if reader == "WC" else w["head"]
    pick, finished = _pick(w, {r for r, v in cells.items() if v == "OPEN"}, {})
    return pick, finished, set()


def score(w: dict, reader: str) -> dict:
    pick, finished, named = read(w, reader)
    by_key = {c.key: c for c in w["clusters"]}
    truly_open = {k for k, c in by_key.items() if any(w["truth"][r] for r in c.rows)}
    return {"pick": pick.cluster,
            "phantom": int(pick.cluster is not None and pick.cluster not in truly_open),
            "false_done": len(finished & truly_open),
            "named": named,
            "held_open": int(any(k in truly_open and why.startswith(D.DISPUTED) for k, why in pick.skipped))}


def run(worlds: int, seeds, rate: float = 0.15) -> dict:
    t = {r: {"phantom": 0, "false_done": 0} for r in ("WC", "HEAD", "BUILT")}
    out = {"worlds": 0, "with_event": 0, "g3_bad": 0, "g5_bad": 0, "held_open": 0, "t": t}
    for seed in seeds:
        for i in range(worlds):
            w = world(seed, i, rate)
            s = {r: score(w, r) for r in t}
            out["worlds"] += 1
            out["with_event"] += bool(w["planted"])
            for r in t:
                t[r]["phantom"] += s[r]["phantom"]
                t[r]["false_done"] += s[r]["false_done"]
            out["g3_bad"] += s["BUILT"]["named"] != set(w["planted"])
            out["g5_bad"] += (not w["planted"]) and s["BUILT"]["pick"] != s["WC"]["pick"]
            out["held_open"] += s["BUILT"]["held_open"]
    return out


def verdicts(o: dict) -> dict:
    t = o["t"]
    return {"G1 BUILT hands no phantom": t["BUILT"]["phantom"] == 0,
            "G2 BUILT reads no truly open cluster done": t["BUILT"]["false_done"] == 0,
            "G3 BUILT names every planted disagreement and nothing else": o["g3_bad"] == 0,
            "G4 the plant fires (WC hands a phantom)": t["WC"]["phantom"] > 0,
            "G5 no-op where the copies agree": o["g5_bad"] == 0}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--worlds", type=int, default=400)
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--rate", type=float, default=0.15, help="top of each event's per-row rate range")
    a = ap.parse_args(argv)
    seeds = a.seed or R24["seeds"]["fixed"]
    o = run(a.worlds, seeds, a.rate)
    print(f"seeds {seeds}, rate 0-{a.rate}, worlds {a.worlds} each: {o['worlds']} worlds, {o['with_event']} with a disagreement")
    for r, v in o["t"].items():
        print(f"  {r:5s} phantom hands {v['phantom']:4d}   truly open clusters read done {v['false_done']:4d}")
    print(f"  BUILT's price: {o['held_open']} world(s) where a truly open cluster was held as disputed")
    bad = 0
    for name, ok in verdicts(o).items():
        print(f"  {'ok ' if ok else 'RED'} {name}")
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
