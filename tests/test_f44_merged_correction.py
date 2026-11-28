"""F44 / CL-144 — a correction carried in BOTH its forms, and the remedy that
made one (research/R-F44-ledger-correction-merged.md).

`adaptive_apex/governance/merged_correction.py` reads an added line that
nearly duplicates the base line beside it, per run and against the base;
`ledger_stage.prove_stageable` refuses it, and names a lost line that was
REPLACED in place so the refusal says strike rather than restore. The real
instance is `bd78883` over `346b10c`; the gate is
`scripts/mc_f44_merged_correction.py`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import ledger_stage as ls
from adaptive_apex.governance import merged_correction as mc
from adaptive_apex.health.checkers.architecture import _WORD

REPO = Path(__file__).resolve().parents[1]


def _ledger(*blocks):
    """A small ledger: (number, body lines) per block, each with a heading."""
    out = ["# ledger", ""]
    for n, body in blocks:
        out += [f"## Addendum {n} — block {n} (2026-10-08)", ""] + list(body) + [""]
    return "\n".join(out) + "\n"


BODY = [
    "**(a) CL-60 says FOUR measurements. Three are live; the fourth is already",
    "done.** `break_pit_replay.py` has a successor — `scripts/mc_pit_replay.py`",
    "with `artifacts/mc_pit_replay.json`, and CL-57 is folded as `CR-PIT-REPLAY`;",
    "the gate's own I2 docstring carries the fourteen-cell figure the row",
    "",
    "FILES: `adaptive_apex/research/family_collinearity.py` (new),",
    "`adaptive_apex/research/fit_arms.py` (new),",
    "`tools/fold_pending/L28_apply_fold.py` (new),",
    "`tests/test_family_collinearity.py` (new, 26),",
    "RULINGS: none taken.",
]
FIXED = "done.** break_pit_replay dot py has a successor — `scripts/mc_pit_replay.py`"


def _with(body, at, lines):
    b = list(body)
    b[at:at] = lines
    return b


# --- the module ------------------------------------------------------------

def test_the_word_grammar_is_the_append_only_monitors_own():
    assert mc.WORD.pattern == _WORD.pattern


def test_a_restored_original_above_its_correction_is_a_twin():
    old = BODY
    new = _with(BODY, 2, [FIXED])                  # bd78883's shape
    tw = mc.twins(old, new)
    assert [t.added for t in tw] == [FIXED]
    assert tw[0].kept == BODY[1]


def test_a_correction_above_its_original_is_a_twin_too():
    new = _with(BODY, 1, [FIXED])
    assert [t.added for t in mc.twins(BODY, new)] == [FIXED]


def test_a_struck_twin_of_a_one_path_line_is_read_by_its_strike():
    """Jaccard 0.33 and ratio ~0.6 against the original — only the struck
    span reads it, and the instance's fifth line had this shape."""
    twin = "~~tools/fold_pending/L28_apply_fold.py~~ `tools/fold_pending/L29_apply_fold.py` (new),"
    short = "~~tests/test_family_collinearity.py,~~ tests/test_family_collinearity dot py,"
    assert mc.struck_match(short, "`tests/test_family_collinearity.py`,") >= mc.RATIO_MIN
    new = _with(BODY, 8, [twin])
    assert [t.added for t in mc.twins(BODY, new)] == [twin]


def test_a_rewrite_is_not_a_twin():
    new = _with(BODY, 2, ["an entirely different sentence about something else"])
    assert mc.twins(BODY, new) == ()


def test_an_exact_repeat_of_a_line_the_base_holds_is_not_a_twin():
    """Block 43 appended its status line again and again; a merged twin is
    NEW text, never a line the base already had."""
    new = BODY + [BODY[6]]
    assert mc.twins(BODY, new) == ()


def test_a_dated_note_quoting_the_line_above_it_is_not_a_twin():
    note = f'*Dated note 2026-10-08 — the line reading "{BODY[-2][:50]}" stands.*'
    assert mc.twins(BODY, BODY + [note]) == ()


def test_a_dated_line_duplicating_a_dated_line_is_still_a_twin():
    old = BODY + ["*Dated note 2026-10-08 — the figure is 7,618 collected and stands.*"]
    new = old + ["*Dated note 2026-10-08 — the figure is 7,630 collected and stands.*"]
    assert len(mc.twins(old, new)) == 1


#: CL-454's shape, from addendum 734: the block ends with its addendum's FILES
#: line and a dated note under it ends with the note's OWN FILES line
FILES_734 = "FILES: `MILESTONE_LEDGER.md` (this addendum)."
NOTE_734 = ['*Dated note 2026-10-08, same day - the line reading "x" stands.*',
            "FILES: MILESTONE_LEDGER.md (this addendum); "
            "research/R-ASSISTANT-PRESENTATION-LIST.md (dated line)."]


