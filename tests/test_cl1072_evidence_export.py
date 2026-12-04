"""F58 / CL-1072 — the evidence branch exported per data area, kept current
(R-CL1072-1 PROVISIONAL; `research/R-CL1072-evidence-export.md`).

The plant is the fault the row names: the tip moves and nothing refreshes
the export, so the copy Hussain uploads is stale. The twin: the tip has
not moved, and nothing is written. Throwaway repos, built the way
`tests/test_f58_live_stores.py` builds its own; every export root is a temp
folder.
"""

from __future__ import annotations

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import evidence_export as EX  # noqa: E402
from adaptive_apex.governance import evidence_snapshot as ES  # noqa: E402

TRIALS = "data/trials/kc4_pool.jsonl"
TESTER = "data/tester/strategy_metrics.json"
AUX = "data/aux/attempts.jsonl"


def git(d, *a):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True,
                          env=git_env.scrubbed())


@pytest.fixture
def repo(tmp_path):
    d = tmp_path / "estate" / "r"
    d.mkdir(parents=True)
    git(d, "init", "-q", "-b", "main")
    git(d, "config", "user.email", "t@t")
    git(d, "config", "user.name", "t")
    git(d, "config", "core.autocrlf", "false")
    for rel, data in ((TRIALS, b'{"i":1}\n'), (TESTER, b'{"m":1}'), (AUX, b'{"a":1}\n')):
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        (d / rel).write_bytes(data)
    (d / "code.py").write_text("x = 1\n")
    git(d, "add", "code.py")
    git(d, "commit", "-qm", "base")
    ES.take(str(d), "2026-12-01")
    return d


@pytest.fixture
def root(tmp_path):
    return str(tmp_path / "exports")


def grow(repo, rel=TRIALS):
    with open(repo / rel, "ab") as fh:
        fh.write(b'{"g":1}\n')


def test_the_default_root_is_beside_the_tree_never_inside_it(repo, tmp_path):
    assert Path(EX.default_root(str(repo))) == tmp_path / "estate" / "exports"
    with pytest.raises(EX.ExportError, match="inside the repository"):
        EX.export(str(repo), "2026-12-01", root=str(repo / "exports"))


# ------------------------------------------------------------------ the plant and the twin
def test_cl1072_plant_a_moved_tip_is_exported_with_what_changed(repo, root):
    """RED before the build: no exporter exists, so the moved tip is never exported."""
    first = EX.export(str(repo), "2026-12-01", root=root)
    grow(repo)
    ES.take(str(repo), "2026-12-02", paths=[TRIALS])
    second = EX.export(str(repo), "2026-12-02", root=root)
    assert second.folder and second.tip == ES.newest(str(repo)) != first.tip
    assert second.changed == ["trials"]
    names = sorted(p.name for p in Path(second.folder).iterdir())
    assert names == ["CHANGED.txt", "EXPORT.json", "MANIFEST.json", "SOURCE.txt",
                     "live-stores_aux.zip", "live-stores_tester.zip", "live-stores_trials.zip"]
    with zipfile.ZipFile(Path(second.folder) / "live-stores_trials.zip") as z:
        assert z.read(ES.PREFIX + TRIALS) == (repo / TRIALS).read_bytes()


def test_cl1072_twin_an_unmoved_tip_writes_nothing(repo, root):
    EX.export(str(repo), "2026-12-01", root=root)
    again = EX.export(str(repo), "2026-12-02", root=root)
    assert again.folder is None
    assert len(EX.marked(root)) == 1


# ------------------------------------------------------------------ CHANGED by date
def test_changed_reads_by_last_changed_date_so_a_skipped_upload_misses_nothing(repo, root):
    EX.export(str(repo), "2026-12-01", root=root)                  # he uploads this one
    grow(repo, TRIALS)
    ES.take(str(repo), "2026-12-02", paths=[TRIALS])
    EX.export(str(repo), "2026-12-02", root=root)                  # skipped
    (repo / TESTER).write_bytes(b'{"m":2}')
    ES.take(str(repo), "2026-12-03", paths=[TESTER])
    third = EX.export(str(repo), "2026-12-03", root=root)          # he uploads this one
    assert third.changed == ["tester"]                             # the previous-export reading
    rec = json.loads((Path(third.folder) / EX.MARK).read_text())
    since = {a for a, e in rec["areas"].items() if e["last_changed"] > "2026-12-01"}
    assert since == {"trials", "tester"}                           # the by-date reading
    text = (Path(third.folder) / "CHANGED.txt").read_text()
    assert "ON OR AFTER the date of your" in text
    assert "trials           2026-12-02" in text and "tester           2026-12-03" in text


