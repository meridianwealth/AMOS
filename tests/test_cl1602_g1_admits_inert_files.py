"""F249 / CL-1602 and CL-1079: G1 admits, beside a gate in its own commit, a file PROVEN unable to change what
the gate runs, and nothing else.

CL-1602 (measured 2026-12-23 by A4, F118 / CL-1468): research/R-CL1468-2's gate commit 86bb2c5c carried the
gate and its own commit-message file research/cl1468/commit_msg_gate_repair.txt; G1 read "the gate is
committed alone" and the complete round-2 result (cccd34fd) was held NOT READY. The cure taken was a
docstring-only re-commit (c5213cd7) and a third 10-hour run.

CL-1079 (measured 2026-12-04 by A6, F104 / CL-1073): the commit guard REQUIRES a new gate's NON_RECORD_SITES
entry in gate_report.py in the gate's own commit (8157d7a5); G1 then read that commit as not alone.

RED plants: each of the two shapes, in a scratch git repository, reads no G1 finding, and the admitted file is shown
in the verdict. GREEN twins: the same path with a file that is NOT proven inert (a second script; a message
file that differs from the message; a gate_report edit outside the table, or one keyed to another gate, or
an entry for a gate that reads the table) keeps its G1 finding. (A scratch note is first committed today, so
R1's re-fetch obligation also reads; only G1 is this row's.) The live-store plant reads R-CL1468-2 at
its round-2 results commit. Research note: research/R-CL1602-g1-inert-admission.md.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import ask_readiness as AR
from adaptive_apex.governance import git_env

NOTE = "research/R-DEMO.md"
GATE = "scripts/mc_demo.py"
MSGF = "research/demo/commit_msg_gate.txt"
GR = "adaptive_apex/governance/gate_report.py"

S1 = "# R-DEMO\n\n## Step 1 — break every option alone\nO1 breaks at X; O2 breaks at Y.\n"
S2 = ('\n## Step 2 — sources, graded\n| A | Claesen 2021 (full text) | *"Vague preregistration plans allow '
      'for too much wiggle room"* |\n')
S3 = "\n## Step 3 — refine\nThe recommendation is O2, because O1 breaks at X.\n"
P = f"\n## Step 4 — PRE-REGISTRATION\nGate: `{GATE}`. Seeds 1, 2.\n"
GR_HEAD = ('"""gate report."""\nX = 1\n\nNON_RECORD_SITES = {\n'
           "    'scripts/mc_old.py': {'open(a)': 'a temp file'},\n}\n\nY = 2\n")
GR_WITH_GATE = GR_HEAD.replace("}\n\nY", f"    '{GATE}': {{'open(t)': 'its temp dir'}},\n}}\n\nY")
GATE_SRC = 'print("gate")\n'
MESSAGE = ("R-DEMO step 4 gate, committed alone after the pre-registration.\n\n"
           "Tests: none run (a gate).")
TRAILERS = "\nCommit-Session: A0\nSession-Observed: A0 (declared, pid 1)\n"


def _git(d: Path, *a: str) -> str:
    return git_env.run_scratch(["git", *a], cwd=d, text=True, encoding="utf-8",
                               env=git_env.scratch_env(d)).stdout


def _commit(d: Path, files: dict, message: str) -> str:
    for path, text in files.items():
        p = d / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
        _git(d, "add", path)
    mf = d.parent / f"msg_{abs(hash(message)) % 10**8}.txt"
    mf.write_bytes(message.encode("utf-8"))
    _git(d, "commit", "-q", "-F", str(mf))
    return _git(d, "rev-parse", "HEAD").strip()


def _repo(tmp_path: Path, gate_files: dict, gate_message: str = MESSAGE + TRAILERS,
          head_files: dict = None) -> Path:
    d = tmp_path / "repo"
    d.mkdir()
    _git(d, "init", "-q")
    _git(d, "config", "user.email", "t@example.invalid")
    _git(d, "config", "user.name", "t")
    _git(d, "config", "core.autocrlf", "false")
    _commit(d, {GR: GR_HEAD, "README": "x\n", **(head_files or {})}, "base")
    text = S1
    _commit(d, {NOTE: text}, "step 1")
    text += S2
    _commit(d, {NOTE: text}, "step 2")
    text += S3
    _commit(d, {NOTE: text}, "step 3")
    text += P
    psha = _commit(d, {NOTE: text}, "pre-registration")
    _commit(d, gate_files, gate_message)
    text += f"\n## Step 4 — RESULTS (pre-registration {psha[:8]}; gate `{GATE}`)\nGREEN.\n"
    _commit(d, {NOTE: text}, "results")
    return d


def _g1(v):
    return [f for f in v.findings if f.startswith("G1:")]


# ------------------------------------------------------------------ CL-1602: the commit's own message file
def test_red_plant_a_gate_beside_its_own_message_file_reads_ready_cl1602(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, MSGF: MESSAGE + "\n"})
    v = AR.check(d, NOTE)
    assert not _g1(v), v.findings
    assert MSGF in str(v.facts.get("admitted")), v.facts
    assert "message" in str(v.facts.get("admitted"))


def test_red_plant_message_file_with_crlf_endings_reads_ready_cl1602(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, MSGF: (MESSAGE + "\n").replace("\n", "\r\n")})
    assert not _g1(AR.check(d, NOTE))


def test_green_twin_a_second_script_beside_the_gate_stays_not_ready_cl1602(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, "scripts/helper.py": "X = 1\n"})
    v = AR.check(d, NOTE)
    assert not v.ready
    assert any("scripts/helper.py" in f and "committed alone" in f for f in _g1(v)), v.findings


def test_green_twin_a_text_file_that_is_not_the_message_stays_not_ready_cl1602(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, MSGF: MESSAGE.replace("alone", "ALONE") + "\n"})
    v = AR.check(d, NOTE)
    assert not v.ready
    assert any(MSGF in f for f in _g1(v)), v.findings


def test_green_twin_message_followed_by_prose_not_trailers_stays_not_ready_cl1602(tmp_path):
    # the file is a PREFIX of the message, but what follows it is not a trailer block
    d = _repo(tmp_path, {GATE: GATE_SRC, MSGF: MESSAGE + "\n"},
              gate_message=MESSAGE + "\nAnd a second paragraph the file does not carry.\n")
    assert _g1(AR.check(d, NOTE))


def test_green_twin_message_file_the_gate_reads_stays_not_ready_cl1602(tmp_path):
    src = f'open("{MSGF}").read()\n'
    d = _repo(tmp_path, {GATE: src, MSGF: MESSAGE + "\n"})
    v = AR.check(d, NOTE)
    assert not v.ready
    assert any(MSGF in f for f in _g1(v)), v.findings


def test_green_twin_a_message_file_that_is_code_stays_not_ready_cl1602(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, "scripts/msg.py": MESSAGE + "\n"})
    assert _g1(AR.check(d, NOTE))


# ------------------------------------------------------------------ CL-1079: the guard-required table entry
def test_red_plant_a_gate_beside_its_own_non_record_sites_entry_reads_ready_cl1079(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, GR: GR_WITH_GATE})
    v = AR.check(d, NOTE)
    assert not _g1(v), v.findings
    assert GR in str(v.facts.get("admitted")), v.facts
    assert "NON_RECORD_SITES" in str(v.facts.get("admitted"))


def test_green_twin_gate_report_edited_outside_the_table_stays_not_ready_cl1079(tmp_path):
    d = _repo(tmp_path, {GATE: GATE_SRC, GR: GR_WITH_GATE.replace("Y = 2", "Y = 3")})
    v = AR.check(d, NOTE)
    assert not v.ready
    assert any(GR in f for f in _g1(v)), v.findings


def test_green_twin_an_entry_keyed_to_another_gate_stays_not_ready_cl1079(tmp_path):
    other = GR_WITH_GATE.replace(f"'{GATE}'", "'scripts/mc_other.py'")
    d = _repo(tmp_path, {GATE: GATE_SRC, GR: other})
    assert _g1(AR.check(d, NOTE))


def test_green_twin_an_existing_entry_changed_stays_not_ready_cl1079(tmp_path):
    changed = GR_WITH_GATE.replace("'a temp file'", "'a temp file, reworded'")
    d = _repo(tmp_path, {GATE: GATE_SRC, GR: changed})
    assert _g1(AR.check(d, NOTE))


def test_green_twin_a_gate_that_reads_the_table_stays_not_ready_cl1079(tmp_path):
    src = "from adaptive_apex.governance import gate_report as g\nprint(len(g.NON_RECORD_SITES))\n"
    d = _repo(tmp_path, {GATE: src, GR: GR_WITH_GATE})
    v = AR.check(d, NOTE)
    assert not v.ready
    assert any(GR in f for f in _g1(v)), v.findings


# ------------------------------------------------------------------ the reader is optional; without it, G1 as it was
def test_without_an_admission_reader_g1_reads_as_before():
    steps = [("1000000a", S1), ("2000000a", S2), ("3000000a", S3), ("5000000a", P),
             ("7000000a", f"\n## Step 4 — RESULTS (pre-registration 5000000a; gate `{GATE}`)\nGREEN.\n")]
    commits, text = [], ""
    for sha, add in steps:
        text += add
        commits.append(AR.Commit(sha=sha, message=f"commit {sha}", text=text))
    order = ["1000000a", "2000000a", "3000000a", "5000000a", "6000000a", "7000000a"]

    def gates(path):
        return AR.GateCommit(path=path, commits=(("6000000a", (GATE, MSGF)),))
    v = AR.judge(NOTE, commits, gates, lambda a, b: order.index(a) < order.index(b))
    assert not v.ready
    assert any(MSGF in f for f in _g1(v))


# ------------------------------------------------------------------ the live store: A4's round-2 result
def test_red_plant_live_r_cl1468_2_round_two_g1_admits_its_message_file_cl1602():
    root = Path(__file__).resolve().parents[1]
    try:
        subprocess.run(["git", "-C", str(root), "cat-file", "-e", "cccd34fd^{commit}"], check=True,
                       capture_output=True, env=git_env.scrubbed())
    except subprocess.CalledProcessError:
        pytest.skip("this clone does not carry cccd34fd")
    v = AR.check(root, "research/R-CL1468-2-j5-moving-level-four-steps.md", "cccd34fd")
    assert not [f for f in _g1(v) if "commit_msg_gate_repair.txt" in f], v.findings
    assert "research/cl1468/commit_msg_gate_repair.txt" in str(v.facts.get("admitted")), v.facts
