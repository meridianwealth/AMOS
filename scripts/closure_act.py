"""The human / session act on a work order's closure chain — build order
line 15 (item 4). Appends ONE validated act to data/health/closure_acts.
jsonl; the nightly's chain section applies it in order (an act ahead of
the chain waits, a malformed one is refused on the record). This script
applies nothing to the estate — it records that something was done, by
which route, with which evidence (H38a: the controller sequences and
verifies).

Usage (each is one act):
  python scripts/closure_act.py --order WO-... --on 2026-09-19 --by "..."
      advance --to ROOT_CAUSE_ESTABLISHED --evidence "..."
      advance --to REMEDIATION_APPLIED --evidence "..." --applied-via claude_code_C --git <sha>
      advance --to REGRESSION_PASSED --evidence "..." --verify "full suite=4,601 passed ..." (x5)
      advance --to LEARNING_STORED --evidence "..." --lesson "..."
      advance --to PREVENTION_ESTABLISHED --evidence "..." --pinning-test tests/x.py::test_y
      reclassify --fix-class I --evidence "..."
      do-nothing --reason "risk over benefit" --detail "..."
      close --certificate cert.json [--counterfactual cf.json] [--materiality M1] [--deterministic]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.health import HEALTH_DATA_DIR                      # noqa: E402
from adaptive_apex.health.closure_chain import (                      # noqa: E402
    ACTS_BASENAME, act_id, git_commit_exists, test_node_exists, validate_act)


def build(args: argparse.Namespace) -> dict:
    act = {"order_id": args.order, "run_on": args.on, "by": args.by}
    if args.cmd == "advance":
        act.update({"kind": "ADVANCE", "to_state": args.to, "evidence": args.evidence})
        if args.applied_via:
            act["applied_via"] = args.applied_via
        if args.git:
            act["git_evidence"] = args.git
        if args.page_act:
            act["page_act"] = args.page_act
        if args.verify:
            ver = {}
            for kv in args.verify:
                k, _, v = kv.partition("=")
                ver[k.strip()] = v.strip()
            act["verification"] = ver
        if args.lesson:
            act["lesson"] = args.lesson
        if args.pinning_test:
            act["pinning_test"] = args.pinning_test
    elif args.cmd == "reclassify":
        act.update({"kind": "RECLASSIFY", "fix_class": args.fix_class,
                    "evidence": args.evidence})
    elif args.cmd == "do-nothing":
        act.update({"kind": "DO_NOTHING", "reason": args.reason, "detail": args.detail})
    elif args.cmd == "close":
        with open(args.certificate, encoding="utf-8") as fh:
            act["certificate"] = json.load(fh)
        if args.counterfactual:
            with open(args.counterfactual, encoding="utf-8") as fh:
                act["counterfactual"] = json.load(fh)
        act.update({"kind": "CLOSE", "materiality": args.materiality,
                    "deterministic": bool(args.deterministic)})
        if args.git:
            act["git_evidence"] = args.git
    return act


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--order", required=True)
    ap.add_argument("--on", required=True, help="the act's date (threaded, never the clock)")
    ap.add_argument("--by", required=True, help="who acted: Hussain, or the session's commit/tag")
    ap.add_argument("--health-root", default=HEALTH_DATA_DIR)
    ap.add_argument("--repo-root", default=REPO)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("advance")
    a.add_argument("--to", required=True)
    a.add_argument("--evidence", required=True)
    a.add_argument("--applied-via", dest="applied_via")
    a.add_argument("--git")
    a.add_argument("--page-act", dest="page_act")
    a.add_argument("--verify", action="append", help="name=evidence, one per REQUIRED_VERIFICATION line")
    a.add_argument("--lesson")
    a.add_argument("--pinning-test", dest="pinning_test")
    r = sub.add_parser("reclassify")
    r.add_argument("--fix-class", dest="fix_class", required=True)
    r.add_argument("--evidence", required=True)
    d = sub.add_parser("do-nothing")
    d.add_argument("--reason", required=True)
    d.add_argument("--detail", required=True)
    c = sub.add_parser("close")
    c.add_argument("--certificate", required=True)
    c.add_argument("--counterfactual")
    c.add_argument("--materiality", default="M1")
    c.add_argument("--deterministic", action="store_true")
    c.add_argument("--git")
    args = ap.parse_args(argv)
    act = build(args)
    why = validate_act(act, git_exists=git_commit_exists(args.repo_root),
                       test_exists=test_node_exists(args.repo_root))
    if why:
        print(f"REFUSED (not recorded): {why}")
        return 2
    path = os.path.join(args.health_root, ACTS_BASENAME)
    os.makedirs(args.health_root, exist_ok=True)
    from adaptive_apex.governance.locked_append import open_append
    with open_append(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(act, sort_keys=True, ensure_ascii=False) + "\n")
    print(f"recorded act {act_id(act)} on {args.order}: {act['kind']} "
          f"{act.get('to_state', act.get('fix_class', act.get('reason', '')))} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
