"""F315 / CL-1368 — a fill receipt is compared with the held fill it attests.

THE FAULT (vault open-items CL-1368): the backfill found an existing receipt
by `fill_id` alone and returned it unread, no reader crossed the chain against
the held store, and R-G03's invariant 6 ("every receipt's cited event exists
in its source store (the lie catch)") was stated and never built. So an edited
held fill was priced in the venue book and shown on the UI beside a receipt
that says something else; a deleted one dropped out of the book silently; a
fill of another venue reusing a receipted id got no receipt and wore the
first venue's; and the emitter printed "chained seq N" for a TAMPERED chain.

Each RED plant below is the row's own measured plant (P1, P2, P3, P7) on the
consumer that read it wrong; each GREEN twin is the same path, healthy. Run on
HEAD 46109f7d7 before the fix: research/data/R-CL1368/plants_on_head.txt.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from adaptive_apex.reporting import receipts
from adaptive_apex.reporting import l_emitter
from adaptive_apex.testing import venue_book as vb

REPO = pathlib.Path(__file__).resolve().parents[1]
ON = "2026-10-12"
D10, D11 = 1791590400, 1791676800      # 2026-10-10, 2026-10-11 UTC


def _backfill_module():
    spec = importlib.util.spec_from_file_location(
        "receipt_events_cl1368", REPO / "scripts" / "receipt_events.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fill(fid, t, side, qty, px, *, venue="kraken", sym="XBTGBP", fee=0.1):
    return {"fill_id": fid, "venue": venue, "symbol": sym, "side": side,
            "quantity": qty, "price": px, "fee": fee, "fee_bps": 10.0,
            "executed_at": t, "captured_on": ON}


def _root(tmp_path, held):
    root = tmp_path / "root"
    (root / "data" / "forward").mkdir(parents=True)
    _write_held(root, held)
    return root


def _write_held(root, held):
    p = root / "data" / "forward" / "fills_unattributed.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in held), encoding="utf-8")


def _held(root):
    p = root / "data" / "forward" / "fills_unattributed.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _chain(root):
    return receipts.chain_path(str(root))


HEALTHY = [_fill("a", D10, "buy", 1000, 1.0), _fill("b", D11, "sell", 1000, 0.7)]


def _receipted(tmp_path, held=None):
    root = _root(tmp_path, list(held or HEALTHY))
    out = _backfill_module().run(str(root))
    assert out["posture"] == receipts.VALID and out["chained"] == len(held or HEALTHY)
    return root


def _book(root):
    return vb.read_book("kraken", ON, fills=_held(root), chain=_chain(root))


# ------------------------------------------------------------ the venue book

def test_p1_a_held_price_edited_after_receipting_refuses_the_book(tmp_path):
    """RED on HEAD: the book priced the edited row MEASURED (P1)."""
    root = _receipted(tmp_path)
    held = _held(root)
    held[1]["price"] = 0.9
    _write_held(root, held)
    r = _book(root)
    assert r.state == vb.UNMEASURED and r.drawdown is None
    assert "contradict" in r.why and "b" in r.why and "price" in r.why


def test_twin_an_unedited_receipted_store_is_measured_and_says_attested(tmp_path):
    root = _receipted(tmp_path)
    r = _book(root)
    # 1000 bought at 1.0, sold at 0.7, two fees of 0.1: 300.2 off 10,000
    assert r.state == vb.MEASURED and abs(r.drawdown - 0.03002) < 1e-9
    assert "2 of 2 held fills attested" in r.why


def test_p2_a_receipted_fill_deleted_from_the_store_refuses_the_book(tmp_path):
    """RED on HEAD: the book read MEASURED on the fills that were left (P2)."""
    root = _receipted(tmp_path)
    _write_held(root, _held(root)[:1] + [_fill("c", D11, "sell", 1000, 0.7)])
    r = _book(root)
    assert r.state == vb.UNMEASURED
    assert "no held fill" in r.why and "b" in r.why


def test_twin_a_fill_not_yet_receipted_is_priced_and_disclosed(tmp_path):
    """A fill the capture held after the last backfill is the venue's word,
    not a contradiction: it is priced, and the reading says it is unattested."""
    root = _receipted(tmp_path, HEALTHY[:1])
    _write_held(root, _held(root) + [HEALTHY[1]])
    r = _book(root)
    assert r.state == vb.MEASURED
    assert "1 of 2 held fills attested" in r.why and "1 not yet receipted" in r.why


def test_a_second_held_row_with_the_same_id_and_another_payload_refuses(tmp_path):
    """OMS11: the same execution id with a different payload quarantines."""
    root = _receipted(tmp_path)
    _write_held(root, _held(root) + [dict(HEALTHY[1], quantity=999)])
    r = _book(root)
    assert r.state == vb.UNMEASURED and "conflict" in r.why.lower()


def test_an_untrusted_chain_attests_nothing_and_says_so(tmp_path):
    """A chain that does not verify cannot attest; the book does not refuse on
    it (the CL-405 alert pages on the chain) but never reads as attested."""
    root = _receipted(tmp_path)
    p = pathlib.Path(_chain(root))
    rows = p.read_text(encoding="utf-8").splitlines()
    row = json.loads(rows[0]); row["event"]["price"] = "9.9"
    p.write_text("\n".join([json.dumps(row, sort_keys=True)] + rows[1:]) + "\n",
                 encoding="utf-8")
    r = _book(root)
    assert r.state == vb.MEASURED
    assert "UNATTESTED" in r.why and receipts.TAMPERED in r.why


def test_the_live_path_reads_the_chain_beside_the_held_store(tmp_path, monkeypatch):
    """With no stores injected the book reads HELD and CHAIN from the tree."""
    root = _receipted(tmp_path)
    held = _held(root); held[0]["fee"] = 0.0
    _write_held(root, held)
    monkeypatch.setattr(vb, "HELD", root / "data" / "forward" / "fills_unattributed.jsonl")
    monkeypatch.setattr(vb, "REAL", root / "data" / "forward" / "telemetry.jsonl")
    monkeypatch.setattr(vb, "RUNS", root / "data" / "forward" / "fill_capture_runs.jsonl")
    monkeypatch.setattr(vb, "CHAIN", pathlib.Path(_chain(root)))
    r = vb.read_book("kraken", ON)
    assert r.state == vb.UNMEASURED and "fee" in r.why


# ------------------------------------------------------------ the backfill

def test_p7_a_fill_of_another_venue_reusing_a_receipted_id_gets_its_own(tmp_path):
    """RED on HEAD: the backfill found the kraken receipt and chained 0 (P7)."""
    root = _receipted(tmp_path)
    _write_held(root, _held(root) + [_fill("a", D10, "buy", 5, 100.0, venue="ibkr", sym="ISUS")])
    out = _backfill_module().run(str(root))
    assert out["chained"] == 1
    hit = receipts.find(_chain(root), kind="fill", key="fill_id", value="a",
                        match={"venue": "ibkr"})
    assert hit is not None and hit["event"]["symbol"] == "ISUS"


def test_the_backfill_reports_a_contradiction_and_never_rereceipts_it(tmp_path):
    """RED on HEAD: the backfill returned {chained: 0, posture: VALID} silent."""
    root = _receipted(tmp_path)
    held = _held(root); held[0]["quantity"] = 2000
    _write_held(root, held)
    out = _backfill_module().run(str(root))
    assert out["chained"] == 0
    assert out["fills"]["drifted"] == ["kraken/a"]
    fills = [r for r in receipts._read_rows(_chain(root))[0] if r["kind"] == "fill"]
    assert len(fills) == 2 and receipts.verify(_chain(root))["posture"] == receipts.VALID


def test_new_receipts_attest_every_field_the_book_reads(tmp_path):
    root = _receipted(tmp_path)
    ev = receipts.find(_chain(root), kind="fill", key="fill_id", value="a")["event"]
    for k in ("executed_at", "quote_ccy", "price_units_per_money_unit"):
        assert k in ev
    assert ev["quote_ccy"] == receipts.ABSENT


def test_a_legacy_receipt_attests_only_the_fields_it_carries(tmp_path):
    """The live chain's 14 receipts predate the time and unit fields: they
    still attest what they carry and the reading names what they do not."""
    root = _root(tmp_path, HEALTHY)
    for f in HEALTHY:
        receipts.append(_chain(root), t="2026-10-10", kind="fill",
                        event={k: (f["fill_id"] if k == "fill_id" else
                                   f[k] if k in ("venue", "symbol", "side") else str(f[k]))
                               for k in ("fill_id", "venue", "symbol", "side",
                                         "quantity", "price", "fee")})
    rec = receipts.reconcile_fills(_chain(root), _held(root))
    assert rec["attested"] == ["kraken/a", "kraken/b"]
    assert set(rec["unattested_fields"]) == {"executed_at", "quote_ccy",
                                             "price_units_per_money_unit"}


# ------------------------------------------------------------ the emitter

def _fill_rows(root):
    return {r["rcp"].split("venue id ")[-1]: r for r in l_emitter._fills(str(root))}


def test_p1_the_emitter_never_shows_a_receipt_beside_a_row_it_contradicts(tmp_path):
    """RED on HEAD: px 0.9 shown beside 'rcp:... (chained seq 1 ...)' (P1)."""
    root = _receipted(tmp_path)
    held = _held(root); held[1]["price"] = 0.9
    _write_held(root, held)
    row = _fill_rows(root)["b"]
    assert "chained seq" not in row["rcp"] and "CONTRADICTED" in row["rcp"]
    assert "price" in row["rcp"] and "0.7" in row["rcp"]


def test_p3_the_emitter_never_prints_chained_for_a_tampered_chain(tmp_path):
    """RED on HEAD: 'chained seq 0' printed over a chain that reads TAMPERED."""
    root = _receipted(tmp_path)
    p = pathlib.Path(_chain(root))
    rows = p.read_text(encoding="utf-8").splitlines()
    row = json.loads(rows[0]); row["event"]["fee"] = "9"
    p.write_text("\n".join([json.dumps(row, sort_keys=True)] + rows[1:]) + "\n",
                 encoding="utf-8")
    for r in _fill_rows(root).values():
        assert "chained seq" not in r["rcp"] and receipts.TAMPERED in r["rcp"]


def test_twin_the_emitter_shows_the_receipt_of_an_attested_row(tmp_path):
    root = _receipted(tmp_path)
    for r in _fill_rows(root).values():
        assert r["rcp"].startswith("rcp:") and "chained seq" in r["rcp"]
        assert "attested" in r["rcp"]


def test_the_backfill_finds_a_legacy_receipt_and_never_rereceipts_it(tmp_path):
    """The live chain's 14 receipts carry the CR-017 fields only. The
    venue-scoped find still finds each one, so a backfill over them appends
    nothing (pre-mortem item 4)."""
    root = _root(tmp_path, HEALTHY)
    for f in HEALTHY:
        receipts.append(_chain(root), t="2026-10-10", kind="fill",
                        event={k: (f[k] if k in ("fill_id", "venue", "symbol", "side")
                                   else str(f[k]))
                               for k in receipts.FILL_FIELDS})
    out = _backfill_module().run(str(root))
    assert out["chained"] == 0 and out["fills"]["attested"] == 2
