"""F150 / CL-708: the write-before-read trap is refused when the source and the
destination are ONE path under TWO names.

On 2026-11-13 at 15:23 the vault register was emptied by

    for src, dst in ((h, m), (wc, wc)):
        open(dst, "wb").write(f(open(src, "rb").read()))

which `write_trap` (CL-620) passed: it keyed an open by its path expression as
written, so `dst` and `src` read as two files. The same file was a single
`for` element away (`(wc, wc)`).

PLANTS (red on 8ab86023): the incident exactly as written, carried by a shell
heredoc through `scan_call`; the same loop written by the Write tool; a loop
over a named literal (`pairs = ...`); a one-element loop with a `with` block;
a plain alias `q = p`; a tuple assignment `src, dst = p, p`; two names bound
to one constant.

TWINS (green before and after): the loop whose every element is two files;
two names bound to CALLS (`a = f(); b = f()`), which the text cannot show are
one file; a name rebound elsewhere; a list of pairs appended to after it was
written; a loop target also bound elsewhere; the incident only QUOTED inside a
string. Each twin is the rule's strictness: a name is resolved only where the
text determines its value (`write_trap._environments`)."""
from __future__ import annotations

from adaptive_apex.governance import write_trap as WT

INCIDENT = (
    'h, m, wc = "a.head", "a.mine", "register.md"\n'
    "def f(b):\n"
    "    return b\n"
    "for src, dst in ((h, m), (wc, wc)):\n"
    '    open(dst, "wb").write(f(open(src, "rb").read()))\n'
)


def _heredoc(body: str) -> dict:
    return {"command": "py -3.14 - <<'EOF'\n" + body + "EOF\n"}


def _n(src: str) -> int:
    return len(WT.scan_python(src, "heredoc"))


# ------------------------------------------------------------------ plants
def test_plant_the_incident_through_the_shell_is_refused():
    traps = WT.scan_call("Bash", _heredoc(INCIDENT))
    assert len(traps) == 1, traps
    assert traps[0].form == "call" and traps[0].path == "dst"


def test_plant_the_incident_written_by_the_write_tool_is_refused():
    traps = WT.scan_call("Write", {"file_path": "C:/s/fix.py", "content": INCIDENT})
    assert len(traps) == 1, traps


def test_plant_a_loop_over_a_named_literal_is_refused():
    src = ('pairs = [("a.head", "a.mine"), ("reg.md", "reg.md")]\n'
           "for s, d in pairs:\n"
           '    open(d, "w").write(open(s).read().upper())\n')
    assert _n(src) == 1


def test_plant_a_with_block_in_a_one_element_loop_is_refused():
    src = ("for s, d in ((p, p),):\n"
           '    with open(d, "w", encoding="utf-8") as o:\n'
           "        o.write(open(s, encoding='utf-8').read())\n")
    assert _n(src) == 1


def test_plant_a_plain_alias_is_refused():
    assert _n('q = p\nopen(q, "w").write(open(p).read())\n') == 1


def test_plant_a_tuple_assignment_is_refused():
    assert _n('src, dst = p, p\nopen(dst, "w").write(open(src).read())\n') == 1


def test_plant_two_names_bound_to_one_constant_are_one_file():
    src = ('a = "register.md"\nb = "register.md"\n'
           'from pathlib import Path\nopen(b, "w").write(Path(a).read_text())\n')
    assert _n(src) == 1


# ------------------------------------------------------------------ twins
def test_twin_a_loop_of_distinct_pairs_is_not_refused():
    src = ("for src, dst in ((h, m), (a, b)):\n"
           '    open(dst, "wb").write(open(src, "rb").read())\n')
    assert _n(src) == 0


def test_twin_crossed_pairs_keep_each_loop_pair_together():
    # each name meets the other's file only in ANOTHER iteration: no element
    # writes the file it reads, so the names must be resolved per element
    src = ("for s, d in ((a, b), (b, a)):\n"
           '    open(d, "w").write(open(s).read())\n')
    assert _n(src) == 0


def test_twin_names_bound_to_calls_are_not_unified():
    src = 'a = input()\nb = input()\nopen(b, "w").write(open(a).read())\n'
    assert _n(src) == 0


def test_twin_a_rebound_name_is_not_resolved():
    src = 'q = p\nq = other\nopen(q, "w").write(open(p).read())\n'
    assert _n(src) == 0


def test_twin_a_list_appended_after_it_was_written_is_not_read_as_literal():
    src = ('pairs = [("a", "a")]\npairs.clear()\npairs.append(("a", "b"))\n'
           "for s, d in pairs:\n"
           '    open(d, "w").write(open(s).read())\n')
    assert _n(src) == 0


def test_twin_a_loop_target_bound_elsewhere_is_not_resolved():
    src = ("for s, d in ((p, p),):\n"
           "    pass\n"
           "d = other\n"
           'open(d, "w").write(open(s).read())\n')
    assert _n(src) == 0


def test_twin_the_incident_quoted_in_a_string_is_not_refused():
    body = "note = " + repr(INCIDENT) + "\nprint(note)\n"
    assert WT.scan_call("Bash", _heredoc(body)) == []
