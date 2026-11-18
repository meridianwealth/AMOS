r"""Which tree may send an order on this machine — F105 (CL-369, CL-374).

    py -3.14 tools/money_path.py status
    py -3.14 tools/money_path.py register --by Hussain --on 2026-10-23 [--root PATH]
    py -3.14 tools/money_path.py register --by ... --on ... --replace --why "moved the tree"

`status` prints this code's anchored root, every money-path singleton for live
and paper as an absolute path, and whether an order runner here would start.
`register` names a git working tree as THE live root in the machine registry
(`adaptive_apex/runtime/money_path.py` `REGISTRY`, outside every tree). It
refuses a release, a folder without its own `.git`, and replacing a
different registered root without `--replace` and `--why`. Registering
authorises nothing by itself: every order still needs its own arm or config.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.runtime import money_path as MP  # noqa: E402


def _status() -> int:
    v = MP.live_root_verdict()
    out = {"registry": str(MP.REGISTRY), "order_runners_may_start": v["ok"], "reason": v["reason"]}
    for mode in MP.MODES:
        p = MP.paths(mode)
        out[mode] = {k: (str(getattr(p, k)) if getattr(p, k) is not None else None)
                     for k in ("root", "kill_switch", "lock_dir", "state", "journal", "arm")}
    print(json.dumps(out, indent=1))
    return 0


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    r = sub.add_parser("register")
    r.add_argument("--by", required=True)
    r.add_argument("--on", required=True)
    r.add_argument("--root", default=None, help="default: this code's anchored live root")
    r.add_argument("--replace", action="store_true")
    r.add_argument("--why", default="")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        return _status()
    root = Path(os.path.abspath(a.root)) if a.root else MP.anchor_root()
    rec = MP.register_live_root(root, by=a.by, on=a.on, replace=a.replace, why=a.why)
    print(json.dumps({"registered": rec, "registry": str(MP.REGISTRY)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
