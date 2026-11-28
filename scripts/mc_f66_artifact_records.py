r"""F66 / CL-205 gate — does the nightly see a committed record losing a word,
and only that; and can a gate's re-run still replace its record?

Every world is a REAL throwaway git repository. Ground truth is written from
the OPERATIONS applied, never from the classifier under test: a path is LOST
when a loss operation (a dict rewrite, a markdown line removed, a delete) is
present in some commit or in the final working tree, and NOT lost when every
operation on it kept the record (an append, a JSON list growing, a line-ending
flip, a struck markdown correction, a rewrite reverted before any commit).

FOUR DESIGNS, each scored on the same worlds (per path: missed losses, false
alarms):
  D3  the build — `artifact_records.committed_changes` + `working_changes`,
      judged by `architecture.record_change`;
  D0  the same walk judged by RAW byte prefix (no line-ending, list or
      correction rule) — the naive form;
  D1  the working tree against HEAD only, each night — misses a rewrite once
      it is committed (the 346b10c shape);
  D2  a nightly snapshot of each committed record against the night before —
      misses a rewrite reverted within the day (the record a reader cited at
      the rewrite commit disagreed, and no night saw it).

ARMS
  SIM     random worlds; D3 must miss nothing and raise nothing; D0, D1, D2
          must each be shown to fail somewhere, or the comparison is vacuous.
  PLANTS  five worlds, ONE loss each — committed rewrite, same-day rewrite and
          revert, a writer's folder deleted at once, an uncommitted rewrite, a
          markdown line lost — each must read AMBER; its healthy twin (the same
          world with the loss operation replaced by its kept counterpart) GREEN.
  WRITER  eight processes race `gate_report.write_record` on one new path:
          exactly one record, never torn; a differing re-run leaves its bytes.
  REPLAY  the live repository's own history: D3's count of committed changes
          and losses equals an independent re-derivation from `git show`.

Usage:
    py -3.14 scripts/mc_f66_artifact_records.py [--seed N] [--worlds N] [--record PATH]
Without --record the report goes to scratch (`gate_report.write_report`).
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import gate_report                    # noqa: E402
from adaptive_apex.health import artifact_records as AR             # noqa: E402
from adaptive_apex.health.checkers.architecture import (            # noqa: E402
    RECORD_LOST, record_change)

R24 = {
    "red": [
        "PLANT committed: a dict record rewritten and committed",
        "PLANT same-day: a record rewritten, committed, and reverted in a second commit that day",
        "PLANT folder: a writer's folder of committed records deleted in one commit",
        "PLANT uncommitted: a record rewritten on disk and not committed",
        "PLANT md-line: a markdown record losing a line with no strike",
    ],
    "green": [
        "TWIN of each plant: the same world with the loss replaced by an append, a list growth, "
        "a line-ending flip or a struck correction",
        "SIM: random worlds with D3 missing nothing and raising nothing",
    ],
    "same_path": "every plant and twin runs the shipped committed_changes / working_changes / "
                 "record_change over a real git repository; one operation differs",
    "seeds": {"fixed": [20261012, 7], "fresh": "the run day"},
}

KINDS = ("jsonl", "list", "dict", "md")
KEPT_OPS = {"jsonl": ("append", "crlf"), "list": ("grow", "crlf"),
            "dict": ("crlf",), "md": ("append", "strike", "crlf")}
LOSS_OPS = {"jsonl": ("rewrite", "delete"), "list": ("edit", "delete"),
            "dict": ("rewrite", "delete"), "md": ("drop", "delete")}


#: Commit dates pinned so a world's shas, and so every detail naming one, are
#: the same on every run (the first two runs differed only there).
_GIT_ENV = git_env.scrubbed(GIT_AUTHOR_DATE="2026-10-12T00:00:00+00:00",
                            GIT_COMMITTER_DATE="2026-10-12T00:00:00+00:00")


def git(repo, *a):
    # F118 / CL-550: the harness's OWN git (`git add -A` exited 128 under load), retried on a held file
    git_env.run_scratch(["git", *a], cwd=repo, check=True, env=_GIT_ENV)


def new_repo(root: Path) -> Path:
    root.mkdir(parents=True)
    git(root, "init", "-q")
    git(root, "config", "user.email", "g@g")
    git(root, "config", "user.name", "g")
    git(root, "config", "core.autocrlf", "false")
    (root / "artifacts").mkdir()
    return root


def initial(kind: str, i: int) -> bytes:
    return {"jsonl": f'{{"r": {i}}}\n', "list": json.dumps([{"run": i}], indent=1),
            "dict": json.dumps({"verdict": "GREEN", "i": i}, indent=1) + "\n",
            "md": f"# record {i}\n\nthe figure is {i}\n"}[kind].encode()


def apply(kind: str, op: str, cur: bytes, k: int) -> bytes | None:
    t = cur.decode()
    if op == "delete":
        return None
    if op == "crlf":
        return (t.replace("\r\n", "\n").replace("\n", "\r\n") if b"\r\n" not in cur
                else t.replace("\r\n", "\n")).encode()
    t = t.replace("\r\n", "\n")
    if op == "append":
        return (t + (f'{{"r": {k}}}\n' if kind == "jsonl" else f"\nappended {k}\n")).encode()
    if op == "grow":
        return json.dumps(json.loads(t) + [{"run": k}], indent=1).encode()
    if op == "edit":
        v = json.loads(t); v[0] = {"run": -k}
        return json.dumps(v, indent=1).encode()
    if op == "rewrite":
        return (json.dumps({"verdict": "RED", "k": k}, indent=1) + "\n").encode() if kind == "dict" \
            else f'{{"rewritten": {k}}}\n'.encode()
    if op == "strike":
        lines = t.split("\n")
        idx = next((i for i, l in enumerate(lines) if l.startswith("the figure")), None)
        if idx is None:                      # already struck: a correction appends instead
            return (t + f"\nnote {k}\n").encode()
        lines[idx] = f"~~{lines[idx]}~~ {k} (corrected 2026-10-12)"
        return "\n".join(lines).encode()
    if op == "drop":
        # Break-test finding (2026-10-12, first run): this first removed lines
        # starting "the figure" — after a strike that line starts "~~", so the
        # op removed NOTHING and the simulator called an append a loss; D3 was
        # right both times. A drop now removes the first non-empty line.
        lines = t.split("\n")
        idx = next(i for i, l in enumerate(lines) if l.strip())
        return "\n".join(lines[:idx] + lines[idx + 1:]).encode() + b"\nnew\n"
    raise ValueError(op)


class World:
    """Files under artifacts/, a ground-truth LOST set, and the designs' nightly views."""

    def __init__(self, root: Path, rng: random.Random, n_files: int = 5):
        self.repo = new_repo(root)
        self.rng = rng
        self.kind = {f"artifacts/r{i}.{ {'jsonl': 'jsonl', 'list': 'json', 'dict': 'json', 'md': 'md'}[k]}": k
                     for i, k in enumerate(rng.choice(KINDS) for _ in range(n_files))}
        self.committed = {}
        self.before_last = {}         # each path's record before the latest commit
        self.last_lost = set()        # paths a loss reached in the latest commit
        self.pending = set()          # paths carrying an uncommitted loss
        self.lost = set()             # ground truth
        for i, (p, k) in enumerate(self.kind.items()):
            self.write(p, initial(k, i))
        self.commit("seed")
        self.d1_flags, self.d2_flags = set(), set()
        self.snap = dict(self.committed)
        self.k = 0

    def write(self, p, data):
        f = self.repo / p
        if data is None:
            if f.exists():
                f.unlink()
        else:
            f.write_bytes(data)

    def commit(self, msg="c"):
        git(self.repo, "add", "-A")
        if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=self.repo, env=git_env.scrubbed()).returncode:
            git(self.repo, "commit", "-q", "-m", msg)
        self.lost |= self.pending
        self.last_lost = set(self.pending)
        self.pending = set()
        self.before_last = dict(self.committed)
        self.committed = {p: ((self.repo / p).read_bytes() if (self.repo / p).exists() else None)
                          for p in self.kind}

    def op(self, p, op):
        self.k += 1
        cur = (self.repo / p).read_bytes() if (self.repo / p).exists() else None
        if cur is None:
            return
        kind = self.kind[p]
        if op == "restore":           # put back the record the latest commit replaced
            if self.before_last.get(p) is not None:
                self.write(p, self.before_last[p])
                self.pending.add(p)   # the replaced record's words are lost in turn
            return
        if op == "revert":
            self.write(p, self.committed[p])
            self.pending.discard(p)
            return
        self.write(p, apply(kind, op, cur, self.k))
        if op in LOSS_OPS[kind]:
            self.pending.add(p)

    def night(self):
        """D1 and D2 look once a night."""
        for c in AR.losses(AR.working_changes(str(self.repo))):
            self.d1_flags.add(c.path)
        for p in self.kind:
            now = (self.repo / p).read_bytes() if (self.repo / p).exists() else None
            if self.snap.get(p) is not None and record_change(self.snap[p], now, p)[0] in RECORD_LOST:
                self.d2_flags.add(p)
            self.snap[p] = now

    def finish(self):
        self.lost |= self.pending
        committed = AR.committed_changes(str(self.repo), cut=None)
        working = AR.working_changes(str(self.repo))
        d3 = {c.path for c in AR.losses(committed + working)}

        def raw(c):
            old = subprocess.run(["git", "show", f"{c.where}^:{c.path}"] if c.where != "WORKING"
                                 else ["git", "show", f"HEAD:{c.path}"], cwd=self.repo,
                                 capture_output=True).stdout
            if c.verdict == "DELETED":
                return True
            new = (subprocess.run(["git", "show", f"{c.where}:{c.path}"], cwd=self.repo,
                                  capture_output=True, env=git_env.scrubbed()).stdout if c.where != "WORKING"
                   else (self.repo / c.path).read_bytes())
            return not new.startswith(old)
        d0 = {c.path for c in committed + working if raw(c)}
        return {"D3": d3, "D0": d0, "D1": set(self.d1_flags), "D2": set(self.d2_flags)}, \
            AR.receipt_from("2026-10-12", committed, working)


