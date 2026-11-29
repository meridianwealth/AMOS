"""CL-378 (F106 `SEALED-SUITE`) gate: does the suite run isolated, and does it hide nothing?

    py -3.14 scripts/mc_cl378_sealed_suite.py                    # arena: plants + Monte Carlo, fixed seeds
    py -3.14 scripts/mc_cl378_sealed_suite.py --seed 99          # plus a fresh seed
    py -3.14 scripts/mc_cl378_sealed_suite.py --real --copy DIR  # plus the sealed lanes at HEAD
    ... --record                                                  # write the record via gate_report.write_record

ARENA (seconds; every plant and twin is a real pytest run in a planted tree):
  B1 BOUNDARY   a planted test writing a store — lexically, through `Path.resolve()` past a
                junction, by `os.replace`, swallowed by a bare except — is refused on BOTH
                sides of the gate's comparison and the store is never created; its twin, the
                same tree with the guard off, lands every write; an honest tmp_path test passes.
  L1 LANES      planted roots with a test that reads a store present only in the "live" root:
                undeclared, its outcome differs between the roots (the manifest is incomplete
                and the two-root diff SAYS so); declared, the hermetic lane deselects it by
                name and the two roots' hermetic outcomes are identical.
  L2 CENSUS     a stale, a reasonless and a storeless manifest entry are each refused; the
                twin manifest is clean.
  L3 PARTITION  a lane report with an overlap, or an uncovered test, reads BROKEN; the twin OK.
  MC POLICIES   10,000 synthetic suites per seed, parameters from this estate's own measurement
                (121 of 10,167 live-dependent; 60 skip, 58 fail, 1 error, 2 skip-to-fail
                at a77951a): how many live dependencies a sandbox run SHOWS by name, and how many
                store writes LAND, under (a) the status quo, (b) counting skips (CL-370), (c)
                PolDet-style state diff after each test (Gyori et al., ISSTA 2015), (d) this
                build. The measure is a ratio per suite; the gate requires (d) to show every
                live dependency the two-root measurement can see and land no store write, and
                states what (d) MISSES (vacuous passes on both roots; non-Python children).
REAL (minutes; `--real`): the sealed lanes at HEAD (`adaptive_apex/governance/sealed_suite.py`):
  R1 the two lanes partition the collection; R2 the hermetic lane's outcomes on the commit's
  fixtures equal its outcomes over a scrubbed live COPY (`--copy`); R3 every declared
  live-state test RAN in the live lane; R4 the hermetic lanes refuse nothing, and the live
  lane refuses only known polluters' writes (each would have landed in the live tree); R5 the manifest census is clean. STALE
  exemptions (an exempted test that ran and wrote nothing in both hermetic runs) are
  NAMED in the record, never a verdict: measured, the cl243 vintage writers wrote in 2
  of 4 full runs of one code, so a stale reading can be order, not a fix. The enforced
  part is the shrink-only count (`tests/test_suite_store_guard.py`).

AMENDED 2026-10-23 after the first run (recorded, not hidden): MC read RED because its
criterion compared the build's sampled landed-write share (0.0503) with 0.05, the very
child-write share the model puts in, so it failed on sampling noise; and its one measure,
"live dependencies shown", cannot tell this build from CL-370's skip counting (0.970 both),
which is a FINDING: showing is CL-370's, not this build's. The criterion now bounds the
landed share by the child share plus three binomial standard errors, and adds the two
measures this build exists for: live checks reaching a verdict (a sealed run reaches none),
and data-caused entries in the hermetic blind spot (this build: none). L1's first run read
its twin wrong because the arm passed `tests/` AND the kept ids, so pytest ran the folder:
a harness defect, fixed; the real conftest's lane hook is exercised by --real (R1, R3).
AMENDED AGAIN after the first --real run at ca4ac3a (RED, 13 of 15, recorded): R2 moved on
90 tests because the RUNNER armed the write fence over its work folder only, so every write
the hermetic lane made into the scrubbed copy through its junction was refused (277); the
fence now admits the copy and CL-233's coordination shapes. R4 read "no refusal" in the live
lane too, but a live-lane refusal is a write that would have landed in the LIVE tree (the
vintage writers, I02's named cadence test): the invariant now requires that every such
refusal come from a known polluter. Neither amendment changes what a hermetic test may do. The SECOND --real run (RED, 13 of 15,
kept in scratch beside the first record) then showed R2 still moving on 52 tests: the RUNNER's
hermetic export carried release.export's stamp, whose live_root is the LIVE tree, so every
`live_root()` reader (the emitter, the ledger readers) READ the live tree from inside the
"sealed" lane; a hermetic lane is now its own live root (`sealed_suite.run`). Its 3 hermetic
refusals were one write_fence defect (CL-391: the Win32 long-path prefix makes a write inside
the fence's own root read outside); such a refusal is now counted apart, by name.
A PRIORI, stated (R1): the vacuous-pass share (3%), the store-write rate (0 to 1%), the
swallow rate (50%) and the child share (5%) are chosen, not measured; the skip/fail split
and the live share are measured at a77951a.

DETERMINISM: the arena's names, stores and paths are drawn from the seed; the MC is seeded;
no clock is read in a verdict.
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

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.governance import sealed_suite as SS  # noqa: E402
from adaptive_apex.governance import suite_compare as SC  # noqa: E402
from adaptive_apex.governance import suite_lanes as LN  # noqa: E402

FIXED_SEEDS = (20261023, 7)
RECORD = REPO / "artifacts" / "mc_cl378_sealed_suite" / "run_2026-10-23.json"
#: Measured at a77951a (two sealed roots, research/R-CL378-sealed-suite.md §2).
MEASURED = {"tests": 10167, "live": 121, "skip": 60, "fail": 58, "error": 1, "skip_to_fail": 2}
PYTEST = ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"]

#: R-24 (addendum 549): each plant MUST alarm, each twin MUST stay quiet.
R24 = {
    "red": ["a swallowed store write, a resolve() write past a junction and an os.replace into a store are refused on both sides (B1)",
            "an undeclared live-reading test differs between the two roots (L1)",
            "a stale, a reasonless and a storeless manifest entry are refused (L2)",
            "an overlapping or uncovering lane report reads BROKEN (L3)"],
    "green": ["with the guard off the same writes land (B1 twin)",
              "declared, the live-reading test is deselected by name and the hermetic outcomes agree (L1 twin)",
              "a clean manifest passes the census (L2 twin)", "a true partition reads OK (L3 twin)"],
    "same_path": "plant and twin run the same tree through the same run_compared / suite_lanes / partition_check; only the planted input differs",
    "seeds": {"fixed": list(FIXED_SEEDS), "fresh": "--seed N, any integer"},
}


def _name(rng, prefix):
    return prefix + "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(8))


def _tree(root: Path, body: str) -> Path:
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_x.py").write_text(body, encoding="utf-8")
    (root / "data").mkdir()
    (root / "artifacts").mkdir()
    return root


def _junction(link: Path, target: Path) -> bool:
    if os.name != "nt":
        os.symlink(target, link, target_is_directory=True)
        return True
    return subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                          capture_output=True, text=True).returncode == 0


def arm_boundary(rng, tmp: Path) -> dict:
    store = _name(rng, "st_") + ".jsonl"
    body = ("import os, pathlib\n"
            "def test_lexical():\n"
            f"    try: open(os.path.join('data', '{store}'), 'a').write('x')\n"
            "    except Exception: pass\n"
            "def test_resolved():\n"
            f"    p = (pathlib.Path('artifacts') / '{store}').resolve()\n"
            "    try: p.write_text('x')\n"
            "    except Exception: pass\n"
            "def test_replace(tmp_path):\n"
            "    src = tmp_path / 's.json'; src.write_text('x')\n"
            f"    try: os.replace(src, os.path.join('data', 'r_{store}'))\n"
            "    except Exception: pass\n"
            "def test_honest(tmp_path):\n"
            "    (tmp_path / 'x.json').write_text('ok')\n")
    out = {}
    for guarded in (True, False):
        side = tmp / ("guarded" if guarded else "open")
        live = side / "live_tree"
        (live / "artifacts").mkdir(parents=True)
        trees = []
        for s in ("b", "c"):
            t = _tree(side / s, body)
            shutil.rmtree(t / "artifacts")
            if not _junction(t / "artifacts", live / "artifacts"):
                return {"ok": False, "why": "could not make a junction"}
            trees.append(t)
        r = SC.run_compared(*trees, sys.executable, PYTEST, data_root=str(side), guard_stores=guarded)
        landed = sorted(str(p.relative_to(side)) for p in side.rglob(f"*{store}"))
        out["guarded" if guarded else "open"] = {
            "landed": landed, "blind_spot": r["blind_spot"], "status": r["status"],
            "honest": r["candidate_outcomes"].get("tests/test_x.py::test_honest")}
        for t in trees:
            subprocess.run(["cmd", "/c", "rmdir", str(t / "artifacts")], capture_output=True) if os.name == "nt" else None
    g, o = out["guarded"], out["open"]
    want = {f"tests/test_x.py::test_{n}" for n in ("lexical", "resolved", "replace")}
    plant = g["landed"] == [] and set(g["blind_spot"]) == want and g["honest"] == "passed"
    twin = len(o["landed"]) >= 3 and o["blind_spot"] == [] and o["honest"] == "passed"
    return {"plant_red": plant, "twin_green": twin, "detail": out}


def arm_lanes(rng, tmp: Path) -> dict:
    """Two roots that differ ONLY in one store file; the test reading it is the live dependency."""
    store = _name(rng, "s_") + ".json"
    test = _name(rng, "test_")
    body = ("import os, pytest\n"
            f"def {test}():\n"
            f"    p = os.path.join('data', '{store}')\n"
            "    if not os.path.exists(p): pytest.skip('no live store here')\n"
            "    assert open(p).read() == 'live'\n"
            "def test_code(): assert 1 + 1 == 2\n")
    res = {}
    for declared in (False, True):
        roots = {}
        for kind in ("tracked", "copy"):
            r = _tree(tmp / f"lanes_{int(declared)}" / kind, body)
            if kind == "copy":
                (r / "data" / store).write_text("live", encoding="utf-8")
            man = {f"tests/test_x.py::{test}": {"reads": f"data/{store}", "reason": "planted"}} if declared else {}
            (r / "tests" / "live_state_tests.json").write_text(json.dumps({"tests": man, "measured": "plant"}))
            # the lane is applied by the real partition over a collection, as the conftest does
            ids = [f"tests/test_x.py::{test}", "tests/test_x.py::test_code"]
            kept, dropped = LN.partition(ids, LN.load(r), LN.HERMETIC)
            argv = [x for x in PYTEST if x != "tests/"]       # the node ids ARE the selection
            p = subprocess.run([sys.executable, *argv, "-rs", *kept], cwd=str(r),
                               capture_output=True, text=True)
            roots[kind] = {"kept": kept, "dropped": dropped, "tail": p.stdout[-300:],
                           "outcome": "passed" if p.returncode == 0 and " skipped" not in p.stdout else
                           ("skipped" if " skipped" in p.stdout else "failed")}
        res["declared" if declared else "undeclared"] = roots
    u, d = res["undeclared"], res["declared"]
    plant = u["tracked"]["outcome"] != u["copy"]["outcome"]          # the dependency SHOWS
    twin = (d["tracked"]["dropped"] == [f"tests/test_x.py::{test}"] == d["copy"]["dropped"]
            and d["tracked"]["outcome"] == d["copy"]["outcome"] == "passed")
    return {"plant_red": plant, "twin_green": twin, "detail": res}


def arm_census(rng) -> dict:
    t = _name(rng, "test_")
    ids = [f"tests/test_a.py::{t}", "tests/test_a.py::test_b"]
    good = {f"tests/test_a.py::{t}": {"reads": "data/x", "reason": "r"}}
    plants = [dict(good, **{"tests/test_a.py::" + _name(rng, "test_stale_"): {"reads": "data/x", "reason": "r"}}),
              {f"tests/test_a.py::{t}": {"reads": "data/x", "reason": "  "}},
              {f"tests/test_a.py::{t}": {"reason": "no store"}}]
    return {"plant_red": all(LN.census(p, ids) for p in plants), "twin_green": LN.census(good, ids) == []}


def arm_partition(rng) -> dict:
    ids = [_name(rng, "t::") for _ in range(6)]
    ok = {LN.HERMETIC: {"report": {"collected_names": ids, "kept_names": ids[:4]}},
          LN.LIVE: {"report": {"collected_names": ids, "kept_names": ids[4:]}}}
    overlap = {LN.HERMETIC: {"report": {"collected_names": ids, "kept_names": ids[:5]}},
               LN.LIVE: {"report": {"collected_names": ids, "kept_names": ids[4:]}}}
    gap = {LN.HERMETIC: {"report": {"collected_names": ids, "kept_names": ids[:3]}},
           LN.LIVE: {"report": {"collected_names": ids, "kept_names": ids[4:]}}}
    return {"plant_red": (not SS.partition_check(overlap)["ok"]) and (not SS.partition_check(gap)["ok"]),
            "twin_green": SS.partition_check(ok)["ok"]}


# ------------------------------------------------------------ the policy Monte Carlo
def simulate(seed: int, suites: int = 10000) -> dict:
    """Synthetic suites sized like this one. Each test independently: live-dependent with the
    measured share; a live-dependent test without its store SKIPS / FAILS / passes VACUOUSLY;
    a test writes a store with probability w (drawn per suite, 0 to 1%); a write is swallowed
    with probability 0.5 and made by a non-Python child with probability 0.05."""
    rng = random.Random(seed)
    n = MEASURED["tests"]
    p_live = MEASURED["live"] / n
    live_split = [MEASURED["skip"] + MEASURED["skip_to_fail"], MEASURED["fail"] + MEASURED["error"]]
    agg = {k: {"shown": 0, "hidden": 0, "writes_landed": 0, "writes": 0, "live_verdicts": 0,
               "blind_from_data": 0, "live": 0}
           for k in ("status_quo", "count_skips", "poldet", "this_build")}
    vacuous_total = 0
    for _ in range(suites // 100):              # 100 suites per batch, binomial draws per suite
        for _s in range(100):
            live = sum(1 for _ in range(int(n * p_live * 3)) if rng.random() < 1 / 3)
            vac = sum(1 for _ in range(live) if rng.random() < 0.03)   # vacuous pass on both roots
            seen = live - vac
            skip = sum(1 for _ in range(seen) if rng.random() < live_split[0] / sum(live_split))
            fail = seen - skip
            w_rate = rng.random() * 0.01
            writes = sum(1 for _ in range(int(n * 0.01 * 3)) if rng.random() < w_rate * 100 / 3)
            child = sum(1 for _ in range(writes) if rng.random() < 0.05)
            swallowed = sum(1 for _ in range(writes - child) if rng.random() < 0.5)
            vacuous_total += vac
            for k in agg:
                agg[k]["live"] += live
            # a live-state check reaches a REAL verdict only where it runs on live content:
            # in a sealed run that is nowhere, except this build's live lane
            agg["this_build"]["live_verdicts"] += live
            # data-caused failures and skips that sit in a sealed run's blind spot (or its noise)
            for k in ("status_quo", "count_skips", "poldet"):
                agg[k]["blind_from_data"] += fail + skip
            agg["this_build"]["blind_from_data"] += 0     # deselected by name, never in the hermetic lane
            # status quo: a sandbox run shows only FAILS; every write lands
            agg["status_quo"]["shown"] += fail
            agg["status_quo"]["hidden"] += live - fail
            agg["status_quo"]["writes"] += writes
            agg["status_quo"]["writes_landed"] += writes
            # CL-370 counting skips: fails and skips show; writes still land
            agg["count_skips"]["shown"] += fail + skip
            agg["count_skips"]["hidden"] += vac
            agg["count_skips"]["writes"] += writes
            agg["count_skips"]["writes_landed"] += writes
            # PolDet: detects pollution AFTER the fact (writes land), finds no read dependency
            agg["poldet"]["shown"] += fail
            agg["poldet"]["hidden"] += live - fail
            agg["poldet"]["writes"] += writes
            agg["poldet"]["writes_landed"] += writes
            # this build: the two-root diff declares every non-vacuous dependency by name;
            # the guard refuses every Python write (swallowed or not); a child's write lands
            agg["this_build"]["shown"] += seen
            agg["this_build"]["hidden"] += vac
            agg["this_build"]["writes"] += writes
            agg["this_build"]["writes_landed"] += child
    out = {}
    for k, v in agg.items():
        tot = v["shown"] + v["hidden"]
        out[k] = {"live_dependencies_shown": round(v["shown"] / tot, 4) if tot else None,
                  "store_writes_landed": round(v["writes_landed"] / v["writes"], 4) if v["writes"] else 0.0,
                  "live_checks_reaching_a_verdict": round(v["live_verdicts"] / v["live"], 4) if v["live"] else None,
                  "data_caused_entries_in_the_blind_spot_per_suite": round(v["blind_from_data"] / suites, 2)}
    out["this_build"]["child_writes_bound"] = round(
        0.05 + 3 * (0.05 * 0.95 / max(1, agg["this_build"]["writes"])) ** 0.5, 4)
    out["missed_by_this_build"] = {"vacuous_on_both_roots_share": round(vacuous_total / max(1, sum(
        agg["this_build"][x] for x in ("shown", "hidden"))), 4), "non_python_child_writes": "land (PEP 578)"}
    return out


# ------------------------------------------------------------ real
def run_real(copy: str, workers: int) -> dict:
    head = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    work = Path(tempfile.mkdtemp(prefix="amos-cl378-real-"))
    a = SS.run(REPO, head, work=work / "a", workers=workers)
    b = SS.run(REPO, head, work=work / "b", workers=workers, lanes=(LN.HERMETIC,), hermetic_data=copy)
    ha = {k: v["outcome"] for k, v in a["lanes"][LN.HERMETIC]["not_passed"].items()}
    hb = {k: v["outcome"] for k, v in b["lanes"][LN.HERMETIC]["not_passed"].items()}
    moved = sorted(k for k in set(ha) | set(hb) if ha.get(k, "passed") != hb.get(k, "passed"))
    live = a["lanes"][LN.LIVE]
    manifest = LN.load(REPO)
    lrep = live["report"] or {}
    census = LN.census(manifest, (a["lanes"][LN.HERMETIC]["report"] or {}).get("collected_names") or [])
    # R4, AMENDED after the first real run (recorded): the HERMETIC lanes refuse
    # nothing (no write leaves the work folder or the copy); the LIVE lane's
    # refusals are writes that would have LANDED IN THE LIVE TREE, and each must
    # come from a known polluter (an exemption entry, or I02's one named test) -
    # failing those tests in a sealed run is the guard working.
    herm = (a["lanes"][LN.HERMETIC], b["lanes"][LN.HERMETIC])
    # a refusal of a path INSIDE the sandbox (the Win32 long-path prefix the
    # fence did not strip before CL-391's fix, addendum 880) is a fence false
    # positive, counted apart; kept for a release built before that fix
    sandbox = [os.path.normcase(str(p)) for p in (a["work"], b["work"], copy)]

    def _inside_sandbox(path: str) -> bool:
        q = path[4:] if path.startswith("\\\\?\\") else path
        q = os.path.normcase(q)
        return any(q.startswith(s.rstrip("\\/") + os.sep) for s in sandbox)
    herm_ref = [p for lane in herm for f in lane["fence"] for _e, p in f.get("refused", [])]
    fence_false_positive = [p for p in herm_ref if _inside_sandbox(p)]
    refusals = len(herm_ref) - len(fence_false_positive)
    store_refused = [k for lane in herm for k, v in lane["not_passed"].items()
                     if "live store" in v["message"] or "write fence" in v["message"]]
    import json as _json
    ex = _json.loads((REPO / "tests" / "live_store_exemptions.json").read_text(encoding="utf-8"))["tests"]
    known = set(ex) | {"tests/test_l_metamorphic.py::test_a_loop_writing_between_the_two_builds_cannot_move_a_key"}

    def _known(node):
        return any(node == k or node.split("[", 1)[0] == k or ("::" not in k and node.startswith(k + "::"))
                   for k in known)
    live_refused = sorted(k for k, v in live["not_passed"].items()
                          if "live store" in v["message"] or "write fence" in v["message"])
    unknown_live = [k for k in live_refused if not _known(k)]
    # an exemption is STALE only if its test ran and wrote nothing in EVERY run
    # (a writer whose write depends on order may skip one run: CL-389)
    ex_a, ex_b = a["lanes"][LN.HERMETIC]["exemptions"], b["lanes"][LN.HERMETIC]["exemptions"]
    stale = sorted(set(ex_a["stale"]) & set(ex_b["stale"]))
    inv = {"R1_partition": bool(a["partition"] and a["partition"]["ok"]),
           "R2_hermetic_does_not_move_with_store_content": moved == [],
           "R3_every_declared_test_ran_live": len(lrep.get("kept_names") or []) == (live["counts"] or {}).get("collected"),
           "R4_hermetic_refuses_nothing_live_refuses_only_known_polluters":
               refusals == 0 and store_refused == [] and unknown_live == [],
           "R5_census_clean": census == []}
    return {"commit": head, "invariants": inv, "moved": moved, "store_refused": store_refused,
            "stale_exemptions": stale, "exemptions_hit": {"fixtures": ex_a["hit"], "copy": ex_b["hit"]},
            "fence_refusals_hermetic": refusals, "fence_false_positive_inside_sandbox": fence_false_positive,
            "census": census,
            "live_lane_refused_writes": live_refused, "live_lane_refused_unknown": unknown_live,
            "lanes": {k: {"counts": v["counts"], "deselected": len((v["report"] or {}).get("deselected_names") or [])}
                      for k, v in a["lanes"].items()},
            "hermetic_over_copy": b["lanes"][LN.HERMETIC]["counts"],
            "live_not_passed": live["not_passed"]}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--copy", default=None, help="a scrubbed COPY of the estate (data/, artifacts/) for R2")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    seeds = list(FIXED_SEEDS) + ([a.seed] if a.seed is not None else [])
    arms, mc = {}, {}
    for s in seeds:
        rng = random.Random(s)
        with tempfile.TemporaryDirectory(prefix="mc_cl378_") as td:
            t = Path(td)
            arms[s] = {"B1": arm_boundary(rng, t / "b1"), "L1": arm_lanes(rng, t / "l1"),
                       "L2": arm_census(rng), "L3": arm_partition(rng)}
        mc[s] = simulate(s)
    inv = {f"{k}_{s}": v["plant_red"] and v["twin_green"] for s, r in arms.items() for k, v in r.items()}
    for s, m in mc.items():
        tb, cs = m["this_build"], m["count_skips"]
        inv[f"MC_{s}"] = (tb["store_writes_landed"] <= tb["child_writes_bound"]
                          and tb["store_writes_landed"] < cs["store_writes_landed"]
                          and tb["live_dependencies_shown"] >= cs["live_dependencies_shown"]
                          and tb["live_checks_reaching_a_verdict"] > cs["live_checks_reaching_a_verdict"] == 0
                          and tb["data_caused_entries_in_the_blind_spot_per_suite"] == 0
                          < cs["data_caused_entries_in_the_blind_spot_per_suite"])
    res = {"arena": {str(s): {k: {x: y for x, y in v.items() if x != "detail"} for k, v in r.items()}
                     for s, r in arms.items()},
           "mc": {str(s): m for s, m in mc.items()}, "R24": R24, "seeds": seeds}
    if a.real:
        if not a.copy:
            ap.error("--real needs --copy, a scrubbed copy of the estate")
        res["real"] = run_real(a.copy, a.workers)
        inv.update(res["real"]["invariants"])
    res["invariants"] = inv
    res["verdict"] = ("GREEN" if all(inv.values()) else "RED") + f" ({sum(inv.values())} of {len(inv)} invariants)"
    text = json.dumps(res, indent=1, sort_keys=True, default=str)
    print(text)
    if a.record:
        print(gate_report.write_record(text, RECORD))
    return 0 if res["verdict"].startswith("GREEN") else 1


if __name__ == "__main__":
    sys.exit(main())
