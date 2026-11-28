"""CL-771: an OPEN register item that no cluster can own is named, and fails `--check`.

The cluster system hands CL rows only. A summary row (CR-/HC-/GOV-), a CP row
or an M14 row whose Status cell reads OPEN, with no OPEN CL row in a cluster
carrying its work, is listed in the register and nowhere else: the board, the
dispatcher, the close's leg R and the rulings sitting never see it. Addendum
1288 counted thirty such items; F202 measured forty-five, because fifteen
reopened CR rows had their residue CL rows folded BACK INTO the open row.

The plant reads the vault AS COMMITTED at 02171b0b (the commit that logged
CL-771), so its verdict is a function of the repo commit alone (CL-335): the
reader `unowned_items` did not exist on the parent, so the plant is RED there.
The twin is the same path on an owned item: HC-ARCH-DRIFT reads OPEN and is
carried by CL-92, an OPEN row of F20-HEALTH-ESTATE.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance.id_registry import DEFAULT_VAULT, vault_present

pytestmark = pytest.mark.skipif(not vault_present(),
                                reason="vault absent (granted by --add-dir)")

#: the vault commit that logged CL-771 (amos-assistant, 2026-11-17)
CL771_VAULT = "02171b0b"

#: the thirty items CL-771 names (ledger addendum 1288's count)
THIRTY = (
    "HC-DQ-BTC-NOV2025", "HC-DQ-DECISION-KEY", "GOV-Q6", "GOV-Q5", "GOV-G3",
    "GOV-G4", "GOV-G5", "GOV-Q2", "GOV-Q7", "HC-PERSIST-ASK",
    "HC-BOUNDARY-EXEMPT", "HC-LENS-RECORD", "HC-LEFTOVER-GATE",
    "HC-LEFTOVER-NIGHTLY", "HC-DQ-SLO-WIRE", "CR-REGIME-STATION-WIRE",
    "CR-RULE-PROGRAMME", "CR-CACHE-PAIR-WRITE",
    "CP-VENUE-IDENTITY", "CP-PAPER-SIG", "CP-RELOOK", "CP-KRAKEN-TIER",
    "CP-POSTONLY", "CP-GATE-NORMALISE", "CP-PREVIEW-PENCE",
    "CP-PRICEABLE-SPAN", "CP-UNIVERSE-TWO-SOURCES",
    "M14-E23", "M14-EVID", "M14-E24",
)

#: F202's fifteen more: reopened rows whose CL members were folded back in
#: (CP-PAPER-SIG, the sixteenth of that shape, is already in THIRTY)
CIRCULAR = (
    "CR-GOV-READINGS", "CR-FORWARD-EXPOSURE", "CR-LIVE-ORDER-PATH",
    "CR-CHECK-CAN-ANSWER", "CR-REGIME-LIFECYCLE", "CR-LIVE-PATH-RESIDUE",
    "CR-CROSS-ASSET-PANEL", "CR-SELECTION-SHADOW", "CR-HOLDOUT-DISCIPLINE",
    "CR-ISUS-PROXY-FIDELITY", "CR-REGIME-PROPOSALS", "CR-REGISTER-SHAPE",
    "CR-DATA-GATE", "CR-DATA-ACTS",
)


def _fc():
    root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "fold_clusters_cl771", root / "tools" / "fold_clusters.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def pinned():
    from adaptive_apex.governance.id_registry import build_index_at
    return build_index_at(DEFAULT_VAULT, CL771_VAULT)


def _pinned_without_carriers(fc, pinned):
    """The pinned vault read with no carrier the build later declared: the
    register as it stood when CL-771 was logged."""
    return {u["qid"] for u in fc.unowned_items(pinned, carries={})}


def test_plant_the_thirty_items_cl771_names_are_unowned(pinned):
    """RED on the parent: no reader named an OPEN non-CL item at all."""
    fc = _fc()
    got = _pinned_without_carriers(fc, pinned)
    missing = [q for q in THIRTY if q not in got]
    assert not missing, f"OPEN items no cluster owns, not named: {missing}"


def test_plant_a_row_folded_back_into_its_open_summary_is_unowned(pinned):
    """The circular fold: members exist, all closed, the summary reads OPEN."""
    fc = _fc()
    got = _pinned_without_carriers(fc, pinned)
    missing = [q for q in CIRCULAR if q not in got]
    assert not missing, f"circular folds not named: {missing}"


def test_twin_an_item_carried_by_an_open_clustered_row_is_owned(pinned):
    """GREEN both ways: HC-ARCH-DRIFT reads OPEN and CL-92 (open, F20) carries it."""
    fc = _fc()
    row = next(i for i in pinned.issuances
               if f"{i.prefix}-{i.local}" == "HC-ARCH-DRIFT" and i.is_active)
    assert fc.status_reads_open(row)          # the twin's premise
    assert "HC-ARCH-DRIFT" not in _pinned_without_carriers(fc, pinned)


def test_a_declared_carrier_owns_an_item_only_while_it_is_open_and_clustered(pinned):
    """CARRIES links a NEW open CL row to the item it carries; a carrier that
    is closed, or in no cluster, owns nothing."""
    fc = _fc()
    live = fc.open_rows(pinned)
    clustered = {r for c in fc.CLUSTERS for r in c.rows}
    good = next(r for r in sorted(live & clustered, key=int))
    owned = {u["qid"] for u in fc.unowned_items(
        pinned, carries={good: ("GOV-Q6",)})}
    assert "GOV-Q6" not in owned
    closed = next(i.local for i in pinned.issuances
                  if i.prefix == "CL" and i.is_active and i.local not in live)
    still = {u["qid"] for u in fc.unowned_items(
        pinned, carries={closed: ("GOV-Q6",)})}
    assert "GOV-Q6" in still


def test_a_retired_register_is_not_read():
    """retired-items.md is the record of finished items; its rows are not work."""
    fc = _fc()
    assert "retired-items.md" in fc.RETIRED_REGISTERS


def test_check_fails_while_an_item_is_unowned(monkeypatch, capsys):
    fc = _fc()
    monkeypatch.setattr(fc, "unowned_items", lambda index=None, carries=None: [
        {"qid": "GOV-Q6", "register": "open-items.md", "line": 128}])
    rc = fc.main(["--check"])
    out = capsys.readouterr().out
    assert rc != 0
    assert "UNOWNED OPEN ITEMS" in out and "GOV-Q6" in out


def test_the_board_nightly_names_each_unowned_item():
    """The board's nightly (`assignment_health`) reads clusters; an unowned
    item is named under its own id, owned by nobody, AMBER when adopted."""
    from adaptive_apex.health import assignment_health as AH
    f = AH.unowned_findings([{"qid": "CR-LIVE-ORDER-PATH", "register": "open-items.md",
                              "line": 278, "members": ["174", "175"]}])
    assert [x["kind"] for x in f] == ["UNOWNED_ITEM"]
    assert f[0]["cluster"] == "CR-LIVE-ORDER-PATH" and f[0]["session"] == "nobody"
    assert "CL-174" in f[0]["detail"]
    rec = AH.receipts_from("2026-11-17", {"findings": f, "checked": ["X"],
                                          "waiting_on_ruling": [], "half_finished": []},
                           shadow=False)
    assert any(r.question_id.endswith("UNOWNED_ITEM.CR-LIVE-ORDER-PATH")
               and r.outcome == "AMBER" for r in rec)
