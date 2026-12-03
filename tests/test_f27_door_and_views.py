"""F27-FAULT-INTAKE, the 2026-11-11 hand (session A4): CL-641, CL-642, CL-645, CL-657.

Each fault has a RED plant (the defect, as it stood at the base dd96c089) and a
GREEN twin on the same path (the healthy case, which passes before and after).

* CL-641 — three owners read "does this Needs-a-ruling cell lead with YES":
  the door (`fault_intake.validate`), the sitting (`alerts/rulings.ruling_cell`)
  and the recorder (`ruling_record._lead_ok`). They disagreed on a colon lead
  and on a struck lead (`~~no~~ **YES** — ...`, live on CL-203 and CL-465):
  the sitting routed both to Hussain as owed, the recorder refused to write his
  answer. One predicate now, `rulings.yes_lead`; the door stays the strict
  WRITER of the canonical form.
* CL-642 — the door's `handed` event carried no tree and no line. It now
  carries the tree it is given, else the session's own engineering binding.
* CL-645 — `--status` packed waves with the legacy `waves()`; it now reads the
  two-layer `next_view`, the same answer `--waves` gives.
* CL-657 — the door issued a new cluster's number from the running tree's own
  `fold_clusters.py` under a lock in that tree's `data/`; the number is now
  checked against every tree's keys the board records, under one lock at the
  live root.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from adaptive_apex.alerts import rulings as RL                     # noqa: E402
from adaptive_apex.governance import assignments as AS             # noqa: E402
from adaptive_apex.governance import fault_intake as FI            # noqa: E402
from adaptive_apex.governance import live_root as LR               # noqa: E402
from adaptive_apex.governance import ruling_record as RR           # noqa: E402

from tests.test_fault_intake import _run, estate, healthy  # noqa: E402,F401  (estate is a fixture)

CLUSTERS = REPO / "tools" / "fold_clusters.py"


# ---------------------------------------------------------------- CL-641

#: every lead form the live log carried on 2026-11-11 (measured: 652 rows),
#: the colon form CL-616 and CL-618 were logged with, and the struck lead
LEADS = [
    "**YES** — R-X, raised", "**YES** - R-X", "**YES** *(dated)*", "**YES**",
    "**YES** (see)", "**YES**: raised at the door", "YES — bare",
    "~~no~~ **YES** — R-CL203-1, raised", "~~no - a check repair~~ **YES** — raised",
    "~~**YES**~~ RULED by Hussain", "no", "no — a repair", "no; the rest",
    "no *(note)*", "RULED by Hussain (addendum 1)", "", "yes — lower case",
]


def _sitting_reads_yes(cell: str) -> bool:
    return RL.ruling_cell(cell)[0] in (RL.OWED, RL.RULED, RL.PROVISIONAL)


@pytest.mark.parametrize("cell", ["~~no~~ **YES** — R-CL203-1, raised 2026-11-03",
                                  "**YES**: raised at the door"])
def test_plant_the_recorder_reads_every_yes_lead_the_sitting_routes(cell):
    """RED at the base: the sitting queues it, the recorder refused it."""
    assert _sitting_reads_yes(cell)
    assert RR._lead_ok(cell)


def test_twin_the_recorder_still_refuses_a_cell_whose_lead_is_gone():
    """GREEN before and after: a lead replaced by RULED text is recovered from
    history, never read as a lead (CL-16's case)."""
    for cell in ("RULED by Hussain (addendum 1)", "~~**YES**~~ RULED by Hussain", "no — x"):
        assert not RR._lead_ok(cell)


@pytest.mark.parametrize("cell", LEADS)
def test_one_predicate_every_reader_agrees(cell):
    """The three readers give one answer on every measured lead form."""
    lead = RL.yes_lead(cell)
    assert RR._lead_ok(cell) == lead
    stripped = RL.ruling_cell(cell)[0]
    assert (stripped in (RL.OWED, RL.RULED, RL.PROVISIONAL)) == lead


@pytest.mark.parametrize("cell,ok", [("**YES** — raised", True), ("**YES**", True),
                                     ("no — x", True), ("**YES**: raised", False),
                                     ("YES — raised", False), ("~~no~~ **YES** — x", False)])
def test_the_door_writes_only_the_canonical_lead(cell, ok):
    """The door is the WRITER: strict in what it sends (RFC 9413 s.5.1). A
    colon, an unbolded or a struck lead is refused at intake, where a new row
    has no history to repair it from."""
    from tests.test_fault_intake import healthy
    probs = FI.validate(FI.FaultDraft.from_dict(healthy(needs_ruling=cell)),
                        cluster_keys=["F27-FAULT-INTAKE"], proposals=[])
    assert ("RULING_CELL" not in {p.code for p in probs}) == ok


# ---------------------------------------------------------------- CL-657

def _board(tmp_path, events):
    root = tmp_path / "board"
    p = AS.ledger_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
    return root


def test_plant_a_number_another_tree_issued_is_taken(tmp_path):
    """RED at the base: the board records F900 handed from another worktree;
    this tree's file has no F900, and the door issued it again."""
    root = _board(tmp_path, [{"event": "handed", "cluster": "F900-OTHER-TREE",
                              "session": "B1", "by": "b", "on": "2026-11-11", "rows": []}])
    taken = FI.shared_cluster_numbers(assign_root=root, live_clusters=None)
    assert 900 in taken
    from tests.test_fault_intake import healthy
    d = healthy(cluster=None, new_cluster={"key": "F900-THIS-TREE", "mechanism": "m",
                                           "files": ["a.py"], "tier": 3})
    probs = FI.validate(FI.FaultDraft.from_dict(d), cluster_keys=["F27-FAULT-INTAKE"],
                        proposals=[], taken_numbers=taken)
    assert "NEW_CLUSTER_NUMBER_TAKEN" in {p.code for p in probs}
    with pytest.raises(FI.IntakeRefused, match="taken"):
        FI.add_cluster(CLUSTERS.read_text(encoding="utf-8"), d["new_cluster"], "9999",
                       taken=taken)


def test_plant_a_withdrawn_and_moved_number_stays_issued(tmp_path):
    """F156 and F158 were withdrawn and renumbered on 2026-11-11: an issued
    number is never reissued, withdrawn or not."""
    root = _board(tmp_path, [{"event": "withdrawn", "cluster": "F901-GONE",
                              "moved_to": "F902-SUCCESSOR", "session": "B1", "by": "b",
                              "on": "2026-11-11"}])
    assert {901, 902} <= FI.shared_cluster_numbers(assign_root=root, live_clusters=None)


def test_twin_a_free_number_is_issued(tmp_path):
    root = _board(tmp_path, [])
    taken = FI.shared_cluster_numbers(assign_root=root, live_clusters=None)
    src = CLUSTERS.read_text(encoding="utf-8")
    n = FI.next_cluster_number(list(FI._cluster_rows(src)), taken=taken)
    out = FI.add_cluster(src, {"key": f"F{n}-FREE", "mechanism": "m", "files": ["a.py"],
                               "tier": 3}, "9999", taken=taken)
    assert f'key="F{n}-FREE"' in out


def test_the_live_tree_file_is_read_too(tmp_path):
    """A cluster committed into the shared tree but not yet synced into this
    worktree still takes its number."""
    live = tmp_path / "fold_clusters.py"
    live.write_text(FI.add_cluster(CLUSTERS.read_text(encoding="utf-8"),
                                   {"key": "F903-LIVE-ONLY", "mechanism": "m",
                                    "files": ["a.py"], "tier": 3}, "9998"),
                    encoding="utf-8")
    assert 903 in FI.shared_cluster_numbers(assign_root=_board(tmp_path, []),
                                            live_clusters=live)


def test_the_door_lock_lives_at_the_live_root():
    """RED at the base in a worktree: the lock was REPO-relative, so two trees
    took two different locks (LockFileEx locks one file's byte range)."""
    assert FI.door_lock_path(REPO) == LR.live_root(REPO) / FI.DOOR_LOCK_REL
    assert FI.DOOR_LOCK == FI.door_lock_path(FI.REPO)


def _new(key: str, **over) -> dict:
    """A healthy NEW-cluster draft: every cluster the door proposes for the
    healthy Where cell is declined with a reason, as the door requires."""
    base = healthy()
    props = FI.propose_clusters(base["where"])
    d = healthy(cluster=None, new_cluster={"key": key, "mechanism": "m", "files": ["a.py"],
                                           "tier": 3},
                not_joined={k: "a planted cluster whose mechanism is the test's own"
                            for k, _, _ in props})
    d.update(over)
    return d


def _next_in(estate) -> int:
    return FI.next_cluster_number(list(FI._cluster_rows(
        estate["clusters"].read_text(encoding="utf-8"))))


def test_plant_the_door_refuses_a_number_another_tree_issued_end_to_end(estate):
    """RED at the base: the board holds F<n> from another tree, the door's own
    copy of fold_clusters.py does not, and the door wrote a second F<n>."""
    n = _next_in(estate)
    AS.hand(f"F{n}-OTHER-TREE", "B1", by="planted", on="2026-11-11", rows=[],
            root=estate["assign"])
    d = _new(f"F{n}-THIS-TREE", assign_to={"session": "B2", "handed_by": "planted"})
    before = estate["clusters"].read_bytes()
    assert _run(estate, d) == 1
    assert estate["clusters"].read_bytes() == before


def test_twin_the_door_issues_the_next_free_number_end_to_end(estate):
    n = _next_in(estate)
    d = _new(f"F{n}-THIS-TREE", assign_to={"session": "B2", "handed_by": "planted"})
    assert _run(estate, d) == 0
    assert f"F{n}-THIS-TREE" in FI._cluster_rows(estate["clusters"].read_text(encoding="utf-8"))


# ---------------------------------------------------------------- CL-642

def _handed(estate, cluster):
    return [e for e in AS._rows(AS.ledger_path(estate["assign"]))
            if e.get("event") == "handed" and e.get("cluster") == cluster][-1]


def test_plant_the_door_hand_carries_the_sessions_own_tree(estate):
    """RED at the base: the door's `handed` row recorded no tree, though the
    session was bound to its own worktree (A6 and A7, 2026-11-11)."""
    AS.bind("B3", "C:/x/wt-B3", by="planted", on="2026-11-11", why="its worktree",
            root=estate["assign"])
    n = _next_in(estate)
    d = _new(f"F{n}-HANDED", assign_to={"session": "B3", "handed_by": "planted"})
    assert _run(estate, d) == 0
    assert _handed(estate, f"F{n}-HANDED").get("tree") == "C:/x/wt-B3"


def test_plant_the_door_hand_records_a_given_tree(estate, monkeypatch):
    """A folder inside a linked worktree is recorded as that worktree's
    toplevel. git's own answer is patched, so the test reads the same in a
    linked worktree, the main tree and an export with no repository."""
    from adaptive_apex.governance import session_binding as SB
    monkeypatch.setattr(SB, "where", lambda p: ("C:/x/wt-B4", "C:/x/main/.git"))
    monkeypatch.setattr(SB, "is_shared_tree", lambda p: False)
    n = _next_in(estate)
    d = _new(f"F{n}-GIVEN", assign_to={"session": "B4", "handed_by": "planted",
                                       "tree": "C:/x/wt-B4/tools"})
    assert _run(estate, d) == 0
    assert _handed(estate, f"F{n}-GIVEN")["tree"] == "C:/x/wt-B4"


def test_twin_no_binding_hands_without_a_tree_and_says_so(estate, capsys):
    """GREEN before and after: an unbound session is still handed (a fault for
    a cluster held for Hussain must be loggable); the door says no tree is
    recorded, and the binding is never invented."""
    n = _next_in(estate)
    d = _new(f"F{n}-UNBOUND", assign_to={"session": "B5", "handed_by": "planted"})
    assert _run(estate, d) == 0
    assert not _handed(estate, f"F{n}-UNBOUND").get("tree")


def test_twin_an_assistant_binding_is_never_carried_onto_a_hand(estate):
    """The assistant is bound to the shared tree in its governance role;
    copying that onto an engineering hand would rebind it ENGINEERING to the
    shared tree, which the routes refuse (28.F(v))."""
    AS.bind("amos-assistant", str(LR.live_root(REPO)), by="planted", on="2026-11-11",
            why="its role", role="assistant", root=estate["assign"])
    n = _next_in(estate)
    d = _new(f"F{n}-HELD", assign_to={"session": "amos-assistant", "handed_by": "planted"})
    assert _run(estate, d) == 0
    assert not _handed(estate, f"F{n}-HELD").get("tree")


def test_a_given_shared_tree_is_refused_for_an_engineering_hand(estate):
    n = _next_in(estate)
    d = _new(f"F{n}-SHARED", assign_to={"session": "B6", "handed_by": "planted",
                           "tree": str(LR.live_root(REPO))})
    before = estate["clusters"].read_bytes()
    assert _run(estate, d) == 1
    assert estate["clusters"].read_bytes() == before


def test_the_binding_survives_a_hand_with_no_tree():
    """The routing finding behind CL-642, pinned: a later hand that records no
    tree never unbinds (A6 and A7 read a session-start snapshot taken before
    either their bound row or the door's hand existed)."""
    from adaptive_apex.governance import session_binding as SB
    evs = [{"event": "bound", "cluster": "", "session": "B7", "tree": "C:/x/wt-B7",
            "role": "engineering", "by": "a", "why": "w", "on": "2026-11-11"},
           {"event": "handed", "cluster": "F1-X", "session": "B7", "by": "door",
            "rows": [], "on": "2026-11-11"}]
    assert SB.bindings(evs, "C:/main")["B7"].tree == "C:/x/wt-B7"


# ---------------------------------------------------------------- CL-645

def test_plant_status_packs_no_ruling_blocked_cluster(monkeypatch, capsys):
    """RED at the base: --status called the legacy waves(), which packs every
    unfinished cluster, ruling-blocked ones included."""
    import fold_clusters as FC
    live = [c for c in FC.CLUSTERS if c.key not in FC.done_keys()]
    blocked_key = live[0].key
    rows = list(FC.open_in(live[0], FC.open_rows()))
    if not rows:
        pytest.skip("the first live cluster has no open row to block on")
    monkeypatch.setattr(FC, "ruling_queue_ids", lambda: {f"CL-{rows[0]}"})
    B, blocked, err = FC.next_view()
    assert err is None and blocked_key in blocked
    assert blocked_key not in {c.key for w in B for c in w}
    monkeypatch.setattr(FC, "waves", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("--status read the legacy waves()")))
    FC.main(["--status"])
    out = capsys.readouterr().out
    wave_lines = [l for l in out.splitlines() if l.lstrip().startswith("build wave")]
    assert not any(blocked_key in l for l in wave_lines)
    # F160 / CL-1025 (4f07718c, ledger 0766b79b): the ruling-held section's heading reads RULING-HELD; this
    # assertion still read the old RULING-BLOCKED and went red at 4f07718c (corrected under CL-1046)
    assert "RULING-HELD" in out and blocked_key in out


