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
     The owner module is drafted from the Where cell's first path, the
     position the door reads it from (CL-380).

  Every estate is HERMETIC (CL-380, ruled option a+, addendum 868): its own
  assignments ledger with F27 handed in it, every door call passing that root
  and `PLANT_DAY`, and the healthy draft read from the ONE copy in
  `tests/test_fault_intake.py`. Before that fix the default mode could not
  read GREEN: its own draft predated the owner-module rule.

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
        "CLUSTER_UNKNOWN, CLUSTER_CHOICE, NEW_CLUSTER_FIELDS, NEW_CLUSTER_EXISTS, NEW_CLUSTER_KEY, NEW_CLUSTER_NUMBER_TAKEN (added 2026-10-07: a reused F-number got past an exact-key test), "
        "and the six rules the door gained after 2026-10-07: OWNER_MODULE, "
        "OWNER_MODULE_NOT_FIRST, NEW_CLUSTER_TIER, NOT_JOINED_UNREASONED, "
        "OWNER_CONFLICT, OWNER_FIELDS (added 2026-10-26, CL-380 ruled option a+, "
        "addendum 868; ROUND_TRIP and SHAPE stay unplanted) "
        "— each must be refused by its own code and write nothing",
        "--plant-skip-the-door: a writer that does not take the door's lock "
        "edits the log while the door holds it — the door must refuse and "
        "write nothing in any of the three files",
        "--plant-failed-write: the vault write raises — benchmark.py and "
        "fold_clusters.py must be restored byte for byte",
        "the OLD route under the race (id read at session start) must produce "
        "at least one duplicate id — the plant that proves the race leg can see "
        "a collision at all",
        "--cl657 P1, P2, P3 (added 2026-11-11, CL-657): a per-tree lock with per-tree "
        "keys, a shared lock with per-tree keys, and a per-tree lock with shared keys, "
        "each raced by real processes from separate planted worktrees - each must "
        "issue a duplicate cluster number",
    ],
    "green": [
        "the healthy twin of every plant passes and is written",
        "N concurrent door processes: N distinct contiguous ids, every "
        "pre-existing line byte-identical, every new id in its cluster",
        "--cl657 T: the fixed door (one lock at the live root, the taken set from "
        "the shared board inside it) issues no duplicate and one contiguous run",
    ],
    "same_path": "tools/log_fault.run over copies of the same three real files; "
                 "plant and twin differ only by the planted defect",
    "seeds": {"fixed": [20261007, 7], "fresh": "the run day"},
}

#: the day every planted estate's assignment and every door call is dated —
#: fixed, so a run reads no clock (CL-380, ruled option a+, addendum 868)
PLANT_DAY = "2026-10-23"


def shared_healthy(**over) -> dict:
    """The door's healthy draft, read from the ONE copy:
    `tests/test_fault_intake.py` `healthy`. CL-380 (ruled option a+, addendum
    868): this gate's own copy predated the owner-module rule (6cfdbd56,
    2026-10-08), the door refused every healthy twin, and the default mode
    could never read GREEN. Reading the test's copy means a new door rule that
    changes the healthy draft changes it here in the same act."""
    import importlib.util as _u
    m = sys.modules.get("_mc_fault_intake_tfi")
    if m is None:
        spec = _u.spec_from_file_location("_mc_fault_intake_tfi",
                                          REPO / "tests" / "test_fault_intake.py")
        m = _u.module_from_spec(spec)
        sys.modules["_mc_fault_intake_tfi"] = m
        spec.loader.exec_module(m)
    return m.healthy(**dict({"class_comment": "planted by mc_fault_intake"}, **over))


HEALTHY = shared_healthy()

NJ = {k: "a planted cluster that shares no mechanism with this one, declined on purpose"
      for k in ("F27-FAULT-INTAKE", "F35-SITTING-RULING-ROUTE", "F91-SESSION-ACCOUNTABILITY")}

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
    # the rules added after 2026-10-07, each planted alone (CL-380, option a+;
    # ROUND_TRIP and SHAPE stay unplanted: not reachable alone through a draft)
    "OWNER_MODULE": dict(owner_module=""),
    "OWNER_MODULE_NOT_FIRST": dict(owner_module="tools/log_fault.py"),
    "NEW_CLUSTER_TIER": dict(cluster=None, new_cluster={
    # F74 / CL-855 (session A6, 2026-11-19): the planted new-cluster keys use F999. F199 was issued as a real
    # cluster (F199-PIT-REPLAY-PROOFS, 74a919d0), so NEW_CLUSTER_NUMBER_TAKEN fired in place of each plant's
    # own refusal and I1 read 21 of 22 plants RED.
        "key": "F999-PLANTED-TIER", "mechanism": "m", "files": ["a.py"], "tier": 9},
        not_joined=NJ, assign_to={"session": "planted-new-owner", "handed_by": "planted"}),
    "NOT_JOINED_UNREASONED": dict(cluster=None, new_cluster={
        "key": "F999-PLANTED-NEW", "mechanism": "m", "files": ["a.py"], "tier": 3},
        assign_to={"session": "planted-new-owner", "handed_by": "planted"}),
    "OWNER_CONFLICT": dict(assign_to={"session": "someone-else", "handed_by": "planted"}),
    # an UNOWNED cluster is the only place OWNER_FIELDS can fire (owner_check order)
    "OWNER_FIELDS": dict(cluster=None, new_cluster={
        "key": "F999-PLANTED-FIELDS", "mechanism": "m", "files": ["a.py"], "tier": 3},
        not_joined=NJ, assign_to={"session": "planted-new-owner"}),
}


