r"""Hand a cluster to a session, record its report, read the scoreboard (F91).

    py -3.14 tools/assignments.py hand F10-LOOP-COST-INPUT --session adaptive-apex-oneclick-prod-07 --by amos-assistant [--on 2026-10-17] [--why TEXT]
    py -3.14 tools/assignments.py report F10-LOOP-COST-INPUT --session S --by amos-assistant --file report.json
    py -3.14 tools/assignments.py status [CLUSTER]
    py -3.14 tools/assignments.py scoreboard
    py -3.14 tools/assignments.py orphans    # reports recorded under a key the close can never find (CL-452)
    py -3.14 tools/assignments.py release F10-... --by amos-assistant --why "re-handed to S2" [--no-note WHY]   # a deliberate re-hand
    py -3.14 tools/assignments.py pool F19-... --ruling 60393503 --quote "yes" --by amos-assistant --why "an ALONE wave held every other build"   # CL-911
    py -3.14 tools/assignments.py unpool F19-... --ruling "addendum 1400" --quote "run it tonight" --by amos-assistant --why "the only work left"
    py -3.14 tools/assignments.py ruled F91-SESSION-ACCOUNTABILITY --row CL-314 --addendum 792 --by amos-assistant [--on 2026-10-19]
    py -3.14 tools/assignments.py withdraw F99-OLD-KEY --to F100-NEW-KEY --by S --why "key collides with test plants"   # CL-343
    py -3.14 tools/assignments.py move F35-OLD --row CL-384 --to F111-NEW --by S --why "addendum 873, option a"   # CL-388
    py -3.14 tools/assignments.py correct-move F202-OLD --row CL-780 --recorded-to F208-X --to F211-Y --by S --why "collided key"   # CL-826

Addendum 773: handing a cluster to a session writes a dated row recording the
cluster, the session, its open rows at that moment, and who handed it. A fault
logged later into that cluster INHERITS the session (`tools/log_fault.py`).
The ledger is `adaptive_apex/governance/assignments.py`'s; this tool only
writes through it.

`report` is the ASSISTANT's act: it records that the five-section hand-off
report (FIX_DRILL.md, 2026-10-15) was RECEIVED. The file is a JSON object with
the keys landed, rulings, provisionals, still_open and suite, each a string
(`none` when empty), plus an optional `tests` list naming test files the
session says reach the cluster.

`ruled` is also the ASSISTANT's act (CL-314, addendum 792). It is recorded
when Hussain rules a row, in the same turn as the ruling. The nightly then
names a ruled row that no assignment holds after one run day
(HC.governance.assignments, RULED_UNHELD). Recording the ruling does not hand
the row: `hand` (or the door's inheritance) does.

`move` (CL-388) moves ONE row's accountability out of a cluster whose
assignment holds it, after a ruling re-clusters the row. The board must
already place the row in the successor: the board owns membership, and the
move only records where the accountability went. Hand the successor as
usual; the nightly names a moved open row it does not hold (MOVED_UNHELD).

`release` and `withdraw` end a hand for someone else, so they read the
research carry first (F167 / CL-682, `fix_loop.carry_refusal`): a hand a
working session holds with no COMMITTED research note on record is refused,
unless `--no-note WHY` says why there is nothing to carry, and the WHY is
written into the board row's reason.

`pool` (CL-911) records that HUSSAIN took a cluster out of the hand: the
dispatcher never hands a pooled cluster and `hand` refuses it to everyone,
until `unpool` records his word that it may be handed again. A `release`
only ends a hand, and the cluster is offered again at the next close submit;
a pooling is the record that it must not be. Both verbs are the assistant's
(or his own terminal's), name where his word is on the record with
`--ruling` (`addendum N`, or the commit of the dated ledger note, which
must exist in this repository) and quote it. `pool` ends no hand: release
the open one after it.

The date is read once, here at the edge, unless `--on` gives it.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS        # noqa: E402


#: F91 / CL-908: the one statement of the report file's form, read by `--help` and by every refusal.
REPORT_FORM = ("a JSON object (not headed text) with the keys " + ", ".join(AS.SECTIONS)
               + ", each a string ('none' when empty), plus an optional 'tests' list of test files, e.g. "
               + json.dumps({**{s: "none" for s in AS.SECTIONS}, "tests": ["tests/test_x.py"]}))


def _report_body(path: Path) -> dict:
    """F91 / CL-908: the report file read as `REPORT_FORM`, or refused naming it.

    ~~`json.loads(...)` unguarded~~ (struck 2026-11-30, session A14): a file of the five sections written as
    headed text ended in a bare JSONDecodeError traceback, a JSON list in an AttributeError, and a key spelled
    otherwise was dropped in silence. Nothing is written on a refusal."""
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AS.AssignmentRefused(f"{path} could not be read as the report ({type(exc).__name__}: {exc}); "
                                   f"--file is {REPORT_FORM}")
    if not isinstance(body, dict):
        raise AS.AssignmentRefused(f"{path} holds a JSON {type(body).__name__}; --file is {REPORT_FORM}")
    unknown = sorted(k for k in body if k not in AS.SECTIONS and k != "tests")
    if unknown:
        raise AS.AssignmentRefused(f"{path} carries key(s) {unknown} outside the form, which would be dropped; "
                                   f"--file is {REPORT_FORM}")
    return body


def _open_rows(cluster: str):
    from adaptive_apex.governance.handoff_check import _tools_module, cluster_table
    c = cluster_table().get(cluster)
    if c is None:
        raise AS.AssignmentRefused(f"no cluster {cluster!r} on the board (tools/fold_clusters.py)")
    # F238 / CL-1683: the open rows AND the rows its committed fold note alone disposes, so the hand's own close
    # can pass R; ~~`live_open_rows()` alone~~ left them out and the note was refused whole (F22 hand #15)
    fc = _tools_module("fold_clusters")
    with fc.one_read():
        return [f"CL-{r}" for r in fc.hand_rows(c)]


def _park_rows(cluster: str, open_of=None):
    """F160 / CL-1439: the open rows a park records, read by the DISPATCHER'S reader, never the register's alone.

    A park stands while the dispatcher's reading of the cluster's open rows equals the rows recorded here
    (`assignments.parked_reading`). ~~`_open_rows(cluster)`~~ (struck 2026-12-11, session A5): that is the
    register's reading, and the dispatcher subtracts the rows a committed fold note disposes (CL-1019), so every
    park of a fold-noted cluster was born lapsed (F43 handed and re-parked five times on 2026-12-11). Read here by
    `dispatcher.live_open_of` with `handoff_check.noted_reader`: both register copies, less the fold-noted, the
    reader the hand route already uses (CL-1046). `open_of` is a seam for a test. A reading that cannot be made (an
    unread register copy or fold note answers None) refuses the park, named, rather than writing one born lapsed."""
    _open_rows(cluster)                                   # refuses a cluster not on the board, as before
    if open_of is None:
        from adaptive_apex.governance import dispatcher as _D
        from adaptive_apex.governance import handoff_check as _HC
        open_of = _D.live_open_of(noted=_HC.noted_reader())
    rows = open_of(cluster)
    if rows is None:
        raise AS.AssignmentRefused(
            f"park refused: {cluster}'s open rows could not be read as the dispatcher reads them (a register copy "
            "or its fold note is unreadable), and a park recorded on another reading lapses at once (CL-1439). "
            "Release without --waits-on, or retry once the register and the fold note read")
    return [f"CL-{r}" for r in rows]


def _refuse_shared_tree(tree: str, close_only: bool = False, role: str = "engineering") -> None:
    """CL-580 (F119; Hussain 2026-11-09, "do it"): a new engineering hand or
    rebind names the session's OWN worktree, never the shared tree. A close-only
    hand builds nothing and the assistant's governance role is R-F119-1's, so
    neither is refused. The commit route refuses the same binding afterwards
    (`session_binding.binds_the_shared_tree_late`); this stops it being written."""
    from adaptive_apex.governance import session_binding as SB
    if tree and not close_only and role == SB.ENGINEERING and SB.is_shared_tree(tree):
        raise AS.AssignmentRefused(
            f"{tree} is the shared tree: a new hand binds the session's own worktree "
            "(28.F(v), CL-580). Make one with `py -3.14 tools/worktree.py add`, then pass its path")


def _toplevel(path: str) -> str:
    """The git toplevel of `path`, as git reports it: a binding names a TREE,
    never a folder inside one. Refused when `path` is not in a git tree."""
    from adaptive_apex.governance import session_binding as SB
    top, _ = SB.where(path)
    if top is None:
        raise AS.AssignmentRefused(f"{path} is not inside a git working tree")
    return top


def _line() -> dict:
    """ARCH-06 §28.D: the line as read at this hand, recorded on it."""
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.governance import promotion as P
    live = LR.live_root(REPO)
    return P.read_line(live, live)


def _carry_reading(cluster: str):
    """(builder-log rows, board rows) as the live stores hold them now."""
    import os
    from adaptive_apex.governance import live_root as LR
    from adaptive_apex.health import fix_loop as fl
    health = os.path.join(str(LR.live_root(REPO)), "data", "health")
    return fl._rows(fl.loop_paths(health)[1]), AS._rows(AS.ledger_path())


def _carry_gate(cluster: str, no_note: str):
    """F167 / CL-682: None to proceed (with the reason suffix), or the refusal."""
    from adaptive_apex.health import fix_loop as fl
    if (no_note or "").strip():
        return None, f"; no research note (CL-682): {no_note.strip()}"
    agent, board = _carry_reading(cluster)
    return fl.carry_refusal(agent, board, cluster), ""


def _ask_readiness(body: dict) -> int:
    """F197 / CL-769: the four-step readiness of every research note the report's RULINGS or
    PROVISIONALS cite, read from this tree's history and printed beside the receipt. It refuses
    nothing (holding an unready ask is the assistant's act); it returns how many are NOT READY."""
    from adaptive_apex.governance import ask_readiness as AR
    notes = AR.cited_notes(str(body.get("rulings") or ""), str(body.get("provisionals") or ""))
    if not notes:
        return 0
    bad = 0
    print(f"ASK READINESS (F197 / CL-769) of the {len(notes)} note(s) the rulings and provisionals cite:")
    for n in notes:
        try:
            v = AR.check(REPO, n)
        except (RuntimeError, ValueError) as e:
            v = AR.Verdict(note=n, ready=False, findings=[f"UNREADABLE: {e}"])
        bad += not v.ready
        print("\n".join("  " + ln for ln in v.lines()))
    if bad:
        print(f"  {bad} NOT READY: an ask resting on these notes has not run the four steps in order "
              f"(read each finding before presenting it)")
    return bad


def _pool_actor():
    """(refusal words or None, the observed Claude Code session's name or None), as `tools/dispatch.py` reads it
    for a batch: a pooling is written by the assistant or from Hussain's own terminal (CL-911)."""
    from adaptive_apex.governance import session_identity as SI
    r = SI.live_reading(None)
    return r.refusal, (r.observed.name if r.observed is not None else None)


def _ruling_missing(ruling: str):
    """CL-911: None when `ruling` is on the record HERE, else the words. An addendum must be a heading of the
    ledger; a commit must exist and must touch the ledger (a dated note is a ledger commit). Read-only git,
    through the estate's scrubbed environment."""
    import re
    import subprocess
    ref = AS.ruling_ref(ruling)
    if ref is None:
        return None                      # the form is refused by `pool_refusal`, with its own words
    from adaptive_apex.governance.live_root import live_root
    live = Path(live_root(REPO))
    if ref.startswith("addendum "):
        n = ref.split()[1]
        text = (live / "MILESTONE_LEDGER.md").read_text(encoding="utf-8", errors="replace")
        if not re.search(rf"(?m)^## Addendum {n}\b", text):
            return f"--ruling {ref}: MILESTONE_LEDGER.md has no heading `## Addendum {n}`"
        return None
    from adaptive_apex.governance import git_env as GE
    out = subprocess.run(["git", "-C", str(live), "show", "--name-only", "--format=", ref + "^{commit}"],
                         capture_output=True, text=True, env=GE.scrubbed(), timeout=60)
    if out.returncode != 0:
        return f"--ruling {ref}: no such commit in {live}"
    if "MILESTONE_LEDGER.md" not in out.stdout.split():
        return f"--ruling {ref}: that commit does not touch MILESTONE_LEDGER.md, so it is not a ledger note"
    return None


def _standing_handoffs(cluster: str, session=None, rows=None) -> list:
    """F345 / CL-1609: one line per recorded hand-off report of `cluster` (of `session`, when named), in filing order,
    each by its name (`handoff_digest`): STANDING when the close reads it (`uncorrected_handoffs`), CORRECTED, with
    the record that took it back, when not. The names are what `report --corrects` takes."""
    rows = list(AS.handoffs() if rows is None else rows)
    standing = {id(r) for r in AS.uncorrected_handoffs(rows)}
    mine = [r for r in rows if r.get("cluster") == cluster and (session is None or r.get("session") == session)]
    by_name = {}
    for r in mine:
        if r.get("corrects"):
            by_name.setdefault(r["corrects"], []).append(AS.handoff_digest(r))
    out = []
    for r in mine:
        name = AS.handoff_digest(r)
        prov = " ".join(str((r.get("sections") or {}).get("provisionals") or "").split())
        state = ("STANDING" if id(r) in standing
                 else "CORRECTED by " + ", ".join(by_name.get(name) or ["?"]))
        out.append(f"{name}  {state:<24}  {r.get('on')}  {r.get('session')}  by {r.get('by')}"
                   + (f"  corrects {r['corrects']}" if r.get("corrects") else "")
                   + f"  provisionals: {prov[:100]}")
    return out or [f"no hand-off report of {cluster}" + (f" from {session}" if session else "") + " is recorded"]


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hand")
    h.add_argument("cluster"); h.add_argument("--session", required=True)
    h.add_argument("--by", required=True); h.add_argument("--on"); h.add_argument("--why", default="")
    h.add_argument("--tree", default="", help="ARCH-06 §28.F(i): the worktree the session works in "
                   "(its git toplevel); a hand from 2026-10-29 on without one leaves the session unbound")
    rb = sub.add_parser("rebind", help="ARCH-06 §28.F(i): the one way a session changes tree")
    rb.add_argument("--session", required=True); rb.add_argument("--tree", required=True)
    rb.add_argument("--by", required=True); rb.add_argument("--why", required=True); rb.add_argument("--on")
    bd = sub.add_parser("bind", help="bind a ROLE: the assistant to the integration checkout (R-F119-1)")
    bd.add_argument("--session", required=True); bd.add_argument("--role", required=True)
    bd.add_argument("--tree", required=True); bd.add_argument("--by", required=True)
    bd.add_argument("--why", required=True); bd.add_argument("--on")
    h.add_argument("--close-only", action="store_true",
                   help="the build is finished by the previous holder; this hand only closes it")
    r = sub.add_parser("report")
    r.add_argument("cluster"); r.add_argument("--session", required=True)
    r.add_argument("--by", required=True)
    # F91 / CL-908: the form is named where the verb is read, not only in the module docstring
    r.add_argument("--file", required=True, type=Path, help=REPORT_FORM)
    r.add_argument("--on")
    r.add_argument("--for-hand", dest="for_hand",
                   help="the hand date of the reporter's own ordinary hand this report covers "
                        "(F144 / CL-583); without it, addendum 8's on-or-after rule reads it")
    # F345 / CL-1609: the library's CL-1438 correction, reachable from the verb whose act it is
    r.add_argument("--corrects", default=None, metavar="DIGEST",
                   help="the name (handoff_digest, printed when it was recorded and by `handoffs`) of an earlier "
                        "record of this cluster and session that this report REPLACES; the close then reads this "
                        "one in its place (F272 / CL-1438). Without it the report adds to the earlier ones")
    hl = sub.add_parser("handoffs", help="a cluster's recorded hand-off reports by name: STANDING ones the close "
                                         "reads, CORRECTED ones and the record that took each back (CL-1609)")
    hl.add_argument("cluster"); hl.add_argument("--session", default=None)
    s = sub.add_parser("status"); s.add_argument("cluster", nargs="?")
    bi = sub.add_parser("binding", help="a session's binding as the routes read it NOW "
                        "(F27 / CL-642: the session-start line is a snapshot taken at startup)")
    bi.add_argument("--session", required=True)
    sub.add_parser("scoreboard")
    sub.add_parser("orphans", help="reports recorded under a key the close can never find (CL-452)")
    rl = sub.add_parser("release")
    rl.add_argument("cluster"); rl.add_argument("--by", required=True)
    rl.add_argument("--why", required=True); rl.add_argument("--on")
    rl.add_argument("--no-note", dest="no_note", default="",
                    help="F167 / CL-682: why the hand has no research note to carry")
    rl.add_argument("--waits-on", dest="waits_on", action="append", default=None,
                    help="F160 / CL-1035: PARK the release on what every open row waits for, once per wait: "
                         "R-CLn-k (a ruling), CL-n (a row), a cluster key, or 'act: TEXT' (his act). The "
                         "dispatcher then does not hand it again until the record moves")
    ru = sub.add_parser("ruled")
    ru.add_argument("cluster"); ru.add_argument("--row", required=True)
    ru.add_argument("--addendum", required=True); ru.add_argument("--by", required=True)
    ru.add_argument("--on")
    w = sub.add_parser("withdraw", help="retire a mis-issued KEY, moving its assignment (CL-343)")
    w.add_argument("cluster"); w.add_argument("--to", required=True)
    w.add_argument("--by", required=True); w.add_argument("--why", required=True)
    w.add_argument("--on")
    w.add_argument("--no-note", dest="no_note", default="",
                   help="F167 / CL-682: why the hand has no research note to carry")
    mv = sub.add_parser("move", help="move ONE row's accountability to another cluster (CL-388)")
    mv.add_argument("cluster"); mv.add_argument("--row", required=True)
    mv.add_argument("--to", required=True); mv.add_argument("--by", required=True)
    mv.add_argument("--why", required=True); mv.add_argument("--on")
    cm = sub.add_parser("correct-move", help="re-point a RECORDED row move whose target was wrong (CL-826)")
    cm.add_argument("cluster"); cm.add_argument("--row", required=True)
    cm.add_argument("--recorded-to", dest="recorded_to", required=True,
                    help="the target the board records now (refused if it is not)")
    cm.add_argument("--to", required=True); cm.add_argument("--by", required=True)
    cm.add_argument("--why", required=True); cm.add_argument("--on")
    for verb, text in (("pool", "record that Hussain took a cluster OUT of the hand (CL-911)"),
                       ("unpool", "record his word that a pooled cluster may be handed again (CL-911)")):
        pl = sub.add_parser(verb, help=text)
        pl.add_argument("cluster"); pl.add_argument("--by", required=True)
        pl.add_argument("--ruling", required=True,
                        help="where his word is on the record: `addendum N`, or the commit of the ledger note")
        pl.add_argument("--quote", required=True, help="his word, verbatim")
        pl.add_argument("--why", required=True); pl.add_argument("--on")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    on = getattr(a, "on", None) or _dt.date.today().isoformat()
    if a.cmd in ("hand", "rebind", "bind", "report"):
        # F119 / CL-643: the session RUNNING the act must have a declared name;
        # --session names the recipient, so only the actor is checked
        from adaptive_apex.governance import session_binding as _SB
        why_not = _SB.actor_refusal()
        if why_not:
            print(why_not)
            return 1
    try:
        if a.cmd == "hand":
            tree = _toplevel(a.tree) if a.tree else ""
            _refuse_shared_tree(tree, a.close_only)
            # F160 / CL-1046: one hand per session reads each held close's rows open NOW (both register copies,
            # less the fold-noted, check R's reading), not the runner's stale snapshot alone
            from adaptive_apex.governance import dispatcher as _D
            from adaptive_apex.governance import handoff_check as _HC
            row = AS.hand(a.cluster, a.session, by=a.by, on=on, rows=_open_rows(a.cluster), why=a.why,
                          close_only=a.close_only, tree=tree, line=_line(),
                          open_of=_D.live_open_of(noted=_HC.noted_reader()))
            ln = row.get("line") or {}
            print(f"  line (28.D): HEAD {str(ln.get('head'))[:12]}, live-ready "
                  f"{str(ln.get('live_ready') or 'ABSENT')[:12]}, newest attempt "
                  f"{(ln.get('newest_attempt') or {}).get('kind') or 'none'}, current release "
                  f"{ln.get('current_release')}; tree {tree or 'NOT RECORDED'}")
            print(f"HANDED {a.cluster} -> {a.session} ({on}, by {a.by}); rows {row['rows'] or 'none open'}"
                  + (f"; CLOSE-ONLY, built by {row['built_by']} (handed {row['built_on']})"
                     if row.get("close_only") else ""))
            from adaptive_apex.governance.close_queue import ROUTE_LINE
            print(ROUTE_LINE)
        elif a.cmd in ("rebind", "bind"):
            tree = _toplevel(a.tree)
            _refuse_shared_tree(tree, role=getattr(a, "role", None) or "engineering")
            AS.bind(a.session, tree, by=a.by, on=on, why=a.why,
                    role=getattr(a, "role", None) or "engineering")
            print(f"BOUND {a.session} -> {tree} ({on}, by {a.by}"
                  + (f", role {a.role}" if a.cmd == "bind" else "") + ")")
        elif a.cmd == "report":
            body = _report_body(a.file)
            row = AS.record_handoff(a.cluster, a.session, on=on, by=a.by,
                                    sections={k: body.get(k, "") for k in AS.SECTIONS},
                                    tests=body.get("tests") or [], for_hand=a.for_hand, corrects=a.corrects)
            print(f"REPORT RECORDED {a.cluster} from {a.session} ({on})"
                  + (f" for its hand of {a.for_hand}" if a.for_hand else "")
                  + f", named {AS.handoff_digest(row)}"
                  + (f"; it CORRECTS {a.corrects}, which the close no longer reads" if a.corrects else ""))
            _ask_readiness(body)
        elif a.cmd == "handoffs":
            for line in _standing_handoffs(a.cluster, a.session):
                print(line)
        elif a.cmd == "release":
            refused, suffix = _carry_gate(a.cluster, a.no_note)
            if refused:
                raise AS.AssignmentRefused(refused)
            # F140 / CL-756: a release is its own act, pooled and never reopened onto the releaser
            if a.waits_on:            # F160 / CL-1035: parked, with the open rows the wake is read against
                AS.release(a.cluster, by=a.by, on=on, why=a.why + suffix, waits_on=a.waits_on,
                           open_rows=_park_rows(a.cluster))   # CL-1439: the dispatcher's reading
                print(f"RELEASED {a.cluster} unverified ({a.why}), PARKED on {', '.join(a.waits_on)}: the "
                      "dispatcher hands it again only when the record moves (CL-1035)")
            else:
                AS.release(a.cluster, by=a.by, on=on, why=a.why + suffix)
                print(f"RELEASED {a.cluster} unverified ({a.why}); it is pooled and may now be handed again"
                      " (if every open row waits on Hussain or a peer, release with --waits-on: CL-1035)")
        elif a.cmd in ("pool", "unpool"):
            refusal, actor = _pool_actor()
            if refusal:
                raise AS.AssignmentRefused(refusal)
            missing = _ruling_missing(a.ruling)
            if missing:
                raise AS.AssignmentRefused(missing)
            row = (AS.pool if a.cmd == "pool" else AS.unpool)(
                a.cluster, ruling=a.ruling, quote=a.quote, by=a.by, on=on, why=a.why, actor=actor,
                known=AS._board_keys())
            owner = AS.open_owner(a.cluster)
            if a.cmd == "pool":
                print(f"POOLED {a.cluster} ({row['ruling']}, {on}: \"{row['quote']}\"): the dispatcher never "
                      "hands it and `hand` refuses it, until `unpool`"
                      + (f". Its hand is still OPEN to {owner}: release it now" if owner else ""))
            else:
                print(f"UNPOOLED {a.cluster} ({row['ruling']}, {on}: \"{row['quote']}\"): it may be handed "
                      "again; nothing was handed by this act")
        elif a.cmd == "withdraw":
            refused, suffix = _carry_gate(a.cluster, a.no_note)
            if refused:
                raise AS.AssignmentRefused(refused)
            row = AS.withdraw(a.cluster, moved_to=a.to, by=a.by, on=on, why=a.why + suffix)
            print(f"WITHDRAWN {a.cluster} -> {a.to} ({on}); rows {row['rows'] or 'none'}. "
                  f"Hand {a.to} now: the nightly names any open row of {a.cluster} that "
                  f"{a.to} does not hold (WITHDRAWN_UNHELD)")
        elif a.cmd == "move":
            from adaptive_apex.governance.handoff_check import cluster_table
            to = cluster_table().get(a.to)
            if to is None:
                raise AS.AssignmentRefused(f"no cluster {a.to!r} on the board (tools/fold_clusters.py)")
            AS.move_row(a.cluster, a.row, moved_to=a.to, by=a.by, on=on, why=a.why,
                        board_rows=[f"CL-{r}" for r in to.rows])
            owner = AS.open_owner(a.to)
            print(f"MOVED {a.row} {a.cluster} -> {a.to} ({on}); "
                  + (f"held by {owner}" if owner else
                     f"{a.to} HAS NO OPEN ASSIGNMENT - hand it now, or the nightly names the "
                     f"row MOVED_UNHELD"))
        elif a.cmd == "correct-move":
            from adaptive_apex.governance.handoff_check import cluster_table
            to = cluster_table().get(a.to)
            if to is None:
                raise AS.AssignmentRefused(f"no cluster {a.to!r} on the board (tools/fold_clusters.py)")
            AS.correct_move(a.cluster, a.row, recorded_to=a.recorded_to, moved_to=a.to, by=a.by, on=on,
                            why=a.why, board_rows=[f"CL-{r}" for r in to.rows])
            owner = AS.open_owner(a.to)
            print(f"CORRECTED {a.row}'s move out of {a.cluster}: {a.recorded_to} -> {a.to} ({on}); "
                  + (f"held by {owner}" if owner else
                     f"{a.to} HAS NO OPEN ASSIGNMENT - hand it now, or the nightly names the "
                     f"row MOVED_UNHELD"))
        elif a.cmd == "ruled":
            AS.record_ruled(a.cluster, a.row, addendum=a.addendum, by=a.by, on=on)
            owner = AS.open_owner(a.cluster)
            print(f"RULED {a.row} (addendum {a.addendum}, {on}) on {a.cluster}; "
                  + (f"held by {owner}" if owner else
                     "NO OPEN ASSIGNMENT HOLDS IT - hand it now, or the nightly names it "
                     "RULED_UNHELD after one run day"))
        elif a.cmd == "binding":
            # CL-642: A6 and A7 read "bound to no tree" from their session-start
            # snapshot, taken before their binding existed, and asked to be
            # rebound; the routes read the board live and had them bound.
            from adaptive_apex.governance import live_root as LR
            from adaptive_apex.governance import session_binding as SB
            b = SB.bindings(AS._rows(AS.ledger_path()), LR.live_root(REPO)).get(a.session)
            if b is None or not b.tree:
                print(f"{a.session}: bound to NO tree on the board now (ARCH-06 28.F(i)); "
                      "a commit or claim is refused until a hand with --tree or a rebind")
                return 1
            print(f"{a.session}: bound to {b.tree} ({b.source} {b.on}, role {b.role}) - "
                  "read from the board now, as safe_commit and fold_claim read it")
        elif a.cmd == "status":
            st = AS.load()
            _pooled = AS.load_pooled()          # CL-911
            for c in sorted(_pooled):
                if c not in st and (not a.cluster or c == a.cluster):
                    print(f"{c:40s} POOLED    never handed; {AS.pooled_words(c, _pooled[c])}")
            try:                # F140 / CL-572: a close on the queue; the record is a reading, never a stop
                from adaptive_apex.governance import close_queue as _CQ
                _jobs = _CQ.fold(_CQ.read(_CQ.record_path(REPO)))
            except Exception:   # noqa: BLE001
                _jobs = {}
            for c, hist in sorted(st.items()):
                if a.cluster and c != a.cluster:
                    continue
                x = hist[-1]
                _q = next((j for j in _jobs.values() if j.cluster == c and j.state in ("QUEUED", "RUNNING")), None)
                print(f"{x.key:40s} {x.state:9s} {x.session}  handed {x.handed_on} by "
                      f"{x.handed_by}; rows {x.rows}{'; added ' + str(x.added) if x.added else ''}"
                      f"{'; closed ' + x.closed_on if x.closed_on else ''}"
                      f"{'; CLOSE ' + _q.state if _q else ''}"
                      f"{'; reopened x' + str(x.reopened) if x.reopened else ''}"
                      f"{'; moved to ' + x.moved_to if x.moved_to else ''}"
                      f"{'; POOLED by ruling ' + str(_pooled[c].get('ruling')) + ' (' + str(_pooled[c].get('on')) + ')' if c in _pooled else ''}"
                      + "".join(f"; CL-{r} moved to {m.get('moved_to')}" for r, m in x.moved_out.items()))
        elif a.cmd == "orphans":
            rows = AS.orphan_handoffs()
            for o in rows:
                print(f"ORPHAN {o['cluster']!r} from {o['session']} ({o['on']}): the close matches "
                      f"keys exactly; re-record it under "
                      + (", ".join(o["nearest"]) if o["nearest"] else "the cluster's full key"))
            print(f"{len(rows)} orphan report(s)")
        elif a.cmd == "scoreboard":
            half = []
            try:
                rec = json.loads((REPO / "data" / "health" / "assignments_health.json")
                                 .read_text(encoding="utf-8"))
                half = rec.get("half_finished") or []
            except (OSError, ValueError):
                print("(no nightly reading yet: half-finished is read from data/health/assignments_health.json)")
            # R-LAW-4 (ledger addendum 943; F121 / CL-448): refusals and rung,
            # from the shell law's refusal record only
            from adaptive_apex.governance import sanction_ladder as LAD
            for line in AS.render_scoreboard(AS.scoreboard(AS.load(), half,
                                                           standings=LAD.live_standings(on=on))):
                print(line)
    except AS.AssignmentRefused as exc:
        print(f"REFUSED: {exc}")
        return 1
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
