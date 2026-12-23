"""I41 HC-FIX-BLAST — what ELSE did this change move? (ruling R-24 (b))

THE GAP, NAMED (R3). A fix lands on its own test and the full suite. Neither
says which OTHER questions the nightly answers differently because of it: a
fix to one lens that shifts a second lens's reading ships green, and the
first anyone hears of it is a receipt the next morning. "The fixes are
precise and they don't break anything else" (Hussain, addendum 549) needs a
reading, not a belief.

WHAT THIS DOES. Two copies of the estate, both with tonight's live stores:
  BEFORE   the tracked files as they are at a git revision (HEAD by default),
           taken with `git archive` — never a stash, never a checkout;
  AFTER    the working tree as it is now, or a second revision (--after).
The real nightly runs in each (same run day, same seed) and the receipts are
diffed per question: outcome moved, question appeared, question vanished.
The tool LISTS; it does not grade — a moved question is intended or it is a
finding, and the commit's addendum must say which (the pin in
tests/test_fix_blast.py reads the artifact against the newest addendum).

A fix with an empty blast beyond the questions it claims has not broken
anything else, as far as the nightly can tell. A fix that moves an
unclaimed question has, by definition.

Usage:
    python scripts/fix_blast.py [--base HEAD] [--after REV | --commit SHA]
                                [--run-on YYYY-MM-DD] [--seed 7]
                                [--out artifacts/fix_blast/<run_on>_<base>-<after|wt>.json]
F20 / CL-1088 (2026-12-07): --after REV builds the AFTER copy from a revision
exactly as BEFORE is built; --commit SHA is --base SHA^ --after SHA. A landed
commit on the shared trunk is blasted alone, not with every peer commit after
it. The artifact records `after` and `after_sha` (null: the working tree).
Writes the diff; prints the moved questions.

F66 / CL-1561 (2026-12-23, session A2): the record was named by RUN DAY and
opened with "w", so a second blast the same day (another commit, another
session) TRUNCATED and replaced a committed record (measured: A13's
b3dc8413 record replaced by A2's blast of e2fbe9d1, 2026-12-22). The default
name now carries both sides (`record_name`: <run_on>_<base>-<after|wt>.json),
and every write goes through `gate_report.write_record` (`write_result`): a
new record is created whole, an identical re-run writes nothing, and a
differing run never replaces an existing record - it goes to scratch and
stderr says how to keep it. An `--out` under the artifacts folder gets the
same guard; one elsewhere is written as before.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import gate_report, git_env, repo_watch  # noqa: E402
from adaptive_apex.health import benchmark as bm              # noqa: E402

NIGHTLY = os.path.join("scripts", "run_health_checker.py")


def _remove(path: str) -> None:
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def _env(work: str) -> dict:
    """CL-358 (2026-10-23): the copy carries its OWN repository
    (`git_env.private_clone`, made before the nightly runs), so the child
    gets NO GIT_DIR. Before this, GIT_DIR named the LIVE .git and a harness's
    scratch commit landed on the live branch (fb81af0)."""
    return git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8",
                            PYTHONDONTWRITEBYTECODE="1")


#: What the revision supplies: CODE. Everything else — the stores under
#: data/, and config/, which holds files the daemons rewrite
#: (instrument_universe_discovered.yaml grew 4,394 uncommitted lines on
#: 2026-10-03) — comes from the live tree in BOTH copies, so the diff is the
#: code's. A fix to config is the operator's to blast with --include-config.
CODE_DIRS = ("adaptive_apex", "scripts", "tools", "tests")


def tracked_at(rev: str, dest: str, include_config: bool) -> List[str]:
    """The tracked CODE at ``rev`` under ``dest`` via `git archive` (never a
    stash, never a checkout). Returns the extracted paths. `git archive`
    stamps every file with the commit time; the caller restores the live
    tree's mtimes so age-based readings do not differ by construction."""
    # F20 / CL-1101 (2026-12-07): the names come from the REVISION's own tree (`git ls-tree REV`), never from
    # the working tree's index. Before, `git ls-files` on the working tree named root files the revision did not
    # carry (git archive: "pathspec did not match", the blast could not run) and missed root files the revision
    # carried but the working tree had since deleted (a before-copy short of its own code, silently).
    at_rev = subprocess.run(["git", "ls-tree", "-z", "--name-only", rev],
                            cwd=REPO, capture_output=True, text=True, check=True).stdout.split(chr(0))
    at_rev = [n for n in at_rev if n]
    roots = [d for d in list(CODE_DIRS) + (["config"] if include_config else []) if d in at_rev]
    # F20 / CL-1068: root *.md files are RECORDS (the ledger, CLAUDE.md, POINTERS.md: append-only stores the
    # nightly watches), not code; both copies take them from the working tree, as `make_estate_copy` does
    roots += [n for n in at_rev if n.lower().endswith((".py", ".yaml", ".yml", ".txt"))
              and not n.startswith(("~$", ".env"))]
    tar = os.path.join(dest, "_rev.tar")
    with open(tar, "wb") as fh:
        subprocess.run(["git", "archive", "--format=tar", rev, *roots],
                       cwd=REPO, stdout=fh, check=True)
    names = []
    with tarfile.open(tar) as tf:
        names = [m.name for m in tf.getmembers() if m.isfile()]
        tf.extractall(dest)
    os.remove(tar)
    return names


