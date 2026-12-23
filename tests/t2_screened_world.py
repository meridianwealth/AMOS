"""F03 (CL-847, CL-814 part 1): a planted T2 world whose instruments are
SCREENED PASS and carry a dated MEASURED spread.

The T2 runner holds a strategy whose instrument has no screening record
(sub-ruling 2's testing column, addendum 665) and refuses (h) for one with no
measured spread (addendum 665, proposal 1). A plant that tests another
condition points the runner at its own world through `SCREENING_ROOT` and
`SPREAD_ROOT`, as it points `VOID_ROOT`, so it never reads the tree's stores.
"""

from __future__ import annotations

import json


def screened_world(monkeypatch, mod, tmp_path, registry, *, measured=True):
    """`registry` is the plant's own registry.jsonl: every instrument its rows
    trade (basket members included) is screened PASS and, with `measured`,
    carries a dated measured spread."""
    from adaptive_apex.testing import forward_holds as fh
    instruments = sorted({m for line in open(registry, encoding="utf-8")
                          if line.strip()
                          for m in fh._members(json.loads(line))})
    root = tmp_path / "screened_world"
    (root / "data" / "compliance").mkdir(parents=True)
    (root / "data" / "health").mkdir(parents=True)
    with open(root / "data" / "compliance" / "screening_register.jsonl", "w",
              encoding="utf-8") as f:
        for i in instruments:
            f.write(json.dumps({"instrument": i, "verdict": "PASS",
                                "basis": "planted", "screened_on":
                                "2026-08-28"}) + "\n")
    with open(root / "data" / "health" / "venue_fee_measurements.jsonl", "w",
              encoding="utf-8") as f:
        for i in (instruments if measured else ()):
            f.write(json.dumps({"instrument": i, "run_on": "2026-09-01",
                                "measured": True,
                                "median_spread_bps": 1.0}) + "\n")
    monkeypatch.setitem(fh._UNIVERSE, str(root), {
        i: {"symbol": i, "screening": "PASS", "_class": "planted"}
        for i in instruments})
    monkeypatch.setattr(mod, "SCREENING_ROOT", root)
    monkeypatch.setattr(mod, "SPREAD_ROOT", root)
    # F74 / CL-1600: the series/fx cache and the order journal are the world's
    # own too (empty unless the plant writes them), so no plant reads the live
    # cache through the link: GBPUSD there is the a-priori 1:1, NAMED UNMEASURED.
    (root / "data" / "cache").mkdir(parents=True, exist_ok=True)
    (root / "data" / "live").mkdir(parents=True, exist_ok=True)
    if hasattr(mod, "CACHE_DIR"):
        monkeypatch.setattr(mod, "CACHE_DIR", root / "data" / "cache")
    if hasattr(mod, "LIVE_DIR"):
        monkeypatch.setattr(mod, "LIVE_DIR", root / "data" / "live")
    return root