def test_twin_status_and_waves_name_the_same_build_waves(monkeypatch, capsys):
    import fold_clusters as FC
    from adaptive_apex.alerts import rulings as RL
    monkeypatch.setattr(FC, "ruling_queue_ids", lambda: set())
    # Dated note 2026-11-13 (CL-707, session A9): next_view also holds a cluster DEFERRED to an occasion by
    # his ruling, so "nothing held" now plants an empty deferral as well as an empty queue. The claim is
    # unchanged; without this the twin read the live register, which since vault f4021ae holds F71.
    monkeypatch.setattr(RL, "deferred_ids", lambda *a, **k: set())
    B, blocked, err = FC.next_view()
    assert blocked == {} and err is None
    assert [[c.key for c in w] for w in B] == \
        [[c.key for c in w] for w in FC.build_waves(set())]


def test_status_says_so_when_the_sitting_is_unreadable(monkeypatch, capsys):
    import fold_clusters as FC

    def boom():
        raise RuntimeError("planted")
    monkeypatch.setattr(FC, "ruling_queue_ids", boom)
    B, blocked, err = FC.next_view()
    assert isinstance(err, RuntimeError)
    FC.main(["--status"])
    assert "UNREADABLE" in capsys.readouterr().out


def test_the_binding_verb_reads_the_board_now(tmp_path, monkeypatch, capsys):
    """CL-642's re-read: a session told "bound to no tree" at startup can ask
    the board as the routes read it, instead of asking to be rebound."""
    import assignments as CLI
    root = _board(tmp_path, [{"event": "bound", "cluster": "", "session": "B8",
                              "tree": "C:/x/wt-B8", "role": "engineering", "by": "a",
                              "why": "w", "on": "2026-11-11"}])
    monkeypatch.setattr(AS, "ledger_path", lambda r=None, _p=AS.ledger_path(root): _p)
    assert CLI.main(["binding", "--session", "B8"]) == 0
    assert "C:/x/wt-B8" in capsys.readouterr().out
    assert CLI.main(["binding", "--session", "B9"]) == 1
    assert "NO tree" in capsys.readouterr().out
