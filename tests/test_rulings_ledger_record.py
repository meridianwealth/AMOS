"""CL-307 act 2: the sitting reads the LEDGER's RULINGS lines, report-only.

`rulings.ledger_contradictions` lists OPEN fault rows that a ledger addendum
rules whole, with a verbatim quote, while their Needs-a-ruling cell does not
say RULED. `queue` is UNCHANGED.

On the real queue (2026-10-17), addendum 767 rules CL-45 and CL-51 as option
(D), and the choice after (D) is still Hussain's (amos-assistant). Retiring on
the ledger line would have been a false retirement that no wording guard can
exclude, so the pre-registration's refutation clause made this act report-only.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.alerts import rulings as RL

HEADER = ("| Id | Fault | Where | Today | Evidence | Why | Owner | Needs a ruling | Register | Status |\n"
          "|---|---|---|---|---|---|---|---|---|---|\n")


def _row(cid, needs, status="OPEN"):
    return f"| **{cid}** | f | `x.py` | t | e | w | eng | {needs} | — | {status} |\n"


def _world(tmp_path: Path, rows: str, ledger: str):
    vault = tmp_path / "vault"
    (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "open-items.md").write_text(HEADER + rows, encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
    return str(repo), str(vault)


def _add(n, segs, quote='*"yes"*'):
    return (f"## Addendum {n} — x\n\n**Ruled (Hussain, verbatim):** {quote}\n\n"
            f"RULINGS: {segs}; none asked; none self-resolved.\n\n")


def _ids(repo, vault):
    return [x["id"] for x in RL.ledger_contradictions(repo, vault)]


def test_S1_ruled_in_the_ledger_with_an_unreadable_cell_is_listed(tmp_path):
    repo, vault = _world(tmp_path, _row("CL-901", "RULED 2026-10-16 by Hussain (...)"),
                         _add(9001, "one ruled by Hussain 2026-10-16, verbatim above (CL-901, option (a))"))
    assert _ids(repo, vault) == ["CL-901"]


def test_S1_a_recorded_cell_is_not_listed(tmp_path):
    cell = '**YES** — x *Dated note 2026-10-16 (Hussain, via a):* RULED (ledger addendum 9001): "yes".'
    repo, vault = _world(tmp_path, _row("CL-901", cell),
                         _add(9001, "one ruled by Hussain 2026-10-16, verbatim above (CL-901)"))
    assert _ids(repo, vault) == []


def test_S2_a_cell_saying_ruled_with_no_ledger_ruling_is_not_listed(tmp_path):
    repo, vault = _world(tmp_path, _row("CL-902", "**YES** — x"), _add(9001, "one ruled by Hussain (CL-999)"))
    assert _ids(repo, vault) == []


def test_S3_a_ruling_id_of_a_row_never_lists_it(tmp_path):
    repo, vault = _world(tmp_path, _row("CL-48", "**YES** — links"),
                         _add(764, "one ruled by Hussain 2026-10-16, verbatim above (R-CL48-1 as the design)"))
    assert _ids(repo, vault) == []


def test_S4_ids_match_exactly(tmp_path):
    rows = _row("CL-27", "**YES** — a") + _row("CL-279", "**YES** — b")
    repo, vault = _world(tmp_path, rows, _add(9001, "one ruled by Hussain (CL-279)"))
    assert _ids(repo, vault) == ["CL-279"]
    repo, vault = _world(tmp_path / "b", rows, _add(9001, "one ruled by Hussain (CL-27)"))
    assert _ids(repo, vault) == ["CL-27"]


def test_S5_none_ruled_partial_and_unquoted_list_nothing(tmp_path):
    led = (_add(9001, "none ruled by Hussain (CL-903)")
           + _add(9002, "one ruled by Hussain (CL-903, link 1 of four)")
           + _add(9003, "one ruled by Hussain (CL-903; the rest still owed)")
           + _add(9004, "one ruled by Hussain (CL-903)", quote="yes, unquoted"))
    repo, vault = _world(tmp_path, _row("CL-903", "**YES** — x"), led)
    assert _ids(repo, vault) == []


def test_S6_a_cell_that_cites_the_addendum_and_says_part_is_open_is_not_a_contradiction(tmp_path):
    """The writer's `--still-open` form (CL-45 / CL-51 on 767's option (D), 2026-10-19): the cell
    reads OWED by its own words and cites the addendum; the two owners agree."""
    cell = ('**YES** — the merge line *Dated note 2026-10-16 (Hussain, via a):* RULED (ledger addendum 9001): '
            '"yes"; option (D) is the step; the merge line is still open and his.')
    repo, vault = _world(tmp_path, _row("CL-906", cell),
                         _add(9001, "one ruled by Hussain 2026-10-16, verbatim above (CL-906: option (D))"))
    assert RL.ruling_cell(cell)[0] == RL.OWED
    assert _ids(repo, vault) == []
    # the twin: the same cell citing ANOTHER addendum is still a contradiction
    other = cell.replace("addendum 9001", "addendum 8999")
    repo, vault = _world(tmp_path / "b", _row("CL-906", other),
                         _add(9001, "one ruled by Hussain 2026-10-16, verbatim above (CL-906: option (D))"))
    assert _ids(repo, vault) == ["CL-906"]


def test_a_closed_row_is_not_listed(tmp_path):
    repo, vault = _world(tmp_path, _row("CL-904", "**YES** — x", status="FIXED"),
                         _add(9001, "one ruled by Hussain (CL-904)"))
    assert _ids(repo, vault) == []


def test_report_only_the_queue_is_unchanged(tmp_path):
    repo, vault = _world(tmp_path, _row("CL-905", "**YES** — x"),
                         _add(9001, "one ruled by Hussain 2026-10-16, verbatim above (CL-905)"))
    assert _ids(repo, vault) == ["CL-905"]
    # the fault log's half of `queue` (the register half needs a Seq table): still queued
    assert "CL-905" in {i.id for i in RL._fault_log_items(vault, {}, repo)}
