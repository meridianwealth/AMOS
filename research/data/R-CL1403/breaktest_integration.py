"""Break test #1 for F322 (bb3a9cf9), three items the unit plants do not cover.

  1. the REAL allocator end to end: `allocate_attention` on planted patch
     evidence (the live envelope file, read only), its `PatchOrder` into
     `run_tick`, and the saved table read back;
  2. a file I did not write: `creation_universe_sync.attention_order` over
     the saved table's rows, so creation's queue follows the patch index;
  3. varied world sizes: 3 to 40 patches and top_n from 1 to every row.

Each assertion is the claim: the focus leads in focus order; every other
patch follows by its own index (ties by patch id); vol orders rows only
inside a patch; index_value equals the patch's INDEX_VALUE ledger row.

    py -3.14 research/data/R-CL1403/breaktest_integration.py <envelope_phase1.json>

Writes only under a temporary directory. Deterministic: no clock, seeded.
"""
import datetime as dt
import random
import sys
import tempfile
from pathlib import Path

from adaptive_apex.prospecting.attention_index import PatchEvidence
from adaptive_apex.prospecting.budget_governor import BudgetGovernor, Envelope
from adaptive_apex.prospecting.creation_universe_sync import attention_order
from adaptive_apex.prospecting.emission import PatchOrder, run_tick
from adaptive_apex.prospecting.fabric_ledger import FabricEvent, FabricLedger
from adaptive_apex.prospecting.focus_allocator import allocate_attention
from adaptive_apex.prospecting.screening_gate import ScreeningBuckets, ScreenOnTouchGate
from adaptive_apex.prospecting.targeting_table import load as load_table
from adaptive_apex.prospecting.universe_graph import InstrumentNode, UniverseSnapshot

ON = "2026-09-01"
ENVELOPE = sys.argv[1]


class _V:
    bucket, basis, screened_on = "approved", "planted", ON


class _Gate(ScreenOnTouchGate):
    def __init__(self):
        super().__init__(ScreeningBuckets(), {})

    def route(self, instrument, venue, asset_class, *, on):
        return _V()


def _series(step):
    end = dt.date(2026, 9, 1)
    out, p = [], 100.0
    for i in range(300):
        p *= (1 + step) if i % 2 else (1 - step)
        out.append(((end - dt.timedelta(days=299 - i)).isoformat(), p))
    return out


def world(seed, n_patches, top_k, top_n):
    rng = random.Random(seed)
    classes = ["equity", "crypto", "forex", "commodity"]
    nodes, step = [], {}
    for k in range(n_patches):
        cls = classes[k % 4]
        pid = (cls, "global", f"p{k:02d}")
        for j in range(rng.randint(1, 4)):
            inst = f"I{k:02d}{j}"
            nodes.append(InstrumentNode(instrument=inst, venue="v", asset_class=cls,
                                        market=pid[1], segment=pid[2]))
            step[inst] = rng.uniform(0.001, 0.08)
    snap = UniverseSnapshot(version="u", taken_on=ON, all_nodes=tuple(nodes))
    with tempfile.TemporaryDirectory() as tmp:
        ledger = FabricLedger(Path(tmp) / "ledger.jsonl")
        holder = {}

        def allocator(readings, led):
            pids = sorted({n.patch_id for n, _, _ in readings})
            ev = [PatchEvidence(patch_id=p, looks=rng.randint(1, 30),
                                finds=float(rng.randint(0, 6)),
                                spend=float(rng.randint(1, 30)),
                                trials_in_cluster=rng.randint(0, 40))
                  for p in pids]
            res = allocate_attention(evidence=ev, governor=BudgetGovernor(Envelope.load(ENVELOPE)),
                                     spend_so_far={}, ledger=led, on=ON, tick_id=f"t{seed}",
                                     top_k=top_k, rotation_seed=seed)
            holder["res"] = res
            return PatchOrder.from_allocation(res)

        run_tick(snapshot=snap, gate=_Gate(), ledger=ledger,
                 provider=lambda n: _series(step[n.instrument]), on=ON,
                 table_path=Path(tmp) / "t.json", top_n=top_n, allocator=allocator)
        rows = load_table(Path(tmp) / "t.json").rows
        idx_rows = {e.patch_id: e.expected_value for e in FabricLedger.read_all(ledger.path)
                    if e.event is FabricEvent.INDEX_VALUE}
    res = holder["res"]
    order = res.cut_order()
    want = list(res.focus) + sorted((p for p in res.index_values if p not in res.focus),
                                    key=lambda p: (-res.index_values[p], p))
    assert list(order) == want
    rank = {p: i for i, p in enumerate(order)}
    pos = [rank[r.patch_id] for r in rows]
    assert pos == sorted(pos), "patch order broken in the table"
    for r in rows:
        assert abs(r.index_value - idx_rows[r.patch_id]) < 1e-12, "index_value is not the ledger index"
    for a, b in zip(rows, rows[1:]):
        if a.patch_id == b.patch_id:
            assert step[a.instrument] >= step[b.instrument] - 1e-12, "vol order inside a patch"
    cells = [{"symbol": f"{r.instrument}.X"} for r in reversed(rows)]
    ordered, n_front = attention_order(cells, [{"instrument": r.instrument,
                                                "index_value": r.index_value} for r in rows])
    assert n_front == len(rows)
    patch_of = {r.instrument: r.patch_id for r in rows}
    got = [rank[patch_of[c["symbol"].split(".")[0]]] for c in ordered]
    assert got == sorted(got), "creation's attention order breaks the patch index order"
    return len(rows), len(order)


n = 0
for seed in range(40):
    rng = random.Random(1000 + seed)
    n_patches = rng.randint(3, 40)
    top_k = rng.randint(1, max(1, n_patches // 2))
    top_n = rng.randint(1, 4 * n_patches)
    rows, patches = world(seed, n_patches, top_k, top_n)
    n += 1
print(f"OK: {n} worlds (3 to 40 patches, top_k 1 to n/2, top_n 1 to 4n), every claim held")
