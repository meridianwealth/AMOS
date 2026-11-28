"""F30-LENS-REACH-STALE (CL-129) — a reader of the reach census may say
"reached" only from a POSITIVE record that still describes the tree.

The defect: `protocol_lens.reach_of` read *"a module on disk and in the
census's unreached list is unreached; otherwise it is in a running
closure"*, so a module born after the census was graded reached and an item
naming it moved from ABSENT (AMBER) to UNEXERCISED (silent). Both directions
of a stale census are pinned here, plant and healthy twin on one path:
born-after (false-safe), cut-off-since (false-safe), wired-since (false
alarm), and the census trusted only while its tree digest matches.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.health import protocol_lens as pl  # noqa: E402
from adaptive_apex.health import reach  # noqa: E402

RUN_ON = "2026-10-07"
NIGHTLY = "scripts/run_health_checker.py"


def _write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _estate(tmp_path: Path, nightly_imports=("wired",), with_entry=True) -> Path:
    """A tree with a nightly (so the closure CAN be recomputed) importing the
    named research modules, plus one dead module."""
    root = tmp_path
    for name in ("wired", "dead", "later"):
        _write(root, f"adaptive_apex/research/{name}.py", "X = 1\n")
    _write(root, "adaptive_apex/__init__.py", "")
    _write(root, "adaptive_apex/research/__init__.py", "")
    if with_entry:
        _write(root, NIGHTLY, "".join(f"import adaptive_apex.research.{m}\n"
                                      for m in nightly_imports))
    return root


def _census(root: Path) -> dict:
    """The census exactly as `reach.survey` takes it, written where the lens
    reads it."""
    got = reach.survey(str(root))
    rec = dict(got, run_on=RUN_ON)
    (root / "data" / "health").mkdir(parents=True, exist_ok=True)
    (root / "data" / "health" / "reach.json").write_text(json.dumps(rec), encoding="utf-8")
    return rec


def _reference(root: Path, module: str) -> None:
    _write(root, "config/protocol_reference.yaml",
           "version: 1\nrecorded_on: 2026-10-07\nsources: {T: {grade: A, citation: t}}\n"
           "items:\n  - id: P\n    category: T\n    item: \"p item\"\n    source: T\n"
           f"    what_present_means: x\n    modules:\n      - {module}\n"
           "    exercise: null\n    faults: []\n\nlimits:\n  - none\n")


def _grade(root: Path):
    why, grades, census = pl.grade_all(str(root), RUN_ON)
    assert why is None, why
    return grades[0], census


# ---- the census carries a positive record and the digest it was taken on --

def test_the_census_records_what_it_reached_and_the_tree_it_read(tmp_path):
    root = _estate(tmp_path)
    got = _census(root)
    assert "adaptive_apex/research/wired.py" in got["reached_files"]
    assert "adaptive_apex/research/dead.py" in got["unreached"]
    assert got["tree_digest"] == reach.tree_digest(str(root))


def test_the_digest_moves_on_content_not_on_a_touch(tmp_path):
    root = _estate(tmp_path)
    d0 = reach.tree_digest(str(root))
    p = root / "adaptive_apex/research/dead.py"
    p.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")   # same bytes, new mtime
    assert reach.tree_digest(str(root)) == d0
    _write(root, "adaptive_apex/research/born.py", "Y = 2\n")
    assert reach.tree_digest(str(root)) != d0
    # a non-.py file cannot change a closure and is not hashed
    _write(root, "config/protocol_reference.yaml", "x: 1\n")
    d1 = reach.tree_digest(str(root))
    _write(root, "config/protocol_reference.yaml", "x: 2\n")
    assert reach.tree_digest(str(root)) == d1


# ---- the reported fault: a module born after the census --------------------

def test_a_module_born_after_the_census_and_wired_to_nothing_reads_absent(tmp_path):
    """CL-129 itself: the census predates the module; nothing imports it."""
    root = _estate(tmp_path)
    (root / "adaptive_apex/research/later.py").unlink()
    _census(root)
    _write(root, "adaptive_apex/research/later.py", "X = 1\n")   # born after
    _reference(root, "adaptive_apex/research/later.py")
    g, census = _grade(root)
    assert g.state == "ABSENT", g.reason
    assert census["reach_basis"] == "live"


def test_its_twin_born_after_and_wired_reads_reached(tmp_path):
    """Same path, healthy: born after the census AND imported by the nightly.
    A fail-closed fix (uncensused means absent) would alarm here; the
    recomputed closure does not."""
    root = _estate(tmp_path)
    (root / "adaptive_apex/research/later.py").unlink()
    _census(root)
    _write(root, "adaptive_apex/research/later.py", "X = 1\n")
    _write(root, NIGHTLY, "import adaptive_apex.research.wired\nimport adaptive_apex.research.later\n")
    _reference(root, "adaptive_apex/research/later.py")
    g, _ = _grade(root)
    assert g.state == "UNEXERCISED", g.reason


# ---- the direction the row did not name: cut off since the census ----------

def test_a_module_cut_off_since_the_census_reads_absent(tmp_path):
    root = _estate(tmp_path)
    _census(root)                                  # wired.py reached here
    _write(root, NIGHTLY, "X = 0\n")               # the import is removed
    _reference(root, "adaptive_apex/research/wired.py")
    g, _ = _grade(root)
    assert g.state == "ABSENT", g.reason


def test_a_module_wired_since_the_census_is_not_a_false_alarm(tmp_path):
    root = _estate(tmp_path)
    _census(root)                                  # dead.py unreached here
    _write(root, NIGHTLY, "import adaptive_apex.research.wired\nimport adaptive_apex.research.dead\n")
    _reference(root, "adaptive_apex/research/dead.py")
    g, _ = _grade(root)
    assert g.state == "UNEXERCISED", g.reason


# ---- the census is trusted only while it describes the tree ---------------

def test_a_matching_census_is_used_as_recorded(tmp_path):
    root = _estate(tmp_path)
    _census(root)
    _reference(root, "adaptive_apex/research/wired.py")
    g, census = _grade(root)
    assert census["reach_basis"] == "census" and g.state == "UNEXERCISED"


def test_with_nothing_to_recompute_from_an_unlisted_module_is_never_reached(tmp_path):
    """No entry under this root: the census's positive list alone. A module it
    never listed reads uncensused, and an item naming only it is ABSENT."""
    root = _estate(tmp_path)
    _census(root)
    (root / NIGHTLY).unlink()                      # nothing runs here now
    _write(root, "adaptive_apex/research/born.py", "X = 1\n")
    view = reach.verified_reach(str(root), json.loads(
        (root / "data/health/reach.json").read_text(encoding="utf-8")))
    assert view.basis == "unverified"
    assert view.state("adaptive_apex/research/born.py") == "uncensused"
    assert view.state("adaptive_apex/research/wired.py") == "reached"
    _reference(root, "adaptive_apex/research/born.py")
    g, _ = _grade(root)
    assert g.state == "ABSENT" and "uncensused" in g.reason, g.reason


def test_a_legacy_census_without_a_positive_record_reaches_nothing_by_absence(tmp_path):
    root = _estate(tmp_path, with_entry=False)
    view = reach.verified_reach(str(root), {"run_on": RUN_ON,
                                            "unreached": ["adaptive_apex/research/dead.py"]})
    assert view.basis == "unverified"
    assert view.state("adaptive_apex/research/wired.py") == "uncensused"


def test_the_digest_is_taken_before_the_closure(tmp_path, monkeypatch):
    """A file changed while the census runs leaves a census no reader trusts."""
    root = _estate(tmp_path)
    real = reach.reached_files

    def changing(r):
        out = real(r)
        _write(root, "adaptive_apex/research/born.py", "X = 1\n")
        return out

    monkeypatch.setattr(reach, "reached_files", changing)
    got = reach.survey(str(root))
    monkeypatch.setattr(reach, "reached_files", real)
    assert got["tree_digest"] != reach.tree_digest(str(root))


def test_the_live_tree_grades_through_the_verified_view():
    """On the real estate the lens names its basis, and no module it grades
    reached is outside a closure recomputed now."""
    census = pl.load_reach(str(REPO))
    if census is None:
        return
    view = reach.verified_reach(str(REPO), census)
    live = set(reach.reached_files(str(REPO)))
    ref = pl.load_reference(str(REPO)) or {"items": []}
    for it in ref["items"]:
        for m, s in pl.reach_of(str(REPO), it.get("modules") or (), view):
            if s == "reached":
                assert m in live, (it.get("id"), m, view.basis)
