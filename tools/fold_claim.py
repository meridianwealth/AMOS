r"""CLAIM what a build edits, at function level on the hub — and release it.

    py -3.14 tools/fold_claim.py claim   CLUSTER --session ID [--file PATH ...]
                                         [--fn PATH::NAME ...] [--from-forecast]
                                         [--researched-at SHA] [--no-ruling-check]
    py -3.14 tools/fold_claim.py release CLUSTER --session ID
    py -3.14 tools/fold_claim.py reverify CLUSTER --session ID
    py -3.14 tools/fold_claim.py status
    py -3.14 tools/fold_claim.py drop-gone --by ID      # F247 / CL-1603: drop stopped waiters

The sibling of `scripts/fix_loop.py take`: `take` records that a session took
a ROW and has no surface; this records which FILES — and which functions of
`scripts/loop_background.py`, and which module constants BY NAME — a BUILD
holds. The ledger, the fold, the deadlock rule and the commit-time check are
`adaptive_apex/governance/fold_claims.py`; read its docstring.

THE RULES, from the break test (`research/R-WAVE-CLAIMS.md`):
  * RESEARCH claims nothing. Take a claim at BUILD start, for a READY cluster
    only — a cluster with an open row in the rulings queue holds no claim
    (`--no-ruling-check` skips the queue read; say why in your addendum).
  * F247 (2026-11-20): a key the cluster table does not carry is REFUSED (CL-921): its rows cannot
    be read. `--no-ruling-check` is written on the claim or wait row, and a wait carries it to its
    re-claim (CL-930). `--provisional NOTE` builds a ruling-held cluster PROVISIONALLY (Hussain,
    ledger 0766b79b) when the note reads READY on `tools/ask_readiness.py` and cites each blocking
    row, never for Sharia, live-order-or-money or F203 rows
    (`adaptive_apex/governance/provisional_build.py`); the claim row records it.
  * F27 / CL-942 (2026-11-20): a claim naming ONLY the fault door's own lines (`benchmark.py` FAULT_CLASS,
    `fold_clusters.py` CLUSTERS; `DOOR_UNITS`) is a RECORD claim. A ruling-blocked or deferred cluster grants it,
    and the row records `ruling_check: record`; anything else in the claim makes it a build claim, read whole.
    CL-986: a record claim is never ALONE, even under an ALONE cluster.
  * `--researched-at` is the HEAD your research measured. On a granted claim
    every surface file is diffed WHOLE since then and printed: read it before
    you build.
  * The import block is a shared append region and is never claimed.
  * Extending a claim is another `claim` with the extra `--fn`. If a holder in
    the way is itself WAITING, you YIELD (your holdings are released): finish
    nothing, re-claim with the union once they release. Exit 2 = wait,
    3 = yield.
  * `--from-forecast` fills the units from `tools/fold_clusters.py`'s
    `claim_units` (the HUB_CLAIMS forecast), resolving basenames with
    `git ls-files`; anything it cannot resolve to exactly one file is printed
    and NOT claimed.
  * Commit through `tools/safe_commit.py --session ID`: it refuses an edit
    outside your claim. Release when the fold has landed.

`--session` defaults to the env var AMOS_SESSION. The date is read once,
here at the edge; nothing downstream reads a clock.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402


#: F27 / CL-942: the fault door's own two writes in this repository (`tools/log_fault.py` writes the vault row,
#: these, and commits none). A claim of ONLY these is a RECORD claim: the ruling and deferral checks do not hold it,
#: because a row logged needing a ruling makes its own cluster ruling-blocked and the lines could never land.
DOOR_UNITS = (("adaptive_apex/health/benchmark.py", "FAULT_CLASS"), ("tools/fold_clusters.py", "CLUSTERS"))


def door_record_claim(units) -> bool:
    """True when `units` is non-empty and every unit is one of the door's two constants, in either spelling
    (`path::NAME` or `path::module::NAME`, one binding by `fold_claims.name_key`). A whole file, a function or
    any other constant of the same files is a build unit, so a record claim edits only the door's lines."""
    units = list(units or ())
    if not units:
        return False
    for u in units:
        p, n = FCL.split_unit(str(u).replace("\\", "/"))
        if (p, FCL.name_key(n)) not in DOOR_UNITS:
            return False
    return True


