"""F238 / CL-890: the register's two copies, and what each reader does when they disagree.

The fault: the dispatcher and the close's checks R and B read the vault WORKING COPY alone. On 2026-11-19 CL-292
read OPEN there, a month-old residue, against FIXED at vault HEAD 2d8a7a8; the dispatcher handed F29 out as live
work and nothing said the two copies disagreed (research/R-CL890-register-copies.md).

Every index here is planted; no test reads the live vault.
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import dispatcher as D            # noqa: E402
from adaptive_apex.governance import handoff_check as HC        # noqa: E402

FC = HC._tools_module("fold_clusters")
DISP = {"292": "FOLDED", "300": "FOLDED"}                       # the planted dispositions: 292 and 300 are folded


def _row(local, status, active=True):
    return SimpleNamespace(prefix="CL", local=local, is_active=active, cell=lambda name, s=status: s)


def _index(**rows):
    return SimpleNamespace(issuances=tuple(_row(k.lstrip("r"), v) for k, v in rows.items()))


def _copies(working, committed, commit="2d8a7a8f00"):
    return FC.register_copies(working, committed, commit=commit, disposition=DISP)


FIXED = "FIXED 2026-10-16 in the same act as logged (commit 8020622)"


# ---------------------------------------------------------------- the reading itself
def test_plant_a_stale_open_cell_in_the_working_copy_is_named_with_both_readings():
    """RED on eff97425: no reader compares the copies, so there is nothing to call."""
    c = _copies(_index(r292="OPEN", r300=FIXED), _index(r292=FIXED, r300=FIXED))
    assert [(d.row, d.working, d.committed) for d in c.disagreements] == [("292", FC.COPY_OPEN, FC.COPY_NOT_OPEN)]
    assert c.lines() == ["CL-292 reads OPEN in the vault working copy and not open at vault HEAD 2d8a7a8"]
    assert c.disputed == {"292"} and "292" in c.open_either


def test_twin_two_copies_that_agree_name_nothing():
    c = _copies(_index(r292=FIXED, r300=FIXED, r400="OPEN"), _index(r292=FIXED, r300=FIXED, r400="OPEN"))
    assert c.disagreements == () and c.unread == ""
    assert c.open_working == c.open_committed == {"400"}


def test_the_other_direction_an_uncommitted_fixed_cell_is_named_too():
    c = _copies(_index(r292=FIXED), _index(r292="OPEN"))
    assert [(d.working, d.committed) for d in c.disagreements] == [(FC.COPY_NOT_OPEN, FC.COPY_OPEN)]
    assert "292" in c.open_either and "292" not in c.open_working


@pytest.mark.parametrize("working, committed, states", [
    ({"r500": "OPEN"}, {}, ("OPEN", "absent")),                    # a door row not yet committed
    ({}, {"r500": "OPEN"}, ("absent", "OPEN")),                    # a row a restore dropped from the working copy
])
def test_a_row_only_one_copy_holds_is_a_disagreement(working, committed, states):
    c = _copies(_index(**working), _index(**committed))
    assert [(d.working, d.committed) for d in c.disagreements] == [states]


def test_a_row_with_no_disposition_is_open_in_both_and_its_cells_are_still_compared():
    """What the close's fold-note leg reads: the cell, with no disposition yet (CL-676)."""
    c = _copies(_index(r777=FIXED), _index(r777="OPEN"))
    assert c.open_working == c.open_committed == {"777"}
    assert c.disputed == {"777"}


def test_struck_text_and_other_cells_are_not_a_disagreement():
    """Only the READING is compared: eighteen register lines differed on 2026-11-20 with every reading equal."""
    c = _copies(_index(r292="~~OPEN~~ FIXED 2026-10-16"), _index(r292="**FIXED** 2026-10-16 (commit 8020622)"))
    assert c.disagreements == ()


