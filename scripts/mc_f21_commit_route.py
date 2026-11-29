r"""F21 second fold (CL-238, CL-302): does the commit route with the new proofs
lose fewer committed lines and carry fewer unreviewed peer lines than the route
before it — and what does it cost in refusals?

    py -3.14 scripts/mc_f21_commit_route.py [--worlds 30] [--seeds 7 11 20261017]
        [--record artifacts/mc_f21_commit_route_2026-10-17/result.json]

THE WORLD (real git, a throwaway repository per world). Three sessions share
one working tree and one shared append-region file (`CLAUDE.md`, a member of
`commit_guard.PIN_REQUIRED`), over 14 actions drawn from a seeded stream:

  EDIT     a session inserts its own line (at the end with p 0.6, else at a
           random interior point). With p 0.3 it writes only its scratch blob
           and not the working tree (a session avoiding a file a peer holds) —
           the shape that left CL-238's stale copies.
  COMMIT   a session with uncommitted lines lands them: as a HEAD-plus-mine
           BLOB (p 0.6) or FROM THE WORKING TREE (p 0.4). A working-tree commit
           has a REVIEW moment (the dry run) and then a GAP in which, with
           p 0.4, a peer edits the file — b1aa9a2's shape.

Both routes run the same stream. OLD is `tools/safe_commit.py` as it stood at
81d65f1 (emulated here by passing no pin and skipping the guards: the plan's
own CAS and base checks still run). NEW is the route as built. A NEW refusal
is answered the way a session is told to answer it: a pin refusal re-runs the
dry run once (the new lines are then reviewed); a revert refusal rebuilds the
commit as a HEAD-plus-mine blob of the session's own lines.

MEASURED per world: LOST — lines some commit on the branch carried that the
final HEAD lacks (no session ever deletes on purpose, so every loss is a
revert); UNREVIEWED — peer lines that landed in a commit without having been
in the committer's dry run; STALE — HEAD lines the working tree lacks at the
end; REFUSED and FALSE REFUSALS — refusals of a commit that, landed as it was,
would have lost nothing and carried nothing unreviewed; the sync's states.
The rates p are CHOSEN A PRIORI (no store records how often a session writes
only a scratch blob); the shapes are the ones measured in the fault rows.

PLANTS that must go RED, each with its GREEN twin on the same path:
  old_loses       under OLD a stale working-tree commit LANDS the revert | twin: NEW refuses it
  pin_catches     NEW refuses a peer append after the dry run           | twin: unchanged file lands
  s2_catches      NEW refuses the text a commit replaced                | twin: --allow-revert lands
  sync_merges     NEW merges a blob commit into a tree holding a peer line | twin: OLD leaves it stale
  census_catches  NEW refuses a new undeclared writer                   | twin: write_record lands
DETERMINISM: seeded; commit and file times come from a simulated clock.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import commit_guard as CG  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from tools import safe_commit as TSC  # noqa: E402

R24 = {
    "red": ["old_loses: under the OLD route a stale working-tree commit lands a revert",
            "pin_catches: NEW refuses a peer append made after the dry run",
            "s2_catches: NEW refuses new text equal to what a commit replaced",
            "sync_merges: NEW merges a blob commit into a tree holding a peer's line",
            "census_catches: NEW refuses a new undeclared in-place writer"],
    "green": ["the same stale commit under NEW is refused, nothing lost",
              "the unchanged file after the dry run lands",
              "the same revert named with --allow-revert lands",
              "under OLD the same blob commit leaves the tree stale",
              "the same gate through gate_report.write_record lands"],
    "same_path": "each plant and twin run the real tools/safe_commit.py (or the "
                 "OLD route's plan and land) in one throwaway repository, differing "
                 "only by the route or by the one line",
    "seeds": {"fixed": [7, 11], "fresh": "--seeds with any new value (the run day)"},
}

FILE = "CLAUDE.md"
T0 = 1_790_000_000           # the simulated clock's origin (2026-09-21)
STEP = 60                    # seconds per action, far beyond S1's margin


def _rm(d):
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(d, onerror=onerr)


class World:
    def __init__(self):
        self.d = tempfile.mkdtemp(prefix="mc_f21_")
        self.clock = T0
        for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
                  ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
                  ("config", "commit.gpgsign", "false")):
            self.g(*a)
        self.write("# shared\n\nbase line\n")
        self.g("add", FILE)
        self.g("commit", "-q", "-m", "base")

    def env(self):
        t = f"@{self.clock} +0000"
        return {"GIT_COMMITTER_DATE": t, "GIT_AUTHOR_DATE": t}

    def g(self, *a):
        # CL-358: this World's init / config t / commit "base", run under an
        # inherited live GIT_DIR, was the 2026-10-22 writer (fb81af0)
        e = git_env.scrubbed(**self.env())
        # F118 / CL-627: the World's OWN git, retried on a held file (`git add CLAUDE.md` exited 128
        # under close load); the code under test (CG, SC, TSC) runs its own git, never through here
        return git_env.run_scratch(["git", *a], cwd=self.d, text=True,
                                   encoding="utf-8", env=e, check=True).stdout

    def read(self):
        return Path(self.d, FILE).read_text(encoding="utf-8")

    def write(self, text):
        p = Path(self.d, FILE)
        p.write_text(text, encoding="utf-8", newline="\n")
        os.utime(p, (self.clock, self.clock))

    def head_text(self):
        return self.g("show", f"HEAD:{FILE}")

    def tick(self):
        self.clock += STEP

    def run_tool(self, args, session):
        old = dict(os.environ)
        os.environ.update(self.env())
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                code = TSC.main(["--claims", os.path.join(self.d, ".git", "c.jsonl"),
                                 "--session", session, *args], repo=self.d)
        finally:
            os.environ.clear()
            os.environ.update(old)
        return code, buf.getvalue()

    def land_old(self, blob_text=None):
        """The route at 81d65f1: plan (CAS, base checks) and land, no guards."""
        old = dict(os.environ)
        os.environ.update(self.env())
        try:
            if blob_text is None:
                p = SC.plan(self.d, [FILE])
            else:
                f = os.path.join(self.d, ".git", "blob")
                Path(f).write_text(blob_text, encoding="utf-8", newline="\n")
                p = SC.plan(self.d, [], blobs={FILE: f}, base=self.g("rev-parse", "HEAD").strip())
            # the OLD plan had no revert evidence: drop those reasons only
            p.reasons = [r for r in p.reasons if "would REVERT" not in r or "since your base" in r]
            if p.reasons:
                return False
            SC.land(self.d, p, "old")
            SC.sync_index(self.d, [FILE])
            return True
        except SC.Refused:
            return False
        finally:
            os.environ.clear()
            os.environ.update(old)

    def close(self):
        _rm(self.d)


def insert(text, line, rng, at_end):
    ls = text.split("\n")
    body = ls[:-1] if ls and ls[-1] == "" else ls
    pos = len(body) if at_end or len(body) < 3 else rng.randrange(2, len(body))
    body.insert(pos, line)
    return "\n".join(body) + "\n"


def run_world(seed: int, route: str) -> dict:
    rng = random.Random(seed)
    w = World()
    sessions = ["s0", "s1", "s2"]
    own = {s: [] for s in sessions}           # uncommitted lines each session wrote
    out = {"lost": 0, "unreviewed": 0, "stale": 0, "commits": 0, "refused": 0,
           "false_refused": 0, "sync": {}}
    ever = set()
    k = 0
    try:
        for _ in range(14):
            w.tick()
            s = rng.choice(sessions)
            if not own[s] or rng.random() < 0.5:                       # EDIT
                k += 1
                line = f"{s} line {k}"
                own[s].append(line)
                at_end = rng.random() < 0.6
                if rng.random() >= 0.3:
                    w.write(insert(w.read(), line, rng, at_end))
                continue
            head = w.head_text()                                       # COMMIT
            mine = [ln for ln in own[s] if ln not in head]
            if not mine:
                own[s] = []
                continue
            blob = head
            for ln in mine:
                blob = insert(blob, ln, rng, True)
            if rng.random() < 0.6:                                     # as a blob
                if route == "OLD":
                    ok = w.land_old(blob)
                else:
                    f = os.path.join(w.d, ".git", "mine")
                    Path(f).write_text(blob, encoding="utf-8", newline="\n")
                    code, txt = w.run_tool(["-m", "b", "--base", "HEAD", "--blob", f"{FILE}={f}"], s)
                    ok = code == 0
                    for ln in txt.splitlines():
                        if ln.strip().startswith(f"working tree {FILE}: "):
                            st = ln.split(": ", 1)[1].split(" ")[0]
                            out["sync"][st] = out["sync"].get(st, 0) + 1
            else:                                                      # from the working tree
                if route == "NEW":
                    w.run_tool(["--dry-run", FILE], s)
                reviewed = set(w.read().split("\n"))
                w.tick()
                if rng.random() < 0.4:                                 # a peer edits in the gap
                    peer = rng.choice([x for x in sessions if x != s])
                    k += 1
                    line = f"{peer} line {k}"
                    own[peer].append(line)
                    w.write(insert(w.read(), line, rng, True))
                wt = w.read()
                harm_unrev = [ln for ln in wt.split("\n") if ln.strip() and ln not in reviewed
                              and ln not in head]
                harm_lost = [ln for ln in head.split("\n") if ln.strip() and ln not in wt]
                if route == "OLD":
                    ok = w.land_old()
                    if ok:
                        out["unreviewed"] += len(harm_unrev)
                else:
                    code, txt = w.run_tool(["-m", "w", FILE], s)
                    ok = code == 0
                    if not ok:
                        out["refused"] += 1
                        if not harm_unrev and not harm_lost:
                            out["false_refused"] += 1
                        if "CHANGED since your dry run" in txt:
                            w.run_tool(["--dry-run", FILE], s)         # the new lines now reviewed
                            ok = w.run_tool(["-m", "w", FILE], s)[0] == 0
                        elif "would REVERT" in txt:
                            f = os.path.join(w.d, ".git", "mine")
                            Path(f).write_text(blob, encoding="utf-8", newline="\n")
                            ok = w.run_tool(["-m", "b", "--base", "HEAD", "--blob",
                                             f"{FILE}={f}"], s)[0] == 0
            if ok:
                out["commits"] += 1
                ever |= {ln for ln in w.head_text().split("\n") if " line " in ln}
                own[s] = [ln for ln in own[s] if ln not in w.head_text()]
        final = w.head_text()
        out["lost"] = len([ln for ln in ever if ln not in final])
        wt = set(w.read().split("\n"))
        out["stale"] = len([ln for ln in final.split("\n") if " line " in ln and ln not in wt])
    finally:
        w.close()
    return out


# ------------------------------------------------------------------ plants --

def plants() -> dict:
    res = {}
    # old_loses / NEW refuses: a tree last written before a peer's blob commit
    for route in ("OLD", "NEW"):
        w = World()
        try:
            w.write(w.read() + "my line\n")
            w.tick()
            peer = w.head_text() + "peer committed line\n"
            if route == "OLD":
                w.land_old(peer)
                w.tick()
                landed = w.land_old()
            else:
                f = os.path.join(w.d, ".git", "peer")
                Path(f).write_text(peer, encoding="utf-8", newline="\n")
                old = dict(os.environ)
                os.environ.update(w.env())
                try:
                    p = SC.plan(w.d, [], blobs={FILE: f}, base=w.g("rev-parse", "HEAD").strip())
                    SC.land(w.d, p, "peer")
                    SC.sync_index(w.d, [FILE])
                finally:
                    os.environ.clear()
                    os.environ.update(old)
                w.tick()
                w.run_tool(["--dry-run", FILE], "s0")
                landed = w.run_tool(["-m", "x", FILE], "s0")[0] == 0
            lost = "peer committed line" not in w.head_text()
            res.setdefault("old_loses", {})["plant" if route == "OLD" else "twin"] = \
                "LOST" if (landed and lost) else "KEPT"
        finally:
            w.close()
    # pin_catches
    w = World()
    try:
        w.write(w.read() + "mine\n")
        w.run_tool(["--dry-run", FILE], "s0")
        w.write(w.read() + "peer {N}\n")
        plant = w.run_tool(["-m", "x", FILE], "s0")[0]
        w.run_tool(["--dry-run", FILE], "s0")
        twin = w.run_tool(["-m", "x", FILE], "s0")[0]
        res["pin_catches"] = {"plant": "REFUSED" if plant else "LANDED",
                              "twin": "LANDED" if twin == 0 else "REFUSED"}
    finally:
        w.close()
    # s2_catches
    w = World()
    try:
        w.write(w.read().replace("base line", "changed line"))
        w.g("commit", "-qam", "change")
        sha = w.g("rev-parse", "HEAD").strip()
        w.tick()
        w.write(w.read().replace("changed line", "base line"))
        w.run_tool(["--dry-run", FILE], "s0")
        plant = w.run_tool(["-m", "x", FILE], "s0")[0]
        w.run_tool(["--dry-run", FILE], "s0")
        twin = w.run_tool(["-m", "x", "--allow-revert", sha[:9], FILE], "s0")[0]
        res["s2_catches"] = {"plant": "REFUSED" if plant else "LANDED",
                             "twin": "LANDED" if twin == 0 else "REFUSED"}
    finally:
        w.close()
    # sync_merges / OLD stale
    for route in ("NEW", "OLD"):
        w = World()
        try:
            w.write("# peer's uncommitted line\n" + w.read())
            blob = w.head_text() + "committed by blob\n"
            if route == "OLD":
                w.land_old(blob)
            else:
                f = os.path.join(w.d, ".git", "mine")
                Path(f).write_text(blob, encoding="utf-8", newline="\n")
                w.run_tool(["-m", "b", "--base", "HEAD", "--blob", f"{FILE}={f}"], "s0")
            wt = w.read()
            state = "MERGED" if ("committed by blob" in wt and "peer's uncommitted" in wt) else "STALE"
            res.setdefault("sync_merges", {})["plant" if route == "NEW" else "twin"] = state
        finally:
            w.close()
    # census_catches
    w = World()
    try:
        gr = Path(w.d, CG.GATE_REPORT)
        gr.parent.mkdir(parents=True)
        gr.write_text((ROOT / CG.GATE_REPORT).read_text(encoding="utf-8"), encoding="utf-8",
                      newline="\n")
        w.g("add", "-A")
        w.g("commit", "-qm", "estate")
        g = Path(w.d, "scripts", "mc_new.py")
        g.parent.mkdir()
        g.write_text('open("artifacts/x.json", "w").write("1")\n', encoding="utf-8")
        plant = w.run_tool(["-m", "x", "scripts/mc_new.py"], "s0")[0]
        g.write_text('from adaptive_apex.governance import gate_report\n'
                     'gate_report.write_record("1", "artifacts/x.json")\n', encoding="utf-8")
        twin = w.run_tool(["-m", "x", "scripts/mc_new.py"], "s0")[0]
        res["census_catches"] = {"plant": "REFUSED" if plant else "LANDED",
                                 "twin": "LANDED" if twin == 0 else "REFUSED"}
    finally:
        w.close()
    want = {"old_loses": ("LOST", "KEPT"), "pin_catches": ("REFUSED", "LANDED"),
            "s2_catches": ("REFUSED", "LANDED"), "sync_merges": ("MERGED", "STALE"),
            "census_catches": ("REFUSED", "LANDED")}
    for k, (p, t) in want.items():
        res[k]["result"] = "RED" if (res[k].get("plant") == p and res[k].get("twin") == t) \
            else "NOT CAUGHT"
    return res


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=30)
    ap.add_argument("--seeds", type=int, nargs="+", default=list(R24["seeds"]["fixed"]))
    ap.add_argument("--record", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    try:
        return _main(a)
    except git_env.ScratchGitError as e:   # F118 / CL-627: the harness failed, no check was decided
        from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
        print(str(e), flush=True)
        return HARNESS_ERROR_RC


def _main(a) -> int:
    report = {"R24": R24, "worlds": a.worlds, "seeds": a.seeds, "routes": {}, "per_seed": {}}
    for route in ("OLD", "NEW"):
        tot = {"lost": 0, "unreviewed": 0, "stale": 0, "commits": 0, "refused": 0,
               "false_refused": 0, "worlds_with_loss": 0, "sync": {}}
        for seed in a.seeds:
            seed_tot = {"lost": 0, "unreviewed": 0}
            for i in range(a.worlds):
                r = run_world(seed * 1000 + i, route)
                for key in ("lost", "unreviewed", "stale", "commits", "refused", "false_refused"):
                    tot[key] += r[key]
                tot["worlds_with_loss"] += int(r["lost"] > 0)
                for st, n in r["sync"].items():
                    tot["sync"][st] = tot["sync"].get(st, 0) + n
                seed_tot["lost"] += r["lost"]
                seed_tot["unreviewed"] += r["unreviewed"]
            report["per_seed"].setdefault(route, {})[str(seed)] = seed_tot
        report["routes"][route] = tot
        print(f"{route}: {a.worlds * len(a.seeds)} worlds — lost {tot['lost']} "
              f"(in {tot['worlds_with_loss']} worlds), unreviewed {tot['unreviewed']}, "
              f"stale at end {tot['stale']}, commits {tot['commits']}, refused "
              f"{tot['refused']} (false {tot['false_refused']}), sync {tot['sync']}")
    report["plants"] = plants()
    ran = sum(1 for v in report["plants"].values() if "plant" in v and "twin" in v)
    for k, v in report["plants"].items():
        print(f"PLANT {k:15s} -> {v['result']}  plant={v.get('plant')} twin={v.get('twin')}")
    old, new = report["routes"]["OLD"], report["routes"]["NEW"]
    invariants = {
        "I1 NEW loses no committed line": new["lost"] == 0,
        "I2 NEW lands no unreviewed peer line": new["unreviewed"] == 0,
        "I3 the harness can see a loss (OLD loses some)": old["lost"] > 0,
        "I4 NEW leaves no more stale lines than OLD": new["stale"] <= old["stale"],
        "I5 NEW's false refusals are under 10% of its commits":
            new["false_refused"] <= 0.10 * max(1, new["commits"]),
    }
    for k, v in invariants.items():
        print(f"{'ok ' if v else 'NO '} {k}")
    allred = all(v["result"] == "RED" for v in report["plants"].values())
    verdict = ("GREEN" if all(invariants.values()) and allred else "RED") + \
        f": {ran} of {len(report['plants'])} plants RUN, " + \
        f"{sum(v['result'] == 'RED' for v in report['plants'].values())} RED"
    report["invariants"] = invariants
    report["verdict"] = verdict
    print(verdict)
    if a.record:
        text = json.dumps(report, indent=2, sort_keys=True) + "\n"
        print(f"record: {gate_report.write_record(text, a.record)}")
    return 0 if verdict.startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