def _record_grant(c, why: str) -> None:
    print(f"  RECORD CLAIM (CL-942): {c.key} is held by {why}, and this claim holds only the fault door's own "
          "lines (FAULT_CLASS, CLUSTERS): it records a fault and builds nothing, so the ruling check does not hold "
          "it. The claim row says so; any build unit is read again, whole")


def _cluster(key: str):
    from tools import fold_clusters as FC
    hits = [c for c in FC.CLUSTERS if c.key == key or c.key.startswith(key + "-")]
    return hits[0] if len(hits) == 1 else None


def _forecast_units(c, repo: str):
    from tools import fold_clusters as FC
    files = subprocess.run(["git", "ls-files"], cwd=repo, capture_output=True,
                           text=True, encoding="utf-8").stdout.splitlines()
    by_base = {}
    for f in files:
        by_base.setdefault(f.rsplit("/", 1)[-1], []).append(f)
    units, unresolved = [], []
    for u in sorted(FC.claim_units(c)):
        base, _, name = u.partition("::")
        hits = by_base.get(base.strip(), [])
        if len(hits) != 1:
            unresolved.append(f"{u} ({len(hits)} match{'' if len(hits) == 1 else 'es'})")
            continue
        units.append(FCL.unit(hits[0], name or None))
    return units, unresolved


def _block_cells(ids, repo: str):
    """({row id: its Needs-a-ruling cell}, the ledger's addendum numbers) for the
    rows blocking a claim, read by the sitting's own row split (CL-639)."""
    from adaptive_apex.alerts import rulings as RL
    from adaptive_apex.governance.vault_path import vault_root
    want = set(ids)
    cells = {}
    for c in RL._fault_rows(str(vault_root())):
        cid = c[0].strip("| *")
        if cid in want:
            cells[cid] = c[7]
    # F91 / CL-750: the addenda are the LIVE ledger's, the one the sitting reads, never the copy in
    # `repo` (a worktree's HEAD): a stale copy said "cites no addendum the ledger holds" of a ruling
    # the sitting read RULED
    from adaptive_apex.governance import live_root as _LR
    return cells, RL._ledger_addenda(str(_LR.live_root(repo)))


def _row_cells(ids):
    """F247 / CL-947: {row id: its whole register cells} for `ids` (absent rows map to None, which the
    kept-kind reading treats as keeping the cluster)."""
    from adaptive_apex.alerts import rulings as RL
    from adaptive_apex.governance.vault_path import vault_root
    want = set(ids)
    out = {i: None for i in want}
    for c in RL._fault_rows(str(vault_root())):
        cid = c[0].strip("| *")
        if cid in want:
            out[cid] = list(c)
    return out


def _open_of(c):
    """F247 / CL-947: the cluster's OPEN rows as CL ids (a seam the tests replace)."""
    from tools import fold_clusters as FC
    return [f"CL-{r}" for r in FC.open_in(c)]


def _reach(a, c):
    """F272 / CL-1550 (R-CL1550-1, PROVISIONAL): the build's declared reach for the kept-kind reading of a provisional
    admission: the files and `--fn` units this claim names, and the cluster's own `files` (what `--from-forecast`
    claims). `provisional_build.reach_keeps` keeps any on the kept paths."""
    return [*(a.file or ()), *(a.fn or ()), *(getattr(c, "files", ()) or ())]


def _behind_note(repo: str, live: str = None):
    """F91 / CL-750: one line telling a claim from a tree BEHIND the live head how far behind it is and
    how to sync; None for the live tree itself or a tree at (or ahead of) the live head. A position that
    cannot be read is SAID, never silent (R4(b)). The verdict no longer depends on it (the sitting is
    read live), but a behind tree still builds on old code."""
    from adaptive_apex.governance import live_root as _LR
    from adaptive_apex.governance import git_env as _GE
    try:
        live = str(live if live is not None else _LR.live_root(repo))
    except Exception as exc:                           # noqa: BLE001 - said, not swallowed
        return f"NOTE: the live root could not be read ({exc}); whether this tree is behind is unknown"
    if os.path.normcase(os.path.abspath(live)) == os.path.normcase(os.path.abspath(repo)):
        return None
    head = _LR._git_head(Path(live))
    try:
        if not head:
            raise RuntimeError(f"no HEAD at {live}")
        out = subprocess.run(["git", "-C", repo, "rev-list", "--count", f"HEAD..{head}"],
                             capture_output=True, text=True, timeout=20, env=_GE.scrubbed())
        if out.returncode != 0:
            raise RuntimeError((out.stderr or "").strip()[:160] or f"git exit {out.returncode}")
        n = int(out.stdout.strip())
    except Exception as exc:                           # noqa: BLE001 - said, not swallowed
        return (f"NOTE: could not tell whether this tree is behind the live head ({exc}); "
                "py -3.14 tools/worktree.py sync brings it level")
    if n <= 0:
        return None
    return (f"NOTE: this tree is {n} commit{'s' if n != 1 else ''} behind the live head {head[:8]}: "
            "run py -3.14 tools/worktree.py sync before you build (the rulings are read live, the code "
            "you build on is this tree's)")