def make_before(live: str, dest: str, rev: str, include_config: bool = False,
                stores: str = None) -> None:
    """A copy whose code is the revision's and whose stores — and config,
    unless asked — are tonight's, with the live tree's file times.

    F20 / CL-1068 (2026-12-04; research/R-CL1068-fix-blast-noise-floor.md):
    the before-copy IS the after-copy's builder, `benchmark.make_estate_copy`,
    with the revision's code laid over it. Until now this function rebuilt the
    copy by hand and missed what the builder learned later: the live
    append-only baseline (CL-896), the stores' births and the copy scope
    (CL-931). From CL-993 (both copies on the live stores) every blast moved
    the same 110 `ARCH.append_only` stores SKIPPED -> GREEN, whatever the
    change. One builder makes the two copies differ in code only.

    F20 / CL-993 (2026-11-30): ``data/`` comes from ``stores`` (default
    `benchmark.stores_root(live)`, the §28.F live tree)."""
    bm.make_estate_copy(live, dest, stores=stores)
    # the code is the revision's: the working tree's code goes, the revision's comes in
    for d in CODE_DIRS + (("config",) if include_config else ()):
        p = os.path.join(dest, d)
        if os.path.isdir(p):
            _remove(p)
    for n in os.listdir(dest):
        p = os.path.join(dest, n)
        if os.path.isfile(p) and n.lower().endswith((".py", ".yaml", ".yml", ".txt")):
            os.remove(p)
    names = tracked_at(rev, dest, include_config)
    for rel in names:
        src = os.path.join(live, rel)
        if os.path.exists(src):
            st = os.stat(src)
            os.utime(os.path.join(dest, rel), (st.st_atime, st.st_mtime))
    # F105 (CL-375): the before-copy carries tonight's stores but never their
    # authority. `make_estate_copy` scrubs already; this runs again AFTER the
    # revision's overlay, so nothing the overlay lays down can carry it either.
    from adaptive_apex.runtime.money_path import scrub_copy
    scrub_copy(dest)


def changed_files(rev: str, after: Optional[str] = None) -> List[str]:
    """Tracked files that differ between the revision and the AFTER side.

    With ``after`` None the after side is the working tree, untracked files
    included — in a shared tree, not all of them are this change's; the reader
    attributes. F20 / CL-1088: with ``after`` a revision, the diff is between
    two commits and nothing else, so the list IS the change's."""
    if after is not None:
        out = subprocess.run(["git", "diff", "--name-only", "-z", rev, after, "--"] + list(CODE_DIRS),
                             cwd=REPO, capture_output=True, text=True, check=True).stdout.split(chr(0))
        return sorted(n for n in out if n)
    out = subprocess.run(["git", "diff", "--name-only", rev, "--"] + list(CODE_DIRS),
                         cwd=REPO, capture_output=True, text=True).stdout.split()
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--"] + list(CODE_DIRS),
                               cwd=REPO, capture_output=True, text=True).stdout.split()
    return sorted(set(out) | {u + " (untracked)" for u in untracked})


