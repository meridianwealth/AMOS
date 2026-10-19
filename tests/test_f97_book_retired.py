"""F97 / CL-334 — the scorecard workbook is RETIRED from the tester (ruled by
Hussain, ledger addendum 810: "yes", nothing writes it and nothing reads it).

WHY THIS FILE EXISTS. On 2026-10-14 a restart tree-killed T1 while it saved
`Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx` in place; the torn book raised
BadZipFile at the first strategy holding a scorecard row, and 14 of 15
strategies stopped being stepped. Everything the grey write carried was already
on the JSON records, so the write was an extra step with a failure mode and no
content of its own. These tests hold the retirement: no station the tester runs
may name the workbook or the grey writer again, and the check is shown to fire.
"""
from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BOOK_NAME = "Adaptive_Apex_Strategy_Scorecard_Final_3.xlsx"
#: what the tester loop RUNS each cycle (scripts/loop_tester.py run_stations)
#: plus the loop itself
TESTER_PATH = ("scripts/loop_tester.py", "scripts/t0_parity_run.py",
               "scripts/t1_paper_run.py", "scripts/t2_live_run.py")


def book_references(source: str) -> list:
    """Every LIVE reference to the workbook or the grey writer in one module's
    source: string constants naming the book, and imports or calls of
    `grey_writer` / `write_grey`. Comments and struck text are not code, so a
    dated note that RECORDS the retirement is not a reference."""
    tree = ast.parse(source)
    doc_nodes = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                doc_nodes.add(id(first.value))
    out = []
    for n in ast.walk(tree):
        if (isinstance(n, ast.Constant) and isinstance(n.value, str)
                and BOOK_NAME in n.value and id(n) not in doc_nodes):
            out.append(f"line {n.lineno}: names the workbook")
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.endswith("grey_writer"):
            out.append(f"line {n.lineno}: imports grey_writer")
        elif isinstance(n, ast.Import) and any(a.name.endswith("grey_writer") for a in n.names):
            out.append(f"line {n.lineno}: imports grey_writer")
        elif isinstance(n, ast.Name) and n.id == "write_grey":
            out.append(f"line {n.lineno}: calls write_grey")
    return out


def test_no_station_the_tester_runs_names_the_workbook_or_the_grey_writer():
    found = {rel: book_references((REPO / rel).read_text(encoding="utf-8"))
             for rel in TESTER_PATH if (REPO / rel).exists()}
    assert set(found) == set(TESTER_PATH), sorted(set(TESTER_PATH) - set(found))
    bad = {rel: refs for rel, refs in found.items() if refs}
    assert not bad, (
        f"the retired workbook is back on the tester's path: {bad}. Ledger "
        "addendum 810 retired it; the JSON records are the output")


def test_the_check_fires_on_a_planted_write_and_a_planted_read():
    """THE PLANTS: each shape the tester used to touch the book is named."""
    assert book_references(
        "from adaptive_apex.testing.grey_writer import write_grey\n"
        "write_grey(BOOK, 'S-1', {})\n")
    assert book_references(f'BOOK = REPO / "{BOOK_NAME}"\n')
    assert book_references("import adaptive_apex.testing.grey_writer as gw\n")


def _estate(tmp_path, paper_last, series_dates=("2026-10-14", "2026-10-15", "2026-10-16"),
            with_cache=True, with_score=True):
    """A planted estate: one admitted strategy on AMD.US, its T1 period rows up
    to `paper_last`, and its daily cache holding `series_dates`."""
    import json as _j
    (tmp_path / "data" / "tester").mkdir(parents=True)
    (tmp_path / "data" / "tester" / "registry.jsonl").write_text(_j.dumps(
        {"strategy_id": "S-P-1", "instrument": "AMD.US", "scorecard_status": "passed",
         "verified_on": "2026-10-01", "spec_hash": "x"}) + "\n", encoding="utf-8")
    row = {"shape": "period", "stage": "T1", "strategy_id": "S-P-1", "period_end": paper_last,
           "exposure": {"status": "ACTIVE"}, "running_score_basis": {"n_points": 9}}
    if with_score:
        row["running_score"] = 0.1
    (tmp_path / "data" / "tester" / "telemetry.jsonl").write_text(_j.dumps(row) + "\n",
                                                                  encoding="utf-8")
    if with_cache:
        (tmp_path / "data" / "cache").mkdir(parents=True)
        (tmp_path / "data" / "cache" / "AMD_US_daily.csv").write_text(
            "date,adjusted_close\n" + "".join(f"{d},100\n" for d in series_dates), encoding="utf-8")
    return str(tmp_path)