def _reverify_end(repo: str):
    """CL-836: (the commit the re-verify reads committed changes up to, the
    words that say so). A tree BEHIND the live head reads up to the live head
    (a worktree shares the live object store), else its own HEAD. A live head
    that cannot be read is SAID, never silently replaced by this tree's."""
    from adaptive_apex.governance import live_root as _LR
    from adaptive_apex.governance import git_env as _GE

    def _ok(*args):
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                              timeout=20, env=_GE.scrubbed()).returncode == 0
    try:
        live = str(_LR.live_root(repo))
        if os.path.normcase(os.path.abspath(live)) == os.path.normcase(os.path.abspath(repo)):
            return None, ""
        head = _LR._git_head(Path(live))
        if not head:
            raise RuntimeError(f"no HEAD at {live}")
        if not _ok("cat-file", "-e", f"{head}^{{commit}}"):
            raise RuntimeError(f"the live head {head[:9]} is not in this tree's object store")
        if _ok("merge-base", "--is-ancestor", head, "HEAD"):
            return None, ""                            # at or ahead of the live head
        return head, f" (read at the live head {head[:9]}: this tree is behind it)"
    except Exception as exc:                           # noqa: BLE001 - said, not swallowed
        return None, (f" (this tree's HEAD only: the live head was not read, {exc}; a peer's "
                      f"landed change since research may be missing from the lines below)")


def _print_reverify(repo: str, units, since: str) -> None:
    paths = sorted({FCL.split_unit(u)[0] for u in units})
    mine = {FCL.split_unit(u) for u in units}
    upto, said = _reverify_end(repo) if since else (None, "")
    print(f"BUILD-START RE-VERIFY — every surface file WHOLE since "
          f"{since[:9] if since else '(no research commit recorded)'}{said}:")
    for p in paths:
        ch = SC.changes_since(repo, p, since, upto=upto)
        names = {n for (pp, n) in mine if pp == p}
        def mark(xs):
            return ", ".join(f"{x}{' <- YOURS' if x in names else ''}" for x in xs)
        if ch["commits"]:
            print(f"  {p}: {len(ch['commits'])} commit(s) since research")
            for c in ch["commits"][:8]:
                print(f"      {c[:96]}")
            print(f"      touched: {mark(ch['committed'] or [])}")
        elif since:
            print(f"  {p}: unchanged since research"
                  + (f", at the live head {upto[:9]}" if upto else ""))
        if ch["uncommitted"]:
            print(f"      UNCOMMITTED in the tree: {mark(ch['uncommitted'])}")


def registry_reading(sessions_dir: str = None) -> dict:
    """F247 / CL-1603: the session registry's word on which sessions RUN, read at this edge for
    `fold_claims.gone_waiters`: the names and the Claude Code session ids of every entry whose process is running
    and is the same process (`session_identity.is_alive`: its creation time equals the entry's `procStart`, so a
    reused pid is not the session). `complete` is False when any registry file could not be read (a file read for
    its first object counts as read): then nothing is read as stopped."""
    from adaptive_apex.governance import session_identity as SI
    entries, unread = SI.read_registry(sessions_dir or SI.SESSIONS_DIR)
    live = [e for e in entries if SI.is_alive(e)]
    hard = [u for u in unread if "the object read" not in u]
    return {"names": sorted({e.name for e in live if e.name}),
            "windows": sorted({e.session_id for e in live if e.session_id}),
            "complete": not hard and bool(entries),
            "source": f"session registry, {len(entries)} entries, {len(live)} running"
                      + (f", {len(hard)} unreadable" if hard else "")}


