"""The live stores' DECLARED recovery objectives, and what the backup record says the estate
ACHIEVES against them (F104 / CL-1198, R-CL1198-1, PROVISIONAL).

Research note `research/R-CL1198-rpo-rto-four-steps.md` (four steps; gate
`scripts/mc_cl1198_recovery_objectives.py`).

THE GAP, NAMED (R3). No recovery point objective (RPO) or recovery time objective (RTO) was declared
for any store, so the loss a failure would cost was neither bounded nor measured. What existed in
its absence: `backup_verdict.STALE_HOURS` (26 h), a WATCHER threshold chosen a priori (prod-18 §1.6),
and drill seconds (`drill_s`, `store_drill_s`, `remote_drill[].s`) recorded and read by nothing.

WHAT THIS DECLARES. One dated table:
  * per GROUP of the ruled CL-167 store classes (`live_stores`), an RPO in hours. PROVISIONAL: 26 h
    for every group, which is the existing `STALE_HOURS` re-used, not a new number. The value is the
    owner's to rule (NIST SP 800-34r1 §3.2: downtime is set "with the process owners, leadership";
    the row: "the owner's calls");
  * the RTO as UNMEASURED: a declared, dated state. The newest scratch-restore seconds are shown
    beside it as a LOWER BOUND and are never reported as the RTO. A scratch restore is one term of
    the recovery time (NIST: RTO is a resource's unavailability against the mission, with the time
    to reprocess added; SRE ch. 26: "Does the recovery process complete in reasonable wall time?");
  * the loss the copies cover (the C: disk, corruption, deletion, a bad write) and, IN THE SAME
    TABLE, the loss they do not: a host loss, whose recovery point is UNBOUNDED because every copy
    shares the host. That is Hussain's limit in ledger addendum 863 ("the stores never go off-site
    — LIMIT — by design of option A"), displayed here and not changed.

WHAT `assess` READS. The backup record's rows and a NOW passed in (S8: no clock). A recovery point
is a run with `copy_ok` true and `drill_ok` not false, the same "good" that `backup_verdict.reading`
uses. Per group: the hours from the newest recovery point to NOW, and the largest gap between
consecutive recovery points on record, each MET or EXCEEDED against the declared RPO. A failed
night is not a recovery point, so the gap is read across it.

WHAT IT DOES THAT THE ROW'S CHECK DOES NOT REQUIRE (R3). The check is "an objective is declared".
This also (1) reads ACHIEVED against DECLARED from the record, so a declared figure the estate
stops meeting shows; (2) never reports a drill's seconds as the RTO; (3) puts the host loss beside
the on-machine figures (the counter-reading of the 3-2-1 sources: an RPO shown without its
off-site gap misleads); (4) given a census, counts `U-UNCLASSIFIED` stores as having NO objective
and never defaults them into a group (`live_stores`: "never defaulted into a class").

LIMITS, stated. Today one nightly copy covers every group, so every group reads the same; the
per-group lines exist because a tighter copy of one class, or a re-opening of 863, would change
one group and not the others. The RTO stays UNMEASURED until a return-to-service drill exists;
such a drill would start loops (a kept kind) and is offered, not built. Pure: no clock, no git, no
write; `load_rows` is the one read.
"""
from __future__ import annotations

import json
from typing import Dict, Iterable, List, Optional, Sequence

from adaptive_apex.governance.backup_verdict import RECORD_REL, STALE_HOURS
from adaptive_apex.governance.live_stores import D, E, F, K, L, M, R, S, U, W, classify

#: When this table was declared, and on what authority. PROVISIONAL until Hussain rules the values.
DECLARED_ON = "2026-12-11"
STATUS = "PROVISIONAL (R-CL1198-1, self-resolved; the values are Hussain's to rule)"

#: The groups, over the RULED CL-167 classes, ordered by what a loss costs.
GROUPS: tuple = (
    ("evidence", (E, D), "append-only evidence ledgers; never re-derivable"),
    ("control", (K, R), "kill switch and runtime state"),
    ("memory_logs", (M, L), "loop memory and logs"),
    ("derived", (S,), "re-derived each run from other stores"),
    ("tracked", (F, W), "fixtures and write-once files, tracked in git"),
)

#: RPO hours per group. PROVISIONAL: `STALE_HOURS` (26 h, a priori, prod-18 §1.6), re-used so that
#: declaring an objective moves no number. A ruled value replaces the entry for its group.
RPO_HOURS: Dict[str, float] = {g: float(STALE_HOURS) for g, _, _ in GROUPS}
RPO_BASIS = ("chosen a priori: backup_verdict.STALE_HOURS (prod-18 §1.6, one nightly cycle plus a "
             "two-hour slip), re-used provisionally as the declared RPO for every group")

