"""F27 FAULT-INTAKE (CL-117): the fault log's one door.

Every test that writes works on COPIES of the real vault log, the real
`benchmark.py` and the real `fold_clusters.py` under tmp_path — the door is
proved against the files it will actually meet, never against a toy table.
"""
from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance.id_registry import FAULT_LOG_HEADER, _cells

REPO = Path(__file__).resolve().parents[1]
from adaptive_apex.governance.vault_path import vault_root  # noqa: E402

VAULT_LOG = vault_root() / FI.VAULT_LOG_REL       # F100: the one resolver
BENCH = REPO / "adaptive_apex" / "health" / "benchmark.py"
CLUSTERS = REPO / "tools" / "fold_clusters.py"
sys.path.insert(0, str(REPO / "tools"))


def healthy(**over) -> dict:
    d = dict(
        fault="**[HEALTH]** a planted fault with a |rho| in it",
        where="`adaptive_apex/governance/fault_intake.py` `validate`",
        today="nothing checks it",
        evidence="measured 2026-10-07: one planted instance",
        why="a row nobody can read is work nobody can pick up",
        owner="eng", needs_ruling="no", fault_class="K00:design",
        class_comment="a planted test row", cluster="F27-FAULT-INTAKE",
        owner_module="adaptive_apex/governance/fault_intake.py")
    d.update(over)
    return d


def keys():
    return list(FI._cluster_rows(CLUSTERS.read_text(encoding="utf-8")))


@pytest.fixture
def estate(tmp_path):
    if not VAULT_LOG.exists():
        pytest.skip("the vault is not on this machine")
    v, b, c = tmp_path / "open-items.md", tmp_path / "benchmark.py", tmp_path / "fold_clusters.py"
    # F100 / CL-342 item 4 (addendum 845): the register AT THE RATCHET PIN,
    # never the live file, so a peer's unsaved row cannot move a door test
    from adaptive_apex.governance.vault_path import committed_bytes
    from tests.test_one_register import UNFOLDED_CL_VAULT as pin
    v.write_bytes(committed_bytes(Path(FI.VAULT_LOG_REL).as_posix(), pin, VAULT_LOG.parents[1]))
    # CL-402: the benchmark copy is the LIVE file, so it may class ids the
    # pinned log has not issued; the copy drops them, or every planted door
    # refuses its next id as already classed until the next re-pin
    b.write_text(FI.classes_ahead_dropped(BENCH.read_text(encoding="utf-8"),
                                          v.read_text(encoding="utf-8"))[0],
                 encoding="utf-8", newline="")
    c.write_bytes(CLUSTERS.read_bytes())
    # F91 / CL-305: every row has an owner, so the planted estate carries its
    # own assignments ledger with F27 OPEN — never the live one.
    from adaptive_apex.governance import assignments as AS
    asg = tmp_path / "assignments"
    AS.hand("F27-FAULT-INTAKE", "planted-owner", by="planted", on="2026-10-17",
            rows=[], root=asg)
    return {"vault": v, "benchmark": b, "clusters": c,
            "lock": tmp_path / "door.md.lock", "dir": tmp_path, "assign": asg}


def _run(estate, draft: dict, write=True):
    import log_fault
    p = estate["dir"] / f"draft{len(list(estate['dir'].glob('draft*')))}.json"
    p.write_text(json.dumps(draft), encoding="utf-8")
    return log_fault.run(p, write, vault=estate["vault"], benchmark=estate["benchmark"],
                         clusters=estate["clusters"], lock=estate["lock"], quiet=True,
                         on="2026-10-17", assign_root=estate["assign"])


# ------------------------------------------------------------ encoding

def test_a_literal_pipe_is_escaped_and_reads_back_through_the_tables_own_parser():
    d = FI.FaultDraft.from_dict(healthy(today="a |b| c\nsecond line"))
    row = FI.compose_row(7, d)
    got = _cells(row)
    assert len(got) == len(FAULT_LOG_HEADER) == 10
    assert got[1] == d.fault and got[3] == "a |b| c second line"
    assert got[8] == "—" and got[9] == "OPEN"


def test_encoding_is_idempotent():
    once = FI.encode_cell("x | y")
    assert FI.encode_cell(once) == once == r"x \| y"


# ---------------------------------------------------------- validation

def test_a_healthy_draft_has_no_refusal():
    probs = FI.validate(FI.FaultDraft.from_dict(healthy()), cluster_keys=keys())
    assert [p for p in probs if p.fatal] == []


