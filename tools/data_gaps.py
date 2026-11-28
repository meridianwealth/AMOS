"""What do parked creation cells WAIT ON, what does each gap cost, and which
open item owns it?  F03 (CL-39 sub-ruling 7; CL-41 (i); addendum 665).

    py -3.14 tools/data_gaps.py            # print the gap fold, refreshed now
    py -3.14 tools/data_gaps.py --draft    # a door draft per kind OPEN ITEM OWED

Reads `data/loop_state/bg_parked.jsonl` and `data/loop_state/bg_failures.jsonl`
and `config/data_gap_items.yaml`; writes nothing but the drafts it is asked
for (in the scratch folder given, never the vault). Logging an item stays the
door's act: `tools/log_fault.py --draft <file> --write`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.research import data_gaps as gaps          # noqa: E402
from adaptive_apex.research import required_depth as rdp      # noqa: E402


def build(as_of: str) -> dict:
    parks = gaps.current(os.path.join(REPO, gaps.PARK_STORE))
    fails = list(rdp.read_jsonl(os.path.join(REPO, "data", "loop_state",
                                             "bg_failures.jsonl")))
    st = gaps.fold(parks=parks, failure_rows=fails,
                   items=gaps.load_items(REPO), as_of=as_of)
    return with_data_acts(st)


def with_data_acts(st: dict) -> dict:
    """F70 (CL-212): beside each ranked SHORT cell, the DATA ACT that can
    serve it — its pre-sample block's state (`series/presample.py`) — and
    the verdict of its counted pre-sample re-judgement, if one ran (a row in
    either store whose discipline is PRESAMPLE_RETRY). Without this a cell
    the re-judgement already FAILED still read as an untried tier-1 unblock.
    Read-only; the fold itself (`research/data_gaps.py`) is unchanged."""
    from adaptive_apex.research import presample_rejudge as pr
    from adaptive_apex.series import presample as ps
    rows = (list(rdp.read_jsonl(os.path.join(REPO, pr.PASSES)))
            + list(rdp.read_jsonl(os.path.join(REPO, pr.FAILURES))))
    pre = {}
    for r in rows:
        d = r.get("holdout_discipline")
        if isinstance(d, dict) and d.get("decision") == "PRESAMPLE_RETRY":
            pre[(r.get("instrument"), r.get("family"))] = (
                "PASS" if r.get("final_pass") else "FAIL", r.get("strategy_id"))
    for kind, e in st.get("kinds", {}).items():
        for f in e.get("unblocks_ranked", []):
            blk = ps.read_block(f["instrument"]) if f.get("interval") == "1d" else None
            # CL-285: the block's state is qualified by its SEAM against the
            # loop series now — an ELIGIBLE block whose series respanned
            # under it, or on another field, is not one a look may run on.
            seam = ps.seam_for(blk) if blk is not None else None
            f["presample_block"] = (
                (f"{blk.state}/{seam.verdict}"
                 + ("" if seam.may_judge else " (refused)")) if blk is not None else
                ("NOT_FETCHED" if f.get("interval") == "1d"
                 else "INTRADAY_NOT_BUILT"))
            f["presample_seam"] = seam.as_dict() if seam is not None else None
            res = pre.get((f["instrument"], f["family"]))
            f["presample_rejudge"] = res[0] if res else None
            f["presample_rejudge_id"] = res[1] if res else None
    return st


def draft_for(kind: str, entry: dict) -> dict:
    return {
        "fault": f"**[DATA GAP]** Creation cells WAIT ON {kind}: {entry['missing']}",
        "where": "`adaptive_apex/research/data_gaps.py` (kind " + kind + "), "
                 "`data/loop_state/bg_data_gap_state.json`",
        "today": f"{entry['cells_parked']} cell(s) parked on "
                 f"{entry['instruments_parked']} instrument(s); "
                 f"{entry['judged_short']} judged SHORT, {entry['tier_1']} tier 1",
        "evidence": "the gap fold as of the run (tools/data_gaps.py)",
        "why": "CL-39 sub-ruling 7 and CL-41 (i) (addendum 665): one open item "
               "per distinct missing input, with its opportunity cost",
        "owner": "eng", "needs_ruling": "no", "fault_class": "K00:measured",
        "class_comment": "a missing data input, its cost measured by the gap fold",
        "owner_module": "adaptive_apex/research/data_gaps.py",
        "cluster": "F70-DATA-GAP-OPEN-ITEMS",
    }


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--draft", metavar="DIR", default=None)
    a = ap.parse_args(argv)
    st = build(a.as_of)
    for kind, e in st["kinds"].items():
        print(f"{kind:14} item {e['open_item']:16} parked {e['cells_parked']:5} "
              f"on {e['instruments_parked']:4} instrument(s); judged SHORT "
              f"{e['judged_short']} (tier 1: {e['tier_1']})")
        for f in e["unblocks_ranked"][:10]:
            print(f"    unblocks {f['strategy_id']} {f['family']} on {f['instrument']} "
                  f"- {f['tier']}, calendar x{f['calendar_multiple']:.2f}; "
                  f"pre-sample block {f.get('presample_block')}"
                  + (f", re-judged {f['presample_rejudge']} as {f['presample_rejudge_id']}"
                     if f.get('presample_rejudge') else ""))
    print(f"OWED (parked cells, no open item): {st['owed'] or 'none'}")
    if a.draft:
        os.makedirs(a.draft, exist_ok=True)
        for kind in st["owed"]:
            p = os.path.join(a.draft, f"data_gap_{kind}.json")
            with open(p, "w", encoding="utf-8") as fh:
                json.dump(draft_for(kind, st["kinds"][kind]), fh, indent=1)
            print(f"draft written: {p}  (log it: tools/log_fault.py --draft {p} --write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
