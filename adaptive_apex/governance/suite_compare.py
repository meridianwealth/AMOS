"""CL-370 (F22): the regression-only gate's comparison, base and candidate
read in ONE run, item by item.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `tools/release.py` `_gate_body`
compared the candidate's FAILED names with the FAILED names stamped on the
previous release, recorded days earlier on other data, so:
  - an environment change read as regression (prod-18, research/SPLIT-
    breaktest.md section 4: identical code on two data roots, 121 false
    regressions, 60 of them GREEN->SKIP);
  - a test GREEN at base that SKIPPED or went MISSING at candidate was not
    counted at all;
  - a regression inside a test already failing at base was invisible and the
    gate said PASS (the fee-ladder plant: 115 to 173 base failures);
  - `collected` was parsed from a line `-q` with xdist never prints, so every
    stamp reads null.

**THE RULE (R-CL244-12 as prod-c5 is break-testing it; PREPARED 2026-10-23,
lands only on Hussain's ruling and is re-checked clause by clause against the
ruled text before it does):**
  - base and candidate run in ONE gate call on ONE environment; each side's
    fingerprint is recorded and a mismatch reads INCOMPARABLE, never PASS or
    FAIL;
  - a REGRESSION is an item GREEN at base and FAILED, ERROR, SKIPPED or
    MISSING at candidate, still so after one same-run retry of that item on
    each side;
  - an item that passes its candidate retry is FLAKY, and one whose base
    retry is not GREEN is UNSTABLE: both are NAMED, never counted;
  - the BLIND SPOT is every item not GREEN at base, reported by count and by
    name beside any verdict ("regressions possible but invisible");
  - `collected` is recorded on both sides, from the result file itself;
  - a side with no result file reads INCOMPLETE (CL-366's rule, kept).

Outcomes come from pytest's JUnit XML (`junit_family=xunit1`, which carries
each case's `file`), never from the terminal text. Pure functions plus one
runner; no clock is read in a decision (`seconds` is reported, never used).
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

PASSED, FAILED, ERROR, SKIPPED, MISSING = "passed", "failed", "error", "skipped", "missing"
GREEN = PASSED
PASS, FAIL, INCOMPARABLE, INCOMPLETE = "PASS", "FAIL", "INCOMPARABLE", "INCOMPLETE"
NONE, FLAKY, UNGATED = "NONE", "FLAKY", "UNGATED"
#: The order the statuses are decided in: the first that applies wins.
ORDER = (INCOMPARABLE, NONE, INCOMPLETE, FAIL, FLAKY, UNGATED, PASS)
#: The JUnit options every side runs with: `xunit1` keeps each case's file.
JUNIT_ARGS = ("-o", "junit_family=xunit1")


def outcomes_from_junit(path) -> Optional[Dict[str, str]]:
    """{nodeid: outcome} from one JUnit file, or None when there is none.

    The nodeid is rebuilt as pytest prints it: the case's `file`, then any
    classes left of the module in its `classname`, then its `name`."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        root = ET.parse(p).getroot()
    except ET.ParseError:
        return None
    out: Dict[str, str] = {}
    for tc in root.iter("testcase"):
        name, cls, f = tc.get("name", ""), tc.get("classname", ""), (tc.get("file") or "")
        f = f.replace("\\", "/")
        mod = f[:-3].replace("/", ".") if f.endswith(".py") else ""
        classes = cls[len(mod) + 1:].split(".") if mod and cls.startswith(mod + ".") else []
        nodeid = "::".join([f or cls, *[c for c in classes if c], name])
        tags = {ch.tag for ch in tc}
        out[nodeid] = (ERROR if "error" in tags else FAILED if "failure" in tags
                       else SKIPPED if "skipped" in tags else PASSED)
    return out