def score(flags, lost, paths):
    return {"missed": len(lost - flags), "false_alarms": len(flags - lost),
            "lost": len(lost), "kept": len(set(paths) - lost)}


def sim_world(root, rng, days=6):
    w = World(root, rng)
    for _ in range(days):
        for slot in range(rng.choice((1, 1, 2))):
            for p in w.kind:
                if slot == 1 and p in w.last_lost and rng.random() < 0.5:
                    w.op(p, "restore")        # commit-then-restore within one day: D2's blind spot
                    continue
                r = rng.random()
                kind = w.kind[p]
                if r < 0.45:
                    w.op(p, rng.choice(KEPT_OPS[kind]))
                elif r < 0.55:
                    w.op(p, rng.choice(LOSS_OPS[kind][:1]))
                    if rng.random() < 0.4:
                        w.op(p, "revert")
                elif r < 0.57:
                    w.op(p, "delete")
            if rng.random() < 0.85:
                w.commit()
        w.night()
    return w


def arm_sim(tmp: Path, seed: int, worlds: int):
    rng = random.Random(seed)
    tot = {d: Counter() for d in ("D3", "D0", "D1", "D2")}
    for i in range(worlds):
        w = sim_world(tmp / f"sim_{seed}_{i}", rng)
        flags, _ = w.finish()
        for d, f in flags.items():
            tot[d].update(score(f, w.lost, w.kind))
    out = {d: dict(c) for d, c in tot.items()}
    ok = (out["D3"].get("missed", 0) == 0 and out["D3"].get("false_alarms", 0) == 0
          and out["D3"].get("lost", 0) > 0
          and out["D0"].get("false_alarms", 0) > 0 and out["D1"].get("missed", 0) > 0
          and out["D2"].get("missed", 0) > 0)
    return {"ok": ok, "worlds": worlds, "by_design": out}


