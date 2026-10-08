"""CL-159 — the cluster tool counts OPEN rows as work, and enforces its tier gate.

Before: every display printed `len(c.rows)`, so `F21-GOVERNANCE-TOOLING` read
"7 fault rows" with six folded; `waves()` counted a folded row's modules and a
DONE cluster's surface as contention; and `TIER_GATE`, declared with "This is
the gate", was read by nothing. Each test plants the defect's world on a
synthetic map, so none depends on what the live register says today.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools import fold_clusters as FC  # noqa: E402

C = FC.Cluster


def _world(monkeypatch, clusters, live, mods):
    """Swap in a synthetic map: `live` the open row ids, `mods` row -> module."""
    monkeypatch.setattr(FC, "CLUSTERS", tuple(clusters))
    monkeypatch.setattr(FC, "open_rows", lambda: set(live))

    def row_modules(c, open_only=False):
        rows = [r for r in c.rows if (r in live or not open_only)]
        return {mods[r] for r in rows if r in mods}

    monkeypatch.setattr(FC, "row_modules", row_modules)


def test_open_and_folded_rows_partition_the_map():
    c = C("F9", "m", ("1", "2", "3"), (), 1)
    assert FC.open_in(c, {"2"}) == ("2",)
    assert FC.folded_in(c, {"2"}) == ("1", "3")
    assert FC.rows_label(c, {"2"}) == "1 of 3 rows open"
    assert FC.rows_label(c, {"1", "2", "3"}) == "3 rows"


def test_a_folded_rows_module_is_not_contention(monkeypatch):
    # F27's real shape: its folded row named id_registry.py, which held F46
    # out of wave 1 though no open F27 row touches it.
    a = C("A", "m", ("1", "2"), (), 1)
    b = C("B", "m", ("3",), (), 2)
    _world(monkeypatch, [a, b], live={"2", "3"},
           mods={"1": "shared.py", "2": "a.py", "3": "shared.py"})
    assert [[c.key for c in w] for w in FC.waves()] == [["A", "B"]]


def test_a_done_cluster_neither_runs_nor_steers(monkeypatch):
    done = C("D", "m", ("1",), ("x.py",), 1)
    p = C("P", "m", ("2",), ("x.py",), 1)
    _world(monkeypatch, [done, p], live={"2"}, mods={})
    assert [[c.key for c in w] for w in FC.waves()] == [["P"]]
    assert FC.conflicts() == {}


def test_the_tier_gate_holds_tier_three_back(monkeypatch):
    t1 = C("T1", "m", ("1",), ("a.py",), 1)
    t1b = C("T1B", "m", ("2",), ("a.py",), 1)      # forces a second tier-1 wave
    t3 = C("T3", "m", ("3",), ("z.py",), 3)        # conflicts with nothing
    _world(monkeypatch, [t1, t1b, t3], live={"1", "2", "3"}, mods={})
    gated = [[c.key for c in w] for w in FC.waves()]
    assert gated == [["T1"], ["T1B"], ["T3"]]
    # the plant: without the gate a free file claim puts tier 3 in wave 1,
    # which is what the live listing did on 2026-10-08
    ungated = [[c.key for c in w] for w in FC.waves(gate_tiers=False)]
    assert "T3" in ungated[0]


def test_an_alone_tier_one_cluster_still_precedes_tier_three(monkeypatch):
    solo = C("S", "m", ("1",), ("s.py",), 1, alone=True)
    t3 = C("T3", "m", ("2",), ("z.py",), 3)
    _world(monkeypatch, [solo, t3], live={"1", "2"}, mods={})
    assert [[c.key for c in w] for w in FC.waves()] == [["S"], ["T3"]]


def test_the_cluster_view_names_what_is_already_folded(monkeypatch, capsys):
    c = C("F27-X", "m", ("117", "159"), (), 1)
    _world(monkeypatch, [c], live={"159"}, mods={})
    FC.main(["--cluster", "F27-X"])
    out = capsys.readouterr().out
    assert "1 of 2 rows open" in out
    assert "ALREADY FOLDED" in out and "CL-117" in out
    assert "OPEN — the work: CL-159" in out


def test_the_waves_view_counts_open_rows(monkeypatch, capsys):
    c = C("F21-X", "m", tuple(str(i) for i in range(1, 8)), (), 1)
    _world(monkeypatch, [c], live={"7"}, mods={})
    FC.main(["--waves"])
    out = capsys.readouterr().out
    assert "1 of 7 rows open" in out and "1 open fault row(s)" in out


def test_the_status_block_no_longer_carries_a_literal_test_list():
    src = (REPO / "tools" / "fold_clusters.py").read_text(encoding="utf-8")
    body = src[src.index("if args.status:"):src.index("if args.protocol:")]
    assert "known_failures" in body and "KF.verify()" in body
    assert "test_the_fault_log_parses_as_an_issuance_site" not in body


def test_the_generated_kickoff_carries_open_rows_and_no_stale_numbers(
        monkeypatch):
    from tools import gen_build_orders as G
    c = C("F27-X", "mech", ("117", "159"), (), 1)
    monkeypatch.setattr(G, "LIVE", {"159"})
    monkeypatch.setattr(G, "DONE", set())
    text = G.block(1, c)
    assert "1 of 2 rows open" in text
    assert "Already folded, not this window's work:** CL-117" in text
    assert "609, 610, 611" not in text
    assert "tools/known_failures.py" in text
