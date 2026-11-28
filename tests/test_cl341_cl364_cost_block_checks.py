"""F74 / CL-341 (R-F74-4b, addendum 852) and CL-364 (option A1, addendum 854): plants for the two ruled check
repairs, on planted loaders, because both faults are DORMANT on today's stores (150 blocks publish, and no
registry-priced block carries a round trip). Each plant names the old check's failure and shows the ruled one
reads the other way.
"""
from __future__ import annotations

import json

import pytest

from tests.cost_block_reconcile import assert_load_is_real, venue_measured_costed


class _Loader:
    """A planted `loop_background`: publishes `published` of the table's instruments."""

    def __init__(self, published, sentinel=None):
        self.blocks = {i: {"instrument": i, "round_trip": 0.02, "source": "venue_measurement"} for i in published}
        if sentinel:
            self.blocks[sentinel] = {"reason": "planted"}

    def cost_blocks_error(self, as_of):
        return None

    def cost_blocks_for(self, as_of):
        return dict(self.blocks)

    def _fx_targeting_rows(self):
        return []


def _table(tmp_path, n):
    p = tmp_path / "targeting_table.json"
    p.write_text(json.dumps({"rows": [{"instrument": f"I{k}-USD"} for k in range(n)]}), encoding="utf-8")
    return p, [f"I{k}-USD" for k in range(n)]


def test_cl341_a_working_loader_with_48_blocks_passes_where_the_floor_failed(tmp_path):
    """The red R-F74-4b fixed: 48 of 48 targeted rows published. The struck floor read it as 'the loader is
    failing' (48 is not > 50); the ruled reconciliation reads it complete."""
    table, given = _table(tmp_path, 48)
    lb = _Loader(given)
    assert not (len(lb.cost_blocks_for("d")) > 50)               # the struck floor: RED on a working loader
    assert len(assert_load_is_real(lb, "d", table)) == 48


def test_cl341_a_partial_load_above_the_floor_is_red(tmp_path):
    """What the floor could never see: 59 of 60 published passes '> 50', and the reconciliation names the lost one."""
    table, given = _table(tmp_path, 60)
    lb = _Loader(given[:-1])
    assert len(lb.cost_blocks_for("d")) > 50                     # the struck floor: GREEN on a partial load
    with pytest.raises(AssertionError, match="I59-USD"):
        assert_load_is_real(lb, "d", table)


def test_cl341_a_published_sentinel_is_red(tmp_path):
    table, given = _table(tmp_path, 3)
    with pytest.raises(AssertionError, match="__error__"):
        assert_load_is_real(_Loader(given, sentinel="__error__"), "d", table)


def test_cl364_a_registry_priced_tie_is_not_bound_but_a_measured_tie_is():
    """A1: a registry-priced block (spread unmeasured) tying the constant is outside the direction check; a
    VENUE-MEASURED block at the constant is inside it and fails it (the P-tie plant of addendum 854)."""
    flat = 0.016
    blocks = {"BTC-USD": {"round_trip": flat, "source": "registry"},
              "SOL-USD": {"round_trip": 0.03, "source": "venue_measurement"},
              "TIE-USD": {"round_trip": flat, "source": "venue_measurement"},
              "UNCOSTED": {"round_trip": None, "reason": "no measurement"}}
    bound = venue_measured_costed(blocks)
    assert {b["round_trip"] for b in bound} == {0.03, flat}       # BTC-USD (registry) and UNCOSTED are not bound
    assert [b for b in bound if not b["round_trip"] > flat] == [blocks["TIE-USD"]]
