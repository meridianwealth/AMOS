r"""F91 / CL-400: the HEAD reading of a cluster's live store (pre-registration addendum 15).

    py -3.14 scripts/mc_cl400_live_store_head.py             # plants, mutants, live leg
    py -3.14 scripts/mc_cl400_live_store_head.py --out DIR   # also the record

Pre-registered in `artifacts/mc_f91_session_accountability/preregistration_addendum15.md`.
Its SHA-1 (`prereg_addendum15_sha1.txt`) was written before any code.

`handoff_check.files_at_head` used to read a live store as "not at HEAD", and
the CL-167 ruling took every live store out of git. A store that no HEAD can
carry made its cluster's T unpassable. The fix leaves such a store out of the
HEAD comparison only when three conditions hold: the estate's classifier says
it leaves git, git does not track it, and git ignores it. The store is then
NAMED.

The plants are an exhaustive matrix P1-P8, each planted in its own real
temporary git repository: its own `.git`, `GIT_*` scrubbed, and never the
live repository. Two mutants each drop one of the three conditions, and each
must be caught. The live leg reads this tree's own cluster table, and is
read-only. The T leg runs `verify` on a planted cluster.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import handoff_check as HC       # noqa: E402
from adaptive_apex.governance.git_env import scratch_env, scrubbed  # noqa: E402

PREREG = (REPO / "artifacts" / "mc_f91_session_accountability"
          / "preregistration_addendum15.md")
STORE = "data/loop_state/bg_data_gate.json"          # M, a ruled live store
FIXTURE = "data/plants/series/ZZZZ.csv"              # F, a fixture
WRITE_ONCE = "data/health/goal_contract.json"        # W, tracked by ruling
CODE = "adaptive_apex/planted_code.py"
R24 = {
    "red": ["P1 on HEAD's rule (b1557241's files_at_head): a ruled, ignored, untracked "
            "store reads differ",
            "mutant no_ignore_leg: must break P2", "mutant no_class_leg: must break P4 or P5"],
    "green": ["P1-P8 under the build, each as pre-registered",
              "the live leg: 7 ruled stores left out and named, 3 W files same"],
    "same_path": "files_at_head over the same planted repositories, one condition dropped "
                 "per mutant",
    "seeds": {"fixed": [0], "fresh": "none: the matrix is exhaustive, not sampled"},
}


def _g(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(repo), check=True, capture_output=True,
                   env=scratch_env(repo))


def plant(root: Path, *, ignore=(), track=(), modify=(), present=()) -> Path:
    """A real repository: `.gitignore` lists `ignore`; `track` is committed;
    `modify` is changed after the commit; `present` exists untracked."""
    repo = root / "r"
    repo.mkdir()
    _g(repo, "init", "-q")
    _g(repo, "config", "user.email", "plant@example.invalid")
    _g(repo, "config", "user.name", "plant")
    (repo / ".gitignore").write_text("".join(f"/{p}\n" for p in ignore), encoding="utf-8")
    for p in set(track) | set(present):
        (repo / p).parent.mkdir(parents=True, exist_ok=True)
        (repo / p).write_text("v1\n", encoding="utf-8")
    _g(repo, "add", ".gitignore", *track)
    _g(repo, "commit", "-q", "-m", "plant")
    for p in modify:
        (repo / p).write_text("v2\n", encoding="utf-8")
    return repo


def read(repo: Path, path: str) -> dict:
    out = []
    same, differ = HC.files_at_head([path], repo, out_of_git=out)
    return {"differ": path in differ, "named": path in out}


PLANTS = {
    "P1_store_ignored_untracked": (dict(ignore=[STORE], present=[STORE]), STORE,
                                   {"differ": False, "named": True}),
    "P2_store_not_ignored": (dict(present=[STORE]), STORE, {"differ": True, "named": False}),
    "P3_store_tracked_modified": (dict(track=[STORE], modify=[STORE]), STORE,
                                  {"differ": True, "named": False}),
    "P4_code_ignored_untracked": (dict(ignore=[CODE], present=[CODE]), CODE,
                                  {"differ": True, "named": False}),
    "P5_fixture_ignored_untracked": (dict(ignore=[FIXTURE], present=[FIXTURE]), FIXTURE,
                                     {"differ": True, "named": False}),
    "P6_write_once_tracked": (dict(track=[WRITE_ONCE]), WRITE_ONCE,
                              {"differ": False, "named": False}),
    "P7_store_absent": (dict(ignore=[STORE]), STORE, {"differ": False, "named": False}),
}


def run_plants() -> dict:
    out = {}
    for name, (kw, path, expect) in PLANTS.items():
        with tempfile.TemporaryDirectory() as td:
            got = read(plant(Path(td), **kw), path)
        out[name] = {"expect": expect, "got": got, "ok": got == expect}
    # P8: the ignore check fails fatally - read as NOT ignored, so it differs
    real = HC.git
    try:
        HC.git = lambda *a, **k: (subprocess.CompletedProcess(a, 128, "", "fatal")
                                  if a[0] == "check-ignore" else real(*a, **k))
        with tempfile.TemporaryDirectory() as td:
            got = read(plant(Path(td), ignore=[STORE], present=[STORE]), STORE)
    finally:
        HC.git = real
    out["P8_check_ignore_fatal"] = {"expect": {"differ": True, "named": False}, "got": got,
                                    "ok": got == {"differ": True, "named": False}}
    return out


def run_mutants() -> dict:
    caught = {}
    for name, attr in (("no_ignore_leg", "_ignored"), ("no_class_leg", "_leaves_git")):
        real = getattr(HC, attr)
        try:
            setattr(HC, attr, lambda *a, **k: True)
            caught[name] = sorted(k for k, v in run_plants().items() if not v["ok"])
        finally:
            setattr(HC, attr, real)
    return caught


def head_p1() -> dict:
    """P1 under HEAD's own rule, the pre-fold `files_at_head` read from git."""
    src = subprocess.run(["git", "show", "b1557241:adaptive_apex/governance/handoff_check.py"],
                         cwd=str(REPO), capture_output=True, text=True, encoding="utf-8",
                         check=True, env=scrubbed()).stdout
    ns: dict = {}
    start = src.index("def files_at_head(")
    end = src.index("\n\n\n", start)
    exec(compile(src[start:end], "b1557241:files_at_head", "exec"),
         {"git": HC.git, "Path": Path, "Sequence": list, "Tuple": tuple, "List": list,
          "REPO": REPO}, ns)
    with tempfile.TemporaryDirectory() as td:
        repo = plant(Path(td), ignore=[STORE], present=[STORE])
        same, differ = ns["files_at_head"]([STORE], repo)
    return {"differ": STORE in differ, "red_as_predicted": STORE in differ}