PLANTS = {
    # name: (setup ops on the dict/md file, its healthy twin's ops)
    "committed": ([("dict", "rewrite"), "commit"], [("dict", "crlf"), "commit"]),
    "same_day": ([("dict", "rewrite"), "commit", ("dict", "revert_committed"), "commit"],
                 [("dict", "crlf"), "commit", ("dict", "crlf"), "commit"]),
    "folder": ([("all", "delete"), "commit"], [("all", "append"), "commit"]),
    "uncommitted": ([("dict", "rewrite")], [("dict", "crlf")]),
    "md_line": ([("md", "drop"), "commit"], [("md", "strike"), "commit"]),
}


def plant_world(root: Path, steps):
    repo = new_repo(root)
    files = {"artifacts/d.json": initial("dict", 1), "artifacts/n.md": initial("md", 2),
             **{f"artifacts/run/s{i}.jsonl": initial("jsonl", i) for i in range(4)}}
    for p, b in files.items():
        (repo / p).parent.mkdir(parents=True, exist_ok=True)
        (repo / p).write_bytes(b)
    git(repo, "add", "-A"); git(repo, "commit", "-q", "-m", "seed")
    first = dict(files)
    for s in steps:
        if s == "commit":
            git(repo, "add", "-A")
            if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=repo, env=git_env.scrubbed()).returncode:
                git(repo, "commit", "-q", "-m", "c")
            continue
        target, op = s
        paths = ({"dict": ["artifacts/d.json"], "md": ["artifacts/n.md"]}.get(target)
                 or [p for p in files if p.startswith("artifacts/run/")])
        for p in paths:
            if op == "revert_committed":
                (repo / p).write_bytes(first[p]); continue
            kind = {"artifacts/d.json": "dict", "artifacts/n.md": "md"}.get(p, "jsonl")
            new = apply(kind, op, (repo / p).read_bytes(), 9)
            if new is None:
                (repo / p).unlink()
            else:
                (repo / p).write_bytes(new)
    return AR.receipt_from("2026-10-12", AR.committed_changes(str(repo), cut=None),
                           AR.working_changes(str(repo)))


