"""MC gate for F139 / CL-554: test selection, the gate record and the durations store.

R24: the recall figure (0.95), the arm rule and the regex's retirement rule were
committed BEFORE any replay, in `research/R-CL554-suite-time-build.md` §2 (ae245438).

    py -3.14 scripts/mc_cl554_suite_time.py                 # the gate: plants, and the replay on record
    py -3.14 scripts/mc_cl554_suite_time.py --replay        # the replay over git history (minutes)
    py -3.14 scripts/mc_cl554_suite_time.py --dynamic       # the 60-test dynamic sample (minutes)

The default mode is quick on purpose: this gate is selected whenever the close's
machinery changes, and a gate that takes an hour would be what this build exists
to remove. The long modes write `artifacts/mc_cl554_suite_time/`, and the default
mode reads that record against the selector's version, so a selector changed
without a new replay reads RED.

PLANTS, each on a small repository built here (no live store is read):
  P1 the closure stops at direct imports
  P2 the verdict key ignores the gate file's digest (the note's B4)
  P3 a RED is read from the record
  P4 a GREEN crosses a day (`gate_verdicts.CROSS_DAY_REUSE` set back to True). R-CL604-1 (Hussain, "yes",
     ledger addendum 1113) replaced the plant "the key ignores the date of a dated gate": with no GREEN crossing a
     day the date key decides nothing a lookup can see, so that plant could not fire
  P5 a gate declaring live state is read from the record
  P6 the durations collector overwrites a phase instead of summing
  P7 string edges dropped: a test running a script as a child is not selected
"""
from __future__ import annotations

import argparse
import io
import json
import os
import random
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_verdicts as GV  # noqa: E402
from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import import_graph as IG  # noqa: E402
from adaptive_apex.governance import test_durations as TD  # noqa: E402
from adaptive_apex.governance import test_select as TS  # noqa: E402

RECORD_DIR = REPO / "artifacts" / "mc_cl554_suite_time"
PREREG_COMMIT = "ae24543896da5e468581886380cb19eb2c6f3387"
START = "e9d17888cab02f72436ef5384cd91b53e3fa5fbb"
N_COMMITS = 200
ACCEPTED_RECALL = 0.95
LOWER_BOUND = 0.90
MIN_N = 29
TIE_POINTS = 0.02
DYNAMIC_N = 60
DYNAMIC_SEED = 554
TREE = ("adaptive_apex", "scripts", "tools", "tests", "conftest.py")