def test_an_unreadable_committed_copy_is_named_and_never_read_as_agreement(tmp_path):
    c = FC.register_copies(_index(r292="OPEN"), None, vault=tmp_path, disposition=DISP)
    assert c.unread.startswith("the committed register (") and c.open_committed is None
    assert c.disagreements == () and c.open_working == {"292"}


def test_the_committed_copy_is_read_through_git_at_the_vault_head(tmp_path):
    """The shipped path end to end on a planted vault: a working-copy cell edited after the commit is named."""
    from adaptive_apex.governance import git_env, id_registry as R
    build = tmp_path.joinpath(*R.BUILD_DIR)
    live = R.DEFAULT_VAULT.joinpath(*R.BUILD_DIR)
    if not R.vault_present():
        pytest.skip("no vault on this machine: nothing to take the register's shape from")
    build.mkdir(parents=True)
    env = git_env.scrubbed()

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, env=env)

    head = FC.vault_head_index()[0]
    for site in R.ISSUANCE_SITES:                                # the committed bytes, never the working copy's
        raw = subprocess.run(["git", "-C", str(R.DEFAULT_VAULT), "show",
                              f"{head}:{'/'.join(R.BUILD_DIR + (site.register,))}"],
                             check=True, capture_output=True, env=env).stdout
        (build / site.register).write_bytes(raw)
    assert live.is_dir()
    git("init", "-q"); git("config", "core.autocrlf", "false")
    git("add", "-A"); git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "planted")
    same = FC.register_copies(R.build_index(tmp_path), None, vault=tmp_path)
    assert same.unread == "" and same.disagreements == () and len(same.commit) == 40
    idx = R.build_index(tmp_path)
    closed = next(i for i in idx.issuances if i.prefix == "CL" and i.is_active and not FC.status_reads_open(i))
    path = build / "open-items.md"
    lines = path.read_bytes().split(b"\n")
    n = next(k for k, ln in enumerate(lines) if ln.startswith(f"| **CL-{closed.local}** |".encode()))
    cells = lines[n].rstrip(b"\r").rstrip().rstrip(b"|").split(b"|")
    cells[-1] = b" OPEN "
    lines[n] = b"|".join(cells) + b"|" + (b"\r" if lines[n].endswith(b"\r") else b"")
    path.write_bytes(b"\n".join(lines))
    got = FC.register_copies(R.build_index(tmp_path), None, vault=tmp_path)
    assert [(d.row, d.working, d.committed) for d in got.disagreements] == [
        (closed.local, FC.COPY_OPEN, FC.COPY_NOT_OPEN)]


# ---------------------------------------------------------------- the dispatcher
BATCH = D.Batch("B-T", "2026-11-20", ("F29-X", "F30-Y"), "yes", "amos-assistant")


def _pick(disputed=None, **kw):
    base = dict(blocked={}, finished=set(), held={}, known={"F29-X", "F30-Y"})
    base.update(kw)
    return D.pick_next(BATCH, [["F29-X"], ["F30-Y"]], disputed=disputed, **base)


def test_plant_a_cluster_holding_a_disputed_row_is_not_handed():
    """RED on eff97425: `pick_next` takes no `disputed`, and F29 is the first approved cluster in build order."""
    line = "CL-292 reads OPEN in the vault working copy and not open at vault HEAD 2d8a7a8"
    p = _pick({"F29-X": [line]})
    assert p.cluster == "F30-Y"
    assert ("F29-X", f"{D.DISPUTED} ({line}): not handed until they agree") in p.skipped


def test_twin_with_no_dispute_the_first_cluster_in_build_order_is_handed():
    assert _pick().cluster == "F29-X" and _pick({}).cluster == "F29-X"


def test_a_disputed_cluster_is_not_offered_for_research_nor_named_outside():
    p = _pick({"F29-X": ["l"]}, blocked={"F29-X": ["R-1"], "F30-Y": ["R-2"]})
    assert p.cluster == "F30-Y" and p.research_only
    out = D.pick_next(D.Batch("B-T", "2026-11-20", ("F30-Y",), "yes", "amos-assistant"), [["F29-X"], ["F30-Y"]],
                      blocked={}, finished={"F30-Y"}, held={}, known={"F29-X", "F30-Y"}, disputed={"F29-X": ["l"]})
    assert out.cluster is None and out.outside == []