def sides(base: Optional[str], after: Optional[str], commit: Optional[str]):
    """F20 / CL-1088: which two trees a blast compares, as (base, after).

    ``after`` None means the working tree (the default, as before). A builder
    whose commit has landed on a moving trunk names it: ``--commit SHA`` is
    ``--base SHA^ --after SHA``, the commit alone, whatever peers landed after
    it. ``--commit`` with ``--base`` or ``--after`` is refused: two answers to
    one question."""
    if commit is not None:
        if base is not None or after is not None:
            raise SystemExit("fix_blast: --commit names both sides; do not pass --base or --after with it")
        return commit + "^", commit
    return (base or "HEAD"), after


def rev_sha(rev: str) -> str:
    """The short sha ``rev`` names, or '' when git cannot resolve it."""
    return subprocess.run(["git", "rev-parse", "--short", "--verify", "--quiet", rev + "^{commit}"],
                          cwd=REPO, capture_output=True, text=True).stdout.strip()


def run_nightly(work: str, run_on: str, seed: str) -> dict:
    if not os.path.isdir(os.path.join(work, ".git")):
        git_env.private_clone(REPO, work)        # CL-358: the copy's own history
    t0 = time.time()
    r = subprocess.run([sys.executable, NIGHTLY, "--run-on", run_on, "--seed", seed],
                       cwd=work, env=_env(work), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return {"rc": r.returncode, "seconds": round(time.time() - t0, 1),
            "stderr_tail": r.stderr[-600:]}


def receipts_for(work: str, run_on: str) -> Dict[str, str]:
    """question_id -> outcome for the run day, last receipt per question."""
    out: Dict[str, str] = {}
    path = os.path.join(work, "data", "health", "harness_ledger.jsonl")
    if not os.path.exists(path):
        return out
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("run_on") == run_on and r.get("checker") != "CAPABILITY":
                out[str(r.get("question_id"))] = str(r.get("outcome"))
    return out


#: Questions coupled to LIVE state or to the clock rather than to the code:
#: they move between any two runs and say nothing about the change. Found
#: on the first reading (2026-10-03): the daemon fingerprint compares the
#: copy's code with the daemons actually running, so a copy at an older
#: revision always differs; a liveness age crosses a day boundary between
#: runs a minute apart. Listed apart, never counted as the change's.
#: F20 / CL-1068: `WATCH.heartbeat` reads the copy's FROZEN watcher heartbeat
#: against the run's wall clock (GREEN within 15 minutes); the after-copy's
#: nightly starts about 1.9 hours after the before-copy's, so it crossed the
#: line on every blast since the copies carried the live stores (2026-12-02).
STATE_COUPLED = ("HC.daemon_code", "WATCH.heartbeat")

#: F74 / CL-1628 (2026-12-23): question FAMILIES coupled to live state, by
#: prefix. `HC.governance.assignments.*` reads the dispatch board: one question
#: per held cluster (`STALL.F123-...`, `SECOND_LOOK.F197-...`), so the question
#: SET itself changes with the board between the two copies' nightlies, not
#: with the commit. Measured: f236_402a4214_2026-12-23 had 55 such rows in
#: appeared/vanished and `moved` empty; every one SKIPPED on both sides. They
#: stay on the record under `set_aside`, never dropped; they are not the
#: change's to name.
STATE_COUPLED_PREFIXES = ("HC.governance.assignments.",)


def state_coupled(q: str) -> bool:
    """True for a question coupled to live state rather than to the code."""
    return q in STATE_COUPLED or q.startswith(STATE_COUPLED_PREFIXES)


def blast(before: Dict[str, str], after: Dict[str, str],
          after2: Optional[Dict[str, str]] = None) -> dict:
    """The diff before -> after, less the NOISE: questions that differ between
    two runs of the SAME code (after vs after2) move on their own and are
    listed apart; state-coupled questions likewise, whether they moved,
    appeared or vanished (F74 / CL-1628)."""
    noise = set()
    if after2 is not None:
        noise = {q for q in set(after) | set(after2) if after.get(q) != after2.get(q)}
    moved_all = {q: {"before": before[q], "after": after[q]}
                 for q in sorted(set(before) & set(after)) if before[q] != after[q]}
    moved = {q: v for q, v in moved_all.items() if q not in noise and not state_coupled(q)}
    set_aside = {q: dict(v, why=("flaps between two runs of the same code" if q in noise
                                 else "coupled to live state, not to the code"))
                 for q, v in moved_all.items() if q in noise or state_coupled(q)}
    for q in sorted(set(after) ^ set(before)):
        if q not in noise and state_coupled(q):
            set_aside[q] = {"before": before.get(q, "ABSENT"), "after": after.get(q, "ABSENT"),
                            "why": "coupled to live state, not to the code"}
    appeared = sorted(q for q in set(after) - set(before)
                      if q not in noise and not state_coupled(q))
    vanished = sorted(q for q in set(before) - set(after)
                      if q not in noise and not state_coupled(q))
    return {"moved": moved, "set_aside": set_aside, "noise": sorted(noise),
            "appeared": appeared, "vanished": vanished,
            "questions_before": len(before), "questions_after": len(after),
            "reading": reading(before, after)}


def unnamed_in_ledger(ledger_text: str, record_name: str, record: dict) -> Optional[List[str]]:
    """R-24 (b), read per record (F74 / CL-1628): the questions `record` moved,
    made appear or made vanish, less the state-coupled ones, that NO ledger
    section citing `record_name` names. A section is one `## Addendum` heading
    to the next, so a dated note appended at the ledger's end is read under the
    addendum it sits in. None when no section cites the record at all.

    Replaces the reading "the newest record by FILE NAME against the NEWEST
    addendum": that made whichever session wrote the next addendum inherit
    another session's blast rows, curable only by being the ledger's last
    writer (b82b4862 did so for 402a4214, and held until addendum 1940)."""
    rows = [q for q in (list(record.get("moved", {})) + list(record.get("appeared", []))
                        + list(record.get("vanished", []))) if not state_coupled(q)]
    heads = [m.start() for m in re.finditer(r"\n## Addendum ", ledger_text)]
    sections = []
    start = 0
    while True:
        i = ledger_text.find(record_name, start)
        if i < 0:
            break
        s = max([h for h in heads if h < i], default=0)
        e = min([h for h in heads if h > i], default=len(ledger_text))
        sections.append(ledger_text[s:e])
        start = e
    if not sections:
        return None if rows else []
    body = "".join(sections)
    return [q for q in rows if q not in body]


def reading(before: Dict[str, str], after: Dict[str, str], rcs=(0, 0)) -> str:
    """F20 / CL-1068: is this blast a READING at all? A side that answered no
    question, or a nightly that failed, compares nothing: cl1001_2026-11-30
    answered 0 questions with both nightlies at rc 1 and was cited as "moved
    0". Such a blast says NOT A READING, never an empty move list."""
    why = []
    if any(rc != 0 for rc in rcs):
        why.append(f"a nightly failed (rc before {rcs[0]}, after {rcs[1]})")
    if not before:
        why.append("the before-copy answered 0 questions")
    if not after:
        why.append("the after-copy answered 0 questions")
    return ("NOT A READING: " + "; ".join(why)) if why else "READING"


def record_name(run_on: str, base_sha: str, after_sha: Optional[str]) -> str:
    """The default record's file name: the run day AND both sides, so two
    blasts on one day (another commit, another session) are two records, not
    one record replaced (F66 / CL-1561). The working tree as the AFTER side is
    `wt`: it has no commit, and its blast is a reading of uncommitted code."""
    return f"{run_on}_{base_sha[:8]}-{after_sha[:8] if after_sha else 'wt'}.json"


def write_result(result: dict, out: Optional[str] = None) -> str:
    """Write the blast `result` to `out` (default: the artifacts folder under
    `record_name`) through `gate_report.write_record`, which never replaces an
    existing record holding other text (S6; F66 / CL-1561). Returns the path
    that now holds this run's text: the record, or a scratch copy when a
    record with other text was already there."""
    if out is None:
        out = os.path.join(REPO, "artifacts", "fix_blast",
                           record_name(result["run_on"], result["base_sha"], result["after_sha"]))
    text = json.dumps(result, indent=1, sort_keys=True)
    return str(gate_report.write_record(text, out))


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=None, help="the BEFORE revision (default HEAD)")
    ap.add_argument("--after", default=None,
                    help="the AFTER revision (default: the working tree). F20 / CL-1088: pin it to isolate a "
                         "landed commit from peers' commits after it")
    ap.add_argument("--commit", default=None,
                    help="shorthand for --base COMMIT^ --after COMMIT: this commit's blast alone")
    ap.add_argument("--run-on", default=_dt.date.today().isoformat())
    ap.add_argument("--seed", default="7")
    ap.add_argument("--out", default=None)
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--include-config", action="store_true",
                    help="take config/ from the revision too (a config fix's blast)")
    args = ap.parse_args()
    args.base, args.after = sides(args.base, args.after, args.commit)
    base_sha = rev_sha(args.base)
    after_sha = rev_sha(args.after) if args.after is not None else None
    if not base_sha or (args.after is not None and not after_sha):
        print(f"fix_blast: cannot resolve {args.base if not base_sha else args.after} to a commit")
        return 2
    after_name = args.after if args.after is not None else "working tree"
    scratch = tempfile.mkdtemp(prefix="fix_blast_")
    before_dir, after_dir = os.path.join(scratch, "before"), os.path.join(scratch, "after")
    try:
        make_before(REPO, before_dir, args.base, args.include_config)
        if args.after is None:
            bm.make_estate_copy(REPO, after_dir)
        else:
            # F20 / CL-1088: the AFTER side is built exactly as the BEFORE side, from its own revision
            make_before(REPO, after_dir, args.after, args.include_config)
        rb = run_nightly(before_dir, args.run_on, args.seed)
        ra = run_nightly(after_dir, args.run_on, args.seed)
        b = receipts_for(before_dir, args.run_on)
        a = receipts_for(after_dir, args.run_on)
        # the noise pair: the after-copy run again, same code, same inputs
        ra2 = run_nightly(after_dir, args.run_on, args.seed)
        a2 = receipts_for(after_dir, args.run_on)
        result = {"run_on": args.run_on, "seed": args.seed, "base": args.base, "base_sha": base_sha,
                  "after": after_name, "after_sha": after_sha,
                  "code_files_differing": changed_files(args.base, args.after),
                  "before_run": rb, "after_run": ra, "after_run_2": ra2, **blast(b, a, a2),
                  "reading": reading(b, a, (rb["rc"], ra["rc"])),
                  "basis": "the real nightly on two estate copies with tonight's stores: "
                           f"code at the base revision vs {'the working tree' if args.after is None else 'the after revision ' + after_sha}"}
        out = write_result(result, args.out)          # F66 / CL-1561: never over a record
        if result["reading"] != "READING":
            print(f"FIX BLAST {base_sha}: {result['reading']}")
        print(f"FIX BLAST {base_sha} -> {after_sha or 'working tree'}, run day {args.run_on}: "
              f"{len(result['moved'])} moved beyond noise, {len(result['appeared'])} appeared, "
              f"{len(result['vanished'])} vanished, {len(result['set_aside'])} set aside "
              f"(before rc={rb['rc']} {rb['seconds']}s, after rc={ra['rc']} {ra['seconds']}s)")
        for q, v in result["moved"].items():
            print(f"  MOVED     {q}: {v['before']} -> {v['after']}")
        for q in result["appeared"]:
            print(f"  APPEARED  {q}: {a[q]}")
        for q in result["vanished"]:
            print(f"  VANISHED  {q}: was {b[q]}")
        for q, v in result["set_aside"].items():
            print(f"  set aside {q}: {v['before']} -> {v['after']} ({v['why']})")
        if result["noise"]:
            print(f"  noise (flaps run to run): {', '.join(result['noise'])}")
        print(f"  code differing from {base_sha}: {', '.join(result['code_files_differing'][:12])}"
              + (" …" if len(result["code_files_differing"]) > 12 else ""))
        print("written:", out)
        return 0 if result["reading"] == "READING" else 1
    finally:
        if not args.keep:
            _remove(scratch)


if __name__ == "__main__":
    with repo_watch.watched("fix_blast", REPO):      # CL-358: report mode
        rc = main()
    raise SystemExit(rc)
