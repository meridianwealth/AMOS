"""Run the suite SEALED, in two lanes, from one commit — CL-378 (F106 `SEALED-SUITE`, 2026-10-23).

**THE GAP, NAMED BEFORE THE BUILD (R3).** The estate had no way to run its own
suite isolated. Every run happened in a tree whose `data/` IS the live store
(the working copy, or a release whose `data/` is a junction onto it), so a run
could write the stores the loops were writing, and its verdict on a code test
moved with whatever the loops had just written. The one isolated run that
existed was a session's scratch harness (`research/SPLIT-breaktest.md` §0),
rebuilt by hand each time, and in it 123 tests failed or skipped for want of
live content with nothing saying which ones those were.

**WHAT THIS DOES.** `run(live, commit)` exports ONE commit twice with
`release.export` — the export the release model already proves byte for byte
against the commit's tree:
  - the HERMETIC lane: tracked files only (`data/` is the commit's fixtures,
    no junction), every write outside the work folder refused by
    `research/write_fence.py` in every Python process, live-state tests
    deselected BY NAME (`suite_lanes`);
  - the LIVE lane: the same commit with `data/` and `artifacts/` junctioned
    onto the live tree, running ONLY the declared live-state tests, every
    store write refused by `suite_store_guard` (both junction spellings) and
    every write outside the work folder refused by the fence;
under an allow-list environment (no `GIT_*` but git's own keep-list, a
`GIT_CEILING_DIRECTORIES` at the work folder, a sandbox HOME and TEMP, no
`.env` — the export never carries one), against a COMMITTED copy of the vault
(`vault_path.committed_copy`). It returns one record: per lane the counts with
`collected` from the result file, every skip and failure by name with its
message, the lane report the conftest wrote (what it deselected), the
partition check (the two lanes' kept sets are disjoint and cover the
collection), and every fence refusal.

**WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE.** The live lane still RUNS the
live-state checks (the contrary source, the ML Test Score, A: checks on
serving data are worth keeping as monitoring), read-only and against the same
commit's code; the record says which commit and which vault commit graded
each lane; and it is the harness the release gate and the MC gate share.

**LIMITS, STATED.** The fence and the store guard are PEP 578 audit hooks,
"not a sandbox" (PEP 578, A): a non-Python child is not mediated (git is held
by the ceiling and the scrubbed environment only). The live lane reads stores
the loops are writing: two live-lane runs can differ, by design. The record is
written only where the caller says (`out`), never into a live store.
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import json
import os
import shutil
import site
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence

from adaptive_apex.governance import git_env, release as R, suite_lanes as LN
from adaptive_apex.governance import suite_store_guard as sg

PASSED, FAILED, ERROR, SKIPPED = "passed", "failed", "error", "skipped"
#: The suite exactly as the release gate runs it, less the paths, which each lane adds.
#: F118 / CL-877: every test runs under F140's per-test deadline (`test_deadline`), loaded from the
#: plugin's own folder (`environment` appends it to PYTHONPATH), so a test that never returns is cut
#: and named instead of holding the lane to its whole-lane `timeout` and reading INCOMPLETE unnamed.
BASE_ARGV = ("-m", "pytest", "-p", "amos_test_deadline", "-q", "-p", "no:cacheprovider", "-rfEs",
             "-o", "junit_family=xunit1")
#: Environment names carried from the caller; everything else is dropped.
KEEP_ENV = ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "NUMBER_OF_PROCESSORS",
            "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "OS", "SYSTEMDRIVE",
            "PROGRAMDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "COMMONPROGRAMFILES",
            # F118 / CL-877: the operator's one-run override of the per-test deadline
            "AMOS_TEST_DEADLINE_S")
LANE_REPORT_ENV = "AMOS_SUITE_LANE_REPORT"
GUARD_DIR = "guard"
FENCE_DIR = "fence"


# ------------------------------------------------------------ result files
def outcomes(junit) -> Optional[Dict[str, dict]]:
    """{nodeid: {"outcome", "message"}} from one JUnit (xunit1) file; None when absent.

    The nodeid is rebuilt as pytest prints it (file, classes, name). The
    message is kept because a SKIP's reason is what says whether it skipped
    for want of live content."""
    p = Path(junit)
    if not p.is_file():
        return None
    try:
        root = ET.parse(p).getroot()
    except ET.ParseError:
        return None
    out: Dict[str, dict] = {}
    for tc in root.iter("testcase"):
        name, cls, f = tc.get("name", ""), tc.get("classname", ""), (tc.get("file") or "").replace("\\", "/")
        mod = f[:-3].replace("/", ".") if f.endswith(".py") else ""
        classes = cls[len(mod) + 1:].split(".") if mod and cls.startswith(mod + ".") else []
        nodeid = "::".join([f or cls, *[c for c in classes if c], name])
        oc, msg = PASSED, ""
        for ch in tc:
            if ch.tag == "error":
                oc, msg = ERROR, ch.get("message") or ""
            elif ch.tag == "failure" and oc != ERROR:
                oc, msg = FAILED, ch.get("message") or ""
            elif ch.tag == "skipped" and oc == PASSED:
                oc, msg = SKIPPED, ch.get("message") or ""
        # a teardown error is a second <testcase> of the same id: the worse wins
        prev = out.get(nodeid)
        rank = {PASSED: 0, SKIPPED: 1, FAILED: 2, ERROR: 3}
        if prev is None or rank[oc] > rank[prev["outcome"]]:
            out[nodeid] = {"outcome": oc, "message": msg[:300]}
    return out


def counts(oc: Mapping[str, dict]) -> Dict[str, int]:
    c = {k: 0 for k in (PASSED, FAILED, ERROR, SKIPPED)}
    for v in oc.values():
        c[v["outcome"]] += 1
    c["collected"] = len(oc)
    return c


# ------------------------------------------------------------ environment
def guard_source(seal_root, work, extra_roots=(), lane: str = "") -> str:
    """The `sitecustomize` every Python process of a lane loads: the write
    fence over the work folder and any `extra_roots` (a hermetic lane's
    scrubbed COPY, which its junctions reach), with CL-233's coordination
    allowance (lock sidecars, existing folders), its record dumped per process
    at exit; and the store guard over the lane's stores in every child
    (`suite_store_guard.ENV_LANE_ROOTS`).
    The live tree is never a root: a write that reaches it through a junction
    is refused and named (measured 2026-10-23: the fence over the work folder
    alone refused 277 writes into the copy, a runner defect, fixed here)."""
    roots = [str(work), *map(str, extra_roots)]
    # CL-411's residue (F106, 2026-10-27): the guard modules are compiled
    # from the export's source and registered under their OWN module names,
    # but the parent package `adaptive_apex` is never imported. Importing
    # `adaptive_apex.research.write_fence` here bound `adaptive_apex` in every
    # child, so a test's own temporary package could not load
    # (`run_module_selftest`: ModuleNotFoundError, reproduced). Registering
    # under the tree names keeps ONE module and ONE state with the tree's
    # tests (`suite_store_guard`'s "one hook, one record"): private names
    # were tried and REFUSED by measurement, 15 guard and fence tests failed.
    # `write_fence`'s one tree import is read from `sys.modules`, so it binds
    # no parent either. LIMITS, stated: every guard module is still LOADED in
    # every child, so an import-closure measurement inside a sealed lane sees
    # them; and a test's `write_fence.arm/disarm` still re-points the lane's
    # fence for its worker, as before.
    src = {name: str(Path(seal_root) / rel) for name, rel in (
        ("adaptive_apex.research.pool_witness", "adaptive_apex/research/pool_witness.py"),
        ("adaptive_apex.research.write_fence", "adaptive_apex/research/write_fence.py"),
        ("adaptive_apex.governance.suite_store_guard", "adaptive_apex/governance/suite_store_guard.py"))}
    pw_import = "from adaptive_apex.research.pool_witness import _allowed_child, _argv, _writes"
    pw_read = ("_allowed_child, _argv, _writes = (lambda _m: (_m._allowed_child, _m._argv, _m._writes))"
               "(__import__('sys').modules['adaptive_apex.research.pool_witness'])")
    return (
        "import atexit, json, os, sys, types\n"
        "def _amos_load(name, path, rewrite=()):\n"
        "    text = open(path, encoding='utf-8').read()\n"
        "    for old, new in rewrite:\n"
        "        if old not in text:\n"
        "            raise ImportError(f'sealed guard: {name} no longer carries {old!r}')\n"
        "        text = text.replace(old, new)\n"
        "    mod = types.ModuleType(name)\n"
        "    mod.__file__ = path\n"
        "    sys.modules[name] = mod\n"
        "    exec(compile(text, path, 'exec'), mod.__dict__)\n"
        "    return mod\n"
        f"_amos_load('adaptive_apex.research.pool_witness', {src['adaptive_apex.research.pool_witness']!r})\n"
        f"_wf = _amos_load('adaptive_apex.research.write_fence', {src['adaptive_apex.research.write_fence']!r},\n"
        f"               (({pw_import!r}, {pw_read!r}),))\n"
        f"_wf.arm({roots!r}, coordination=True)\n"
        "def _dump():\n"
        "    rec = _wf.disarm()\n"
        "    if rec['refused'] or rec['unmediated']:\n"
        f"        d = os.path.join({str(work)!r}, {FENCE_DIR!r}, {lane!r})\n"
        "        try:\n"
        "            os.makedirs(d, exist_ok=True)\n"
        "            with open(os.path.join(d, f'{os.getpid()}.json'), 'w', encoding='utf-8') as fh:\n"
        "                json.dump({'argv': sys.argv[:4], 'refused': rec['refused'],\n"
        "                           'unmediated': rec['unmediated'][:20]}, fh)\n"
        "        except Exception:\n"
        "            pass\n"
        "atexit.register(_dump)\n"
        f"_sg = _amos_load('adaptive_apex.governance.suite_store_guard', {src['adaptive_apex.governance.suite_store_guard']!r})\n"
        "_sg.child_bootstrap()\n")


def environment(work: Path, seal_root: Path, vault: Optional[Path], lane: str,
                base: Optional[Mapping[str, str]] = None) -> Dict[str, str]:
    """An ALLOW-LIST environment: nothing of the caller's but `KEEP_ENV`."""
    src = dict(os.environ if base is None else base)
    env = {k: v for k, v in src.items() if k.upper() in KEEP_ENV}
    home, tmp = work / "home", work / "tmp" / lane
    for d in (home / "AppData" / "Roaming", home / "AppData" / "Local", tmp):
        d.mkdir(parents=True, exist_ok=True)
    env.update({
        "HOME": str(home), "USERPROFILE": str(home),
        "APPDATA": str(home / "AppData" / "Roaming"), "LOCALAPPDATA": str(home / "AppData" / "Local"),
        "TEMP": str(tmp), "TMP": str(tmp),
        # the interpreter's packages (xdist among them) are user-site installed
        "PYTHONUSERBASE": src.get("PYTHONUSERBASE") or site.getuserbase(),
        "PYTHONPATH": str(work / GUARD_DIR), "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "GIT_CEILING_DIRECTORIES": str(work), "GIT_CONFIG_NOSYSTEM": "1",
        LN.ENV_LANE: lane, LANE_REPORT_ENV: str(work / f"lane_{lane}.json"),
        # CL-411's residue (F106, 2026-10-27): every child guards the LANE's
        # stores, the two the pytest processes guard through `conftest.py`.
        # This was `AMOS_SUITE_STORE_GUARD=1`, whose default is the child's
        # cwd, so an executor test's child running in the TEST's temporary
        # estate had that estate's own store refused (measured: 9 of 115
        # sealed failures). A global `AMOS_SUITE_STORE_ROOTS` was tried and
        # REFUSED by measurement: it overrides the roots of tests that arm
        # their own children (2 new failures).
        sg.ENV_LANE_ROOTS: os.pathsep.join(str(seal_root / d) for d in sg.STORE_DIRS),
    })
    if vault is not None:                         # the vault resolver's own gate environment
        from adaptive_apex.governance import vault_path as VP
        env = VP.gate_env(vault, env)
    from adaptive_apex.governance import test_deadline as TDL     # F118 / CL-877, appended after the guard
    return git_env.scrubbed(TDL.with_plugin_path(env))


