r"""F14 lookahead-and-latency investigation, STEP 1 measurement B: WHAT WOULD EACH RULE TOUCH?

Reads only, on the live tree's stores. Counts, for the eight candidate rules of
research/R-F14-lookahead-latency.md:

  * cache sidecars by interval and `completeness_basis`, and whether each carries `observed_at`
    (rules 1 and 4: which series have a source-stamped close, which have none);
  * the creation loop's judged cells (`data/loop_state/bg_passes.jsonl`, `bg_failures.jsonl`) by
    venue and interval, and the recorded fill plans' targets and executable/fallback bars
    (rules 2 and 7: which cells a bar-arrival rule or a delay-priced fill can move);
  * the paper twin's consumed bars (`data/tester/consumed_bars.jsonl`): days between a bar's date
    and the day the twin consumed it, by venue (rule 2 on the live reader);
  * the delay stores rule 5 would read: the execution-delay record, the publication-lag artefacts,
    the tester's bar-refresh sightings, the bar loop's ticks (row counts and states only).

    py -3.14 research/measure_f14_latency_exposure.py --out artifacts/f14_latency_exposure.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys
from collections import Counter, defaultdict

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors.bar_completeness import venue_for  # noqa: E402
from adaptive_apex.governance.live_root import live_root  # noqa: E402


def _rows(path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                yield json.loads(line)
            except ValueError:
                continue


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    root = live_root()
    data = root / "data"
    out = {}

    side = Counter()
    for f in (data / "cache").glob("*.provenance.json"):
        try:
            s = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            side["unreadable"] += 1
            continue
        iv = f.name.rsplit("_", 1)[1].split(".")[0]
        side[f"{iv}|{s.get('completeness_basis') or 'UNDECLARED'}|"
             f"{'observed_at' if s.get('observed_at') else 'no observed_at'}"] += 1
    out["sidecars"] = dict(sorted(side.items()))

    cells = defaultdict(Counter)
    plans = Counter()
    bars = Counter()
    for name in ("bg_passes.jsonl", "bg_failures.jsonl"):
        for r in _rows(data / "loop_state" / name):
            v = venue_for(str(r.get("instrument") or "")) or "none"
            cells[name][f"{v}|{r.get('interval')}"] += 1
            p = (r.get("fill_convention") or {}).get("plan") or {}
            if p:
                plans[f"{p.get('venue_class')}|{p.get('target')}"] += 1
                bars["executable"] += p.get("bars_executable") or 0
                bars["fallback"] += p.get("bars_fallback") or 0
    out["judged_cells"] = {k: dict(sorted(v.items())) for k, v in cells.items()}
    out["fill_plans"] = {"targets": dict(plans), "bars": dict(bars)}

    lag = defaultdict(Counter)
    for r in _rows(data / "tester" / "consumed_bars.jsonl"):
        try:
            s, iv = str(r["series"]).split("|")
            d = (dt.date.fromisoformat(str(r["consumed_on"])[:10])
                 - dt.date.fromisoformat(str(r["date"])[:10])).days
        except (KeyError, ValueError):
            continue
        lag[f"{venue_for(s) or 'none'}|{iv}"]["3+" if d >= 3 else str(d)] += 1
    out["paper_twin_consumed_lag_days"] = {k: dict(sorted(v.items())) for k, v in sorted(lag.items())}

    stores = {}
    p = data / "live" / "execution_delay.json"
    if p.exists():
        e = json.loads(p.read_text(encoding="utf-8"))
        stores["execution_delay"] = {
            "as_of": e.get("as_of"), "n_legs": e.get("n_legs"),
            "journal_rows": (e.get("journal") or {}).get("rows"),
            "verdicts": {k: v.get("verdict") for k, v in (e.get("horizon_rule") or {}).items()}}
    br = list(_rows(data / "tester" / "bar_refresh.jsonl"))
    stores["bar_refresh"] = {"rows": len(br), "outcomes": dict(Counter(r.get("outcome") for r in br)),
                             "first": br[0].get("at") if br else None,
                             "last": br[-1].get("at") if br else None}
    stores["bar_ticks_rows"] = sum(1 for _ in _rows(data / "loop_state" / "bar_ticks.jsonl"))
    stores["proxy_fidelity_rows"] = sum(1 for _ in _rows(data / "tester" / "proxy_fidelity.jsonl"))
    for rel in ("artifacts/f131_publication_lag/kraken_ohlc_2026-11-11.json",
                "artifacts/f153_publication_lag/ibkr_history_eurusd_2026-11-11_strict.json"):
        q = root / rel
        if q.exists():
            d = json.loads(q.read_text(encoding="utf-8"))
            xs = sorted(d.get("observed_lags_s") or [])
            stores[rel] = {"polls": d.get("polls"), "n": len(xs),
                           "min_s": xs[0] if xs else None, "max_s": xs[-1] if xs else None}
    out["delay_stores"] = stores

    from adaptive_apex.governance.gate_report import write_record
    write_record(json.dumps(out, indent=1), a.out)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