def _estate(tmp: Path) -> dict:
    e = {"vault": tmp / "open-items.md", "benchmark": tmp / "benchmark.py",
         "clusters": tmp / "fold_clusters.py", "lock": tmp / "door.md.lock"}
    e["vault"].write_bytes(VAULT_LOG.read_bytes())
    e["benchmark"].write_bytes((REPO / "adaptive_apex/health/benchmark.py").read_bytes())
    e["clusters"].write_bytes((REPO / "tools/fold_clusters.py").read_bytes())
    # CL-380 (option a+): hermetic — the estate's own assignments ledger, F27
    # handed in it, so no door call here reads the live one
    from adaptive_apex.governance import assignments as AS
    e["assign"] = tmp / "assignments"
    e["classes_ahead_dropped"] = drop_classes_ahead(e)
    AS.hand("F27-FAULT-INTAKE", "planted-owner", by="planted", on=PLANT_DAY,
            rows=[], root=e["assign"])
    return e


def drop_classes_ahead(e: dict) -> list:
    """A peer's door call lands its FAULT_CLASS lines before its vault rows
    (repo side first, by protocol), so a live benchmark copy may carry classes
    for ids this estate's log copy has not issued, and every planted door then
    refuses ("CL-367 already has a FAULT_CLASS entry" - the CL-363 legs'
    fourth run). The COPY drops them through the door module's one helper
    (`fault_intake.classes_ahead_dropped`, CL-402, shared with the tests'
    estate); the live file is never touched. Returns the ids dropped."""
    kept, ahead = FI.classes_ahead_dropped(e["benchmark"].read_text(encoding="utf-8"),
                                           e["vault"].read_text(encoding="utf-8"))
    if ahead:
        cl363_put(e["benchmark"], kept.encode("utf-8"))
    return ahead


def _snap(e):
    return {k: e[k].read_bytes() for k in ("vault", "benchmark", "clusters")}


# ------------------------------------------------------------ 1. the race

_DOOR = ("import sys; from pathlib import Path; sys.path.insert(0, {r!r}); "
         "sys.path.insert(0, {t!r}); import log_fault, time; "
         "time.sleep(max(0.0, {at!r} - time.time())); "
         "sys.exit(log_fault.run(Path({d!r}), True, vault=Path({v!r}), "
         "benchmark=Path({b!r}), clusters=Path({c!r}), lock=Path({l!r}), quiet=True, "
         "on={on!r}, assign_root=Path({a!r})))")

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
                           b=str(e["benchmark"]), c=str(e["clusters"]), l=str(e["lock"]), a=str(e["assign"]), on=PLANT_DAY,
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
                                   clusters=e["clusters"], lock=e["lock"], quiet=True,
                                   on=PLANT_DAY, assign_root=e["assign"])
                _d = FI.FaultDraft.from_dict(HEALTHY if twin else dict(HEALTHY, **over))
                codes = {p.code for p in FI.validate(
                    _d, cluster_keys=list(FI._cluster_rows(snap["clusters"].decode("utf-8"))))
                    if p.fatal} | {p.code for p in log_fault.owner_problems(
                        _d, assign_root=e["assign"])}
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
                                       clusters=e["clusters"], lock=e["lock"], quiet=True,
                                   on=PLANT_DAY, assign_root=e["assign"])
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
        _w = FI.where_paths(i.cell("Where") or "")
        d = FI.FaultDraft(owner_module=(_w[0] if _w else ""),
                          fault=i.cell("Fault"), where=i.cell("Where"),
                          today=i.cell("What happens today"),
                          evidence=i.cell("Evidence (measured / quoted)"),
                          why=i.cell("Why it matters"), owner=i.cell("Owner"),
                          needs_ruling=i.cell("Needs a ruling"),
                          fault_class=bm.FAULT_CLASS.get(i.qualified, ""), cluster="_")
        out[i.qualified] = [p.code for p in FI.validate(d, cluster_keys=["_"], cl_id=i.qualified)
                            if p.fatal and p.code != "ROUND_TRIP"]
    return out



