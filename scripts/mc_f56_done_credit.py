"""Monte Carlo / break-test gate for F56-DONE-CREDITED-TO-ANY-COMMIT, CL-160
(research/R-F56-done-credit.md).

`done_index` verified a BUILT claim when ANY surviving commit touched ANY file
it names on or after its date. On a file several sessions commit daily that is
satisfied by somebody else's work - measured on CL-160's own row, credited to a
WIP snapshot that predates the build and does not contain it.

THE PLANTED LEG builds throwaway git repos, one per world, whose truth is known
by construction, and grades the same synthetic register row twice:

  pre-F56   the reader with both F56 mechanisms switched off (`_never_held`
            answers False, no first-day tie is looked for) - the rule as it
            stood after F21
  F56       `done_index.verify_item` as shipped

Each world is one shape the estate has PRODUCED (see the research note §1):

  CLEAN_LINKED            build commit names the row; truth committed
  CLEAN_UNTIED            build commit names nothing; truth committed
  PEER_SHARED_NEW_UNTRACKED  CL-160's logged shape: a peer commits the shared
                          file the same day, the build's new module is untracked
  SNAPSHOT_BEFORE_BUILD   a WIP snapshot of the shared file precedes the build,
                          whose new module stays untracked (346b10c's shape)
  SNAPSHOT_CONTAINS       a WIP snapshot that DOES hold every file; committed
  PEER_FIRST_SAME_DAY     a peer's commit and the build's linked commit on one
                          day - committed, and the credit must be the build's
  NEW_FILE_NEXT_DAY       peer on day D, the linked build on D+1; committed
  REVERTED                CL-101 regression world: built, reverted same day
  SHARED_DIRTY_COMMITTED  built and linked; a peer later leaves the shared file
                          dirty - committed (the rejected dirty-refusal's twin)

Three worlds are DECLARED RESIDUALS, measured and never counted as errors,
each with the property the design promises instead of a correct verdict:

  SHARED_ONLY_UNCOMMITTED  the claim names only a shared file, the build sits
                          dirty, a peer committed the file the same day. No
                          file-level reader can tell. F56 promises the credit's
                          basis reads TOUCH - visible, never LINKED.
  PEER_BODY_ADDENDUM      the same, and a peer's commit BODY names the claim's
                          addendum ("NOT in this commit: addenda 898, 899, 900"), as
                          `9440a34`'s does. F56 promises it never reads LINKED.
  PEER_UNTRACKED_CITED    the claim's FILES line cites a peer's untracked
                          module. F56 refuses (UNCOMMITTED, the peer file named)
                          - the conservative direction, a reader can see why.

Truth is two-part: does the verdict say the claimed work is committed, and
when it is credited, is the credited commit the build's.

THE REAL LEG grades the live registers both ways and requires that every
verdict which MOVED moved for one of the two stated reasons: a named file no
commit holds (to UNCOMMITTED / NOT-VERIFIED), or the credit moved to a
first-day commit whose subject names the claim. Anything else moving is a
regression this gate reports.

Exit 0 iff F56 makes no error on any non-residual planted world, each residual
holds its promised property, the real leg moved nothing for any other reason,
and every plant below reads RED.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import done_index as di            # noqa: E402

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-pre-f56: both F56 mechanisms off (the post-F21 touch rule) -> RED (CL-160's worlds read BUILT-AND-VERIFIED)",
            "--plant-body-link: the tie read from the whole commit message -> RED (a peer's 'NOT in this commit: addendum N' reads as a tie)",
            "--plant-dirty-refusal: refuse whenever a named file is dirty (the rule station 1 rejected) -> RED (committed builds refused)"],
    "green": ["the unplanted run: zero F56 errors on every non-residual world, both residuals hold their stated property, the real leg moves nothing for an unstated reason; exit 0"],
    "same_path": "plant and twin grade the identical throwaway repository through the one verify_item",
    "seeds": {"fixed": [20261009], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_f56_done_credit.json")

DAY = "2026-01-10"
ITEM, SEQ, ADD = "CR-PLANT", "Z01", 900

WORLDS = ("CLEAN_LINKED", "CLEAN_UNTIED", "PEER_SHARED_NEW_UNTRACKED",
          "SNAPSHOT_BEFORE_BUILD", "SNAPSHOT_CONTAINS", "PEER_FIRST_SAME_DAY",
          "NEW_FILE_NEXT_DAY", "REVERTED", "SHARED_DIRTY_COMMITTED")
RESIDUALS = ("SHARED_ONLY_UNCOMMITTED", "PEER_BODY_ADDENDUM",
             "PEER_UNTRACKED_CITED")


class _Row:
    """The four attributes `verify_item` reads, without the vault."""

    def __init__(self, status, files, seq=SEQ):
        self.qualified, self.register, self.line = ITEM, "planted.md", 1
        self.shape_ok = True
        self._cells = {"Seq": seq, "ID": ITEM, "Status": status,
                       "Verified by": " ".join(f"`{f}`" for f in files)}
        self.cells = tuple(self._cells.values())
        self.text = " ".join(self.cells)

    def cell(self, name):
        return self._cells.get(name, "")


def _g(repo, *args, date=None, check=True):
    env = git_env.scrubbed()
    if date:
        env["GIT_AUTHOR_DATE"] = env["GIT_COMMITTER_DATE"] = date
    return subprocess.run(["git", *args], cwd=repo, env=env, text=True,
                          capture_output=True, check=check).stdout.strip()


SHARED0 = "# shared module\ndef shared_base():\n    return 1\n"
BUILD = "\ndef build_{k}_feature(x):\n    total = x * {k} + 7\n    return total\n"
PEER = "\ndef peer_{k}_helper(y):\n    acc = y - {k}\n    return acc\n"
NEW = "# new module\ndef new_{k}_entry(z):\n    value = z + {k}\n    return value\n"


def _commit(repo, msg, when, *paths):
    _g(repo, "add", *paths)
    _g(repo, "commit", "-qm", msg, date=when)
    return _g(repo, "rev-parse", "--short=7", "HEAD")


def _world(root, k, world, rng):
    """Build one repo. Returns (repo, files named, truth_committed, build sha)."""
    repo = os.path.join(root, f"w{k}")
    os.makedirs(os.path.join(repo, "scripts"))
    _g(repo, "init", "-q")
    _g(repo, "config", "user.email", "mc@f56")
    _g(repo, "config", "user.name", "mc")
    sh, nw, pn = "scripts/shared_mod.py", "scripts/new_mod.py", "scripts/peer_new.py"
    p = lambda rel: os.path.join(repo, rel)                       # noqa: E731
    open(p(sh), "w").write(SHARED0)
    _commit(repo, "base", "2026-01-09T12:00:00", sh)
    linked = f"{SEQ} {ITEM} built (addendum {ADD})"
    hh = lambda h: f"{DAY}T{h:02d}:{rng.randint(0, 59):02d}:00"   # noqa: E731
    files, truth, build = (sh, nw), True, None

    def add_build_to_shared():
        open(p(sh), "a").write(BUILD.format(k=k))

    def add_peer_to_shared():
        open(p(sh), "a").write(PEER.format(k=k))

    def write_new():
        open(p(nw), "w").write(NEW.format(k=k))

    if world == "CLEAN_LINKED":
        add_build_to_shared(); write_new()
        build = _commit(repo, linked, hh(15), sh, nw)
    elif world == "CLEAN_UNTIED":
        add_build_to_shared(); write_new()
        build = _commit(repo, "misc tidy", hh(15), sh, nw)
    elif world == "PEER_SHARED_NEW_UNTRACKED":
        add_peer_to_shared()
        _commit(repo, "F99 PEER-WORK (CL-999, addendum 901)", hh(9), sh)
        add_build_to_shared(); write_new()                       # never committed
        truth = False
    elif world == "SNAPSHOT_BEFORE_BUILD":
        add_peer_to_shared()
        _commit(repo, "WIP: epitaxy pre-switch", hh(11), sh)
        add_build_to_shared(); write_new()
        truth = False
    elif world == "SNAPSHOT_CONTAINS":
        add_build_to_shared(); write_new()
        build = _commit(repo, "WIP: epitaxy pre-switch", hh(11), sh, nw)
    elif world == "PEER_FIRST_SAME_DAY":
        add_peer_to_shared()
        _commit(repo, "F99 PEER-WORK (CL-999, addendum 901)", hh(9), sh)
        add_build_to_shared(); write_new()
        build = _commit(repo, linked, hh(15), sh, nw)
    elif world == "NEW_FILE_NEXT_DAY":
        add_peer_to_shared()
        _commit(repo, "F99 PEER-WORK (CL-999, addendum 901)", hh(9), sh)
        add_build_to_shared(); write_new()
        build = _commit(repo, linked, "2026-01-11T15:00:00", sh, nw)
    elif world == "REVERTED":
        add_build_to_shared(); write_new()
        _commit(repo, linked, hh(15), sh, nw)
        _g(repo, "revert", "--no-edit", "HEAD", date=f"{DAY}T23:59:00")
        truth = False
    elif world == "PEER_BODY_ADDENDUM":
        files = (sh,)
        add_peer_to_shared()
        _g(repo, "add", sh)
        _g(repo, "commit", "-qm", "F99 PEER-WORK (CL-999, addendum 901)",
           "-m", f"NOT in this commit: addenda {ADD - 2}, {ADD - 1}, {ADD} "
                 f"travel without their evidence.", date=hh(9))
        add_build_to_shared()
        truth = False
    elif world == "SHARED_DIRTY_COMMITTED":
        add_build_to_shared(); write_new()
        build = _commit(repo, linked, hh(15), sh, nw)
        add_peer_to_shared()                                     # a peer, uncommitted
    elif world == "SHARED_ONLY_UNCOMMITTED":
        files = (sh,)
        add_peer_to_shared()
        _commit(repo, "F99 PEER-WORK (CL-999, addendum 901)", hh(9), sh)
        add_build_to_shared()
        truth = False
    elif world == "PEER_UNTRACKED_CITED":
        files = (sh, nw, pn)
        add_build_to_shared(); write_new()
        build = _commit(repo, linked, hh(15), sh, nw)
        open(p(pn), "w").write(PEER.format(k=k))                 # a peer's, untracked
    return repo, files, truth, build


def _status():
    return f"BUILT {DAY} (addendum {ADD})"


class _Mode:
    """Switch the F56 mechanisms for one grading, restoring afterwards."""

    def __init__(self, plant):
        self.plant = plant

    def __enter__(self):
        self.saved = (di._never_held, di._subject_ties, di._subject)
        if self.plant == "pre-f56":
            di._never_held = lambda rel, rev: False
            di._subject_ties = lambda commit, tokens, addenda: False
        elif self.plant == "body-link":
            di._subject = lambda commit: di._git("log", "-1", "--format=%B",
                                                 commit)
        return self

    def __exit__(self, *exc):
        di._never_held, di._subject_ties, di._subject = self.saved


def _grade(repo, files, plant):
    saved = di.REPO_ROOT
    di.REPO_ROOT = Path(repo)
    di._clear_caches()
    try:
        row = _Row(_status(), files)
        with _Mode(plant):
            v = di.verify_item(row, ledger="")
            if plant == "dirty-refusal" and v.state == di.BUILT_AND_VERIFIED \
                    and di._dirty() & set(files):
                v = di.DoneVerdict(v.item, di.CLAIMED_UNCOMMITTED, v.claimed_on,
                                   v.addenda, v.files, None, "dirty", v.register,
                                   v.line, declared=v.declared)
        return v
    finally:
        di.REPO_ROOT = saved
        di._clear_caches()


def _resolve_local(tok):
    """Planted repos are outside the code roots. Resolve a name verbatim, and
    ONLY if it is a file on disk - the real resolver's own contract, so a
    deleted file drops out of the claim here exactly as it does live."""
    return tok if (di.REPO_ROOT / tok).is_file() else None


def leg_planted(seed, per_world, plant):
    rng = random.Random(seed)
    root = tempfile.mkdtemp(prefix="mc_f56_")
    saved_resolve = di._resolve
    di._resolve = _resolve_local
    tally = {w: {"n": 0, "pre_wrong": 0, "f56_wrong": 0, "f56_states": {},
                 "f56_basis": {}, "residual": w in RESIDUALS,
                 "property_held": 0} for w in WORLDS + RESIDUALS}
    try:
        order = [w for w in WORLDS + RESIDUALS for _ in range(per_world)]
        rng.shuffle(order)
        for k, world in enumerate(order, 1):
            repo, files, truth, build = _world(root, k, world, rng)
            pre = _grade(repo, files, "pre-f56")
            new = _grade(repo, files, plant)
            t = tally[world]
            t["n"] += 1

            def wrong(v):
                said = v.state == di.BUILT_AND_VERIFIED
                if said != truth:
                    return True
                return bool(said and build and v.commit != build)

            t["pre_wrong"] += wrong(pre)
            t["f56_wrong"] += wrong(new)
            t["f56_states"][new.state] = t["f56_states"].get(new.state, 0) + 1
            t["f56_basis"][new.basis or "-"] = t["f56_basis"].get(new.basis or "-", 0) + 1
            if world == "SHARED_ONLY_UNCOMMITTED":
                t["property_held"] += (new.basis == di.BASIS_TOUCH
                                       or new.state != di.BUILT_AND_VERIFIED)
            elif world == "PEER_UNTRACKED_CITED":
                t["property_held"] += (new.state == di.CLAIMED_UNCOMMITTED
                                       and "peer_new.py" in new.why)
            elif world == "PEER_BODY_ADDENDUM":
                t["property_held"] += new.basis != di.BASIS_LINKED
    finally:
        di._resolve = saved_resolve
        shutil.rmtree(root, ignore_errors=True)
    errors = sum(t["f56_wrong"] for w, t in tally.items() if not t["residual"])
    pre_errors = sum(t["pre_wrong"] for w, t in tally.items() if not t["residual"])
    residual_ok = all(t["property_held"] == t["n"]
                      for w, t in tally.items() if t["residual"])
    body_ok = tally["PEER_BODY_ADDENDUM"]["property_held"] == \
        tally["PEER_BODY_ADDENDUM"]["n"]
    return {"per_world": tally, "pre_f56_errors": pre_errors,
            "f56_errors": errors, "residuals_hold": residual_ok,
            "body_tie_refused": body_ok}


def leg_real():
    """The live registers graded both ways; what moved, and why."""
    from adaptive_apex.governance.citation_check import ledger_text
    from adaptive_apex.governance.id_registry import build_index
    # ONE reading of the register, graded both ways: peers write rows while
    # this runs, and two separate builds disagreed on which rows exist.
    text = ledger_text()
    rows = [i for i in build_index().issuances if i.cells]
    di._clear_caches()
    with _Mode("pre-f56"):
        before = {(i.qualified, i.line): di.verify_item(i, text) for i in rows}
    di._clear_caches()
    after = {(i.qualified, i.line): di.verify_item(i, text) for i in rows}
    moved, unexplained = [], []
    for key, a in after.items():
        b = before[key]
        if (a.state, a.commit) == (b.state, b.commit):
            continue
        why = None
        if b.state == di.BUILT_AND_VERIFIED and a.state in (
                di.CLAIMED_UNCOMMITTED, di.CLAIMED_NOT_VERIFIED) \
                and "held by NO commit" in a.why:
            why = "never-held named file"
        elif a.state == b.state == di.BUILT_AND_VERIFIED \
                and a.basis == di.BASIS_LINKED:
            why = "credit moved to a first-day commit naming the claim"
        row = {"item": a.item, "line": a.line, "before": [b.state, b.commit],
               "after": [a.state, a.commit, a.basis], "reason": why}
        (moved if why else unexplained).append(row)
    basis = {}
    for v in after.values():
        if v.state == di.BUILT_AND_VERIFIED:
            basis[v.basis] = basis.get(v.basis, 0) + 1
    return {"rows": len(after), "moved": moved, "unexplained": unexplained,
            "verified_by_basis": basis}


def run(seed, per_world, plant=None, real=True):
    out = {"seed": seed, "per_world": per_world, "plant": plant,
           "planted": leg_planted(seed, per_world, plant)}
    if real and plant is None:
        out["real"] = leg_real()
    p = out["planted"]
    ok = (p["f56_errors"] == 0 and p["residuals_hold"] and p["body_tie_refused"]
          and (not real or plant is not None or not out["real"]["unexplained"]))
    out["verdict"] = "GREEN" if ok else "RED"
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=R24["seeds"]["fixed"][0])
    ap.add_argument("--per-world", type=int, default=3)
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--plant-pre-f56", action="store_true")
    ap.add_argument("--plant-body-link", action="store_true")
    ap.add_argument("--plant-dirty-refusal", action="store_true")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    plant = ("pre-f56" if a.plant_pre_f56 else "body-link" if a.plant_body_link
             else "dirty-refusal" if a.plant_dirty_refusal else None)
    if plant:
        res = run(a.seed, a.per_world, plant, real=False)
        print(f"PLANT {plant}: {res['verdict']} "
              f"(f56 errors {res['planted']['f56_errors']}, residuals hold "
              f"{res['planted']['residuals_hold']}, body tie refused "
              f"{res['planted']['body_tie_refused']})")
        return 0 if res["verdict"] == "RED" else 1     # a plant MUST read RED
    res = run(a.seed, a.per_world, None, real=not a.no_real)
    plants = {}
    for name in ("pre-f56", "body-link", "dirty-refusal"):
        plants[name] = run(a.seed, a.per_world, name, real=False)["verdict"]
    res["plants"] = plants
    all_red = all(v == "RED" for v in plants.values())
    if res["verdict"] == "GREEN" and not all_red:
        res["verdict"] = "RED"
    p = res["planted"]
    n_worlds = sum(t["n"] for t in p["per_world"].values())
    print(f"F56 DONE-CREDIT GATE: {res['verdict']} - {n_worlds} planted worlds "
          f"({len(WORLDS)} kinds + {len(RESIDUALS)} declared residuals); "
          f"pre-F56 errors {p['pre_f56_errors']}, F56 errors {p['f56_errors']}; "
          f"residuals hold {p['residuals_hold']}; "
          f"{sum(v == 'RED' for v in plants.values())} of {len(plants)} plants RED")
    for w, t in p["per_world"].items():
        print(f"  {w:27s} n={t['n']} pre_wrong={t['pre_wrong']} "
              f"f56_wrong={t['f56_wrong']} states={t['f56_states']} "
              f"basis={t['f56_basis']}" + ("  [residual]" if t["residual"] else ""))
    if "real" in res:
        r = res["real"]
        print(f"  REAL: {r['rows']} rows; moved {len(r['moved'])} "
              f"(every one for a stated reason), unexplained "
              f"{len(r['unexplained'])}; verified by basis {r['verified_by_basis']}")
        for m in r["moved"] + r["unexplained"]:
            print(f"    {m['item']:28s} {m['before']} -> {m['after']}  {m['reason']}")
    if a.write:
        os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
        with open(os.path.join(REPO, OUT), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, sort_keys=True, default=str)
        print("written:", OUT)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
