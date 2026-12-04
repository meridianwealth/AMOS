r"""The batched close in SHADOW, for one promotion night (F257 / CL-946, PROVISIONAL R-CL946-5).

    py -3.14 tools/batch_close.py                      # the newest promotion night against the one before
    py -3.14 tools/batch_close.py --on 2026-12-05      # a named night
    py -3.14 tools/batch_close.py --dry-run            # print the record, write nothing
    py -3.14 tools/batch_close.py --no-runs            # read the record only: no solo run, no bisection

It reads the nightly promotion's own run (`promotion_acts.jsonl`, `gate_verdicts.jsonl` source `release_gate`), re-runs
each NEW failure alone at the night's commit (`gate_copy.run`, the close's own harness, in an estate copy), bisects a
RED that reproduces over the window at twice its cap, and writes ONE line to `data/governance/batch_close.jsonl`
through the estate's locked append: what the batch WOULD close (`adaptive_apex/governance/batch_close.py`).

It CLOSES NOTHING, edits no close record and writes no gate verdict. Wiring it into the nightly is a separate act.
The date and the run timer are read here, at the edge (S8). Exit 0 written (or printed), 1 no night to read, 2 misuse.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import subprocess
import sys
import time
from pathlib import Path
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


def main(argv=None) -> int:
    from adaptive_apex.governance import close_queue as CQ
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import locked_append as LA
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--on", help="the promotion night to read (default: the newest)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-runs", action="store_true")
    ap.add_argument("--no-cheap", action="store_true", help="do not run the cheap checks (they read as not run)")
    ap.add_argument("--nightly", action="store_true",
                    help="the nightly's launch: defer while a promotion attempt runs; never batch a night twice")
    a = ap.parse_args(argv)
    live = Path(LR.live_root(REPO))
    ns = nights(live)
    idx = max((i for i, n in enumerate(ns) if a.on is None or n["on"] == a.on), default=None)
    if idx is None or idx < 1:
        print(f"no promotion night with a night before it{' on ' + a.on if a.on else ''}")
        return 1
    prev, cur = ns[idx - 1], ns[idx]
    if a.nightly:
        from adaptive_apex.governance import promotion as P
        why = BC.nightly_owed(_jsonl(live / RECORD), night_on=cur["on"], night_commit=cur["commit"],
                              running_attempt=P.running_attempt(live))
        if why:
            print(f"BATCH NOT RUN: {why}")
            if why.startswith("deferred") and not a.dry_run:
                LA.append_line(live / RECORD, json.dumps({"event": "deferred", "shadow": True, "on": cur["on"],
                                                          "commit": cur["commit"], "why": why,
                                                          "read_on": _dt.date.today().isoformat()},
                                                         sort_keys=True))
            return 0
    rows = _jsonl(live / "data/governance/gate_verdicts.jsonl")
    pv, cv = verdicts_at(rows, prev["commit"]), verdicts_at(rows, cur["commit"])
    new, base = BC.new_failures(pv, cv), BC.baseline(pv, cv)
    w = window(live, prev["commit"], cur["commit"])
    claims = _jsonl(live / "data/governance/fold_claims/claims.jsonl")
    index = RG.gate_index(REPO)
    declared = RG.declared_state(REPO)
    on = _dt.date.today().isoformat()
    print(f"night {cur['on']} {cur['commit'][:10]} against {prev['on']} {prev['commit'][:10]}: {len(w)} commit(s), "
          f"{len(new)} new failure(s), {len(base)} baseline", flush=True)
    t0 = time.monotonic()
    findings = []
    for g in new:
        solo = None if a.no_runs else run_one(cur["commit"], g, on)

        def red_at(i: int, g=g) -> Optional[bool]:
            sha = prev["commit"] if i == 0 else w[i - 1].sha
            with cap_multiple(g, BC.BISECT_CAP_MULTIPLE):
                v = run_one(sha, g, on)
            return None if v is None else v != "GREEN"

        f = BC.attribute(g, solo, w, red_at=red_at, changed_of=lambda s: _git(live, "diff-tree", "--no-commit-id",
                                                                               "--name-only", "-r", s).split(),
                         closure=index.get(g), claims=claims, live_state=g in declared)
        print(f"  {g}: {f.outcome} {f.commit[:10] if f.commit else ''} {f.cluster or ''} {f.why}", flush=True)
        findings.append(f)
    cost = time.monotonic() - t0
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    queued = [{"id": j.id, "cluster": j.cluster} for j in jobs.values() if j.state == CQ.QUEUED and j.at_head and
              subprocess.run(["git", "-C", str(live), "merge-base", "--is-ancestor", j.at_head, cur["commit"]],
                             env=git_env.scrubbed()).returncode == 0]
    cheap = {} if a.no_cheap else {q["cluster"]: cheap_checks(q["cluster"]) for q in queued}
    closes = BC.verdicts(queued, findings, owned_baseline=owned_baseline(base, cur["event"]), cheap=cheap)
    rec = BC.night_record(on=cur["on"], prev_commit=prev["commit"], commit=cur["commit"], window=w, new=new,
                          base=base, findings=findings, closes=closes, cost_s=cost)
    rec["read_on"] = on
    print(f"enrolled {rec['enrolled']}, CLOSABLE {rec['closable']}, solo+bisect {rec['cost_s']} s", flush=True)
    if a.dry_run:
        print(json.dumps(rec)[:4000])
        return 0
    LA.append_line(live / RECORD, json.dumps(rec, sort_keys=True))
    print(f"written: {live / RECORD}")
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