# ------------------------------------------------------------ history
def carry_history(live, root: Path, commit: str, excluded: Sequence[str] = ()) -> dict:
    """Give a hermetic export the repository's history UP TO `commit`, at
    `root/.git`, through `git_env.private_clone` (CL-358's one safe primitive):
    a private clone, HEAD detached at `commit`, its index read from it.

    CL-411's residue (F106, 2026-10-27): an export carries no `.git`, so every
    test that reads history (ancestry, `git log -S`, `ls-files`,
    `check-ignore`, `git show <old>:path`) failed in the hermetic lane: 22 in
    both of two samples, plus about nine more by reading. History up to a
    commit is a function of that commit, not live state, so carrying it keeps
    the lane hermetic; the live repository is never written. The clone takes
    `core.autocrlf` explicitly because the lane runs with
    `GIT_CONFIG_NOSYSTEM`, where the export's line endings would otherwise
    read as modified. Paths the export `excluded` (the hermetic lane leaves out
    `legend/`) are marked skip-worktree in the clone's index, so their absence
    is declared rather than read as a deletion. Returns the git dir and
    whether `status` is clean,
    which the record carries so a dirty carry is seen, never assumed."""
    gd = git_env.private_clone(live, root)
    env = git_env.scratch_env(root)
    for args in (["config", "core.autocrlf", "true"],
                 ["update-ref", "--no-deref", "HEAD", commit],
                 ["read-tree", "HEAD"]):
        git_env._git(["--git-dir", str(gd), "--work-tree", str(root), *args], root, env)
    if excluded:
        listed = git_env._git(["--git-dir", str(gd), "ls-files", "--", *excluded], root, env)
        if listed.strip():
            subprocess.run(["git", "--git-dir", str(gd), "--work-tree", str(root),
                            "update-index", "--skip-worktree", "--stdin"],
                           input=listed.encode("utf-8"), cwd=str(root), env=env, check=True,
                           capture_output=True)          # bytes: text mode writes CRLF on Windows
    st = git_env._git(["--git-dir", str(gd), "--work-tree", str(root),
                       "status", "--porcelain", "--untracked-files=no"], root, env)
    return {"git_dir": str(gd), "commit": commit, "clean": not st.strip(),
            "modified": st.splitlines()[:20]}


