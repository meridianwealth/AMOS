"""CL-1100 (F118): the sealed suite's hermetic lane fails tests for reasons that are not their code.

Two causes, measured in the lane's own environment (`research/cl1100/hermetic_env_repro.txt`):

  1. `gate_report._publish` wrote an exclusive sibling temporary INTO `artifacts/` before it
     learned the record already existed. `write_record`'s own contract says a record that exists
     with the same text means *"nothing is written"*; in fact a `.partial` was written and
     removed. The lane's store guard refuses that write (`LiveStoreWrite ...
     artifacts\\.mc_size_verdict_rcl467.json.<pid>-0.partial`), so every test that runs a gate
     whose record exists (cl467, cl474's size-verdict reader) saw the gate die with no output.
  2. `tests/test_cl1041_privileged_temp_entry.py` read this account's name with
     `getpass.getuser()`, which reads only the ENVIRONMENT on Windows; the lane's allow-list
     environment sets no USERNAME, so it raised `OSError: No username set in the environment`.
     The account is a property of the process token, which the tests now read.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402


def _sandbox(monkeypatch, tmp_path):
    monkeypatch.setattr(gate_report, "REPO", tmp_path)
    monkeypatch.setattr(gate_report, "ARTIFACTS", tmp_path / "artifacts")
    monkeypatch.setattr(gate_report.tempfile, "gettempdir", lambda: str(tmp_path / "tmp"))
    (tmp_path / "artifacts").mkdir()
    return tmp_path / "artifacts"


def _no_write_in(monkeypatch, folder: pathlib.Path):
    """Arm a refusal of any file created in `folder`, as the lane's store guard refuses one."""
    real = gate_report._own_temp

    def refuse(parent, stem, directory):
        if os.path.normcase(str(parent)) == os.path.normcase(str(folder)):
            raise PermissionError(f"refused: a temporary in the record's folder {parent}")
        return real(parent, stem, directory)
    monkeypatch.setattr(gate_report, "_own_temp", refuse)


def test_plant_an_existing_record_with_the_same_text_writes_nothing_beside_it(monkeypatch, tmp_path):
    """RED on HEAD: the same text re-run made a `.partial` in artifacts/ before the link refused."""
    art = _sandbox(monkeypatch, tmp_path)
    (art / "mc_x.json").write_text('{"v": 1}', encoding="utf-8")
    _no_write_in(monkeypatch, art)
    out = gate_report.write_record('{"v": 1}', "artifacts/mc_x.json")
    assert out == art / "mc_x.json"
    assert sorted(p.name for p in art.iterdir()) == ["mc_x.json"]


def test_plant_an_existing_record_with_other_text_goes_to_scratch_writing_nothing_beside_it(
        monkeypatch, tmp_path):
    """RED on HEAD: as above, on the path that keeps the record and sends the run to scratch."""
    art = _sandbox(monkeypatch, tmp_path)
    (art / "mc_x.json").write_text('{"v": 1}', encoding="utf-8")
    _no_write_in(monkeypatch, art)
    out = gate_report.write_record('{"v": 2}', "artifacts/mc_x.json")
    assert out == gate_report.scratch_path("mc_x.json")
    assert (art / "mc_x.json").read_text(encoding="utf-8") == '{"v": 1}'


def test_twin_an_absent_record_is_still_created_whole(monkeypatch, tmp_path):
    """GREEN before and after: the first run still publishes its record."""
    art = _sandbox(monkeypatch, tmp_path)
    out = gate_report.write_record('{"v": 1}', "artifacts/mc_new.json")
    assert out == art / "mc_new.json" and out.read_text(encoding="utf-8") == '{"v": 1}'
    assert sorted(p.name for p in art.iterdir()) == ["mc_new.json"]


def test_twin_a_record_made_between_the_look_and_the_link_is_still_never_replaced(monkeypatch, tmp_path):
    """GREEN before and after: the link's refusal still guards the race the look cannot see."""
    art = _sandbox(monkeypatch, tmp_path)
    real_link = os.link

    def racing_link(src, dst):
        pathlib.Path(dst).write_text('{"v": "racer"}', encoding="utf-8")
        return real_link(src, dst)
    monkeypatch.setattr(gate_report.os, "link", racing_link)
    out = gate_report.write_record('{"v": 1}', "artifacts/mc_race.json")
    assert (art / "mc_race.json").read_text(encoding="utf-8") == '{"v": "racer"}'
    assert out == gate_report.scratch_path("mc_race.json")


@pytest.mark.skipif(os.name != "nt", reason="the token read is Windows'")
def test_plant_the_account_is_read_from_the_token_with_no_name_in_the_environment(tmp_path):
    """RED on HEAD's reading: with no USERNAME (the hermetic lane's environment) the account is
    still named, and it is the owner the sweep reads for an entry this process made."""
    sys.path.insert(0, str(REPO / "tests"))
    env = {k: v for k, v in os.environ.items()
           if k.upper() not in ("USERNAME", "USER", "LOGNAME", "LNAME")}
    code = ("import sys; sys.path.insert(0, r'%s'); sys.path.insert(0, r'%s');"
            "import test_cl1041_privileged_temp_entry as T; print(T._this_account())"
            % (str(REPO), str(REPO / "tests")))
    p = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                       encoding="utf-8", timeout=120, cwd=str(tmp_path))
    assert p.returncode == 0, p.stderr[-1500:]
    name = p.stdout.strip()
    assert name
    import test_cl1041_privileged_temp_entry as T
    who, err = T._sweep().owner_of(str(tmp_path))
    assert err is None and who.lower().endswith("\\" + name.lower())
