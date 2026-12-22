"""F213 / CL-779 break test F213-PRICEABLE-SPAN#1 (session A12, hand #2, 2026-12-22).

Two legs, read-only, writing nothing:

  ast   Walk scripts/loop_background.py on the AST: inside run_cell_pipeline, the
        call to `priced_span` must take `dates=` from a comprehension over the
        name `series`, and `as_of=run_on`, so the span covers the bars the judge
        consumed and is dated on the judgement day, never by a string match.
  live  Read the creation loop's judged rows in the LIVE tree
        (data/loop_state/bg_failures.jsonl, bg_passes.jsonl, bg_pending.jsonl)
        dated on or after --since, and count rows carrying the span block
        (`priced_share`) split at --adopted (the day the release carrying
        ba1df8c3 was adopted; r20261207-0ba5bb7, ledger addendum 1651).

    py -3.14 research/cl779/break_test_f213_1.py --live-root C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
"""
from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]


def ast_leg(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    fails: list[str] = []
    fn = next((n for n in ast.walk(tree)
               if isinstance(n, ast.FunctionDef) and n.name == "run_cell_pipeline"), None)
    if fn is None:
        return ["run_cell_pipeline not found"]
    calls = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
             and isinstance(c.func, ast.Attribute) and c.func.attr == "priced_span"]
    if len(calls) != 1:
        return [f"expected 1 priced_span call in run_cell_pipeline, found {len(calls)}"]
    kw = {k.arg: k.value for k in calls[0].keywords}
    d = kw.get("dates")
    if not (isinstance(d, ast.ListComp) and len(d.generators) == 1
            and isinstance(d.generators[0].iter, ast.Name) and d.generators[0].iter.id == "series"):
        fails.append("dates= is not a comprehension over `series`")
    a = kw.get("as_of")
    if not (isinstance(a, ast.Name) and a.id == "run_on"):
        fails.append("as_of= is not `run_on`")
    if "instrument" not in kw:
        fails.append("instrument= missing")
    return fails


def live_leg(root: Path, since: str, adopted: str) -> dict:
    out = {"before_adopted": [0, 0], "from_adopted": [0, 0], "max_priced_share": None}
    for name in ("bg_failures.jsonl", "bg_passes.jsonl", "bg_pending.jsonl"):
        p = root / "data" / "loop_state" / name
        if not p.exists():
            continue
        for ln in p.open(encoding="utf-8"):
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            day = str(r.get("judged_on") or r.get("run_on") or r.get("date") or "")[:10]
            if day < since:
                continue
            span = ((r.get("cost") or {}).get("span") if isinstance(r.get("cost"), dict) else None)
            has = isinstance(span, dict) and "priced_share" in span
            k = "from_adopted" if day >= adopted else "before_adopted"
            out[k][0] += 1
            out[k][1] += int(has)
            if has and span.get("priced_share") is not None:
                out["max_priced_share"] = max(out["max_priced_share"] or 0.0, span["priced_share"])
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live-root", required=True)
    ap.add_argument("--since", default="2026-12-03")
    ap.add_argument("--adopted", default="2026-12-09")
    a = ap.parse_args()
    fails = ast_leg(HERE / "scripts" / "loop_background.py")
    print("AST:", "PASS" if not fails else "FAIL " + "; ".join(fails))
    live = live_leg(Path(a.live_root), a.since, a.adopted)
    print("LIVE rows [total, with span] before", a.adopted, live["before_adopted"],
          "from", a.adopted, live["from_adopted"], "max priced_share", live["max_priced_share"])
    ok = not fails and live["from_adopted"][0] == live["from_adopted"][1]
    print("VERDICT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