# ======================================================================
# CL-363 legs (--cl363): one register read per door call
# ======================================================================
# They live HERE, in the door's own gate, because `tests/test_fault_intake.py`
# `test_nothing_unattended_can_call_the_door` (HC-39d) admits the door's gate
# by this file's name and its docstring permits "its own gate on tmp copies";
# a second gate file would have needed the check widened, and R3 forbids
# changing a check to accommodate a build. Default mode is unchanged.
#
# MC gate for CL-363 (F27 FAULT-INTAKE): does ONE register index per door
# call give the same answers as one per cluster, at a cost that no longer grows
# with the cluster count, read from ONE snapshot — and does the id the door
# issues still come from its own fresh read inside the lock?
#
# Every leg runs on a PRIVATE COPY of the vault's registers in a temp directory,
# selected the way the door selects it (`build_index(vault=...)` in process,
# `AMOS_VAULT` for the subprocess doors). The live vault is only read.
#
#   S0  the registers as they are on disk now
#   S3  the same with the fault-log table re-rendered by Obsidian Live Preview
#       (`scripts/mc_f46_register_shape.py` `obsidian`), the state CL-363 was
#       measured in (~4.5x slower to parse)
#
# Legs and invariants (pre-registered 2026-10-23, before the first run):
#
#   I1  EQUIVALENCE. On S0 and S3, every cluster's surface (open_only False
#       and True) and the proposal for EVERY live fault row's Where cell are
#       identical between the pre-fold `fold_clusters.row_modules` (pinned at
#       BASE, one index per call) and the built one (one index per view).
#   I2  COST. One proposal reads the register ONCE; with the cluster list
#       doubled it still reads once (the old route read once per cluster); a
#       door dry run reads it at most once.
#   I3  RE-RENDER. Six concurrent door processes on S3 all succeed inside the
#       unchanged 120 s of `tests/test_fault_intake.py`, with six contiguous
#       new ids and every earlier line kept.
#   I4  ISSUANCE STAYS FRESH. A row another door writes between this door's
#       proposal and its lock is seen: the door issues the id after it.
#   I5  ONE SNAPSHOT. A register that changes part-way through a proposal:
#       the old route can mix the two (read skew, Berenson et al. 1995, A5A);
#       the built route answers from one snapshot.
#
# Plants, each must turn its invariant RED:
#   P1  `row_modules` ignores the index it is handed       -> I2 RED
#   P2  the built route reads a DIFFERENT register         -> I1 RED
#   P3  issuance from the number read before the lock      -> I4 RED
#   P4  P1's patch under the changing register             -> I5 RED
#
#     py -3.14 scripts/mc_fault_intake.py --cl363      # record under artifacts/mc_cl363_door_index/

import contextlib                                                 # noqa: E402
import importlib.util                                             # noqa: E402
import shutil                                                     # noqa: E402

import adaptive_apex.governance.id_registry as IR                 # noqa: E402
from adaptive_apex.governance import register_shape as RS         # noqa: E402

#: the commit before this fold: the OLD route is read from here, never retyped
CL363_BASE = "2bc3a442"
CL363_RECORD_DIR = REPO / "artifacts" / "mc_cl363_door_index"
CL363_PROBE = "zz_cl363_skew_probe.py"
CL363_DOOR_TIMEOUT_S = 120     # tests/test_fault_intake.py's own wait, unchanged

CL363_R24 = {
    "red": [
        "P1: fold_clusters._index ignores the view's one-read scope - the "
        "proposal must read the register once per cluster again (I2 RED)",
        "P2: the built route is handed an index of a DIFFERENT register - the "
        "equivalence leg must see the difference (I1 RED)",
        "P3: the door issues the id read BEFORE its lock - a row written "
        "between proposal and lock is duplicated (I4 RED)",
        "P4: P1's patch while the register changes part-way through a "
        "proposal - the built route mixes two snapshots (I5 RED)",
    ],
    "green": [
        "the built route on S0 and S3: identical surfaces and proposals to the "
        "pre-fold route, one register read per proposal and per door call, "
        "six concurrent doors inside 120 s on the re-rendered register, the "
        "fresh id after an interleaved write, one snapshot per proposal",
    ],
    "same_path": "fault_intake.propose_clusters and tools/log_fault.run over "
                 "private copies of the same registers; plant and twin differ "
                 "only by the planted patch",
    "seeds": {"fixed": ["none drawn: the registers, the planted render and "
                        "the planted rows are fixed text"],
              "fresh": "the run day's live registers, copied"},
}


def cl363_put(p: Path, data: bytes) -> None:
    p.write_bytes(data)


def cl363_load(name: str, path: Path = None, text: str = None):
    spec = importlib.util.spec_from_file_location(name, str(path) if path else name + ".py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m          # a dataclass reads its own module back
    if text is None:
        spec.loader.exec_module(m)
    else:
        exec(compile(text, f"{CL363_BASE}:{name}", "exec"), m.__dict__)
    return m


def cl363_git(*a) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", *a], cwd=str(REPO), capture_output=True, text=True,
                          env=env, encoding="utf-8", check=True).stdout


def cl363_vault_copy(dst: Path, state: str, live: Path) -> Path:
    b = dst.joinpath(*IR.BUILD_DIR)
    b.mkdir(parents=True)
    for reg in sorted({s.register for s in IR.ISSUANCE_SITES}):
        shutil.copyfile(live.joinpath(*IR.BUILD_DIR, reg), b / reg)
    if state == "S3":
        p = b / "open-items.md"
        t = p.read_text(encoding="utf-8")
        f46 = cl363_load("mc_f46_register_shape", REPO / "scripts" / "mc_f46_register_shape.py")
        cl363_put(p, f46.obsidian(t, cl363_fault_table_no(t)).encode("utf-8"))
    return dst


