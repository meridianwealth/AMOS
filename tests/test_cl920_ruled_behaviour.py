"""F246 / CL-920 and CL-925: the pre-registered plants and twins of `adaptive_apex/health/ruled_behaviour.py`
(research/R-CL920-ruled-behaviour-plants.md, section "Simulation leg", pre-registered 4b1e4cd8).

The world is a synthetic repository in a temporary folder, run by the real driver's `run`; the rulings are
`R-ZZ-n`, which no register holds, so this file makes no real ruling read as cited.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
from pathlib import Path

import pytest

from adaptive_apex.health import ruled_behaviour as rb
from adaptive_apex.health.checkers.architecture import enforcement_gaps

REPO = Path(__file__).resolve().parents[1]

TEXTS = {
    "R-ZZ-1": "one returns four",
    "R-ZZ-2": "two returns a list",
    "R-ZZ-3": "three is ruled",
    "R-ZZ-4": "four is ruled",
    "R-ZZ-5": "five is ruled",
    "R-ZZ-6": "The seam carries `at` and it has no default",
}

WORLD = '''"""a synthetic estate"""


def one():
    """R-ZZ-1."""
    return 4


def two():
    # R-ZZ-2
    return [1]


def three():
    # R-ZZ-3
    return 3


def four():
    # R-ZZ-4
    return 4


def six(x, *, at):
    """R-ZZ-6: the signature is the ruled seam."""
    return (x, at)
'''

TEST_WORLD = '''"""R-ZZ-4 is cited here, in module prose only."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts import world


def test_one_returns_four():
    """R-ZZ-1."""
    assert world.one() == 4


def test_two_is_called():
    # R-ZZ-2: called, never asserted on
    world.two()[0]


def test_fifty():
    """R-ZZ-50, another ruling whose id begins like a shorter one."""
    assert True


def test_at_is_required():
    """R-ZZ-6."""
    with pytest.raises(TypeError):
        world.six(1)
'''

TEST_OTHER = '''def test_three_is_spelled_and_nothing_else():
    """R-ZZ-3."""
    assert True
