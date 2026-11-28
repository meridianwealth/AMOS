"""F46 / CL-788 (PROVISIONAL build under ledger 0766b79b on research/R-CL788-register-shape-confirm.md,
READY at 30cefce2): the fault log's row reader, and the register-shape page on a LOSS.

The gate (scripts/mc_cl788_fault_rows_and_loss_page.py, run 2 PASS, note section 11) scored two
REFERENCE policies; these tests hold the SHIPPED functions equal to them on the gate's own worlds:

  * `rulings._fault_rows` + `rulings.misshaped_fault_rows` == REF-reader (section 10): a line matching
    `^\\|\\s*\\*\\*CL-n\\*\\*` is a fault row; cells by `id_registry._cells`, re-escaped to their written
    bytes; at FAULT_LOG_HEADER's width it is yielded, otherwise NAMED — never dropped in silence and
    never routed by a shifted index.
  * `rules.register_shape(root, vault=..., daemon_alive=...)` == REF-alarm (1c): with shared_watch
    alive, no shape page for a register that is EMPTY or carries an open shared_watch loss event (the
    loss is shared_file_loss's page); otherwise exactly as before.

Plus the two pins of section 7: the flood bound (ONE UNREADABLE queue item per register however many
rows are mis-shaped) and the writer `ruling_record.row_cells` left alone.
"""
from __future__ import annotations

import random
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.alerts import rules as RU
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import ruling_record as RR
from scripts import mc_cl788_fault_rows_and_loss_page as G

WORLDS = 40          # per seed; the gate runs 300 — these hold equality, the gate holds the clauses


def _write(vault: Path, text: str) -> str:
    d = vault / "05-build"
    d.mkdir(parents=True, exist_ok=True)
    (d / G.REG).write_text(text, encoding="utf-8", newline="\n")
    return str(vault)


@pytest.mark.parametrize("seed", [788, 789])
def test_shipped_reader_equals_the_reference_on_the_gates_worlds(tmp_path, seed):
    damaged_seen = 0
    for i in range(WORLDS):
        rng = random.Random(f"{seed}:{i}")
        text, truth, damaged = G.reader_world(rng)
        damaged_seen += len(damaged)
        vault = _write(tmp_path / f"v{i}", text)
        ref_rows, ref_named = G.ref_reader(text)
        assert [list(c) for c in RL._fault_rows(vault)] == ref_rows, f"world {seed}:{i}"
        assert [m[0] for m in RL.misshaped_fault_rows(vault)] == ref_named, f"world {seed}:{i}"
    assert damaged_seen, "the worlds must carry damage, or equality proves nothing"


def test_an_unpadded_re_render_is_read_right_not_dropped(tmp_path):
    cells = G._row(9001, "**YES** — Hussain's call on the threshold", "OPEN")
    vault = _write(tmp_path, "|" + "|".join(cells) + "|\n")
    rows = list(RL._fault_rows(vault))
    assert len(rows) == 1 and rows[0][0] == "**CL-9001**" and rows[0][9] == "OPEN"
    assert RL.misshaped_fault_rows(vault) == []


def test_a_bare_pipe_row_is_named_not_routed_by_a_shifted_index(tmp_path):
    cells = G._row(9002, "no", "OPEN")
    cells[3] = cells[3] + " |x|>2"
    vault = _write(tmp_path, G._line(cells) + "\n")
    assert list(RL._fault_rows(vault)) == []
    named = RL.misshaped_fault_rows(vault)
    assert [(m[0], m[1]) for m in named] == [("CL-9002", 1)]


def test_an_escaped_pipe_keeps_its_written_bytes(tmp_path):
    cells = G._row(9003, "no", "~~OPEN~~ FOLDED \\|a - b\\| < 0.05")
    vault = _write(tmp_path, G._line(cells) + "\n")
    (row,) = list(RL._fault_rows(vault))
    assert row[9] == "~~OPEN~~ FOLDED \\|a - b\\| < 0.05"