def live_leg() -> dict:
    files = sorted({str(f).replace("\\", "/") for c in HC.cluster_table().values()
                    for f in (getattr(c, "files", ()) or ())
                    if str(f).replace("\\", "/").startswith("data/")})
    out: list = []
    same, differ = HC.files_at_head(files, out_of_git=out)
    return {"files": len(files), "left_out": out, "differ": differ,
            "as_predicted": live_as_predicted(files, out, differ)}


def live_as_predicted(files, left_out, differ) -> bool:
    """The live leg's prediction as the INVARIANT the counts stood for: nothing differs, every file
    left out is a store the CL-167 ruling took out of git, and every such store present is left out.

    F74 / CL-832 (session A6, 2026-11-18): this was `len(out) == 7 and not differ and len(files) == 10`,
    a count of the LIVE cluster table on the day the gate was registered (R24 green, "7 ruled stores
    left out and named, 3 W files same"). The table moves as clusters open and close: at e1000271 it
    held 11 data files, 1 of them a ruled store left out, nothing differing, and the leg read RED while
    the invariant held."""
    from adaptive_apex.governance import live_stores as LS
    out = set(left_out)
    return (not differ and all(LS.leaves_git(f) for f in out)
            and all(f in out for f in files if LS.leaves_git(f) and (REPO / f).exists()))


def t_leg() -> dict:
    """`verify` on a planted cluster: one ruled store, one unchanged code file."""
    import adaptive_apex.governance.assignments as AS
    with tempfile.TemporaryDirectory() as td:
        repo = plant(Path(td), ignore=[STORE], present=[STORE], track=[CODE])
        asg = Path(td) / "asg"
        AS.hand("F99-PLANTED", "s1", by="p", on="2026-11-01", rows=["CL-901"], root=asg)
        AS.record_handoff("F99-PLANTED", "s1", on="2026-11-02", by="p",
                          sections={s: "none" for s in AS.SECTIONS}, root=asg)
        c = SimpleNamespace(key="F99-PLANTED", rows=("901",), files=(STORE, CODE))
        led = ("## Addendum 9001 — F99-PLANTED (2026-11-02)\n\nin a1b2c3d.\n\n**LEFTOVERS:**\n"
               "- x — `LIMIT — planted`\n\nRULINGS: none.\nFILES: none.\n")
        v = HC.verify("F99-PLANTED", root=asg, repo=repo, state=AS.load(asg),
                      clusters={"F99-PLANTED": c}, open_rows=set(), ledger=led,
                      handoff_rows=AS.handoffs(asg), known_cl=lambda i: True,
                      is_commit_f=lambda t: True, is_ancestor_f=lambda t: True,
                      tests_f=lambda ts: (True, "1 passed"),
                      select_f=lambda f, extra=(): ["tests/test_x.py"], head="h",
                      exists_f=lambda t: True, claims_f=lambda: [],
                      open_rows_f=lambda: {})
    ok, why = v["checks"]["T"]
    return {"T": [ok, why], "ok": ok and "not a reading at HEAD" not in why and STORE in why}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    for k in [k for k in os.environ if k.upper().startswith("GIT_")]:
        os.environ.pop(k)                    # the planted repos are found by cwd alone
    sha = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    p, m, h, live, t = run_plants(), run_mutants(), head_p1(), live_leg(), t_leg()
    verdict = ("GREEN" if all(v["ok"] for v in p.values()) and all(m.values())
               and h["red_as_predicted"] and live["as_predicted"] and t["ok"] else "RED")
    print(f"prereg addendum 15 sha1 {sha}")
    for k, v in p.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:32s} expect {v['expect']} got {v['got']}")
    for k, v in m.items():
        print(f"  mutant {k}: {'caught by ' + ', '.join(v) if v else 'NOT CAUGHT'}")
    print(f"  P1 on HEAD's rule: differ={h['differ']} (RED as predicted: {h['red_as_predicted']})")
    print(f"  live: {live['files']} data files, left out {live['left_out']}, differ {live['differ']}"
          f" -> {'as predicted' if live['as_predicted'] else 'NOT as predicted'}")
    print(f"  T leg: {t['T']} -> {'ok' if t['ok'] else 'BAD'}")
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_addendum15_sha1": sha, "plants": p, "mutants": m,
                                 "head_p1": h, "live": live, "t_leg": t, "verdict": verdict},
                                indent=1, default=str),
                     os.path.join(a.out, "run_gate_cl400.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