def _q(root, qid):
    import time
    from adaptive_apex.health import monitors as M
    return M.build_registry()[qid](M.MonitorContext("2026-10-19", time.time(), root=root, read_only=True))


def test_a_lane_two_bars_behind_its_series_is_named_amber(tmp_path):
    """THE PLANT: the 2026-10-14 stall's shape — paper stopped while bars kept
    coming."""
    from adaptive_apex.health.forward_lane import lanes
    root = _estate(tmp_path, "2026-10-14")
    assert lanes(root)[0]["verdict"] == "BEHIND"
    r = _q(root, "Q32.A1")
    assert r.outcome == "AMBER" and "S-P-1 paper 2026-10-14 vs series 2026-10-16" in r.detail


def test_a_lane_one_bar_behind_or_current_is_not_a_stall(tmp_path):
    """THE TWIN: a cache refresh just before T1's next cycle leaves the lane one
    bar behind for minutes; that is not a stall."""
    from adaptive_apex.health.forward_lane import lanes
    for i, last in enumerate(("2026-10-15", "2026-10-16")):
        root = _estate(tmp_path / str(i), last)
        assert lanes(root)[0]["verdict"] == "CURRENT"
        assert _q(root, "Q32.A1").outcome == "GREEN"


def test_a_lane_with_no_cached_series_is_unmeasured_and_named(tmp_path):
    from adaptive_apex.health.forward_lane import lanes
    root = _estate(tmp_path, "2026-10-14", with_cache=False)
    assert lanes(root)[0]["verdict"] == "UNMEASURED"
    r = _q(root, "Q32.A1")
    assert r.outcome == "GREEN" and "UNMEASURED (no cached series): S-P-1" in r.detail


def test_the_lane_record_must_carry_the_running_score_the_book_held(tmp_path):
    """Q32.C1's plant: a newest period row without the F25 running score."""
    assert _q(_estate(tmp_path / "a", "2026-10-16"), "Q32.C1").outcome == "GREEN"
    r = _q(_estate(tmp_path / "b", "2026-10-16", with_score=False), "Q32.C1")
    assert r.outcome == "AMBER" and "lacks running_score" in r.detail


def test_component_32_no_longer_reads_the_workbook(tmp_path):
    """The three readers are repointed: a planted estate with NO workbook at all
    answers every component-32 question from the records."""
    root = _estate(tmp_path, "2026-10-16")
    assert not (tmp_path / BOOK_NAME).exists()
    for q in ("Q32.C1", "Q32.A1", "Q32.G1"):
        r = _q(root, q)
        assert r.outcome == "GREEN", (q, r.detail)
        assert "workbook" not in r.detail.lower()


# ---------------------------------------------------------------------------
# R-F97-3 (RULED by Hussain, ledger addendum 816): no tester station rewrites a
# store in place; a restart's tree-kill leaves the old store or the new one.
# ---------------------------------------------------------------------------

