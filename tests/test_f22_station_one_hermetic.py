"""CL-215 (F22 `HARNESS-HYGIENE`, 2026-10-13): station 1 under a planted
harness — the context is per ESTATE, a never-observed row can be voided, and
the no-op gate drives each loop version inside its own world, fenced.

The fault: `scripts/mc_loop_stage_noop.py` re-pointed the loop module's own
paths by hand, but station 1 (`research/creation_gate.py`) resolves its park
ledger against the working directory, so eight synthetic cells
(`SHORT0..3-USD.CC`, `STALE0..3-USD.CC`) reached the LIVE park store and sat in
two open items' opportunity cost. And station 1 cached ONE context per run
date, so the gate's before and after shared it: `variants_spent` read 0 and 16
on an unchanged source. Research and measurements:
`research/R-F22-cl215-station-one-hermetic.md`.
"""

from __future__ import annotations

import ast
import json
import os
import pathlib
import shutil

import pytest

from adaptive_apex.research import creation_gate as cg
from adaptive_apex.research import data_gaps as gaps

REPO = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = ("config/data_gate_checks.yaml", "config/outlier_policy.yaml",
           "config/series_records.yaml")


def _estate(root: pathlib.Path) -> pathlib.Path:
    for rel in CONFIGS:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, root / rel)
    (root / "data" / "loop_state").mkdir(parents=True, exist_ok=True)
    return root


@pytest.fixture(autouse=True)
def _fresh_cache():
    cg._CTX.clear()
    yield
    cg._CTX.clear()


def _park(cell: str, run_on: str = "2026-10-13") -> gaps.Park:
    return gaps.Park(cell=cell, instrument=cell.split("@")[0], interval="1d",
                     family=None, check="history_floor", gap="HISTORY",
                     kind=gaps.MORE_HISTORY, measured="300 bars < 504",
                     shortfall=204.0, shortfall_unit="bars", route={},
                     run_on=run_on)


# ------------------------------------------------ the context is per estate
def test_two_roots_on_one_run_date_get_two_contexts_and_two_ledgers(tmp_path):
    a, b = _estate(tmp_path / "a"), _estate(tmp_path / "b")
    ca = cg.context("2026-10-13", str(a))
    cb = cg.context("2026-10-13", str(b))
    assert ca is not cb
    assert pathlib.Path(ca.ledger.path).resolve().parent.parent.parent == a.resolve()
    assert pathlib.Path(cb.ledger.path).resolve().parent.parent.parent == b.resolve()


def test_a_tried_cell_in_one_estate_is_not_tried_in_another(tmp_path):
    """The measured defect: the after-version inherited the before-version's
    `tried` set and read `variants_spent` 16 where the before read 0."""
    a, b = _estate(tmp_path / "a"), _estate(tmp_path / "b")
    cg.context("2026-10-13", str(a)).note_tried("X-USD.CC", "breakout", "1d")
    cb = cg.context("2026-10-13", str(b))
    assert cb.spent.get("X-USD.CC", 0) == 0
    assert ("X-USD.CC", "breakout", "1d") not in cb.tried


def test_the_same_estate_spelled_two_ways_is_one_context(tmp_path, monkeypatch):
    """Production calls station 1 with '.' and with the absolute REPO in one
    sweep (`park_aux` passes `root=str(REPO)`); with the daemon's working
    directory at the repo those are ONE estate and must share one context."""
    a = _estate(tmp_path / "a")
    monkeypatch.chdir(a)
    assert cg.context("2026-10-13", ".") is cg.context("2026-10-13", str(a))


def test_a_park_lands_in_the_estate_named_and_nowhere_else(tmp_path):
    a, b = _estate(tmp_path / "a"), _estate(tmp_path / "b")
    cg.context("2026-10-13", str(a))
    cg.park_history(run_on="2026-10-13", iv_key="X-USD.CC@1d@eodhd",
                    symbol="X-USD.CC", interval="1d", have=300, need=504,
                    root=str(b))
    assert (b / gaps.PARK_STORE).exists()
    assert not (a / gaps.PARK_STORE).exists()


