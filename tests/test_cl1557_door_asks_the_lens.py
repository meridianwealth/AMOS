"""F231 / CL-1557: the fault door asks whether a performed break test MISSED the fault it logs.

X24's misclassification rate (the 20% limit kept by R-CL881-1 choice (1), addendum 1542) counts only CAUGHT
rows found `later`, and a later find arrives at the door. Before the fix the door logged a fault on a module a
performed break test covered and asked nothing, so the rate's one writer ran only when a finder remembered it:
0 later catches in the 20 days after CL-881's build, over 521 door rows (research/cl881_h3/).

The PLANT: a draft whose owner module sits in a break-tested cluster's files lands silently (RED on the code
before the fix). The TWINS: a draft on an untested module, a planted estate with no lens store (every older door
test), and an `unrelated:` answer all land as before. Planted estate and planted lens only; no live store.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.research import breaktest_record as BR

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from tests.test_fault_intake import estate, healthy  # noqa: E402,F401  (the planted door estate)

OWNER = "adaptive_apex/governance/fault_intake.py"     # the healthy draft's owner module
#: the planted break-tested cluster: the first whose `files` hold the owner (read, never assumed)
def _files_of() -> dict:
    """{cluster: files} read from fold_clusters.py by ast here, so the plant collects on the unfixed code too."""
    import ast
    out = {}
    for node in ast.walk(ast.parse((REPO / "tools" / "fold_clusters.py").read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            kw = {k.arg: k.value for k in node.keywords}
            if "key" in kw and "files" in kw:
                out[ast.literal_eval(kw["key"])] = tuple(ast.literal_eval(kw["files"]))
    return out


KEY = next((k for k, fs in _files_of().items() if OWNER in fs), None)
TID = f"{KEY}#1"
pytestmark = pytest.mark.skipif(KEY is None, reason=f"no cluster lists {OWNER} in its files")


def _lens(tmp: Path, *, performed: bool = True) -> Path:
    path = tmp / "break_tests.jsonl"
    p = BR.prescribe(TID, claim="the door refuses a malformed row", claim_type="BUILD", seq=1)
    rows = [dict(p.row(), cluster=KEY, session="planted", on="2026-12-01")]
    if performed:
        rows.append({"kind": BR.PERFORMED, "test_id": TID, "items": list(p.items), "seq": 2,
                     "read_from": "note artefacts", "session": "planted", "on": "2026-12-01"})
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    return path


def _door(estate, draft: dict, *, write: bool, lens=None):
    import log_fault
    p = estate["dir"] / f"draft_cl1557_{len(list(estate['dir'].glob('draft_cl1557_*')))}.json"
    p.write_text(json.dumps(draft), encoding="utf-8")
    return log_fault.run(p, write, vault=estate["vault"], benchmark=estate["benchmark"],
                         clusters=estate["clusters"], lock=estate["lock"], quiet=False, on="2026-12-22",
                         assign_root=estate["assign"], session="planted-finder",
                         **({"lens_store": lens} if lens is not None else {}))


def _caught(lens: Path):
    return [r for r in BR._read(lens) if r.get("kind") == BR.CAUGHT]


def test_the_planted_cluster_really_covers_the_owner_module(estate):
    assert OWNER in _files_of()[KEY]


def test_plant_a_fault_on_a_break_tested_module_is_refused_until_the_test_is_answered(estate, tmp_path, capsys):
    lens = _lens(tmp_path)
    before = estate["vault"].read_bytes()
    assert _door(estate, healthy(), write=True, lens=lens) == 1
    out = capsys.readouterr().out
    assert "BREAKTEST_UNANSWERED" in out and TID in out
    assert estate["vault"].read_bytes() == before and _caught(lens) == []


def test_plant_a_miss_answered_lands_a_later_catch_naming_the_issued_row(estate, tmp_path, capsys):
    lens = _lens(tmp_path)
    ans = {KEY: {"test_id": TID, "caught_by": "a live log read"}}
    assert _door(estate, healthy(break_tests=ans), write=True, lens=lens) == 0
    out = capsys.readouterr().out
    cl = out.split("LOGGED ", 1)[1].split(" ", 1)[0]
    rows = _caught(lens)
    assert len(rows) == 1
    r = rows[0]
    assert (r["test_id"], r["found"], r["fault"], r["caught_by"], r["session"]) == \
        (TID, BR.FOUND_LATER, cl, "a live log read", "planted-finder")
    rates = BR.rates_from_store(lens)
    assert rates.faults_found == 1 and rates.misclassified == 1      # the catcher was outside the prescription


def test_twin_an_unrelated_answer_lands_the_row_and_writes_no_catch(estate, tmp_path):
    lens = _lens(tmp_path)
    ans = {KEY: "unrelated: the fault is in the cluster router, which the test never claimed"}
    assert _door(estate, healthy(break_tests=ans), write=True, lens=lens) == 0
    assert _caught(lens) == []


def test_twin_a_short_unrelated_reason_or_a_foreign_test_is_refused(estate, tmp_path, capsys):
    lens = _lens(tmp_path)
    assert _door(estate, healthy(break_tests={KEY: "unrelated: no"}), write=False, lens=lens) == 1
    assert _door(estate, healthy(break_tests={KEY: {"test_id": "F99-OTHER#1", "caught_by": "x"}}),
                 write=False, lens=lens) == 1
    assert capsys.readouterr().out.count("BREAKTEST_ANSWER") >= 2


def test_twin_a_prescribed_but_unperformed_test_is_not_asked(estate, tmp_path):
    lens = _lens(tmp_path, performed=False)
    assert _door(estate, healthy(), write=False, lens=lens) == 0


def test_twin_a_module_no_tested_cluster_covers_is_not_asked(estate, tmp_path):
    lens = _lens(tmp_path)
    d = healthy(where="`scripts/not_in_any_cluster_cl1557.py` `main`",
                owner_module="scripts/not_in_any_cluster_cl1557.py")
    assert FI.breaktest_candidates(d["owner_module"], BR._read(lens),
                                   FI.cluster_files(estate["clusters"].read_text(encoding="utf-8"))) == {}


def test_twin_a_planted_estate_with_no_lens_store_reads_no_live_record(estate):
    # every older door test passes a planted vault and no lens: it must not read the live lens record
    assert _door(estate, healthy(), write=False) == 0