def cl363_fault_table_no(text: str) -> int:
    site = [s for s in IR.ISSUANCE_SITES if s.header and "Needs a ruling" in s.header][0]
    for k, t in enumerate(RS.tables(text)):
        if tuple(IR._cells(text.split("\n")[t.first])) == site.header:
            return k
    raise RuntimeError("fault-log table not found")


@contextlib.contextmanager
def cl363_reads(supplier):
    """Route every `build_index()` to `supplier(call_no)` and count the calls."""
    orig, n = IR.build_index, [0]

    def counted(*a, **k):
        n[0] += 1
        return supplier(n[0])
    IR.build_index = counted
    try:
        yield n
    finally:
        IR.build_index = orig


def cl363_wheres(idx):
    out = {}
    for i in idx.issuances:
        if i.prefix != "CL":
            continue
        try:
            w = i.cell("Where") or ""
        except Exception:
            continue
        out[i.local] = w
    return out


# --------------------------------------------------------------- I1 and I2

def cl363_equivalence(fc_new, fc_old, vault: Path, other_index=None) -> dict:
    """Old (CL363_BASE, one index per call) against new (one per view) on `vault`.
    `other_index` is P2: the new route handed another register's index."""
    idx = IR.build_index(vault=vault)
    with cl363_reads(lambda _n: IR.__dict__["_cl363_orig"](vault=vault)) as calls:
        t0 = time.perf_counter()
        old_rm = {c.key: fc_old.row_modules(c) for c in fc_new.CLUSTERS}
        old_open = {c.key: fc_old.row_modules(c, open_only=True) for c in fc_new.CLUSTERS}
        old_s = time.perf_counter() - t0
        old_calls = calls[0]
    new_idx = other_index if other_index is not None else idx
    new_rm = {c.key: fc_new.row_modules(c, index=new_idx) for c in fc_new.CLUSTERS}
    new_open = {c.key: fc_new.row_modules(c, open_only=True, index=new_idx)
                for c in fc_new.CLUSTERS}
    diff_surface = sorted(k for k in old_rm if old_rm[k] != new_rm[k])
    diff_open = sorted(k for k in old_open if old_open[k] != new_open[k])
    wheres = cl363_wheres(idx)
    diff_prop = []
    for local, w in wheres.items():
        a = FI.propose_clusters(w, row_modules=lambda c: old_rm[c.key])
        b = FI.propose_clusters(w, index=new_idx)
        if a != b:
            diff_prop.append(local)
    return {"clusters": len(fc_new.CLUSTERS), "rows_replayed": len(wheres),
            "surface_differences": diff_surface, "open_surface_differences": diff_open,
            "proposal_differences": diff_prop,
            "old_reads_for_all_surfaces": old_calls, "old_seconds": round(old_s, 2)}


def cl363_cost(fc_new, vault: Path) -> dict:
    where = "`adaptive_apex/governance/fault_intake.py` `tools/fold_clusters.py`"
    one = IR.__dict__["_cl363_orig"](vault=vault)
    with cl363_reads(lambda _n: one) as n:
        FI.propose_clusters(where)
        single = n[0]
    with cl363_reads(lambda _n: one) as n:
        FI.propose_clusters(where, clusters=tuple(fc_new.CLUSTERS) * 2)
        doubled = n[0]
    t0 = time.perf_counter()
    IR.__dict__["_cl363_orig"](vault=vault)
    t_index = time.perf_counter() - t0
    return {"reads_per_proposal": single, "reads_with_clusters_doubled": doubled,
            "seconds_per_index": round(t_index, 3)}


# --------------------------------------------------------------- the door

#: the door's healthy draft as `tests/test_fault_intake.py` `healthy` states it
#: today. NOT this file's own HEALTHY (above): that one predates the
#: owner-module rule and the door now refuses it (found by this gate's first run)
#: (CL-380, option a+: now read from that one copy, never restated here)
CL363_HEALTHY = shared_healthy(class_comment="planted by mc_fault_intake --cl363")


def cl363_healthy(**over) -> dict:
    d = dict(CL363_HEALTHY)
    d.update(over)
    return d


