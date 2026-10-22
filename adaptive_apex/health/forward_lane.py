"""Is every admitted strategy's forward lane keeping up with its own market?
(F97 / CL-334, 2026-10-19 — component 32 "Scorecard & forward lanes",
repointed from the retired workbook to the JSON records, ledger addendum 810.)

THE GAP, NAMED (R3). From 2026-10-14 the T1 paper station died every cycle on
the torn scorecard workbook, at the FIRST strategy holding a scorecard row, so
14 of the 15 admitted strategies stopped being stepped while their series kept
receiving bars. Component 32's question in the v10 master is *"Rows updated
within one tick of telemetry?"*; its monitors read the WORKBOOK (does it open,
does it exist), and nothing asked whether each strategy's forward record
advanced. HC.repeat_failure saw the station failing; nothing saw the lanes
falling behind, which is the thing a reader of the forward book needs.

WHAT THIS DOES. For each strategy in `data/tester/registry.jsonl`, the newest
T1 period row's `period_end` in `data/tester/telemetry.jsonl` (the paper
engine's own last bar) against the newest bars of the SAME series T1 steps on:
the daily cache file `market_data.cache_path` names for the leg's series
(`t0_parity.series_spec`'s symbol where one is declared, else the instrument),
read from disk, never fetched. A lane is BEHIND when its last paper bar is older
than the series' SECOND-newest bar — more than one bar behind — so a cache
refresh that lands minutes before T1's next cycle is not a stall. A series not
on disk is UNMEASURED and named, never read as current.

WHAT IT DOES NOT DO. It does not decide WHY a lane is behind (a blocked leg, a
dead station, a voided strategy all read the same); the period row's own
`exposure` and HC.repeat_failure answer that. Multi-leg strategies are read on
their first leg. A voided strategy (`config/void_evidence.yaml`) is left out,
as T1 leaves it out. Read-only; no clock — the dates are the records'.
"""
from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Tuple


def _series_dates(root: str, instrument: str) -> Tuple[Optional[str], List[str]]:
    """(the cache file's repo-relative name, its two newest bar dates, newest last)."""
    from adaptive_apex.data_vendors.market_data import cache_path
    from adaptive_apex.testing.t0_parity import series_spec
    spec = series_spec(instrument) or {}
    symbol = spec.get("symbol") or instrument
    rel = os.path.relpath(str(cache_path(symbol, "1d")),
                          os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                          ).replace(os.sep, "/")
    p = os.path.join(root, rel)
    if not os.path.exists(p):
        return rel, []
    from adaptive_apex.runtime.durable_replace import open_shared  # CL-351: shares delete
    with open_shared(p, "utf-8", errors="replace") as fh:
        tail = [ln for ln in fh.read().splitlines()[-3:] if ln.strip()]
    dates = [ln.split(",")[0][:10] for ln in tail if ln[:4].isdigit()]
    return rel, dates[-2:]


def lanes(root: str = ".") -> List[Dict[str, object]]:
    """One row per admitted, non-voided strategy: its paper's last bar, its
    series' newest bars, and a verdict CURRENT / BEHIND / UNMEASURED."""
    reg_p = os.path.join(root, "data", "tester", "registry.jsonl")
    tel_p = os.path.join(root, "data", "tester", "telemetry.jsonl")
    if not os.path.exists(reg_p):
        return []
    registry = [json.loads(l) for l in open(reg_p, encoding="utf-8") if l.strip()]
    try:
        from adaptive_apex.testing.forward_holds import voided
        void = voided(root)
    except Exception:                                     # noqa: BLE001
        void = set()
    paper: Dict[str, str] = {}
    if os.path.exists(tel_p):
        with open(tel_p, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"period"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("shape") == "period" and r.get("stage") == "T1":
                    sid, pe = str(r.get("strategy_id")), str(r.get("period_end") or "")
                    if pe > paper.get(sid, ""):
                        paper[sid] = pe
    out = []
    for s in registry:
        sid = str(s.get("strategy_id"))
        if sid in void:
            continue
        inst = s.get("instrument") or ((s.get("legs") or [None])[0])
        rel, dates = _series_dates(root, str(inst)) if inst else (None, [])
        last = paper.get(sid)
        if not dates:
            verdict = "UNMEASURED"
        elif last is None or last < dates[0]:
            verdict = "BEHIND"
        else:
            verdict = "CURRENT"
        out.append({"strategy_id": sid, "instrument": inst, "series_file": rel,
                    "series_newest": dates[-1] if dates else None,
                    "paper_last": last, "verdict": verdict})
    return out
