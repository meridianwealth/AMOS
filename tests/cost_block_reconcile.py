"""R-F74-4b (F74 / CL-341, RULED by Hussain, ledger addendum 852, "okay. approved"): the ONE assertion that a cost-block
load is real, shared by every test that used to pin a literal "more than 50 blocks" floor.

R-F74-4 (CL-317, addendum 815) struck that floor in `test_cost_block_symbol_namespace` because it fired on a
WORKING loader (the weekly-ruled targeting table held 20 rows, so 48 blocks) and could never see a PARTIAL load.
What the floor stood for is asserted directly, with the same words as there:
  * the loader's own error channel is clear, and none of its failure sentinels is published;
  * at least one block is published (a load of nothing measures nothing);
  * INDEPENDENT of the loader's own reconciliation, every instrument the loader was GIVEN (the targeting table plus
    the fx universe) is published or is a DECLARED clash drop, so a broken loader cannot pass by omitting its
    sentinel.
Stated limit, carried from addendum 852's LEFTOVERS: wrong block CONTENT is not checked here; that is the
cost-coverage gates' job.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SENTINELS = ("__error__", "__fx_error__", "__missing__")


def assert_load_is_real(lb, as_of, table=None) -> dict:
    """Assert `lb.cost_blocks_for(as_of)` is a real, complete load; return the published blocks. `table` is the
    targeting table's path (default: this tree's), a seam for the planted loaders in test_cl341_cl364."""
    err = lb.cost_blocks_error(as_of)
    assert err is None, f"the block loader failed silently at {as_of!r}: {err}"
    blocks = lb.cost_blocks_for(as_of)
    for sentinel in SENTINELS:
        assert sentinel not in blocks, (sentinel, blocks.get(sentinel))
    real = {k: v for k, v in blocks.items() if not k.startswith("__")}
    assert real, f"the loader published no block at {as_of!r}; this measures nothing"
    table = Path(table) if table else REPO / "data" / "prospecting" / "targeting_table.json"
    raw = json.loads(table.read_text(encoding="utf-8"))
    rows = list(raw if isinstance(raw, list) else raw.get("rows", raw.get("table", [])))
    rows += lb._fx_targeting_rows()
    given = {str(r.get("instrument")) for r in rows if r.get("instrument")}
    declared = set((blocks.get("__clash_dropped__") or {}).get("instruments") or ())
    lost = sorted(given - set(real) - declared)
    assert not lost, (f"{len(lost)} targeted instrument(s) the loader was given published no block and are "
                      f"not a declared clash, at {as_of!r}: {lost[:8]}")
    return real


def venue_measured_costed(blocks: dict) -> list:
    """CL-364 (F74), option A1 RULED by Hussain (ledger addendum 854, "yes"): the blocks the cost-DIRECTION test
    binds: costed AND venue-measured. A registry-priced block's spread_bps 0.0 is UNMEASURED, never a zero, so it
    may tie the fee-only constant; its correctness is the cost-registry conformance and coverage tests' to pin."""
    return [b for b in blocks.values() if isinstance(b, dict) and b.get("round_trip") is not None
            and b.get("source") == "venue_measurement"]