def cl363_estate(tmp: Path, vault: Path) -> dict:
    """The door's WRITE target is always the CLEAN log (S0's), as the test's
    pinned copy is; `vault` only says which register the PROPOSAL reads. A
    door writing into a re-rendered log refuses by F46's design (found by
    this gate's third run, which pointed both at S3)."""
    from adaptive_apex.governance import assignments as AS
    clean = vault.parent.parent / "S0" / "vault"
    tmp.mkdir(parents=True, exist_ok=True)
    e = {"vault": tmp / "open-items.md", "benchmark": tmp / "benchmark.py",
         "clusters": tmp / "fold_clusters.py", "lock": tmp / "door.md.lock",
         "assign": tmp / "assignments", "dir": tmp}
    shutil.copyfile(clean.joinpath(*IR.BUILD_DIR, "open-items.md"), e["vault"])
    shutil.copyfile(REPO / "adaptive_apex" / "health" / "benchmark.py", e["benchmark"])
    shutil.copyfile(REPO / "tools" / "fold_clusters.py", e["clusters"])
    e["classes_ahead_dropped"] = drop_classes_ahead(e)
    AS.hand("F27-FAULT-INTAKE", "planted-owner", by="planted", on=PLANT_DAY,
            rows=[], root=e["assign"])
    return e


def cl363_draft(e: dict, k: int) -> Path:
    p = e["dir"] / f"draft{k}.json"
    cl363_put(p, json.dumps(cl363_healthy(fault=f"**[HEALTH]** cl363 planted {k}")).encode("utf-8"))
    return p


def cl363_door_reads(vault: Path) -> dict:
    import log_fault
    e = cl363_estate(Path(tempfile.mkdtemp(dir=vault.parent)), vault)
    one = IR.__dict__["_cl363_orig"](vault=vault)
    with cl363_reads(lambda _n: one) as n:
        rc = log_fault.run(cl363_draft(e, 0), False, vault=e["vault"], benchmark=e["benchmark"],
                           clusters=e["clusters"], lock=e["lock"], quiet=True,
                           on=PLANT_DAY, assign_root=e["assign"])
    return {"dry_run_rc": rc, "reads_per_door_dry_run": n[0]}


def cl363_concurrent(vault: Path, n: int = 6) -> dict:
    e = cl363_estate(Path(tempfile.mkdtemp(dir=vault.parent)), vault)
    before = e["vault"].read_text(encoding="utf-8")
    start = FI.next_id(before)
    env = dict(os.environ, AMOS_VAULT=str(vault), PYTHONIOENCODING="utf-8")
    procs = []
    for k in range(n):
        code = ("import sys; from pathlib import Path; "
                f"sys.path.insert(0, {str(REPO)!r}); sys.path.insert(0, {str(REPO / 'tools')!r}); "
                "import log_fault; "
                f"sys.exit(log_fault.run(Path({str(cl363_draft(e, k))!r}), True, vault=Path({str(e['vault'])!r}), "
                f"benchmark=Path({str(e['benchmark'])!r}), clusters=Path({str(e['clusters'])!r}), "
                f"lock=Path({str(e['lock'])!r}), quiet=True, on={PLANT_DAY!r}, "
                f"assign_root=Path({str(e['assign'])!r})))")
        procs.append(subprocess.Popen([sys.executable, "-c", code], cwd=str(REPO), env=env))
    t0 = time.perf_counter()
    rcs = []
    for pr in procs:
        left = max(0.1, CL363_DOOR_TIMEOUT_S - (time.perf_counter() - t0))
        try:
            rcs.append(pr.wait(timeout=left))
        except subprocess.TimeoutExpired:
            pr.kill()
            pr.wait()
            rcs.append("timeout")
    wall = time.perf_counter() - t0
    after = e["vault"].read_text(encoding="utf-8")
    new = sorted(set(FI.issued_ids(after)) - set(FI.issued_ids(before)))
    kept = [l for l in after.split("\n")
            if not re.match(r"^\| \*\*CL-(\d+)\*\* \|", l)
            or int(re.match(r"^\| \*\*CL-(\d+)\*\*", l).group(1)) < start]
    return {"exit_codes": rcs, "wall_seconds": round(wall, 1),
            "classes_ahead_dropped_from_the_copy": e["classes_ahead_dropped"],
            "ids_contiguous": new == list(range(start, start + n)),
            "earlier_lines_kept": kept == before.split("\n")}


def cl363_fresh_issuance(vault: Path, stale: bool = False) -> dict:
    """I4: another door writes a row between this door's proposal and its lock."""
    import log_fault
    e = cl363_estate(Path(tempfile.mkdtemp(dir=vault.parent)), vault)
    start = FI.next_id(e["vault"].read_text(encoding="utf-8"))
    orig_prop, orig_next = FI.propose_clusters, FI.next_id
    one = IR.__dict__["_cl363_orig"](vault=vault)
    seen = {}

    def interleaved(where, *a, **k):
        out = orig_prop(where, *a, **k)
        t = e["vault"].read_text(encoding="utf-8")
        if f"| **CL-{start}** |" not in t:                 # the peer's row, once
            d = FI.FaultDraft.from_dict(cl363_healthy(fault="**[HEALTH]** cl363 peer row"))
            body, _at = FI.insert_row(t, FI.compose_row(start, d))
            cl363_put(e["vault"], body.encode("utf-8"))
        return out

    def first_read(text, *a, **k):     # P3: the number read before the peer's row
        return seen["n"]
    FI.propose_clusters = interleaved
    if stale:
        seen["n"] = start
        FI.next_id = first_read
    try:
        with cl363_reads(lambda _n: one):
            p = cl363_draft(e, 1)
            try:
                rc, err = log_fault.run(p, True, vault=e["vault"], benchmark=e["benchmark"],
                                        clusters=e["clusters"], lock=e["lock"], quiet=True,
                                        on=PLANT_DAY, assign_root=e["assign"]), ""
            except Exception as exc:          # a refusal INSIDE the lock, e.g. a taken id
                rc, err = "raised", f"{type(exc).__name__}: {exc}"
    finally:
        FI.propose_clusters, FI.next_id = orig_prop, orig_next
    ids = FI.issued_ids(e["vault"].read_text(encoding="utf-8"))
    return {"rc": rc, "error": err, "peer_id": start,
            "ids_from_start": sorted(i for i in ids if i >= start),
            "duplicate": len(ids) != len(set(ids))}


