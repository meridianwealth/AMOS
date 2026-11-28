"""Gate for F58 / CL-636 and CL-637 — a live store born after the untrack act
is ignored at birth or by the next night, and the generator keeps every byte
outside its block on a CRLF copy.

Research and the pre-registration (K1 to K5, fixed before this gate first
ran): `research/R-CL636-CL637-ignore-at-birth.md` sections 1 to 5.

K1  zero collateral: the leaving-prefix lines, judged by REAL `git
    check-ignore` in a throwaway repository, ignore none of the F or W paths
    the tree has ever held (tracked at HEAD, added in history, on disk).
K2  protection, replayed on the LIVE tree's own births since the untrack act:
    HEAD's design is the committed block as each .gitignore commit had it;
    the adopted design adds the prefix lines (protected at birth) and the
    nightly local exclude (protected from the next night). K2a: 0 stores
    exposed longer than one night; K2b: every birth under a leaving prefix
    protected at birth; K2c: exposed file-days strictly fewer than HEAD's.
K3  the splice, 200 seeded random texts per seed: bytes outside the block
    identical (truth from GENERATION, never from `outside_block`), a second
    splice changes nothing, the block takes the copy's own line ending.
K4  the writer, seeded planted repositories: a leaving store survives a real
    `git clean -fd`, a staying path earlier in the exclude is dropped, the
    exclude's hand bytes are identical, a second write changes nothing.

Usage: py -3.14 scripts/mc_cl636_ignore_at_birth.py [--seed N] [--on DATE]
       [--plant-lf-strip | --plant-no-prefix | --plant-takes-staying]
       [--record PATH]
Exit 0 GREEN, 1 RED.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import live_root as LR  # noqa: E402
from adaptive_apex.governance import live_stores as LS  # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests.
R24 = {
    "red": ["--plant-lf-strip: the pre-fix strip of a bare LF after the end marker; must break K3",
            "--plant-no-prefix: no leaving-prefix lines in the block; must break K2b",
            "--plant-takes-staying: the exclude's class filter removed; must break K4"],
    "green": ["K3 healthy: 200 of 200 random texts per seed keep every outside byte",
              "K4 healthy: every planted repository keeps its store through git clean -fd and drops the staying path"],
    "same_path": "live_stores.splice_gitignore and write_local_exclude over the same seeded texts and repositories",
    "seeds": {"fixed": [636, 637], "fresh": "--seed <an unseen integer>, recorded in the record when run"},
}

UNTRACK_ACT = "2026-10-12"
ALLC = frozenset({LS.F, LS.W, LS.R, LS.L, LS.K, LS.M, LS.D, LS.E, LS.S, LS.U})


def g(repo, *a, text=True):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=text,
                          env=git_env.scrubbed())


# ------------------------------------------------------------ the live replay
def births(live):
    """{path: first day} — the first add in git history, else the file's
    creation time (Windows ctime) for a never-tracked file."""
    # F74 / CL-871 (session A6, 2026-11-19): git facts are read from the repository this gate runs from (REPO),
    # not from the live root. An estate copy carries no `.git` (benchmark.NEVER_COPIED), so `git log` on it
    # read nothing: no first adds, no .gitignore versions, no spans, and both designs read 0 days (K2c RED in
    # every close). The release clone carries the same history (717 data adds in each, measured 2026-11-19).
    out = g(str(REPO), "log", "--all", "--diff-filter=A", "--format=@%cs", "--name-only",
            "--", "data").stdout
    first, day = {}, None
    for ln in out.splitlines():
        if ln.startswith("@"):
            day = ln[1:]
        elif ln.startswith("data/") and (ln not in first or day < first[ln]):
            first[ln] = day
    others = g(live, "ls-files", "--others", "-z", "--", "data").stdout
    # F74 / CL-871 (session A6, 2026-11-19): in an estate copy every file is born on the copy's day, so the
    # copy's own births sidecar (the LIVE file's birth, benchmark.ESTATE_BIRTHS) is read first; the file's
    # creation time is read only where the root carries none (the live tree itself).
    from adaptive_apex.health.benchmark import estate_births
    carried = estate_births(live)
    for p in sorted(set(LS.on_disk(live, ALLC)) | {x for x in others.split("\0") if x}):
        if p not in first and not p.endswith((".tmp", ".lock", ".rwlock")):
            fp = os.path.join(live, p)
            if p in carried:
                first[p] = carried[p]
            elif os.path.exists(fp):
                first[p] = datetime.date.fromtimestamp(os.path.getctime(fp)).isoformat()
    return first


def check_ignored(paths, patterns_text):
    tmp = tempfile.mkdtemp(prefix="mc_cl636_")
    try:
        subprocess.run(["git", "init", "-q", tmp], check=True, env=git_env.scratch_env(tmp))
        with open(os.path.join(tmp, ".gitignore"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(patterns_text.replace("\r\n", "\n"))
        if not paths:
            return set()
        p = subprocess.run(["git", "-C", tmp, "check-ignore", "--no-index", "--stdin"],
                           input=("\n".join(paths) + "\n").encode(), capture_output=True,
                           env=git_env.scratch_env(tmp))
        return set(p.stdout.decode("utf-8", errors="replace").splitlines())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def gitignore_versions(live):
    """[(day, text)] for every commit that changed .gitignore, oldest first."""
    log = g(live, "log", "--format=%H %cs", "--", ".gitignore").stdout.split("\n")
    out = []
    for ln in reversed([x for x in log if x.strip()]):
        sha, day = ln.split()
        out.append((day, g(live, "show", f"{sha}:.gitignore").stdout))
    return out


def prefix_lines():
    return [ln for ln in LS.gitignore_block([]).splitlines()
            if ln.startswith("/") and ln.endswith("/")]


def replay(live, on):
    first = births(live)
    live_births = sorted(p for p, d in first.items()
                         if d >= UNTRACK_ACT and LS.classify(p) in LS.LEAVES)
    # HEAD's design: on each DAY the .gitignore version in force that day
    # decides. FOUND BY RUNNING: the first draft counted a store protected if
    # ANY version ever ignored it, so a May version that ignored all of
    # `data/` read every birth since the act as protected (HEAD 0 days).
    d_on = datetime.date.fromisoformat(on)
    versions = gitignore_versions(str(REPO))      # CL-871: the repository's history, which a copy carries
    spans = []                                   # (start, end exclusive, ignored set)
    for i, (day, text) in enumerate(versions):
        start = datetime.date.fromisoformat(day)
        end = (datetime.date.fromisoformat(versions[i + 1][0]) if i + 1 < len(versions)
               else d_on + datetime.timedelta(days=1))
        if end <= start:
            continue
        spans.append((start, end, check_ignored(live_births, text)))
    prefixes = prefix_lines()
    under = set(check_ignored(live_births, "\n".join(prefixes) + "\n")) if prefixes else set()

    def days(p):
        b = datetime.date.fromisoformat(first[p])
        n = 0
        for start, end, ign in spans:
            lo, hi = max(start, b), min(end, d_on)
            if hi > lo and p not in ign:
                n += (hi - lo).days
        return n

    head = {p: days(p) for p in live_births}
    head_ignored_now = spans[-1][2] if spans else set()
    protected_on = {p: 1 for p in head_ignored_now}
    adopted = {p: (0 if p in under else min(head[p], 1)) for p in live_births}
    all_prefix_births = sorted(p for p in live_births
                               if any(p.startswith(x) for x, c, _b in LS.AFTER_CENSUS_PREFIX
                                      if c in LS.LEAVES))
    return {
        "births_since_act": len(live_births),
        "under_leaving_prefix": len(all_prefix_births),
        "protected_at_birth_by_prefix": sum(p in under for p in all_prefix_births),
        "head_file_days": sum(head.values()),
        "head_exposed_now": sorted(p for p in live_births if p not in protected_on)[:20],
        "head_exposed_now_count": sum(p not in protected_on for p in live_births),
        "head_max_days": max(head.values(), default=0),
        "adopted_file_days": sum(adopted.values()),
        "adopted_max_days": max(adopted.values(), default=0),
        "_first": first,
    }


def collateral(live, first):
    tracked = [x for x in g(live, "ls-files", "-z", "--", "data").stdout.split("\0") if x]
    fw = sorted({p for p in set(tracked) | set(first) if LS.classify(p) in LS.STAYS})
    prefixes = prefix_lines()
    hit = check_ignored(fw, "\n".join(prefixes) + "\n") if prefixes else set()
    return {"fw_paths": len(fw), "fw_ignored_by_prefix_lines": sorted(hit)}


# ------------------------------------------------------------ K3 the splice
HAND = ["*.pyc", "# a hand comment", "/build/", "!keep.me", "node_modules/", "# F09 / CL-69",
        "artifacts/**/run.log", ""]


def k3(seed, n=200):
    rng = random.Random(seed)
    bad = []
    for i in range(n):
        mode = rng.choice(["crlf", "lf", "mixed"])
        pick = lambda: rng.choice(["\r\n", "\n"]) if mode == "mixed" else ("\r\n" if mode == "crlf" else "\n")
        head = "".join(rng.choice(HAND) + pick() for _ in range(rng.randint(0, 6)))
        tail = "".join(rng.choice(HAND) + pick() for _ in range(rng.randint(0, 6)))
        if rng.random() < 0.2 and tail:
            tail = tail.rstrip("\r\n")                         # no final newline
        paths = sorted({f"data/x{rng.randint(0, 30)}.jsonl" for _ in range(rng.randint(0, 5))})
        paths2 = sorted(set(paths) | {f"data/y{rng.randint(0, 9)}.jsonl"})
        has_block = rng.random() < 0.7
        if has_block:
            bnl = pick()
            text = head + LS.gitignore_block(paths, bnl) + tail
            want_nl = bnl
        else:
            text = head + tail
            crlf = text.count("\r\n")
            want_nl = "\r\n" if crlf and crlf * 2 > text.count("\n") else "\n"
        new = LS.splice_gitignore(text, paths2)
        why = []
        if has_block:
            if not (new.startswith(head) and new.endswith(tail) if tail else new.startswith(head)):
                why.append("outside bytes changed")
            mid = new[len(head):len(new) - len(tail)] if tail else new[len(head):]
            if mid != LS.gitignore_block(paths2, want_nl):
                why.append("block not the generated block in the copy's ending")
        else:
            if not new.startswith(text):
                why.append("bytes before an appended block changed")
            blk = new[new.index(LS.GITIGNORE_BEGIN):]
            if blk != LS.gitignore_block(paths2, want_nl):
                why.append("appended block not in the file's ending")
        if LS.splice_gitignore(new, paths2) != new:
            why.append("second splice changed bytes")
        if why:
            bad.append({"i": i, "mode": mode, "block": has_block, "why": why})
    return {"texts": n, "bad": len(bad), "first_bad": bad[:3]}


# ------------------------------------------------------------ K4 the writer
def k4(seed, worlds=4):
    rng = random.Random(seed * 7919)
    bad = []
    for w in range(worlds):
        tmp = tempfile.mkdtemp(prefix="mc_cl636_w_")
        try:
            r = os.path.join(tmp, "r")
            os.makedirs(os.path.join(r, "data", "governance"))
            env = git_env.scratch_env(r)
            run = lambda *a: subprocess.run(["git", "-C", r, *a], capture_output=True, env=env)
            run("init", "-q", "-b", "main")
            run("config", "user.email", "t@t")
            run("config", "user.name", "t")
            run("config", "core.autocrlf", "false")
            with open(os.path.join(r, ".gitignore"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(LS.gitignore_block([]))
            run("add", "-A")
            run("commit", "-qm", "base")
            store = f"data/governance/s{rng.randint(0, 999)}.jsonl"
            staying = "data/governance/preregistration.md"
            for p in (store, staying):
                with open(os.path.join(r, p), "w") as fh:
                    fh.write("{}\n")
            nl = rng.choice(["\r\n", "\n"])
            hand = "".join(rng.choice(HAND) + nl for _ in range(rng.randint(1, 5)))
            ex = os.path.join(r, ".git", "info", "exclude")
            os.makedirs(os.path.dirname(ex), exist_ok=True)
            # the staying path sat in the exclude from an earlier, wrong reading
            with open(ex, "w", encoding="utf-8", newline="") as fh:
                fh.write(hand + LS.gitignore_block([staying], nl))
            try:
                LS.write_local_exclude(r)
                b1 = open(ex, "rb").read()
                LS.write_local_exclude(r)
                b2 = open(ex, "rb").read()
            except RuntimeError as exc:                  # the writer's own refusal is a RED world
                bad.append({"world": w, "why": [f"refused: {exc}"[:160]]})
                continue
            run("clean", "-fdq")
            text = b1.decode("utf-8")
            why = []
            if not os.path.exists(os.path.join(r, store)):
                why.append("store deleted by git clean -fd")
            if "/" + staying in text.splitlines():
                why.append("a staying path kept in the exclude")
            if not text.startswith(hand):
                why.append("hand bytes changed")
            if b1 != b2:
                why.append("second write changed bytes")
            if why:
                bad.append({"world": w, "why": why})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return {"worlds": worlds, "bad": len(bad), "first_bad": bad[:3]}


# ------------------------------------------------------------ plants
def plant(name):
    if name == "lf-strip":
        real_split = LS.GITIGNORE_END

        def old(text):                                   # the pre-fix strip
            if LS.GITIGNORE_BEGIN not in text:
                return text, ""
            head, rest = text.split(LS.GITIGNORE_BEGIN, 1)
            tail = rest.split(real_split, 1)[1]
            return head, (tail[1:] if tail.startswith("\n") else tail)
        LS.outside_block = old
    elif name == "no-prefix":
        LS.leaving_prefixes = lambda: ()
    elif name == "takes-staying":
        LS.exclude_wants = lambda paths: sorted(set(paths))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--on", default=datetime.date.today().isoformat())
    ap.add_argument("--record")
    ap.add_argument("--plant-lf-strip", action="store_true")
    ap.add_argument("--plant-no-prefix", action="store_true")
    ap.add_argument("--plant-takes-staying", action="store_true")
    ap.add_argument("--no-live", action="store_true", help="skip the live replay (K1, K2)")
    a = ap.parse_args(argv)
    planted = [n for n, on in (("lf-strip", a.plant_lf_strip), ("no-prefix", a.plant_no_prefix),
                               ("takes-staying", a.plant_takes_staying)) if on]
    for n in planted:
        plant(n)
    seeds = R24["seeds"]["fixed"] + (a.seed or [])
    report = {"on": a.on, "seeds": seeds, "plants": planted}
    checks = {}
    if not a.no_live:
        live = str(LR.live_root(REPO))
        rp = replay(live, a.on)
        first = rp.pop("_first")
        col = collateral(live, first)
        report["K1_collateral"] = col
        report["K2_replay"] = rp
        checks["K1_zero_collateral"] = not col["fw_ignored_by_prefix_lines"] and col["fw_paths"] > 0
        checks["K2a_at_most_one_night"] = rp["adopted_max_days"] <= 1
        checks["K2b_prefix_births_at_birth"] = (rp["under_leaving_prefix"] > 0 and
                                               rp["protected_at_birth_by_prefix"] == rp["under_leaving_prefix"])
        checks["K2c_fewer_file_days"] = rp["adopted_file_days"] < rp["head_file_days"]
    report["K3_splice"] = {s: k3(s) for s in seeds}
    report["K4_writer"] = {s: k4(s) for s in seeds}
    checks["K3_splice_all_texts"] = all(v["bad"] == 0 for v in report["K3_splice"].values())
    checks["K4_writer_all_worlds"] = all(v["bad"] == 0 for v in report["K4_writer"].values())
    report["checks"] = checks
    failed = [k for k, v in checks.items() if not v]
    report["verdict"] = (("GREEN" if not failed else "RED") + f" - {len(checks) - len(failed)} of "
                         f"{len(checks)}" + (f"; FAILED {failed}" if failed else ""))
    print(json.dumps({k: v for k, v in report.items() if k != "K2_replay"}, indent=1,
                     sort_keys=True, default=str)[:4000])
    if "K2_replay" in report:
        print("K2:", json.dumps(report["K2_replay"], indent=1, default=str))
    print("VERDICT:", report["verdict"])
    if a.record:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=1, sort_keys=True, default=str), a.record)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
