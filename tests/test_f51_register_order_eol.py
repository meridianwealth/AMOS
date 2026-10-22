"""F51 / CL-151 — `tools/register_order.py --write` changes the BYTES of only
the `Order` cells that move, on every register a writer meets.

The row's own proof was "a byte-identity test on a Windows write"; these are
that test and the four shapes the break test added (CRLF, which `git checkout`
writes on this machine; a writer racing the write; a line-break character
inside a cell; formatter padding). The MC gate is
`scripts/mc_f51_register_order_eol.py`.
"""
from __future__ import annotations

import os
import pathlib

import pytest

from tools import register_order as RO

HEAD = "| Seq | Order | id | Item | Status | Blocked on | Owner | Tier | Workstream |"
RULE = "|---|---|---|---|---|---|---|---|---|"


def _register(rows, eol="\n", final=True, prelude=("# Register", "")):
    lines = list(prelude) + [HEAD, RULE] + rows + ["", "tail text"]
    text = eol.join(lines)
    return text + (eol if final else "")


def _row(seq, order, status="OPEN", blocked="nothing", tier="2", ws="w"):
    return (f"| {seq} | {order} | ID-{seq} | item {seq} | {status} | {blocked} "
            f"| engineering | {tier} | {ws} |")


def _correct(rows_spec):
    """Rows with their Order cells set to what the tool computes."""
    rows = [_row(*r) for r in rows_spec]
    text = _register(rows)
    new, _changed = RO.plan_write(text)
    return [b for b, _e in RO.split_lines(new)][4:4 + len(rows)]


SPEC = [("A01", "x"), ("A02", "x", "DONE"), ("A03", "x", "OPEN", "A01"),
        ("A04", "x", "OPEN", "nothing", "1")]


@pytest.fixture
def lock(tmp_path):
    return tmp_path / "door.md.lock"


@pytest.mark.parametrize("eol", ["\r\n", "\n"])
def test_a_write_changes_the_bytes_of_ONLY_the_moved_cell_and_keeps_every_ending(
        tmp_path, lock, eol):
    rows = _correct(SPEC)
    stale = list(rows)
    stale[2] = RO._replace_cell(stale[2], 1, "77")
    p = tmp_path / "r.md"
    before = _register(stale, eol=eol).encode("utf-8")
    p.write_bytes(before)
    assert RO.write_column(p, lock=lock) == 0
    after = p.read_bytes()
    b, a = before.split(b"\n"), after.split(b"\n")
    assert len(a) == len(b)
    moved = [i for i, (x, y) in enumerate(zip(b, a)) if x != y]
    assert len(moved) == 1, moved
    assert after.count(b"\r\n") == before.count(b"\r\n")
    assert after == _register(rows, eol=eol).encode("utf-8")


def test_the_live_register_shape_survives_a_windows_write_byte_for_byte(
        tmp_path, lock):
    """The row's own proof, on a copy of the real register in BOTH endings."""
    from adaptive_apex.governance.vault_path import vault_file
    live = vault_file("05-build", "open-items.md")
    if not live.exists():
        pytest.skip("no vault on this machine")
    text = live.read_bytes().decode("utf-8")
    current, _ = RO.plan_write(text)          # whatever the column should read
    for eol in ("\n", "\r\n"):
        body = current.replace("\r\n", "\n").replace("\n", eol).encode("utf-8")
        p = tmp_path / f"live{len(eol)}.md"
        p.write_bytes(body)
        m0 = p.stat().st_mtime_ns
        assert RO.write_column(p, lock=lock) == 0
        assert p.read_bytes() == body
        assert p.stat().st_mtime_ns == m0, "a current column must write nothing"


def test_a_run_with_nothing_to_change_writes_nothing(tmp_path, lock):
    p = tmp_path / "r.md"
    p.write_bytes(_register(_correct(SPEC)).encode("utf-8"))
    m0, b0 = p.stat().st_mtime_ns, p.read_bytes()
    assert RO.write_column(p, lock=lock) == 0
    assert p.read_bytes() == b0 and p.stat().st_mtime_ns == m0


