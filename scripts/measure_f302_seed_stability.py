"""Measure, on the LIVE stores, how many gating p-values sit inside their own
Monte Carlo error of the line they are read against (F302 / CL-1309).

A p-value from B resamples is itself an estimate: its Monte Carlo standard
error is sqrt(p(1 - p) / B) (the binomial error of an exceedance count; the
"resampling risk" of Gandy 2009). A verdict whose p sits inside
`BAND_Z` standard errors of the line could have come out the other way on
another seed. This reads what the stores RECORDED and counts those rows; it
reruns nothing and writes nothing but its own report.

    py -3.14 scripts/measure_f302_seed_stability.py [--root DATA_ROOT] [--out FILE]

Stores read (read-only):
  * `loop_state/bg_passes.jsonl`, `bg_failures.jsonl`, `bg_pending.jsonl`: the
    sweep's judged rows, `kc4_spa_p` against `hansen_spa.KC4_SIGNIFICANCE_LEVEL`
    at `hansen_spa.KC4_RESAMPLES`.
  * every `phase_looks.jsonl` under the data root (`phase_ledger.INDEX_BASENAME`)
    carrying `p999`, the screen's 999-draw p (`screen_core.CALIBRATION_DRAWS`),
    read against `screen_core.FALSE_PASS_LEVEL`. On 2026-12-24 no such file
    existed on the live tree; the report then says rows 0.
  * `trials/kc4_pool.jsonl`: every screen resolution whose `result_summary`
    carries the screen's p (`look_ledger.p_from_summary`) and its draw count
    (`(floor ..., N draws`), read against `screen_core.FALSE_PASS_LEVEL`
    (CL-1695). Rows whose draw count cannot be read are counted apart.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from adaptive_apex.research.hansen_spa import (KC4_RESAMPLES,  # noqa: E402
                                               KC4_SIGNIFICANCE_LEVEL)
from adaptive_apex.research.performance_resampling import (  # noqa: E402
    BAND_Z, mc_p_band)
from adaptive_apex.research.look_ledger import p_from_summary  # noqa: E402
from adaptive_apex.research.phase_ledger import INDEX_BASENAME  # noqa: E402
from adaptive_apex.research.screen_core import (CALIBRATION_DRAWS,  # noqa: E402
                                               FALSE_PASS_LEVEL)

LIVE_DATA = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data")


def _rows(path):
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


_DRAWS = re.compile(r"\(floor [0-9.]+, (\d+) draws")


def _pool_screen(path):
    """(p, draws) of every screen resolution in the trial pool that states both."""
    got, undrawn = [], 0
    for r in _rows(path):
        summ = r.get("result_summary")
        p = p_from_summary(summ) if isinstance(summ, str) else None
        if p is None:
            continue
        m = _DRAWS.search(summ)
        if not m:
            undrawn += 1
            continue
        got.append((p, int(m.group(1))))
    return got, undrawn


def _tally_mixed(pairs, line, undrawn):
    near = [(p, d) for p, d in pairs if mc_p_band(p, d, line).straddles]
    by_draws = {}
    for _, d in pairs:
        by_draws[d] = by_draws.get(d, 0) + 1
    return {"rows": len(pairs), "line": line, "band_z": BAND_Z,
            "draws_counts": {str(k): v for k, v in sorted(by_draws.items())},
            "rows_without_draws": undrawn,
            "rejecting": sum(1 for p, _ in pairs if p <= line),
            "within_band": len(near),
            "within_band_rejecting": sum(1 for p, _ in near if p <= line),
            "within_band_p": sorted(p for p, _ in near)[:50]}


def _tally(ps, line, draws):
    near = [p for p in ps if mc_p_band(p, draws, line).straddles]
    # both lines reject at p <= line: `hansen_spa.kc4_verdict`, `phase_ledger`'s p999 <= level
    return {"rows": len(ps), "line": line, "draws": draws, "band_z": BAND_Z,
            "rejecting": sum(1 for p in ps if p <= line),
            "within_band": len(near),
            "within_band_rejecting": sum(1 for p in near if p <= line),
            "within_band_p": sorted(near)[:50],
            "half_width_at_line": mc_p_band(line, draws, line).half_width}


def measure(root: Path) -> dict:
    kc4 = []
    for f in sorted(glob.glob(str(root / "loop_state" / "bg_*.jsonl"))):
        for r in _rows(f):
            p = r.get("kc4_spa_p")
            if isinstance(p, (int, float)):
                kc4.append(float(p))
    screen = []
    for f in glob.glob(str(root / "**" / INDEX_BASENAME), recursive=True):
        for r in _rows(f):
            p = r.get("p999")
            if isinstance(p, (int, float)):
                screen.append(float(p))
    pool_pairs, pool_undrawn = _pool_screen(root / "trials" / "kc4_pool.jsonl")
    return {"root": str(root),
            "kc4": _tally(kc4, KC4_SIGNIFICANCE_LEVEL, KC4_RESAMPLES),
            "screen_p999": _tally(screen, FALSE_PASS_LEVEL, CALIBRATION_DRAWS),
            "screen_pool": _tally_mixed(pool_pairs, FALSE_PASS_LEVEL, pool_undrawn)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(LIVE_DATA))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    rep = measure(Path(a.root))
    text = json.dumps(rep, indent=2, sort_keys=True)
    print(text)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
