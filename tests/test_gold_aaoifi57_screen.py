"""AAOIFI No. 57 gold-token screen (operator ruled 2026-09-08,
addendum 218): PAXG and XAUT are screened — a real screen, with the
standard's three conditions and grade-B evidence in the module header
— not admitted-unreviewed. The basis therefore cites the standard and
carries NO review-owed phrasing; the normal board-PASS review-queue
row is the veto lane, as for every board admission."""

from adaptive_apex.compliance.crypto_category_screen import classify
from adaptive_apex.prospecting.emission import build_universe_v1
from adaptive_apex.prospecting.screening_gate import (
    APPROVED, crypto_screener_v1)


def test_gold_tokens_classify_under_aaoifi_57():
    for sym in ("PAXG", "XAUT"):
        verdict, cat, rule, _rank = classify(sym)
        assert verdict == "PASS", sym
        assert cat == "GOLD_ALLOCATED", sym
        assert "AAOIFI" in rule and "No. 57" in rule, sym
        # a screen happened; this is not an unreviewed admission
        assert "NO FUNCTION SCREEN" not in rule
        assert "LOOKTHROUGH" not in rule


def test_gate_admits_gold_with_the_standard_cited(tmp_path):
    q = tmp_path / "queue.jsonl"
    screen = crypto_screener_v1(pass_valid_until="2026-12-31",
                                review_queue_path=str(q))
    for inst in ("PAXG-USD", "XAUT-USD"):
        v = screen(inst, "kraken", "2026-09-08")
        assert v.bucket == APPROVED, inst
        assert "AAOIFI" in v.basis, inst
    assert q.exists()          # veto lane rows written, as for every PASS


def test_universe_carries_gold_in_the_commodity_patch():
    # Was board-admitted (addendum 218); re-segmented 2026-09-09 on the
    # operator's commodities ruling (addendum 227): the gold tokens are
    # the fabric's commodity corner — same admission, same crypto
    # screening route, their own patch.
    u = build_universe_v1(version="t", taken_on="2026-09-08")
    by_inst = {n.instrument: n for n in u.all_nodes}
    assert by_inst["PAXG-USD"].segment == "commodity-gold"
    assert by_inst["XAUT-USD"].segment == "commodity-gold"
    assert by_inst["PAXG-USD"].asset_class == "crypto"   # screen route intact
    assert by_inst["PAXG-USD"].patch_id == "crypto/global/commodity-gold"
