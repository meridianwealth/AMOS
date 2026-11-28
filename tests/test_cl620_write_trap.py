"""F150 / CL-620: the write-before-read trap is refused at the tool call.

PLANTS (red on 926e9213, where the hook read seven git and kill forms and no
Python): the three incident shapes as they were really written — a shell
heredoc fed to Python (2026-11-06 id_registry.py, 2026-11-10 09:50), a script
written by the Write tool (2026-11-10 11:15) — plus an Edit fragment, the
`with` form and the Path form.

TWINS (green before and after): the same paths written correctly (read into a
variable first), and the three shapes that only QUOTE the trap — a fix script
holding it in strings, a memory note edited by a Python heredoc, a markdown
file. A quotation is never a refusal; that is what moved the detector from a
regex to the syntax tree. Every repository is a scratch one."""
from __future__ import annotations

import datetime as _dt
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env
from adaptive_apex.governance import shell_law as SL
from adaptive_apex.governance import write_trap as WT
from tools.hooks import pre_tool_use as HOOK

NOW = _dt.datetime.fromisoformat(SL.TRAP_LANDED_ON + "T12:00:00+00:00")


@pytest.fixture
def live():
    base = Path(tempfile.mkdtemp(prefix="trap_"))
    repo = base / "live"
    repo.mkdir()
    env = git_env.scratch_env(repo)
    for args in (["init", "-q", "-b", "work"], ["config", "user.name", "t"],
                 ["config", "user.email", "t@example.invalid"], ["config", "commit.gpgsign", "false"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)
    yield str(repo)
    shutil.rmtree(base, ignore_errors=True)


def _decide(live, tool, tool_input, now=NOW):
    ev = {"tool_name": tool, "tool_input": tool_input, "cwd": live, "session_id": "sid-t"}
    return HOOK.decide(ev, now=now, project=live, estate=live, env={"AMOS_SESSION": "S-T"},
                       sessions_dir=str(Path(live) / "no-sessions"))


# --------------------------------------------------------------- the incidents
HEREDOC_0610 = """cd /c/x && py -3.14 - <<'PY'
import subprocess
p='adaptive_apex/governance/id_registry.py'
def disp(t):
    return t
open(p,'w',encoding='utf-8',newline='').write(disp(open(p,encoding='utf-8',newline='').read()))
PY"""

HEREDOC_1050 = """py -3.14 - <<'EOF'
def fix(b): return b
p="05-build/open-items.md"; open(p,"wb").write(fix(open(p,"rb").read())); print("ok")
EOF"""

WRITE_1115 = '''import os
def edit(t):
    return t
p = os.path.join(vault, "05-build", "open-items.md")
open(p, "w", encoding="utf-8", newline="").write(edit(open(p, encoding="utf-8", newline="").read()))
'''


def test_plant_a_shell_heredoc_trap_is_refused(live):
    code, err, rows = _decide(live, "Bash", {"command": HEREDOC_0610})
    assert code == 2 and SL.TRAP_RULE in err and rows[0]["rule"] == SL.TRAP_RULE
    assert rows[0]["mode"] == SL.REFUSE and "heredoc line" in rows[0]["segment"]


def test_plant_the_one_line_bytes_trap_is_refused(live):
    code, err, _rows = _decide(live, "Bash", {"command": HEREDOC_1050})
    assert code == 2 and "durable_replace" in err


def test_plant_a_script_written_by_the_write_tool_is_refused(live):
    code, err, rows = _decide(live, "Write", {"file_path": "C:/s/fold_cells.py", "content": WRITE_1115})
    assert code == 2 and rows[0]["tool"] == "Write"
    assert WRITE_1115 not in str(rows)                # the source is hashed, never kept


def test_plant_an_edit_fragment_and_the_with_and_path_forms(live):
    frag = "        open(p, 'w').write(fix(open(p).read()))\n        n += 1\n"
    assert _decide(live, "Edit", {"file_path": "a.py", "old_string": "x", "new_string": frag})[0] == 2
    with_form = "with open(p, 'w') as fh:\n    fh.write(open(p).read().upper())\n"
    assert [t.form for t in WT.scan_python(with_form, "write")] == ["with"]
    two_items = "with open(p) as r, open(p, 'w') as w:\n    w.write(r.read())\n"
    assert [t.form for t in WT.scan_python(two_items, "write")] == ["with"]
    path_form = "from pathlib import Path\nopen(Path(p), 'w').write(Path(p).read_text())\n"
    assert [t.form for t in WT.scan_python(path_form, "write")] == ["call"]
    dash_c = 'python -c "p=\'a\'; open(p,\'w\').write(open(p).read())"'
    assert _decide(live, "Bash", {"command": dash_c})[0] == 2


# --------------------------------------------------------------- the twins
def test_twin_the_same_writes_done_safely_pass(live):
    safe = WRITE_1115.replace(
        'open(p, "w", encoding="utf-8", newline="").write(edit(open(p, encoding="utf-8", newline="").read()))',
        'text = edit(open(p, encoding="utf-8", newline="").read())\n'
        'open(p, "w", encoding="utf-8", newline="").write(text)')
    assert _decide(live, "Write", {"file_path": "C:/s/fold_cells.py", "content": safe}) == (0, "", [])
    other_path = "open(q, 'w').write(open(p).read())\nopen(p, 'a').write(open(p).read())\n"
    assert WT.scan_python(other_path, "write") == []
    after_with = "with open(p, 'w') as fh:\n    fh.write(x)\nprint(open(p).read())\n"
    assert WT.scan_python(after_with, "write") == []


def test_twin_text_that_only_quotes_the_trap_passes(live):
    fixer = """py -3.14 - "$S" <<'PYEOF'
import sys
p=sys.argv[1]+"/fold.py"; s=open(p,encoding="utf-8").read()
a="open(p,'w',encoding='utf-8',newline='').write(disp(open(p,encoding='utf-8',newline='').read()))"
b="_b=disp(open(p,encoding='utf-8',newline='').read()); open(p,'w',encoding='utf-8',newline='').write(_b)"
t=s.replace(a,b)
open(p,"w",encoding="utf-8").write(t)
PYEOF"""
    assert _decide(live, "Bash", {"command": fixer}) == (0, "", [])
    note = "cat > note.md <<'EOF'\nNever `open(p, 'w').write(f(open(p).read()))`: it truncates first.\nEOF"
    assert _decide(live, "Bash", {"command": note}) == (0, "", [])
    md = "Never `open(p, 'w').write(f(open(p).read()))`."
    assert _decide(live, "Write", {"file_path": "MEMORY.md", "content": md}) == (0, "", [])
    commented = "# open(p, 'w').write(f(open(p).read()))  <- the trap\nx = 1\n"
    assert _decide(live, "Write", {"file_path": "a.py", "content": commented}) == (0, "", [])


def test_an_edit_is_judged_in_its_file_so_a_docstring_quote_passes(live):
    """An Edit's new string is placed in the file as it is now and the whole
    result parsed: a docstring line naming the trap is a string, not a call,
    while the same words as code are refused. A trap ELSEWHERE in the file is
    not this edit's."""
    src = Path(live) / "mod.py"
    src.write_text('"""Doc.\n\nOLD LINE\n"""\nopen(q, "w").write(open(q).read())\n\n'
                   "def f(p):\n    return 1\n", encoding="utf-8")
    quote = "open(p, 'w').write(f(open(p).read())) truncates first"
    assert _decide(live, "Edit", {"file_path": str(src), "old_string": "OLD LINE",
                                  "new_string": quote}) == (0, "", [])
    code = "    open(p, 'w').write(g(open(p).read()))\n    return 1"
    out = _decide(live, "Edit", {"file_path": str(src), "old_string": "    return 1", "new_string": code})
    assert out[0] == 2 and "line 8" in out[2][0]["segment"] and len(out[2]) == 1


def test_the_rule_is_not_applied_to_a_day_before_it_landed(live):
    before = NOW - _dt.timedelta(days=1)
    assert _decide(live, "Bash", {"command": HEREDOC_1050}, now=before) == (0, "", [])


def test_a_file_tool_on_a_non_python_path_is_never_judged(live):
    """The cheap exit: a Write of a .md file returns before anything is read."""
    assert _decide(live, "Write", {"file_path": "x.md", "content": WRITE_1115}) == (0, "", [])