def test_a_dated_note_ending_with_its_own_files_line_stages():
    body = BODY[:-1] + [FILES_734]
    assert mc.twin_score(NOTE_734[1], FILES_734) > 0        # the pair alone still reads
    assert mc.twins(body, body + [""] + NOTE_734) == ()
    v = ls.prove_stageable(_ledger((734, body)), _ledger((734, body + [""] + NOTE_734)))
    assert v.ok, v.reasons
    assert v.merged == ()


def test_twin_without_the_note_body_rule_the_same_note_reads_merged(monkeypatch):
    body = BODY[:-1] + [FILES_734]
    monkeypatch.setattr(mc, "note_body", lambda *a: set())
    assert len(mc.twins(body, body + [""] + NOTE_734)) == 1


def test_a_note_body_quoting_a_line_above_it_is_not_a_twin():
    body = BODY[:-1] + [FILES_734]
    note = ["*Dated note 2026-10-29 - one line above is corrected:*",
            BODY[-3].replace("(new, 26)", "(new, 27)"), NOTE_734[1]]
    assert mc.twins(body, body + [""] + note) == ()


def test_a_restored_note_beside_its_note_is_still_a_twin():
    note = ["*Dated note 2026-10-08 - the figure is 7,618 collected and stands.*",
            "the suite reads 7,618 collected and 7,618 passed at that commit"]
    again = ["*Dated note 2026-10-08 - the figure is 7,630 collected and stands.*",
             "the suite reads 7,630 collected and 7,630 passed at that commit"]
    old = BODY + note
    assert len(mc.twins(old, old + again)) >= 1


def test_an_unmarked_opening_word_does_not_start_a_note_body():
    old = BODY
    restored = ["STRUCK " + BODY[1], BODY[2].replace("folded", "merged")]
    new = _with(BODY, 3, restored)
    assert mc.note_body(new, 3, 5) == set()
    assert len(mc.twins(old, new)) >= 1


def test_a_long_note_echoing_one_line_is_not_a_merged_run():
    """The per-line rule's false positives in history: one echo inside an
    appended run of 43 to 319 lines. RUN_SHARE reads the run."""
    k = 12
    note = [f"note line {i} carries its own unrelated words here" for i in range(k)]
    src = len(BODY) - k + 3
    if src >= 0:
        note[3] = BODY[src] + " again"
    assert mc.twins(BODY, BODY + note) == ()


def test_a_struck_row_in_a_table_of_alike_rows_is_its_own_lines_correction():
    """The gate's fresh seed: a sanctioned strike of one row read as a twin
    of the near-identical row beside it. It keeps the GONE row's words, so it
    is that row's correction."""
    rows = ["      as of 2026-09-11    v1   spread 29.25   total 29.65 bps",
            "      as of 2026-09-23    v1   spread 29.25   total 29.65 bps",
            "      as of 2026-09-30    v2   spread 31.10   total 31.50 bps"]
    new = list(rows)
    new[1] = "~~" + rows[1] + "~~ " + rows[1].replace("spread", "truthful")
    assert mc.twins(rows, new) == ()


def test_replacements_name_a_line_changed_in_place():
    new = list(BODY)
    new[1] = FIXED
    r = mc.replacements(BODY, new)
    assert [(x.gone, x.by) for x in r] == [(BODY[1], FIXED)]


# --- the stager --------------------------------------------------------------

def test_the_stager_refuses_a_merged_correction():
    head = _ledger((500, BODY), (501, ["text", "RULINGS: none.", "FILES: none."]))
    wt = _ledger((500, _with(BODY, 2, [FIXED])), (501, ["text", "RULINGS: none.", "FILES: none."]))
    v = ls.prove_stageable(head, wt)
    assert not v.ok and not v.lost
    assert [(m.number, m.added) for m in v.merged] == [(500, FIXED)]
    assert any("BOTH forms" in r for r in v.reasons)


def test_the_stager_names_a_replacement_and_says_strike_not_restore():
    new = list(BODY)
    new[1] = FIXED
    v = ls.prove_stageable(_ledger((500, BODY)), _ledger((500, new)))
    assert not v.ok
    assert v.lost == (BODY[1],)
    assert v.replaced == ((BODY[1], FIXED),)
    assert any("do NOT restore" in r for r in v.reasons)


def test_a_sanctioned_strike_in_place_still_stages():
    new = list(BODY)
    new[1] = "done.** ~~break_pit_replay.py~~ break_pit_replay dot py has a successor — `scripts/mc_pit_replay.py`"
    v = ls.prove_stageable(_ledger((500, BODY)), _ledger((500, new)))
    assert v.ok, v.reasons
    assert v.merged == () and v.replaced == ()


def test_an_appended_addendum_and_a_dated_note_still_stage():
    head = _ledger((500, BODY))
    note = "*Dated note 2026-10-08, same day — the figures above stand.*"
    wt = _ledger((500, BODY + ["", note]),
                 (501, ["new text", "RULINGS: none.", "FILES: none."]))
    v = ls.prove_stageable(head, wt)
    assert v.ok, v.reasons
    assert v.merged == ()


