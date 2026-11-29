r"""CL-452 gate — is a hand-off report ever recorded under a key the close
cannot find, and does the refusal name the key that was meant?
Research note `research/R-CL452-handoff-key.md`.

    py -3.14 scripts/mc_cl452_handoff_key.py               # fixed seeds
    py -3.14 scripts/mc_cl452_handoff_key.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_cl452_handoff_key.py --record      # the dated record

Writes only with --record, through `gate_report.write_record`. Reads the live
board (`tools/fold_clusters.py`) and the live hand-off record, read-only; every
write goes to a temporary ledger.

WORLDS (per seed, WORLDS of them): a true key drawn from the live board, and a
key the assistant might type for it, one of
  FULL    the full key (must be recorded)
  SHORT   the part before the first hyphen, `F75` (must be refused)
  NUMBER  the key with an assignment's `#n` (must be refused)
  TYPO    one character of the slug deleted or replaced (must be refused,
          unless the typo lands on another board key, which is then FULL)
The PLANT is the PRE-FOLD `record_handoff`, loaded from git at PRE_FOLD; the
TWIN is this tree's. Same ledger, same keys, same report.

INVARIANTS (fixed before the first run):
  K1 the plant records at least one key the close cannot find (the harm).
  K2 the twin records 0 such keys and refuses 0 full keys.
  K3 for every SHORT and NUMBER world the refusal names the true key.
  K4 for TYPO worlds the refusal names the true key in at least 95%
     (a priori: one edit of a key of 20 or more characters keeps a difflib
     ratio above 0.9, far above the 0.6 cutoff).
  K5 the live record's orphans are named, each with exactly one nearest key
     that is on the board.

DETERMINISM: seeded draws; the board and the record are read once.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

FIXED_SEEDS = (20261029, 7)
WORLDS = 400
PRE_FOLD = "f111f46e0"
RECORD = REPO / "artifacts" / "mc_cl452_handoff_key" / "run_2026-10-29.json"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["the pre-fold writer records a report under a key the close cannot find (K1)"],
    "green": ["the build records every full key and no other (K2)",
              "a short or numbered key's refusal names the true key (K3)",
              "a mistyped key's refusal names the true key (K4)",
              "the live record's orphans are named with their full keys (K5)"],
    "same_path": "plant and twin get the same temporary ledger, keys and report; only record_handoff differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _old_assignments():
    full = subprocess.run(["git", "-C", str(REPO), "rev-parse", PRE_FOLD], capture_output=True,
                          text=True, check=True).stdout.strip()
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{full}:adaptive_apex/governance/assignments.py"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    spec = importlib.util.spec_from_loader("adaptive_apex.governance.assignments_prefold", loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "adaptive_apex.governance"
    mod.__file__ = str(REPO / "adaptive_apex" / "governance" / "assignments.py")   # its REPO anchor
    sys.modules[spec.name] = mod
    exec(compile(src, f"<{full[:8]}:assignments.py>", "exec"), mod.__dict__)
    return mod, full


def _typo(key, rng):
    i = rng.randrange(key.index("-") + 1, len(key))
    if rng.random() < 0.5:
        return key[:i] + key[i + 1:]
    c = rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    return key[:i] + c + key[i + 1:]


def evaluate(seed, board, AS, OLD):
    rng = random.Random(seed)
    keys = sorted(board)
    sections = {s: "none" for s in AS.SECTIONS}
    tally = {k: {"worlds": 0, "plant_recorded": 0, "twin_recorded": 0, "named_true": 0}
             for k in ("FULL", "SHORT", "NUMBER", "TYPO")}
    with tempfile.TemporaryDirectory(prefix="cl452_") as d:
        for w in range(WORLDS):
            true = rng.choice(keys)
            kind = rng.choice(("FULL", "SHORT", "NUMBER", "TYPO"))
            typed = {"FULL": true, "SHORT": true.split("-", 1)[0],
                     "NUMBER": f"{true}#{rng.randint(2, 9)}", "TYPO": _typo(true, rng)}[kind]
            if kind == "TYPO" and typed in board:
                kind = "FULL"
            t = tally[kind]
            t["worlds"] += 1
            root_p, root_t = Path(d, f"p{w}"), Path(d, f"t{w}")
            OLD.record_handoff(typed, "s1", on="2026-10-29", by="g", sections=sections, root=root_p)
            t["plant_recorded"] += any(r["cluster"] == typed for r in OLD.handoffs(root_p))
            try:
                AS.record_handoff(typed, "s1", on="2026-10-29", by="g", sections=sections,
                                  root=root_t, board=board)
                t["twin_recorded"] += 1
            except AS.AssignmentRefused as exc:
                t["named_true"] += true in str(exc)
    bad = ("SHORT", "NUMBER", "TYPO")
    inv = {
        "K1": sum(tally[k]["plant_recorded"] for k in bad) >= 1,
        "K2": sum(tally[k]["twin_recorded"] for k in bad) == 0
              and tally["FULL"]["twin_recorded"] == tally["FULL"]["worlds"],
        "K3": all(tally[k]["named_true"] == tally[k]["worlds"] for k in ("SHORT", "NUMBER")),
        "K4": tally["TYPO"]["named_true"] >= 0.95 * tally["TYPO"]["worlds"],
    }
    return {"seed": seed, "tally": tally, "invariants": inv}


def main(argv=None):
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    from adaptive_apex.governance import assignments as AS
    OLD, full = _old_assignments()
    board = AS._board_keys()
    orphans = AS.orphan_handoffs(board=board)
    k5 = bool(orphans) and all(len(o["nearest"]) == 1 and o["nearest"][0] in board for o in orphans)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    runs = [evaluate(s, board, AS, OLD) for s in seeds]
    green = k5 and all(all(r["invariants"].values()) for r in runs)
    text = json.dumps({"gate": "mc_cl452_handoff_key", "r24": R24, "pre_fold": full,
                       "board_keys": len(board), "live_orphans": orphans, "K5": k5,
                       "verdict": "GREEN" if green else "RED", "runs": runs},
                      indent=2, sort_keys=True)
    print(text)
    if a.record:
        from adaptive_apex.governance import gate_report
        print(gate_report.write_record(text, RECORD))
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
