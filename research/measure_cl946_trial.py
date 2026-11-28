"""Read trial E's record and apply the pre-registered rules (F257 / CL-946, PROVISIONAL R-CL946-2). Read-only.

The RULES are not here: they are `decide`, `stop_at` and their helpers in `scripts/mc_cl946_slot_trial.py`, committed
alone (5260bf91) after the pre-registration (research/R-CL946-close-queue-backlog.md section 12, 6f9926cb) and
unchanged since. This file only gathers the runs those rules read:

  * TRIAL runs: `started` rows carrying `concurrent` == 3 (the tag the build adds), in order; the trial starts at the
    first of them.
  * COMPARISON runs: runs started in the 4 days before the trial's start (all at two slots).
  * each run's verify-phase hours from its output's phase stamps (CL-878, CL-891); a run with no verify stamp is
    counted as unread and named, never as zero;
  * deaths: DIED runs, excluding `env: MACHINE_STOP` and the CL-899 command-line death (`WinError 206` in the output).

It prints how many runs each side has, R with its interval, the stopping rule at each 10-run checkpoint reached, and,
when the trial has ended (40 three-wide starts, TRIAL_ENDS, or a `trial_stopped` row), the adoption verdict.

Run: py -3.14 research/measure_cl946_trial.py [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from adaptive_apex.governance import close_phases as CP  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402
import mc_cl946_slot_trial as G  # noqa: E402  the committed rules


def _t(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def _verify_hours(run):
    p = Path(run["output"]) if run.get("output") else None
    if not run.get("ended") or not p or not p.exists():
        return None, ""
    text = p.read_text(encoding="utf-8", errors="replace")
    v = CP.split(text, ended=run["ended"])["seconds"].get("verify")
    return (v / 3600.0 if v else None), text


def gather(root=None):
    rows = CQ.read(CQ.record_path(root))
    tags = {}
    for r in rows:
        if r.get("event") == "started" and r.get("concurrent") is not None:
            tags.setdefault(r["id"], []).append((r.get("t"), r["concurrent"]))
    first = min((t for v in tags.values() for t, c in v if c == CQ.TRIAL_SLOTS), default=None)
    if first is None:
        return {"started": None}
    since = (_t(first) - dt.timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%SZ")
    env = {r["id"] for r in rows if r.get("event") == "finished" and r.get("env") == CQ.MACHINE_STOP}
    trial, cmp_ = [], []
    for run in CP.runs(rows):
        st = run.get("started") or ""
        conc = next((c for t, c in tags.get(run["id"], []) if t == st), None)
        if st >= first and conc == CQ.TRIAL_SLOTS:
            side = trial
        elif since <= st < first:
            side = cmp_
        else:
            continue
        hours, text = _verify_hours(run)
        died = run.get("outcome") == "DIED" and run["id"] not in env and "WinError 206" not in text
        side.append({"id": run["id"], "started": st, "ended": run.get("ended"), "verify_h": hours, "died": died})
    stopped = [r for r in rows if r.get("event") == CQ.TRIAL_STOPPED]
    return {"started": first, "comparison_from": since, "trial": trial, "comparison": cmp_, "stopped": stopped,
            "wide_starts": sum(1 for v in tags.values() for _t_, c in v if c == CQ.TRIAL_SLOTS)}


def read(root=None, now_t: str = ""):
    """`now_t` is the record's time form, read at the command-line edge and passed in (S8)."""
    g = gather(root)
    if g["started"] is None:
        return {"state": "NOT STARTED: no started row carries concurrent == 3"}
    rng = np.random.default_rng(G.BOOT_SEED)
    t3 = [r["verify_h"] for r in g["trial"] if r["verify_h"] is not None]
    t2 = [r["verify_h"] for r in g["comparison"] if r["verify_h"] is not None]
    out = {"trial_started": g["started"], "comparison_from": g["comparison_from"], "wide_starts": g["wide_starts"],
           "trial_runs": len(g["trial"]), "trial_read": len(t3), "comparison_runs": len(g["comparison"]),
           "comparison_read": len(t2),
           "unread": [r["id"] for r in g["trial"] + g["comparison"] if r["verify_h"] is None and not r["died"]],
           "trial_deaths": sum(r["died"] for r in g["trial"]),
           "comparison_deaths": sum(r["died"] for r in g["comparison"]), "stopped_rows": g["stopped"]}
    if len(t3) >= 2 and len(t2) >= 2:
        lo, hi, r = G.ratio_interval(t3, t2, rng)
        out["R"], out["R_lo"], out["R_hi"] = round(r, 3), round(lo, 3), round(hi, 3)
        deaths = [int(r["died"]) for r in g["trial"]]
        k = G.stop_at(t3, t2, deaths, rng) if len(t3) >= 10 else None
        out["stop_rule_fires_at"] = k
    ended = bool(g["stopped"]) or g["wide_starts"] >= CQ.TRIAL_RUNS or (bool(now_t) and now_t >= CQ.TRIAL_ENDS)
    out["trial_ended"] = ended
    if ended and len(t3) >= 2 and len(t2) >= 2:
        out["verdict"] = G.decide(t3, t2, out["trial_deaths"], len(g["trial"]), out["comparison_deaths"],
                                  len(g["comparison"]), np.random.default_rng(G.BOOT_SEED))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    now_t = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")   # the edge (S8)
    print(json.dumps(read(a.root, now_t), indent=1 if a.json else None, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
