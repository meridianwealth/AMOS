r"""R-CL858-1, step 1 continued: the two options step 2 added, broken alone on our
stores. READ ONLY; writes only --out. No clock is read; no network is asked
(option (e') reads the vendor record frozen by measure_cl858_1_vendor_components).

    py -3.14 research/measure_cl858_1_refined.py --frozen PATH --fresh PATH --vendor PATH --out PATH

(f)  APPEND-ONLY ROSTER: a re-read is accepted for rows dated AFTER the held
     page's read day; a row of the past that differs is recorded, not applied.
     Measured: on every month-end 2011 to 2026-11, how many members the frozen
     roster, the fresh roster and the (f) roster disagree on, so what applying
     the restatement does to PAST rosters, and what (f) keeps of the new days.
(e') THE VENDOR'S CURRENT COMPONENTS AS A CHECK: on each change day since
     2022, would comparing today's Wikipedia roster with the vendor's record
     have flagged a disagreement, and how many of those are coding (a renamed
     ticker) rather than membership.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "research"))
sys.path.insert(0, str(HERE))

from adaptive_apex.data_vendors import breadth_pit_feed as B  # noqa: E402
from adaptive_apex.data_vendors import index_membership as im  # noqa: E402
import measure_cl858_1_vendor_components as VC  # noqa: E402

FROZEN_READ = "2026-08-24"


def load(folder: Path):
    return im.load(lambda page: (folder / B._page_file(page)).read_text(encoding="utf-8"))


def month_ends(lo=2011, hi_day="2026-11-19"):
    out = []
    for y in range(lo, 2027):
        for mth in range(1, 13):
            d = date(y + (mth == 12), mth % 12 + 1, 1).toordinal() - 1
            iso = date.fromordinal(d).isoformat()
            if iso <= hi_day:
                out.append(iso)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True)
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--vendor", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    old, new = load(Path(a.frozen)), load(Path(a.fresh))
    oldset = {(c.effective, c.added, c.removed) for c in old._changes}
    f_changes = list(old._changes) + [c for c in new._changes
                                      if c.effective > FROZEN_READ
                                      and (c.effective, c.added, c.removed) not in oldset]
    f_current = set(new._current)
    fm = im.SP500Membership(f_current, f_changes)

    rows, worst = [], (0, None)
    for d in month_ends():
        o, n, f = set(old.members_on(d)), set(new.members_on(d)), set(fm.members_on(d))
        r = {"day": d, "frozen_vs_fresh": len(o ^ n), "f_vs_fresh": len(f ^ n), "f_vs_frozen": len(f ^ o)}
        rows.append(r)
        if r["f_vs_fresh"] > worst[0]:
            worst = (r["f_vs_fresh"], d, sorted(f ^ n)[:10])
    past = [r for r in rows if r["day"] <= FROZEN_READ]
    after = [r for r in rows if r["day"] > FROZEN_READ]
    out = {"f": {
        "months": len(rows),
        "past_months_where_restatement_moves_the_roster": sum(1 for r in past if r["frozen_vs_fresh"]),
        "past_max_names_moved": max(r["frozen_vs_fresh"] for r in past),
        "after_read_months_where_f_differs_from_fresh": sum(1 for r in after if r["f_vs_fresh"]),
        "after_read_months_where_frozen_differs_from_fresh": sum(1 for r in after if r["frozen_vs_fresh"]),
        "after_read_max_f_vs_fresh": max(r["f_vs_fresh"] for r in after) if after else None,
        "worst_f_vs_fresh": worst, "rows": rows}}

    doc = json.loads(Path(a.vendor).read_text(encoding="utf-8"))
    vrows = list(doc.values()) if isinstance(doc, dict) else list(doc)
    change_days = sorted({c.effective for c in new._changes if c.effective >= "2022-01-01"})
    flags = []
    for d in change_days:
        v, w = VC.vendor_members(vrows, d), set(new.members_on(d))
        flags.append({"day": d, "only_vendor": sorted(v - w), "only_wikipedia": sorted(w - v)})
    out["e_prime"] = {"change_days_since_2022": len(change_days),
                      "days_flagged": sum(1 for x in flags if x["only_vendor"] or x["only_wikipedia"]),
                      "names_disagreeing_median": sorted(len(x["only_vendor"]) + len(x["only_wikipedia"])
                                                         for x in flags)[len(flags) // 2] if flags else None,
                      "last_five": flags[-5:]}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True, default=str), a.out)
    print(json.dumps({k: v for k, v in out["f"].items() if k != "rows"}, indent=1, default=str))
    print(json.dumps(out["e_prime"], indent=1, default=str)[:2500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


def coverage(main_args=None) -> int:
    """Which past roster can the price cache serve? On every month-end, the
    members of the frozen, fresh and (f) rosters that have NO price series in
    the given cache folder. Read only; prints and writes --out."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True)
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(main_args)
    old, new = load(Path(a.frozen)), load(Path(a.fresh))
    oldset = {(c.effective, c.added, c.removed) for c in old._changes}
    fm = im.SP500Membership(set(new._current), list(old._changes) + [
        c for c in new._changes if c.effective > FROZEN_READ
        and (c.effective, c.added, c.removed) not in oldset])
    from adaptive_apex.research.pit_companion import CacheProvider
    served = set(CacheProvider(a.cache).all_series())
    rows = []
    for d in month_ends():
        r = {"day": d}
        for name, m in (("frozen", old), ("fresh", new), ("f", fm)):
            r[name] = sorted(set(m.members_on(d)) - served)
        rows.append(r)
    tot = {k: sum(len(r[k]) for r in rows) for k in ("frozen", "fresh", "f")}
    only = {"fresh_unserved_not_frozen": sorted({x for r in rows for x in set(r["fresh"]) - set(r["frozen"])}),
            "frozen_unserved_not_fresh": sorted({x for r in rows for x in set(r["frozen"]) - set(r["fresh"])})}
    out = {"member_months_unserved": tot, **only}
    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1, sort_keys=True), a.out)
    print(json.dumps(out, indent=1))
    return 0