# ------------------------------------------------------------------ what it must not do
def test_retention_keeps_the_newest_marked_and_never_touches_a_persons_folder(repo, root):
    hand = Path(root) / "evidence-live-stores_2026-12-01"
    hand.mkdir(parents=True)
    (hand / "SOURCE.txt").write_text("made by hand\n")
    made = []
    for i in range(4):
        grow(repo)
        ES.take(str(repo), f"2026-12-0{i + 2}", paths=[TRIALS])
        made.append(EX.export(str(repo), f"2026-12-0{i + 2}", root=root, retain=2))
    kept = [r["name"] for r in EX.marked(root)]
    assert kept == [Path(made[2].folder).name, Path(made[3].folder).name]
    assert hand.is_dir() and (hand / "SOURCE.txt").read_text() == "made by hand\n"
    assert sorted(made[3].pruned + made[2].pruned + made[1].pruned) == sorted(
        m.folder for m in made[:2])


def test_a_same_named_persons_folder_is_never_overwritten(repo, root):
    hand = Path(root) / "evidence-live-stores_2026-12-01"
    hand.mkdir(parents=True)
    (hand / "x").write_text("keep")
    res = EX.export(str(repo), "2026-12-01", root=root)
    assert Path(res.folder).name == "evidence-live-stores_2026-12-01_2"
    assert (hand / "x").read_text() == "keep" and not (hand / EX.MARK).exists()


def test_an_area_the_tree_does_not_hold_is_named_not_exported(repo, root, monkeypatch):
    """The CL-1074 hole, as an old snapshot left it: the export says so."""
    real = EX._git

    def tree_without_aux(r, *args):
        out = real(r, *args)
        if args[:3] == ("ls-tree", "-r", "--name-only"):
            out = b"\n".join(ln for ln in out.split(b"\n") if b"_rn_aux" not in ln)
        return out

    monkeypatch.setattr(EX, "_git", tree_without_aux)
    res = EX.export(str(repo), "2026-12-01", root=root)
    assert "aux" in res.not_exported and not (Path(res.folder) / "live-stores_aux.zip").exists()
    assert "NOT EXPORTED" in (Path(res.folder) / "CHANGED.txt").read_text()


def test_the_reserved_area_is_exported_under_its_marked_path(repo, root):
    res = EX.export(str(repo), "2026-12-01", root=root)
    with zipfile.ZipFile(Path(res.folder) / "live-stores_aux.zip") as z:
        assert z.namelist()[-1] == ES.tree_path(AUX)


def test_a_failed_export_leaves_no_folder_and_no_partial(repo, root, monkeypatch):
    real = EX._git

    def failing(r, *args):
        if args[:1] == ("archive",) and "tester" in " ".join(args):
            raise EX.ExportError("planted")
        return real(r, *args)

    monkeypatch.setattr(EX, "_git", failing)
    with pytest.raises(EX.ExportError, match="planted"):
        EX.export(str(repo), "2026-12-01", root=root)
    assert list(Path(root).iterdir()) == []


def test_outside_the_live_tree_it_refuses(tmp_path):
    with pytest.raises(EX.ExportError, match="not the live tree"):
        EX.export(str(tmp_path), "2026-12-01", root=str(tmp_path / "x"))


def test_the_tool_exports_then_reports_unchanged(repo, root, capsys):
    sys.path.insert(0, str(REPO / "tools"))
    import evidence_export as tool
    assert tool.main(["--on", "2026-12-01", "--root", root], repo=str(repo)) == 0
    assert "EXPORTED" in capsys.readouterr().out
    assert tool.main(["--on", "2026-12-02", "--root", root], repo=str(repo)) == 0
    assert "UNCHANGED" in capsys.readouterr().out