def arm_plants(tmp: Path):
    out = {}
    for name, (plant, twin) in PLANTS.items():
        r_p = plant_world(tmp / f"plant_{name}", plant)
        r_t = plant_world(tmp / f"twin_{name}", twin)
        out[name] = {"plant": r_p.outcome, "twin": r_t.outcome,
                     "ok": r_p.outcome == "AMBER" and r_t.outcome == "GREEN",
                     "plant_detail": r_p.detail[:200]}
    ran = len(out)
    red = sum(1 for v in out.values() if v["plant"] == "AMBER")
    return {"ok": all(v["ok"] for v in out.values()), "ran": ran, "red": red, "plants": out}


_RACER = r"""
import sys, pathlib
sys.path.insert(0, {repo!r})
from adaptive_apex.governance import gate_report as g
g.REPO = pathlib.Path({root!r}); g.ARTIFACTS = g.REPO / "artifacts"
import tempfile; tempfile.tempdir = {scratch!r}
p = g.write_record("RUN-" + sys.argv[1] * 4000, "artifacts/mc_race.json")
print("RECORD" if p.parent.name == "artifacts" else "SCRATCH")
"""


def arm_writer(tmp: Path):
    root = tmp / "writer"; (root / "artifacts").mkdir(parents=True)
    code = _RACER.format(repo=str(REPO), root=str(root), scratch=str(tmp / "scratch"))
    procs = [subprocess.Popen([sys.executable, "-c", code, str(i)], stdout=subprocess.PIPE, text=True)
             for i in range(8)]
    outs = Counter(p.communicate()[0].strip() for p in procs)
    rec = (root / "artifacts" / "mc_race.json").read_text(encoding="utf-8")
    whole = rec.startswith("RUN-") and len(set(rec[4:])) == 1 and len(rec) == 4004
    before = (root / "artifacts" / "mc_race.json").read_bytes()
    subprocess.run([sys.executable, "-c", code, "Z"], capture_output=True)
    after = (root / "artifacts" / "mc_race.json").read_bytes()
    ok = outs.get("RECORD", 0) == 1 and whole and before == after
    return {"ok": ok, "outcomes": dict(outs), "record_whole": whole, "rerun_left_bytes": before == after}