def test_refresh_reads_the_context_of_the_root_it_is_given(tmp_path):
    a, b = _estate(tmp_path / "a"), _estate(tmp_path / "b")
    cg.park_history(run_on="2026-10-13", iv_key="X-USD.CC@1d@eodhd",
                    symbol="X-USD.CC", interval="1d", have=300, need=504,
                    root=str(b))
    assert cg.refresh_gaps("2026-10-13", root=str(a)) is None
    state = cg.refresh_gaps("2026-10-13", root=str(b))
    assert state["kinds"][gaps.MORE_HISTORY]["cells_parked"] == 1
    assert (b / gaps.GAP_STATE).exists() and not (a / gaps.GAP_STATE).exists()


# ------------------------------------------------------- VOID, append-only
def test_void_appends_a_row_with_its_reason_and_keeps_the_parked_row(tmp_path):
    path = str(tmp_path / "parked.jsonl")
    led = gaps.Ledger(path)
    assert led.park(_park("SHORT0-USD.CC@1d@eodhd"))
    assert led.void(cell="SHORT0-USD.CC@1d@eodhd", check="history_floor",
                    run_on="2026-10-13", reason="planted by a harness")
    rows = [json.loads(x) for x in open(path, encoding="utf-8")]
    assert [r["state"] for r in rows] == [gaps.PARKED, gaps.VOID]
    assert rows[1]["void_reason"] == "planted by a harness"
    assert gaps.current(path)[("SHORT0-USD.CC@1d@eodhd", "history_floor")]["state"] == gaps.VOID


def test_a_voided_cell_leaves_its_open_item(tmp_path):
    path = str(tmp_path / "parked.jsonl")
    led = gaps.Ledger(path)
    led.park(_park("SHORT0-USD.CC@1d@eodhd"))
    led.park(_park("REAL-USD.CC@1d@eodhd"))
    led.void(cell="SHORT0-USD.CC@1d@eodhd", check="history_floor",
             run_on="2026-10-13", reason="planted")
    state = gaps.fold(parks=gaps.current(path), items={}, as_of="2026-10-13")
    assert state["kinds"][gaps.MORE_HISTORY]["cells_parked"] == 1


def test_void_needs_a_reason_and_is_idempotent(tmp_path):
    path = str(tmp_path / "parked.jsonl")
    led = gaps.Ledger(path)
    led.park(_park("SHORT0-USD.CC@1d@eodhd"))
    with pytest.raises(ValueError):
        led.void(cell="SHORT0-USD.CC@1d@eodhd", check="history_floor",
                 run_on="2026-10-13", reason="  ")
    assert led.void(cell="SHORT0-USD.CC@1d@eodhd", check="history_floor",
                    run_on="2026-10-13", reason="planted")
    assert not led.void(cell="SHORT0-USD.CC@1d@eodhd", check="history_floor",
                        run_on="2026-10-13", reason="planted")
    assert not led.void(cell="ABSENT@1d@eodhd", check="history_floor",
                        run_on="2026-10-13", reason="planted")
    assert sum(1 for _ in open(path, encoding="utf-8")) == 2


# ------------------------------------------- the no-op gate's drive, fenced
GATE = REPO / "scripts" / "mc_loop_stage_noop.py"


def _drive_source() -> str:
    tree = ast.parse(GATE.read_text(encoding="utf-8"))
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "drive")
    return ast.get_source_segment(GATE.read_text(encoding="utf-8"), fn)


def test_the_drive_enters_its_world_and_arms_the_fence_before_main():
    src = _drive_source()
    assert src.index("os.chdir(root)") < src.index("mod.main()")
    assert src.index("write_fence.arm([root])") < src.index("mod.main()")
    assert src.index("_trace_arm()") < src.index("mod.main()")
    # ...and leaves it whatever main() does.
    fin = src.index("finally:")
    assert src.index("write_fence.disarm()", fin) and src.index("os.chdir(cwd)", fin)


