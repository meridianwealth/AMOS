"""CL-1570 and CL-1571 (F35-SITTING-RULING-ROUTE): how `ruling_record` writes the vault
register's working copy.

CL-1570: the working-copy write read the register, built the ruled cells onto it, spent
about 2.5 s proving the result (measured, research/cl_f35_wc/measure_wc_window.out) and
then replaced the WHOLE file, holding no lock and comparing nothing. A row the fault door
inserted in that window was erased (CL-1567, 2026-12-23 03:17Z). It now writes under the
door's own lock (`fault_intake.door_lock`) and compares the bytes on disk before the
replace, rebuilding onto them when a writer outside the lock moved them.

CL-1571: `commit` wrote the working copy BEFORE it checked vault HEAD and before the
commit route landed, so a refusal left ruled cells in the working copy that HEAD did not
carry (CL-100, CL-894, CL-1154). It now checks HEAD and lands first; the working copy is
written only once the commit exists.

The end-to-end tests run on a throwaway git repo holding a copy of the real register at
vault HEAD, as tests/test_record_ruling.py does. The real vault is never written, and the
door lock used is a temporary file, never the live one.
"""
from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance import git_env
from adaptive_apex.governance import register_shape as RS
from adaptive_apex.governance import ruling_record as RR
from adaptive_apex.governance import safe_commit as SC
from adaptive_apex.governance.vault_path import vault_root

REPO = Path(__file__).resolve().parents[1]
VAULT = vault_root()

BLOCK = (
    "## Addendum 99001 — fixture\n\n**Ruled (Hussain, verbatim):** *\"yes, do it\"*\n\n"
    "RULINGS: one ruled by Hussain 2026-10-17, verbatim above (CL-279: option (a); CL-27 is not it); "
    "none asked; none self-resolved.\nFILES: none.\n")