def test_a_held_cluster_keeps_its_own_skip_words():
    p = _pick({"F29-X": ["l"]}, held={"F29-X": "A3"})
    assert ("F29-X", "OPEN to A3") in p.skipped


def _world(monkeypatch, tmp_path, copies):
    """`read_world` over the REAL pick, a planted board of two clusters and a planted register reading."""
    from adaptive_apex.governance import assignments as AS
    fc = D._tools_module("fold_clusters")
    clusters = (fc.Cluster(key="F29-X", mechanism="m", rows=("292",), founded_on=("292",), files=(), tier=1),
                fc.Cluster(key="F30-Y", mechanism="m", rows=("400",), founded_on=("400",), files=(), tier=1))
    monkeypatch.setattr(fc, "CLUSTERS", clusters)
    monkeypatch.setattr(fc, "open_rows", lambda *a, **k: set(copies.open_working))
    monkeypatch.setattr(fc, "done_keys", lambda *a, **k: {c.key for c in clusters
                                                          if all(r not in copies.open_working for r in c.rows)})
    monkeypatch.setattr(D, "copies_view", lambda fc_: copies)
    monkeypatch.setattr(D, "waves_view", lambda fc_, live=None: (
        [[c for c in clusters if any(r in (live or ()) for r in c.rows)]], {}, None))
    monkeypatch.setattr(AS, "ledger_path", lambda root=None: tmp_path / "board.jsonl")
    live = tmp_path / "live"
    live.mkdir()
    D.write_batch(D.batch_path(live), batch_id="B-T", on="2026-11-20", clusters=("F29-X", "F30-Y"), quote="yes",
                  by=D.BATCH_WRITER, actor=D.BATCH_WRITER, known={"F29-X", "F30-Y"})
    return D.read_world("A15", live=live, assign_root=tmp_path)


def test_plant_read_world_does_not_hand_the_f29_phantom_and_names_the_row(monkeypatch, tmp_path):
    """The 2026-11-19 world: CL-292 OPEN in the working copy, FIXED at HEAD. RED on eff97425 (F29-X is picked)."""
    copies = _copies(_index(r292="OPEN", r400="OPEN"), _index(r292=FIXED, r400="OPEN"))
    r = _world(monkeypatch, tmp_path, copies)
    assert r.pick.cluster == "F30-Y"
    assert r.disputes == ["CL-292 reads OPEN in the vault working copy and not open at vault HEAD 2d8a7a8"]
    assert any(line.startswith("REGISTER COPIES DISAGREE: CL-292 reads OPEN") for line in D.render(r))


def test_twin_read_world_hands_the_first_cluster_when_the_copies_agree(monkeypatch, tmp_path):
    copies = _copies(_index(r292="OPEN", r400="OPEN"), _index(r292="OPEN", r400="OPEN"))
    r = _world(monkeypatch, tmp_path, copies)
    assert r.pick.cluster == "F29-X" and r.disputes == []
    assert not any("REGISTER COPIES" in line for line in D.render(r))


def test_an_uncommitted_fixed_cell_does_not_read_its_cluster_done(monkeypatch, tmp_path):
    """The other direction: the working copy says finished, HEAD says OPEN. The cluster is neither done nor handed."""
    copies = _copies(_index(r292=FIXED, r400="OPEN"), _index(r292="OPEN", r400="OPEN"))
    r = _world(monkeypatch, tmp_path, copies)
    assert r.pick.cluster == "F30-Y"
    assert [why for k, why in r.pick.skipped if k == "F29-X"][0].startswith(D.DISPUTED)


