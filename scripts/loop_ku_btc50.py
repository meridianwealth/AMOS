"""BTC-USD ma_cross re-parameterisation to N=50 — the same rule ISUS got.

S-CL-017 (N=200, measured 9/1358 = 0.0066 trips/bar) refused structurally:
the derived window (4,525 bars) exceeds BTC's whole development window
(2,181). The ISUS branch met the identical refusal and re-parameterised to
the sweep's shortest member rather than parking a testable cell; applying a
different rule to BTC because its screen was stronger would be the
inconsistency THIS note exists to forbid. Same chain, stated before the
pilot: N=50 at the a-priori family turnover; a count-kill earns one
measured respawn; anything further parks.

Usage:
    python scripts/loop_ku_btc50.py --run-on 2026-08-28
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import scripts.loop_first_pass as fp                         # noqa: E402
import scripts.loop_kk_queue as kq                           # noqa: E402
import scripts.loop_ku_pass as ku                            # noqa: E402
import scripts.loop_ku_continue as kc2                       # noqa: E402
from adaptive_apex.research.shape_family_map import bind     # noqa: E402
from adaptive_apex.research.spawn import (                   # noqa: E402
    SpawnedStrategy, respawn)
from adaptive_apex.research.trial_registry import read       # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[1]
POOL = REPO / "data" / "trials" / "kc4_pool.jsonl"
OUT = REPO / "data" / "forward" / "loop_ku_btc50.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", required=True)
    args = ap.parse_args()
    pool_ids = {t.trial_id for t in read(POOL)}
    rec = {}

    pred = SpawnedStrategy(
        strategy_id="S-CL-017", spawned_on=args.run_on,
        binding=bind("ma_cross", convention_cutoff=fp.CONVENTION_CUTOFF),
        instrument="BTC-USD", bar_size="1d", origin="mechanism-cited",
        origin_reference="see the S-CL-017 row in the pool",
        tier="known_unknown", w_form="flat",
        e_fields=ku.MA_E_FIELDS, has_silent_e_field=False,
        respawn_of="S-CL-016")
    sid = kq._next_id(pool_ids)
    s = respawn(
        POOL, predecessor=pred, new_strategy_id=sid, spawned_on=args.run_on,
        e_fields=kc2._fields_for(50),
        origin_reference=("Faber (2007) mechanism, KU tier; respawn of "
                          "S-CL-017 after its structural window refusal — "
                          "N=50 is the sweep's highest-turnover member, the "
                          "same count-based rule the ISUS branch received"))
    pool_ids.add(sid)
    cfg = next(c for c in fp.INSTRUMENTS if c["instrument"] == "BTC-USD")
    sv = kc2._pilot_chain("BTC-USD", cfg, s, {"N": 50}, args.run_on,
                          pool_ids, rec)
    rec["survivor"] = sv
    OUT.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    print(f"survivor: {sv}")


if __name__ == "__main__":
    main()
