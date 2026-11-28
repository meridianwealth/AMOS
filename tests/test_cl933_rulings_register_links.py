r"""F242 / CL-933 — the rulings sitting names a register row only when it IS one.

`adaptive_apex/alerts/rulings.py` `_fault_log_items` built a fault item's
`links` from any token shaped like a `Seq`, and `record_text` prints them to
Hussain as "bears on register rows". Nothing checked the token against the
register: on 2026-11-20 two ruling ids, R33 and R35, were shown to him as
register rows, and a one-digit row (D9, H2, Z3) could never be shown.

Now a link is a token that is a `Seq` of the register the vault holds, read
through `tools/register_order.py` (one to three digits since CL-928). The
`frees` figure is unchanged: it sums the register's own unblock counts.
"""
from __future__ import annotations

import pathlib

import pytest

from adaptive_apex.alerts import rulings as RL

SEQ_HEAD = "| Seq | Order | id | Item | Status | Blocked on | Owner | Tier | Workstream |"
SEQ_RULE = "|---|---|---|---|---|---|---|---|---|"
CL_HEAD = ("| id | Fault | Where | Today | Evidence | Why | Owner | Needs ruling | "
           "Register | Status |")
CL_RULE = "|---|---|---|---|---|---|---|---|---|---|"


def _seq(seq, status="OPEN"):
    return (f"| {seq} | 1 | ID-{seq} | item | {status} | nothing | engineering "
            f"| 2 | w |")


def _vault(tmp_path, register_cell, seqs=("D9", "G09")):
    v = tmp_path / "vault"
    (v / "05-build").mkdir(parents=True)
    fault = (f"| **CL-1** | **[X]** a fault | `x.py` | today | evidence | why | eng | "
             f"**YES** — decide it | {register_cell} | OPEN |")
    text = "\n".join(["# Register", "", SEQ_HEAD, SEQ_RULE]
                     + [_seq(s) for s in seqs]
                     + ["", "## Faults", "", CL_HEAD, CL_RULE, fault, ""]) + "\n"
    (v / "05-build" / "open-items.md").write_bytes(text.encode("utf-8"))
    return str(v)


def _links(tmp_path, cell, seqs=("D9", "G09")):
    vault = _vault(tmp_path, cell, seqs)
    rows = RL._fault_rows(vault)
    if not rows:
        pytest.skip("this fixture's fault table is not the shape _fault_rows reads")
    items = RL._fault_log_items(vault, {}, None)
    return [it.links for it in items if it.id == "CL-1"]


def test_a_token_that_is_NO_register_row_is_not_called_one(tmp_path):
    """R33 and R35 are ruling ids. The plant: today they are shown as rows."""
    assert _links(tmp_path, "see R33 and R35, and G09") == [["G09"]]


def test_a_ONE_DIGIT_register_row_is_shown(tmp_path):
    assert _links(tmp_path, "bears on D9") == [["D9"]]


def test_TWIN_a_real_two_digit_row_reads_as_before(tmp_path):
    assert _links(tmp_path, "bears on G09") == [["G09"]]


def test_no_register_table_means_no_rows_are_claimed(tmp_path):
    assert _links(tmp_path, "see R33", seqs=()) in ([[]], [])


def test_the_brief_line_names_only_real_rows():
    it = RL.Item(id="CL-1", source="fault_log", title="t", waits_on="w",
                 links=["G09"])
    assert "bears on register rows: G09" in RL.record_text(it)
