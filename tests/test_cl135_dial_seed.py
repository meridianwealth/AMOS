"""F38 / CL-135 - the counterfactual re-judge's regime-lag dial is measured
before the pool starts, never by whichever worker's cell arrives first.

The re-judge (`scripts/counterfactual_cost_rejudge.py`) runs the creation
loop's judge in a pool of workers that share one scratch dial store. The
loop's `_class_dial_measure` measures a class's dial on the first series it is
handed and keeps it, so in a pool the dial was a race: the instrument it was
measured on was chosen by scheduling. The repair (research/R-CL135-rejudge-
dial-race.md) measures every dial the cells need in the parent, on an
instrument chosen from the sorted universe, and refuses any cell whose dial
was not seeded.

PLANT  test_plant_*  the fault, RED on 36f92422.
TWIN   test_twin_*   the same path where no race is possible, GREEN on both.

The judging is stubbed and every other part of the driver is real: `_rejudge_in`,
`_seed_class_dials`, `_init_worker`'s dial check (`_worker_dials`), `_one_cell`
and its write fence. The stub judge does what `_class_dial_measure` does: it
reads the store, measures on its own cell's series if the class is absent, and
writes it back.
"""

from __future__ import annotations

import importlib.util
import json
import math
import pathlib
import random
import sys
import types

import pytest