'''

SIX = rb.DeclaredPlant("R-ZZ-6", "it has no default", "scripts/world.py",
                       "def six(x, *, at):", "def six(x, *, at=\"\"):", "the ruled behaviour is the signature")


def _driver():
    spec = importlib.util.spec_from_file_location("run_ruled_behaviour", REPO / "scripts" / "run_ruled_behaviour.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write(root: Path) -> None:
    for rel, text in (("scripts/__init__.py", ""), ("scripts/world.py", WORLD),
                      ("tests/test_world.py", TEST_WORLD), ("tests/test_other.py", TEST_OTHER)):
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """The synthetic repository, the driver's rows over it, and its untouched baseline."""
    base = tmp_path_factory.mktemp("rb")
    root, scratch = base / "x", base / "s"
    scratch.mkdir()
    _write(root)
    before = {p: p.read_bytes() for p in root.rglob("*.py")}
    rows, baseline, red = _driver().run(str(root), str(scratch), TEXTS, say=lambda *_: None, declared=(SIX,))
    assert {p: p.read_bytes() for p in root.rglob("*.py")} == before, "a plant was left in the copy"
    return {"root": root, "rows": rows, "baseline": baseline, "red": red, "scratch": scratch}


def _state(world, rid, rows=None, texts=TEXTS, root=None, declared=(SIX,)):
    st = rb.status(str(root or world["root"]), texts, world["rows"] if rows is None else rows, declared)
    got = [s for s in st if s.ruling_id == rid]
    return got[0].state if got else None


def _copy(world, tmp_path) -> Path:
    dst = tmp_path / "x"
    shutil.copytree(world["root"], dst, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return dst


# ------------------------------------------------------------------ plants

def test_p1_a_citing_test_that_asserts_on_the_gutted_function_is_asserted(world):
    row = [r for r in world["rows"] if r["plant"] == "gut:scripts/world.py::one"][0]
    assert row["outcome"] == rb.ASSERTED and row["failed"] == ["tests/test_world.py::test_one_returns_four"]
    assert _state(world, "R-ZZ-1") == rb.ASSERTED


def test_p2_a_citing_test_that_only_calls_the_function_is_crashed_never_asserted(world):
    row = [r for r in world["rows"] if r["plant"] == "gut:scripts/world.py::two"][0]
    assert row["outcome"] == rb.CRASHED
    assert _state(world, "R-ZZ-2") == rb.CRASHED


def test_p3_a_citing_test_that_never_reaches_the_citing_function_is_unreached(world):
    row = [r for r in world["rows"] if r["plant"] == "gut:scripts/world.py::three"][0]
    assert row["outcome"] == rb.SURVIVED
    assert _state(world, "R-ZZ-3") == rb.UNREACHED


def test_p4_a_ruling_cited_only_in_module_prose_has_no_node_and_no_plant_is_run(world):
    assert _state(world, "R-ZZ-4") == rb.NO_NODE
    assert not [r for r in world["rows"] if r["ruling"] == "R-ZZ-4"]


def test_p5_a_ruling_whose_id_is_only_a_prefix_of_a_cited_id_is_uncited(world):
    assert _state(world, "R-ZZ-5") == rb.UNCITED
    assert not rb.cites("R-ZZ-5", "see R-ZZ-50") and rb.cites("R-ZZ-5", "see R-ZZ-5, and R-ZZ-5a")
    # CL-925: the estate's own gap check names it too
    assert "R-ZZ-5" in enforcement_gaps(list(TEXTS), test_dir=str(world["root"] / "tests"))


def test_p6_a_ruled_signature_survives_the_gut_and_is_asserted_by_its_declared_plant(world):
    rows = {r["plant"]: r for r in world["rows"] if r["ruling"] == "R-ZZ-6"}
    assert rows["gut:scripts/world.py::six"]["outcome"] == rb.SURVIVED
    assert rows[rb.declared_key(SIX)]["outcome"] == rb.ASSERTED
    assert _state(world, "R-ZZ-6") == rb.ASSERTED
    # without the declared plant the same ruling reads UNREACHED: a survivor is a candidate, not a verdict
    only_gut = [r for r in world["rows"] if r["kind"] == "gut"]
    assert _state(world, "R-ZZ-6", rows=only_gut, declared=()) == rb.UNREACHED


def test_p7_a_proof_goes_stale_regresses_or_loses_its_plant_and_a_false_quote_is_refused(world, tmp_path):
    root = _copy(world, tmp_path)
    site = root / "scripts" / "world.py"
    # STALE: the site changes after the proof
    site.write_bytes(site.read_bytes() + b"\n# a later edit\n")
    assert _state(world, "R-ZZ-1", root=root) == rb.STALE
    # PLANT_UNAPPLICABLE: the declared plant's text is gone from the site
    site.write_bytes(site.read_bytes().replace(b"def six(x, *, at):", b"def six(x, *, at: str):"))
    assert _state(world, "R-ZZ-6", root=root) == rb.PLANT_UNAPPLICABLE
    # REGRESSED: the same plant, re-run, now survives
    again = dict([r for r in world["rows"] if r["plant"] == "gut:scripts/world.py::one"][0], outcome=rb.SURVIVED)
    assert _state(world, "R-ZZ-1", rows=world["rows"] + [again]) == rb.REGRESSED
    # a declared plant whose quote is not the ruling's words is refused, and is then not a plant
    lie = rb.DeclaredPlant("R-ZZ-3", "three must return seven", "scripts/world.py", "return 3", "return 7", "x")
    assert rb.refused((lie,), TEXTS) and rb.standing((lie,), TEXTS) == []
    for state, rows, r, d in ((rb.STALE, None, root, (SIX,)), (rb.REGRESSED, world["rows"] + [again], None, (SIX,))):
        st = rb.status(str(r or world["root"]), TEXTS, world["rows"] if rows is None else rows, d)
        assert rb.receipt_from("2026-11-20", st).outcome == "AMBER", state
    assert rb.receipt_from("2026-11-20", rb.status(str(world["root"]), TEXTS, world["rows"], (SIX,)),
                           rb.refused((lie,), TEXTS)).outcome == "AMBER"


# ------------------------------------------------------------------ twins

def test_t1_the_untouched_copy_is_green_and_no_node_fails(world):
    assert world["red"] == []
    assert {s for s, _m in world["baseline"].values()} == {"passed"}


def test_t2_a_proof_whose_bytes_still_match_reads_as_recorded_and_the_receipt_is_green(world):
    st = rb.status(str(world["root"]), TEXTS, world["rows"], (SIX,))
    r = rb.receipt_from("2026-11-20", st)
    assert r.outcome == "GREEN" and r.question_id == rb.QUESTION
    assert "never that the ruling is enforced" in r.detail and "UNREACHED 1 (R-ZZ-3)" in r.detail
    # shadow withholds an AMBER and says what it would read
    stale = [rb.Status("R-ZZ-1", rb.STALE, "x")]
    assert rb.receipt_from("2026-11-20", stale, shadow=True).outcome == "SKIPPED"


def test_t3_a_ruling_that_no_longer_binds_drops_out_of_every_count(world):
    texts = {k: v for k, v in TEXTS.items() if k != "R-ZZ-1"}
    assert _state(world, "R-ZZ-1", texts=texts) is None
    assert len(rb.status(str(world["root"]), texts, world["rows"], (SIX,))) == len(TEXTS) - 1


def test_t4_a_test_file_changed_for_another_ruling_leaves_this_proof_fresh(world, tmp_path):
    root = _copy(world, tmp_path)
    other = root / "tests" / "test_other.py"
    other.write_bytes(other.read_bytes() + b"\n# edited for R-ZZ-3 only\n")
    assert _state(world, "R-ZZ-1", root=root) == rb.ASSERTED
    # and the file of the node that DID fail is part of the proof
    mine = root / "tests" / "test_world.py"
    mine.write_bytes(mine.read_bytes() + b"\n# edited\n")
    assert _state(world, "R-ZZ-1", root=root) == rb.STALE


# ------------------------------------------------------------------ the pieces

def test_gut_keeps_the_docstring_and_the_signature_and_refuses_what_it_cannot_gut():
    out = rb.gut(WORLD, "six")
    assert "def six(x, *, at):" in out and "R-ZZ-6: the signature" in out and "return (x, at)" not in out
    assert rb.gut(WORLD, "absent") is None
    assert rb.gut("def f(): return 1\n", "f") is None                       # a one-line def
    assert rb.gut('def f():\n    """only a docstring"""\n', "f") is None
    nested = "class A:\n    def m(self):\n        def inner():\n            return 1\n        return inner()\n"
    assert "return None" in rb.gut(nested, "A.m.inner") and "return inner()" in rb.gut(nested, "A.m.inner")


def test_a_kill_is_graded_by_its_kind_and_only_a_node_green_untouched_can_kill():
    base = {"a": "passed", "b": "passed", "c": "failed"}
    assert rb.grade(base, {"a": ("failed", "TypeError: x"), "b": ("passed", "")},
                    ["a", "b", "c"]) == (rb.CRASHED, ["a"])
    assert rb.grade(base, {"a": ("failed", "TypeError: x"), "b": ("failed", "assert 1 == 2")},
                    ["a", "b"]) == (rb.ASSERTED, ["a", "b"])
    assert rb.grade(base, {"a": ("failed", "Failed: DID NOT RAISE <class 'TypeError'>")}, ["a"])[0] == rb.ASSERTED
    assert rb.grade(base, {"a": ("passed", ""), "b": ("passed", ""), "c": ("failed", "assert 0")},
                    ["a", "b", "c"]) == (rb.SURVIVED, [])
    assert rb.grade(base, {}, ["a"]) == (rb.CRASHED, ["a"])                 # absent: a collection error


def test_the_live_declared_plants_quote_their_rulings_and_still_apply():
    texts = rb.binding_texts()
    assert rb.refused(rb.DECLARED, texts) == []
    for d in rb.DECLARED:
        src = (REPO / d.path).read_text(encoding="utf-8").replace("\r\n", "\n")
        assert rb.apply_declared(src, d) is not None, d.ruling_id
        for n in d.nodes:
            f, name = n.split("::")[0], n.split("::")[-1]
            assert f"def {name}(" in (REPO / f).read_text(encoding="utf-8"), n


def test_the_live_receipt_reads_the_record_and_names_every_binding_ruling_once():
    receipt, st = rb.ruled_behaviour_receipt("2026-11-20", str(REPO), shadow=True)
    assert len(st) == len(rb.binding_texts()) == len({s.ruling_id for s in st})
    assert receipt.outcome in ("GREEN", "SKIPPED")
    json.dumps(receipt.detail)