def run_side(root, python: str, argv: Sequence[str], *, env: Optional[Mapping[str, str]] = None,
             timeout: Optional[int] = None) -> dict:
    """One side's run inside `root`: pytest `argv` plus a JUnit file. Returns
    {"outcomes": {nodeid: outcome} or None, "collected": int or None,
    "exit": int or None, "seconds": float}."""
    import time
    with tempfile.TemporaryDirectory(prefix="suite_side_") as td:
        xml = Path(td) / "side.xml"
        cmd = [python, *argv, *JUNIT_ARGS, f"--junitxml={xml}"]
        t0 = time.monotonic()
        try:
            r = subprocess.run(cmd, cwd=os.fspath(root), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", env=dict(env) if env else None,
                               timeout=timeout)
            code = r.returncode
            dump = deadline_dump(r.stderr)
        except subprocess.TimeoutExpired:
            code, dump = None, None
        oc = outcomes_from_junit(xml)
    return {"outcomes": oc, "collected": len(oc) if oc is not None else None, "exit": code,
            "seconds": round(time.monotonic() - t0, 1), "deadline_dump": dump}


#: F118 / CL-860: faulthandler's header when `dump_traceback_later` fires ("Timeout (0:00:05)!").
DEADLINE_HEADER = "Timeout ("
DEADLINE_DUMP_CAP = 8000


def deadline_dump(stderr: Optional[str]) -> Optional[str]:
    """The stacks a per-test deadline printed in one side's run, from its first firing on (capped), or
    None. Each dump names the file, line and function the cut test was stuck in; under xdist the
    worker's stderr reaches the controller's, so a pool run carries it too."""
    if not stderr or DEADLINE_HEADER not in stderr:
        return None
    return stderr[stderr.index(DEADLINE_HEADER):][:DEADLINE_DUMP_CAP]


def suspects(base: Mapping[str, str], cand: Mapping[str, str]) -> List[str]:
    """Items GREEN at base and anything else (or absent) at candidate."""
    return sorted(k for k, v in base.items() if v == GREEN and cand.get(k, MISSING) != GREEN)


def compare(base: Optional[Mapping[str, str]], cand: Optional[Mapping[str, str]], *,
            base_fp: Optional[Mapping] = None, cand_fp: Optional[Mapping] = None,
            base_retry: Optional[Mapping[str, str]] = None,
            cand_retry: Optional[Mapping[str, str]] = None,
            quarantine: Iterable[str] = ()) -> dict:
    """The verdict and everything it rests on, decided in `ORDER`. Retries
    are the same-run re-reads of the suspects on each side; None means not
    retried. `quarantine` names items whose flaky or unstable first try may
    read PASS; any other such item reads FLAKY, which is never PASS."""
    out = {"collected": {"base": None if base is None else len(base),
                         "candidate": None if cand is None else len(cand)},
           "fingerprint": {"base": dict(base_fp or {}), "candidate": dict(cand_fp or {})}}
    if dict(base_fp or {}) != dict(cand_fp or {}):
        diff = sorted(k for k in set(base_fp or {}) | set(cand_fp or {})
                      if (base_fp or {}).get(k) != (cand_fp or {}).get(k))
        out.update(status=INCOMPARABLE, regressions=[], flaky=[], unstable=[],
                   blind_spot=sorted(k for k, v in (base or {}).items() if v != GREEN),
                   note=f"the two sides ran in different environments: {diff}")
        return out
    if base is not None and not base:
        out.update(status=NONE, regressions=[], flaky=[], unstable=[], blind_spot=[],
                   note="nothing selected at base: nothing measured, never PASS")
        return out
    if base is None or cand is None:
        out.update(status=INCOMPLETE, regressions=[], flaky=[], unstable=[], blind_spot=[],
                   note="no result file for the " + ("base" if base is None else "candidate"))
        return out
    regressions, flaky, unstable = [], [], []
    for k in suspects(base, cand):
        now = cand.get(k, MISSING)
        # an item a retry did not REPORT was not retried (a retry that matched
        # nothing returns an empty result), and an unretried suspect COUNTS;
        # reading it as "missing" made every suspect UNSTABLE and the gate
        # PASS on a real regression (plant, 2026-10-23)
        b2 = None if base_retry is None else base_retry.get(k)
        c2 = None if cand_retry is None else cand_retry.get(k)
        if b2 is not None and b2 != GREEN:
            unstable.append({"item": k, "candidate": now, "base_retry": b2})
        elif c2 == GREEN:
            flaky.append({"item": k, "candidate": now, "candidate_retry": c2})
        else:
            regressions.append({"item": k, "candidate": now, "candidate_retry": c2,
                                "retried": c2 is not None})
    blind = sorted(k for k, v in base.items() if v != GREEN)
    q = set(quarantine or ())
    unlisted = sorted(x["item"] for x in flaky + unstable if x["item"] not in q)
    status = (FAIL if regressions else FLAKY if unlisted
              else UNGATED if not any(v == GREEN for v in base.values()) else PASS)
    out.update(status=status, regressions=regressions, flaky=flaky, unlisted_flaky=unlisted,
               unstable=unstable, blind_spot=blind,
               blind_by_outcome={o: sum(1 for k in blind if base[k] == o)
                                 for o in (FAILED, ERROR, SKIPPED)},
               new_items=sorted(set(cand) - set(base)),
               # F118 / CL-422 (RULED by Hussain, ledger addendum 949): a NEW
               # item that fails in the candidate is NAMED here and never moves
               # the status - until CL-425's suite half is ruled, a new failure
               # measured on r20261027-21e165f was the export's missing `.git`
               # 21 times of 21, not code
               new_failing=sorted(k for k in set(cand) - set(base) if cand[k] in (FAILED, ERROR)),
               note=(f"regressions possible but invisible: {len(blind)} item(s) not GREEN at base"
                     if blind else "every base item GREEN"))
    return out


