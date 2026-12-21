"""CL-1342 follow-up (F35, session A2, 2026-12-21): the rulings queue and the presentation list that L.json's
tasks read (CL-1342, ec7336c0) derived a ledger-wide value once PER ITEM, which put CMD-006's emit past its 120 s
limit on the live stores (build_l 71 s at ec7336c0^, 172 s at 26d5ab34; measured 2026-12-21). The cure derives each
value once per ledger text. These tests hold that: the PLANTS count full-ledger passes (RED on 26d5ab34), the TWINS
hold the answers equal to the per-item reading they replace (a reference copy of it, below)."""
import re

from adaptive_apex.alerts import rulings as rl
from adaptive_apex.health import governance_interval as gi


# ------------------------------------------------------------------ reference copies of the replaced readings
def _ref_lines_naming(text, n):
    return [ln for ln in text.split("\n") if str(n) in ln]


def _ref_confirmed(ledger_text, p):
    after = ledger_text
    if p.source == "ledger":
        n = int(p.id.split("-")[1])
        after = "".join(body for k, body in gi._addenda(ledger_text) if k > n)
    for sentence in re.split(r"(?<=[.;])\s+|\n", after):
        if gi._WAITING.search(sentence):
            continue
        for v in gi._CONFIRM.finditer(sentence):
            if p.id in gi._governed(sentence[max(0, v.start() - gi.GOVERN_CHARS):v.start()], p.source == "ledger"):
                return True
    return False


def _ledger(n_addenda=60):
    parts = ["# Ledger\n\npreamble naming addendum 3 confirmed. R-4 ratified.\n"]
    for k in range(1, n_addenda + 1):
        body = [f"## Addendum {k} — a build (session A2, 2026-12-{(k % 28) + 1:02d})", "",
                f"Text citing 1{k}0 and {k}{k} and CL-{k * 7}."]
        if k % 3 == 0:
            body.append(f"Dated note: addendum {k - 2} confirmed by Hussain.")
        if k % 5 == 0:
            body.append(f"addendum {k - 1} is still awaiting; addendum {k - 4} ratified; R-{k} confirmed.")
        if k % 7 == 0:
            body.append(f"Ledger note under addendum {k - 3}: RATIFIED. the two of {k - 6} were carried as resolved.")
        body.append(f"RULINGS: R-{k} self-resolved, provisional.\n\nFILES. none.\n")
        parts.append("\n".join(body))
    return "\n".join(parts)


class _CountingList(list):
    passes = 0

    def __iter__(self):
        type(self).passes += 1
        return super().__iter__()


# ------------------------------------------------------------------ plants: one ledger pass, not one per item
def test_plant_retired_by_note_reads_the_ledger_lines_once_for_many_addenda(monkeypatch):
    text = _ledger() + "\nunique-plant-1\n"
    lines = _CountingList(text.split("\n"))
    _CountingList.passes = 0
    monkeypatch.setattr(rl, "_ledger_lines", lambda t: lines)
    for n in range(1, 61):
        rl._retired_by_note(text, n)
    assert _CountingList.passes <= 1, f"{_CountingList.passes} full passes over the ledger for 60 addenda"


def test_plant_confirmed_in_ledger_splits_the_ledger_once_for_many_provisionals(monkeypatch):
    text = _ledger() + "\nunique-plant-2\n"
    calls = []
    real = gi._addenda
    monkeypatch.setattr(gi, "_addenda", lambda t: calls.append(1) or real(t))
    for k in range(1, 61):
        gi.confirmed_in_ledger(text, gi.Provisional(f"ADD-{k}", "ledger", None, ""))
    assert len(calls) <= 1, f"the ledger was split {len(calls)} times for 60 provisionals"


# ------------------------------------------------------------------ twins: the same answers as the reading replaced
def test_twin_lines_naming_equals_the_line_filter_for_every_number():
    text = _ledger() + "\n0 and 007 and 1234567 and 98765432 here\n"
    for n in list(range(0, 400)) + [1234567, 98765432, 4567, 765]:
        assert rl._lines_naming(text, n) == _ref_lines_naming(text, n), n


def test_twin_retired_by_note_answers_as_before():
    text = _ledger()
    for n in range(1, 61):
        lines = "\n".join(_ref_lines_naming(text, n))
        want = bool(re.search(rf"\bnote\b[^\n]{{0,200}}(?<!\bunder )\baddendum {n}\b[^\n]{{0,600}}\b(RESOLVED|ratif\w*|confirm\w*|taken)\b", lines, re.I)
                    or re.search(rf"\bnote\b[^\n]{{0,60}}\b(RATIFICATION|RESOLUTION)\b[^\n]{{0,60}}\baddendum {n}\b", lines, re.I)
                    or re.search(rf"\bof {n}\b[^\n]{{0,80}}\b(carried as resolved|resolved|ratified)\b", lines, re.I))
        assert rl._retired_by_note(text, n) == want, n
    assert any(rl._retired_by_note(text, n) for n in range(1, 61))       # the fixture exercises a True


def test_twin_confirmed_in_ledger_answers_as_before_for_both_sources():
    text = _ledger()
    provs = ([gi.Provisional(f"ADD-{k}", "ledger", None, "") for k in range(0, 62)]
             + [gi.Provisional(f"R-{k}", "build_order", None, "") for k in range(0, 62)])
    got = [gi.confirmed_in_ledger(text, p) for p in provs]
    assert got == [_ref_confirmed(text, p) for p in provs]
    assert any(got) and not all(got)                                    # both answers are exercised


def test_twin_a_changed_ledger_is_read_afresh():
    text = _ledger(10)
    p = gi.Provisional("ADD-10", "ledger", None, "")
    assert gi.confirmed_in_ledger(text, p) is False
    later = text + "\n## Addendum 11 — later (2026-12-21)\n\nDated note: addendum 10 confirmed by Hussain.\n"
    assert gi.confirmed_in_ledger(later, p) is True
    assert rl._lines_naming(later, 11) == _ref_lines_naming(later, 11)