from adaptive_apex.governance import gate_report
from adaptive_apex.research import loop_sandbox as sb

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _walk(seed, n=640, block=40):
    """A seeded regime-switching walk: calm and volatile blocks, so the
    regime labeller has transitions to call."""
    rng = random.Random(seed)
    p, out = 100.0 + seed, []
    for i in range(n):
        p *= math.exp(rng.gauss(0, 0.04 if (i // block) % 2 else 0.004))
        out.append((f"2025-01-01T{i:05d}", p))
    return out


SERIES = {"AAA": _walk(1), "BBB": _walk(2), "CCC": _walk(3)}
#: The planted statistic: the dial differs by instrument, which is the day the
#: race goes live (today every measured dial is 0.0, CL-03).
PLANTED_DIAL = {"AAA": 0.0, "BBB": 3.0, "CCC": 5.0}


def _which(series):
    return next(k for k, s in SERIES.items() if s[0][1] == series[0][1])


def _planted_statistic(series):
    return types.SimpleNamespace(median_lag=PLANTED_DIAL[_which(series)],
                                 transitions=10, unresolved=0)


@pytest.fixture
def estate(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setattr(gate_report, "REPO", repo)
    monkeypatch.setattr(gate_report, "ARTIFACTS", repo / "artifacts")
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    monkeypatch.setattr(gate_report, "FOLDER_RENAME_DELAYS_S", (0.0, 0.0, 0.0))
    lb = types.SimpleNamespace(
        EFFECTS={}, REPO=repo,
        DIALS=repo / "data" / "loop_state" / "bg_regime_dials.json")
    monkeypatch.setitem(sys.modules, "loop_background", lb)
    from adaptive_apex.data_vendors import market_data
    monkeypatch.setattr(market_data, "get_bars",
                        lambda spec, interval, fetched_on, refresh: SERIES[spec["s"]])
    monkeypatch.setattr(sb, "loop_dial_statistic", _planted_statistic, raising=False)
    return repo, lb


class _PW:
    @staticmethod
    def isolation_proof(*a):
        return {"proven": True}

    @staticmethod
    def write_proof(*a):
        return None


def _driver(repo, lb, cells, order):
    """The re-judge module, fresh, with a pool that RUNS the cells in `order`
    (a permutation of their indices) and hands the results back in the cells'
    order, as `imap` does."""
    spec = importlib.util.spec_from_file_location(
        f"cfr_cl135_{id(repo)}_{''.join(map(str, order))}",
        REPO / "scripts" / "counterfactual_cost_rejudge.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.REPO = repo
    m.candidate_cells = lambda cost, eff: list(cells)
    m._universe = lambda: {f"{k}.CC": {"s": k} for k in SERIES}

    class P:
        def __init__(self, n, initializer=None, initargs=()):
            self.i, self.a = initializer, initargs

        def __enter__(self):
            self.i(*self.a)
            return self

        def __exit__(self, *e):
            return False

        def imap(self, fn, todo, chunksize=1):
            todo = list(todo)
            done = {j: fn(todo[j]) for j in order}
            for j in range(len(todo)):
                yield done[j]

    def init(sd, cost, tag, run_on, dials=None):
        pathlib.Path(sd, "isolation_100.json").write_text('{"proven": true}', encoding="utf-8")
        m._W.clear()
        m._W.update(proven=True, scratch_dir=sd, pw=_PW, lb=lb, data_root="-", live_pool="-",
                    store=pathlib.Path(sd) / "loop_state" / "bg_regime_dials.json")
        worker_dials = getattr(m, "_worker_dials", None)
        if worker_dials is not None:
            m._W["dials"] = worker_dials(m._W["store"], dials)

    def judged(cell):
        """`_class_dial_measure`, on the scratch store: read, measure on THIS
        cell's series if the class is absent, write back."""
        store = m._W["store"]
        dials = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}
        key = sb.dial_class_key(cell[0], cell[2]) if hasattr(sb, "dial_class_key") else \
            ("24-7" if cell[2] == "1d" else f"24-7@{cell[2]}")
        if key not in dials:
            dials[key] = _planted_statistic(SERIES[cell[0].split(".")[0]]).median_lag
            store.parent.mkdir(parents=True, exist_ok=True)
            store.write_text(json.dumps(dials, indent=1), encoding="utf-8")
        return "judged_fail", {"cell": list(cell), "dial": dials[key]}

    m.Pool, m._init_worker, m._one_cell_judged = P, init, judged
    return m


def _run(repo, lb, cells, order, tag):
    m = _driver(repo, lb, cells, order)
    summary = m.rejudge(20.0, tag, None, "2026-11-13", 2)
    rows = (repo / "artifacts" / "counterfactual" / tag / "rows.jsonl").read_text(encoding="utf-8")
    return summary, [json.loads(l) for l in rows.splitlines() if l.strip()]


# ---------------------------------------------------------------- plants

def test_plant_the_dial_a_cell_is_judged_against_does_not_depend_on_which_cell_runs_first(estate):
    """The fault: run the same cells twice, once in each order. On 36f92422
    the first run measures the 1h dial on BBB (3.0) and the second on CCC
    (5.0), so identical runs judge against different dials."""
    repo, lb = estate
    cells = [("BBB.CC", "e", "1h"), ("CCC.CC", "e", "1h")]
    _, fwd = _run(repo, lb, cells, (0, 1), "t/fwd")
    _, rev = _run(repo, lb, cells, (1, 0), "t/rev")
    assert [r.get("dial") for r in fwd] == [r.get("dial") for r in rev]
    assert {r.get("dial") for r in fwd} == {0.0}      # AAA: first of the sorted universe


def test_plant_the_dial_does_not_depend_on_which_cells_a_cost_point_judges(estate):
    """The weekly curve judges a different candidate set at each cost. A dial
    chosen from the cells would move with the cost; it must not."""
    repo, lb = estate
    _, wide = _run(repo, lb, [("BBB.CC", "e", "4h"), ("CCC.CC", "e", "4h")], (0, 1), "t/wide")
    _, narrow = _run(repo, lb, [("CCC.CC", "e", "4h")], (0,), "t/narrow")
    assert {r.get("dial") for r in wide} == {r.get("dial") for r in narrow} == {0.0}


def test_plant_the_summary_names_the_instrument_each_dial_was_measured_on(estate):
    repo, lb = estate
    s, _ = _run(repo, lb, [("CCC.CC", "e", "1h"), ("BBB.CC", "e", "1d")], (0, 1), "t/basis")
    d = s["dials"]
    assert d["dials"] == {"24-7": 0.0, "24-7@1h": 0.0}
    assert d["basis"]["24-7@1h"]["instrument"] == "AAA.CC"
    assert d["basis"]["24-7"]["bars"] == len(SERIES["AAA"])
    assert d["unseeded"] == {} and d["fence"] == {"hermetic": True}
    assert d["store_held_at_end"] is True


def test_plant_a_worker_without_the_seed_judges_no_cell_that_needs_a_dial(estate):
    """Fail closed: a worker whose store does not hold the parent's seed
    must not measure a dial of its own."""
    repo, lb = estate
    m = _driver(repo, lb, [], (0,))
    m._W.clear()
    m._W.update(proven=True, dials={})
    cat, row = m._one_cell(("BBB.CC", "e", "1h"))
    assert cat == m.DIAL_UNSEEDED and "DIAL NOT SEEDED" in row["error"]
    assert m._worker_dials(repo / "absent.json", {"24-7@1h": 0.0}) == {}


def test_plant_a_class_with_no_usable_series_is_left_unseeded_not_guessed():
    short = {"AAA.CC": SERIES["AAA"][:100]}
    out = sb.measure_class_dials([("AAA.CC", "e", "1h")], list(short),
                                 lambda s, iv: short[s], min_bars=504)
    assert out["dials"] == {} and "24-7@1h" in out["unseeded"]
    assert not sb.dial_seeded("AAA.CC", "1h", out["dials"])


# ---------------------------------------------------------------- twins

def test_twin_one_instrument_per_class_judges_the_same_dial_in_either_order(estate):
    """The same path where no race is possible: every cell of the class is
    on one instrument, so either order measures it on that instrument."""
    repo, lb = estate
    cells = [("AAA.CC", "e", "1h"), ("AAA.CC", "f", "1h")]
    _, fwd = _run(repo, lb, cells, (0, 1), "t/tfwd")
    _, rev = _run(repo, lb, cells, (1, 0), "t/trev")
    assert [r["dial"] for r in fwd] == [r["dial"] for r in rev] == [0.0, 0.0]


# ---------------------------------------------------------------- the loop

def test_the_class_key_is_the_loops_own_two_lines():
    """CL-719 (ruled option (A), ledger 37c72257) RETIRED the class dial from the
    judge: `judge_survivor` no longer computes the key or calls `class_dial`, so
    the loop has no key lines left to pin. ~~the loop's two key lines are in its
    source~~ struck 2026-11-16. What stays pinned is the helper's mapping, which
    the harness still seeds with until its own retirement row lands."""
    assert not [ln for ln in LOOP_SRC.splitlines() if ln.strip().startswith("dial = class_dial(")]
    assert "regime_consumer=None, lag_reason=REGIME_LAG_SCOPE_REASON" in LOOP_SRC
    assert [sb.dial_class_key(*c) for c in (("X.CC", "1d"), ("X.CC", "4h"), ("Y.FOREX", "1d"),
                                            ("SPY", "1d"), ("SPY", "15m"))] == \
        ["24-7", "24-7@4h", "24-5", "session", "session@15m"]


def test_the_loop_reads_a_kept_dial_without_writing_and_reads_session_from_the_file():
    """Two facts the seed relies on: a worker that finds its class in the
    store returns before any write, and only the bare `session` key is
    read from the ruled file."""
    body = LOOP_SRC.replace("\r\n", "\n").split("def _class_dial_measure")[1].split("\ndef ")[0]
    assert body.index("if cls in dials:\n        return dials[cls]") < body.index("_dr.write_text(DIALS")
    assert 'if cls == "session":' in body and "regime_lag_dial.json" in body
    assert sb.FILE_READ_DIAL_CLASSES == ("session",)


def test_the_seed_measures_with_the_loops_own_function(tmp_path):
    """Parity on the shipped path: the loop's `_class_dial_measure`, on a
    redirected copy of its stores, records the same median, transitions and
    unresolved count as `loop_dial_statistic` on the same series. The median
    alone would be 0.0 on both (CL-03), so the counts carry the check."""
    import scripts.loop_background as lb
    before = dict(vars(lb))
    try:
        sb.redirect_loop_paths(lb, tmp_path / "scratch")
        series = SERIES["BBB"]
        got = lb._class_dial_measure("24-7@1h", series, "2026-11-13", set())
        m = sb.loop_dial_statistic(series)
        assert got == m.median_lag
        from adaptive_apex.research.trial_registry import read
        row = next(t for t in read(lb.POOL) if t.trial_id.startswith("ESTIMATOR-CONFIG-24-7@1H"))
        assert row.result_summary == (f"24-7@1h dial = {m.median_lag} bars median "
                                      f"({m.unresolved} unresolved of {m.transitions})")
        assert m.transitions > 0
        assert sb.read_class_dials(lb.DIALS) == {"24-7@1h": m.median_lag}
    finally:
        for k, v in before.items():
            setattr(lb, k, v)


def test_install_writes_a_per_worker_store_once_and_never_the_live_one(tmp_path):
    repo = tmp_path / "repo"
    mod = types.SimpleNamespace(REPO=repo, DIALS=repo / "data" / "loop_state" / "bg_regime_dials.json")
    with pytest.raises(ValueError):
        sb.install_class_dials(mod, {"24-7": 0.0})
    mod.DIALS = tmp_path / "w1" / "loop_state" / "bg_regime_dials.json"
    assert sb.install_class_dials(mod, {"24-7": 0.0})["wrote"] is True
    again = sb.install_class_dials(mod, {"24-7": 0.0})
    assert again["wrote"] is False and again["held"] is True
    assert sb.scratch_path_for(types.SimpleNamespace(
        REPO=repo, DIALS=repo / "data" / "loop_state" / "bg_regime_dials.json"),
        "DIALS", tmp_path / "s") == tmp_path / "s" / "loop_state" / "bg_regime_dials.json"


# ---------------------------------------------------------------- the gate

def test_the_gate_declares_r24_and_its_record_is_green_with_every_plant_red():
    import ast
    tree = ast.parse((REPO / "scripts" / "mc_cl135_dial_seed.py").read_text(encoding="utf-8"))
    decl = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(getattr(t, "id", "") == "R24" for t in n.targets))
    assert decl["red"] and decl["green"] and decl["same_path"]
    assert decl["seeds"]["fixed"] and decl["seeds"]["fresh"]
    rec = json.loads((REPO / "artifacts" / "mc_cl135_dial_seed.json").read_text(encoding="utf-8"))
    assert rec["verdict"] == "GREEN"
    assert rec["plants_must_be_red"] == {p: "RED" for p in
                                         ("no-seed", "from-cells", "per-worker", "no-refusal")}
    shipped = [r for r in rec["runs"] if r["plant"] is None]
    assert len(shipped) == 3 and all(r["green"] and r["worlds"] >= 60 for r in shipped)