def test_the_world_reads_its_inputs_from_head_never_a_live_store():
    src = GATE.read_text(encoding="utf-8")
    tree = ast.parse(src)
    inputs = next(ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n, ast.Assign)
                  and getattr(n.targets[0], "id", "") == "COMMITTED_INPUTS")
    assert inputs and all(p.startswith("config/") for p in inputs)
    assert '"git", "show", f"HEAD:{rel}"' in src


def test_the_hermetic_plants_are_declared_red():
    tree = ast.parse(GATE.read_text(encoding="utf-8"))
    r24 = next(ast.literal_eval(n.value) for n in tree.body
               if isinstance(n, ast.Assign)
               and getattr(n.targets[0], "id", "") == "R24")
    assert {"--plant-live-write", "--plant-live-read"} <= set(r24["red"])


# --------------------------- every harness that reaches station 1 is fenced
#: Calls that reach station 1 on a loaded creation-loop module. A harness
#: that makes one must either FENCE it (the write fence armed in the same
#: file) or SHIM station 1 (replace the module's `_cg`), or it repeats CL-215.
_STAGES = ("prepare_instrument", "run_cell_pipeline")


def _station_one_callers():
    out = []
    for p in sorted((REPO / "scripts").glob("*.py")):
        if p.name == "loop_background.py":
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        if "loop_background" not in src:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        hit = False
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                if n.func.attr in _STAGES:
                    hit = True
                elif n.func.attr == "main" and isinstance(n.func.value, ast.Name) \
                        and n.func.value.id == "mod":
                    hit = True
        if hit:
            out.append((p.name, src))
    return out


def test_every_harness_reaching_station_one_is_fenced_or_shimmed():
    callers = _station_one_callers()
    names = {n for n, _ in callers}
    # Non-vacuity: the two measured on 2026-10-13 are found.
    assert {"mc_loop_stage_noop.py", "run_presample_rejudge.py"} <= names
    bare = [n for n, src in callers
            if "write_fence.arm(" not in src and "._cg = " not in src
            and "lb._cg = shim" not in src]
    assert not bare, f"reaches station 1 unfenced and unshimmed: {bare}"


# ------------------------------------------------- CL-218, the source digest
def _gate_module():
    import importlib.util
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    spec = importlib.util.spec_from_file_location("mc_noop_for_test", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_gate_removes_exactly_this_versions_source_digest(tmp_path):
    """CL-218: the two versions stamp two digests by definition; each is
    replaced only where it is the value of a code key."""
    g = _gate_module()
    row_b = b'{"event": "run_start", "code": "07bbcad7d4efb959", "pid": 1}'
    row_a = b'{"event": "run_start", "code": "5a01d82e32cca8ce", "pid": 1}'
    assert g._normalise(row_b, tmp_path, code="07bbcad7d4efb959") ==         g._normalise(row_a, tmp_path, code="5a01d82e32cca8ce")


def test_a_stamp_that_is_not_this_versions_digest_still_differs(tmp_path):
    g = _gate_module()
    honest = b'{"event": "run_start", "code": "07bbcad7d4efb959"}'
    wrong = b'{"event": "run_start", "code": "ffffffffffffffff"}'
    absent = b'{"event": "run_start"}'
    n = g._normalise(honest, tmp_path, code="07bbcad7d4efb959")
    assert g._normalise(wrong, tmp_path, code="5a01d82e32cca8ce") != n
    assert g._normalise(absent, tmp_path, code="5a01d82e32cca8ce") != n
    # the same digest elsewhere than a code value is NOT scaffolding
    other = b'{"event": "run_start", "note": "07bbcad7d4efb959"}'
    assert g._normalise(other, tmp_path, code="07bbcad7d4efb959") == other