# --------------------------------------------------------------- I5

def cl363_scope_blind(index=None):
    """P1 / P4: `_index` as it would be without the one-read scope."""
    return index if index is not None else IR.build_index()


def cl363_skew(fc_new, fc_old, vault: Path, ignore_index: bool = False) -> dict:
    """Two registers, A then B; B adds CL363_PROBE to one row of an early cluster and
    one of a late cluster. A read that switches part-way mixes them."""
    a_idx = IR.__dict__["_cl363_orig"](vault=vault)
    wheres = cl363_wheres(a_idx)
    order = [c for c in fc_new.CLUSTERS if any(r in wheres for r in c.rows)]
    early, late = order[0], order[-1]
    vb = Path(tempfile.mkdtemp(dir=vault.parent)) / "vault_b"
    shutil.copytree(vault, vb)
    p = vb.joinpath(*IR.BUILD_DIR, "open-items.md")
    lines = p.read_text(encoding="utf-8").split("\n")
    for c in (early, late):
        r = next(r for r in c.rows if r in wheres)
        k = next(k for k, l in enumerate(lines) if l.startswith(f"| **CL-{r}** |"))
        w = wheres[r]
        assert lines[k].count(w) >= 1, (r, "Where text not found verbatim")
        lines[k] = lines[k].replace(w, w + f" `{CL363_PROBE}`", 1)
    cl363_put(p, "\n".join(lines).encode("utf-8"))
    b_idx = IR.__dict__["_cl363_orig"](vault=vb)
    half = len(fc_new.CLUSTERS) // 2
    where = f"`{CL363_PROBE}`"

    def switching(n):
        return a_idx if n <= half else b_idx
    pure_a = FI.propose_clusters(where, index=a_idx)
    pure_b = FI.propose_clusters(where, index=b_idx)
    with cl363_reads(switching):
        old = FI.propose_clusters(where, row_modules=fc_old.row_modules)
    orig_ix = fc_new._index
    if ignore_index:                                       # P4: P1's patch
        fc_new._index = cl363_scope_blind
    try:
        with cl363_reads(switching):
            new = FI.propose_clusters(where)
    finally:
        fc_new._index = orig_ix
    keys = lambda ps: sorted(k for k, *_ in ps)            # noqa: E731
    return {"early": early.key, "late": late.key, "pure_a": keys(pure_a),
            "pure_b": keys(pure_b), "old_route": keys(old), "built_route": keys(new),
            "old_mixed": keys(old) not in (keys(pure_a), keys(pure_b)),
            "built_one_snapshot": keys(new) in (keys(pure_a), keys(pure_b))}


# --------------------------------------------------------------- cl363_run

