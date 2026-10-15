"""CL-253 break test — the measures in prereg.md, read-only over this repo's history and disk.

  py -3.14 measure.py          prints results.json's content and writes it beside this file
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import statistics as st
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
FAM = re.compile(r"^data/prospecting/universe_u-\d{4}-\d{2}-\d{2}\.json$")
GLOB = "data/prospecting/universe_u-*.json"
DAY = 86400.0


def git(*a, inp=None):
    p = subprocess.run(["git", "-C", REPO, *a], capture_output=True, input=inp)
    if p.returncode:
        raise SystemExit(f"git {a}: {p.stderr.decode()[:300]}")
    return p.stdout


def iso(s):
    return dt.datetime.fromisoformat(s.strip()).timestamp()


def main():
    now = dt.datetime.now(dt.timezone.utc).timestamp()
    disk = sorted(f for f in os.listdir(os.path.join(REPO, "data", "prospecting")) if f.startswith("universe_u-"))
    born = {f"data/prospecting/{f}": os.path.getmtime(os.path.join(REPO, "data", "prospecting", f)) for f in disk}

    # W: first commit that added each file
    added = {}
    cur = None
    for ln in git("log", "--diff-filter=A", "--format=@%cI", "--name-only", "--", GLOB).decode().splitlines():
        if ln.startswith("@"):
            cur = iso(ln[1:])
        elif ln.strip() and cur is not None:
            added[ln.strip()] = min(added.get(ln.strip(), cur), cur)
    w_exp = {p: ((added[p] if p in added else now) - b) / DAY for p, b in born.items()}

    # E-explicit: next .gitignore change on or after birth (a replay; the family was never E)
    gi = sorted(iso(x) for x in git("log", "--format=%cI", "--", ".gitignore").decode().split())
    def nxt(times, b):
        later = [t for t in times if t >= b]
        return later[0] if later else now
    ee_exp = {p: (nxt(gi, b) - b) / DAY for p, b in born.items()}

    # E: next evidence snapshot on or after birth (a replay of the branch's own dates)
    try:
        ev = sorted(iso(x) for x in git("log", "--format=%cI", "refs/heads/evidence/live-stores").decode().split())
    except SystemExit:
        ev = []
    e_gap = {p: (nxt(ev, b) - b) / DAY for p, b in born.items()}
    e_gap_post = {p: v for p, v in e_gap.items() if ev and born[p] >= ev[0]}
    w_post = {p: w_exp[p] for p in e_gap_post}
    intervals = [(b - a) / DAY for a, b in zip(ev, ev[1:])]

    # M3: the family's distinct blobs, compressed
    blobs = {}
    for f in disk:
        data = open(os.path.join(REPO, "data", "prospecting", f), "rb").read()
        h = git("hash-object", "--stdin", inp=data).decode().strip()
        blobs.setdefault(h, len(zlib.compress(data, 6)))
    newest = open(os.path.join(REPO, "data", "prospecting", disk[-1]), "rb").read()
    per_year = len(zlib.compress(newest, 6)) * 365 * (len(blobs) / len(disk))

    # M5: collateral of the family glob, judged by git's own matcher over every path ever born
    paths = set(x.strip() for x in git("log", "--all", "--format=", "--name-only").decode().splitlines() if x.strip())
    for d, _, fs in os.walk(os.path.join(REPO, "data", "prospecting")):
        for f in fs:
            paths.add(os.path.relpath(os.path.join(d, f), REPO).replace("\\", "/"))
    ex = os.path.join(tempfile.mkdtemp(), "exclude")
    open(ex, "w").write(GLOB + "\n")
    p = subprocess.run(["git", "-C", REPO, "-c", f"core.excludesFile={ex}", "check-ignore", "--no-index",
                        "--stdin", "-v"], input="\n".join(sorted(paths)).encode(), capture_output=True)
    # -v prints "<source>:<line>:<pattern>\t<path>"; keep only the paths THIS pattern matched (the
    # repo's own .gitignore also answers, and its matches are not the glob's)
    hits = [ln.split("\t", 1)[1] for ln in p.stdout.decode().splitlines()
            if "\t" in ln and ln.split("\t", 1)[0].endswith(":" + GLOB)]
    matched = sorted(set(hits))
    collateral = [m for m in matched if not FAM.match(m)]

    # M4: readers that need the files tracked, and fixtures using the family as the W example
    code_git, fixtures = [], []
    for top in ("adaptive_apex", "scripts", "tools"):
        for d, _, fs in os.walk(os.path.join(REPO, top)):
            for f in fs:
                if f.endswith(".py"):
                    t = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
                    if "universe_u" in t and re.search(r"git\W+(show|log|ls-files|cat-file)", t) and \
                            re.search(r"universe_u[^\n]{0,200}git|git[^\n]{0,200}universe_u", t):
                        code_git.append(os.path.relpath(os.path.join(d, f), REPO))
    for d, _, fs in os.walk(os.path.join(REPO, "tests")):
        for f in fs:
            if f.endswith(".py"):
                t = open(os.path.join(d, f), encoding="utf-8", errors="replace").read()
                for m in re.finditer(r"universe_u[^\n]*", t):
                    if re.search(r"\bW\b|stays_uncommitted|tracked_written|write-once", m.group(0)):
                        fixtures.append(os.path.relpath(os.path.join(d, f), REPO))
                        break

    # M6: session commits W needs, at the observed cadence
    batches = sorted(set(added.values()))
    span_d = (max(batches) - min(born.values())) / DAY if batches else 0
    acts_per_year = round(len(batches) * 365 / span_d, 1) if span_d else None

    def summ(d):
        v = list(d.values())
        return {"n": len(v), "median_d": round(st.median(v), 2), "mean_d": round(st.fmean(v), 2),
                "max_d": round(max(v), 2), "file_days": round(sum(v), 1)}

    res = {
        "measured_at_utc": dt.datetime.fromtimestamp(now, dt.timezone.utc).isoformat(),
        "files_on_disk": len(disk), "files_committed": len(added),
        "M1_exposure_unforbidden": {"W": summ(w_exp), "E_explicit_replay": summ(ee_exp), "E_glob": "0 by construction if M5 is zero"},
        "M2_history_gap_forbidden": {"W_until_commit": summ(w_exp), "E_until_snapshot_replay": summ(e_gap),
                                     "evidence_snapshots": len(ev),
                                     "first_snapshot": dt.datetime.fromtimestamp(ev[0], dt.timezone.utc).isoformat() if ev else None},
        "M2_since_the_branch_exists": {"files": len(e_gap_post),
                                       "E_until_snapshot": summ(e_gap_post) if e_gap_post else None,
                                       "W_until_commit_same_files": summ(w_post) if w_post else None,
                                       "snapshot_intervals_d": [round(x, 2) for x in intervals]},
        "M2_note": "E's replay counts snapshots that existed; before the first snapshot (2026-10-12) the gap runs to it",
        "M3_storage": {"distinct_blobs": len(blobs), "files": len(disk),
                       "compressed_bytes_all": sum(blobs.values()),
                       "annualised_compressed_bytes_at_newest_size": int(per_year),
                       "same_for_both_arms": "the blobs are the same; W puts them on the main branch, E on the evidence branch"},
        "M4_readers": {"code_needing_tracked": code_git, "fixtures_using_family_as_W": sorted(set(fixtures))},
        "M5_glob": {"pattern": GLOB, "paths_ever_born_checked": len(paths), "matched": len(matched),
                    "collateral": collateral},
        "M6_acts": {"W_commit_batches": len(batches), "span_days": round(span_d, 1), "W_per_year": acts_per_year,
                    "E_per_year": 0},
        "per_file": {p: {"born": dt.datetime.fromtimestamp(b, dt.timezone.utc).isoformat()[:19],
                         "W_exposure_d": round(w_exp[p], 2), "E_explicit_d": round(ee_exp[p], 2),
                         "E_snapshot_gap_d": round(e_gap[p], 2)} for p, b in sorted(born.items())},
    }
    json.dump(res, open(os.path.join(HERE, "results.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_file"}, indent=1))


if __name__ == "__main__":
    main()
