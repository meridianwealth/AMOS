"""CL-975 four steps, step 1 (session A12): break each option for (i) grain
and (ii) horizon on the live stores. READ ONLY. Prints one JSON object.

Readings:
  S1  Leverage of family order INSIDE an instrument (option F): per hunt arm and
      sweep fit, the share of the pass's registered cells that belong to its
      LAST instrument, the only one a cap can cut mid-instrument. This is an
      upper bound on the cells whose running depends on family order.
  S2  Greedy cell-major monoculture (options CM-S, CM-B): per arm, the
      families' P(judged) spread at the newest fit, the instruments seen in 30
      days (cells per family), and the cap per pass. If one family's cells
      exceed the half cap, greedy selection runs that family alone.
  S3  An instrument-aware head (option I): looks per (instrument, effect,
      interval) key on bg_progress.
  S4  The horizon: FINAL PASS rows by month on bg_progress, charged cells per
      day over the last 30 days, and the looks per arm a fixed horizon needs.
  S5  The P-R37 quota's use (sweep_end quota_spent) and tier deferrals
      (addendum 764's split), since --since.
No clock, no randomness.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
Z_A, Z_B = 1.959964, 0.841621      # alpha 0.05 two-sided, power 0.80: a priori, conventional


def rows(p: Path):
    if not p.exists():
        return
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue


def n_per_arm(p1, p2):
    if not p1 or not p2 or p1 == p2:
        return None
    pb = (p1 + p2) / 2.0
    num = (Z_A * math.sqrt(2 * pb * (1 - pb)) + Z_B * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p1 - p2) ** 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(LIVE))
    ap.add_argument("--since", default="2026-10-30")
    a = ap.parse_args()
    st = Path(a.repo) / "data" / "loop_state"
    res = {"since": a.since}

    # S1 + S2 from the registered rows
    groups = defaultdict(list)           # (fit_seq, class, iv) -> [(seq, sym, effect, p)]
    for r in rows(st / "bg_predictions.jsonl"):
        if r.get("kind") != "registered" or str(r.get("run_on") or "")[:10] < a.since:
            continue
        pj = (((r.get("prediction") or {}).get("stage") or {}).get("probs") or {}).get("judged")
        groups[(r.get("fit_seq"), r.get("asset_class"), r.get("interval"))].append(
            (r.get("seq"), r.get("instrument"), r.get("effect"), pj))
    shares, sizes = [], []
    newest = {}                          # (class, iv) -> (fit_seq, {effect: p})
    syms_by_arm = defaultdict(set)
    for (fit, cls, iv), xs in groups.items():
        xs.sort(key=lambda t: t[0] or 0)
        last = xs[-1][1]
        shares.append(sum(1 for x in xs if x[1] == last) / len(xs))
        sizes.append(len(xs))
        for x in xs:
            syms_by_arm[(cls, iv)].add(x[1])
        if (cls, iv) not in newest or (fit or 0) > newest[(cls, iv)][0]:
            newest[(cls, iv)] = (fit or 0, {x[2]: x[3] for x in xs if x[3] is not None})
    shares.sort()
    res["S1"] = {"arm_passes": len(shares),
                 "mean_cells_registered_per_arm_pass": (sum(sizes) / len(sizes)) if sizes else None,
                 "last_instrument_share_mean": (sum(shares) / len(shares)) if shares else None,
                 "last_instrument_share_median": shares[len(shares) // 2] if shares else None,
                 "reading": "upper bound on the share of a pass's cells whose running can depend on family order"}

    # the cap per arm per pass, from the newest sweep_end rows
    cap = {}
    quota_cells, tier_def, sweeps = 0, defaultdict(int), 0
    for r in rows(st / "bg_hunt_allocation.jsonl"):
        if r.get("kind") != "sweep_end" or str(r.get("run_on") or "")[:10] < a.since:
            continue
        sweeps += 1
        quota_cells += len(r.get("quota_spent") or [])
        for k, v in (r.get("deferred_by_tier") or {}).items():
            tier_def[k.split("|")[-1]] += int(v or 0)
        for arm, v in (r.get("run_by_arm") or {}).items():
            cap[arm] = max(cap.get(arm, 0), int(v or 0))
    s2 = {}
    for (cls, iv), (fit, ps) in sorted(newest.items(), key=lambda t: str(t[0])):
        arm = f"{cls}@{iv}"
        if not ps:
            continue
        srt = sorted(ps.items(), key=lambda t: -t[1])
        s2[arm] = {"families_seen_newest_fit": len(ps),
                   "top_family": srt[0][0], "top_p": round(srt[0][1], 4),
                   "bottom_family": srt[-1][0], "bottom_p": round(srt[-1][1], 6),
                   "instruments_seen_since": len(syms_by_arm[(cls, iv)]),
                   "max_run_per_pass": cap.get(arm),
                   "half_cap": (cap.get(arm) or 0) // 2,
                   "top_family_cells_exceed_half_cap":
                       len(syms_by_arm[(cls, iv)]) > (cap.get(arm) or 0) // 2}
    res["S2"] = s2

    # S3 + S4 from bg_progress
    key_n = defaultdict(int)
    final_by_month = defaultdict(int)
    charged_by_day = defaultdict(int)
    cell_re = re.compile(r"^([^|]+)\|([^|]+)(?:\|@([^|]+))?")
    for r in rows(st / "bg_progress.jsonl"):
        cell, out = str(r.get("cell") or ""), str(r.get("outcome") or "")
        day = str(r.get("t") or "")[:10]
        if "FINAL PASS" in out:
            final_by_month[day[:7]] += 1
        m = cell_re.match(cell)
        if not m or "@" in m.group(1):
            continue
        if any(out.startswith(s) for s in ("judged: ", "infeasible", "hunt-config", "toll gate",
                                           "screen: absent", "pilot: refused", "pilot: killed")):
            key_n[(m.group(1), m.group(2), m.group(3) or "1d")] += 1
            if day >= a.since:
                charged_by_day[day] += 1
    vals = sorted(key_n.values())
    res["S3"] = {"keys": len(vals), "median_looks_per_key": vals[len(vals) // 2] if vals else None,
                 "share_keys_with_1_look": (sum(1 for v in vals if v == 1) / len(vals)) if vals else None,
                 "share_keys_ge_8_looks(K)": (sum(1 for v in vals if v >= 8) / len(vals)) if vals else None}
    days = sorted(charged_by_day)
    per_day = (sum(charged_by_day.values()) / len(days)) if days else None
    total_final = sum(final_by_month.values())
    total_charged = sum(key_n.values())
    p_pass = total_final / total_charged if total_charged else None
    res["S4"] = {"final_pass_by_month": dict(sorted(final_by_month.items())),
                 "charged_cells_all_time": total_charged,
                 "pass_rate_final_per_charged": p_pass,
                 "charged_cells_per_day_since": per_day, "days": len(days),
                 "looks_per_arm_doubling": n_per_arm(2 * p_pass, p_pass) if p_pass else None,
                 "looks_per_arm_1_5x": n_per_arm(1.5 * p_pass, p_pass) if p_pass else None}
    if per_day and res["S4"]["looks_per_arm_doubling"]:
        res["S4"]["days_to_doubling_horizon_half_split"] = round(
            res["S4"]["looks_per_arm_doubling"] / (per_day / 2.0))
        res["S4"]["days_to_1_5x_horizon_half_split"] = round(
            res["S4"]["looks_per_arm_1_5x"] / (per_day / 2.0))
    res["S5"] = {"sweeps": sweeps, "quota_cells_spent": quota_cells,
                 "tier_deferred_by_tier": dict(tier_def)}
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
