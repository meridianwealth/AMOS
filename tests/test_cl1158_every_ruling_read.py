"""CL-1158 (F168): the ruled-decision reader reads EVERY dated ruling of his on a register row, not only the
newest, and reads it whatever the row's `Needs a ruling` lead now says.

THE GAP (R3): `earned_authority.decisions_from_vault` returned one Decision per row whose cell classed RULED or
DEFERRED, built from the NEWEST ruling disposition. A row he ruled on twice counted once (a CHANGE followed by
a later "yes" was never seen by graduation's clause (ii)), and a row whose lead was later written `no` lost
every ruling on it. Measured 2026-12-11 on the vault working copy: 157 decisions read against 187 dated RULED
dispositions on RULED/DEFERRED rows and 16 more on rows of other classes (research/R-CL1158-every-ruling-read.md).

THE PLANTS (`test_plant_*`, RED on 52c98704): a CHANGE before a later accept, two questions ruled apart, and a
ruling on a `no`-lead row. THE TWINS (`test_twin_*`): a row ruled once reads exactly as before; a
self-resolved provisional disposition and a session's note are not his ruling; and the cell's own class
(`rulings.ruling_cell`) agrees with the reader on the disposition that decided it.
"""
from __future__ import annotations

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import earned_authority as EA

HEAD = """# Open items

## Open items in the creation loop — the fault log

| ID | Fault | Where | What happens today | Evidence | Why it matters/proposal | Owner | Needs a ruling | Register row | Status |
|---|---|---|---|---|---|---|---|---|---|
"""


def _row(cid, needs, status="OPEN"):
    return f"| **{cid}** | a fault | `t.py` | ok | none | RECOMMEND: tidy it | eng | {needs} | — | {status} |\n"


def _disp(day, words, addendum):
    return f' *Dated disposition {day} (Hussain, via amos-assistant): RULED (ledger addendum {addendum}): "{words}".*'


def _vault(tmp_path, rows):
    vault = tmp_path / "vault"; (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "open-items.md").write_text(HEAD + "".join(rows), encoding="utf-8")
    return str(vault)


def _read(tmp_path, rows):
    return [(d.id, d.his_words, d.day) for d in EA.decisions_from_vault(_vault(tmp_path, rows))]


def test_plant_a_change_before_a_later_accept_is_read_and_returns_the_class(tmp_path):
    needs = "**YES** — adopt it?" + _disp("2026-12-04", "dont adopt it, so your recommendation basically", 1609) \
        + _disp("2026-12-04", "yes", 1630)
    got = _read(tmp_path, [_row("CL-695", needs)])
    assert got == [("CL-695", "dont adopt it, so your recommendation basically", "2026-12-04"),
                   ("CL-695", "yes", "2026-12-04")]
    kinds = [EA.answer_kind(w) for _i, w, _d in got]
    assert kinds == [EA.CHANGE, EA.ACCEPT]


def test_plant_two_questions_ruled_apart_are_two_decisions(tmp_path):
    needs = ('**YES** — two questions' + _disp("2026-12-02", "yes", 1536)[:-2]
             + '; q2 still open.*' + _disp("2026-12-02", "no", 1537))
    got = _read(tmp_path, [_row("CL-875", needs)])
    assert [w for _i, w, _d in got] == ["yes", "no"]


def test_plant_a_ruling_on_a_row_whose_lead_now_reads_no_is_still_his_ruling(tmp_path):
    needs = "no — none owed now" + _disp("2026-12-11", "adopt", 1687)
    assert RL.ruling_cell(needs)[0] == RL.NOT_OWED
    assert _read(tmp_path, [_row("CL-1247", needs)]) == [("CL-1247", "adopt", "2026-12-11")]


def test_plant_the_graduated_test_sees_a_change_that_a_later_ruling_followed(tmp_path):
    g = EA.Graduated(id="g1", halt_class=None, pattern="tidy", since="2026-12-01", ruled="2026-12-01")
    needs = "**YES** — tidy it?" + _disp("2026-12-04", "dont adopt it", 1609) + _disp("2026-12-05", "yes", 1630)
    ds = EA.decisions_from_vault(_vault(tmp_path, [_row("CL-695", needs)]))
    spec = EA.load_spec(EA.DELEGATION_PATH)
    assert EA.graduated_standing(g, ds, spec).verdict == EA.RETURNED


def test_twin_a_row_ruled_once_reads_exactly_as_before(tmp_path):
    needs = "**YES** — tidy it?" + _disp("2026-11-10", "yes", 501)
    assert _read(tmp_path, [_row("CL-1", needs, "CLOSED")]) == [("CL-1", "yes", "2026-11-10")]


def test_twin_a_provisional_or_a_sessions_note_is_not_his_ruling(tmp_path):
    prov = ("**YES** — x *Dated disposition 2026-11-20 (session A6): PROVISIONAL, self-resolved; the earlier "
            "R-CL722-3 (a) RULED EBHC as gated, cited.*")
    quoted = '**YES** — y *Dated disposition 2026-11-21 (session A2): owed; see the note titled "RULED".*'
    assert _read(tmp_path, [_row("CL-978", prov), _row("CL-979", quoted)]) == []


def test_twin_the_cells_own_class_and_the_reader_agree_on_the_deciding_disposition(tmp_path):
    rows = {
        "CL-10": "**YES** — a" + _disp("2026-11-01", "no", 400) + _disp("2026-11-02", "yes", 401),
        "CL-11": "**YES** — b" + _disp("2026-11-03", "yes", 402),
        "CL-12": "**YES** — c *Dated disposition 2026-11-04 (Hussain): RULED \"later\"; DEFERRED to an occasion: the sitting.*",
    }
    vault = _vault(tmp_path, [_row(k, v) for k, v in rows.items()])
    ds = EA.decisions_from_vault(vault)
    for cid, cell in rows.items():
        cls, _why = RL.ruling_cell(cell)
        if cls in (RL.RULED, RL.DEFERRED):
            mine = [d for d in ds if d.id == cid]
            assert mine, cid
            newest = RL._lead_parts(cell)[2][-1]
            assert mine[-1].day and mine[-1].day in newest, cid