def test_the_static_rule_would_have_refused_an_unchanged_files_list():
    """Why the check is relative to a base: the FILES neighbours below share a
    path prefix (the row's prototype false-positived on exactly this at
    0.77) and nothing about them changed."""
    lines = _ledger((500, BODY)).split("\n")
    assert any(mc.char_ratio(a, b) >= 0.7 for a, b in zip(lines, lines[1:])
               if mc._comparable(a) and mc._comparable(b))
    assert ls.prove_stageable(_ledger((500, BODY)), _ledger((500, BODY))).ok


def test_a_merge_inside_text_the_base_never_held_is_not_seen():
    """THE STATED LIMIT: a twin is judged against what the base KEPT. Both
    forms written inside a block the base does not hold are both new —
    `af3bcbb` -> `bd78883` spans 640's own arrival and reads nothing."""
    head = _ledger((500, BODY))
    wt = _ledger((500, BODY), (501, _with(BODY, 2, [FIXED])))
    assert ls.merged_corrections(head, wt) == ()


# --- the nightly monitor, in SHADOW ------------------------------------------------

def test_the_append_only_monitor_names_a_merge_and_keeps_its_verdict(tmp_path):
    import json
    from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor
    led = tmp_path / "MILESTONE_LEDGER.md"
    led.write_text(_ledger((500, BODY)), encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(tmp_path / "h"))
    assert mon.check_and_update(str(led)) == "SKIPPED"
    led.write_text(_ledger((500, _with(BODY, 2, [FIXED]))), encoding="utf-8")
    assert mon.check_and_update(str(led)) == "GREEN"          # shadow: unchanged
    assert "SHADOW: 1 line(s) carried in BOTH forms" in mon.last[str(led)]
    row = json.loads((tmp_path / "h" / "append_only_changes.jsonl")
                     .read_text(encoding="utf-8").strip().splitlines()[-1])
    assert row["merged_count"] == 1 and row["merged_shadow"] == [FIXED]


def test_the_monitor_record_is_unchanged_when_nothing_merged(tmp_path):
    import json
    from adaptive_apex.health.checkers.architecture import AppendOnlyMonitor
    led = tmp_path / "MILESTONE_LEDGER.md"
    led.write_text(_ledger((500, BODY)), encoding="utf-8")
    mon = AppendOnlyMonitor(root=str(tmp_path / "h"))
    mon.check_and_update(str(led))
    new = list(BODY)
    new[1] = "done.** ~~break_pit_replay.py~~ break_pit_replay dot py has a successor"
    led.write_text(_ledger((500, new)), encoding="utf-8")
    mon.check_and_update(str(led))
    row = json.loads((tmp_path / "h" / "append_only_changes.jsonl")
                     .read_text(encoding="utf-8").strip().splitlines()[-1])
    assert "merged_count" not in row and "SHADOW" not in mon.last[str(led)]


# --- the real instance ---------------------------------------------------------

def _show(rev):
    r = subprocess.run(["git", "show", f"{rev}:MILESTONE_LEDGER.md"], cwd=REPO,
                       capture_output=True)
    if r.returncode:
        pytest.skip(f"{rev} is not in this clone")
    return r.stdout.decode("utf-8")


def test_bd78883_is_refused_with_its_four_twins():
    v = ls.prove_stageable(_show("346b10c"), _show("bd78883"))
    assert not v.ok
    assert len(v.merged) == 4
    assert {m.number for m in v.merged} == {640}
    assert all("dot py" in m.added for m in v.merged)


def test_the_state_the_stager_saw_that_day_now_says_replaced():
    """bd78883's message quotes the refusal: "3 HEAD line(s) are not in the
    working tree". Rebuilt from the commit, the same three are named."""
    head, merged = _show("346b10c"), _show("bd78883")
    originals = {m.kept for m in ls.prove_stageable(head, merged).merged}
    pre = "\n".join(l for l in merged.split("\n") if l not in originals)
    v = ls.prove_stageable(head, pre)
    assert len(v.lost) == 3
    assert len(v.replaced) == 3
    assert v.merged == ()


# --- the CLI ---------------------------------------------------------------------

def test_the_cli_report_prints_both_forms_and_the_replacement(capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location("stage_ledger_cli",
                                                  REPO / "tools" / "stage_ledger.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    new = list(BODY)
    new[1] = FIXED
    cli._report(ls.prove_stageable(_ledger((500, BODY)), _ledger((500, new))))
    cli._report(ls.prove_stageable(_ledger((500, BODY)),
                                   _ledger((500, _with(BODY, 2, [FIXED])))))
    out = capsys.readouterr().out
    assert "replaced in place by: " + FIXED[:40] in out
    assert "both forms, under addendum 500" in out