def test_an_unreadable_committed_copy_is_said_and_the_working_copy_reading_stands(monkeypatch, tmp_path):
    copies = FC.RegisterCopies(frozenset({"292", "400"}), None, "", (), "the committed register (RuntimeError: x)")
    r = _world(monkeypatch, tmp_path, copies)
    assert r.pick.cluster == "F29-X"
    assert any("UNVERIFIED" in u and "the committed register" in u for u in r.unread)


def test_the_submit_route_prints_the_dispute_lines(tmp_path):
    r = D.Reading("A15", False, "busy", None, D.Pick(None), disputes=["CL-292 reads OPEN in x and not open at y"])
    out = D.hand_on_submit("A15", owner="A15", job_id="J", on="2026-11-20", main=None, live=tmp_path,
                           read=lambda *a, **k: r, timeout=0.5)
    assert out[0].startswith("REGISTER COPIES DISAGREE: CL-292") and out[-1].startswith("NEXT: no new cluster")


# ---------------------------------------------------------------- the close's check R
def _a(rows):
    return SimpleNamespace(all_rows=rows, cluster="F29-X", moved_out={})


def test_plant_check_r_names_both_readings_of_a_disputed_open_row():
    """RED on eff97425: R read 'open row(s) [CL-292]' and nothing else, a residue indistinguishable from work."""
    c = SimpleNamespace(key="F29-X", rows=("292",))
    line = "CL-292 reads OPEN in the vault working copy and not open at vault HEAD 2d8a7a8"
    ok, detail = HC.check_rows(c, _a(["CL-292"]), {"292"}, {"F29-X": c}, copy_notes={"292": line})
    assert not ok and line in detail and "the register's two copies disagree (R4(a))" in detail


def test_twin_check_r_reads_as_before_with_no_dispute():
    c = SimpleNamespace(key="F29-X", rows=("292",))
    assert HC.check_rows(c, _a(["CL-292"]), set(), {"F29-X": c}) == (True, "every row folded")
    assert HC.check_rows(c, _a(["CL-292"]), {"292"}, {"F29-X": c}) == (False, "open row(s) ['CL-292']")
    assert HC.check_rows(c, _a(["CL-292"]), set(), {"F29-X": c}, copy_notes={"999": "x"})[0] is True


def test_check_r_says_when_the_committed_copy_could_not_be_read():
    c = SimpleNamespace(key="F29-X", rows=("292",))
    ok, detail = HC.check_rows(c, _a(["CL-292"]), set(), {"F29-X": c}, copies_unread="the committed register (x)")
    assert ok and detail == "every row folded (UNVERIFIED against the committed register: the committed register (x))"


def test_the_close_reads_the_copies_only_when_it_reads_the_live_register():
    """`verify` handed its open rows (every planted close) never reads the vault for the copies."""
    import inspect
    src = inspect.getsource(HC.verify)
    body = src[src.index("if open_rows is None:"):]
    assert "(copies_f or register_copy_notes)()" in body.split("if done is None:")[0]
    assert "live |= set(copy_notes)" in body.split("if done is None:")[0]
    assert "copy_notes=copy_notes, copies_unread=copies_unread" in src


def test_register_copy_notes_never_raises(monkeypatch):
    fc = HC._tools_module("fold_clusters")
    monkeypatch.setattr(fc, "register_copies", lambda *a, **k: (_ for _ in ()).throw(OSError("gone")))
    notes, unread = HC.register_copy_notes()
    assert notes == {} and "OSError: gone" in unread


def test_the_gate_runs_on_the_shipped_path_and_its_plant_fires_on_a_small_world():
    spec = importlib.util.spec_from_file_location("mc_cl890", REPO / "scripts" / "mc_cl890_register_copies.py")
    mc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mc)
    out = mc.run(60, [890])
    assert all(mc.verdicts(out).values()), mc.verdicts(out)
    assert out["t"]["WC"]["phantom"] > 0 and out["t"]["BUILT"]["phantom"] == 0