def cl363_run(record: bool = True) -> dict:
    IR._cl363_orig = IR.build_index
    live = vault_root()
    root = Path(tempfile.mkdtemp(prefix="mc_cl363_"))
    fc_new = FI._clusters_module()
    old_src = cl363_git("show", f"{CL363_BASE}:tools/fold_clusters.py")
    fc_old = cl363_load("fold_clusters_base", REPO / "tools" / "fold_clusters.py", text=old_src)
    out = {"base": CL363_BASE, "states": {}}
    try:
        for state in ("S0", "S3"):
            v = cl363_vault_copy(root / state / "vault", state, live)
            st = {"equivalence": cl363_equivalence(fc_new, fc_old, v), "cost": cl363_cost(fc_new, v),
                  "door": cl363_door_reads(v), "concurrent": cl363_concurrent(v)}
            out["states"][state] = st
        v0 = root / "S0" / "vault"
        out["fresh"] = cl363_fresh_issuance(v0)
        out["skew"] = cl363_skew(fc_new, fc_old, v0)
        # plants
        b_vault = Path(tempfile.mkdtemp(dir=root)) / "vault_p2"
        shutil.copytree(v0, b_vault)
        p = b_vault.joinpath(*IR.BUILD_DIR, "open-items.md")
        t = p.read_text(encoding="utf-8")
        wheres = cl363_wheres(IR._cl363_orig(vault=v0))
        r = next(r for c in fc_new.CLUSTERS for r in c.rows if r in wheres)
        line = next(l for l in t.split("\n") if l.startswith(f"| **CL-{r}** |"))
        cl363_put(p, t.replace(line, line.replace(wheres[r], wheres[r] + f" `{CL363_PROBE}`", 1), 1)
             .encode("utf-8"))
        p2 = cl363_equivalence(fc_new, fc_old, v0, other_index=IR._cl363_orig(vault=b_vault))
        orig_ix = fc_new._index
        fc_new._index = cl363_scope_blind                  # P1
        try:
            p1 = cl363_cost(fc_new, v0)
        finally:
            fc_new._index = orig_ix
        p3 = cl363_fresh_issuance(v0, stale=True)
        p4 = cl363_skew(fc_new, fc_old, v0, ignore_index=True)
    finally:
        del IR._cl363_orig
        shutil.rmtree(root, ignore_errors=True)

    s0, s3 = out["states"]["S0"], out["states"]["S3"]
    eq_ok = lambda e: not (e["surface_differences"] or e["open_surface_differences"]  # noqa: E731
                           or e["proposal_differences"])
    inv = {
        "I1": eq_ok(s0["equivalence"]) and eq_ok(s3["equivalence"]),
        "I2": all(s["cost"]["reads_per_proposal"] == 1
                  and s["cost"]["reads_with_clusters_doubled"] == 1
                  and s["door"]["reads_per_door_dry_run"] <= 1
                  and s["door"]["dry_run_rc"] == 0 for s in (s0, s3)),
        "I3": all(s["concurrent"]["exit_codes"] == [0] * 6 and s["concurrent"]["ids_contiguous"]
                  and s["concurrent"]["earlier_lines_kept"] for s in (s0, s3)),
        "I4": (out["fresh"]["rc"] == 0 and not out["fresh"]["duplicate"]
               and out["fresh"]["ids_from_start"] == [out["fresh"]["peer_id"],
                                                      out["fresh"]["peer_id"] + 1]),
        "I5": out["skew"]["old_mixed"] and out["skew"]["built_one_snapshot"],
    }
    plants = {
        "P1": {"red": p1["reads_per_proposal"] > 1, "detail": p1},
        "P2": {"red": not eq_ok(p2), "detail": {k: p2[k] for k in (
            "surface_differences", "open_surface_differences", "proposal_differences")}},
        # RED only on the defect itself - a duplicate id, or the door's own
        # refusal of a TAKEN id - never on a refusal of the draft (the first
        # run's P3 read RED that way while every door refused the draft)
        "P3": {"red": p3["duplicate"] or f"CL-{p3['peer_id']}" in p3["error"],
               "detail": p3},
        "P4": {"red": not p4["built_one_snapshot"], "detail": p4},
    }
    ok = all(inv.values()) and all(p["red"] for p in plants.values())
    out.update({"invariants": inv, "plants": plants, "plants_run": len(plants),
                "verdict": ("GREEN" if ok else "RED") + f": {sum(inv.values())} of "
                f"{len(inv)} invariants, {sum(p['red'] for p in plants.values())} of "
                f"{len(plants)} plants RED", "R24": CL363_R24})
    if record:
        from adaptive_apex.governance import gate_report
        day = time.strftime("%Y-%m-%d")
        gate_report.write_record(json.dumps(out, indent=1, sort_keys=True, default=str),
                                 CL363_RECORD_DIR / f"run_{day}.json")
    return out

# ---------------------------------------------------------------- CL-657 leg
# CL-657 (F27, 2026-11-11, session A4): do concurrent doors in SEPARATE
# worktrees ever issue one cluster number twice? R24 PRE-REGISTERED before the
# first run of this leg:
#   C1  NO DUPLICATE: under the fixed door (one lock at the live root; the
#       taken set read from the shared board INSIDE it), no world issues one
#       number twice. Zero, not "rare": a lock that serialises lets none by.
#   C2  CONTIGUOUS: the fixed door's numbers in a world are one run above the
#       planted base, nothing skipped, nothing reused.
#   C3  PLANT P1 per-tree lock + per-tree keys (the base's shape) duplicates
#       in at least one world per seed, or the leg cannot see the fault.
#   C4  PLANT P2 shared lock + per-tree keys duplicates: the lock alone is not
#       the fix (each tree reads its own file).
#   C5  PLANT P3 per-tree lock + shared keys duplicates: a shared read outside
#       a common lock races (Bishop and Dilger 1996, check-then-use).
# Real OS processes, each in its own planted worktree folder with its own
# clusters file, one planted board shared by all - the estate's real shape.
CL657_WORLDS, CL657_PROCS, CL657_BASE = 6, 4, 500