def fingerprint(root, python: str, *, vault: Optional[str] = None, data_root: Optional[str] = None,
                network: str = "open", stores: str = "open") -> dict:
    """What makes two sides comparable: the interpreter and its packages,
    the data root the side reads, and the vault commit. Never the code: the
    code is what differs."""
    import hashlib
    def _q(args):
        try:
            return subprocess.run([python, *args], cwd=os.fspath(root), capture_output=True,
                                  text=True, timeout=120).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return None
    freeze = _q(["-m", "pip", "freeze", "--all"])
    data = Path(data_root) if data_root else Path(root) / "data"
    try:
        data_real = os.path.normcase(os.path.realpath(data))
    except OSError:
        data_real = None
    return {"python": _q(["-c", "import sys; print(sys.version)"]),
            "packages": hashlib.sha256(freeze.encode()).hexdigest()[:16] if freeze else None,
            "data_root": data_real, "vault": vault, "network": network, "stores": stores}


def run_compared(base_root, cand_root, python: str, argv: Sequence[str], *,
                 env: Optional[Mapping[str, str]] = None, vault: Optional[str] = None,
                 data_root: Optional[str] = None, retry_cap: int = 200,
                 deny_network: bool = True, quarantine: Iterable[str] = (),
                 guard_stores: bool = True, serial: Sequence[str] = (),
                 deadline: bool = True) -> dict:
    """Both sides in this one call, then one same-run retry of the suspects
    on each side. More than `retry_cap` suspects is not retried item by item
    (an environment-sized difference is not flakiness): they stand, named.
    `deny_network` arms the network guard in BOTH sides' pytest as a plugin
    the gate itself supplies (`-p`, on `PYTHONPATH`), never through either
    side's own conftest: the base is an OLDER commit and may not carry the
    guard at all, so arming it through code under test would leave the base's
    network open while both fingerprints read "denied" (found checking the
    ruled text, 2026-10-23). The network is an input no fingerprint can hold.
    `guard_stores` (CL-378, F106) arms the live-store write guard the same
    way, so neither side's tests can write the `data/` and `artifacts/` both
    sides reach through junctions onto the live tree; the base's own conftest
    predates the guard, so only the gate can arm it there.
    `serial` (F157 / CL-653) names tests kept OUT of each side's parallel pool
    and run serially on that side afterwards, on the same verdict: their
    outcomes join the side's before the comparison, and a serial suspect is
    retried serially. A deselection with no such tail read PASS vacuously.
    `deadline` (F118 / CL-860) runs every test of both sides under F140's
    per-test deadline (`test_deadline`), supplied by the gate like the guards:
    the plugin's own folder on PYTHONPATH and `-p amos_test_deadline`, because
    the base is an older commit that may not carry it. Before, one test that
    never returned held a release build 2.7 h and nothing named it; now that
    test's worker is cut at the deadline, the test reads failed (or the side
    INCOMPLETE, never PASS), and the stack it was stuck in is kept in
    `runs[side]["deadline_dump"]`."""
    env = dict(env if env is not None else os.environ)
    serial = [str(n) for n in serial]
    argv = list(argv)
    plugin_dir = None
    plugins = ([GUARD_PLUGIN] if deny_network else []) + ([STORE_GUARD_PLUGIN] if guard_stores else [])
    if plugins:
        plugin_dir = tempfile.mkdtemp(prefix="suite_net_guard_")
        if deny_network:
            _write_guard_plugin(plugin_dir)
        if guard_stores:
            _write_store_guard_plugin(plugin_dir)
        env["PYTHONPATH"] = plugin_dir + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        argv = _with_plugin(argv, plugins)
    if deadline:
        from adaptive_apex.governance import test_deadline as TDL
        env = TDL.with_plugin_path(env)
        argv = _with_plugin(argv, [TDL.PLUGIN_ARGS[1]])
    net = "denied" if deny_network else "open"
    stores = "guarded" if guard_stores else "open"
    fp_b = fingerprint(base_root, python, vault=vault, data_root=data_root, network=net, stores=stores)
    fp_c = fingerprint(cand_root, python, vault=vault, data_root=data_root, network=net, stores=stores)
    pool = [*argv, *[x for n in serial for x in ("--deselect", n)]]
    b = run_side(base_root, python, pool, env=env)
    c = run_side(cand_root, python, pool, env=env)
    tails = {}
    if serial:
        b, tails["base"] = _with_tail(b, run_side(base_root, python, [*_serial_argv(argv), *serial], env=env))
        c, tails["candidate"] = _with_tail(c, run_side(cand_root, python, [*_serial_argv(argv), *serial], env=env))
    br = cr = None
    sus = suspects(b["outcomes"] or {}, c["outcomes"] or {}) if b["outcomes"] and c["outcomes"] else []
    if sus and len(sus) <= retry_cap and fp_b == fp_c:
        br = _retry(base_root, python, argv, sus, serial, env)
        # only items PRESENT at candidate: one id pytest cannot find makes it
        # refuse the whole batch (measured: one MISSING item voided every retry)
        present = [k for k in sus if k in c["outcomes"]]
        cr = _retry(cand_root, python, argv, present, serial, env) if present else {}
    res = compare(b["outcomes"], c["outcomes"], base_fp=fp_b, cand_fp=fp_c,
                  base_retry=br, cand_retry=cr, quarantine=quarantine)
    keep = ("collected", "exit", "seconds", "deadline_dump")
    res["runs"] = {"base": {k: b.get(k) for k in keep},
                   "candidate": {k: c.get(k) for k in keep},
                   "retried": len(sus) if br is not None else 0, "suspects": len(sus),
                   "serial": {"nodes": serial, **tails}}
    res["candidate_outcomes"] = c["outcomes"]
    if plugin_dir:
        import shutil
        shutil.rmtree(plugin_dir, ignore_errors=True)
    return res