PLANTS = {
    "CELL_EMPTY": dict(why="  "),
    "WHERE_NO_PATH": dict(where="the loop, somewhere"),
    "OWNER_UNKNOWN": dict(owner="somebody"),
    "RULING_CELL": dict(needs_ruling="only if the repair moves a verdict"),
    "RULING_AMBIGUOUS": dict(needs_ruling="no for the record; **YES** later, if X"),
    "EVIDENCE_UNDATED": dict(evidence="measured last week"),
    "CLASS_UNKNOWN": dict(fault_class="K99"),
    "CLASS_K00_REASON": dict(fault_class="K00:because"),
    "CLUSTER_UNKNOWN": dict(cluster="F99-NOWHERE"),
    "CLUSTER_CHOICE": dict(new_cluster={"key": "F99-X", "mechanism": "m",
                                        "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_FIELDS": dict(cluster=None, new_cluster={"key": "F99-X"}),
    "NEW_CLUSTER_EXISTS": dict(cluster=None, new_cluster={
        "key": "F27-FAULT-INTAKE", "mechanism": "m", "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_KEY": dict(cluster=None, new_cluster={
        "key": "no-number-here", "mechanism": "m", "files": ["a.py"], "tier": 3}),
    "NEW_CLUSTER_NUMBER_TAKEN": dict(cluster=None, new_cluster={
        "key": "F27-A-DIFFERENT-NAME", "mechanism": "m", "files": ["a.py"], "tier": 3}),
}


@pytest.mark.parametrize("code", sorted(PLANTS))
def test_each_planted_defect_is_refused_by_its_own_rule(code):
    probs = FI.validate(FI.FaultDraft.from_dict(healthy(**PLANTS[code])),
                        cluster_keys=keys())
    assert code in {p.code for p in probs if p.fatal}, probs


def test_an_absent_path_warns_and_does_not_refuse_because_absence_can_be_the_fault():
    probs = FI.validate(FI.FaultDraft.from_dict(
        healthy(where="`artifacts/no_such_store_xyz.json` has no producer",
                owner_module="artifacts/no_such_store_xyz.json")),
        cluster_keys=keys())
    assert {p.code for p in probs} == {"WHERE_PATH_ABSENT"}
    assert not any(p.fatal for p in probs)


def test_an_unknown_draft_field_is_refused_rather_than_dropped():
    with pytest.raises(FI.IntakeRefused):
        FI.FaultDraft.from_dict(healthy(stauts="OPEN"))


# ------------------------------------------------------------ issuance

def test_the_next_id_skips_a_withdrawn_id_and_never_reissues_it():
    text = "| **CL-1** | a |\n| **CL-2** | b |\n| **CL-3** | c |\n"
    assert FI.next_id(text, {}) == 4
    assert FI.next_id(text, {"4": "withdrawn"}) == 5
    assert FI.next_id(text, {"9": "withdrawn"}) == 10


def test_the_live_withdrawn_ids_were_issued_to_no_row():
    if not VAULT_LOG.exists():
        pytest.skip("the vault is not on this machine")
    issued = set(FI.issued_ids(VAULT_LOG.read_text(encoding="utf-8")))
    withdrawn = {int(k) for k in FI.WITHDRAWN_FAULT_IDS}
    assert withdrawn and not (withdrawn & issued)
    assert all(reason.strip() for reason in FI.WITHDRAWN_FAULT_IDS.values())
    assert max(withdrawn) < max(issued)


def test_a_class_ahead_of_the_pinned_log_is_dropped_from_the_copy_and_the_door_issues(estate):
    """CL-402. PLANT: the estate's benchmark copy classes the id the pinned log
    would issue next, as a live benchmark does once a peer's door call lands
    after the pin; the door refuses that id, which is the defect. TWIN: the
    same text through `classes_ahead_dropped` drops exactly that line and the
    door issues the id. Every other line of the copy is kept."""
    log = estate["vault"].read_text(encoding="utf-8")
    nxt = FI.next_id(log)
    clean = estate["benchmark"].read_text(encoding="utf-8")
    planted = FI.add_fault_class(clean, f"CL-{nxt}", "K05", "planted ahead of the pin")
    estate["benchmark"].write_text(planted, encoding="utf-8", newline="")
    with pytest.raises(FI.IntakeRefused, match=f"CL-{nxt} already has a FAULT_CLASS entry"):
        _run(estate, healthy())
    kept, dropped = FI.classes_ahead_dropped(planted, log)
    assert dropped == [nxt]
    assert [l for l in kept.split("\n") if f'"CL-{nxt}":' not in l] == kept.split("\n")
    assert set(planted.split("\n")) - set(kept.split("\n")) == {f'    "CL-{nxt}": "K05",'}
    assert FI.classes_ahead_dropped(kept, log) == (kept, [])
    estate["benchmark"].write_text(kept, encoding="utf-8", newline="")
    assert _run(estate, healthy()) == 0
    assert f"| **CL-{nxt}** |" in estate["vault"].read_text(encoding="utf-8")


def test_an_insert_changes_no_other_line_and_a_tamper_is_refused(estate):
    text = estate["vault"].read_text(encoding="utf-8")
    new, at = FI.insert_row(text, "| **CL-9999** | x |")
    FI.prove_only_inserted(text, new, at)
    tampered = new.replace("| **CL-01** |", "| **CL-01**  |", 1)
    with pytest.raises(FI.IntakeRefused):
        FI.prove_only_inserted(text, tampered, at)


# -------------------------------------------------------- code patches

def _changed_lines(a: str, b: str):
    import difflib
    return [l for l in difflib.ndiff(a.split("\n"), b.split("\n"))
            if l[:1] in "+-"]


def test_a_fault_class_entry_is_added_and_nothing_else_moves():
    src = BENCH.read_text(encoding="utf-8")
    out = FI.add_fault_class(src, "CL-9999", "K05", "a planted comment")
    ch = _changed_lines(src, out)
    assert all(l.startswith("+") for l in ch) and len(ch) == 2, ch
    with pytest.raises(FI.IntakeRefused):
        FI.add_fault_class(out, "CL-9999", "K05")


def _multi_row_key():
    rows = FI._cluster_rows(CLUSTERS.read_text(encoding="utf-8"))
    return next(k for k, v in rows.items() if len(v) > 1)


@pytest.mark.parametrize("which", ["one-row", "many-rows"])
def test_a_row_joins_a_cluster_and_only_that_line_changes(which):
    src = CLUSTERS.read_text(encoding="utf-8")
    key = "F27-FAULT-INTAKE" if which == "one-row" else _multi_row_key()
    before = FI._cluster_rows(src)
    out = FI.add_to_cluster(src, key, "9999")
    after = FI._cluster_rows(out)
    assert after[key] == tuple(before[key]) + ("9999",)
    assert {k: v for k, v in after.items() if k != key} == \
           {k: v for k, v in before.items() if k != key}
    ch = _changed_lines(src, out)
    assert len(ch) == 2, ch           # one line out, one line in


def test_a_new_cluster_is_appended_inside_the_tuple_and_reads_back():
    src = CLUSTERS.read_text(encoding="utf-8")
    nc = {"key": "F99-PLANTED", "mechanism": "a planted mechanism",
          "files": ["scripts/x.py"], "tier": 3, "note": "planted"}
    out = FI.add_cluster(src, nc, "9999")
    assert FI._cluster_rows(out)["F99-PLANTED"] == ("9999",)
    assert all(l.startswith("+") for l in _changed_lines(src, out))
    ast.parse(out)


# ---------------------------------------------------------- end to end

def test_the_door_writes_all_three_places_in_one_act(estate):
    raw_b = estate["vault"].read_bytes()
    before = estate["vault"].read_text(encoding="utf-8")
    n = FI.next_id(before)
    assert _run(estate, healthy()) == 0
    after = estate["vault"].read_text(encoding="utf-8")
    row = next(l for l in after.split("\n") if l.startswith(f"| **CL-{n}** |"))
    assert len(_cells(row)) == 10
    assert f'"CL-{n}": "K00:design",' in estate["benchmark"].read_text(encoding="utf-8")
    rows = FI._cluster_rows(estate["clusters"].read_text(encoding="utf-8"))
    assert rows["F27-FAULT-INTAKE"][-1] == str(n)
    assert len(after.split("\n")) == len(before.split("\n")) + 1
    # the vault file is CRLF: the new row must not become its one LF line
    raw_a = estate["vault"].read_bytes()
    if raw_b.count(b"\r\n") == raw_b.count(b"\n"):
        assert raw_a.count(b"\r\n") == raw_b.count(b"\r\n") + 1


def test_a_refused_draft_writes_nothing_anywhere(estate):
    snap = {k: estate[k].read_bytes() for k in ("vault", "benchmark", "clusters")}
    assert _run(estate, healthy(owner="nobody")) == 1
    assert {k: estate[k].read_bytes() for k in snap} == snap


def test_a_row_into_an_owned_cluster_inherits_its_session(estate):
    """F91 / CL-305: an OPEN assignment's session owns every row logged into
    the cluster after it was handed — the door records row_added."""
    from adaptive_apex.governance import assignments as AS
    assert _run(estate, healthy()) == 0
    a = AS.current("F27-FAULT-INTAKE", estate["assign"])
    assert a.session == "planted-owner" and len(a.added) == 1


def test_a_row_into_an_unowned_cluster_with_no_owner_named_is_refused_and_writes_nothing(estate):
    """The plant: no OPEN assignment, no assign_to -> OWNER_UNNAMED, nothing
    written anywhere. Its twin names the owner and is handed."""
    from adaptive_apex.governance import assignments as AS
    snap = {k: estate[k].read_bytes() for k in ("vault", "benchmark", "clusters")}
    other = "F21-GOVERNANCE-TOOLING"
    assert _run(estate, healthy(cluster=other)) == 1
    assert {k: estate[k].read_bytes() for k in snap} == snap
    assert AS.current(other, estate["assign"]) is None
    twin = healthy(cluster=other, assign_to={"session": "s2", "handed_by": "planted"})
    assert _run(estate, twin) == 0
    a = AS.current(other, estate["assign"])
    assert a.session == "s2" and a.state == "OPEN" and len(a.rows) == 1


def test_a_second_owner_for_an_owned_cluster_is_refused(estate):
    assert _run(estate, healthy(assign_to={"session": "s2", "handed_by": "x"})) == 1


def test_a_failed_owner_write_restores_the_three_files(estate, monkeypatch):
    from adaptive_apex.governance import assignments as AS
    snap = {k: estate[k].read_bytes() for k in ("vault", "benchmark", "clusters")}

    def boom(*a, **k):
        raise OSError("planted: the assignments ledger is unwritable")

    monkeypatch.setattr(AS, "add_row", boom)
    with pytest.raises(OSError):
        _run(estate, healthy())
    monkeypatch.undo()
    assert {k: estate[k].read_bytes() for k in snap} == snap


def test_a_failed_vault_write_restores_the_code_files(estate, monkeypatch):
    snap = {k: estate[k].read_bytes() for k in ("vault", "benchmark", "clusters")}
    real = Path.write_bytes

    def boom(self, data):
        if self == estate["vault"]:
            raise OSError("planted: the vault is locked by a reader")
        return real(self, data)

    monkeypatch.setattr(Path, "write_bytes", boom)
    with pytest.raises(OSError):
        _run(estate, healthy())
    monkeypatch.undo()
    assert {k: estate[k].read_bytes() for k in snap} == snap


def test_concurrent_doors_issue_distinct_contiguous_ids_and_lose_no_line(estate):
    before = estate["vault"].read_text(encoding="utf-8")
    start = FI.next_id(before)
    procs = []
    for k in range(6):
        p = estate["dir"] / f"cdraft{k}.json"
        p.write_text(json.dumps(healthy(fault=f"**[HEALTH]** concurrent {k}")),
                     encoding="utf-8")
        code = ("import sys; from pathlib import Path; "
                f"sys.path.insert(0, {str(REPO)!r}); sys.path.insert(0, {str(REPO / 'tools')!r}); "
                "import log_fault; "
                f"sys.exit(log_fault.run(Path({str(p)!r}), True, vault=Path({str(estate['vault'])!r}), "
                f"benchmark=Path({str(estate['benchmark'])!r}), clusters=Path({str(estate['clusters'])!r}), "
                f"lock=Path({str(estate['lock'])!r}), quiet=True, on='2026-10-17', "
                f"assign_root=Path({str(estate['assign'])!r})))")
        procs.append(subprocess.Popen([sys.executable, "-c", code], cwd=str(REPO)))
    assert [pr.wait(timeout=120) for pr in procs] == [0] * 6
    after = estate["vault"].read_text(encoding="utf-8")
    new = sorted(set(FI.issued_ids(after)) - set(FI.issued_ids(before)))
    assert new == list(range(start, start + 6))
    old_lines = before.split("\n")
    kept = [l for l in after.split("\n")
            if not re.match(r"^\| \*\*CL-(\d+)\*\* \|", l)
            or int(re.match(r"^\| \*\*CL-(\d+)\*\*", l).group(1)) < start]
    assert kept == old_lines
    rows = FI._cluster_rows(estate["clusters"].read_text(encoding="utf-8"))
    assert sorted(rows["F27-FAULT-INTAKE"][-6:], key=int) == [str(i) for i in new]


# ------------------------------------------------------------ the posture

def test_nothing_unattended_can_call_the_door():
    """HC-39d: the register is never written by an EMITTER. The door may be
    run by a person (a session) and by its own gate on tmp copies — nothing
    under `adaptive_apex/` and no loop or runner in `scripts/` imports it."""
    pat = re.compile(r"\b(fault_intake|log_fault)\b")
    offenders = []
    for root in ("adaptive_apex", "scripts"):
        for f in (REPO / root).rglob("*.py"):
            if f.name in ("fault_intake.py", "mc_fault_intake.py"):
                continue
            try:
                txt = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"^\s*(from|import)\s.*" + pat.pattern, txt, re.M):
                offenders.append(str(f.relative_to(REPO)))
    assert offenders == []


def test_the_audit_reads_every_existing_row_and_rewrites_none(tmp_path):
    if not VAULT_LOG.exists():
        pytest.skip("the vault is not on this machine")
    from adaptive_apex.research import write_fence
    # CL-566's mechanism (F106): "rewrites none" is proved by THIS process's
    # own writes, never by the live register's bytes, which every session's
    # door, ruling writer and register tool change while the audit runs.
    write_fence.arm([tmp_path])
    try:
        a = FI.audit_existing()
    finally:
        fenced = write_fence.disarm()
    assert fenced["refused"] == [] and fenced["unmediated"] == [], fenced
    assert set(FI.tally(a)) <= {"SHAPE", "WHERE_NO_PATH", "EVIDENCE_UNDATED",
                                "RULING_CELL", "RULING_AMBIGUOUS", "OWNER_UNKNOWN",
                                "CELL_EMPTY", "CLASS_UNKNOWN", "CLASS_K00_REASON",
                                "CLUSTER_CHOICE"}


def test_the_proposer_never_offers_more_than_three_and_never_a_zero():
    props = FI.propose_clusters("`scripts/loop_background.py` `tools/fold_clusters.py`")
    assert len(props) <= 3 and all(score > 0 for _, score, _ in props)
    assert FI.propose_clusters("no path at all") == []


# ------------------------------------------- the repaired contiguity check

@pytest.mark.parametrize("plant,parsed,carried,withdrawn,expect", [
    ("twin", [1, 2, 4], [1, 2, 4], {"3": "a block residue"}, None),
    ("parser misses a row", [1, 2], [1, 2, 3], {}, "carried and not parsed"),
    ("silent gap", [1, 2, 4], [1, 2, 4], {}, "SILENT gap"),
    ("withdrawn yet issued", [1, 2, 3], [1, 2, 3], {"3": "x"}, "withdrawn and issued"),
    ("withdrawn without a reason", [1, 2, 4], [1, 2, 4], {"3": " "}, "no reason"),
    ("parsed twice", [1, 2, 2], [1, 2], {}, "parsed twice"),
])
def test_the_repaired_id_space_check_fails_each_plant_and_passes_its_twin(
        plant, parsed, carried, withdrawn, expect):
    probs = FI.id_space_problems(parsed, carried, withdrawn)
    if expect is None:
        assert probs == []
    else:
        assert any(expect in p for p in probs), (plant, probs)


def test_a_taken_cluster_number_is_refused_inside_the_lock_too():
    """The exact-key test let a second F33 in (2026-10-07). The number is
    re-checked by `add_cluster` itself, so two doors racing on one number
    cannot both pass validation and both write."""
    src = CLUSTERS.read_text(encoding="utf-8")
    with pytest.raises(FI.IntakeRefused, match="taken"):
        FI.add_cluster(src, {"key": "F27-SOMETHING-ELSE", "mechanism": "m",
                             "files": ["a.py"], "tier": 3}, "9999")
    n = FI.next_cluster_number(FI._cluster_rows(src))
    assert n > max(FI.cluster_number(k) or 0 for k in FI._cluster_rows(src))


def test_the_door_writes_keys_in_the_files_own_double_quotes():
    """A peer's key="F3 grep missed the door's repr()-quoted keys (2026-10-07)."""
    out = FI.add_cluster(CLUSTERS.read_text(encoding="utf-8"),
                         {"key": "F99-PLANTED", "mechanism": "it's planted",
                          "files": ["scripts/x.py"], "tier": 3, "note": "n"}, "9999")
    assert 'key="F99-PLANTED"' in out and "key='F99" not in out
    assert FI._cluster_rows(out)["F99-PLANTED"] == ("9999",)


# ------------------------------------------------------------ CL-363: one register read

def _counted_index(monkeypatch, index=None):
    """Route `build_index()` to an empty index and count the reads. Each read
    returns a NEW object unless one is given, so `is` proves one read."""
    import adaptive_apex.governance.id_registry as IR
    calls = []

    def fake(*a, **k):
        calls.append(1)
        return IR.Index(()) if index is None else index
    monkeypatch.setattr(IR, "build_index", fake)
    return calls


def test_one_proposal_reads_the_register_once_whatever_the_cluster_count(monkeypatch):
    """CL-363: the proposal parsed the whole register once PER CLUSTER (101 on
    2026-10-23), so its cost grew with the map. One read now, however many
    clusters; none when the Where cell names nothing that can score; none when
    the caller hands its own index."""
    import adaptive_apex.governance.id_registry as IR
    calls = _counted_index(monkeypatch)
    fc = FI._clusters_module()
    where = "`tools/fold_clusters.py` `adaptive_apex/governance/fault_intake.py`"
    FI.propose_clusters(where)
    assert len(calls) == 1
    FI.propose_clusters(where, clusters=tuple(fc.CLUSTERS) * 3)
    assert len(calls) == 2
    FI.propose_clusters(where, index=IR.Index(()))
    FI.propose_clusters("no path at all")
    assert len(calls) == 2


def test_every_cluster_in_one_proposal_is_scored_from_the_same_index(monkeypatch):
    """CL-363: one snapshot per answer. Before, a write landing mid-proposal
    could score early clusters on the old register and late ones on the new
    (read skew, Berenson et al. 1995, A5A); the gate plants exactly that."""
    _counted_index(monkeypatch)
    fc = FI._clusters_module()
    seen = []
    real = fc.row_modules

    def spy(c, open_only=False):      # the seam's call shape, as at HEAD
        seen.append(fc._index())       # the index this cluster would read
        return real(c, open_only=open_only)
    monkeypatch.setattr(fc, "row_modules", spy)
    FI.propose_clusters("`tools/fold_clusters.py`")
    assert len(seen) == len(fc.CLUSTERS)
    assert all(i is seen[0] for i in seen)
    # outside the proposal no index is held: each read is a fresh one
    assert fc._index() is not fc._index()


def test_the_cluster_views_read_the_register_once_per_view(monkeypatch):
    """CL-363's class beyond the door: `conflicts`, `waves` and `build_waves`
    walk every cluster and read one index for the walk; a surface or a claim
    handed an index reads none (an open-only surface used to read two)."""
    import adaptive_apex.governance.id_registry as IR
    calls = _counted_index(monkeypatch)
    fc = FI._clusters_module()
    for view in (fc.conflicts, fc.waves, lambda: fc.build_waves(set())):
        before = len(calls)
        view()
        assert len(calls) - before == 1, view
    idx, before = IR.Index(()), len(calls)
    for c in fc.CLUSTERS:
        fc.surfaces(c, open_only=True, index=idx)
    with fc.one_read(idx):
        for c in fc.CLUSTERS:
            fc.claim_units(c)
    assert len(calls) == before


def test_the_door_proposes_once_per_call_and_prints_that_answer(estate, monkeypatch, capsys):
    """CL-363: `log_fault.run` computed the proposals twice (once to validate,
    again to print), doubling the cost of every door call."""
    import log_fault
    real, n = FI.propose_clusters, []

    def counted(*a, **k):
        n.append(1)
        return real(*a, **k)
    monkeypatch.setattr(FI, "propose_clusters", counted)
    p = estate["dir"] / "cl363_draft.json"
    p.write_text(json.dumps(healthy()), encoding="utf-8")
    rc = log_fault.run(p, False, vault=estate["vault"], benchmark=estate["benchmark"],
                       clusters=estate["clusters"], lock=estate["lock"], quiet=False,
                       on="2026-10-23", assign_root=estate["assign"])
    assert rc == 0 and len(n) == 1
    assert "CLUSTER PROPOSALS" in capsys.readouterr().out
