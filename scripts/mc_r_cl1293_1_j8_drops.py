"""F47 / CL-1293, R-CL1293-1 gate: J8 reads a bar CL-1026's rule drops and
records as accounted for ONLY where the bytes support the record.

Pre-registration: research/R-CL1293-1-j8-recorded-drops.md section 9 (commit
23bfdf3c), committed alone before this file. This file also HOLDS the reading
J8 ships with, `j8_drop_failures`: `scripts/mc_cl279_money_path_source.py`
`real_leg` calls it, so the gate scores the shipped code, not a copy.

THE READING (O3 with R-a to R-d). For one kept stem, on one snapshot:
  * every bar the old loader returns is served unchanged, EXCEPT a date that
    `resolve`'s `non_trading` record names as dropped;
  * each recorded drop is re-derived from the snapshot's bytes with `csv`
    alone, never through `vendor_non_trading` or `adjusted_source` (an oracle
    built from the rule cannot catch the rule's own fault: step 1, O2 caught 0
    of 12): `_ohlcv` volume exactly 0.0, date absent from the recorded sibling
    file and inside its span, recorded original equal to the old value, date
    not served;
  * a record naming a rule or rule version this reading does not know fails;
  * no date is added.

    py -3.14 -I scripts/mc_r_cl1293_1_j8_drops.py [--worlds 300] [--seed N] [--out PATH]
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import datetime as _dt
import json
import pathlib
import random
import shutil
import sys
import tempfile
from typing import List, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": ["--plant-rule: vendor_non_trading.drop also drops a traded bar; J8 must fail every world with a sibling",
            "--plant-gap: one served bar removed, unrecorded; J8 must fail every world",
            "--plant-value: one served value x1.001; J8 must fail every world",
            "--plant-version: the record names rule_version 2; J8 must fail every world with a sibling"],
    "green": ["healthy: the shipped adjusted_source.resolve; j8_drop_failures returns no reason in every world"],
    "same_path": "one synthetic stem folder per world, read by the frozen old loader and adjusted_source.resolve; "
                 "a plant alters only the resolver's output or its drop rule",
    "seeds": {"fixed": [1293, 7], "fresh": "the run day as YYYYMMDD"},
}

#: R-a: the rule and version this reading re-derives (vendor_non_trading v1,
#: CL-1026). A record naming anything else is a J8 failure, so a rule change
#: must bring J8 with it.
KNOWN_RULE = ("vendor_non_trading", 1)


def _csv_rows(path: pathlib.Path) -> List[dict]:
    try:
        with path.open(encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def j8_drop_failures(old: List[Tuple[str, float]], res, snap, stem: str) -> List[Tuple[str, str]]:
    """Reasons the served rows `res.rows` are not the old loader's `old` less
    exactly the drops `res.non_trading` records, each supported by the bytes
    in `snap`. [] means J8 holds for this stem."""
    reasons: List[Tuple[str, str]] = []
    snap = pathlib.Path(snap)
    nt = getattr(res, "non_trading", None) or {}
    rec = {d["date"]: d for d in (nt.get("dropped") or [])}
    if rec and (nt.get("rule"), nt.get("rule_version")) != KNOWN_RULE:
        reasons.append(("drop_rule_unknown", f"{nt.get('rule')} v{nt.get('rule_version')}"))
    vol = {}
    for r in _csv_rows(snap / f"{stem}_ohlcv.csv"):
        vol[str(r.get("date", ""))[:10]] = r.get("volume")
    sib_dates = set()
    if rec:
        sib_name = nt.get("sibling") or ""
        if sib_name:
            sib_dates = {str(r.get("date", ""))[:10] for r in _csv_rows(snap / sib_name)}
    lo, hi = (min(sib_dates), max(sib_dates)) if sib_dates else (None, None)
    olds = dict(old)
    new = dict(res.rows)
    for d, v in old:
        if d in rec:
            try:
                zero = float(vol.get(d)) == 0.0
            except (TypeError, ValueError):
                zero = False
            if not zero:
                reasons.append(("drop_not_zero_volume", d))
            if not sib_dates or d in sib_dates or not (lo <= d <= hi):
                reasons.append(("drop_not_absent_from_sibling", d))
            if rec[d].get("original") != v:
                reasons.append(("drop_original_differs", d))
            if d in new:
                reasons.append(("drop_still_served", d))
        elif d not in new:
            reasons.append(("unrecorded_gap", d))
        elif new[d] != v:
            reasons.append(("unrecorded_change", d))
    for d in sorted(set(rec) - set(olds)):
        reasons.append(("drop_of_absent_bar", d))
    for d in sorted(set(new) - set(olds)):
        reasons.append(("bar_added", d))
    if list(res.rows) != sorted(res.rows):
        reasons.append(("unsorted", ""))
    return reasons


# ----------------------------------------------------------------- worlds
def _weekdays(start: _dt.date, n: int) -> List[str]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += _dt.timedelta(days=1)
    return out


def world(rng: random.Random, root: pathlib.Path, i: int) -> dict:
    stem = f"W{i}_US"
    n = rng.randint(200, 800)
    dates = _weekdays(_dt.date(2001, 1, 2) + _dt.timedelta(days=rng.randint(0, 3000)), n)
    px, vals = 100.0, []
    for _ in dates:
        px = max(0.01, px * (1 + rng.gauss(0, 0.02)))
        vals.append(round(px, 4))
    vol = {d: float(rng.randint(1, 10 ** 6)) for d in dates}
    has_sib = rng.random() < 0.90
    sib_start, sib_end = rng.randint(0, n // 4), n - 1 - rng.choice([0, rng.randint(0, 5)])
    sib = list(dates[sib_start:sib_end + 1])
    inner = dates[sib_start + 1:sib_end]
    holidays = rng.sample(inner, min(len(inner), rng.randint(0, 10)))
    for d in holidays:
        vol[d] = 0.0
        sib.remove(d)
    left = [d for d in inner if d not in holidays]
    for d in rng.sample(left, min(len(left), rng.randint(0, 10))):
        vol[d] = 0.0                                   # zero volume, the sibling carries it
    outside = dates[:sib_start] + dates[sib_end + 1:]
    for d in rng.sample(outside, min(len(outside), rng.randint(0, 3))):
        vol[d] = 0.0                                   # outside the sibling's span
    with (root / f"{stem}_ohlcv.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "open", "high", "low", "close", "adjusted_close", "volume"])
        for d, v in zip(dates, vals):
            w.writerow([d, v, v, v, v, v, vol[d]])
    if has_sib:
        val = dict(zip(dates, vals))
        with (root / f"{stem}_daily.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "value"])
            for d in sib:
                w.writerow([d, val[d]])
    return {"stem": stem, "has_sib": has_sib, "holidays": len(holidays)}


# ----------------------------------------------------------------- arms
def _plant_rule(vnt):
    real = vnt.drop

    def bugged(rows, volumes, sibling_dates, *, sibling=""):
        kept, rd = real(rows, volumes, sibling_dates, sibling=sibling)
        if rd.get("state") == vnt.NOT_JUDGED:
            return kept, rd
        for j, (d, v) in enumerate(kept):
            if (volumes or {}).get(d, 0.0) > 0.0:
                del kept[j]
                rd = {**rd, "state": vnt.DROPPED,
                      "dropped": list(rd.get("dropped", [])) + [{"date": d, "original": v, "volume": 0.0}]}
                break
        return kept, rd
    return real, bugged


def judge_world(rng, root, w):
    import scripts.measure_cl279_before_after as ba
    from adaptive_apex.series import adjusted_source as asrc
    from adaptive_apex.series import vendor_non_trading as vnt
    stem = w["stem"]
    old = ba.old_load_adjusted_series(stem, root)
    out = {}
    res = asrc.resolve(stem, root)
    out["chosen_ohlcv"] = bool(res.chosen and res.chosen.suffix == "_ohlcv.csv")
    out["green"] = j8_drop_failures(old, res, root, stem)
    out["dropped"] = len((res.non_trading or {}).get("dropped") or [])
    real, bugged = _plant_rule(vnt)
    vnt.drop = bugged
    try:
        pr = asrc.resolve(stem, root)
        sib = next((c for c in asrc.candidates(stem, root)
                    if c.suffix != "_ohlcv.csv" and c.bars > 0), None)
        redo = None
        if sib is not None:
            sd = [d for d, _ in asrc._rows(pathlib.Path(sib.path), sib.column)]
            redo, _ = vnt.drop(old, vnt.read_volumes(root / f"{stem}_ohlcv.csv"), sd)
    finally:
        vnt.drop = real
    if w["has_sib"]:
        out["rule"] = j8_drop_failures(old, pr, root, stem)
        out["o2_rule_caught"] = redo is not None and list(redo) != list(pr.rows)
        nt = dict(res.non_trading or {})
        nt["rule_version"] = 2
        nt.setdefault("dropped", [])
        if not nt["dropped"]:          # version check needs a record to read
            d0, v0 = old[len(old) // 2]
            nt["dropped"] = [{"date": d0, "original": v0, "volume": 0.0}]
            rows = [r for r in res.rows if r[0] != d0]
        else:
            rows = list(res.rows)
        out["version"] = j8_drop_failures(old, dataclasses.replace(res, rows=rows, non_trading=nt), root, stem)
    rows = list(res.rows)
    del rows[rng.randrange(len(rows))]
    out["gap"] = j8_drop_failures(old, dataclasses.replace(res, rows=rows), root, stem)
    rows = list(res.rows)
    k = rng.randrange(len(rows))
    rows[k] = (rows[k][0], rows[k][1] * 1.001)
    out["value"] = j8_drop_failures(old, dataclasses.replace(res, rows=rows), root, stem)
    return out


def run_seed(seed: int, worlds: int) -> dict:
    rng = random.Random(seed)
    root = pathlib.Path(tempfile.mkdtemp(prefix="mc_cl1293_"))
    tally = {"worlds": 0, "with_sibling": 0, "worlds_with_drops": 0, "bars_dropped": 0,
             "not_on_ohlcv": 0, "green_fail": 0,
             "rule_caught": 0, "version_caught": 0, "gap_caught": 0, "value_caught": 0,
             "o2_rule_caught": 0, "first_green_fail": None}
    try:
        for i in range(worlds):
            w = world(rng, root, i)
            o = judge_world(rng, root, w)
            tally["worlds"] += 1
            tally["not_on_ohlcv"] += int(not o["chosen_ohlcv"])
            tally["worlds_with_drops"] += int(o["dropped"] > 0)
            tally["bars_dropped"] += o["dropped"]
            if o["green"]:
                tally["green_fail"] += 1
                tally["first_green_fail"] = tally["first_green_fail"] or [w["stem"], o["green"][:3]]
            tally["gap_caught"] += int(bool(o["gap"]))
            tally["value_caught"] += int(bool(o["value"]))
            if w["has_sib"]:
                tally["with_sibling"] += 1
                tally["rule_caught"] += int(bool(o["rule"]))
                tally["version_caught"] += int(bool(o["version"]))
                tally["o2_rule_caught"] += int(o["o2_rule_caught"])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    t = tally
    t["K1"] = t["green_fail"] == 0 and t["not_on_ohlcv"] == 0
    t["K2"] = (t["gap_caught"] == t["worlds"] and t["value_caught"] == t["worlds"]
               and t["rule_caught"] == t["with_sibling"] and t["version_caught"] == t["with_sibling"])
    return t


def real_leg(live=None) -> dict:
    """K3 on a cache. `live` names a repository whose `data/` is READ (each
    stem copied to a temp snapshot first, CL-631): a session worktree carries
    no live stores (ARCH-06 section 28.F), so its real leg names the live tree."""
    import scripts.mc_cl279_money_path_source as g
    if live is not None:
        g.REPO = pathlib.Path(live)
    real = g.real_leg(g.shipped(), cache=g.REPO / "data" / "cache")
    drops = {k: v.get("recorded_drops") for k, v in real["kept_on_ohlcv"].items()
             if not v["byte_identical"]}
    return {"J8": real["J8"], "fails": real["fails"], "kept": len(real["kept_on_ohlcv"]),
            "not_byte_identical_with_drops": drops,
            "K3": real["J8"] == "PASS" and all((n or 0) > 0 for n in drops.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=300)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--fresh", default=None, help="the fresh seed, YYYYMMDD (default: today UTC)")
    ap.add_argument("--no-real", action="store_true")
    ap.add_argument("--live", default=None, help="the repository whose data/cache the real leg reads (read-only)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    fresh = int(a.fresh or _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d"))
    seeds = [a.seed] if a.seed is not None else [*R24["seeds"]["fixed"], fresh]
    runs = {str(s): run_seed(s, a.worlds) for s in seeds}
    report = {"gate": "mc_r_cl1293_1_j8_drops",
              "preregistered": "research/R-CL1293-1-j8-recorded-drops.md section 9 (23bfdf3c)",
              "worlds": a.worlds, "seeds": seeds, "runs": runs}
    if not a.no_real:
        report["real"] = real_leg(a.live)
    ok = all(r["K1"] and r["K2"] for r in runs.values()) and (a.no_real or report["real"]["K3"])
    report["verdict"] = "GREEN" if ok else "RED"
    text = json.dumps(report, indent=1, sort_keys=True) + "\n"
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    print(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
