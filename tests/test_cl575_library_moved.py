"""F141 / CL-575, the last step of R-CL575-1 (ledger addendum 1089, clause iv):
the two library files move into the legend folder once the adopted release reads
the frozen record (release r20261111-b88fad4, adopted 2026-11-11). Plants and
twin by name; `scripts/mc_cl575_library_looks.py` stays the gate.
"""
from __future__ import annotations

import pathlib

import pytest

import scripts.freeze_library_looks as fz
import scripts.mc_cl575_library_looks as gate
from adaptive_apex.research import family_scope as fs

ROOT = pathlib.Path(gate.ROOT)
OLD = ("data/specifications/section_e_library_2026-08-25.json",
       "ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx")
MOVED = ("legend/library_retired_2026-11-13/section_e_library_2026-08-25.json",
         "legend/library_retired_2026-11-13/ARCHIVE_Strategy_Scorecard_v1.7_LLM_panel.xlsx")


@pytest.mark.parametrize("argv", [["--write"], ["--prove", "491956ca"]])
def test_plant_the_freezer_refuses_by_name_before_it_reads_the_moved_source(
        argv, tmp_path, monkeypatch):
    """The freezer was the one reader left of the specification file. With the
    file in the legend folder it must refuse by the ruling, never fail on a
    missing path or read a source the legend rule says is not a reference."""
    monkeypatch.setattr(fz, "ROOT", str(tmp_path))
    with pytest.raises(SystemExit, match="R-CL575-1"):
        fz.main(argv + ["--out", str(tmp_path / "proof.json")])
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("old,moved", list(zip(OLD, MOVED)))
def test_plant_each_library_file_sits_in_the_legend_folder_not_at_its_old_path(old, moved):
    # ~~assert (ROOT / moved).exists(), moved~~
    # F74 / CL-855 (session A6, 2026-11-18): the move is a fact about the COMMITTED tree, so it is read there.
    # Release and sealed exports leave `legend/` out by design (release.EXCLUDE_TREES; sealed_suite marks it
    # skip-worktree), so an on-disk read failed in the promotion's hermetic lane (seq 14) and in a sealed run at
    # a511abce, while the file was committed where it belongs. Reproduced before the change: 2 of these nodes failed
    # in `tools/sealed_suite.py --lanes hermetic` at a511abce.
    import subprocess
    from adaptive_apex.governance.git_env import scrubbed

    def committed(path):
        r = subprocess.run(["git", "cat-file", "-e", f"HEAD:{path}"], cwd=str(ROOT), env=scrubbed(),
                           capture_output=True, text=True)
        if r.returncode not in (0, 128) or "not a git repository" in r.stderr:
            pytest.skip(f"no git history at {ROOT}: the move is a fact about the committed tree ({r.stderr[:80]})")
        return r.returncode == 0
    assert not (ROOT / old).exists(), old
    assert not committed(old), f"{old} is still committed at its old path"
    assert committed(moved), f"{moved} is not committed in legend/"


def test_twin_the_looks_read_the_pinned_table_with_the_source_gone():
    """The move must not move the bar: the F04 table still hashes to the pin."""
    assert not (ROOT / OLD[0]).exists()
    table = fs.prior_library_looks(str(ROOT))
    assert fz.table_digest(table) == gate.PINNED["f04_today_sha256"]