def _serial_argv(argv: Sequence[str]) -> List[str]:
    """F157 / CL-653: the side's own options with the test paths, the worker
    pool and every deselection dropped: the serial tail runs the named items
    in one process."""
    out, a, i = [], list(_retry_argv(argv)), 0
    while i < len(a):
        if a[i] in ("-n", "--dist", "--deselect"):
            i += 2
            continue
        out.append(a[i])
        i += 1
    return out


def _with_tail(side: dict, tail: dict):
    """(the side with its serial tail's outcomes joined, the tail's record).
    A tail that wrote no result file voids the side (INCOMPLETE, never PASS),
    except pytest's usage error for an id it cannot find (exit 4): an older
    base that lacks a newer serial test measures nothing for it, which the
    comparison reads as a NEW item, never a pass."""
    rec = {k: tail[k] for k in ("collected", "exit", "seconds")}
    if side.get("outcomes") is None:
        return side, rec
    toc = tail.get("outcomes")
    if toc is None and tail.get("exit") != 4:
        return dict(side, outcomes=None, collected=None), dict(rec, voided=True)
    joined = {**side["outcomes"], **(toc or {})}
    return dict(side, outcomes=joined, collected=len(joined)), rec


def _retry(root, python: str, argv: Sequence[str], items: Sequence[str],
           serial: Sequence[str], env) -> Optional[Dict[str, str]]:
    """One same-run retry of `items`: the pool's in its own options, a
    serial-only item serially (F157 / CL-653: the pool's options carry no
    deselection, but a serial item retried in the pool is the condition it was
    kept out of). None when no retry wrote a result file."""
    ser = set(serial)
    pool_items = [k for k in items if k not in ser]
    ser_items = [k for k in items if k in ser]
    got: List[Optional[Dict[str, str]]] = []
    if pool_items:
        got.append(run_side(root, python, [*_retry_argv(argv), *pool_items], env=env)["outcomes"])
    if ser_items:
        got.append(run_side(root, python, [*_serial_argv(argv), *ser_items], env=env)["outcomes"])
    if all(g is None for g in got):
        return None
    out: Dict[str, str] = {}
    for g in got:
        out.update(g or {})
    return out