def test_flood_bound_one_unreadable_item_names_every_misshaped_row(tmp_path):
    lines = []
    for n in range(9100, 9112):                       # twelve mis-shaped rows, OPEN ruling rows all
        c = G._row(n, "**YES** — Hussain's call", "OPEN")
        c[2] = c[2] + " | stray"
        lines.append(G._line(c))
    lines.append(G._line(G._row(9200, "**YES** — Hussain's call", "OPEN")))  # one sound row
    vault = _write(tmp_path, "\n".join(lines) + "\n")
    items = RL._fault_log_items(vault, {}, repo=None)
    unread = [it for it in items if it.id.startswith("UNREADABLE")]
    assert len(unread) == 1
    for n in range(9100, 9112):
        assert f"CL-{n}" in unread[0].waits_on or f"CL-{n}" in unread[0].title
    assert [it.id for it in items if not it.id.startswith("UNREADABLE")] == ["CL-9200"]


def test_no_misshaped_rows_raise_no_unreadable_item(tmp_path):
    vault = _write(tmp_path, G._line(G._row(9300, "**YES** — Hussain's call", "OPEN")) + "\n")
    assert not [it for it in RL._fault_log_items(vault, {}, repo=None) if it.id.startswith("UNREADABLE")]


def test_the_writer_row_cells_is_left_alone():
    line = "| **CL-1** | a \\| b | c |"
    assert RR.row_cells(line) == line.split(" | ")


def _alarm_worlds(seed: int, n: int):
    live = Path(_live_vault(), G.REL).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for i in range(n):
            rng = random.Random(f"{seed}:{i}")
            G.reader_world(rng)                         # advance the stream exactly as the gate does
            yield (i,) + G.alarm_world(rng, live, tmp, i)


def _live_vault():
    from adaptive_apex.governance.vault_path import vault_root
    return str(vault_root())


@pytest.mark.parametrize("seed", [788])
def test_shipped_alarm_equals_the_reference_on_the_gates_worlds(seed):
    if not Path(_live_vault(), G.REL).is_file():
        pytest.skip("no live fault log to re-render from")
    checked = inhibited = 0
    for i, state, loss, alive, root, vault, da in _alarm_worlds(seed, 30):
        shipped = [c.key for c in RU.register_shape(root, vault=vault, daemon_alive=da)[0]
                   if c.key.startswith(f"register_shape:{G.REG}:")]
        unwrapped = [c for c in RU.register_shape(root, vault=vault)[0]
                     if c.key.startswith(f"register_shape:{G.REG}:")]
        ref = [c.key for c in G.ref_alarm(root, vault, da, unwrapped)]
        assert shipped == ref, f"world {seed}:{i} {state} loss={loss} alive={alive}"
        checked += 1
        inhibited += len(unwrapped) - len(ref)
    assert checked and inhibited, "the worlds must include an inhibited page"


def test_without_liveness_the_shape_alarm_is_unchanged(tmp_path):
    vault = tmp_path / "vault"
    _write(vault, "")
    root = tmp_path / "root"
    root.mkdir()
    a = [c.key for c in RU.register_shape(str(root), vault=vault)[0]]
    b = [c.key for c in RU.register_shape(str(root), vault=vault, daemon_alive=None)[0]]
    c = [c.key for c in RU.register_shape(str(root), vault=vault, daemon_alive={"shared_watch": False})[0]]
    d = [c.key for c in RU.register_shape(str(root), vault=vault, daemon_alive={"shared_watch": True})[0]]
    assert a == b == c and any(k.startswith(f"register_shape:{G.REG}:") for k in a)
    assert not any(k.startswith(f"register_shape:{G.REG}:") for k in d)


def test_evaluate_passes_the_liveness_it_holds_to_the_shape_alarm(tmp_path, monkeypatch):
    seen = {}

    def spy(root, *, vault=None, daemon_alive=None):
        seen["daemon_alive"] = daemon_alive
        return [], []
    monkeypatch.setattr(RU, "register_shape", spy)
    RU.evaluate(str(tmp_path), now=0.0, day="2026-11-20", daemon_alive={"shared_watch": True})
    assert seen == {"daemon_alive": {"shared_watch": True}}