def in_place_writes(source: str) -> list:
    """Every call that rewrites a file IN PLACE: `.write_text(...)`,
    `.write_bytes(...)`, and `open(...)` in a writing mode (an append is not
    one: a kill tears at most its last line, which readers skip)."""
    tree = ast.parse(source)
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if isinstance(f, ast.Attribute) and f.attr in ("write_text", "write_bytes"):
            out.append(f"line {n.lineno}: .{f.attr}(...)")
        elif getattr(f, "id", getattr(f, "attr", "")) == "open":
            mode = n.args[1] if len(n.args) > 1 else next(
                (k.value for k in n.keywords if k.arg == "mode"), None)
            if isinstance(mode, ast.Constant) and isinstance(mode.value, str) and (
                    "w" in mode.value or "x" in mode.value):
                out.append(f"line {n.lineno}: open(..., {mode.value!r})")
    return out


def test_no_station_the_tester_runs_rewrites_a_store_in_place():
    bad = {rel: w for rel in TESTER_PATH
           if (w := in_place_writes((REPO / rel).read_text(encoding="utf-8")))}
    assert not bad, (
        f"a tester station rewrites a store in place: {bad}. A restart tree-kills "
        "the loop mid-write (2026-10-14 tore the workbook that way); use "
        "adaptive_apex.runtime.durable_replace.write_json (R-F97-3, addendum 816)")


def test_the_in_place_check_fires_and_spares_appends():
    """THE PLANTS and THE TWIN of the check above."""
    assert in_place_writes('p.write_text("x")\n')
    assert in_place_writes('open(p, "w").write("x")\n')
    assert in_place_writes('open(p, mode="w")\n')
    assert in_place_writes("import subprocess\nwith open(p, 'a') as fh: fh.write('x')\n") == []
    assert in_place_writes("with p.open('a') as fh: fh.write('x')\n") == []


def test_the_durable_write_is_byte_identical_to_the_old_one(tmp_path):
    """The stations keep their bytes: sorted keys, indent 2, ASCII escapes."""
    import json as _j
    from adaptive_apex.runtime.durable_replace import write_json
    obj = {"status": {"S-2": {"state": "HOLDING", "why": "é"}, "S-1": {"state": "X"}},
           "as_of": "2026-10-19", "blocked": {}}
    old = tmp_path / "old.json"
    old.write_text(_j.dumps(obj, indent=2, sort_keys=True), encoding="utf-8")
    new = tmp_path / "new.json"
    write_json(str(new), _j.loads(_j.dumps(obj, sort_keys=True)), indent=2)
    assert new.read_bytes() == old.read_bytes()


def test_a_write_that_dies_midway_leaves_the_old_store_not_a_torn_one(tmp_path):
    """THE PLANT and THE TWIN of the mechanism: a write that dies after it has
    begun (here, an unserialisable value at the END of the object). In place,
    the store is left torn; through write_json, the old store stands."""
    import json as _j
    import pytest as _pt
    from adaptive_apex.runtime.durable_replace import write_json
    obj = {"a": [{"pad": "x" * 100} for _ in range(2000)], "z": object()}
    torn = tmp_path / "inplace.json"
    torn.write_text('{"old": true}', encoding="utf-8")
    with _pt.raises(TypeError):
        with open(torn, "w", encoding="utf-8") as fh:
            _j.dump(obj, fh)
    with _pt.raises(ValueError):
        _j.loads(torn.read_text(encoding="utf-8"))           # the plant: torn
    safe = tmp_path / "durable.json"
    safe.write_text('{"old": true}', encoding="utf-8")
    with _pt.raises(TypeError):
        write_json(str(safe), obj)
    assert _j.loads(safe.read_text(encoding="utf-8")) == {"old": True}   # the twin
    assert not list(tmp_path.glob("durable.json.*.tmp"))                  # temp removed


def test_a_dated_note_recording_the_retirement_is_not_a_reference():
    """THE TWIN: a comment or docstring that RECORDS the retirement names the
    book and must not read as a live reference."""
    src = (f'"""Retired: {BOOK_NAME} is no longer written."""\n'
           f"# ~~BOOK = REPO / \"{BOOK_NAME}\"~~ retired (addendum 810)\n"
           "x = 1\n")
    assert book_references(src) == []
