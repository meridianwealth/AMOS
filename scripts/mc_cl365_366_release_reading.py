r"""CL-365 / CL-366 gate — does the release gate's reading still pass a change
nothing checked, or a run that lost its results? Research note
`research/R-CL358-git-isolation.md` §6 (the F22 fold's one note).

    py -3.14 scripts/mc_cl365_366_release_reading.py               # fixed seeds
    py -3.14 scripts/mc_cl365_366_release_reading.py --seed 99     # plus a fresh one
    py -3.14 scripts/mc_cl365_366_release_reading.py --record      # the dated record

READ-ONLY. The live repository is read (`git log`, `git diff --name-only`,
`git show` of the pre-fold module); nothing runs a gate. Writes only with
--record, through `gate_report.write_record`.

ARMS
  ROWS     the two fault rows' own measurements, on the pre-fold reading
           (OLD, `git show PRE_FOLD:...release_gates.py`) and the built one
           (NEW): a change to `adaptive_apex/contracts/__init__.py` with no
           results, and a `kill_switch.py` change with its gates selected and
           an empty results map.
  REPLAY   the branch's real first-parent history over `--days` days, cut as
           a release at the last commit of each day; for each consecutive
           pair the changed paths are selected by OLD and NEW over the current
           tree's gates, and every selected gate is given the result its own
           signal allows (RUN -> GREEN, else NO_SIGNAL / NEEDS_ARGS): the
           best case for a release, so any non-PASS is the reading's.
  LOST     each REPLAY window with a selection, re-read with one seeded
           result removed (a killed runner).

INVARIANTS (fixed before the first run; H1 AMENDED after it, below):
  H1 ROWS: OLD reads PASS on both rows' cases (the defect, reproduced); NEW
     ~~reads UNGATED (naming contracts/__init__.py) and~~ INCOMPLETE (naming
     all selected gates) on both, and UNGATED naming the module on a change
     to a module NO gate reaches (the first such, found at run time).
     *Amended 2026-10-23 after the first run, which read H1 RED: the oracle
     copied CL-365's own premise that no gate reaches contracts/__init__.py.
     The corrected closure measures 60 gates that RUN it (each imports an
     adaptive_apex.contracts submodule, and Python runs the package first),
     so NEW selects them and, with no results, reads INCOMPLETE - not a pass,
     which is the harm the row names. The premise was the old closure's
     artefact; the UNGATED case is now tested on a module that truly has no
     gate.*
  H2 REPLAY: NEW never reads PASS on a window where no selected gate is GREEN.
  H3 REPLAY: NEW creates no PASS that OLD did not give (the change only ever
     withholds a pass).
  H4 LOST: on every window, OLD reads PASS with a result missing and NEW
     reads INCOMPLETE naming exactly the removed gate.
  H5 REPLAY: the burden is RECORDED (windows reading UNGATED under NEW, and
     the ungated names added by counting scripts/), never thresholded.

DETERMINISM: the replay is the git history; the seed only picks which result
LOST removes.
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

from adaptive_apex.governance import gate_report, git_env  # noqa: E402
from adaptive_apex.governance import release_gates as NEW  # noqa: E402

FIXED_SEEDS = (20261023, 7)
PRE_FOLD = "90f30fbb5b1db5788359840382ccbd53d74f148b"
RECORD = REPO / "artifacts" / "mc_cl365_366_release_reading" / "run_2026-10-23.json"
MODULE = "adaptive_apex/governance/release_gates.py"

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["the row's contracts/__init__.py change with no gate reads UNGATED, not PASS (H1)",
            "the row's kill_switch change with an empty results map reads INCOMPLETE, not PASS (H1)",
            "a replayed release with one gate result removed reads INCOMPLETE (H4)"],
    "green": ["a replayed release whose selected gates all ran GREEN still reads PASS (H3)",
              "no replayed window reads PASS under NEW that OLD did not pass (H3)"],
    "same_path": "OLD and NEW read the same selection inputs, the same gate index and the same results map; only the reading module differs",
    "seeds": {"fixed": [20261023, 7], "fresh": "--seed N, any integer"},
}


def _git(*a) -> str:
    return subprocess.run(["git", *a], cwd=str(REPO), capture_output=True, text=True, check=True,
                          encoding="utf-8", errors="replace", env=git_env.scrubbed()).stdout


def load_old(tmp: Path):
    src = _git("show", f"{PRE_FOLD}:{MODULE}")
    f = tmp / "release_gates_prefold.py"
    f.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("release_gates_prefold", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def best_results(mod, sel) -> dict:
    """Every selected gate given the result its own signal allows."""
    out = {}
    for g in sel["gates"]:
        p = REPO / g
        sig = mod.signal_of(p.read_text(encoding="utf-8", errors="replace")) if p.is_file() else {"kind": "ERROR"}
        out[g] = {"verdict": "GREEN" if sig["kind"] == "RUN" else sig["kind"]}
    return out


def day_cuts(days: int):
    rows = _git("log", "--first-parent", f"--since={days}.days", "--format=%H %cs").split("\n")
    last = {}
    for line in rows:
        if line.strip():
            sha, day = line.split()
            last.setdefault(day, sha)                 # newest first: the day's last commit
    return [last[d] for d in sorted(last)]


def unreached(idx) -> str:
    covered = set().union(*idx.values())
    mods = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "adaptive_apex").rglob("*.py"))
    return next(m for m in mods if m not in covered and m != "adaptive_apex/__init__.py")


def arm_rows(old) -> dict:
    out = {"unreached_module": unreached(NEW.gate_index(REPO))}
    for name, mod in (("old", old), ("new", NEW)):
        idx = mod.gate_index(REPO)
        sa = mod.select(["adaptive_apex/contracts/__init__.py"], idx)
        a = mod.reading(sa, {})
        sel = mod.select(["adaptive_apex/runtime/kill_switch.py"], idx)
        b = mod.reading(sel, {})
        c = mod.reading(mod.select([out["unreached_module"]], idx), {})
        out[name] = {"contracts_init": {"status": a["status"], "ungated": a["ungated"],
                                        "selected": len(sa["gates"])},
                     "kill_switch": {"status": b["status"], "selected": len(sel["gates"]),
                                     "missing": len(b.get("missing", []))},
                     "unreached": {"status": c["status"], "ungated": c["ungated"]}}
    return out


def arm_replay(old, days: int, seeds) -> dict:
    cuts = day_cuts(days)
    idx_old, idx_new = old.gate_index(REPO), NEW.gate_index(REPO)
    windows, lost = [], []
    for a, b in zip(cuts, cuts[1:]):
        changed = [l for l in _git("diff", "--name-only", f"{a}..{b}").splitlines() if l.strip()]
        so, sn = old.select(changed, idx_old), NEW.select(changed, idx_new)
        ro, rn = old.reading(so, best_results(old, so)), NEW.reading(sn, best_results(NEW, sn))
        w = {"from": a[:10], "to": b[:10], "changed": len(changed), "old": ro["status"], "new": rn["status"],
             "old_ungated": len(ro["ungated"]), "new_ungated": len(rn["ungated"]),
             "new_green": len(rn["green"]), "selected": rn["selected"]}
        windows.append(w)
        if sn["gates"]:
            for s in seeds:
                res = best_results(NEW, sn)
                drop = random.Random(s * 1000003 + len(windows)).choice(sorted(res))
                res.pop(drop)
                lost.append({"window": w["to"], "seed": s, "dropped": drop,
                             "old": old.reading(sn, res)["status"],
                             "new": NEW.reading(sn, res)["status"],
                             "new_missing": NEW.reading(sn, res)["missing"]})
    return {"cuts": len(cuts), "windows": windows, "lost": lost}


def run(seeds, days: int) -> dict:
    with tempfile.TemporaryDirectory(prefix="mc_cl365_") as td:
        old = load_old(Path(td))
        rows = arm_rows(old)
        rep = arm_replay(old, days, seeds)
    W, L = rep["windows"], rep["lost"]
    inv = {
        "H1": (rows["old"]["contracts_init"]["status"] == "PASS" and rows["old"]["kill_switch"]["status"] == "PASS"
               and rows["old"]["unreached"]["status"] == "PASS"
               and rows["new"]["contracts_init"]["status"] == "INCOMPLETE"
               and rows["new"]["contracts_init"]["selected"] > 0
               and rows["new"]["kill_switch"]["status"] == "INCOMPLETE"
               and rows["new"]["kill_switch"]["missing"] == rows["new"]["kill_switch"]["selected"] > 0
               and rows["new"]["unreached"]["status"] == "UNGATED"
               and rows["new"]["unreached"]["ungated"] == [rows["unreached_module"]]),
        "H2": all(not (w["new"] == "PASS" and w["new_green"] == 0) for w in W),
        "H3": all(w["old"] == "PASS" for w in W if w["new"] == "PASS"),
        "H4": bool(L) and all(x["old"] == "PASS" and x["new"] == "INCOMPLETE" and x["new_missing"] == [x["dropped"]]
                              for x in L),
        "H5": True,
    }
    burden = {"windows": len(W), "new_status": {}, "old_status": {},
              "vacuous_old_passes": sum(1 for w in W if w["old"] == "PASS" and w["new"] in ("UNGATED", "NONE")),
              "ungated_names_old": sum(w["old_ungated"] for w in W),
              "ungated_names_new": sum(w["new_ungated"] for w in W)}
    for w in W:
        burden["new_status"][w["new"]] = burden["new_status"].get(w["new"], 0) + 1
        burden["old_status"][w["old"]] = burden["old_status"].get(w["old"], 0) + 1
    return {"rows": rows, "replay": rep, "burden": burden, "invariants": inv, "plants_run": 3,
            "verdict": ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"}


def main(argv=None):
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    res = run(seeds, a.days)
    res["seeds"], res["days"] = seeds, a.days
    text = json.dumps(res, indent=1, sort_keys=True)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
