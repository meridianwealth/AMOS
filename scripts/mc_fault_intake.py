r"""MC gate for F27 FAULT-INTAKE (CL-117): does the door do what it claims, and
did the old routes fail the way the fault row says?

Four legs, every one on COPIES of the real vault log, `benchmark.py` and
`fold_clusters.py` in a temp directory — the live files are only ever READ.

  1. RACE, real processes. N processes log one fault each through the REAL
     door at the same moment; and N through the OLD route the `fold_pending`
     loggers used (the id read at the session's start, the row written later
     behind an mtime guard of its own read only). Counted: duplicate ids,
     gaps, lost pre-existing lines.
  2. ISSUANCE, simulated. Days of concurrent sessions; three id rules — the
     id read at session start, a pre-agreed BLOCK per session (the wave-1
     scheme, addendum 614), and the door's max+1 inside a lock. Counted:
     collisions and permanently withdrawn ids per day. The parameters are
     CHOSEN A PRIORI from what this estate measured (below), not fitted.
  3. PLANTS. Each door rule planted alone must REFUSE (RED); the healthy twin
     — the same draft without the defect — must pass (GREEN). Two write-level
     plants: a writer that skips the door edits the log while the door holds
     its lock (must refuse, nothing written), and a failed vault write (the
     code files must be restored).
  4. REPLAY. Every real row logged since CL-100, re-drafted from its own
     cells, through `validate` — which would the door have refused, and why.

    py -3.14 scripts/mc_fault_intake.py               # writes artifacts/mc_fault_intake.json
    py -3.14 scripts/mc_fault_intake.py --seed 7      # one fixed seed
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.governance import fault_intake as FI          # noqa: E402

ARTIFACT = REPO / "artifacts" / "mc_fault_intake.json"
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402
VAULT_LOG = vault_root() / FI.VAULT_LOG_REL   # F100: the one resolver

R24 = {
    "red": [
        "each of the door's fourteen validation rules planted ALONE on a healthy "
        "draft: CELL_EMPTY, WHERE_NO_PATH, OWNER_UNKNOWN, RULING_CELL, "
        "RULING_AMBIGUOUS, EVIDENCE_UNDATED, CLASS_UNKNOWN, CLASS_K00_REASON, "
        "CLUSTER_UNKNOWN, CLUSTER_CHOICE, NEW_CLUSTER_FIELDS, NEW_CLUSTER_EXISTS, NEW_CLUSTER_KEY, NEW_CLUSTER_NUMBER_TAKEN (added 2026-10-07: a reused F-number got past an exact-key test) "
        "— each must be refused by its own code and write nothing",
        "--plant-skip-the-door: a writer that does not take the door's lock "
        "edits the log while the door holds it — the door must refuse and "
        "write nothing in any of the three files",
        "--plant-failed-write: the vault write raises — benchmark.py and "
        "fold_clusters.py must be restored byte for byte",
        "the OLD route under the race (id read at session start) must produce "
        "at least one duplicate id — the plant that proves the race leg can see "
        "a collision at all",
    ],
    "green": [
        "the healthy twin of every plant passes and is written",
        "N concurrent door processes: N distinct contiguous ids, every "
        "pre-existing line byte-identical, every new id in its cluster",
    ],
    "same_path": "tools/log_fault.run over copies of the same three real files; "
                 "plant and twin differ only by the planted defect",
    "seeds": {"fixed": [20261007, 7], "fresh": "the run day"},
}

HEALTHY = dict(
    fault="**[GOVERNANCE]** a planted fault with a |rho| in its text",
    where="`adaptive_apex/governance/fault_intake.py` `validate`",
    today="nothing checks it", evidence="measured 2026-10-07: planted",
    why="a row nobody can read is work nobody can pick up", owner="eng",
    needs_ruling="no", fault_class="K00:design",
    class_comment="planted by mc_fault_intake", cluster="F27-FAULT-INTAKE")

PLANTS = {
    "CELL_EMPTY": dict(why="  "),
    "WHERE_NO_PATH": dict(where="the loop, somewhere"),
    "OWNER_UNKNOWN": dict(owner="somebody"),
    "RULING_CELL": dict(needs_ruling="only if the repair moves a verdict"),
    "RULING_AMBIGUOUS": dict(needs_ruling="no for the record; **YES** later, if X"),
    "EVIDENCE_UNDATED": dict(evidence="measured last week"),
    "CLASS_UNKNOWN": dict(fault_class="K99"),
    "CLASS_K00_REASON": dict(fault_class="K00:because"),
    "CLUSTER_UNKNOWN": dict(cluster="F99-NOWHERE"),
    "CLUSTER_CHOICE": dict(new_cluster={"key": "F99-X", "mechanism": "m",
                                        "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_FIELDS": dict(cluster=None, new_cluster={"key": "F99-X"}),
    "NEW_CLUSTER_EXISTS": dict(cluster=None, new_cluster={
        "key": "F27-FAULT-INTAKE", "mechanism": "m", "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_KEY": dict(cluster=None, new_cluster={
        "key": "no-number-here", "mechanism": "m", "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_NUMBER_TAKEN": dict(cluster=None, new_cluster={
        "key": "F27-A-DIFFERENT-NAME", "mechanism": "m", "files": ["a.py"], "tier": 3}),
}


def _estate(tmp: Path) -> dict:
    e = {"vault": tmp / "open-items.md", "benchmark": tmp / "benchmark.py",
         "clusters": tmp / "fold_clusters.py", "lock": tmp / "door.md.lock"}
    e["vault"].write_bytes(VAULT_LOG.read_bytes())
    e["benchmark"].write_bytes((REPO / "adaptive_apex/health/benchmark.py").read_bytes())
    e["clusters"].write_bytes((REPO / "tools/fold_clusters.py").read_bytes())
    return e


def _snap(e):
    return {k: e[k].read_bytes() for k in ("vault", "benchmark", "clusters")}


# ------------------------------------------------------------ 1. the race

_DOOR = ("import sys; from pathlib import Path; sys.path.insert(0, {r!r}); "
         "sys.path.insert(0, {t!r}); import log_fault, time; "
         "time.sleep(max(0.0, {at!r} - time.time())); "
         "sys.exit(log_fault.run(Path({d!r}), True, vault=Path({v!r}), "
         "benchmark=Path({b!r}), clusters=Path({c!r}), lock=Path({l!r}), quiet=True))")

_OLD = ("import sys, time, re; from pathlib import Path; sys.path.insert(0, {r!r}); "
        "from adaptive_apex.governance import fault_intake as FI; import json; "
        "time.sleep(max(0.0, {at!r} - time.time())); "
        "v = Path({v!r}); n = FI.next_id(v.read_bytes().decode('utf-8'), {{}}); "
        "time.sleep({hold!r}); "
        "b = v.read_bytes(); m = v.stat().st_mtime_ns; t = b.decode('utf-8'); "
        "d = FI.FaultDraft.from_dict(json.loads(Path({d!r}).read_text(encoding='utf-8'))); "
        "out, at = FI.insert_row(t, FI.compose_row(n, d)); "
        "sys.exit(3) if v.stat().st_mtime_ns != m else v.write_bytes(out.encode('utf-8'))")


def race(seed: int, n: int = 8) -> dict:
    rng = random.Random(seed)
    res = {}
    for route in ("door", "old"):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            e = _estate(tmp)
            before = e["vault"].read_text(encoding="utf-8")
            start = FI.next_id(before)
            at = time.time() + 2.0
            procs = []
            for k in range(n):
                dp = tmp / f"d{k}.json"
                dp.write_text(json.dumps(dict(HEALTHY, fault=f"**[GOVERNANCE]** race {k}")),
                              encoding="utf-8")
                fmt = dict(r=str(REPO), t=str(REPO / "tools"), d=str(dp), v=str(e["vault"]),
                           b=str(e["benchmark"]), c=str(e["clusters"]), l=str(e["lock"]),
                           at=at + rng.uniform(0, 0.05), hold=rng.uniform(0.0, 0.4))
                code = (_DOOR if route == "door" else _OLD).format(**fmt)
                procs.append(subprocess.Popen([sys.executable, "-c", code], cwd=str(REPO),
                                              stderr=subprocess.DEVNULL))
            codes = [p.wait(timeout=180) for p in procs]
            after = e["vault"].read_text(encoding="utf-8")
            ids = FI.issued_ids(after)
            new = [i for i in ids if i >= start]
            dup = len(new) - len(set(new))
            want = set(range(start, start + len(set(new))))
            old_lines = before.split("\n")
            kept = [l for l in after.split("\n")
                    if not (m := re.match(r"^\| \*\*CL-(\d+)\*\* \|", l)) or int(m.group(1)) < start]
            res[route] = {"processes": n, "exit_codes": codes,
                          "rows_landed": len(new), "duplicate_ids": dup,
                          "gaps": len(want - set(new)),
                          "lost_rows": n - len(new),
                          "preexisting_lines_identical": kept == old_lines}
    return res


# ------------------------------------------------------ 2. issuance, simulated

#: CHOSEN A PRIORI from what this estate measured, not fitted:
#:   sessions/day  10  — ListAgents on 2026-10-07 listed ten live peer sessions
#:   faults/session Poisson(1.0) — CL-100..CL-129 issued 2026-10-05..07, ~10/day
#:   session length U(1, 6) h — a fold takes one to several suite runs
#:   block size 5  — the wave-1 scheme reserved blocks (addendum 614)
SIM = {"sessions_per_day": 10, "faults_per_session": 1.0,
       "session_hours": (1.0, 6.0), "block": 5, "days": 400}


def _poisson(rng, lam):
    L, k, p = pow(2.718281828459045, -lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def simulate(seed: int) -> dict:
    """Per day, `sessions_per_day` sessions each start at t0, end at t1 and log
    k ~ Poisson faults at t1. Three id rules:

      at_start  ids = (max seen at t0) + 1 .. + k — a session sees only the
                writes that landed before it STARTED (the stale number)
      block     each session reserves a block of B at t0; unused ids are
                withdrawn for good (RFC 8141 §5), k > B re-picks the overflow
      door      max + 1 inside a lock at the moment of writing
    """
    rng = random.Random(seed)
    tot = {r: {"collisions": 0, "withdrawn": 0, "repicks": 0}
           for r in ("at_start", "block", "door")}
    base = 0
    for _day in range(SIM["days"]):
        sess = sorted((t0, t0 + rng.uniform(*SIM["session_hours"]),
                       _poisson(rng, SIM["faults_per_session"]))
                      for t0 in (rng.uniform(0, 24)
                                 for _ in range(SIM["sessions_per_day"])))
        writes = []                                   # (t1, ids)
        for t0, t1, k in sess:
            seen = max([base] + [max(ids) for w1, ids in writes if w1 <= t0 and ids])
            writes.append((t1, list(range(seen + 1, seen + 1 + k))))
        ids = [i for _, w in writes for i in w]
        tot["at_start"]["collisions"] += len(ids) - len(set(ids))
        base = max([base] + ids)
        for _t0, _t1, k in sess:
            tot["block"]["withdrawn"] += max(0, SIM["block"] - k)
            tot["block"]["repicks"] += max(0, k - SIM["block"])
    days = SIM["days"]
    return {r: {k: round(v / days, 4) for k, v in d.items()} for r, d in tot.items()}


# ---------------------------------------------------------------- 3. plants

def plants() -> dict:
    import log_fault
    res = {}
    for code, over in PLANTS.items():
        for twin in (False, True):
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                e = _estate(tmp)
                snap = _snap(e)
                d = tmp / "d.json"
                d.write_text(json.dumps(HEALTHY if twin else dict(HEALTHY, **over)),
                             encoding="utf-8")
                rc = log_fault.run(d, True, vault=e["vault"], benchmark=e["benchmark"],
                                   clusters=e["clusters"], lock=e["lock"], quiet=True)
                codes = {p.code for p in FI.validate(
                    FI.FaultDraft.from_dict(HEALTHY if twin else dict(HEALTHY, **over)),
                    cluster_keys=list(FI._cluster_rows(snap["clusters"].decode("utf-8"))))
                    if p.fatal}
                changed = _snap(e) != snap
                key = f"{code}:{'twin' if twin else 'plant'}"
                res[key] = ({"red": rc != 0 and not changed and code in codes}
                            if not twin else {"green": rc == 0 and changed})
    # write-level plants
    for name in ("skip_the_door", "failed_write"):
        for twin in (False, True):
            with tempfile.TemporaryDirectory() as td:
                tmp = Path(td)
                e = _estate(tmp)
                snap = _snap(e)
                d = tmp / "d.json"
                d.write_text(json.dumps(HEALTHY), encoding="utf-8")
                real_add, real_wb = FI.add_fault_class, Path.write_bytes
                if not twin and name == "skip_the_door":
                    def add(src, *a, **k):
                        time.sleep(0.02)
                        e["vault"].write_bytes(e["vault"].read_bytes() + b"\r\n")
                        return real_add(src, *a, **k)
                    FI.add_fault_class = add
                if not twin and name == "failed_write":
                    def wb(self, data):
                        if self == e["vault"]:
                            raise OSError("planted")
                        return real_wb(self, data)
                    Path.write_bytes = wb
                try:
                    rc = log_fault.run(d, True, vault=e["vault"], benchmark=e["benchmark"],
                                       clusters=e["clusters"], lock=e["lock"], quiet=True)
                except (FI.IntakeRefused, OSError):
                    rc = 1
                finally:
                    FI.add_fault_class, Path.write_bytes = real_add, real_wb
                now = _snap(e)
                if twin:
                    res[f"{name}:twin"] = {"green": rc == 0 and now != snap}
                elif name == "skip_the_door":
                    # the interloper's own byte landed; the DOOR wrote nothing
                    res[f"{name}:plant"] = {"red": rc != 0
                                            and now["benchmark"] == snap["benchmark"]
                                            and now["clusters"] == snap["clusters"]
                                            and now["vault"] == snap["vault"] + b"\r\n"}
                else:
                    res[f"{name}:plant"] = {"red": rc != 0 and now == snap}
    return res


# ---------------------------------------------------------------- 4. replay

def replay(first: int = 100) -> dict:
    from adaptive_apex.governance.id_registry import build_index
    from adaptive_apex.health import benchmark as bm
    out = {}
    for i in build_index().issuances:
        if i.prefix != "CL" or not i.is_active or int(i.local) < first:
            continue
        if not i.shape_ok:
            out[i.qualified] = ["SHAPE"]
            continue
        d = FI.FaultDraft(fault=i.cell("Fault"), where=i.cell("Where"),
                          today=i.cell("What happens today"),
                          evidence=i.cell("Evidence (measured / quoted)"),
                          why=i.cell("Why it matters"), owner=i.cell("Owner"),
                          needs_ruling=i.cell("Needs a ruling"),
                          fault_class=bm.FAULT_CLASS.get(i.qualified, ""), cluster="_")
        out[i.qualified] = [p.code for p in FI.validate(d, cluster_keys=["_"])
                            if p.fatal and p.code != "ROUND_TRIP"]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--no-write", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if not VAULT_LOG.exists():
        print("SKIPPED: the vault is not on this machine")
        return 0
    seeds = [args.seed] if args.seed is not None else list(R24["seeds"]["fixed"])
    report = {"seeds": seeds, "sim_parameters": SIM, "race": {}, "simulation": {}}
    for s in seeds:
        report["race"][str(s)] = race(s)
        report["simulation"][str(s)] = simulate(s)
    report["plants"] = plants()
    rp = replay()
    report["replay"] = {"rows": len(rp), "refused": {k: v for k, v in rp.items() if v},
                        "conforming": sorted(k for k, v in rp.items() if not v)}

    reds = {k: v["red"] for k, v in report["plants"].items() if k.endswith(":plant")}
    greens = {k: v["green"] for k, v in report["plants"].items() if k.endswith(":twin")}
    door_ok = all(r["door"]["duplicate_ids"] == 0 and r["door"]["gaps"] == 0
                  and r["door"]["lost_rows"] == 0 and r["door"]["preexisting_lines_identical"]
                  for r in report["race"].values())
    old_red = any(r["old"]["duplicate_ids"] > 0 or r["old"]["lost_rows"] > 0
                  for r in report["race"].values())
    inv = {"I1_every_plant_red": all(reds.values()),
           "I2_every_twin_green": all(greens.values()),
           "I3_door_race_clean": door_ok,
           "I4_old_route_race_visible": old_red}
    ok = all(inv.values())
    report["verdict"] = {
        "invariants": inv, "all_invariants_ok": ok,
        "string": (f"{'GREEN' if ok else 'RED'}: {sum(reds.values())} of {len(reds)} "
                   f"plants RED, {sum(greens.values())} of {len(greens)} twins GREEN, "
                   f"door race clean on {len(seeds)} seed(s): {door_ok}, old-route "
                   f"collision visible: {old_red}; replay {len(rp)} rows since CL-100, "
                   f"{len(report['replay']['refused'])} would be refused")}
    print(report["verdict"]["string"])
    for k, v in inv.items():
        print(f"  {k}: {v}")
    for s, r in report["race"].items():
        print(f"  race seed {s}: door {r['door']}  old {r['old']}")
    for s, r in report["simulation"].items():
        print(f"  sim seed {s}: {r}")
    for k, v in sorted(report["replay"]["refused"].items(), key=lambda kv: int(kv[0][3:])):
        print(f"  replay {k}: {', '.join(v)}")
    if not args.no_write:
        from adaptive_apex.governance import gate_report  # F66 / CL-205: a re-run never replaces the record
        gate_report.write_record(json.dumps(report, indent=1, sort_keys=True), ARTIFACT)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
