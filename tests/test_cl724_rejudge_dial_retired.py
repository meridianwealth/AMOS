"""F38 / CL-724 - the counterfactual re-judge no longer seeds a class
regime-lag dial, and no longer refuses a cell whose class it could not seed.

CL-135 built the seed because the judge measured and READ the class dial, and
in a pool which worker measured it first was scheduling. CL-719 (ruled option
(A), ledger 37c72257) removed the dial from the judge: `judge_survivor` neither
measures nor reads it. What was left was a seed that loads a series per class
over the WHOLE series (the CL-715 holdout read) every weekly run, for a dial
nothing reads, and a refusal (`DIAL_UNSEEDED`) that withholds a cell's verdict
for an input the judge does not take. research/R-CL724-retire-rejudge-dial-seed.md.

PLANT  test_plant_*  the fault, RED on 6d096d6d.
TWIN   test_twin_*   the same path where the seed was never in the way, GREEN on both.
GUARD  test_guard_*  what keeps the retirement honest: the judge reaches no
                     class dial, through any function of the loop it calls.
                     If it ever does again, the CL-135 race is back and this
                     fails first.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import sys
import types

import pytest

from adaptive_apex.governance import gate_report

REPO = pathlib.Path(__file__).resolve().parents[1]
LOOP = REPO / "scripts" / "loop_background.py"
REJUDGE = REPO / "scripts" / "counterfactual_cost_rejudge.py"
SANDBOX = REPO / "adaptive_apex" / "research" / "loop_sandbox.py"

#: The dial apparatus CL-135 added for the judge's dial, by name.
RETIRED_REJUDGE = ("_seed_class_dials", "_worker_dials", "DIAL_UNSEEDED")
RETIRED_SANDBOX = ("measure_class_dials", "dial_seeded", "install_class_dials",
                   "read_class_dials", "dial_class_key", "loop_dial_statistic",
                   "FILE_READ_DIAL_CLASSES", "scratch_path_for")


def _fresh(name):
    spec = importlib.util.spec_from_file_location(name, REJUDGE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _PW:
    @staticmethod
    def isolation_proof(*a):
        return {"proven": True}

    @staticmethod
    def write_proof(*a):
        return None


def _worker_module(tmp_path, monkeypatch, dials):
    """One worker of the re-judge, real `_one_cell` and its write fence, the
    judge stubbed to a plain verdict."""
    m = _fresh(f"cfr_cl724_{id(tmp_path)}")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(m, "_fence_roots", lambda s: [str(scratch)])
    m._W.clear()
    m._W.update(proven=True, scratch_dir=str(scratch), pw=_PW(), lb=None,
                data_root=str(tmp_path / "live"), live_pool="")
    if dials is not None:
        m._W["dials"] = dials
    m._one_cell_judged = lambda cell: ("judged_fail", {"cell": list(cell)})
    return m


# ---------------------------------------------------------------- plants

def test_plant_a_cell_whose_class_was_never_seeded_is_judged_not_refused(tmp_path, monkeypatch):
    """The fault: a crypto 1h cell with no seeded dial. The judge does not read
    a dial (CL-719), so withholding its verdict for one is a refusal with no
    reason. On 6d096d6d it comes back `dial_unseeded`."""
    m = _worker_module(tmp_path, monkeypatch, dials={})
    cat, row = m._one_cell(("ZZZ-USD.CC", "macd", "1h"))
    assert cat == "judged_fail", row
    assert "DIAL NOT SEEDED" not in json.dumps(row)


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
    loads = []

    def get_bars(spec, interval, fetched_on, refresh):
        loads.append((spec["s"], interval))
        return [(f"2025-01-01T{i:05d}", 100.0 + i % 7) for i in range(640)]
    from adaptive_apex.data_vendors import market_data
    monkeypatch.setattr(market_data, "get_bars", get_bars)
    return repo, lb, loads


def _run(repo, lb, cells, tag):
    """The re-judge's parent, real, over a pool that runs in process."""
    m = _fresh(f"cfr_cl724_run_{id(repo)}_{tag.replace('/', '_')}")
    m.REPO = repo
    m.candidate_cells = lambda cost, eff: list(cells)
    m._universe = lambda: {f"{k}.CC": {"s": k} for k in ("AAA", "BBB", "CCC")}

    class P:
        def __init__(self, n, initializer=None, initargs=()):
            self.i, self.a = initializer, initargs

        def __enter__(self):
            self.i(*self.a)
            return self

        def __exit__(self, *e):
            return False

        def imap(self, fn, todo, chunksize=1):
            return map(fn, list(todo))

    def init(sd, cost, tag, run_on, *rest):
        pathlib.Path(sd, "isolation_100.json").write_text('{"proven": true}', encoding="utf-8")
        m._W.clear()
        m._W.update(proven=True, scratch_dir=sd, pw=_PW, lb=lb, data_root="-", live_pool="-")

    m.Pool, m._init_worker = P, init
    m._one_cell_judged = lambda cell: ("judged_fail", {"cell": list(cell)})
    summary = m.rejudge(20.0, tag, None, "2026-11-16", 2)
    return m, summary


