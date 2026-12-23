"""R-F358 step 1 measurement: the two Sharia eligibility stores, read only.

py -3.14 research/data/R-F358/measure_stores.py LIVE_ROOT AS_OF

Reads LIVE_ROOT/data/compliance/screening_register.jsonl (never writes) and the
eligibility registry's default build, and prints one JSON object: the register's
census by verdict and by basis kind, age at AS_OF, the count past 120 and 184
days, every re-screened instrument and whether its verdict moved, and each
registry record beside the register's standing row for the same instrument.
No clock is read: AS_OF is a parameter (S8).
"""
from __future__ import annotations

import collections
import json
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = str(Path(__file__).resolve().parents[3])
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.compliance import instrument_screening as IS  # noqa: E402
from adaptive_apex.compliance import eligibility_registry as ER  # noqa: E402


def main(live: str, as_of: str) -> dict:
    d0 = date.fromisoformat(as_of)
    path = Path(live) / "data" / "compliance" / "screening_register.jsonl"
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    standing = IS.standing(str(path))
    by_inst = collections.defaultdict(list)
    for r in rows:
        by_inst[str(r["instrument"]).strip().upper()].append(r)
    verdicts = collections.Counter(str(v["verdict"]) for v in standing.values())
    ages = {}
    for k, v in standing.items():
        ages[k] = (d0 - date.fromisoformat(v["screened_on"])).days
    def past(n, verdict=None):
        return sum(1 for k, a in ages.items() if a > n and (verdict is None or standing[k]["verdict"] == verdict))
    dates = collections.Counter((standing[k]["screened_on"], standing[k]["verdict"]) for k in standing)
    rescreened = {}
    for k, rs in by_inst.items():
        if len(rs) > 1:
            rescreened[k] = [(r.get("screened_on"), r.get("verdict"), "ratified" if r.get("ratified_by") or "ratif" in json.dumps(r).lower() else "screen") for r in rs]
    moved = {k: v for k, v in rescreened.items() if len({x[1] for x in v}) > 1}
    basis_kind = collections.Counter()
    for v in standing.values():
        b = str(v.get("basis", "")).lower()
        kind = ("certification" if "certif" in b else "ratified" if "ratif" in b else
                "lookthrough" if "fundamentals" in b or "look" in b else "class rule")
        basis_kind[(v["verdict"], kind)] += 1
    reg = ER.build_default_registry(traded_universe=frozenset())
    recs = []
    for (asset, venue), rec in sorted(reg.records.items()):
        ans = reg.resolve(asset_id=asset, venue=venue, as_of=d0)
        st = standing.get(asset.upper())
        recs.append({"asset": asset, "venue": venue, "status": rec.status.value,
                     "assessed_on": rec.assessed_on.isoformat(), "expires_on": rec.expires_on.isoformat(),
                     "window_days": (rec.expires_on - rec.assessed_on).days,
                     "day_120": (rec.assessed_on + timedelta(days=120)).isoformat(),
                     "effective_at_as_of": ans.effective_status.value, "may_open_new": ans.may_open_new,
                     "register_standing": (st or {}).get("verdict"), "register_screened_on": (st or {}).get("screened_on")})
    return {"as_of": as_of, "register_rows": len(rows), "register_instruments": len(standing),
            "standing_verdicts": dict(verdicts),
            "past_120": {"all": past(120), "PASS": past(120, "PASS")},
            "past_184": {"all": past(184), "PASS": past(184, "PASS")},
            "standing_by_date_verdict": {f"{a} {b}": n for (a, b), n in sorted(dates.items())},
            "basis_kind": {f"{a} {b}": n for (a, b), n in sorted(basis_kind.items())},
            "rescreened": rescreened, "verdict_moved_on_rescreen": moved,
            "registry": recs}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2]), indent=1, default=str))
