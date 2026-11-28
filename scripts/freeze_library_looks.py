r"""Write the frozen record of the library's looks, once, and prove it (CL-575).

`--write` carries each specification's family, instruments and compared-config
count (from the strategy's own LAST post-test row, exactly as the reader at the
base did) to `library_retired.FROZEN_LOOKS`, and writes the tests' small subset.
`--prove BASE` loads `prior_library_looks` from commit BASE and compares its
table with the new reader's, for today's F04 families and for every family in
the record with the family filter widened on both sides.

It reads the specification file, so it is runnable only while that file is at
its old path. After the move the proof stands on its record under `artifacts/`.

    py -3.14 scripts/freeze_library_looks.py --write
    py -3.14 scripts/freeze_library_looks.py --prove 491956ca

*Dated note, 2026-11-13 (F141 / CL-575, R-CL575-1 clause iv; session A6):* the
specification file and the workbook moved into the legend folder once release
r20261111-b88fad4, which reads the frozen record, was adopted. `main` now refuses
by the ruling before it reads anything: the record was written once and proved
on 2026-11-06, and the legend folder is not a reference. The functions stay
importable, because the gate pins its digests with `table_digest`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.dont_write_bytecode = True

from adaptive_apex.governance.gate_report import write_record    # noqa: E402
from adaptive_apex.research import family_scope as fs            # noqa: E402
from adaptive_apex.research import library_retired as lr         # noqa: E402

SPEC = os.path.join("data", "specifications", "section_e_library_2026-08-25.json")
SUBSET = os.path.join("tests", "fixtures", "library_specs_subset_2026-11-06.json")
#: Every id the repointed tests name, plus the first convention-filled one.
SUBSET_IDS = ("S171", "S172", "S242", "S226", "S211", "S168", "S167", "S155",
              "S199", "S266", "S147")
#: `scripts/mc_f04_rulings.py` `ROUTE_FAMILIES`: which routes a spec's text names.
ROUTE_FAMILIES = ("aux_trend", "aux_extreme", "volume_spike", "lead_lag",
                  "low_vol", "vol_target", "ratio", "threshold_macro")


def looks_of(root: str, sid: str):
    """The base's own reading of one strategy's count, unchanged."""
    n, basis = 1, "no post-test record: counted as one look, never zero"
    rec = os.path.join(root, "data", "backtests", sid.lower(), "post_test.jsonl")
    try:
        with open(rec, encoding="utf-8") as fh:
            rows = [ln for ln in fh if ln.strip()]
        m = re.match(r"\s*(\d+)", str(json.loads(rows[-1])["measured"]["n_trials"]))
        if m:
            n, basis = int(m.group(1)), "post_test last row, measured.n_trials"
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return n, basis


def build(root: str) -> dict:
    path = os.path.join(root, SPEC)
    raw = open(path, "rb").read()
    specs = json.loads(raw.decode("utf-8"))["specifications"]
    rows = []
    for spec in specs:
        sid = str(spec.get("strategy_id") or spec.get("id") or "")
        inst = spec.get("E_INSTRUMENT") or {}
        names = inst.get("value") if isinstance(inst, dict) else inst
        n, basis = looks_of(root, sid)
        text = json.dumps(spec)
        rows.append({"strategy_id": sid, "family": spec.get("family"),
                     "instruments": [str(x).upper() for x in (names or ())],
                     "n_trials": n, "n_basis": basis,
                     "route_mentions": [f for f in ROUTE_FAMILIES if f'"{f}"' in text]})
    return {"schema": lr.SCHEMA, "frozen_on": "2026-11-06", "ruling": lr.RULING,
            "source": SPEC.replace(os.sep, "/"),
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "rows_sha256": lr.rows_digest(rows), "rows": rows}


def write(root: str) -> int:
    doc = build(root)
    out = os.path.join(root, lr.FROZEN_LOOKS)
    text = json.dumps(doc, indent=1, sort_keys=True) + "\n"
    if os.path.exists(out):
        if open(out, encoding="utf-8").read() != text:
            print(f"REFUSED: {out} exists and differs; it is written once")
            return 1
    else:
        write_record(text, out)
    full =json.loads(open(os.path.join(root, SPEC), encoding="utf-8").read())
    keep = {s["strategy_id"]: s for s in full["specifications"]
            if s.get("strategy_id") in SUBSET_IDS}
    missing = sorted(set(SUBSET_IDS) - set(keep))
    if missing:
        raise SystemExit(f"subset ids absent: {missing}")
    conv = next(s for s in full["specifications"]
                if (s.get("E15_candidate_and_sweep") or {}).get("precedence") != "SPEC"
                and not (set(((s.get("E15_candidate_and_sweep") or {}).get("value") or {})
                             .get("candidate") or {})
                         & {"legs", "ticker", "leader", "series", "map", "kind"})
                and s.get("family") in ("ts_momentum", "breakout", "ma_cross", "rsi_reversion"))
    keep.setdefault(conv["strategy_id"], conv)
    sub = {"note": full["note"], "retired_by": lr.RULING,
           "why": "the specifications these tests pin, kept for the tests only; "
                  "nothing outside tests/ reads this file",
           "specifications": [keep[k] for k in sorted(keep)]}
    write_record(json.dumps(sub, indent=1, sort_keys=True) + "\n", os.path.join(root, SUBSET))
    print(f"wrote {len(doc['rows'])} rows, {sum(r['n_trials'] for r in doc['rows'])} "
          f"looks; subset {len(keep)} specs; source {doc['source_sha256'][:12]}")
    return 0


def table_digest(table) -> str:
    items = sorted((f"{k[0]}|{k[1]}", [list(x) for x in v]) for k, v in table.items())
    return hashlib.sha256(json.dumps(items).encode("ascii")).hexdigest()


def base_reader(commit: str, fams):
    """`prior_library_looks` as it stood at BASE, with its family list set."""
    src = subprocess.run(["git", "show", f"{commit}:adaptive_apex/research/family_scope.py"],
                         cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    mod = types.ModuleType("family_scope_at_base")
    sys.modules[mod.__name__] = mod
    exec(compile(src, "family_scope_at_base", "exec"), mod.__dict__)
    assert hasattr(mod, "LIBRARY_SPECS"), "BASE is not the pre-fold reader"
    mod.F04_FAMILIES = tuple(fams)
    return mod.prior_library_looks


def prove(root: str, commit: str, out: str) -> int:
    rows = lr.read_rows(root)
    every = sorted({r["family"] for r in rows if r["family"]})
    res = {"base": commit, "rows": len(rows),
           "looks_total": sum(r["n_trials"] for r in rows),
           "cases": {}}
    ok = True
    saved = fs.F04_FAMILIES
    try:
        for label, fams in (("f04_today", saved), ("every_family", tuple(every))):
            old = base_reader(commit, fams)(root)
            fs.F04_FAMILIES = tuple(fams)
            new = fs.prior_library_looks(root)
            same = old == new
            ok &= same and bool(old)
            res["cases"][label] = {
                "families": len(fams), "cells": len(old),
                "looks": sum(n for v in old.values() for _, n in v),
                "old_sha256": table_digest(old), "new_sha256": table_digest(new),
                "identical": same}
    finally:
        fs.F04_FAMILIES = saved
    res["verdict"] = "IDENTICAL" if ok else "DIFFERENT"
    print(json.dumps(res, indent=1))
    write_record(json.dumps(res, indent=1, sort_keys=True) + "\n", out)
    return 0 if ok else 1


def main(argv=None) -> int:
    # CL-575 (R-CL575-1 clause iv): the source sits in the legend folder now.
    lr.refuse("scripts/freeze_library_looks.py")
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--prove", metavar="BASE")
    ap.add_argument("--out", default=os.path.join(
        ROOT, "artifacts", "cl575_library_looks_proof_2026-11-06.json"))
    a = ap.parse_args(argv)
    if a.write:
        return write(ROOT)
    if a.prove:
        return prove(ROOT, a.prove, a.out)
    ap.error("--write or --prove BASE")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