def test_plant_the_weekly_run_loads_no_series_and_writes_no_dial_store(estate):
    """The fault: before any worker exists, the parent loaded the first usable
    instrument of each class, over its whole series, and wrote a dial store,
    for a dial nothing reads. On 6d096d6d the parent loads AAA.CC at 1h and
    the summary carries a `dials` record."""
    repo, lb, loads = estate
    _, s = _run(repo, lb, [("BBB.CC", "e", "1h"), ("CCC.CC", "e", "1d")], "t/seed")
    assert loads == []
    assert "dials" not in s
    assert "dial_unseeded" not in s["tally"]
    assert not list((repo / "artifacts").rglob("bg_regime_dials.json"))
    assert s["tally"]["judged"] == 2


def test_plant_the_dial_apparatus_is_gone_by_name():
    """Retired by identity, not left dead: the re-judge's seed, its worker
    check and its tally key, and the sandbox helpers that only served them."""
    rj = {n.name if hasattr(n, "name") else getattr(n.targets[0], "id", None)
          for n in ast.parse(REJUDGE.read_text(encoding="utf-8")).body
          if isinstance(n, (ast.FunctionDef, ast.Assign))}
    sx = {n.name if hasattr(n, "name") else getattr(n.targets[0], "id", None)
          for n in ast.parse(SANDBOX.read_text(encoding="utf-8")).body
          if isinstance(n, (ast.FunctionDef, ast.Assign))}
    assert not set(RETIRED_REJUDGE) & rj
    assert not set(RETIRED_SANDBOX) & sx
    assert not (REPO / "scripts" / "mc_cl135_dial_seed.py").exists()


# ---------------------------------------------------------------- twins

def test_twin_a_cell_whose_class_was_seeded_is_judged_the_same(tmp_path, monkeypatch):
    """The same worker path for a cell the seed never stood in front of: a
    crypto 1d cell with its class dial held. Judged on both commits."""
    m = _worker_module(tmp_path, monkeypatch, dials={"24-7": 0.0})
    cat, row = m._one_cell(("ZZZ-USD.CC", "macd", "1d"))
    assert (cat, row) == ("judged_fail", {"cell": ["ZZZ-USD.CC", "macd", "1d"]})


# ---------------------------------------------------------------- guard

def _calls(fn):
    out = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            f = n.func
            out.add(f.id if isinstance(f, ast.Name) else getattr(f, "attr", None))
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)                  # a function passed by name
    return out


def test_guard_the_judge_reaches_no_class_dial_through_any_loop_function():
    """CL-719's plant pins `judge_survivor`'s own body. This walks every loop
    function it reaches, transitively, so a helper that measured the dial on
    the judge's behalf would fail here too. The seed's retirement stands on
    exactly this."""
    tree = ast.parse(LOOP.read_text(encoding="utf-8"))
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert "judge_survivor" in fns and "_class_dial_measure" in fns
    seen, todo = set(), ["judge_survivor"]
    while todo:
        name = todo.pop()
        if name in seen or name not in fns:
            continue
        seen.add(name)
        todo.extend(_calls(fns[name]) & set(fns))
    assert len(seen) > 5, sorted(seen)          # the walk reached the judge's helpers
    assert not {"class_dial", "_class_dial_measure"} & seen, sorted(seen)
    src = "\n".join(ast.get_source_segment(LOOP.read_text(encoding="utf-8"), fns[n]) for n in seen)
    assert "DIALS" not in src.replace("bg_regime_dials", "")
