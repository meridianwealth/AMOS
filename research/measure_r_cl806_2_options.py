"""R-CL806-2 step 1 measurement (F207 / CL-806, session A12, 2026-12-10). READ-ONLY.

Prints what step 1 of research/R-CL806-2-ibkr-conid-edge-four-steps.md reads:

  M1  every production call of `.submit_order(` (adaptive_apex/, scripts/, not
      scripts/mc_*.py) and whether its argument is a dict literal carrying "conid"
  M2  production sites that build a live adapter with an empty config
      (`build_live_adapter(venue, {})`, CL-1117)
  M3  the configured IBKR map (config/system.yaml ibkr.symbol_to_conid)
  M4  the T2 queue (data/tester/t2_status.json under ROOT): strategies whose
      instrument is not crypto, and how many of those the map can resolve
  M5  tests that call `submit_order` with a "conid" key (they lean on the passthrough)
  M6  whether the live order journal exists (money_path.paths("live").journal)

Usage: py -3.14 research/measure_r_cl806_2_options.py [ROOT]
ROOT is the tree whose data/ is read (default: the live tree).
"""
from __future__ import annotations

import ast
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"


def _py_files(root, subdirs):
    for sd in subdirs:
        for dp, dn, fn in os.walk(os.path.join(root, sd)):
            dn[:] = [d for d in dn if d != "__pycache__"]
            for f in fn:
                if f.endswith(".py"):
                    yield os.path.join(dp, f)


def _dict_keys(node):
    if isinstance(node, ast.Dict):
        return {k.value for k in node.keys if isinstance(k, ast.Constant)}
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "dict":
        return {kw.arg for kw in node.keywords if kw.arg}
    return None


def m1_submit_calls():
    rows = []
    for p in _py_files(HERE, ("adaptive_apex", "scripts")):
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        if re.match(r"scripts/mc_", rel):
            continue
        try:
            tree = ast.parse(open(p, encoding="utf-8").read())
        except (SyntaxError, UnicodeDecodeError):
            continue
        for n in ast.walk(tree):
            if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                    and n.func.attr == "submit_order" and n.args):
                keys = _dict_keys(n.args[0])
                rows.append((rel, n.lineno,
                             "literal" if keys is not None else "name",
                             bool(keys and "conid" in keys)))
    return rows


def m2_empty_config_sites():
    out = []
    for p in _py_files(HERE, ("adaptive_apex", "scripts")):
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        if re.match(r"scripts/mc_", rel):
            continue
        for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if re.search(r"build_live_adapter\([^)]*,\s*\{\}\s*\)", line):
                out.append((rel, i))
    return out


def m3_map():
    sys.path.insert(0, HERE)
    from adaptive_apex.config import load_yaml
    cfg = load_yaml(os.path.join(HERE, "config", "system.yaml"))
    return dict((cfg.get("ibkr") or {}).get("symbol_to_conid") or {})


def m4_t2(root, mapping):
    p = os.path.join(root, "data", "tester", "t2_status.json")
    if not os.path.exists(p):
        return None
    status = json.load(open(p, encoding="utf-8")).get("status") or {}
    bares = set(mapping)
    non_crypto, resolvable = [], []
    for sid in status:
        m = re.match(r"HOLD-(.+)-1d$", sid) or re.match(r"BH-([A-Z]+)-\d+$", sid)
        if not m:
            continue
        inst = m.group(1)
        if inst.endswith(".CC"):
            continue
        non_crypto.append(inst)
        if inst.split(".")[0] in bares:
            resolvable.append(inst)
    return len(status), non_crypto, resolvable


def m5_tests():
    out = []
    for p in _py_files(HERE, ("tests",)):
        rel = os.path.relpath(p, HERE).replace("\\", "/")
        for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if "submit_order(" in line and '"conid"' in line:
                out.append((rel, i))
    return out


def m6_journal(root):
    p = os.path.join(root, "data", "live", "order_events.jsonl")
    return p, os.path.exists(p)


def main(argv):
    root = argv[1] if len(argv) > 1 else LIVE
    calls = m1_submit_calls()
    print(f"M1 production submit_order calls: {len(calls)}; "
          f"dict literals {sum(1 for c in calls if c[2] == 'literal')}; "
          f"carrying 'conid' {sum(1 for c in calls if c[3])}")
    for c in calls:
        print("   ", *c)
    sites = m2_empty_config_sites()
    print(f"M2 build_live_adapter(venue, {{}}) production sites: {len(sites)}")
    for s in sites:
        print("   ", *s)
    mapping = m3_map()
    print(f"M3 ibkr.symbol_to_conid: {len(mapping)} -> {sorted(mapping)}")
    t2 = m4_t2(root, mapping)
    if t2 is None:
        print("M4 t2_status.json absent")
    else:
        n, nc, rs = t2
        print(f"M4 T2 queue {n} strategies; non-crypto instruments {len(nc)}; "
              f"resolvable by the map {len(rs)} {rs}")
    t = m5_tests()
    print(f"M5 test lines calling submit_order with a 'conid' key: {len(t)} "
          f"in {len({x[0] for x in t})} file(s)")
    for x in t:
        print("   ", *x)
    jp, ok = m6_journal(root)
    print(f"M6 live order journal {jp}: {'present' if ok else 'ABSENT'}")


if __name__ == "__main__":
    main(sys.argv)