def test_a_register_that_moves_between_the_read_and_the_write_is_REFUSED(
        tmp_path, lock):
    stale = _correct(SPEC)
    stale[0] = RO._replace_cell(stale[0], 1, "9")
    p = tmp_path / "r.md"
    p.write_bytes(_register(stale).encode("utf-8"))

    def peer():
        p.write_bytes(p.read_bytes().replace(b"tail text", b"tail text PEER"))

    assert RO.write_column(p, lock=lock, _between=peer) == 2
    assert b"PEER" in p.read_bytes(), "the peer's edit must survive"
    assert b"| 9 |" in p.read_bytes(), "nothing of ours may be written"


def test_a_line_break_character_INSIDE_a_cell_does_not_shift_the_table():
    """`str.splitlines` breaks on U+2028 and form-feed; the register must not."""
    rows = _correct(SPEC)
    text = _register(rows, prelude=("# Register   note \x0c end", ""))
    assert len(RO.split_lines(text)) == text.count("\n")
    new, changed = RO.plan_write(text)
    assert changed == [] and new == text


def test_the_rewritten_cell_keeps_its_padding_and_no_other_cell_moves():
    rows = _correct(SPEC)
    padded = rows[0].replace(" | ", "    | ")
    stale = RO._replace_cell(padded, 1, "55")
    text = _register([stale] + rows[1:])
    new, changed = RO.plan_write(text)
    assert changed == ["A01"]
    line = RO.split_lines(new)[4][0]
    assert line == padded, (line, padded)


def test_an_absent_column_is_inserted_and_every_line_is_otherwise_its_old_bytes():
    rows = [_row(*r) for r in SPEC]
    drop = lambda b: b[:RO._separators(b)[1][0]] + b[RO._separators(b)[1][1]:]
    compact_rule = RULE[:-4]                   # one rule cell fewer, `|---|` form
    text = _register([drop(r) for r in rows]).replace(
        HEAD, drop(HEAD)).replace(RULE, compact_rule)
    new, changed = RO.plan_write(text)
    assert sorted(changed) == [s for s, *_ in SPEC]
    for (ob, oe), (nb, ne) in zip(RO.split_lines(text), RO.split_lines(new)):
        assert oe == ne
        if ob == compact_rule:
            assert nb.replace("|-----", "", 1) == ob
        elif ob != nb:
            assert drop(nb) == ob
    _l, header, _r, _i = RO._parse_lines([b for b, _ in RO.split_lines(new)])
    assert header[1] == RO.ORDER_COL


def test_a_row_whose_Order_cell_cannot_be_located_REFUSES_the_whole_write():
    rows = _correct(SPEC)
    broken = "| A01 | 9"                      # no closing separator
    text = _register([broken] + rows[1:])
    with pytest.raises(RO.WriteRefused):
        RO.plan_write(text)


def test_parse_reads_the_same_lines_the_writer_writes():
    text = _register(_correct(SPEC), eol="\r\n")
    lines, header, rows, idx = RO._parse_lines(
        [b for b, _e in RO.split_lines(text)])
    assert [r.seq for r in rows] == [s for s, *_ in SPEC]
    assert all(not b.endswith("\r") for b, _e in RO.split_lines(text))


def test_the_mc_gate_is_green_with_every_plant_red(tmp_path):
    import importlib.util
    path = pathlib.Path(__file__).resolve().parents[1] / "scripts" / \
        "mc_f51_register_order_eol.py"
    from adaptive_apex.governance.vault_path import vault_file
    if not vault_file("05-build", "open-items.md").exists():
        pytest.skip("no vault on this machine")
    spec = importlib.util.spec_from_file_location("mc_f51", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main(["--out", str(tmp_path / "out.json")]) == 0
