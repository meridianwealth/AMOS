"""F117 / CL-414 and CL-419: the loop-learning stage census and its three
sibling store censuses.

CL-414: the censuses skip every file in an excluded data folder, so the live
receipt chain (`data/receipts/chain.jsonl`, classed a live store by
`governance/live_stores.py` since CL-404) is in none of the four nightly
store censuses. The plant: a live store in a fixture folder is walked by all
four. The twin: a fixture file in the same folder, a cache ledger and a gate
plant stay out of all four.

CL-419: `derive` credits a store to a loop's learning reads when ANY
non-observer module in its closure spells the store's path, so a governance
table that only names stores makes a loop read as learning. The plant: a
governance module naming another loop's store is not a learning read. The
twin: the same module under a learning layer still is.

Research: research/R-F117-stage-census-receipts.md.
"""

from __future__ import annotations

import pathlib

from adaptive_apex.governance import live_stores
from adaptive_apex.health import loop_stages as ls
from adaptive_apex.health import row_integrity, store_invariants, store_liveness

CHAIN = "data/receipts/chain.jsonl"


def _data_world(root: pathlib.Path) -> pathlib.Path:
    rows = '{"seq": 1, "kind": "fill"}\n{"seq": 2, "kind": "lesson"}\n'
    for rel, body in ((CHAIN, rows),
                      ("data/receipts/fixture_plant.jsonl", rows),
                      ("data/cache/vintages/X_daily.jsonl", rows),
                      ("data/plants/world.jsonl", rows),
                      ("data/tester/registry.jsonl", rows)):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return root


def _in_each_census(root: pathlib.Path, rel: str) -> dict:
    folder, name = rel.split("/")[1], rel.split("/")[-1]
    return {
        "loop_stages": rel in ls.discover_stores(str(root)).get(name, []),
        "store_liveness": any(rel in k for k in store_liveness.stores(str(root))),
        "row_integrity": rel in row_integrity.row_stores(str(root)),
        "store_invariants": rel in store_invariants._stores(str(root)),
        "_folder": folder,
    }


def test_premise_the_chain_is_a_live_store_in_a_fixture_folder():
    assert "receipts" in ls.EXCLUDED_DATA_DIRS
    assert "receipts" in live_stores.FIXTURE_DIRS
    assert live_stores.leaves_git(CHAIN)
    assert not live_stores.leaves_git("data/receipts/fixture_plant.jsonl")


def test_cl414_plant_a_live_store_in_a_fixture_folder_is_in_every_census(tmp_path):
    seen = _in_each_census(_data_world(tmp_path), CHAIN)
    missing = [k for k, v in seen.items() if not k.startswith("_") and not v]
    assert not missing, f"the live receipt chain is outside: {missing}"


def test_cl414_twin_fixtures_caches_and_plants_stay_out_of_every_census(tmp_path):
    root = _data_world(tmp_path)
    for rel in ("data/receipts/fixture_plant.jsonl", "data/cache/vintages/X_daily.jsonl",
                "data/plants/world.jsonl"):
        seen = _in_each_census(root, rel)
        inside = [k for k, v in seen.items() if not k.startswith("_") and v]
        assert not inside, f"{rel} entered: {inside}"
    # a loop's own folder is walked exactly as before
    assert _in_each_census(root, "data/tester/registry.jsonl")["row_integrity"]


def _loop_world(tmp_path, monkeypatch, table_layer: str):
    """Two loops. beta's entry imports a module under `table_layer` that only
    TABULATES alpha's store; beta itself reads nothing of alpha's."""
    for d in ("scripts", "data/alpha", "data/beta",
              f"adaptive_apex/{table_layer}"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    (tmp_path / "adaptive_apex" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / table_layer / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "adaptive_apex" / table_layer / "table.py").write_text(
        'TABLE = {\n'
        '    "data/alpha/passes.jsonl": ("D", "the creation passes"),\n'
        '    "data/beta/ledger.jsonl": ("D", "the tester ledger"),\n'
        '}\n', encoding="utf-8")
    (tmp_path / "scripts" / "loop_alpha.py").write_text(
        'R = None\n'
        'P = R / "data" / "alpha" / "progress.jsonl"\n'
        'T = R / "data" / "alpha" / "passes.jsonl"\n', encoding="utf-8")
    (tmp_path / "scripts" / "loop_beta.py").write_text(
        f'from adaptive_apex.{table_layer} import table\n'
        'R = None\n'
        'P = R / "data" / "beta" / "progress.jsonl"\n'
        'L = R / "data" / "beta" / "ledger.jsonl"\n', encoding="utf-8")
    for rel in ("data/alpha/progress.jsonl", "data/alpha/passes.jsonl",
                "data/beta/progress.jsonl", "data/beta/ledger.jsonl"):
        (tmp_path / rel).write_text('{"n": 1}\n', encoding="utf-8")
    monkeypatch.setattr(ls, "LOOPS", {
        "alpha": {"entries": ("scripts/loop_alpha.py",), "owns": ("data/alpha",),
                  "progress": "data/alpha/progress.jsonl", "component": (32, "A")},
        "beta": {"entries": ("scripts/loop_beta.py",), "owns": ("data/beta",),
                 "progress": "data/beta/progress.jsonl", "component": (38, "B")},
    })
    return tmp_path


def test_cl419_plant_a_governance_table_is_not_a_learning_read(tmp_path, monkeypatch):
    d = ls.derive(str(_loop_world(tmp_path, monkeypatch, "governance")))
    assert "alpha" not in d["beta"]["reads_learning"], d["beta"]["reads_learning"]
    # listed apart, never dropped silently
    assert "data/alpha/passes.jsonl" in d["beta"]["reads_observer"].get("alpha", {})


def test_cl419_twin_the_same_module_in_a_learning_layer_is_still_a_read(tmp_path, monkeypatch):
    d = ls.derive(str(_loop_world(tmp_path, monkeypatch, "research")))
    assert "data/alpha/passes.jsonl" in d["beta"]["reads_learning"].get("alpha", {})
