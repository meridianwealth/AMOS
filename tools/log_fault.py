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


def run(draft_path: Path, write: bool, *, vault: Path = None,
        benchmark: Path = BENCHMARK, clusters: Path = CLUSTERS,
        lock: Path = LOCK, quiet: bool = False, on: str = None,
        assign_root=None, session: str = None) -> int:
    # R-F91-7's closure: the LOGGER is stamped beside the owner - the declared
    # session (--session, else AMOS_SESSION) and the harness's own session id
    logged_by = (session or os.environ.get("AMOS_SESSION") or "").strip()
    logger_id = os.environ.get("CLAUDE_CODE_SESSION_ID", "").strip()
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
    probs = FI.validate(d, cluster_keys=list(keys), proposals=props)
    probs += owner_problems(d, assign_root=assign_root)
    for p in probs:
        say(f"  {p}")
    fatal = [p for p in probs if p.fatal]
    if not quiet:
        _print_proposals(d.where, props)
    preview = FI.compose_row(FI.next_id(vault.read_text(encoding="utf-8")), d)
    say(f"ROW (id is provisional until --write takes the lock):\n  {preview}")
    if fatal:
        say(f"REFUSED: {len(fatal)} problem(s); nothing written.")
        return 1
    if not write:
        say("DRY RUN: conforms. Re-run with --write to log it.")
        return 0

    with FI.door_lock(lock):
        originals = {p: p.read_bytes() for p in (vault, benchmark, clusters)}
        mtimes = {p: p.stat().st_mtime_ns for p in originals}
        text = originals[vault].decode("utf-8")
        n = FI.next_id(text)
        local, cl_id = str(n), f"CL-{n}"
        row = FI.compose_row(n, d)
        new_vault, at = FI.insert_row(text, row)
        FI.prove_only_inserted(text, new_vault, at)
        new_bench = FI.add_fault_class(originals[benchmark].decode("utf-8"),
                                       cl_id, d.fault_class.strip(), d.class_comment)
        csrc = originals[clusters].decode("utf-8")
        new_clusters = (FI.add_to_cluster(csrc, d.cluster, local) if d.cluster
                        else FI.add_cluster(csrc, FI.note_with_declines(
                            d.new_cluster, d.not_joined), local))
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
            for p, body in ((benchmark, new_bench), (clusters, new_clusters),
                            (vault, new_vault)):
                p.write_bytes(body.encode("utf-8"))
                written.append(p)
            # F91: the owner, LAST — a refusal here restores all three files
            if d.assign_to:
                AS.hand(key, d.assign_to["session"], by=d.assign_to["handed_by"], on=on,
                        rows=[cl_id], root=assign_root,
                        why=f"named at the door with {cl_id}",
                        logged_by=logged_by, logger_session_id=logger_id)
                owner = d.assign_to["session"]
            else:
                owner = AS.add_row(key, cl_id, by="tools/log_fault.py", on=on,
                                   root=assign_root, logged_by=logged_by,
                                   logger_session_id=logger_id)["session"]
        except BaseException:
            for p in written:
                p.write_bytes(originals[p])
            raise
    say(f"LOGGED {cl_id} at {vault.name}:{at + 1}; FAULT_CLASS {d.fault_class}; "
        f"cluster {key}, owned by {owner}. OPEN, no disposition. "
        f"Stage the three files by explicit path after `git diff` on each.")
    return 0


def _today() -> str:
    """The date, read once at the door's edge (nothing downstream reads a clock)."""
    import datetime as _dt
    return _dt.date.today().isoformat()


def main(argv=None) -> int:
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
