r"""LOG A FAULT — the fault log's one intake door (F27, CL-117).

    py -3.14 tools/log_fault.py --draft my_fault.json            # dry run
    py -3.14 tools/log_fault.py --draft my_fault.json --write    # log it
    py -3.14 tools/log_fault.py --propose "`scripts/x.py` `adaptive_apex/y.py`"
    py -3.14 tools/log_fault.py --audit                          # existing rows

A DRAFT is a JSON object with every content cell, the benchmark class and the
cluster — the invoker decides all of them; the door decides none:

    {"fault": "**[HEALTH]** ...", "where": "`adaptive_apex/health/x.py` ...",
     "today": "...", "evidence": "measured 2026-10-07: ...", "why": "...",
     "owner": "eng", "needs_ruling": "no",
     "fault_class": "K05", "class_comment": "one line for benchmark.py",
     "owner_module": "adaptive_apex/health/x.py",
     "cluster": "F20-HEALTH-ESTATE"}

`owner_module` is the module whose code the FIX changes, and it must be the
FIRST backticked path in `where`. JOIN the cluster whose MECHANISM this is,
even when that cluster has already folded other rows (CL-166) — clusters are
by mechanism, and file overlap only orders work. A `new_cluster` while the
door proposed existing ones needs `"not_joined": {"<key>": "why its mechanism
differs"}` per proposed key (2026-10-08 clustering correction).

or, for a fault no cluster fits, `"new_cluster": {"key": "F33-...",
"mechanism": "...", "files": ["..."], "tier": 3, "note": "..."}` in place of
`"cluster"`. Run without `--write` first: it prints the refusals, the row as
it will land and the cluster proposals.

`--write` takes the door's lock, issues max(issued ∪ withdrawn) + 1 INSIDE it,
and writes three places in one act — the vault row, `FAULT_CLASS` in
`adaptive_apex/health/benchmark.py`, and the cluster in
`tools/fold_clusters.py` — proving every other line byte-identical and
restoring the originals if a later write fails. It does NOT commit, fold, or
write a disposition: a logged fault is OPEN, and folding it is a session's act.

OWNERSHIP (F91 / CL-305, addendum 773). Every row has an owning session. If
the cluster has an OPEN assignment
(`adaptive_apex/governance/assignments.py`), the row INHERITS that session and
the door appends `row_added`. If it has none, the draft names one,
`"assign_to": {"session": "...", "handed_by": "..."}`, and the door appends
`handed`. With neither, the door REFUSES (OWNER_UNNAMED). The event is written
LAST in the door's act, and a failure restores the three files.

THE HAND'S TREE (F27 / CL-642, ARCH-06 §28.F(i)). `assign_to` may carry
`"tree"`: the session's own worktree, resolved to its toplevel and refused if
it is the shared tree (OWNER_TREE, CL-580). Without it the door carries the
session's own engineering binding from the board, and records the line
(28.D) as `tools/assignments.py hand` does; with no binding it records none
and says so. A hand without a tree never unbinds a session.

ONE NUMBER SPACE (F27 / CL-657). The door's lock lives under the LIVE root,
and a new cluster's number is checked, inside that lock, against every
number the board records (withdrawn and renumbered ones included) and the
live tree's `tools/fold_clusters.py`, not only the running tree's copy.

A SITE ANOTHER OPEN ROW CITES (F27 / CL-1228). When an OPEN row already cites a
(file, line span), a 25+ character code quote or an external finding id the
draft cites, the door asks for `"related": {"CL-n": "how this row relates"}`
per such row (>= 20 chars), refuses without it, and writes each relation into
the new row's Today cell. It never refuses a shared site as such: read the row,
and if it IS your defect, add your evidence to it instead of logging.
(`adaptive_apex/governance/row_relations.py`.)

EXTERNAL FINDINGS (F27 / CL-1262, PROVISIONAL R-CL1262-1). `"sources":
["R01-EXT-2026-11-30:K10"]` names the qualified external finding ids the row is
logged from; each must be held by a list under `governance/external_intake/`
(`tools/external_intake.py`). The door writes them into the Evidence cell and,
inside its lock, marks each PENDING entry `ROW CL-n` (a fourth file to stage).

The library, its rules and their provenance: `adaptive_apex/governance/fault_intake.py`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fault_intake as FI          # noqa: E402

BENCHMARK = REPO / "adaptive_apex" / "health" / "benchmark.py"
CLUSTERS = REPO / "tools" / "fold_clusters.py"
LOCK = FI.DOOR_LOCK


def vault_log() -> Path:
    from adaptive_apex.governance.vault_path import vault_root
    return vault_root() / FI.VAULT_LOG_REL


def _print_proposals(where: str, props=None) -> None:
    m = FI.PROPOSER_MEASURED
    props = FI.propose_clusters(where) if props is None else props
    print(f"CLUSTER PROPOSALS (module overlap; measured leave-one-out: the right "
          f"cluster is first {m['top1']:.0%} and in the top three {m['top3']:.0%} "
          f"of the time over {m['n']} rows — a NARROWING, never the choice):")
    if not props:
        print("  none — no cluster's surface shares a module with this Where cell")
    for key, score, hit in props:
        print(f"  {key:34s} {score} shared: {', '.join(hit)}")


def owner_problems(d, *, assign_root=None) -> list:
    """F91 / CL-305: the row's owner - inherited from an OPEN assignment, or
    named by `assign_to`; never neither, and never a second owner. The rule is
    `assignments.owner_check`; the door only wraps it as Problems."""
    from adaptive_apex.governance import assignments as AS
    key = d.cluster or (d.new_cluster or {}).get("key")
    return [FI.Problem(code, msg) for code, msg in
            AS.owner_check(key, d.assign_to, assign_root)]


def _live_clusters(clusters: Path):
    """CL-657: the live tree's `fold_clusters.py`, read only when the door runs
    on the REAL tree file (a planted estate stays hermetic, CL-380)."""
    if Path(clusters).resolve() != CLUSTERS.resolve():
        return None
    from adaptive_apex.governance import live_root as LR
    return LR.live_root(REPO) / "tools" / "fold_clusters.py"


def _taken(clusters: Path, assign_root) -> set:
    return FI.shared_cluster_numbers(assign_root=assign_root,
                                     live_clusters=_live_clusters(clusters))


def _hand_line(clusters: Path):
    """ARCH-06 28.D: the line as read at this hand, as `tools/assignments.py
    hand` records it — only on the real tree (a planted estate has no line)."""
    if _live_clusters(clusters) is None:
        return None
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import promotion as P
    live = LR.live_root(REPO)
    return P.read_line(live, live)


def run(draft_path: Path, write: bool, *, vault: Path = None,
        benchmark: Path = BENCHMARK, clusters: Path = CLUSTERS,
        lock: Path = LOCK, quiet: bool = False, on: str = None,
        assign_root=None, session: str = None, lists_root: Path = None,
        lens_store=None) -> int:
    # R-F91-7's closure: the LOGGER is stamped beside the owner - the declared
    # session (--session, else AMOS_SESSION) and the harness's own session id
    logged_by = (session or os.environ.get("AMOS_SESSION") or "").strip()
    logger_id = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
    vault_given = vault is not None
    vault = vault or vault_log()
    say = (lambda *a: None) if quiet else print
    try:
        d = FI.FaultDraft.from_dict(json.loads(draft_path.read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, FI.IntakeRefused) as exc:
        say(f"REFUSED: the draft is unreadable: {exc}")
        return 2
    keys = FI._cluster_rows(clusters.read_text(encoding="utf-8"))
    # CL-363: proposed ONCE - validated and printed from the same answer
    props = FI.propose_clusters(d.where)
    # CL-657: a PREVIEW of the numbers other trees issued; re-read inside the lock
    # CL-834: the preview id for the K17 check; the issued id is checked again inside the lock
    preview_id = f"CL-{FI.next_id(vault.read_text(encoding='utf-8'))}"
    from adaptive_apex.governance import external_intake as EI
    from adaptive_apex.governance import row_relations as RR
    lists = None
    if d.sources:
        try:
            lists = EI.load_lists(lists_root or REPO)
        except (EI.IntakeListInvalid, ValueError, OSError) as exc:
            say(f"REFUSED: an intake list is unreadable: {exc}")
            return 1
    probs = FI.validate(d, cluster_keys=list(keys), proposals=props,
                        taken_numbers=_taken(clusters, assign_root), cl_id=preview_id,
                        rows=RR.parse_rows(vault.read_text(encoding="utf-8")), lists=lists)
    probs += owner_problems(d, assign_root=assign_root)
    # F231 / CL-1557: the break-test lens, asked at the door. A live invocation (no planted `vault`) reads the
    # live lens record; a planted estate reads only the store it names, so no door test reads live state.
    lens_path = lens_store if lens_store is not None else (None if vault_given else _lens_store())
    lens_rows = _lens_rows(lens_path)
    bt_cands = FI.breaktest_candidates(FI.draft_owner_module(d), lens_rows,
                                       FI.cluster_files(clusters.read_text(encoding="utf-8")))
    probs += FI.breaktest_problems(d, bt_cands, lens_rows)
    # CL-642: the tree the door's hand will record, resolved BEFORE any write
    hand_tree, tree_why = "", ""
    if d.assign_to:
        from adaptive_apex.governance import assignments as _AS
        try:
            hand_tree, tree_why = _AS.door_tree(d.assign_to["session"],
                                                str(d.assign_to.get("tree") or ""),
                                                root=assign_root)
        except _AS.AssignmentRefused as exc:
            probs.append(FI.Problem("OWNER_TREE", str(exc)))
    for p in probs:
        say(f"  {p}")
    fatal = [p for p in probs if p.fatal]
    if not quiet:
        _print_proposals(d.where, props)
    vtext = vault.read_text(encoding="utf-8")
    # CL-1420: the preview MARKS an owed relation, so the REFUSED line below always prints
    preview = FI.compose_row(FI.next_id(vtext), d, hits=RR.shared(FI.draft_text(d), RR.parse_rows(vtext)),
                             preview=True)
    say(f"ROW (id is provisional until --write takes the lock):\n  {preview}")
    if fatal:
        say(f"REFUSED: {len(fatal)} problem(s); nothing written.")
        return 1
    if not write:
        say("DRY RUN: conforms. Re-run with --write to log it.")
        return 0

    # CL-1262: the intake lists this row's sources mark, written in the same act
    list_files = sorted({EI.lists_dir(lists_root or REPO) / f"{str(s).split(':', 1)[0]}.json"
                         for s in (d.sources or [])})
    with FI.door_lock(lock):
        originals = {p: p.read_bytes() for p in (vault, benchmark, clusters, *list_files)}
        mtimes = {p: p.stat().st_mtime_ns for p in originals}
        text = originals[vault].decode("utf-8")
        n = FI.next_id(text)
        local, cl_id = str(n), f"CL-{n}"
        FI.check_k17_issued(d.fault_class, cl_id)        # CL-834: on the ISSUED id, inside the lock
        # CL-1228: the sites re-read INSIDE the lock; a row that arrived since the preview needs its relation too
        hits = RR.shared(FI.draft_text(d), RR.parse_rows(text))
        late = RR.relation_problems(hits, d.related or {})
        if late:
            raise FI.IntakeRefused(f"OPEN row(s) {', '.join(late)} cite a site this draft cites and landed "
                                   f"since the preview; give `related` a relation for each; nothing written")
        row = FI.compose_row(n, d, hits=hits)
        new_vault, at = FI.insert_row(text, row)
        FI.prove_only_inserted(text, new_vault, at)
        new_bench = FI.add_fault_class(originals[benchmark].decode("utf-8"),
                                       cl_id, d.fault_class.strip(), d.class_comment)
        csrc = originals[clusters].decode("utf-8")
        # CL-657: every number any tree issued, read INSIDE the shared lock
        new_clusters = (FI.add_to_cluster(csrc, d.cluster, local) if d.cluster
                        else FI.add_cluster(csrc, FI.note_with_declines(
                            d.new_cluster, d.not_joined), local,
                            taken=_taken(clusters, assign_root)))
        for p in originals:
            if p.stat().st_mtime_ns != mtimes[p]:
                raise FI.IntakeRefused(f"{p.name} changed while the door held its "
                                       f"lock — a writer that skips the door; "
                                       f"nothing written")
        from adaptive_apex.governance import assignments as AS
        key = d.cluster or d.new_cluster["key"]
        on = on or _today()
        written = []
        try:
            new_lists = []
            for lf in list_files:
                ltext = originals[lf].decode("utf-8")
                for s in d.sources or []:
                    rep_key, fid = str(s).split(":", 1)
                    if lf.stem == rep_key:
                        ltext = EI.mark_row(ltext, fid, cl_id)
                new_lists.append((lf, ltext))
            for p, body in ((benchmark, new_bench), (clusters, new_clusters),
                            (vault, new_vault), *new_lists):
                p.write_bytes(body.encode("utf-8"))
                written.append(p)
            # F91: the owner, LAST — a refusal here restores all three files
            if d.assign_to:
                AS.hand(key, d.assign_to["session"], by=d.assign_to["handed_by"], on=on,
                        rows=[cl_id], root=assign_root,
                        why=f"named at the door with {cl_id}",
                        logged_by=logged_by, logger_session_id=logger_id,
                        tree=hand_tree, line=_hand_line(clusters))
                owner = d.assign_to["session"]
            else:
                owner = AS.add_row(key, cl_id, by="tools/log_fault.py", on=on,
                                   root=assign_root, logged_by=logged_by,
                                   logger_session_id=logger_id)["session"]
        except BaseException:
            for p in written:
                p.write_bytes(originals[p])
            raise
    if d.assign_to:
        say(f"HAND (28.F(i), CL-642): tree {hand_tree or '-'} ({tree_why})")
    # F231 / CL-1557: each test the finder says MISSED this fault, a CAUGHT row found `later`, after the row
    # exists (the row is the fault the catch names). A failure here leaves the row logged and says how to finish.
    lens_failed = []
    for tid, by in FI.breaktest_catches(d):
        try:
            import breaktest_register as _BTR
            _BTR.caught(lens_path, tid, by, "later", cl_id, logged_by or "tools/log_fault.py", on)
            say(f"LENS: CAUGHT {tid} found later by {by!r}, fault {cl_id}")
        except Exception as exc:                                   # noqa: BLE001 - reported, never swallowed
            lens_failed.append(tid)
            say(f"LENS NOT WRITTEN for {tid} ({exc}); finish it: py -3.14 tools/breaktest_register.py caught "
                f"{tid} --by \"{by}\" --found later --fault {cl_id} --session {logged_by or '<you>'}")
    say(f"LOGGED {cl_id} at {vault.name}:{at + 1}; FAULT_CLASS {d.fault_class}; "
        f"cluster {key}, owned by {owner}. OPEN, no disposition. "
        f"Stage the {3 + len(list_files)} files by explicit path after `git diff` on each.")
    return 3 if lens_failed else 0


def _lens_store():
    """The live lens record (F231 / CL-1557), named through the one writer's own path."""
    import breaktest_register as _BTR
    return _BTR.store_path()


def _lens_rows(path) -> list:
    if path is None:
        return []
    from adaptive_apex.research import breaktest_record as BR
    return BR._read(path)


def _today() -> str:
    """The date, read once at the door's edge (nothing downstream reads a clock)."""
    import datetime as _dt
    return _dt.date.today().isoformat()


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draft", type=Path)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--session", help="the session running the door (default AMOS_SESSION); "
                                      "stamped as logged_by (R-F91-7)")
    ap.add_argument("--propose", metavar="WHERE")
    ap.add_argument("--audit", action="store_true",
                    help="which door rules each EXISTING row fails (read-only)")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if args.propose:
        _print_proposals(args.propose)
        return 0
    if args.audit:
        a = FI.audit_existing()
        for cid, codes in sorted(a.items(), key=lambda kv: int(kv[0].split("-")[1])):
            print(f"  {cid:7s} {', '.join(codes)}")
        print(f"{len(a)} existing rows fail at least one rule: "
              f"{dict(FI.tally(a).most_common())}. Read-only: the door refuses "
              f"NEW rows and never rewrites old ones.")
        return 0
    if not args.draft:
        ap.error("--draft, --propose or --audit")
    try:
        return run(args.draft, args.write, session=args.session)
    except FI.IntakeRefused as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