def arm_replay():
    ch = AR.committed_changes(str(REPO))
    lost = AR.losses(ch)
    # an independent re-derivation: git's own name-status, judged here by
    # prefix + list growth (no record_change), deletions counted by status
    log = subprocess.run(["git", "log", "--no-merges", "--no-renames", "--diff-filter=MD",
                          "--name-status", "--format=@%H", "HEAD", "--", "artifacts"],
                         cwd=REPO, capture_output=True, text=True, env=git_env.scrubbed()).stdout
    n_changes, n_lost, sha = 0, 0, None
    for line in log.splitlines():
        if line.startswith("@"):
            sha = line[1:]; continue
        if not line.strip():
            continue
        st, p = line.split("\t", 1); n_changes += 1
        if st == "D":
            n_lost += 1; continue
        o = subprocess.run(["git", "show", f"{sha}^:{p}"], cwd=REPO, capture_output=True, env=git_env.scrubbed()).stdout.replace(b"\r\n", b"\n")
        n = subprocess.run(["git", "show", f"{sha}:{p}"], cwd=REPO, capture_output=True, env=git_env.scrubbed()).stdout.replace(b"\r\n", b"\n")
        if n.startswith(o):
            continue
        try:
            ov, nv = json.loads(o), json.loads(n)
            if isinstance(ov, list) and isinstance(nv, list) and nv[:len(ov)] == ov:
                continue
        except ValueError:
            pass
        n_lost += 1          # markdown corrections are not re-derived: none in this history
    return {"ok": n_changes == len(ch) and n_lost == len(lost), "changes": len(ch),
            "lost": len(lost), "census": sum(c.census for c in lost),
            "oracle_changes": n_changes, "oracle_lost": n_lost}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--worlds", type=int, default=30)
    ap.add_argument("--record", default=None, help="a NEW record path under artifacts/")
    a = ap.parse_args()
    seeds = a.seed or R24["seeds"]["fixed"]
    try:
        with tempfile.TemporaryDirectory(prefix="mc_f66_") as t:
            tmp = Path(t)
            report = {"gate": "mc_f66_artifact_records", "seeds": seeds,
                      "sim": {str(s): arm_sim(tmp, s, a.worlds) for s in seeds},
                      "plants": arm_plants(tmp), "writer": arm_writer(tmp), "replay": arm_replay()}
    except git_env.ScratchGitError as e:   # F118 / CL-550: the harness failed, no check was decided
        from adaptive_apex.governance.release_gates import HARNESS_ERROR_RC
        print(str(e), flush=True)
        return HARNESS_ERROR_RC
    ok = (all(v["ok"] for v in report["sim"].values()) and report["plants"]["ok"]
          and report["writer"]["ok"] and report["replay"]["ok"])
    p = report["plants"]
    report["verdict"] = (("GREEN" if ok else "RED")
                         + f" — {p['red']} of {p['ran']} plants AMBER with every twin GREEN"
                           f" ({'held' if p['ok'] else 'NOT held'}); sim D3 "
                         + ", ".join(f"seed {s}: missed {v['by_design']['D3'].get('missed', 0)}"
                                     f" false {v['by_design']['D3'].get('false_alarms', 0)}"
                                     for s, v in report["sim"].items())
                         + f"; writer {'held' if report['writer']['ok'] else 'FAILED'}"
                         + f"; replay {'agrees' if report['replay']['ok'] else 'DISAGREES'}")
    out = gate_report.write_report(report, "mc_f66_artifact_records.json", record=a.record)
    print(json.dumps({k: report[k] for k in ("sim", "writer", "replay")}, indent=1))
    print({k: (v["plant"], v["twin"]) for k, v in report["plants"]["plants"].items()})
    print(report["verdict"]); print("report:", out)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
