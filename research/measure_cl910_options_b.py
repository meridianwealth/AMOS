r"""F243 / CL-910 step 1b: the options the research added, each broken on our own stores.

    py -3.14 research/measure_cl910_options_b.py --live <live root> \
        --step1 <the step-1 record> --json <new record path>

Reads only. Refuses to overwrite an existing artifact (S6). No wall clock is read.

The four-step method sends any option that first appears after step 1 back to the
stores before step 3 may use it. Step 2 (research/R-CL910-section18-registration.md
section 11) added three, and writing this added a fourth:

  1f  the window's detectable effect read against the SESOI, as a ratio and as the
      years the window is short (Lakens's sensitivity curve)
  2g  a third label, UNDATED, carrying the retrospective class's consequences
  5g  an exploratory result may promote only to a forward stage, whose block is the
      confirmatory test
  5h  the confirmatory test is the pooled forward book, not each strategy

Every SESOI here is T2's own record (`data/tester/t2_status.json`), derived from
data by `scripts/t2_live_run.py`; the class medians are addendum 665's, cited.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research import registration_record as rr  # noqa: E402
from adaptive_apex.research import sesoi                      # noqa: E402

from measure_cl910_options import SESOI_MEDIAN_665, _rows      # noqa: E402


def _verdict_class(verdict: str) -> str:
    v = str(verdict or "")
    if v.startswith("ruled before"):
        return "RULED_BEFORE"
    if v.startswith("ruled AFTER"):
        return "RULED_AFTER"
    if v.startswith("no trial"):
        return "NO_TRIAL"
    return "UNDATED"


def measure_1f(step1: dict, t2: dict) -> dict:
    out_t2 = []
    for m in step1["B_effect_size_inputs"]["t2_measured"]:
        k = 46                                    # T2's own stated count (its record)
        det = rr.detectable_effect(float(m["planned_years"]), k)
        out_t2.append({"strategy": m["strategy"], "sesoi": m["sesoi"],
                       "planned_years": m["planned_years"],
                       "detectable": round(det, 3),
                       "detectable_over_sesoi": round(det / m["sesoi"], 2),
                       "years_short": round(m["years_for_80pct"] - m["planned_years"], 1)})
    passes = []
    for r in step1["C_power_of_recorded_passes"]["rows"]:
        y = r.get("holdout_years_today")
        if not y:
            continue
        s = SESOI_MEDIAN_665[r["class"]]
        passes.append({"strategy": r["strategy"], "class": r["class"],
                       "ratio_k1": round(r["detectable_k1"] / s, 2),
                       "years_short_k1": round(sesoi.years_for_power(s, 1) - y, 1)})
    ratios_t2 = sorted(x["detectable_over_sesoi"] for x in out_t2)
    ratios_p = sorted(x["ratio_k1"] for x in passes)
    return {
        "t2_measured": out_t2,
        "t2_ratio_min_median_max": [ratios_t2[0], median(ratios_t2), ratios_t2[-1]],
        "t2_ratio_below_one": sum(1 for x in ratios_t2 if x <= 1.0),
        "t2_distinct_ratios": len(set(ratios_t2)),
        "passes_with_a_ratio": len(passes),
        "pass_ratio_min_median_max": [ratios_p[0], median(ratios_p), ratios_p[-1]],
        "pass_distinct_ratios": len(set(ratios_p)),
        "pass_ratio_below_one": sum(1 for x in ratios_p if x <= 1.0),
        "t2_strategies_with_no_sesoi": sum(
            1 for v in (t2.get("status") or {}).values()
            if isinstance((v or {}).get("sesoi"), dict)
            and v["sesoi"].get("sesoi_annual_sharpe") is None),
    }


def measure_2g(step1: dict, live: Path, t2: dict) -> dict:
    per_family = step1["A_dating"]["per_family"]
    klass = {f: _verdict_class(v["verdict"]) for f, v in per_family.items()}
    passes = Counter()
    for row in _rows(live / "data" / "loop_state" / "bg_passes.jsonl"):
        passes[klass.get(str(row.get("family")), "FAMILY_NOT_RULED")] += 1
    held = Counter()
    for v in (t2.get("status") or {}).values():
        fam = ((v or {}).get("sesoi") or {}).get("family")
        if fam is None:
            held["no sesoi block"] += 1
        else:
            held[klass.get(str(fam), "FAMILY_NOT_RULED")] += 1
    batches = Counter()
    for fam, n in step1["A_dating"]["held_out_batches_by_family"].items():
        batches[klass.get(fam, "FAMILY_NOT_RULED")] += n
    return {"families": dict(Counter(klass.values())),
            "recorded_passes_by_family_class": dict(passes),
            "t2_strategies_by_family_class": dict(held),
            "held_out_batches_by_family_class": dict(batches)}


def measure_5g(step1: dict) -> dict:
    need = sorted(m["years_for_80pct"] for m in step1["B_effect_size_inputs"]["t2_measured"])
    need_k1 = sorted(round(sesoi.years_for_power(m["sesoi"], 1), 1)
                     for m in step1["B_effect_size_inputs"]["t2_measured"])
    def within(xs, y):
        return sum(1 for x in xs if x <= y)
    return {"measured_strategies": len(need),
            "years_for_80pct_at_k46": need,
            "years_for_80pct_at_k1": need_k1,
            "confirmable_within_years_at_k46": {str(y): within(need, y) for y in (3, 5, 10)},
            "confirmable_within_years_at_k1": {str(y): within(need_k1, y) for y in (3, 5, 10)}}


def measure_5h(step1: dict, live: Path) -> dict:
    rhos = [float(r["g4_correlation_to_book"])
            for r in _rows(live / "data" / "loop_state" / "bg_passes.jsonl")
            if isinstance(r.get("g4_correlation_to_book"), (int, float))]
    s = [m["sesoi"] for m in step1["B_effect_size_inputs"]["t2_measured"]]
    n = len(s)
    out = {"measured_correlations_to_book": len(rhos),
           "rho_median": round(median(rhos), 3) if rhos else None,
           "rho_min_max": [round(min(rhos), 3), round(max(rhos), 3)] if rhos else None,
           "strategies_pooled": n, "worlds": []}
    for name, rho in (("independent", 0.0),
                      ("measured median", median(rhos) if rhos else None),
                      ("measured max", max(rhos) if rhos else None)):
        if rho is None:
            continue
        # an equal-risk book of n strategies each earning its own SESOI, pairwise
        # correlation rho: the book's Sharpe is sum(s) / sqrt(n + n(n-1) rho)
        book = sum(s) / math.sqrt(n + n * (n - 1) * rho)
        out["worlds"].append({"world": name, "rho": round(rho, 3),
                              "book_sharpe_at_sesoi": round(book, 3),
                              "years_for_80pct_k1": round(sesoi.years_for_power(book, 1), 2),
                              "power_at_3_years": round(sesoi.power_at(book, 3.0, 1), 3),
                              "power_at_5_years": round(sesoi.power_at(book, 5.0, 1), 3)})
    lo = sorted(s)[: max(1, n // 2)]
    for name, rho in (("weaker half, measured median", median(rhos) if rhos else None),):
        if rho is None:
            continue
        m = len(lo)
        book = sum(lo) / math.sqrt(m + m * (m - 1) * rho)
        out["worlds"].append({"world": name, "rho": round(rho, 3), "strategies": m,
                              "book_sharpe_at_sesoi": round(book, 3),
                              "years_for_80pct_k1": round(sesoi.years_for_power(book, 1), 2),
                              "power_at_3_years": round(sesoi.power_at(book, 3.0, 1), 3),
                              "power_at_5_years": round(sesoi.power_at(book, 5.0, 1), 3)})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--step1", required=True)
    ap.add_argument("--json", required=True)
    args = ap.parse_args(argv)
    live, out = Path(args.live), Path(args.json)
    if out.exists():
        print(f"REFUSED: {out} exists; artifacts are append-only, name a new run", file=sys.stderr)
        return 1
    step1 = json.loads(Path(args.step1).read_text(encoding="utf-8"))
    t2 = json.loads((live / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))
    doc = {"what": "F243 / CL-910 step 1b: options 1f, 2g, 5g and 5h measured on the live stores, read-only",
           "step1_record": args.step1, "step1_tree_head": step1.get("tree_head"),
           "t2_as_of": t2.get("as_of"),
           "1f_detectable_against_sesoi": measure_1f(step1, t2),
           "2g_undated_label": measure_2g(step1, live, t2),
           "5g_forward_block_confirms": measure_5g(step1),
           "5h_pooled_book_confirms": measure_5h(step1, live)}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    brief = json.loads(payload)
    brief["1f_detectable_against_sesoi"].pop("t2_measured")
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
