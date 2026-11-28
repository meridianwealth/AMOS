r"""F243 / CL-910 step 1: every option of asks R-CL99-1 to R-CL99-5, measured on our own stores.

    py -3.14 research/measure_cl910_options.py --live <live root> --json <new artifact path>

Reads only. Refuses to overwrite an existing artifact (artifacts are append-only, S6).
Nothing here reads a wall clock: the live root and the output path are the caller's.

What it measures, and for which ask:

  A  (R-CL99-2) the dated sources for "a family's first trial": the pool's `date`,
     the prediction ledger's `run_on`, and the progress ledger's wall-clock `t`,
     each against the first commit of `adaptive_apex/research/family_mechanism.py`
     that holds the family's key (committer date, from git).
  B  (R-CL99-1) what an effect size registered at creation could stand on: which
     held-out batches have a family trade profile (`sesoi.family_profile` reads
     `<family>@1d` only), and what T2's own SESOI records say today.
  C  (R-CL99-1, R-CL99-5) the power each of the 57 recorded passes would have had
     at its own planned holdout window, at the SESOI figures on record, at one
     hypothesis and at the judge's and the pool's counts. The SESOI figures are
     the medians addendum 665 ratified with the formula (IBKR equities 0.16,
     IBKR FX 0.46, Kraken 0.63; cited, not re-derived) and T2's own measured ones.
  D  (R-CL99-3) the scalars that exist before the result: FIX4 section 3.1's
     Bonferroni z at the pool's count, and R-KILL-2's ruled SPA level.
  E  (R-CL99-4) what `config/protocol_reference.yaml` items P1.1 and P1.2 name
     today, and whether each named module is in the creation loop's reach census.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date as _date
from pathlib import Path
from statistics import NormalDist, median

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from adaptive_apex.research import family_mechanism as fm     # noqa: E402
from adaptive_apex.research import registration_record as rr  # noqa: E402
from adaptive_apex.research import sesoi                      # noqa: E402

#: Addendum 665's ratified medians (annualised net Sharpe), cited: MILESTONE_LEDGER.md
#: "Medians today (annualised net Sharpe): IBKR equities 0.16, IBKR FX 0.46, Kraken 0.63".
SESOI_MEDIAN_665 = {"equity": 0.16, "fx": 0.46, "crypto": 0.63}
#: Bars a year by class, chosen a priori as the loop's own defaults: 252 trading
#: days for a listed or FX daily series, 365 for a crypto one.
BARS_PER_YEAR = {"equity": 252, "fx": 252, "crypto": 365}
FM_PATH = "adaptive_apex/research/family_mechanism.py"


def _rows(path):
    """Every JSON object line of a store, in file order. A torn line is counted, not guessed."""
    torn = 0
    with open(path, "rb") as fh:
        for raw in fh:
            raw = raw.strip().strip(b"\x00")
            if not raw:
                continue
            try:
                row = json.loads(raw.decode("utf-8", "replace"))
            except ValueError:
                torn += 1
                continue
            if isinstance(row, dict):
                yield row
    if torn:
        print(f"  {os.path.basename(str(path))}: {torn} torn line(s) skipped", file=sys.stderr)


def _klass(instrument: str) -> str:
    s = str(instrument or "").upper()
    if s.endswith(".CC") or s.endswith("-USD"):
        return "crypto"
    if s.endswith(".FOREX"):
        return "fx"
    return "equity"


def _ruling_dates() -> dict:
    """family -> committer date of the first commit of FM_PATH whose bytes hold its key."""
    out = {}
    for family in sorted(fm.FAMILY_MECHANISM):
        got = subprocess.run(
            ["git", "log", "--reverse", "--format=%cI %h", "-S", f'"{family}"', "--", FM_PATH],
            cwd=_ROOT, capture_output=True, text=True, check=False).stdout.split("\n")
        first = next((ln for ln in got if ln.strip()), "")
        out[family] = {"ruled_at": first.split(" ")[0] or None,
                       "commit": first.split(" ")[-1] if first else None}
    return out


def _family_of_cell(cell: str):
    parts = str(cell or "").split("|")
    return parts[1] if len(parts) >= 2 else None


def measure_a(live: Path) -> dict:
    rulings = _ruling_dates()
    # the pool: first `date` per family, any event
    pool_first, pool_n, hob_reg = {}, 0, Counter()
    hob_rows, hob_ids, of_strategy = [], [], {}
    for row in _rows(live / "data" / "trials" / "kc4_pool.jsonl"):
        pool_n += 1
        fam, d = row.get("family"), row.get("date")
        if fam and d and (fam not in pool_first or d < pool_first[fam]):
            pool_first[fam] = d
        sid = row.get("strategy_id")
        if sid and fam and sid not in of_strategy:
            of_strategy[sid] = (fam, row.get("instrument_bar_size"))
        if row.get("trial_type") == "held-out batch" and row.get("event") == "REGISTERED":
            hob_ids.append((str(row.get("trial_id")), d))
    # a held-out batch row names no family: the loop's batch id is "BG-" + the
    # strategy id, and the strategy's own rows carry the family and the series
    for tid, d in hob_ids:
        fam, ibs = of_strategy.get(tid[3:] if tid.startswith("BG-") else tid, (None, None))
        hob_reg[str(fam)] += 1
        hob_rows.append((fam, ibs, d))
    # predictions: first run_on per family
    pred_first, pred_n = {}, 0
    for row in _rows(live / "data" / "loop_state" / "bg_predictions.jsonl"):
        pred_n += 1
        fam, d = row.get("family"), row.get("run_on")
        if fam and d and (fam not in pred_first or d < pred_first[fam]):
            pred_first[fam] = d
    # progress: file order, and the wall clock where a row has one
    prog_first_t, prog_first_line, prog_n, prog_t = {}, {}, 0, 0
    first_t_overall, first_t_line = None, None
    for i, row in enumerate(_rows(live / "data" / "loop_state" / "bg_progress.jsonl")):
        prog_n += 1
        fam = row.get("family") or _family_of_cell(row.get("cell"))
        t = row.get("t")
        if t:
            prog_t += 1
            if first_t_overall is None:
                first_t_overall, first_t_line = t, i
        if fam:
            prog_first_line.setdefault(fam, i)
            if t and fam not in prog_first_t:
                prog_first_t[fam] = t
    per_family = {}
    tally = Counter()
    for family, rul in rulings.items():
        ruled = rul["ruled_at"]
        line = prog_first_line.get(family)
        t = prog_first_t.get(family)
        seen_before_clock = (line is not None and first_t_line is not None
                             and line < first_t_line)
        if line is None and family not in pool_first and family not in pred_first:
            verdict = "no trial on any store"
        elif line is None:
            verdict = "UNDATED: on the pool or predictions only, no progress row"
        elif ruled is None:
            verdict = "no ruling commit found"
        elif seen_before_clock:
            # its first trial predates the progress ledger's clock: the trial is at
            # or before the first clocked row, so a ruling after that row is after it
            verdict = ("ruled AFTER first trial (first trial predates the clock)"
                       if ruled > first_t_overall else
                       "UNDATED: first trial and ruling both predate the clock")
        elif t is not None:
            verdict = ("ruled AFTER first trial (wall clock)" if ruled > t
                       else "ruled before first trial (wall clock)")
        else:
            verdict = "UNDATED: progress rows carry no clock for it"
        tally[verdict] += 1
        per_family[family] = {
            **rul, "pool_first_date": pool_first.get(family),
            "pool_date_before_ruling": (None if not (ruled and pool_first.get(family))
                                        else pool_first[family] < ruled[:10]),
            "pred_first_run_on": pred_first.get(family),
            "pred_run_on_before_ruling": (None if not (ruled and pred_first.get(family))
                                          else pred_first[family] < ruled[:10]),
            "progress_first_line": line, "progress_first_t": t, "verdict": verdict}
    return {
        "pool_rows": pool_n, "prediction_rows": pred_n, "progress_rows": prog_n,
        "progress_rows_with_clock": prog_t, "progress_first_clock": first_t_overall,
        "progress_first_clock_line": first_t_line,
        "families_ruled": len(rulings), "tally": dict(tally),
        "pool_date_before_ruling": sum(1 for v in per_family.values()
                                       if v["pool_date_before_ruling"]),
        "pred_run_on_before_ruling": sum(1 for v in per_family.values()
                                         if v["pred_run_on_before_ruling"]),
        "per_family": per_family,
        "_held_out_batches": hob_rows, "_hob_by_family": dict(hob_reg)}


def measure_b(live: Path, hob_rows) -> dict:
    profiles, src = sesoi._profiles()
    fams_1d = sorted(k[:-3] for k in profiles if k.endswith("@1d"))
    by_interval = Counter()
    with_profile = 0
    fam_without = Counter()
    for fam, ibs, _d in hob_rows:
        interval = str(ibs or "").split(" ")[-1]
        by_interval[interval] += 1
        if sesoi.family_profile(str(fam), 252) is not None:
            with_profile += 1
        else:
            fam_without[str(fam)] += 1
    ruled = sorted(fm.FAMILY_MECHANISM)
    t2 = json.loads((live / "data" / "tester" / "t2_status.json").read_text(encoding="utf-8"))
    labels, missing, measured = Counter(), Counter(), []
    for sid, rec in (t2.get("status") or {}).items():
        s = (rec or {}).get("sesoi")
        if not isinstance(s, dict):
            labels["no sesoi block"] += 1
            continue
        labels[str(s.get("label"))] += 1
        if s.get("label") == sesoi.UNMEASURED:
            for part in str(s.get("why", "")).replace("no SESOI without ", "").split("; "):
                missing[part.split(" for family")[0].strip()] += 1
        if s.get("sesoi_annual_sharpe") is not None:
            measured.append({"strategy": sid, "family": s.get("family"),
                             "instrument": s.get("instrument"),
                             "sesoi": s.get("sesoi_annual_sharpe"),
                             "power": s.get("power_at_sesoi"),
                             "planned_years": s.get("planned_years"),
                             "years_for_80pct": s.get("years_for_80pct_power"),
                             "c_all_in_rt_bps": s.get("c_all_in_rt_bps"),
                             "deployed_gbp": s.get("deployed_gbp")})
    return {
        "profile_source": src, "families_with_1d_profile": fams_1d,
        "ruled_families": len(ruled),
        "ruled_families_with_profile": sorted(set(ruled) & set(fams_1d)),
        "ruled_families_without_profile": sorted(set(ruled) - set(fams_1d)),
        "held_out_batches_registered": len(hob_rows),
        "held_out_batches_by_interval": dict(by_interval),
        "held_out_batches_whose_family_has_a_profile": with_profile,
        "held_out_batches_without_by_family": dict(fam_without.most_common()),
        "t2_as_of": t2.get("as_of"), "t2_labels": dict(labels),
        "t2_unmeasured_missing_inputs": dict(missing.most_common()),
        "t2_measured": measured}


def measure_c(live: Path, pool_rows: int, t2_measured) -> dict:
    resv = {}
    for row in _rows(live / "data" / "trials" / "holdout_reservations.jsonl"):
        resv[(str(row.get("instrument")), row.get("bar_size"))] = row
    t2_sesoi = [m["sesoi"] for m in t2_measured if m.get("sesoi")]
    out, labels = [], defaultdict(Counter)
    no_resv = 0
    for row in _rows(live / "data" / "loop_state" / "bg_passes.jsonl"):
        inst, interval = row.get("instrument"), row.get("interval") or "1d"
        r = (resv.get((str(inst), interval))
             or resv.get((str(inst).split(".")[0].split("-")[0], interval)))
        klass = _klass(inst)
        # the pass row's own window: its first held-out date to its run date,
        # in calendar years. The reservation, where one matches, is a cross-check.
        years, resv_years = None, None
        try:
            d0 = _date.fromisoformat(str(row.get("holdout_first"))[:10])
            d1 = _date.fromisoformat(str(row.get("run_on"))[:10])
            years = (d1 - d0).days / 365.25 if d1 > d0 else None
        except ValueError:
            years = None
        if r is None or interval != "1d":
            no_resv += 1
        else:
            resv_years = (int(r["total_bars"]) - int(r["boundary_index"])) / BARS_PER_YEAR[klass]
        k_judge = row.get("effective_trials")
        rec = {"strategy": row.get("strategy_id"), "family": row.get("family"),
               "instrument": inst, "class": klass, "run_on": row.get("run_on"),
               "holdout_years_today": None if years is None else round(years, 2),
               "holdout_years_by_reservation": (None if resv_years is None
                                                else round(resv_years, 2)),
               "interval": interval,
               "effective_trials": k_judge,
               "final_pass": row.get("final_pass")}
        if years:
            s = SESOI_MEDIAN_665[klass]
            for name, k in (("k1", 1), ("k_judge", int(k_judge or 1)), ("k_pool", pool_rows)):
                pw = sesoi.power_at(s, years, k)
                rec[f"power_{name}"] = round(pw, 4)
                labels[name][sesoi.label(True, pw)] += 1
            rec["detectable_k1"] = round(rr.detectable_effect(years, 1), 3)
            rec["detectable_k_judge"] = round(rr.detectable_effect(years, int(k_judge or 1)), 3)
            rec["years_for_80pct_k1"] = round(sesoi.years_for_power(s, 1), 1)
        else:
            for name in ("k1", "k_judge", "k_pool"):
                labels[name][sesoi.UNMEASURED] += 1
        out.append(rec)
    with_years = [r for r in out if r.get("holdout_years_today")]
    return {
        "passes": len(out), "passes_without_a_daily_reservation": no_resv,
        "passes_with_a_dated_window": len(with_years),
        "sesoi_used": SESOI_MEDIAN_665, "t2_measured_sesoi": sorted(t2_sesoi),
        "labels_at_k1": dict(labels["k1"]), "labels_at_k_judge": dict(labels["k_judge"]),
        "labels_at_k_pool": dict(labels["k_pool"]),
        "holdout_years_median": (round(median(r["holdout_years_today"] for r in with_years), 2)
                                 if with_years else None),
        "max_power_k1": max((r["power_k1"] for r in with_years), default=None),
        "max_power_k_judge": max((r["power_k_judge"] for r in with_years), default=None),
        "detectable_k1_median": (round(median(r["detectable_k1"] for r in with_years), 3)
                                 if with_years else None),
        "by_family": dict(Counter(str(r["family"]) for r in out).most_common()),
        "final_pass": dict(Counter(str(r["final_pass"]) for r in out)),
        "rows": out}


def measure_d(pool_rows: int, hob: int) -> dict:
    nd = NormalDist()
    def z(alpha, k, sides):
        return nd.inv_cdf(1.0 - alpha / sides / max(1, k))
    ks = {"one": 1, "held_out_batches": hob, "pool_rows": pool_rows}
    return {
        "fix4_two_sided_z": {n: round(z(0.05, k, 2), 4) for n, k in ks.items()},
        "estate_one_sided_z": {n: round(z(sesoi.ALPHA, k, 1), 4) for n, k in ks.items()},
        "fix4_table_check_years_at_sharpe_1": {
            # FIX4 section 3's table reads 3.8y, 6.6y, 9.1y and 12.1y at k = 1, 5, 20, 100
            str(k): round(z(0.05, k, 2) ** 2, 1) for k in (1, 5, 20, 100)},
        "spa_level_ruled": 0.05,
        "spa_level_source": "adaptive_apex/governance/ruling_register.py, R-KILL-2's answer: "
                            "'Significance level ALPHA = 0.05'"}


def measure_e(live: Path) -> dict:
    import yaml
    doc = yaml.safe_load((_ROOT / "config" / "protocol_reference.yaml").read_text(encoding="utf-8"))
    items = {}
    def walk(node):
        if isinstance(node, dict):
            if node.get("id") in ("P1.1", "P1.2"):
                items[node["id"]] = {k: node.get(k) for k in ("item", "modules", "exercise", "faults")}
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(doc)
    reach_path = live / "data" / "health" / "reach.json"
    unreached = None
    if reach_path.exists():
        reach = json.loads(reach_path.read_text(encoding="utf-8"))
        listed = json.dumps(reach.get("unreached"))
        names = sorted({m for it in items.values() for m in (it["modules"] or [])}
                       | {"adaptive_apex/research/registration_record.py"})
        unreached = {m: (m in listed or m.replace("/", ".")[:-3] in listed) for m in names}
        unreached["_run_on"] = reach.get("run_on")
        unreached["_unreached_count"] = len(reach.get("unreached") or [])
    return {"items": items, "listed_unreached_in_reach_json": unreached,
            "registration_record_store_exists": (live / "data" / "trials"
                                                 / rr.DEFAULT_BASENAME).exists()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    ap.add_argument("--json", required=True)
    args = ap.parse_args(argv)
    live, out = Path(args.live), Path(args.json)
    if out.exists():
        print(f"REFUSED: {out} exists; artifacts are append-only, name a new run", file=sys.stderr)
        return 1
    a = measure_a(live)
    hob_rows = a.pop("_held_out_batches")
    a["held_out_batches_by_family"] = a.pop("_hob_by_family")
    b = measure_b(live, hob_rows)
    c = measure_c(live, a["pool_rows"], b["t2_measured"])
    d = measure_d(a["pool_rows"], len(hob_rows))
    e = measure_e(live)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True,
                          text=True, check=False).stdout.strip()
    doc = {"what": "F243 / CL-910 step 1: options of R-CL99-1..5 measured on the live stores, read-only",
           "tree_head": head, "live_root": str(live),
           "A_dating": a, "B_effect_size_inputs": b, "C_power_of_recorded_passes": c,
           "D_scalars_before_the_result": d, "E_protocol_map": e}
    payload = json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False).encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "xb") as fh:
        fh.write(payload)
    brief = {"A": {k: a[k] for k in a if k not in ("per_family", "held_out_batches_by_family")},
             "B": {k: b[k] for k in b if k not in ("t2_measured", "families_with_1d_profile")},
             "C": {k: c[k] for k in c if k != "rows"}, "D": d, "E": e}
    print(json.dumps(brief, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
