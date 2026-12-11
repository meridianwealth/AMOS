r"""The batched close in SHADOW, for one promotion night (F257 / CL-946, PROVISIONAL R-CL946-5).

    py -3.14 tools/batch_close.py                      # the newest promotion night against the one before
    py -3.14 tools/batch_close.py --on 2026-12-05      # a named night
    py -3.14 tools/batch_close.py --dry-run            # print the record, write nothing
    py -3.14 tools/batch_close.py --no-runs            # read the record only: no solo run, no bisection

It reads the nightly promotion's own run (`promotion_acts.jsonl`, `gate_verdicts.jsonl` source `release_gate`), re-runs
each NEW failure alone at the night's commit (`gate_copy.run`, the close's own harness, in an estate copy), bisects a
RED that reproduces over the window at twice its cap, and writes ONE line to `data/governance/batch_close.jsonl`
through the estate's locked append: what the batch WOULD close (`adaptive_apex/governance/batch_close.py`).

It CLOSES NOTHING, edits no close record and writes no gate verdict. The health watcher launches it with
`--window` in the promotion's free window (section 41, R-CL946-6); every run stops on a running attempt or the
02:30-06:00Z quiet hours, waits while more than 2 of 4 gate slots are held, and resumes a paused night.
The date and the run timer are read here, at the edge (S8). Exit 0 written (or printed), 1 no night to read, 2 misuse.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from dataclasses import asdict
from typing import Dict, List, Optional

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import batch_close as BC         # noqa: E402
from adaptive_apex.governance import git_env                   # noqa: E402

RECORD = Path("data/governance/batch_close.jsonl")


def _git(repo, *args) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", env=git_env.scrubbed())
    return r.stdout if r.returncode == 0 else ""


def _jsonl(p: Path) -> List[dict]:
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def nights(live: Path) -> List[dict]:
    """Promotion runs that recorded a commit and a gate record, oldest first: {"on", "commit", "event"}."""
    out = []
    for r in _jsonl(live / "data/governance/promotion_acts.jsonl"):
        e = r.get("event") or {}
        if str(r.get("kind", "")).startswith("promotion_") and e.get("commit") and "record" in e:
            out.append({"on": str(r.get("t", ""))[:10], "commit": e["commit"], "event": e})
    return out


def verdicts_at(rows: List[dict], commit: str) -> Dict[str, str]:
    v = {}
    for r in rows:
        if r.get("source") == "release_gate" and r.get("side", "head") == "head" and r.get("commit") == commit:
            v[r["gate"]] = r.get("verdict")
    return v


def window(repo, prev: str, cur: str) -> List[BC.Commit]:
    rows = _git(repo, "log", "--first-parent", "--reverse",
                "--format=%H%x1f%ct%x1f%(trailers:key=Commit-Session,valueonly,separator=%x2c)", f"{prev}..{cur}")
    out = []
    for ln in rows.splitlines():
        p = ln.split("\x1f")
        if len(p) < 3:
            continue
        t = int(p[1] or 0)
        out.append(BC.Commit(p[0], t, p[2].strip().split(",")[0].strip() or None,
                             _dt.datetime.fromtimestamp(t, _dt.timezone.utc).date().isoformat()))
    return out


@contextlib.contextmanager
def cap_multiple(gate: str, k: int):
    """The gate's budget times `k` in this process only (R-CL990-1's solo method); an unbudgeted gate is left as is."""
    from adaptive_apex.governance import release_gates as RG
    had = gate in RG.GATE_BUDGETS_S
    old = RG.GATE_BUDGETS_S.get(gate)
    if had:
        RG.GATE_BUDGETS_S[gate] = k * old
    try:
        yield
    finally:
        if had:
            RG.GATE_BUDGETS_S[gate] = old


def run_one(commit: str, gate: str, on: str) -> Optional[str]:
    from adaptive_apex.governance import gate_copy as GC
    try:
        res = GC.run(commit, [gate], on=on)
    except Exception as exc:                                   # noqa: BLE001 - a run that cannot start is NO_RUN
        print(f"  {gate} at {commit[:10]}: no run ({type(exc).__name__}: {exc})", flush=True)
        return None
    return (res.get("results") or {}).get(gate, {}).get("verdict")


def cheap_checks(cluster: str) -> Dict[str, bool]:
    r = subprocess.run([sys.executable, str(REPO / "tools/handoff_check.py"), cluster, "--no-tests", "--json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(REPO))
    try:
        v = json.loads(r.stdout)
    except ValueError:
        return {}
    return {k: bool(ok[0] if isinstance(ok, (list, tuple)) else ok) for k, ok in (v.get("checks") or {}).items()}


def owned_baseline(base: List[str], event: dict) -> Dict[str, List[str]]:
    """{cluster: baseline gates whose owning row (red_routing, CL-958) is one of the cluster's rows}."""
    from adaptive_apex.governance import red_routing as RR
    from adaptive_apex.governance.id_registry import build_index
    sys.path.insert(0, str(REPO / "tools"))
    import fold_clusters as FC                                 # noqa: E402
    row_cluster = {f"CL-{r}": c.key for c in FC.CLUSTERS for r in c.rows}
    routes = RR.route([f"{RR.GATE_PREFIX}{g}" for g in base], event.get("record") or {},
                      open_rows=RR.open_rows_from_index(build_index()))
    out: Dict[str, List[str]] = {}
    for rt in routes:
        for row in [x.strip() for x in rt.owner.split(",") if x.strip().startswith("CL-")]:
            if row in row_cluster:
                out.setdefault(row_cluster[row], []).append(RR.node_path(rt.node))
    return out


def slots_held(live) -> Optional[int]:
    try:
        from adaptive_apex.governance import gate_slots as GS
        from adaptive_apex.governance import release_gates as RG
        return sum(1 for h in GS.holders(GS.slot_dir(live), cap=RG.BUDGETED_CONCURRENCY) if h.get("state") == "HELD")
    except Exception:                                           # noqa: BLE001 - unreadable waits (may_take_slot)
        return None


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853, CL-1394: first, before any import can print
    utf8_stdio()
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import locked_append as LA
    from adaptive_apex.governance import promotion as P
    from adaptive_apex.governance import release_gates as RG
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--on", help="the promotion night to read (default: the newest)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-runs", action="store_true")
    ap.add_argument("--no-cheap", action="store_true", help="do not run the cheap checks (they read as not run)")
    ap.add_argument("--window", action="store_true",
                    help="the health watcher's launch (section 41); the window guard applies to every run either way")
    a = ap.parse_args(argv)
    live = Path(LR.live_root(REPO))
    ns = nights(live)
    idx = max((i for i, n in enumerate(ns) if a.on is None or n["on"] == a.on), default=None)
    if idx is None or idx < 1:
        print(f"no promotion night with a night before it{' on ' + a.on if a.on else ''}")
        return 1
    prev, cur = ns[idx - 1], ns[idx]
    records = _jsonl(live / RECORD)
    if BC.night_done(records, cur["on"], cur["commit"]):
        print(f"BATCH NOT RUN: night {cur['on']} ({cur['commit'][:12]}) is already batched")
        return 0
    writing = not (a.dry_run or a.no_runs)

    def note(row: dict) -> None:
        if writing:
            LA.append_line(live / RECORD, json.dumps(dict(row, shadow=True, on=cur["on"], commit=cur["commit"],
                                                          pid=os.getpid()), sort_keys=True))

    def now_hm() -> str:                                        # the clock, read here at the edge (S8)
        return _dt.datetime.now(_dt.timezone.utc).strftime("%H:%M")

    def gate_now() -> None:
        """Before a probe takes a slot: stop on an attempt or the quiet hours; wait while the slots are busy."""
        while True:
            why = BC.window_stop(now_hm(), P.running_attempt(live))
            if why:
                raise BC.Paused(why)
            if BC.may_take_slot(slots_held(live)):
                return
            time.sleep(60)

    if not a.no_runs:
        why = BC.window_stop(now_hm(), P.running_attempt(live))
        if why:
            print(f"BATCH NOT RUN: {why}")
            return 0
    rows = _jsonl(live / "data/governance/gate_verdicts.jsonl")
    pv, cv = verdicts_at(rows, prev["commit"]), verdicts_at(rows, cur["commit"])
    new, base = BC.new_failures(pv, cv), BC.baseline(pv, cv)
    w = window(live, prev["commit"], cur["commit"])
    claims = _jsonl(live / "data/governance/fold_claims/claims.jsonl")
    index = RG.gate_index(REPO)
    declared = RG.declared_state(REPO)
    on = _dt.date.today().isoformat()
    done = BC.found_so_far(records, cur["on"], cur["commit"])
    print(f"night {cur['on']} {cur['commit'][:10]} against {prev['on']} {prev['commit'][:10]}: {len(w)} commit(s), "
          f"{len(new)} new failure(s), {len(base)} baseline, {len(done)} already found", flush=True)
    note({"event": "started", "read_on": on})
    t0 = time.monotonic()
    findings: list = []

    def attribute_one(g: str):
        solo = None if a.no_runs else run_one(cur["commit"], g, on)

        def red_at(i: int) -> Optional[bool]:
            gate_now()
            sha = prev["commit"] if i == 0 else w[i - 1].sha
            with cap_multiple(g, BC.BISECT_CAP_MULTIPLE):
                v = run_one(sha, g, on)
            return None if v is None else v != "GREEN"

        f = BC.attribute(g, solo, w, red_at=red_at,
                         changed_of=lambda s: _git(live, "diff-tree", "--no-commit-id", "--name-only", "-r", s).split(),
                         closure=index.get(g), claims=claims, live_state=g in declared)
        print(f"  {g}: {f.outcome} {f.commit[:10] if f.commit else ''} {f.cluster or ''} {f.why}", flush=True)
        return f

    def on_finding(f) -> None:
        findings.append(f)
        note({"event": "finding", "finding": asdict(f)})

    try:
        findings = BC.walk(new, done, gate_now=(lambda: None) if a.no_runs else gate_now,
                           attribute_one=attribute_one, on_finding=on_finding)
    except BC.Paused as why:
        cost = time.monotonic() - t0
        print(f"BATCH PAUSED: {why} ({len(done) + len(findings)} of {len(new)} found; resumes in the next free window)")
        note({"event": "paused", "why": str(why), "window_cost_s": round(cost, 1), "read_on": on})
        return 0
    cost = time.monotonic() - t0 + sum(float(r.get("window_cost_s") or 0) for r in records
                                       if r.get("event") == "paused" and r.get("on") == cur["on"]
                                       and r.get("commit") == cur["commit"])
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    queued = [{"id": j.id, "cluster": j.cluster} for j in jobs.values() if j.state == CQ.QUEUED and j.at_head and
              subprocess.run(["git", "-C", str(live), "merge-base", "--is-ancestor", j.at_head, cur["commit"]],
                             env=git_env.scrubbed()).returncode == 0]
    cheap = {} if a.no_cheap else {q["cluster"]: cheap_checks(q["cluster"]) for q in queued}
    closes = BC.verdicts(queued, findings, owned_baseline=owned_baseline(base, cur["event"]), cheap=cheap)
    rec = BC.night_record(on=cur["on"], prev_commit=prev["commit"], commit=cur["commit"], window=w, new=new,
                          base=base, findings=findings, closes=closes, cost_s=cost)
    rec["read_on"] = on
    rec["pid"] = os.getpid()
    print(f"enrolled {rec['enrolled']}, CLOSABLE {rec['closable']}, solo+bisect {rec['cost_s']} s", flush=True)
    if not writing:
        print(json.dumps(rec)[:4000])
        return 0
    LA.append_line(live / RECORD, json.dumps(rec, sort_keys=True))
    print(f"written: {live / RECORD}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