CL657_WORKER = """
import sys, time
from pathlib import Path
sys.path.insert(0, {repo!r})
from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance import assignments as AS
arm, tree, live, board = {arm!r}, Path({tree!r}), Path({live!r}), Path({board!r})
mine = tree / "clusters.py"
lock = (live if arm in ("T", "P2") else tree) / "door.md.lock"
with FI.door_lock(lock):
    src = mine.read_text(encoding="utf-8")
    taken = (FI.shared_cluster_numbers(assign_root=board, live_clusters=None)
             if arm in ("T", "P3") else set())
    n = FI.next_cluster_number(list(FI._cluster_rows(src)), taken=taken)
    time.sleep({think!r})
    key = "F%d-%s" % (n, {who!r})
    mine.write_text(FI.add_cluster(src, {{"key": key, "mechanism": "m", "files": ["a.py"],
                                        "tier": 3}}, str(n), taken=taken), encoding="utf-8")
    AS.hand(key, {who!r}, by="mc_fault_intake --cl657", on={day!r}, rows=[], root=board)
print(n)
"""

CL657_SEED_SRC = """CLUSTERS = (
    Cluster(
        key="F%d-PLANTED-BASE",
        mechanism="m",
        rows=("1",),
        founded_on=("1",),
        files=("a.py",),
        tier=3,
    ),
)
"""


def cl657_world(arm: str, rng, tmp: Path) -> list:
    import subprocess
    live = tmp / "live"
    board = live / "board"
    live.mkdir(parents=True)
    procs = []
    for k in range(CL657_PROCS):
        tree = tmp / f"wt-{k}"
        tree.mkdir()
        (tree / "clusters.py").write_text(CL657_SEED_SRC % CL657_BASE, encoding="utf-8")
        code = CL657_WORKER.format(repo=str(REPO), arm=arm, tree=str(tree), live=str(live),
                                   board=str(board), think=round(rng.uniform(0.05, 0.25), 3),
                                   who=f"S{k}", day=PLANT_DAY)
        procs.append(subprocess.Popen([sys.executable, "-c", code], cwd=str(REPO),
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE))
    out = []
    for pr in procs:
        o, e = pr.communicate(timeout=180)
        if pr.returncode != 0:
            raise RuntimeError(f"cl657 worker failed: {e.decode('utf-8', 'replace')[-400:]}")
        out.append(int(o.decode().strip().splitlines()[-1]))
    return out


def cl657_seed(seed: int) -> dict:
    import random
    import tempfile
    rng = random.Random(seed)
    res = {}
    for arm in ("T", "P1", "P2", "P3"):
        dup, contiguous, issued = 0, 0, []
        for _ in range(CL657_WORLDS):
            with tempfile.TemporaryDirectory(prefix="mc657_") as d:
                nums = cl657_world(arm, rng, Path(d))
            issued.append(sorted(nums))
            dup += len(set(nums)) < len(nums)
            contiguous += sorted(nums) == list(range(CL657_BASE + 1, CL657_BASE + 1 + CL657_PROCS))
        res[arm] = {"duplicate_worlds": dup, "contiguous_worlds": contiguous,
                    "worlds": CL657_WORLDS, "issued": issued}
    return res


def cl657_run(seeds, record: bool = True) -> dict:
    out = {"leg": "CL-657", "seeds": {}, "worlds": CL657_WORLDS, "procs": CL657_PROCS}
    bad = []
    for s in seeds:
        r = cl657_seed(s)
        why = []
        if r["T"]["duplicate_worlds"]:
            why.append(f"C1: the fixed door duplicated in {r['T']['duplicate_worlds']} world(s)")
        if r["T"]["contiguous_worlds"] != r["T"]["worlds"]:
            why.append("C2: the fixed door's numbers were not one contiguous run")
        for arm, inv in (("P1", "C3"), ("P2", "C4"), ("P3", "C5")):
            if r[arm]["duplicate_worlds"] == 0:
                why.append(f"{inv}: plant {arm} issued no duplicate - the leg cannot see the fault")
        out["seeds"][str(s)] = {"result": r, "red": why}
        bad += [f"seed {s}: {w}" for w in why]
    out["verdict"] = "RED: " + "; ".join(bad) if bad else (
        f"GREEN: on {len(seeds)} seed(s) x {CL657_WORLDS} worlds x {CL657_PROCS} processes the "
        f"fixed door issued no duplicate; all three plants duplicated")
    if record:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(json.dumps(out, indent=1, sort_keys=True),
                                 REPO / "artifacts" / "mc_fault_intake_cl657.json")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--cl657", action="store_true",
                    help="the CL-657 leg only (one cluster-number space across worktrees)")
    ap.add_argument("--cl363", action="store_true",
                    help="the CL-363 legs only (one register read per door call)")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.cl657:
        seeds = [args.seed] if args.seed is not None else list(R24["seeds"]["fixed"])
        out = cl657_run(seeds, record=not args.no_write)
        for s, v in out["seeds"].items():
            print(f"  seed {s}: " + ", ".join(f"{k} dup {x['duplicate_worlds']}/{x['worlds']}"
                                              for k, x in v["result"].items()))
        print(out["verdict"])
        return 0 if out["verdict"].startswith("GREEN") else 1
    if args.cl363:
        out = cl363_run(record=not args.no_write)
        for k, v in out["invariants"].items():
            print(f"  {k}: {v}")
        print("  plants RED:", {k: v["red"] for k, v in out["plants"].items()})
        print(out["verdict"])
        return 0 if out["verdict"].startswith("GREEN") else 1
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