def _git(*a, cwd=REPO, binary=False):
    r = subprocess.run(["git", *a], cwd=str(cwd), capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        raise RuntimeError(f"git {a[0]}: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


# ------------------------------------------------------------- the events
def co_change_events(start=START, n=N_COMMITS):
    out = []
    log = _git("log", "--first-parent", "--name-status", "--format=@%H %P", start)
    sha, parents, rows = None, [], []

    def flush():
        if not sha or not parents:
            return
        tests = [p for st, p in rows if st == "M" and p.startswith("tests/test_") and p.endswith(".py")]
        src = [p for st, p in rows if st == "M" and p.endswith(".py")
               and p.startswith(("adaptive_apex/", "scripts/", "tools/"))]
        if tests and src:
            changed = sorted(p for _st, p in rows if not (p.startswith("tests/test_") and p.endswith(".py")))
            out.append({"commit": sha, "parent": parents[0], "tests": sorted(tests), "changed": changed})

    for line in log.splitlines():
        if line.startswith("@"):
            flush()
            if len(out) >= n:
                return out[:n]
            parts = line[1:].split()
            sha, parents, rows = parts[0], parts[1:], []
        elif "\t" in line:
            bits = line.split("\t")
            rows.append((bits[0][0], bits[-1]))
    flush()
    return out[:n]


def nightly_events(chain=None):
    p = Path(chain) if chain else (git_env.live_repo() / "data" / "governance" / "promotion_acts.jsonl")
    rows = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            e = json.loads(line).get("event") or {}
            if e.get("commit"):
                rows.append((e["commit"], {x for x in e.get("new_failures") or [] if not x.startswith("gate:")}))
    out = []
    for (c0, f0), (c1, f1) in zip(rows, rows[1:]):
        fresh = sorted({x.split("::")[0] for x in f1 - f0})
        if fresh and c0 != c1:
            changed = [x for x in _git("diff", "--name-only", c0, c1).splitlines()
                       if not (x.startswith("tests/test_") and x.endswith(".py"))]
            out.append({"commit": c1, "parent": c1, "tests": fresh, "changed": changed, "from": c0})
    return out


def _extract(commit, where):
    data = _git("archive", "--format=tar", commit, *TREE, binary=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(where, filter="data")


def _regex(changed, root):
    from adaptive_apex.governance import handoff_check as HC
    return set(HC.select_tests(changed, tests_dir=Path(root) / "tests"))


def replay_one(ev):
    """Every arm's reading of one event set, on the event's own tree."""
    with tempfile.TemporaryDirectory(prefix="cl554_") as td:
        _extract(ev["parent"], td)
        sc = TS.scan(td)
        res = {}
        for arm in TS.ARMS:
            idx = TS.Index(td, arm, scanned=sc)
            sel = TS.select(ev["changed"], index=idx)
            res[arm] = {"selected": len(sel["tests"]), "of": sel["of"],
                        "hit": sorted(t for t in ev["tests"] if t in set(sel["tests"])),
                        "whole": bool(sel["whole_suite"])}
        # F139 / CL-574 (R-F139 §6, H2): the shipped arm read again under the STATIC harness, so a
        # narrowed harness can be checked for the events it loses
        idx = TS.Index(td, TS.ARM, scanned=sc)
        idx.harness = TS.harness(Path(td), idx.imports, idx.text, rule="static", graph=idx.graph)
        sel = TS.select(ev["changed"], index=idx)
        res["static_harness"] = {"hit": sorted(t for t in ev["tests"] if t in set(sel["tests"])),
                                 "whole": bool(sel["whole_suite"]), "selected": len(sel["tests"])}
        rx = _regex(ev["changed"], td)
        of = res["all"]["of"]
        res["regex"] = {"selected": len(rx), "of": of, "hit": sorted(t for t in ev["tests"] if t in rx),
                        "whole": False}
    return {"commit": ev["commit"], "tests": ev["tests"], "changed": ev["changed"], "arms": res}


def _lower_bound(hits, n, alpha=0.05):
    """One-sided Clopper-Pearson lower bound, by bisection on the binomial tail."""
    if n == 0:
        return 0.0
    if hits == 0:
        return 0.0
    from math import comb

    def tail(p):
        return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(hits, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if tail(mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


def read_arms(results):
    out = {}
    for arm in TS.ARMS + ("regex",):
        n = hits = 0
        fracs = []
        missed = []
        for r in results:
            a = r["arms"][arm]
            fracs.append(a["selected"] / max(1, a["of"]))
            n += len(r["tests"])
            hits += len(a["hit"])
            missed += [{"commit": r["commit"][:10], "test": t} for t in r["tests"] if t not in a["hit"]]
        out[arm] = {"n": n, "hits": hits, "recall": hits / n if n else None,
                    "lower": _lower_bound(hits, n), "median_fraction": _median(fracs), "missed": missed}
    return out


def pick_arm(arms):
    """The pre-registered rule 1: smallest median fraction among arms at the
    accepted recall; within the tie band, the arm with more edges."""
    ok = [a for a in TS.ARMS if (arms[a]["recall"] or 0) >= ACCEPTED_RECALL]
    if not ok:
        return max(TS.ARMS, key=lambda a: (arms[a]["recall"] or 0, TS.ARMS.index(a)))
    best = min(arms[a]["median_fraction"] for a in ok)
    near = [a for a in ok if arms[a]["median_fraction"] - best <= TIE_POINTS]
    return max(near, key=TS.ARMS.index)


def retire_regex(arm, arms, nightly):
    a = arms[arm]
    missed_nightly = [t for r in nightly for t in r["tests"] if t not in r["arms"][arm]["hit"]]
    return ((a["recall"] or 0) >= ACCEPTED_RECALL and a["lower"] >= LOWER_BOUND
            and a["n"] >= MIN_N and not missed_nightly), missed_nightly


def run_replay() -> dict:
    co = co_change_events()
    night = nightly_events()
    print(f"{len(co)} co-change commit(s), {sum(len(e['tests']) for e in co)} event(s); "
          f"{len(night)} nightly pair(s), {sum(len(e['tests']) for e in night)} event(s)", flush=True)
    with ProcessPoolExecutor(max_workers=12) as ex:
        res_c = list(ex.map(replay_one, co))
        res_n = list(ex.map(replay_one, night))
    arms = read_arms(res_c + res_n)
    arm = pick_arm(arms)
    retire, missed_n = retire_regex(arm, arms, res_n)
    union = sum(len(set(r["arms"][arm]["hit"]) | set(r["arms"]["regex"]["hit"])) for r in res_c + res_n)
    total = arms[arm]["n"]
    rec = {"selector_version": TS.VERSION, "prereg": PREREG_COMMIT, "start": START,
           "arms": arms, "arm_by_rule": arm, "regex_retired_by_rule": retire,
           "nightly_events": sum(len(e["tests"]) for e in night), "nightly_missed": missed_n,
           "harness_rule": TS.HARNESS_RULE,
           "harness_lost_events": [{"commit": r["commit"][:10], "test": t} for r in res_c + res_n
                                   for t in r["arms"]["static_harness"]["hit"] if t not in r["arms"][TS.ARM]["hit"]],
           "harness_whole_suite_commits": {
               "static": sum(1 for r in res_c if r["arms"]["static_harness"]["whole"]),
               TS.HARNESS_RULE: sum(1 for r in res_c if r["arms"][TS.ARM]["whole"])},
           "co_change": read_arms(res_c), "shipped_union_hits": union, "shipped_n": total,
           "shipped_recall": union / total if total else None,
           "commits": [{"commit": r["commit"][:10],
                        "fraction": {a: round(r["arms"][a]["selected"] / max(1, r["arms"][TS.ARM]["of"]), 4)
                                     for a in r["arms"]}} for r in res_c]}
    return rec


# ------------------------------------------------------- the dynamic sample
_CHILD = r'''
import json, os, sys
repo, test, out = sys.argv[1:4]
repo = os.path.normcase(os.path.abspath(repo))
opened, spawned = set(), set()
def hook(ev, args):
    try:
        if ev == "open" and isinstance(args[0], str):
            p = os.path.normcase(os.path.abspath(args[0]))
            if p.startswith(repo + os.sep):
                opened.add(os.path.relpath(p, repo).replace(os.sep, "/"))
        elif ev == "subprocess.Popen":
            for a in (args[1] or []):
                if isinstance(a, str) and a.endswith(".py"):
                    spawned.add(a.replace(os.sep, "/"))
    except Exception:
        pass
sys.addaudithook(hook)
sys.path.insert(0, repo)
os.chdir(repo)
import pytest
rc = pytest.main([test, "-q", "-p", "no:cacheprovider", "--basetemp=" + out + ".tmp"])
mods = set()
for m in list(sys.modules.values()):
    f = getattr(m, "__file__", None)
    if f:
        p = os.path.normcase(os.path.abspath(f))
        if p.startswith(repo + os.sep):
            mods.add(os.path.relpath(p, repo).replace(os.sep, "/"))
with open(out, "x", encoding="utf-8") as fh:
    fh.write(json.dumps({"rc": int(rc), "modules": sorted(mods), "opened": sorted(opened), "spawned": sorted(spawned)}))
'''


def _dyn_one(arg):
    test, d = arg
    out = os.path.join(d, Path(test).stem[:60] + ".json")
    try:
        subprocess.run([sys.executable, "-c", _CHILD, str(REPO), test, out], capture_output=True, timeout=600,
                       env=git_env.scrubbed({**os.environ, "AMOS_SUITE_LANE": "hermetic"}))
    except subprocess.TimeoutExpired:
        return test, None
    try:
        return test, json.loads(Path(out).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return test, None


def run_dynamic() -> dict:
    idx = TS.Index(REPO, TS.ARM)
    sample = random.Random(DYNAMIC_SEED).sample(sorted(idx.tests), DYNAMIC_N)
    tracked = set(_git("ls-files").splitlines())
    misses, data_misses, ran = {}, {}, 0
    with tempfile.TemporaryDirectory(prefix="cl554d", dir="C:/t" if os.path.isdir("C:/t") else None) as d:
        with ThreadPoolExecutor(max_workers=12) as ex:
            res = list(ex.map(_dyn_one, [(t, d) for t in sample]))
    for test, r in res:
        if r is None:
            misses[test] = ["(no reading: timed out or died)"]
            continue
        ran += 1
        cl = idx.closures[test] | idx.harness
        py = {m for m in r["modules"] if m.endswith(".py") and not m.startswith(("tests/test_",))}
        kids = {s[s.find(k):] for s in r["spawned"] for k in ("scripts/", "tools/") if k in s}
        gone = sorted((py | kids) - cl - {test} - TS.WHOLE_SUITE_FILES)
        if gone:
            misses[test] = gone
        dat = sorted(f for f in r["opened"] if f in tracked and not f.endswith(".py") and not f.startswith("tests/"))
        unseen = []
        for f in dat:
            if test not in TS.select([f], index=idx)["tests"]:
                unseen.append(f)
        if unseen:
            data_misses[test] = unseen
    return {"seed": DYNAMIC_SEED, "n": DYNAMIC_N, "ran": ran, "arm": idx.arm,
            "tests_with_python_miss": len(misses), "python_misses": misses,
            "tests_with_data_miss": len(data_misses), "data_misses": data_misses}


# ------------------------------------------------------------- the plants
def _mini(root: Path) -> None:
    for rel, text in (("adaptive_apex/__init__.py", ""), ("adaptive_apex/pkg/__init__.py", ""),
                      ("adaptive_apex/pkg/leaf.py", "X = 1\n"),
                      ("adaptive_apex/pkg/mid.py", "from adaptive_apex.pkg import leaf\n"),
                      ("adaptive_apex/pkg/other.py", "Y = 1\n"),
                      ("scripts/child_job.py", "from adaptive_apex.pkg import other\n"),
                      ("tests/test_chain.py", "from adaptive_apex.pkg import mid\n"),
                      ("tests/test_child.py", 'RUN = ["python", "scripts/child_job.py"]\n'),
                      ("tests/test_none.py", "Z = 1\n")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        with open(root / rel, "x", encoding="utf-8") as fh:     # a fresh temporary tree
            fh.write(text)
    (root / "tools").mkdir()


def check_selection() -> dict:
    with tempfile.TemporaryDirectory(prefix="cl554m") as td:
        root = Path(td)
        _mini(root)
        a = TS.select(["adaptive_apex/pkg/leaf.py"], root)["tests"]
        b = TS.select(["adaptive_apex/pkg/other.py"], root)["tests"]
        return {"I1_transitive": a == ["tests/test_chain.py"], "I2_string": "tests/test_child.py" in b,
                "I3_narrow": "tests/test_none.py" not in a + b}


def check_record() -> dict:
    with tempfile.TemporaryDirectory(prefix="cl554r") as td:
        rec = Path(td) / "v.jsonl"
        blobs = {("c1", "scripts/mc_a.py"): b"x=1\n", ("c1", "scripts/mc_d.py"): b"x=1\n",
                 ("c1", "scripts/mc_r.py"): b"x=1\n", ("c1", "scripts/mc_s.py"): b"x=1\n"}

        def read_blob(c, g):
            return blobs.get((c, g))

        def signal(t):
            return {"date_flags": ["--on"] if "dated" in t else []}

        sel = {"gates": {g: ["m"] for _c, g in blobs}}
        res = {"scripts/mc_a.py": {"verdict": "GREEN", "seconds": 1}, "scripts/mc_d.py": {"verdict": "GREEN", "seconds": 1},
               "scripts/mc_r.py": {"verdict": "RED", "seconds": 1}, "scripts/mc_s.py": {"verdict": "GREEN", "seconds": 1}}
        blobs[("c1", "scripts/mc_d.py")] = b"# dated\n"
        GV.write(GV.rows_for(res, commit="c1", on="2026-11-01", side="base", read_blob=read_blob, signal=signal), rec)

        def go(on="2026-11-01", side="base", declared=()):
            return GV.split(sel, commit="c1", on=on, side=side, read_blob=read_blob, signal=signal,
                            declared=declared, rows=GV.read(rec))

        _t, reused = go()
        i4 = "scripts/mc_a.py" in reused
        i5 = "scripts/mc_r.py" not in reused
        _t, later = go(on="2026-11-02")
        # R-CL604-1 (ledger addendum 1113): no GREEN crosses a day, dated or not. Before it, an undated gate's GREEN
        # was read the next day (R-SUITE-TIME section 4); this invariant pinned that, and the ruling changed it.
        i6 = "scripts/mc_d.py" not in later and "scripts/mc_a.py" not in later
        _t, dec = go(declared=("scripts/mc_s.py",))
        i7 = "scripts/mc_s.py" not in dec
        blobs[("c1", "scripts/mc_a.py")] = b"x=2\n"
        _t, edited = go()
        i8 = "scripts/mc_a.py" not in edited
        blobs[("c1", "scripts/mc_a.py")] = b"x=1\n"
        _t, old = go(on="2026-11-20")
        i9 = "scripts/mc_a.py" not in old
        _t, tight = go(on="2026-11-04", side="head")
        i10 = "scripts/mc_a.py" not in tight
        return {"I4_green_read": i4, "I5_red_never": i5, "I6_date_keyed": i6, "I7_state_never": i7,
                "I8_digest_keyed": i8, "I9_age_bound": i9, "I10_head_tighter": i10}


def check_durations() -> dict:
    c = TD.Collector()
    for nid, d in (("t.py::a", 1.0), ("t.py::b", 2.0), ("t.py::a", 0.5), ("t.py::b", 0.25), ("t.py::a", 0.25)):
        c.add(nid, d)
    row = c.row(t=1.0, wall_s=2.0, commit="c", workers=2, lane=None)
    return {"I11_interleaved_sum": row["slow"] == {"t.py::a": 1.75, "t.py::b": 2.25}
            and row["files"]["t.py"] == {"n": 2, "s": 4.0}}


def all_checks() -> dict:
    return {**check_selection(), **check_record(), **check_durations()}


def plants() -> dict:
    out = {}
    real_closure = IG.closure
    with mock.patch.object(IG, "closure", lambda start, g: set(start) | {d for s in start for d in g.get(s, ())}):
        out["P1 closure direct only"] = all_checks()
    assert IG.closure is real_closure
    real_key = GV.key_of
    with mock.patch.object(GV, "key_of", lambda g, c, b, f, on, python=None: real_key(g, c, b"same", f, on, python)):
        out["P2 key ignores digest"] = all_checks()
    real_find = GV.find

    def find_any(rows, key, on, side):
        hit = None
        for r in rows:
            if GV._row_key(r) == key:
                hit = r
        return hit
    with mock.patch.object(GV, "find", find_any):
        out["P3 any verdict read"] = all_checks()
    with mock.patch.object(GV, "CROSS_DAY_REUSE", True):
        out["P4 a GREEN crosses a day"] = all_checks()
    real_split = GV.split
    with mock.patch.object(GV, "split", lambda sel, **k: real_split(sel, **{**k, "declared": ()})):
        out["P5 state gate read"] = all_checks()
    assert GV.find is real_find
    real_add = TD.Collector.add
    with mock.patch.object(TD.Collector, "add", lambda self, n, d: self.seconds.__setitem__(n, float(d))):
        out["P6 durations overwrite"] = all_checks()
    assert TD.Collector.add is real_add
    real_edges = TS.direct_edges
    with mock.patch.object(TS, "direct_edges", lambda *a: (real_edges(*a)[0], set())):
        out["P7 string edges dropped"] = all_checks()
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--dynamic", action="store_true")
    a = ap.parse_args()
    from adaptive_apex.governance.gate_report import write_record
    if a.replay:
        rec = run_replay()
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", RECORD_DIR / f"replay_{TS.VERSION}.json")
        print(json.dumps({k: v for k, v in rec.items() if k not in ("commits", "co_change")}, indent=1)[:6000])
        return 0
    if a.dynamic:
        rec = run_dynamic()
        write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", RECORD_DIR / f"dynamic_{TS.VERSION}.json")
        print(json.dumps(rec, indent=1)[:6000])
        return 0
    healthy = all_checks()
    bad = [k for k, v in healthy.items() if not v]
    print(f"CL-554 gate: {len(healthy)} invariant(s), failing: {bad or 'none'}")
    want_red = {"P1 closure direct only": "I1_transitive", "P2 key ignores digest": "I8_digest_keyed",
                "P3 any verdict read": "I5_red_never", "P4 a GREEN crosses a day": "I6_date_keyed",
                "P5 state gate read": "I7_state_never", "P6 durations overwrite": "I11_interleaved_sum",
                "P7 string edges dropped": "I2_string"}
    unfired = []
    for name, res in plants().items():
        red = [k for k, v in res.items() if not v]
        fired = want_red[name] in red
        print(f"  plant {name}: {'RED' if fired else 'DID NOT FIRE'} {red}")
        if not fired:
            unfired.append(name)
    rp = RECORD_DIR / f"replay_{TS.VERSION}.json"
    reason = None
    if not rp.is_file():
        reason = "no replay on record: UNMEASURED, and the recall is what this gate exists to hold"
    else:
        rec = json.loads(rp.read_text(encoding="utf-8"))
        rec_recall = rec.get("shipped_recall")
        print(f"  replay on record ({rec.get('selector_version')}): arm {rec.get('arm_by_rule')}, shipped recall "
              f"{rec_recall}, N {rec.get('shipped_n')}, nightly events {rec.get('nightly_events')}")
        if rec.get("selector_version") != TS.VERSION:
            reason = f"the replay on record read {rec.get('selector_version')}, the selector is {TS.VERSION}: re-run --replay"
        elif rec.get("arm_by_rule") != TS.ARM:
            reason = f"the rule picked arm {rec.get('arm_by_rule')}, the selector ships {TS.ARM}"
        elif (rec_recall or 0) < ACCEPTED_RECALL:
            reason = f"shipped recall {rec_recall} is below the accepted {ACCEPTED_RECALL}"
    if reason:
        print("  " + reason)
    verdict = "GREEN" if not bad and not unfired and not reason else "RED"
    print(f"CL-554 gate: {verdict}")
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