#: The plugin module name the gate puts on both sides' PYTHONPATH.
GUARD_PLUGIN = "amos_suite_net_guard"


def _write_guard_plugin(directory: str) -> str:
    """A self-contained copy of `suite_net_guard`, armed on import, that
    either side's pytest loads with `-p`; it imports nothing from the tree
    under test, so an older base cannot lack it."""
    from adaptive_apex.governance import suite_net_guard as NG
    src = Path(NG.__file__).read_text(encoding="utf-8") + "\n\ninstall()\n"
    path = Path(directory) / f"{GUARD_PLUGIN}.py"
    path.write_text(src, encoding="utf-8")
    return str(path)


def _with_plugin(argv: Sequence[str], plugins: Sequence[str] = (GUARD_PLUGIN,)) -> List[str]:
    """`argv` with `-p <plugin>` for each plugin after `-m pytest` (or first, without it)."""
    a = list(argv)
    i = a.index("pytest") + 1 if "pytest" in a else 0
    flags = [x for p in plugins for x in ("-p", p)]
    return a[:i] + flags + a[i:]


#: CL-378 (F106): the live-store write guard, supplied by the gate to both sides.
STORE_GUARD_PLUGIN = "amos_suite_store_guard"


def _write_store_guard_plugin(directory: str) -> str:
    """A self-contained copy of `suite_store_guard`, armed on import over the
    side's own `data/` and `artifacts/` (its cwd), under BOTH spellings of the
    junction. It imports nothing from the tree under test (pinned by
    `tests/test_suite_store_guard.py`), so an older base cannot lack it."""
    from adaptive_apex.governance import suite_store_guard as SG
    src = Path(SG.__file__).read_text(encoding="utf-8") + "\n\ninstall()\n"
    path = Path(directory) / f"{STORE_GUARD_PLUGIN}.py"
    path.write_text(src, encoding="utf-8")
    return str(path)


def _retry_argv(argv: Sequence[str]) -> List[str]:
    """The side's own options with the test PATHS dropped, so the retry runs
    the named items only."""
    out, skip = [], False
    for a in argv:
        if skip:
            out.append(a)
            skip = False
            continue
        if a in ("-m", "-n", "--dist", "--deselect", "-p", "-o"):
            out.append(a)
            skip = True
            continue
        if a.startswith("-"):
            out.append(a)
    return out


#: R-CL244-12's quarantine (RULED 2026-10-23, addendum 869): "any session may
#: add a test to the quarantine list with a named reason, in a committed file
#: the gate reads". The gate reads it from the CANDIDATE's export (a commit),
#: never from a working tree. `{nodeid: {"reason": ..., "added": ..., "by": ...}}`.
QUARANTINE_FILE = ("adaptive_apex", "governance", "suite_quarantine.json")


def load_quarantine(root) -> dict:
    """{"accepted": [...], "refused": [...], "file": path or None}. An entry
    without a non-empty `reason` is REFUSED and named, never honoured."""
    import json
    path = Path(root).joinpath(*QUARANTINE_FILE)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"accepted": [], "refused": [], "file": None}
    ok = sorted(k for k, v in data.items() if isinstance(v, dict) and str(v.get("reason") or "").strip())
    return {"accepted": ok, "refused": sorted(set(data) - set(ok)), "file": str(path)}
