"""The HUMAN act on a shadow proposal — build order line 9 (item 3).

D7 §3: the system "shall not apply [a proposal] to any decision". So the
machine never writes a `decided` row; this script does, on the
operator's word, and only for a proposal that is raised and still open.
Applying the proposal itself is a separate act in the research lane — a
hunt_config.yaml edit committed to git — and `--note` names it so the
record can be joined to the commit.

Usage:
    python scripts/proposal_decide.py --list
    python scripts/proposal_decide.py --id AP-2026-09-20-hunt-config-intervals-crypto-count \
        --disposition applied --by Hussain --on 2026-09-21 \
        --note "hunt_config.yaml crypto intervals -> [1d, 8h, 4h], commit <sha>"

The `if_applied` head of the proposal is scored at its horizon ONLY when
a decision dated on or before the horizon says applied; a decision after
the horizon leaves it UNRESOLVABLE with that reason on the row.

D7 §3.2 (RATIFIED, ledger addendum 796; F87, 2026-11-13): this script is
the route to PROMOTION ONLY. A proposal's arm is never decided here.
  * `--class regime` (D7 §4's first class, `research/regime_proposals.py`):
    the arm is COMPUTED and decided by the registered criterion with no human
    act; what this records is whether a KEPT arm is promoted to the released
    copy (`promoted|declined`), which is application, A4 behind G6 or a
    separate dated act. It refuses an open, reverted or never-opened arm.
  * `--class universe` (the default, `research/shadow_proposals.py`): its
    effect is NOT computable (which arms to hunt changes what is found), and
    no adoption environment exists, so CL-48 link 3 reads PENDING AN
    ADOPTION ENVIRONMENT for it. `applied` here records the separate dated
    act of application, exactly as before.

    python scripts/proposal_decide.py --class regime --list
    python scripts/proposal_decide.py --class regime --id RP-...         --disposition promoted --by Hussain --on 2036-01-02 --note "<ruling, commit>"
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import regime_proposals as rp   # noqa: E402
from adaptive_apex.research import shadow_proposals as sp   # noqa: E402

RECORD = REPO / sp.RECORD_REL
REGIME_RECORD = REPO / rp.RECORD_REL
REGIME_DISPOSITIONS = {"promoted": rp.PROMOTED, "declined": rp.DECLINED}
DISPOSITIONS = {"applied": sp.APPLIED_BY_HAND, "refused": sp.REFUSED_BY_HAND}


def decide(record_path, *, proposal_id: str, disposition: str, by: str,
           on: str, note: str) -> dict:
    """Append the decision. Refuses an unknown, resolved, or already
    decided id, a blank name, a blank note, or a bad date — a decision
    the record cannot join to a proposal is not a decision."""
    if disposition not in DISPOSITIONS:
        raise sp.ShadowProposalMisuse(
            f"disposition must be one of {sorted(DISPOSITIONS)}, got {disposition!r}")
    if not (by or "").strip():
        raise sp.ShadowProposalMisuse("--by is required: an unsigned decision is not one")
    if not (note or "").strip():
        raise sp.ShadowProposalMisuse(
            "--note is required: name the act (the hunt_config commit) or the "
            "reason for refusing")
    day = sp._day(on).isoformat()
    rows = sp._jsonl(record_path)
    raised = {r["proposal_id"]: r for r in rows if r.get("kind") == "raised"}
    if proposal_id not in raised:
        raise sp.ShadowProposalMisuse(f"{proposal_id}: never raised on {record_path}")
    if proposal_id in {r.get("proposal_id") for r in rows if r.get("kind") == "resolved"}:
        raise sp.ShadowProposalMisuse(
            f"{proposal_id}: already resolved; a decision after resolution "
            "cannot be scored and is refused rather than recorded as if it could")
    if proposal_id in {r.get("proposal_id") for r in rows if r.get("kind") == "decided"}:
        raise sp.ShadowProposalMisuse(
            f"{proposal_id}: already decided; a second decision would overwrite "
            "the one that is the evidence")
    seq = max((int(r.get("seq", 0)) for r in rows), default=0) + 1
    row = {"kind": "decided", "seq": seq, "proposal_id": proposal_id,
           "disposition": DISPOSITIONS[disposition], "by": by.strip(),
           "on": day, "note": note.strip(), "run_on": day,
           "horizon_on": raised[proposal_id].get("horizon_on"),
           "before_horizon": day <= str(raised[proposal_id].get("horizon_on") or "")}
    sp._append(record_path, row)
    return row


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--class", dest="klass", choices=("universe", "regime"),
                    default="universe",
                    help="which D7 class's record; regime decides PROMOTION of a KEPT arm")
    ap.add_argument("--record", default=None)
    ap.add_argument("--list", action="store_true", help="print open proposals")
    ap.add_argument("--id")
    ap.add_argument("--disposition", choices=sorted(set(DISPOSITIONS) | set(REGIME_DISPOSITIONS)))
    ap.add_argument("--by")
    ap.add_argument("--on", help="the decision date, YYYY-MM-DD (threaded, never the clock)")
    ap.add_argument("--note")
    args = ap.parse_args(argv)
    if args.klass == "regime":
        return _regime(ap, args)
    if args.record is None:
        args.record = str(RECORD)
    if args.disposition and args.disposition not in DISPOSITIONS:
        ap.error(f"--disposition for the universe class is one of {sorted(DISPOSITIONS)}")
    if args.list:
        rep = sp.record_report(args.record)
        if not rep["open"]:
            print("no open proposals")
        for o in rep["open"]:
            print(f"{o['proposal_id']}  {o['parameter']}  raised {o['raised_on']}  "
                  f"horizon {o['horizon_on']}")
        return 0
    if not all((args.id, args.disposition, args.by, args.on, args.note)):
        ap.error("--id, --disposition, --by, --on and --note are all required")
    try:
        row = decide(args.record, proposal_id=args.id, disposition=args.disposition,
                     by=args.by, on=args.on, note=args.note)
    except sp.ShadowProposalMisuse as exc:
        print(f"REFUSED: {exc}")
        return 2
    print(json.dumps(row, indent=1))
    return 0


def _regime(ap, args) -> int:
    record = args.record or str(REGIME_RECORD)
    if args.list:
        cands = rp.promotion_candidates(record)
        if not cands:
            print("no promotion candidates (no KEPT arm awaits a decision)")
        for c in cands:
            print(f"{c['proposal_id']}  {c['parameter']}  KEPT at decision "
                  f"{c['k']}  window ended {c['window_end']}")
        return 0
    if not all((args.id, args.disposition, args.by, args.on, args.note)):
        ap.error("--id, --disposition, --by, --on and --note are all required")
    if args.disposition not in REGIME_DISPOSITIONS:
        ap.error(f"--disposition for the regime class is one of {sorted(REGIME_DISPOSITIONS)}")
    try:
        row = rp.decide_promotion(record, proposal_id=args.id,
                                  disposition=REGIME_DISPOSITIONS[args.disposition],
                                  by=args.by, on=args.on, note=args.note)
    except rp.RegimeProposalMisuse as exc:
        print(f"REFUSED: {exc}")
        return 2
    print(json.dumps(row, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
