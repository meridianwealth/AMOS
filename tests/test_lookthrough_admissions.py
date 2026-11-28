"""Operator ruling 2026-09-08 (addendum 216): only FAIL is barred.

NEEDS_LOOKTHROUGH names are ADMITTED pending lookthrough — the category
verdict stays NL (the open board question is not resolved by admission),
the gate approves with LOOKTHROUGH REVIEW OWED on the row and queues a
review entry, and the universe carries the node under a segment that
says what it is.

Addendum 217 (same day) overruled the original STABLE carve-out:
nothing is left out of the universe on strategy grounds. Stables admit
like every other lookthrough; if their cells never clear the gate, that
is the gate's arithmetic speaking, not an exclusion.
"""

import json

from adaptive_apex.prospecting.emission import build_universe_v1
from adaptive_apex.prospecting.screening_gate import (
    APPROVED, crypto_screener_v1)


def test_dex_spot_lookthrough_admits_with_the_debt_on_the_row(tmp_path):
    q = tmp_path / "queue.jsonl"
    screen = crypto_screener_v1(pass_valid_until="2026-12-31",
                                review_queue_path=str(q))
    v = screen("UNI-USD", "kraken", "2026-09-08")
    assert v.bucket == APPROVED
    assert "NEEDS_LOOKTHROUGH" in v.basis          # the verdict is not laundered
    assert "LOOKTHROUGH REVIEW OWED" in v.basis    # the debt rides the row
    rows = [json.loads(l) for l in q.read_text(encoding="utf-8").splitlines()]
    assert any(r["asset"] == "UNI" and "LOOKTHROUGH OWED" in r["action"]
               for r in rows)


def test_privacy_and_staking_deriv_admit_the_same_way():
    screen = crypto_screener_v1(pass_valid_until="2026-12-31")
    for inst in ("XMR-USD", "LDO-USD"):
        v = screen(inst, "kraken", "2026-09-08")
        assert v.bucket == APPROVED, inst
        assert "LOOKTHROUGH REVIEW OWED" in v.basis, inst


def test_stables_admit_like_every_other_lookthrough():
    # Addendum 217: the strategy-grounds carve-out was overruled.
    screen = crypto_screener_v1(pass_valid_until="2026-12-31")
    v = screen("USDT-USD", "kraken", "2026-09-08")
    assert v.bucket == APPROVED
    assert "LOOKTHROUGH REVIEW OWED" in v.basis


def test_universe_carries_all_lookthroughs_but_never_fails():
    u = build_universe_v1(version="t", taken_on="2026-09-08")
    by_inst = {n.instrument: n for n in u.all_nodes}
    assert by_inst["UNI-USD"].segment == "lookthrough-admitted"
    assert by_inst["XMR-USD"].segment == "lookthrough-admitted"
    assert by_inst["USDT-USD"].segment == "lookthrough-admitted"
    assert by_inst["USDC-USD"].segment == "lookthrough-admitted"
    assert "AAVE-USD" not in by_inst      # FAIL stays barred, always
    assert "BNB-USD" not in by_inst       # exchange tokens too