COVERED = "the C: disk failing, a store corrupted or deleted, a bad write (the D: copy, same host)"
HOST_LOSS = {
    "state": "UNBOUNDED",
    "loss": "theft, fire, power surge or controller failure of the one host",
    "cite": ("ledger addendum 863 (2026-10-23, option A ruled: 'the stores never go off-site — "
             "LIMIT — by design of option A'), restated in addendum 1274"),
}
RTO_STATE = "UNMEASURED"
RTO_WHY = ("no drill returns the estate to service: drill_s, store_drill_s and remote_drill restore "
           "into a scratch directory, so their seconds are a lower bound on the recovery time")

_DRILL_KEYS = ("drill_s", "store_drill_s")


def load_rows(path: str) -> List[dict]:
    """The backup record's rows (the one read this module makes)."""
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _points(rows: Sequence[dict]) -> List[dict]:
    good = [r for r in rows if r.get("kind", "run") == "run" and r.get("copy_ok")
            and r.get("drill_ok") is not False and r.get("epoch") is not None]
    return sorted(good, key=lambda r: float(r["epoch"]))


def _lower_bound(rows: Sequence[dict]) -> tuple:
    """The newest scratch-restore seconds on record and where they came from."""
    best = None
    for r in rows:
        for k in _DRILL_KEYS:
            v = r.get(k)
            if isinstance(v, (int, float)) and (best is None or float(r.get("epoch") or 0) >= best[0]):
                best = (float(r.get("epoch") or 0), float(v), f"{r.get('stamp')} {k}")
    return (best[1], best[2]) if best else (None, None)


def assess(rows: Sequence[dict], now: float, *, census: Optional[Iterable[str]] = None) -> dict:
    """The declared objectives against what the record achieves at `now` (epoch seconds).

    `census`, when given, is the repo-relative paths of the stores (forward slashes); each is
    counted under its group, and an unclassified one under NO group."""
    pts = _points(rows)
    newest = float(pts[-1]["epoch"]) if pts else None
    now_h = None if newest is None else (float(now) - newest) / 3600.0
    worst_h, worst_end = None, None
    for a, b in zip(pts, pts[1:]):
        g = (float(b["epoch"]) - float(a["epoch"])) / 3600.0
        if worst_h is None or g > worst_h:
            worst_h, worst_end = g, b.get("stamp")
    lb_s, lb_from = _lower_bound(rows)

    paths_by: Dict[str, List[str]] = {g: [] for g, _, _ in GROUPS}
    unclassified: List[str] = []
    if census is not None:
        where = {c: g for g, cs, _ in GROUPS for c in cs}
        for p in census:
            c = classify(p)
            if c == U or c not in where:
                unclassified.append(p)
            else:
                paths_by[where[c]].append(p)

    groups = []
    for name, classes, what in GROUPS:
        rpo = RPO_HOURS[name]
        groups.append({
            "group": name, "classes": list(classes), "what": what,
            "rpo_hours": rpo,
            "now_hours": now_h,
            "now_state": "NO_RECOVERY_POINT" if now_h is None else ("MET" if now_h <= rpo else "EXCEEDED"),
            "worst_hours": worst_h,
            "worst_gap_ends": worst_end,
            "worst_state": "NO_GAP_ON_RECORD" if worst_h is None else ("MET" if worst_h <= rpo else "EXCEEDED"),
            "rto_state": RTO_STATE,
            "rto_lower_bound_s": lb_s,
            "rto_lower_bound_from": lb_from,
            "paths": paths_by[name] if census is not None else [],
        })
    out = {
        "declared_on": DECLARED_ON, "status": STATUS, "rpo_basis": RPO_BASIS,
        "covered": COVERED, "host_loss": dict(HOST_LOSS), "rto_why": RTO_WHY,
        "recovery_points": len(pts), "groups": groups,
        "unclassified": None if census is None else {"files": len(unclassified), "paths": unclassified[:10]},
    }
    return out


def render(out: dict) -> str:
    """The table as text: every on-machine line, and the host loss beside them."""
    def h(v):
        return "-" if v is None else f"{v:.1f} h"
    lines = [f"RECOVERY OBJECTIVES, declared {out['declared_on']} — {out['status']}",
             f"  RPO basis: {out['rpo_basis']}",
             f"  covered: {out['covered']} ({out['recovery_points']} recovery points on record)"]
    for g in out["groups"]:
        lb = "-" if g["rto_lower_bound_s"] is None else f"{g['rto_lower_bound_s']:.2f} s ({g['rto_lower_bound_from']})"
        lines.append(f"  {g['group']:12s} {'+'.join(c.split('-')[0] for c in g['classes']):4s} RPO {g['rpo_hours']:.0f} h | "
                     f"now {h(g['now_hours'])} {g['now_state']} | worst {h(g['worst_hours'])} {g['worst_state']} | "
                     f"RTO {g['rto_state']}, lower bound {lb}")
    hl = out["host_loss"]
    lines.append(f"  HOST LOSS    RPO {hl['state']} ({hl['loss']}): {hl['cite']}")
    lines.append(f"  RTO: {out['rto_why']}")
    if out.get("unclassified") is not None:
        lines.append(f"  no objective: unclassified ({out['unclassified']['files']} files)")
    return "\n".join(lines)