def main(argv=None, repo: str = None, ledger: str = None, queue_ids=None, deferred_ids=None, clear: dict = None,
         clears_path: str = None, now: str = None, gone_reading: dict = None) -> int:
    """`gone_reading` (F247 / CL-1603): the session registry's reading (`registry_reading`). Read live when the
    command goes to the live ledger; a caller passing its own ledger passes this too, or no waiter is dropped.
    `now` (F247 / CL-1521): the UTC time, ISO-8601, written as `at` on a claim or release row and read by
    `status` against each key's last act; read from the clock here, at the edge, when None.
    `clear` (F172 / CL-692): {context, role, red, ledger_text} for the one-build-per-context rule. Read live
    when the claim goes to the live ledger; a caller passing its own ledger passes this too, or the rule is off.
    `clears_path` (F272 / CL-1083): the kept-kind clears store; the LIVE root's when None."""
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for v in ("claim", "release", "reverify"):
        s = sub.add_parser(v)
        s.add_argument("cluster")
        s.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
        if v == "claim":
            s.add_argument("--file", action="append", default=[])
            s.add_argument("--fn", action="append", default=[])
            s.add_argument("--from-forecast", action="store_true")
            s.add_argument("--researched-at")
            s.add_argument("--no-ruling-check", action="store_true")
            s.add_argument("--provisional", action="append", default=[], metavar="NOTE",
                           help="F247 / CL-947: build a ruling-held cluster PROVISIONALLY on this four-step "
                                "note (READY on tools/ask_readiness.py, citing each blocking row)")
            s.add_argument("--alone", action="store_true",
                           help="(set automatically for a cluster marked alone)")
    sub.add_parser("status")
    # F247 / CL-1603: drop every pure waiter the registry shows stopped, for a caller that neither claims nor releases
    dg = sub.add_parser("drop-gone")
    dg.add_argument("--by", required=True, help="who drops (a session name); written on each drop row")
    # F272 / CL-1083 (R-CL1083-1, PROVISIONAL): another session's recorded reading that a row whose kept-kind
    # reading rests on WORDS ONLY is not a kept kind; bound to the row's cells as read now
    ck = sub.add_parser("clear-kind")
    ck.add_argument("row")
    ck.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    ck.add_argument("--why", required=True, help="why the row is not about Sharia screening or live orders or money")
    a = ap.parse_args(argv)
    repo = str(repo or REPO)
    # F119 / CL-428 (ARCH-06 §28.F): the claims ledger is the LIVE tree's —
    # from a linked worktree, the main tree's — so every agent claims in one
    # ledger; `repo` stays the tree the claim is made FROM
    from adaptive_apex.governance import live_root as _LR
    live_ledger = ledger is None
    ledger = ledger or os.path.join(str(_LR.live_root(repo)), FCL.LEDGER_REL)
    today = _dt.date.today().isoformat()          # THE ONE CLOCK READ
    # F247 / CL-1603: the registry's word on which sessions run, read at this edge (S8), for the live ledger only
    if gone_reading is None and live_ledger:
        try:
            gone_reading = registry_reading()
        except Exception:                          # noqa: BLE001 - an unread registry drops nothing
            gone_reading = None
    # F247 / CL-1521: the time of day, read at the same edge (S8), for the row's `at` and the status reading
    now = now or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    from adaptive_apex.governance import provisional_build as _PB
    clears_path = clears_path or os.path.join(str(_LR.live_root(repo)), _PB.CLEARS_REL)

    if a.cmd == "status":
        st = FCL.fold(FCL.load(ledger))
        gone = FCL.gone_waiters(st, gone_reading)
        print(f"CLAIMS — {len(st.active)} held, {len(st.waiting)} waiting "
              f"({ledger})")
        for (s, c), h in sorted(st.active.items(), key=lambda kv: kv[1].seq):
            print(f"  HELD     {s:16s} {c:32s}{' [ALONE]' if h.alone else ''}")
            for u in sorted(h.units):
                print(f"      {u}")
        for (s, c), w in st.waiting.items():
            # F247 / CL-930: the holders are re-read at every release, so none named here holds nothing
            print(f"  WAITING  {s:16s} {c:32s}"
                  + (" [ALONE: reserves against every new claim, CL-701]"
                     if w.get("alone") else " [reserves the units it wants, CL-930]")
                  + (" on " + ", ".join("/".join(x) for x in w["holders"]) if w["holders"] else
                     " on nobody now: every holder it waited on has released - it keeps its place; "
                     "re-run its claim")
                  + (f" [ruling check {w['ruling_check']}]" if w.get("ruling_check") else "")
                  + (" [PROVISIONAL]" if w.get("provisional") else ""))
            ev = gone.get((s, c))
            if ev:
                print(f"      GONE: the session registry shows no running process for {s} or its window "
                      f"{ev['window']} ({ev['source']}); the next claim or release drops this wait and tells "
                      "the claims behind it (CL-1603)")
        # F247 / CL-1521: when each holder and waiter last ACTED, read from the heartbeat, the turn ends and the
        # timed claims rows of the live root the ledger sits in; it decides nothing (claim_liveness docstring)
        live = FCL.live_of_ledger(ledger)
        if live and (st.active or st.waiting):
            from adaptive_apex.governance import claim_liveness as CLV
            print(f"LAST ACTED, read at {now} (ACTING = this UTC hour or the one before; the heartbeat's own "
                  "resolution):")
            for r in CLV.read_live(live, st, now=now):
                print(f"  {r.role:8s} {r.session:16s} {r.cluster:32s} {CLV.words(r)}")
            print("  (whether a holder's PROCESS still runs: py -3.14 scripts/fix_loop.py dead-holders, F148 / "
                  "CL-615; nothing here releases a claim)")
        return 0

    if a.cmd == "drop-gone":
        dropped = FCL.drop_gone(ledger, gone_reading, by=a.by, on=today, at=now)
        for s, c in dropped:
            print(f"DROPPED the wait of {s}/{c}: the session registry shows it not running (CL-1603)")
        print(f"{len(dropped)} stopped waiter(s) dropped"
              + ("" if (gone_reading or {}).get("complete") else
                 "; the registry was not read whole, so none was read as stopped"))
        return 0

    if not a.session:
        print("REFUSED: --session (or AMOS_SESSION) is required")
        return 1

    if a.cmd == "clear-kind":
        rid = a.row if a.row.upper().startswith("CL-") else f"CL-{a.row}"
        cells = _row_cells([rid]).get(rid)
        if cells is None:
            print(f"REFUSED: {rid} is not a register row that can be read; nothing is cleared")
            return 1
        held = [k for (s, k) in FCL.fold(FCL.load(ledger)).active if s == a.session]
        mine = [k for k in held if _cluster(k) is not None and rid.replace("CL-", "") in _cluster(k).rows]
        if mine:
            print(f"REFUSED: {a.session} holds {', '.join(mine)}, whose row {rid} this is: a session never clears "
                  "its own cluster's keep (R-CL1083-1)")
            return 1
        try:
            rec = _PB.record_clear(clears_path, rid, cells, by=a.session, on=today, why=a.why)
        except ValueError as exc:
            print(f"REFUSED: {exc}")
            return 1
        print(f"CLEARED {rid} by {a.session} on {today} (cells {rec['sha'][:12]}): its words "
              f"({'; '.join(rec['words'])}) no longer keep its cluster for a claim by ANOTHER session, until the "
              "row is edited. Listed on every admission that stands on it, for Hussain's review (R-CL1083-1, "
              "PROVISIONAL)")
        return 0

    if a.cmd == "claim":
        # ARCH-06 §28.F(ii) (F119 / CL-428): a claim is made from the declared
        # session's own tree; release and reverify stay open from anywhere, so
        # a refused session can always give back what it holds
        from adaptive_apex.governance import session_binding as SB
        why_not = SB.route_refusal(a.session, repo)
        if why_not:
            print(why_not)
            return 1
        # R-LAW-4 (ledger addendum 943; F121 / CL-448): a session on rung 1 or
        # above takes no new claim until its addendum explains each refused act
        from adaptive_apex.governance import sanction_ladder as LAD
        st = LAD.live_standing(a.session, on=today, live=repo)
        if st is not None and st.claims_refused:
            print(LAD.refusal_words(st, "claim"))
            return 1

    if a.cmd == "release":
        ok = FCL.release(ledger, a.session, a.cluster, on=today, at=now, gone=gone_reading)
        print("RELEASED" if ok else f"nothing held or waiting for "
              f"{a.session}/{a.cluster}")
        return 0 if ok else 1

    if a.cmd == "reverify":
        st = FCL.fold(FCL.load(ledger))
        h = st.active.get((a.session, a.cluster))
        if h is None:
            print(f"no claim held by {a.session}/{a.cluster}")
            return 1
        _print_reverify(repo, h.units, h.researched_at)
        return 0

    # claim
    c = _cluster(a.cluster)
    # F27 / CL-942: the door's own lines, named alone (never --from-forecast, which fills build units)
    record = door_record_claim(a.file + a.fn) and not a.from_forecast
    # CL-986: ALONE keeps a cluster's BUILD alone on the board; a record claim builds nothing, so it is never
    # ALONE - it waits only on holders of its own two constants and reserves nothing else (CL-701)
    alone = (a.alone or bool(c and c.alone)) and not record
    deferred = {}                     # CL-639: rows whose open part waits on this build
    provisional = None                 # F247 / CL-947: the provisional-build admission, when one is made
    behind = _behind_note(repo)        # CL-750: said before any verdict, granted or refused
    if behind:
        print(behind)
    # F247 / CL-930: an override typed on a WAIT is kept on the wait row and carried to its re-claim, by the
    # same session for the same cluster only; the claim row then says so
    my_wait = FCL.fold(FCL.load(ledger)).waiting.get((a.session, c.key if c else a.cluster)) or {}
    ruling_check = None
    if a.no_ruling_check:
        ruling_check = "overridden"
    elif my_wait.get("ruling_check") == "overridden":
        ruling_check = "overridden"
        print("  NOTE the --no-ruling-check typed on this claim's wait is carried to it (CL-930)")
    if ruling_check is None and c is None:
        # F247 / CL-921: a key the cluster table does not carry has no rows the check can read, and a guard
        # that cannot read what it guards refuses (fail-safe defaults, Saltzer & Schroeder 1975)
        from tools import fold_clusters as FC
        n = len([x for x in FC.CLUSTERS if x.key == a.cluster or x.key.startswith(a.cluster + "-")])
        print(f"REFUSED: {a.cluster!r} " + (f"matches {n} clusters; name one whole" if n else
              "is not in the cluster table of this tree (tools/fold_clusters.py), so its rows cannot be "
              "read for an open ruling. The door writes a new cluster into this tree's copy: claim from the "
              "tree that holds it, or sync") + " (CL-921)")
        return 1
    if ruling_check is None and c is not None:
        from tools import fold_clusters as FC
        try:
            qids = FC.ruling_queue_ids() if queue_ids is None else set(queue_ids)
        except Exception as exc:                       # pragma: no cover
            print(f"REFUSED: the rulings sitting is unreadable ({exc}); "
                  "readiness cannot be shown")
            return 1
        # CL-703: a cluster whose every open row he ruled while holding its question to a named later
        # occasion holds no claim at all (his hand was stood down). The `queue_ids` seam is hermetic, so a
        # caller that injects the queue and not `deferred_ids` reads no deferral.
        try:
            from adaptive_apex.alerts import rulings as RL
            from adaptive_apex.governance.dispatcher import deferred_clusters
            dids = (set(deferred_ids) if deferred_ids is not None
                    else set() if queue_ids is not None else RL.deferred_ids())
            occ = deferred_clusters([c], FC.open_rows(), dids, FC.open_in).get(c.key) if dids else None
        except Exception as exc:                       # pragma: no cover
            print(f"REFUSED: the deferred rulings are unreadable ({exc}); readiness cannot be shown")
            return 1
        if occ and record:
            _record_grant(c, f"a ruling DEFERRED to an occasion ({', '.join(occ)})")
            ruling_check = "record"
        elif occ:
            print(f"REFUSED: {c.key} is DEFERRED to an occasion by his ruling ({', '.join(occ)}): it holds no "
                  "claim and is not researched until he takes it up again (tools/rulings_tickets.py lists "
                  "the occasion)")
            return 1
        hits = None if ruling_check == "record" else FC.ruling_blocked(qids).get(c.key)
        if hits and record:
            _record_grant(c, f"an open ruling ({', '.join(hits)})")
            ruling_check = "record"
        elif hits:
            # CL-639 (F91): a row ruled in part, whose open part waits on a
            # measurement THIS build makes, does not block it (claim_readiness)
            from adaptive_apex.governance import claim_readiness as CR
            try:
                cells, held = _block_cells(hits, repo)
            except Exception as exc:                   # pragma: no cover
                cells, held = {}, None
                print(f"  (the blocking rows' cells are unreadable: {exc}; every one blocks)")
            reads = [CR.read_block(h, cells.get(h), held) for h in hits]
            blocking = [r.row for r in reads if r.verdict == CR.BLOCKS]
            deferred = {r.row: r.clause for r in reads if r.verdict == CR.DEFERRED_TO_BUILD}
            if blocking and a.provisional:
                # F247 / CL-947 (Hussain's direction, ledger 0766b79b): a PROVISIONAL build past an open
                # ruling, only on a READY four-step note citing each blocking row, never for the kinds he kept
                from adaptive_apex.governance import provisional_build as PB
                try:
                    rows = _row_cells(sorted(set(_open_of(c)) | set(blocking)))
                except Exception as exc:               # noqa: BLE001 - said; the cluster is then kept
                    print(f"  (the cluster's register rows are unreadable: {exc})")
                    rows = {r: None for r in blocking}

                def _text(p):
                    try:
                        with open(os.path.join(repo, p), encoding="utf-8", errors="replace") as fh:
                            return fh.read()
                    except OSError:
                        return None
                adm = PB.admit(c.key, blocking, rows, a.provisional, text_of=_text,
                               ready=PB.readiness_of(repo), clears=PB.load_clears(clears_path),
                               claimant=a.session, touched=_reach(a, c))
                if not adm.admitted:
                    print(f"REFUSED: {c.key} is ruling-blocked by {', '.join(blocking)} and its PROVISIONAL "
                          "build is not admitted (ledger 0766b79b):")
                    for why in adm.refusals:
                        print(f"  {why}")
                    return 1
                provisional = adm.record()
                print(f"  PROVISIONAL BUILD past {', '.join(blocking)} on {', '.join(adm.notes)} (READY; "
                      "ledger 0766b79b): it lands on the working line only, Hussain reviews it after, and the "
                      "addendum records each ruling as PROVISIONAL")
                blocking = []
            if blocking:
                print(f"REFUSED: {c.key} is ruling-blocked by {', '.join(blocking)} — "
                      "a blocked cluster holds no claim; research it to station 3")
                for r in reads:
                    if r.verdict == CR.BLOCKS:
                        print(f"  {r.row}: {r.clause}")
                print("  (a PROVISIONAL build, Hussain's direction of 2026-11-20, ledger 0766b79b: pass "
                      "--provisional <its four-step note>, READY on tools/ask_readiness.py and citing each "
                      "blocking row; Sharia, live-order-or-money and F203 rows still wait for him)")
                print("  (if a row's open part waits on a measurement this build makes, "
                      "the record must say so: \"<the part> still open, set by him after "
                      "<the measurement>\" — tools/record_ruling.py --still-open)")
                return 1
    if a.provisional and provisional is None and c is not None and ruling_check != "record":
        # F272 / CL-1043: --provisional on a cluster NO ruling holds was ignored without a word, so a build resting
        # on a SELF-RESOLVED reading (R-CLn-k on a row whose cell reads 'no') took an ordinary claim with no
        # readiness check. It is now admitted on the same terms, and the close reads the note again
        from adaptive_apex.governance import provisional_build as PB

        def _ntext(p):
            try:
                with open(os.path.join(repo, p), encoding="utf-8", errors="replace") as fh:
                    return fh.read()
            except OSError:
                return None
        try:
            srows = _row_cells(_open_of(c))
        except Exception as exc:                       # noqa: BLE001 - said; an unread row keeps the cluster
            print(f"  (the cluster's register rows are unreadable: {exc})")
            srows = {"(unread)": None}
        adm = PB.admit_self_resolved(c.key, srows, a.provisional, text_of=_ntext, ready=PB.readiness_of(repo),
                                     clears=PB.load_clears(clears_path), claimant=a.session,
                                     touched=_reach(a, c))
        if not adm.admitted:
            print(f"REFUSED: {c.key} is claimed PROVISIONAL on a self-resolved reading and is not admitted "
                  "(F272 / CL-1043; Hussain: no ruling-based build without the four steps):")
            for why in adm.refusals:
                print(f"  {why}")
            return 1
        provisional = adm.record()
        print(f"  PROVISIONAL BUILD on a self-resolved reading, {', '.join(adm.notes)} READY (F272 / CL-1043): "
              "the close reads each note again, and the addendum records the reading as PROVISIONAL")
    elif c is not None and not a.provisional and ruling_check != "record":
        print("  NOTE if this build rests on a reading you self-resolve (R-CLn-k), claim it with --provisional "
              "<its four-step note>: the close refuses a declared self-resolved reading whose note is not "
              "READY (F272 / CL-1043)")
    want = [FCL.norm_unit(u) for u in a.file + a.fn]
    if a.from_forecast:
        if c is None:
            print(f"REFUSED: no single cluster matches {a.cluster!r}")
            return 1
        fu, unresolved = _forecast_units(c, repo)
        want += fu
        for u in unresolved:
            print(f"  not claimed (resolve it with --file/--fn): {u}")
    if not want:
        print("REFUSED: nothing to claim — pass --file / --fn or --from-forecast")
        return 1
    # CL-640 (F91): spell every named unit the way the commit route names
    # what a commit edits, so a claim on a constant guards it
    def _src(p):
        f = os.path.join(repo, p)
        try:
            with open(f, encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            return None
    want, notes = FCL.canonical_units(want, _src)
    for n in notes:
        print(f"  NOTE {n}")
    key = c.key if c else a.cluster
    # F172 / CL-692 (RULED 2026-11-13, research/R-CLEAR-PER-CLUSTER.md): one BUILD per context window. The
    # live context is read only for the live ledger; a caller passing its own ledger (a test) injects it
    from adaptive_apex.governance import clear_rule as CR
    clear_home = os.path.join(os.path.dirname(os.path.dirname(ledger)), "clear_rule")
    if clear is None and live_ledger:
        clear = {"context": CR.observed_context(a.session),
                 "role": CR.role_of(a.session, _LR.live_root(repo)),
                 "red": CR.red_returned(key, _LR.live_root(repo)),
                 "ledger_text": None}
        try:
            from adaptive_apex.governance import adopt_authority as _AA
            clear["ledger_text"] = _AA.committed_ledger(repo)
        except Exception:                                  # noqa: BLE001 - no valid flip reads ON
            pass
    context = (clear or {}).get("context")
    if clear is not None:
        sw = CR.switch_state(os.path.join(clear_home, "switch.jsonl"), clear.get("ledger_text"))
        v = CR.decide(session=a.session, context=context, cluster=key, units=want,
                      claim_rows=FCL.load(ledger), role=clear.get("role"),
                      red_returned=bool(clear.get("red")), state=sw.state)
        if v.kind in (CR.REFUSE, CR.RECORD):
            row = CR.write_refusal(os.path.join(clear_home, "refusals.jsonl"), kind=v.kind, session=a.session,
                                   context=context, cluster=key, built=v.built,
                                   t=_dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
            if v.kind == CR.REFUSE:
                print(v.why)
                print(f"  recorded as {row['id']}; nothing was claimed")
                return 4
            print(f"  NOTE {v.why} ({row['id']})")
    head = SC.rev(repo, "HEAD")
    try:
        d = FCL.claim(ledger, a.session, key, want, on=today, at=now, head=head,
                      researched_at=a.researched_at or "", alone=alone,
                      deferred=deferred, context=context, ruling_check=ruling_check,
                      provisional=provisional, gone=gone_reading)
    except ValueError as exc:
        print(f"REFUSED: {exc}")
        return 1
    if d.verb == "claim":
        print(f"CLAIMED {a.session}/{key} at {head[:9]}"
              + (" (PROVISIONAL BUILD, recorded on the claim row)" if provisional else "")
              + (" (RECORD CLAIM: the door's own lines past an open ruling, recorded on the claim row, CL-942)"
                 if ruling_check == "record" else
                 " (ruling check OVERRIDDEN, recorded on the claim row: say why in your addendum)"
                 if ruling_check else "") + ":")
        for u in d.units:
            print(f"    {u}")
        for row, why in sorted(deferred.items()):
            print(f"  DEFERRED TO THIS BUILD {row} (ruled in part; still owed to Hussain "
                  f"after the measurement): {why}")
            print("    build and measure; set nothing it leaves open — the open part "
                  "goes to amos-assistant with the measurement")
        _print_reverify(repo, d.units, a.researched_at or "")
        return 0
    print(f"{d.verb.upper()}: {d.reason}")
    return 2 if d.verb == "wait" else 3


if __name__ == "__main__":
    sys.exit(main())
