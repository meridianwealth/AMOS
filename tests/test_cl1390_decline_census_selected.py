"""F140 / CL-1390 (session A7, 2026-12-24): the builder's focused set selects the decline tripwire
(`tests/test_decline_staleness.py`) when a build adds, changes or deletes a module in a folder the tripwire
watches, by the tripwire's OWN folder walk (`decline_staleness.surface_paths`), registered in
`tools/suite_time.SURFACE_CENSUS`.

Until then `focused` reached the tripwire only with `--scanners` (off by default, CL-706), so an arrival under
`runtime/` landed with a green focused set and the tripwire first fired on peers' closes (CL-904, CL-1380,
CL-1599). Note: research/R-CL1390-decline-tripwire-in-focused.md.
"""
import importlib.util
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
DECLINE = "tests/test_decline_staleness.py"


def _st():
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    spec = importlib.util.spec_from_file_location("suite_time_cl1390", REPO / "tools" / "suite_time.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _tree(tmp_path, *modules):
    """A minimal repo: the tripwire's test file and the named modules on disk."""
    (tmp_path / "tests").mkdir()
    (tmp_path / DECLINE).write_text("", encoding="utf-8")
    for rel in modules:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("", encoding="utf-8")
    return tmp_path


def _selected(st, paths, root):
    """The tests the focused set's walk-triggered censuses add for these paths (CL-1091's and this row's)."""
    out = set(st.store_census_hits(paths, root))
    hits = getattr(st, "surface_census_hits", None)
    if hits is not None:
        out |= set(hits(paths, root))
    return out


def test_plant_an_arriving_runtime_module_is_not_selected_without_the_surface_walk(tmp_path, monkeypatch):
    """RED plant: the pre-build verb (no surface census registered). A module arriving under runtime/ does not
    select the decline tripwire, which is CL-1390 as measured (A6, 2026-12-10; A7 on 74959e90d: 0 of 3)."""
    st = _st()
    monkeypatch.setattr(st, "SURFACE_CENSUS", {}, raising=False)
    root = _tree(tmp_path, "adaptive_apex/runtime/arrived.py")
    assert DECLINE not in _selected(st, ["adaptive_apex/runtime/arrived.py"], root)


def test_twin_an_arriving_runtime_module_selects_the_decline_tripwire(tmp_path):
    """GREEN twin: same path, the shipped verb. The arrival selects the tripwire, and names the path."""
    st = _st()
    root = _tree(tmp_path, "adaptive_apex/runtime/arrived.py")
    assert st.surface_census_hits(["adaptive_apex/runtime/arrived.py"], root) == {
        DECLINE: ["adaptive_apex/runtime/arrived.py"]}


def test_every_watched_folder_is_covered_by_the_tripwire_own_list(tmp_path):
    """The trigger is the tripwire's WATCHED list, not a copy: each watched folder selects it."""
    from adaptive_apex.scenarios import decline_staleness as DS
    st = _st()
    mods = [f"adaptive_apex/{sub}/arrived.py" for sub in DS.WATCHED]
    root = _tree(tmp_path, *mods)
    assert st.surface_census_hits(mods, root) == {DECLINE: sorted(mods)}


def test_a_deleted_module_in_a_watched_folder_selects_it_too(tmp_path):
    """The tripwire fires on a REMOVED module as well; a deletion leaves no file for the walk to read, so a
    missing path is matched by the walk's folder."""
    st = _st()
    root = _tree(tmp_path, "adaptive_apex/execution/kept.py")
    assert st.surface_census_hits(["adaptive_apex/execution/gone.py"], root) == {
        DECLINE: ["adaptive_apex/execution/gone.py"]}


def test_paths_outside_the_watched_surface_do_not_select_it(tmp_path):
    """No over-reach: the harness folder, a package __init__, a nested file, a non-.py file, a test."""
    st = _st()
    paths = ["adaptive_apex/scenarios/new.py", "adaptive_apex/runtime/__init__.py",
             "adaptive_apex/runtime/sub/deep.py", "adaptive_apex/runtime/notes.md", "tests/test_x.py"]
    root = _tree(tmp_path, *paths)
    assert st.surface_census_hits(paths, root) == {}


def test_the_walk_is_the_tripwire_own_surface():
    """The selector reads what the tripwire reads: surface_paths(REPO) is surface(), repo-qualified."""
    from adaptive_apex.scenarios import decline_staleness as DS
    assert set(DS.surface_paths(REPO)) == {f"adaptive_apex/{p}" for p in DS.surface()}


def test_on_this_tree_focused_selects_it_for_a_watched_module_and_store_census_is_unchanged():
    """The real verb on the real tree (reach given, so no loop walk): the three measured paths select the
    tripwire, and CL-1091's STORE_CENSUS is left as it was."""
    st = _st()
    for p in ("adaptive_apex/runtime/account_cash.py", "adaptive_apex/execution/cost_registry.py",
              "adaptive_apex/data_vendors/market_data.py"):
        r = st.focused([p], reach=set())
        assert DECLINE in r["tests"], p
        assert r["surface_census"] == {DECLINE: [p]} and r["scanners"] == []
    assert DECLINE not in st.STORE_CENSUS
