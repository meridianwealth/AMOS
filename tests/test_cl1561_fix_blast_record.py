"""F66 / CL-1561: `scripts/fix_blast.py` named its record by RUN DAY and
opened it with "w", so a second blast the same day replaced a committed
record (measured 2026-12-22: A13's b3dc8413 record replaced by a blast of
e2fbe9d1). These drive `main()` end to end with the nightly stubbed, so the
plant runs on the code before the fix exactly as after it.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import fix_blast as fb  # noqa: E402
from adaptive_apex.governance import gate_report  # noqa: E402


@pytest.fixture
def estate(tmp_path, monkeypatch):
    """A fake repository root whose artifacts folder is the guarded one, and a
    nightly that answers instantly. `state["tick"]` changes the run timing so
    two runs of one pair can be made to differ."""
    root = tmp_path / "repo"
    (root / "artifacts").mkdir(parents=True)
    scratch = tmp_path / "scratch"
    state = {"tick": 0}
    monkeypatch.setattr(fb, "REPO", str(root))
    monkeypatch.setattr(gate_report, "REPO", root)
    monkeypatch.setattr(gate_report, "ARTIFACTS", root / "artifacts")
    monkeypatch.setattr(gate_report, "scratch_path", lambda name: scratch / name)
    monkeypatch.setattr(fb, "sides", lambda base, after, commit: (commit + "^", commit))
    monkeypatch.setattr(fb, "rev_sha", lambda rev: (rev.rstrip("^") + ("0" * 40))[:40] if not rev.endswith("^")
                        else ("b" + rev.rstrip("^") + "0" * 40)[:40])
    monkeypatch.setattr(fb, "make_before", lambda *a, **k: None)
    monkeypatch.setattr(fb.bm, "make_estate_copy", lambda *a, **k: None)
    monkeypatch.setattr(fb, "run_nightly", lambda work, run_on, seed: {"rc": 0, "seconds": state["tick"]})
    monkeypatch.setattr(fb, "receipts_for", lambda work, run_on: {"Q1": "GREEN"})
    monkeypatch.setattr(fb, "changed_files", lambda base, after: ["scripts/x.py"])
    monkeypatch.setattr(fb, "_remove", lambda path: None)
    return root, scratch, state


def _blast(monkeypatch, commit: str, *extra: str) -> int:
    monkeypatch.setattr(sys, "argv", ["fix_blast.py", "--commit", commit, "--run-on", "2026-12-22", *extra])
    return fb.main()


def _records(root: Path):
    return sorted((root / "artifacts" / "fix_blast").glob("*.json"))


def test_plant_a_second_blast_the_same_day_does_not_replace_the_first_record(estate, monkeypatch):
    """RED on the code before the fix: both blasts wrote `<run_on>.json`, the
    second truncating the first."""
    root, _, state = estate
    assert _blast(monkeypatch, "aaaa1111") == 0
    first = _records(root)
    assert len(first) == 1
    first_bytes = first[0].read_bytes()
    state["tick"] = 5
    assert _blast(monkeypatch, "cccc2222") == 0
    recs = _records(root)
    assert len(recs) == 2, [r.name for r in recs]
    assert first[0].read_bytes() == first_bytes
    shas = {json.loads(r.read_text(encoding="utf-8"))["after_sha"][:8] for r in recs}
    assert shas == {"aaaa1111", "cccc2222"}


def test_twin_an_identical_rerun_of_one_commit_leaves_one_record_unchanged(estate, monkeypatch):
    root, scratch, _ = estate
    assert _blast(monkeypatch, "aaaa1111") == 0
    rec = _records(root)
    before = rec[0].read_bytes()
    assert _blast(monkeypatch, "aaaa1111") == 0
    assert _records(root) == rec and rec[0].read_bytes() == before
    assert not scratch.exists()


def test_a_differing_rerun_of_one_pair_keeps_the_record_and_goes_to_scratch(estate, monkeypatch):
    root, scratch, state = estate
    assert _blast(monkeypatch, "aaaa1111") == 0
    rec = _records(root)[0]
    before = rec.read_bytes()
    state["tick"] = 9
    assert _blast(monkeypatch, "aaaa1111") == 0
    assert rec.read_bytes() == before
    kept = json.loads((scratch / rec.name).read_text(encoding="utf-8"))
    assert kept["before_run"]["seconds"] == 9


def test_an_out_under_artifacts_is_guarded_and_one_elsewhere_is_written_plainly(estate, monkeypatch, tmp_path):
    root, scratch, state = estate
    named = root / "artifacts" / "fix_blast" / "cl9999_2026-12-22.json"
    named.parent.mkdir(parents=True)
    named.write_text('{"committed": true}', encoding="utf-8")
    assert _blast(monkeypatch, "aaaa1111", "--out", str(named)) == 0
    assert named.read_text(encoding="utf-8") == '{"committed": true}'
    assert (scratch / named.name).exists()
    elsewhere = tmp_path / "elsewhere" / "blast.json"
    elsewhere.parent.mkdir()
    elsewhere.write_text("old", encoding="utf-8")
    assert _blast(monkeypatch, "aaaa1111", "--out", str(elsewhere)) == 0
    assert json.loads(elsewhere.read_text(encoding="utf-8"))["after_sha"].startswith("aaaa1111")


def test_the_default_name_carries_the_day_and_both_sides():
    assert fb.record_name("2026-12-22", "cfa17842" + "0" * 32, "e2fbe9d1" + "0" * 32) == \
        "2026-12-22_cfa17842-e2fbe9d1.json"
    assert fb.record_name("2026-12-22", "cfa17842" + "0" * 32, None) == "2026-12-22_cfa17842-wt.json"
