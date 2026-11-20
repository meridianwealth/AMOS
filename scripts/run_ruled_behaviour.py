"""F246 / CL-920: run the ruled-behaviour PLANTS (`adaptive_apex/health/ruled_behaviour.py`) in an export of
ONE commit and record what the citing tests did, beside their own untouched baseline (the healthy twin).

    py -3.14 scripts/run_ruled_behaviour.py --prereg SHA [--commit SHA] [--only ID,ID] [--workers 4]
                                             [--run-on DATE] [--no-record] [--keep]

The export is `governance/release.export` (tracked files only, no link onto any live store, `legend`
left out). For each binding ruling with a citing test node: every function that cites the ruling is gutted
in turn, and every declared plant is applied in turn; ONLY that ruling's nodes are run; the file is put back
after each run. One row per (ruling, plant) is appended through `locked_append.append_line` to
`artifacts/ruled_behaviour/history.jsonl` of THIS tree, with the fingerprints of the site and of each test
file a failing node lives in, as they are in the commit. `--run-on` is a parameter, never the clock inside
the grading (S8); its default is today's UTC date, read once here at the edge.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import git_env                    # noqa: E402
from adaptive_apex.governance.locked_append import append_line  # noqa: E402
from adaptive_apex.health import ruled_behaviour as rb          # noqa: E402

BATCH = 60            # nodes per pytest call: a Windows command line holds about 32,000 characters


def _env(work: str) -> dict:
    env = git_env.scrubbed(GIT_OPTIONAL_LOCKS="0", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                           GIT_CEILING_DIRECTORIES=os.path.dirname(work), AMOS_NO_LIVE_CLAUDE="1")
    env.pop("PYTEST_ADDOPTS", None)
    return env


def _node_of(tc) -> str:
    cls, name = tc.get("classname", ""), tc.get("name", "").split("[")[0]
    f = tc.get("file")
    parts = cls.split(".")
    # xunit1 gives `file`; without it the classname is the dotted module, plus the class for a method
    if f:
        f = f.replace("\\", "/")
        mod = f[:-3].replace("/", ".")
        rest = cls[len(mod) + 1:] if cls.startswith(mod + ".") else ""
    else:
        k = next((i for i in range(len(parts), 0, -1) if parts[i - 1].startswith("test_")), len(parts))
        f, rest = "/".join(parts[:k]) + ".py", ".".join(parts[k:])
    return f"{f}::{rest}::{name}" if rest else f"{f}::{name}"


def run_nodes(work: str, nodes, scratch: str, tag: str, timeout: int = 1800) -> dict:
    """node -> (state, first failure message), from pytest's own junit file, for `nodes` run in `work`."""
    out = {}
    nodes = list(nodes)
    for b in range(0, len(nodes), BATCH):
        xml = os.path.join(scratch, f"{tag}_{b}.xml")
        argv = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist",
                "--confcutdir", work, f"--basetemp={os.path.join(scratch, 'bt_' + tag + '_' + str(b))}",
                f"--junitxml={xml}", "-o", "junit_family=xunit1"] + nodes[b: b + BATCH]
        try:
            subprocess.run(argv, cwd=work, env=_env(work), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            for n in nodes[b: b + BATCH]:
                out.setdefault(n, ("failed", "TIMEOUT"))
            continue
        try:
            cases = list(ET.parse(xml).getroot().iter("testcase"))
        except (OSError, ET.ParseError):
            cases = []
        for tc in cases:
            state, msg = "passed", ""
            for ch in tc:
                if ch.tag in ("failure", "error"):
                    state, msg = "failed", (ch.get("message") or "")
                    break
                if ch.tag == "skipped":
                    state = "skipped"
            node = _node_of(tc)
            if out.get(node, ("", ""))[0] != "failed":        # a parametrised node fails if any case does
                out[node] = (state, msg)
    return out


def plants_of(work: str, texts: dict, only=None, declared=None) -> list:
    """Every (ruling, kind, path, target, declared plant or None, nodes) to run, read from the export."""
    ids = [r for r in texts if not only or r in only]
    links = rb.test_links(work, ids)
    sites = rb.code_sites(work, ids)
    by_ruling = {}
    for d in rb.standing(rb.DECLARED if declared is None else declared, texts):
        by_ruling.setdefault(d.ruling_id, []).append(d)
    jobs = []
    for rid in ids:
        mine = by_ruling.get(rid, [])
        nodes = sorted(set(links[rid].nodes) | {n for d in mine for n in d.nodes})
        if not nodes:
            continue
        for path, fn in sites[rid]:
            jobs.append((rid, "gut", path, fn, None, tuple(links[rid].nodes)))
        for d in mine:
            jobs.append((rid, "edit", d.path, rb.declared_key(d).split("::", 1)[1], d, tuple(nodes)))
    return jobs


def run_job(work: str, scratch: str, baseline: dict, job, tag: str) -> dict:
    rid, kind, path, target, d, nodes = job
    row = {"ruling": rid, "kind": kind, "path": path, "plant": rb.plant_key(kind, path, target),
           "nodes": len(nodes), "fp_site": rb.fingerprint(work, path)}
    fp = Path(work, path)
    green = [n for n in nodes if baseline.get(n, ("", ""))[0] == "passed"]
    if not fp.is_file():
        return dict(row, outcome="SITE_MISSING")
    orig = fp.read_bytes()
    text = orig.decode("utf-8")
    crlf = "\r\n" in text
    src = text.replace("\r\n", "\n")
    mutated = rb.gut(src, target) if kind == "gut" else rb.apply_declared(src, d)
    if mutated is None:
        return dict(row, outcome="NOT_APPLICABLE")
    if not green:
        return dict(row, outcome="NO_GREEN_NODE")
    planted_bytes = (mutated.replace("\n", "\r\n") if crlf else mutated).encode("utf-8")
    try:
        fp.write_bytes(planted_bytes)
        planted = run_nodes(work, green, scratch, tag)
    finally:
        fp.write_bytes(orig)
    outcome, failed = rb.grade({n: s for n, (s, _m) in baseline.items()}, planted, green)
    files = sorted({n.split("::")[0] for n in failed})
    return dict(row, outcome=outcome, green_nodes=len(green), failed=failed[:12],
                fp_tests={f: rb.fingerprint(work, f) for f in files})


def run(work: str, scratch: str, texts: dict, only=None, workers: int = 1, say=print, declared=None) -> tuple:
    """(rows, baseline, the nodes not green untouched). `work` is an export this function may write in; with `workers` > 1 it is copied
    once per extra worker so no two runs share a file."""
    jobs = plants_of(work, texts, only, declared)
    nodes = sorted({n for j in jobs for n in j[5]})
    baseline = run_nodes(work, nodes, scratch, "baseline", timeout=7200)
    red = sorted(n for n in nodes if baseline.get(n, ("absent", ""))[0] not in ("passed", "skipped"))
    say(f"baseline (the untouched twin): {len(nodes)} node(s), "
        f"{sum(1 for n in nodes if baseline.get(n, ('', ''))[0] == 'passed')} passed, {len(red)} not green")
    works = [work]
    for i in range(1, max(1, min(workers, len(jobs)))):
        w = os.path.join(scratch, f"w{i}")
        shutil.copytree(work, w)
        works.append(w)

    def shard(i: int) -> list:
        got = []
        for k, job in enumerate(jobs):
            if k % len(works) == i:
                row = run_job(works[i], scratch, baseline, job, f"p{k}")
                say(f"{k + 1}/{len(jobs)} {row['ruling']} {row['plant']} {row['outcome']}")
                got.append((k, row))
        return got
    with ThreadPoolExecutor(max_workers=len(works)) as ex:
        done = [x for part in ex.map(shard, range(len(works))) for x in part]
    return [row for _k, row in sorted(done, key=lambda x: x[0])], baseline, red


def _remove(path: str) -> None:
    def retry(func, target, _exc):
        try:
            os.chmod(target, 0o700)
            func(target)
        except OSError:
            pass
    shutil.rmtree(path, onerror=retry)


def main(argv=None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--prereg", required=True, help="the commit of the pre-registration this run is recorded under")
    a.add_argument("--commit", default="HEAD")
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=4)
    a.add_argument("--run-on", default=_dt.datetime.now(_dt.timezone.utc).date().isoformat())
    a.add_argument("--no-record", action="store_true")
    a.add_argument("--keep", action="store_true")
    args = a.parse_args(argv)
    from adaptive_apex.governance import release as R
    commit = subprocess.run(["git", "rev-parse", args.commit], cwd=REPO, capture_output=True, text=True,
                            env=git_env.scrubbed()).stdout.strip()
    if not commit:
        print(f"REFUSED: {args.commit} is not a commit of this repository")
        return 2
    scratch = tempfile.mkdtemp(prefix="rb_", dir=os.environ.get("AMOS_RB_SCRATCH") or None)
    work = os.path.join(scratch, "x")
    try:
        R.export(REPO, commit, Path(work), on=_dt.date.fromisoformat(args.run_on), junctions=(), exclude=("legend",))
        texts = rb.binding_texts()
        only = {r for r in args.only.split(",") if r.strip()} or None
        rows, _baseline, red = run(work, scratch, texts, only, args.workers)
        for n in red:
            print(f"NOT GREEN UNTOUCHED (cannot kill, left out): {n}")
    finally:
        if not args.keep:
            _remove(scratch)
    for row in rows:
        row.update(run_on=args.run_on, commit=commit, prereg=args.prereg)
    if not args.no_record:
        hist = os.path.join(REPO, rb.HISTORY)
        os.makedirs(os.path.dirname(hist), exist_ok=True)
        for row in rows:
            append_line(hist, json.dumps(row, sort_keys=True))
        print(f"recorded {len(rows)} row(s): {rb.HISTORY}")
    by = {}
    for row in rows:
        by[row["outcome"]] = by.get(row["outcome"], 0) + 1
    print(json.dumps(by, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
