"""mc_cl973_1_extent — the gate pre-registered for R-CL973-1 (F32 / CL-973; session A3, 2026-12-03).

The pre-registration is section 5 of `research/R-CL973-1-cross2-floor-four-steps.md`, committed at 43ee9478 before
this file existed. Nothing here re-chooses a number: the episode windows, the 2.0 bar, the truncation date and the
seeds are the pre-registration's.

  J1  CROSS-2's floor is structural: the held membership refuses 2010-12-31; the live PANEL-I2 holds no complete row
      before 2011-01-01; the first bar a full WINDOW can label is 2012-03-19.
  J2  SPY's FILTERED-2 record marks E1 and E2: the VOLATILE share inside each episode is at least 2.0x the share on
      every labelled bar outside both.
  J3  the record is causal: labels to 2009-12-31 on the truncated series equal those on the full series.

Plants: PLANT_SHUFFLED (must fail J2 on every seed), PLANT_HINDSIGHT (must fail J3), PLANT_SURVIVOR_FLOOR (must fail
J1's first leg). R24: "R-CL973-1".

Read-only on the stores. Writes only its run record under research/cl973_1/. Exit 0 PASS, 1 RED.
    py -3.14 scripts/mc_cl973_1_extent.py [--live ROOT] [--fresh-seed N]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import index_membership as IM  # noqa: E402
from adaptive_apex.governance import gate_report as GR  # noqa: E402
from adaptive_apex.runtime import cross_asset_regime as CR  # noqa: E402
from adaptive_apex.runtime import regime_estimator as RE  # noqa: E402

R24 = "R-CL973-1"
FIXED_SEEDS = (973, 20261203)
WINDOW = 300                      # scripts/cross_asset_loop.py WINDOW, read below and checked equal
FLOOR_EXPECTED = "2012-03-19"
REFUSED_DATE = "2010-12-31"
PANEL_FLOOR = "2011-01-01"
E1 = ("2000-03-24", "2002-10-09")
E2 = ("2007-10-09", "2009-03-09")
RATIO_BAR = 2.0
TRUNCATE_AT = "2009-12-31"
VOLATILE = ("VOLATILE_DRAWDOWN", "VOLATILE_ADVANCE")
OUT_DIR = REPO / "research" / "cl973_1"


def loop_window() -> int:
    """`WINDOW` as scripts/cross_asset_loop.py declares it, read from its text (importing the loop starts nothing,
    but its import closure is wide; the literal is what the pre-registration names)."""
    for line in (REPO / "scripts" / "cross_asset_loop.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("WINDOW = "):
            return int(line.split("=", 1)[1].split("#", 1)[0].strip())
    raise SystemExit("WINDOW not found in scripts/cross_asset_loop.py")


def held_membership(live: Path):
    held = live / "artifacts" / "breadth_pit_cache" / "_wikitext"
    pages = {IM.CHANGES_PAGE: held / "Historical_components_of_the_SandP_500.wikitext",
             IM.CURRENT_PAGE: held / "List_of_SandP_500_companies.wikitext"}
    opener = lambda name: pages[name].read_text(encoding="utf-8")  # noqa: E731
    current = IM.fetch_current(opener)
    return IM.SP500Membership(current, IM.fetch_changes(opener)), frozenset(current)


def refuses(members_on) -> bool:
    try:
        members_on(REFUSED_DATE)
    except IM.MembershipUnavailable:
        return True
    return False


def j1(live: Path, members_on) -> dict:
    doc = json.loads((live / "data" / "loop_state" / "cross_asset_panel_i2.json").read_text(encoding="utf-8"))
    complete = sorted(d for d, r in (doc.get("rows") or {}).items() if all(c in r for c in CR.REQUIRED))
    early = [d for d in complete if d < PANEL_FLOOR]
    first_full = complete[WINDOW - 1] if len(complete) >= WINDOW else None
    legs = {"membership_refuses": refuses(members_on), "no_complete_row_before_2011": not early,
            "first_full_window_bar": first_full, "first_full_window_is_expected": first_full == FLOOR_EXPECTED}
    return {"holds": legs["membership_refuses"] and legs["no_complete_row_before_2011"]
            and legs["first_full_window_is_expected"], "complete_rows": len(complete),
            "first_complete": complete[0] if complete else None, "early_rows": len(early), **legs}


def spy_window(live: Path) -> list:
    with open(live / "data" / "cache" / "SPY_US_daily.csv", encoding="utf-8") as fh:
        rows = [(r[0], float(r[1])) for r in csv.reader(fh) if r and r[0][:1].isdigit() and r[1]]
    rows.sort()
    return [{"ts": d, "close": c} for d, c in rows]


def shuffled(window: list, seed: int) -> list:
    """PLANT_SHUFFLED: the daily log returns permuted with `seed`, the path rebuilt from the first close."""
    closes = [w["close"] for w in window]
    rets = [math.log(b / a) for a, b in zip(closes, closes[1:])]
    random.Random(seed).shuffle(rets)
    out, px = [dict(window[0])], closes[0]
    for w, r in zip(window[1:], rets):
        px *= math.exp(r)
        out.append({"ts": w["ts"], "close": px})
    return out


def episode_ratios(labels: dict) -> dict:
    def share(days):
        days = list(days)
        return (sum(labels[d][0] in VOLATILE for d in days) / len(days)) if days else None

    def share_dd(days):
        days = list(days)
        return (sum(labels[d][0] == "VOLATILE_DRAWDOWN" for d in days) / len(days)) if days else None
    inside = {k: [d for d in labels if a <= d <= b] for k, (a, b) in (("E1", E1), ("E2", E2))}
    outside = [d for d in labels if not (E1[0] <= d <= E1[1]) and not (E2[0] <= d <= E2[1])]
    base, base_dd = share(outside), share_dd(outside)
    out = {"labelled": len(labels), "first_label": min(labels) if labels else None,
           "outside_bars": len(outside), "outside_volatile_share": base}
    for k, days in inside.items():
        s, sdd = share(days), share_dd(days)
        out[k] = {"bars": len(days), "volatile_share": s,
                  "ratio": (s / base) if (s is not None and base) else None,
                  "drawdown_ratio_recorded_not_judged": (sdd / base_dd) if (sdd is not None and base_dd) else None}
    out["holds"] = all(out[k]["ratio"] is not None and out[k]["ratio"] >= RATIO_BAR for k in ("E1", "E2"))
    return out


def causal(labeller, window: list) -> dict:
    full = labeller(window)
    trunc = labeller([w for w in window if w["ts"] <= TRUNCATE_AT])
    keys = sorted(d for d in full if d <= TRUNCATE_AT)
    diff = [d for d in keys if trunc.get(d, (None,))[0] != full[d][0]]
    missing = [d for d in trunc if d not in full]
    return {"compared": len(keys), "differ": len(diff), "first_differ": diff[0] if diff else None,
            "only_in_truncated": len(missing), "holds": bool(keys) and not diff and not missing}


def used_seeds() -> set:
    seen = set()
    for p in OUT_DIR.glob("gate_run_*.json"):
        try:
            seen.update(json.loads(p.read_text(encoding="utf-8")).get("seeds", []))
        except (OSError, ValueError):
            continue
    return seen


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", default=r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")
    ap.add_argument("--fresh-seed", type=int, default=None)
    a = ap.parse_args(argv)
    live = Path(a.live)
    if loop_window() != WINDOW:
        print(f"RED: scripts/cross_asset_loop.py WINDOW is {loop_window()}, the pre-registration read {WINDOW}")
        return 1
    used = used_seeds()
    fresh = a.fresh_seed if a.fresh_seed is not None else int.from_bytes(os.urandom(4), "big")
    if fresh in used or fresh in FIXED_SEEDS:
        print(f"RED: fresh seed {fresh} was used before")
        return 1
    seeds = list(FIXED_SEEDS) + [fresh]

    m, current = held_membership(live)
    window = spy_window(live)
    real = RE.filtered_labels(window)
    rec = {"r24": R24, "prereg_commit": "43ee9478", "live": str(live), "seeds": seeds,
           "spy_bars": len(window), "spy_first": window[0]["ts"], "spy_last": window[-1]["ts"],
           "J1": j1(live, m.members_on), "J2": episode_ratios(real), "J3": causal(RE.filtered_labels, window)}
    survivor = j1(live, lambda d: current)
    hind = causal(RE.smoothed_labels, window)
    shuf = {str(s): episode_ratios(RE.filtered_labels(shuffled(window, s))) for s in seeds}
    rec["plants"] = {
        "PLANT_SURVIVOR_FLOOR": {"membership_refuses": survivor["membership_refuses"],
                                 "fails_as_required": not survivor["membership_refuses"]},
        "PLANT_HINDSIGHT": {**hind, "fails_as_required": not hind["holds"]},
        "PLANT_SHUFFLED": {"by_seed": shuf, "fails_as_required": all(not v["holds"] for v in shuf.values())},
    }
    rec["real_holds"] = rec["J1"]["holds"] and rec["J2"]["holds"] and rec["J3"]["holds"]
    rec["plants_fail"] = all(p["fails_as_required"] for p in rec["plants"].values())
    rec["verdict"] = "PASS" if rec["real_holds"] and rec["plants_fail"] else "RED"
    out = GR.write_record(json.dumps(rec, indent=1, default=str) + "\n", OUT_DIR / f"gate_run_{fresh}.json")
    print(json.dumps(rec, indent=1, default=str))
    print(f"{rec['verdict']}: record {out}")
    return 0 if rec["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