# ------------------------------------------------------------ the run
def _pytest(root: Path, python: str, argv: Sequence[str], env: Mapping[str, str],
            timeout: Optional[float]) -> dict:
    t0 = time.monotonic()
    try:
        p = subprocess.run([python, *argv], cwd=str(root), env=dict(env), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
        rc, tail = p.returncode, (p.stdout or "")[-4000:] + (p.stderr or "")[-2000:]
        from adaptive_apex.governance.suite_compare import deadline_dump
        dump = deadline_dump(p.stderr)            # F118 / CL-877: the stack of a test the deadline cut
    except subprocess.TimeoutExpired as e:
        rc, tail, dump = None, f"timed out after {timeout} s: {str(e)[:200]}", None
    return {"exit": rc, "seconds": round(time.monotonic() - t0, 1), "tail": tail, "deadline_dump": dump}


def lane_argv(work: Path, lane: str, workers: int, extra: Sequence[str] = (),
              select: Sequence[str] = ()) -> List[str]:
    """`select` (F234 / CL-837): the test files or node ids this lane is limited to, handed
    to pytest by file (`pytest_launch.selection_args`); empty means the whole suite, as before.
    The lane still deselects by declaration, so a live lane limited to a file runs exactly the
    declared live-state tests in it."""
    what = ["tests/"]
    if select:
        from adaptive_apex.governance import pytest_launch as PL
        d = work / "tmp" / lane
        d.mkdir(parents=True, exist_ok=True)
        what = PL.selection_args([str(x).replace("\\", "/") for x in select], d)
    a = [*BASE_ARGV, *what, "--basetemp", str(work / "tmp" / lane / "bt"),
         "--junitxml", str(work / f"junit_{lane}.xml")]
    if workers > 1:
        # F157 / CL-653: the serial-only tests stay out of the pool in EVERY
        # lane alike (so the two lanes' collections still partition one
        # collection) and the lane that keeps one runs it after (`serial_argv`)
        a += ["-n", str(workers), "--dist", "worksteal", *LN.parallel_deselect()]
    return a + list(extra)


def selected(nodes: Sequence[str], select: Sequence[str]) -> List[str]:
    """F234 / CL-837: the `nodes` a selection holds (by node id or by file); every node when
    there is no selection. A limited lane owes its serial tail only for what it selected."""
    if not select:
        return list(nodes)
    sel = {str(x).replace("\\", "/") for x in select}
    return [n for n in nodes if n in sel or n.split("::", 1)[0] in sel]


def serial_argv(work: Path, lane: str, nodes: Sequence[str]) -> List[str]:
    """F157 / CL-653: the lane's serial tail - the serial-only tests this lane
    keeps, in one process, with their own result file. Before this the promotion
    ran them inside the 16-worker pool they were deselected from elsewhere."""
    return [*BASE_ARGV, "--basetemp", str(work / "tmp" / lane / "bt_serial"),
            "--junitxml", str(work / f"junit_{lane}_serial.xml"), *nodes]


def fence_record(work: Path, lane: str = "") -> List[dict]:
    """Every process's fence refusals, for one lane (or every lane)."""
    d = work / FENCE_DIR / lane if lane else work / FENCE_DIR
    out = []
    for f in sorted(d.rglob("*.json")) if d.is_dir() else []:
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            out.append({"unreadable": f.name})
    return out


def exemption_check(root: Path, report_path: Path, kept: Sequence[str]) -> dict:
    """Which exempted tests (`tests/live_store_exemptions.json`) RAN in this lane
    and made no exempted write — stale entries the list must lose — read from
    the per-process files the conftest writes beside the lane report."""
    ex_p = Path(root) / "tests" / "live_store_exemptions.json"
    ex = json.loads(ex_p.read_text(encoding="utf-8")).get("tests", {}) if ex_p.is_file() else {}
    hit = set()
    for f in sorted(Path(report_path).parent.glob(Path(report_path).name + ".exempted.*.json")):
        try:
            hit |= set(json.loads(f.read_text(encoding="utf-8")).get("hit") or [])
        except (OSError, ValueError):
            pass
    def covers(entry: str, node: str) -> bool:      # suite_store_guard._exempt_match's node rule
        return (node == entry or node.split("[", 1)[0] == entry
                or ("::" not in entry and node.startswith(entry + "::")))
    ran_entries = {k for k in ex if any(covers(k, n) for n in kept)}
    hit_entries = {k for k in ex if any(covers(k, h) for h in hit)}
    return {"entries": len(ex), "ran": len(ran_entries), "hit": len(hit_entries),
            "hit_names": sorted(hit_entries),
            "stale": sorted(ran_entries - hit_entries)}


def partition_check(lanes: Mapping[str, dict]) -> dict:
    """The two lanes' kept sets are disjoint and their union is the collection,
    read from the lane reports each conftest wrote (the collection BEFORE the
    lane's deselection)."""
    h, lv = lanes.get(LN.HERMETIC, {}).get("report"), lanes.get(LN.LIVE, {}).get("report")
    if not h or not lv:
        return {"ok": False, "why": "a lane wrote no lane report"}
    hk, lk = set(h.get("kept_names") or []), set(lv.get("kept_names") or [])
    coll = set(h.get("collected_names") or [])
    ok = (not (hk & lk)) and (hk | lk) == coll and coll == set(lv.get("collected_names") or [])
    return {"ok": ok, "collected": len(coll), "hermetic": len(hk), "live": len(lk),
            "overlap": sorted(hk & lk)[:20], "uncovered": sorted(coll - hk - lk)[:20]}


@contextlib.contextmanager
def _vault_copy(work: Path, use_vault: bool):
    if not use_vault:
        yield None
        return
    from adaptive_apex.governance import vault_path as VP
    src = VP.vault_root()
    if not src.is_dir():
        yield None
        return
    with VP.committed_copy(src, parent=work) as copy:
        yield copy


def run(live, commit: str = "HEAD", *, work=None, python: Optional[str] = None,
        lanes: Sequence[str] = (LN.HERMETIC, LN.LIVE), workers: int = 16,
        extra: Sequence[str] = (), timeout: Optional[float] = 3600,
        use_vault: bool = True, on: Optional[_dt.date] = None, keep: bool = False,
        hermetic_data=None, select: Sequence[str] = ()) -> dict:
    """Export `commit` and run the requested lanes. Returns the record.

    `select` (F234 / CL-837): limit every requested lane to these test files or node ids
    (`lane_argv`). The partition check compares two WHOLE lanes, so a limited run is one lane.

    `hermetic_data`: run the HERMETIC lane over that folder's `data/` and
    `artifacts/` (junctions onto a scrubbed COPY of the estate) instead of the
    commit's fixtures. It never names the live tree (refused): it exists so a
    gate can show the hermetic lane's outcomes do not move with store content."""
    live = Path(os.path.abspath(str(live)))
    python = python or sys.executable
    on = on or _dt.date(1970, 1, 1)          # the stamp's date only; never read in a decision
    work = Path(work) if work else Path(tempfile.mkdtemp(prefix="amos-sealed-suite-"))
    work.mkdir(parents=True, exist_ok=True)
    full = subprocess.run(["git", "-C", str(live), "rev-parse", "--verify", f"{commit}^{{commit}}"],
                          capture_output=True, text=True, check=True,
                          env=git_env.scrubbed()).stdout.strip()
    if hermetic_data is not None:
        hd = os.path.normcase(os.path.realpath(str(hermetic_data)))
        if hd == os.path.normcase(os.path.realpath(str(live))):
            raise ValueError("hermetic_data names the live tree; the hermetic lane never reads it")
    if select and len(lanes) != 1:
        raise ValueError("a selection limits ONE lane; the partition check reads two whole lanes")
    rec: Dict[str, object] = {"commit": full, "work": str(work), "lanes": {}, "select": list(select),
                              "hermetic_data": str(hermetic_data) if hermetic_data else "commit fixtures"}
    roots: Dict[str, Path] = {}
    try:
        with _vault_copy(work, use_vault) as vault:
            rec["vault"] = str(vault) if vault else None
            if vault is not None:
                rec["vault_commit"] = subprocess.run(
                    ["git", "-C", str(vault), "rev-parse", "HEAD"], capture_output=True, text=True,
                    env=git_env.scrubbed()).stdout.strip()
            for lane in lanes:
                root = work / lane / R.release_id_for(full, on)
                if lane == LN.HERMETIC and hermetic_data is not None:
                    R.export(live, full, root, on=on, link_to=Path(str(hermetic_data)))
                elif lane == LN.HERMETIC:
                    R.export(live, full, root, on=on, junctions=(), exclude=("legend",))
                if lane == LN.HERMETIC:
                    # the export's stamp names the LIVE tree as its live root, and
                    # `live_root()` callers (the emitter, ledger readers) would READ
                    # the live tree from inside the sealed lane: measured 2026-10-23,
                    # 52 hermetic outcomes moved with it. A hermetic lane is its own root.
                    R.update_stamp(root, live_root=str(root), sealed_lane=LN.HERMETIC)
                    rec.setdefault("history", {})[lane] = carry_history(
                        live, root, full, excluded=() if hermetic_data is not None else ("legend",))
                else:
                    R.export(live, full, root, on=on, link_to=live)
                roots[lane] = root
                g = work / GUARD_DIR
                g.mkdir(exist_ok=True)
                fence_roots = (hermetic_data,) if (lane == LN.HERMETIC and hermetic_data is not None) else ()
                (g / "sitecustomize.py").write_text(guard_source(root, work, fence_roots, lane), encoding="utf-8")
                env = environment(work, root, vault, lane)
                run_ = _pytest(root, python, lane_argv(work, lane, workers, extra, select), env, timeout)
                oc = outcomes(work / f"junit_{lane}.xml")
                serial = (selected(LN.serial_tail(lane, LN.load(root)), select) if workers > 1 else [])
                if serial:
                    # its own lane report, so the pool's (which the partition
                    # check reads) is never overwritten by the tail's
                    tenv = dict(env, **{LANE_REPORT_ENV: str(work / f"lane_{lane}_serial.json")})
                    run_["serial"] = _pytest(root, python, serial_argv(work, lane, serial), tenv, timeout)
                    soc = outcomes(work / f"junit_{lane}_serial.xml")
                    run_["serial"]["nodes"] = serial
                    # a tail with no result file voids the lane: INCOMPLETE, never RAN
                    oc = None if (oc is None or soc is None) else {**oc, **soc}
                rep_p = work / f"lane_{lane}.json"
                rep = json.loads(rep_p.read_text(encoding="utf-8")) if rep_p.is_file() else None
                rec["lanes"][lane] = {
                    "root": str(root), "run": run_, "report": rep,
                    "exemptions": exemption_check(root, rep_p, (rep or {}).get("kept_names") or []),
                    "fence": fence_record(work, lane),
                    "counts": counts(oc) if oc is not None else None,
                    "status": "INCOMPLETE" if oc is None else "RAN",
                    "not_passed": {k: v for k, v in sorted((oc or {}).items())
                                   if v["outcome"] != PASSED},
                }
        rec["partition"] = partition_check(rec["lanes"]) if len(lanes) == 2 else None
        rec["fence"] = fence_record(work)
        return rec
    finally:
        for root in roots.values():
            for rel in R.JUNCTIONS:
                link = root / rel
                if R._is_junction(link):
                    with contextlib.suppress(Exception):
                        R.remove_junction(link)
        if not keep:
            # junctions are gone; nothing under the live tree can be walked
            shutil.rmtree(work / LN.HERMETIC, ignore_errors=True)
            shutil.rmtree(work / LN.LIVE, ignore_errors=True)