def _real_register() -> str:
    r = subprocess.run(["git", "-C", str(VAULT), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"],
                       capture_output=True, env=git_env.scrubbed())
    if r.returncode != 0:
        pytest.skip("the vault is not mounted")
    return r.stdout.decode("utf-8")


@pytest.fixture(scope="module")
def register():
    text = _real_register()
    for line in text.split("\n"):
        c = line.split(" | ")
        if line.startswith("| **CL-") and len(c) == 10 and c[9].strip(" |").upper().startswith("OPEN") \
                and RL.ruling_cell(c[7])[0] == RL.OWED and RR._lead_ok(c[7]):
            return text, c[0].strip("| *")
    pytest.skip("no OPEN row reads OWED today")


@pytest.fixture
def world(register, tmp_path, monkeypatch):
    text, row = register
    vault = tmp_path / "vault"
    (vault / "05-build").mkdir(parents=True)
    (vault / RR.OPEN_ITEMS_REL).write_bytes(text.encode("utf-8"))
    for args in (["init", "-q"], ["config", "user.name", "t"], ["config", "user.email", "t@t"],
                 ["config", "core.autocrlf", "false"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        subprocess.run(["git", "-C", str(vault), *args], check=True, env=git_env.scrubbed())
    repo = tmp_path / "repo"
    repo.mkdir()
    led = (REPO / "MILESTONE_LEDGER.md").read_text(encoding="utf-8")
    (repo / "MILESTONE_LEDGER.md").write_text(led + "\n\n" + BLOCK.replace("CL-279", row), encoding="utf-8")
    lock = tmp_path / "door" / "fault_log.md.lock"
    monkeypatch.setattr(FI, "DOOR_LOCK", lock)          # never the live door lock
    from adaptive_apex.governance import door_lock as DL
    monkeypatch.setattr(DL, "DOOR_LOCK", lock)          # its owner, which ruling_record reads
    p = RR.plan(str(repo), str(vault), 99001, [row], on="2026-10-17", by="t")
    assert p.changed == [row]
    return {"vault": vault, "repo": repo, "row": row, "text": text, "plan": p, "lock": lock,
            "wc": vault / RR.OPEN_ITEMS_REL}


def _head(vault) -> str:
    return subprocess.run(["git", "-C", str(vault), "show", f"HEAD:{RR.OPEN_ITEMS_GIT}"], capture_output=True,
                          check=True, env=git_env.scrubbed()).stdout.decode("utf-8")


def _door_row(text: str) -> str:
    n = max(int(l.split("**CL-")[1].split("**")[0]) for l in text.split("\n") if l.startswith("| **CL-")) + 1
    return (f"| **CL-{n}** | **[GOVERNANCE]** a door row landed in the window | `x.py` | t | t | t | eng | no "
            f"| — | OPEN |")


def _insert_door_row(wc: Path) -> str:
    text = wc.read_bytes().decode("utf-8")
    row = _door_row(text)
    new, _at = FI.insert_row(text, row)
    wc.write_bytes(new.encode("utf-8"))
    return row


def _cell(text: str, row: str) -> str:
    return RR.row_cells(RR.find_row(text, row)[1])[RR.NEEDS_COL]


# ------------------------------------------------------------------ CL-1570
def test_cl1570_red_a_door_row_written_inside_the_window_survives_the_ruling_write(world, monkeypatch):
    """RED plant: a writer outside the lock inserts a row while the write is proving its bytes."""
    real, fired = RS.diagnose, []

    def diagnose_with_a_door_write(t):
        if not fired:
            fired.append(_insert_door_row(world["wc"]))
        return real(t)

    monkeypatch.setattr(RS, "diagnose", diagnose_with_a_door_write)
    RR.write_working_copy(str(world["vault"]), world["plan"])
    after = world["wc"].read_bytes().decode("utf-8")
    assert fired and fired[0] in after.split("\n"), "the door's row was erased by the ruling write"
    assert _cell(after, world["row"]) == world["plan"].cells[world["row"]][1]


def test_cl1570_green_twin_with_no_other_writer_only_the_named_cell_moves(world):
    RR.write_working_copy(str(world["vault"]), world["plan"])
    after = world["wc"].read_bytes().decode("utf-8")
    diff = [(x, y) for x, y in zip(world["text"].split("\n"), after.split("\n")) if x != y]
    assert len(after.split("\n")) == len(world["text"].split("\n"))
    assert len(diff) == 1 and diff[0][0].startswith(f"| **{world['row']}** |")


def test_cl1570_red_the_write_waits_for_the_door_lock(world):
    """RED plant: while the door holds its lock, the ruling write does not touch the file."""
    held, release, done = threading.Event(), threading.Event(), threading.Event()

    def door():
        with FI.door_lock(world["lock"]):
            held.set()
            release.wait(10)

    t = threading.Thread(target=door)
    t.start()
    assert held.wait(10)
    w = threading.Thread(target=lambda: (RR.write_working_copy(str(world["vault"]), world["plan"]), done.set()))
    w.start()
    time.sleep(4.0)                       # longer than the measured ~2.5 s window
    during = world["wc"].read_bytes().decode("utf-8")
    release.set()
    t.join(10)
    w.join(30)
    assert during == world["text"], "the ruling write replaced the register while the door held its lock"
    assert done.is_set()
    assert _cell(world["wc"].read_bytes().decode("utf-8"), world["row"]) == world["plan"].cells[world["row"]][1]


def test_cl1570_a_writer_that_never_settles_is_refused_with_nothing_written(world, monkeypatch):
    """The compare-before-replace is bounded: a file moving on every attempt is refused, by name."""
    real = RS.diagnose
    rows = []

    def always_moving(t):
        rows.append(_insert_door_row(world["wc"]))
        return real(t)

    monkeypatch.setattr(RS, "diagnose", always_moving)
    with pytest.raises(RR.RulingRefused, match="changed"):
        RR.write_working_copy(str(world["vault"]), world["plan"])
    after = world["wc"].read_bytes().decode("utf-8")
    assert all(r in after.split("\n") for r in rows)          # every outside row kept
    assert _cell(after, world["row"]) == world["plan"].cells[world["row"]][0]


# ------------------------------------------------------------------ CL-1571
def test_cl1571_red_a_moved_head_leaves_the_working_copy_untouched(world):
    p = world["plan"]
    p.head = "0" * 40
    with pytest.raises(RR.RulingRefused, match="HEAD moved"):
        RR.commit(str(world["vault"]), p, message="test\n")
    assert world["wc"].read_bytes().decode("utf-8") == world["text"]


def test_cl1571_red_a_commit_route_refusal_leaves_the_working_copy_untouched(world, monkeypatch):
    real_plan = SC.plan

    def refusing(*a, **k):
        sp = real_plan(*a, **k)
        sp.reasons = list(sp.reasons) + ["planted refusal"]
        return sp

    monkeypatch.setattr(SC, "plan", refusing)
    with pytest.raises(RR.RulingRefused, match="planted refusal"):
        RR.commit(str(world["vault"]), world["plan"], message="test\n")
    assert world["wc"].read_bytes().decode("utf-8") == world["text"]
    assert _head(world["vault"]) == world["text"]


def test_cl1571_green_twin_a_landed_ruling_is_on_head_and_in_the_working_copy_with_a_peer_row_kept(world):
    peer = _insert_door_row(world["wc"])                   # a peer's uncommitted door row
    sha = RR.commit(str(world["vault"]), world["plan"], message="test\n")
    assert sha
    want = world["plan"].cells[world["row"]][1]
    wc, head = world["wc"].read_bytes().decode("utf-8"), _head(world["vault"])
    assert _cell(head, world["row"]) == want and _cell(wc, world["row"]) == want
    assert peer in wc.split("\n") and peer not in head.split("\n")


def test_cl1571_a_refusal_after_an_outside_write_restores_only_the_named_row(world, monkeypatch):
    """The restore when a writer outside the lock moved the file during the landing: the named
    row goes back to its line before the write, and the outside writer's row is kept."""
    real_plan, outside = SC.plan, []

    def write_then_refuse(*a, **k):
        outside.append(_insert_door_row(world["wc"]))
        sp = real_plan(*a, **k)
        sp.reasons = list(sp.reasons) + ["planted refusal"]
        return sp

    monkeypatch.setattr(SC, "plan", write_then_refuse)
    with pytest.raises(RR.RulingRefused, match="planted refusal"):
        RR.commit(str(world["vault"]), world["plan"], message="test\n")
    after = world["wc"].read_bytes().decode("utf-8")
    assert outside[0] in after.split("\n")
    assert RR.find_row(after, world["row"])[1] == RR.find_row(world["text"], world["row"])[1]
    assert after.replace(outside[0] + "\n", "") == world["text"]
