r"""Commit explicit paths as HEAD-plus-mine; a moved HEAD REFUSES, never reverts.

    py -3.14 tools/safe_commit.py -m "message" [--session ID] [--base SHA]
        [--blob PATH=HEAD_PLUS_MINE_FILE ...] [--dry-run] PATH [PATH ...]

The proof and the landing are `adaptive_apex/governance/safe_commit.py`; read
its docstring. In short: content comes from the working tree, or — for a file
another session also has uncommitted lines in — from an explicit
HEAD-plus-mine blob you built (`--blob`, which REQUIRES `--base`, the commit
you built it on). Each `.py` change is mapped to top-level functions and
checked against the claims ledger (`tools/fold_claim.py`): an edit outside
your claim, or inside another session's, is refused. The commit lands through
a private index and `git update-ref <new> <old>`, so a HEAD that moved since
the plan refuses. Only the committed paths are re-synced in the shared index.

`--session` defaults to the env var AMOS_SESSION. `--base` defaults to the
HEAD your active claim recorded, when you hold one — so a commit made since
you claimed cannot be reverted by your working-tree copy.

Exit 0 committed (or --dry-run clean), 1 refused, nothing written.

F21 (2026-10-17; `adaptive_apex/governance/commit_guard.py`, research note
`research/R-F21-commit-route.md`):
  * `--dry-run` PINS the bytes of every path and prints the lines each
    shared-write-set file adds; the real run refuses any path whose bytes
    moved since, and a shared-write-set file committed from the working tree
    with no pin (CL-302). A HEAD-plus-mine `--blob` needs no pin.
  * a dropped HEAD line that git's record shows is a REVERT is refused;
    `--allow-revert SHA` names a deliberate one, and the message records it
    (CL-238).
  * after a `--blob` commit the working-tree file is merged forward when the
    three-way merge is clean and verified; otherwise it is left and said so
    (CL-238).
  * a commit touching code is refused when it adds a census finding HEAD did
    not have — the in-place and record-writer censuses, read with the
    commit's own `gate_report` (CL-275).
  * a raw control byte (C0 other than TAB, LF and CR, or DEL) that the commit
    ADDS to a text path is refused; `--allow-control-byte PATH` names a
    deliberate one, and the message records it (F192 / CL-736).
  * a vault commit of the register (`05-build/open-items.md`) that adds a
    breach of the register's declared schema (a Status word outside the
    vocabulary, a BUILT row with a long Item or no verifier, a copied
    verdict, a mis-shaped row) is refused; `--allow-register-schema ROW-ID`
    names a deliberate one, and the message records it (F46 / CL-1009).
  * `--repo PATH` commits another repository through the same route — the
    vault (CL-241). Claims still come from this estate's claims ledger; the
    live-store classes (this tree's `data/`) do not apply there.
  * which guards run is decided by the TARGET, not by `--repo` being typed:
    `--repo` naming this estate or a worktree of it runs the estate's guards;
    an empty or blank `--repo`, or one that is not a git repository, is
    refused (F21 / CL-865).
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402
from adaptive_apex.governance import commit_guard as CG  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402


LEDGER = "MILESTONE_LEDGER.md"


class LedgerRebase:
    """F192 / CL-1069: what `ledger_rebase` did to this landing's ledger."""

    def __init__(self, kind: str, built_on: str = "", head: str = "", why: str = "",
                 mine_sha: str = "", source: str = "", mine: bytes = b"", wc: str = ""):
        self.kind, self.built_on, self.head, self.why = kind, built_on, head, why
        self.mine_sha, self.source, self.mine, self.wc = mine_sha, source, mine, wc

    def describe(self) -> str:
        if self.kind == "REFUSED":
            return (f"{LEDGER}: your ledger change (built on {self.built_on[:9]}) could not be "
                    f"re-applied onto the line's {self.head[:9]}: {self.why} (CL-1069)")
        return (f"  {LEDGER}: REBASED ({self.kind}) — your change, built on {self.built_on[:9]}, "
                f"re-applied onto the line's {self.head[:9]} on bytes, inside this landing; "
                "proved to be the line's ledger plus exactly your lines (CL-1069)")


def ledger_rebase(repo: str, paths, blobs: dict, base, tmpdir: str):
    """F192 / CL-1069: re-apply the caller's OWN ledger change onto the ledger as the
    working line carries it NOW, instead of refusing because peers landed meanwhile.

    The caller's change is base -> mine: for a `--blob`, `--base` (or the claim's
    head) -> the blob; from a LINKED worktree's own file, the tree's HEAD -> the
    file. The main tree's own file is the shared copy, built on the line already,
    and is left as it is. `addendum_number.rebase` does the work and PROVES the
    result is the line's bytes plus exactly the caller's delta; a refusal there is
    this landing's refusal. Run inside the landing turn for a real run, so the
    head it rebases onto is the head the CAS expects.

    Returns (blobs, bases, LedgerRebase or None): the ledger's blob replaced by
    the rebased bytes and its per-path base set to the line's head
    (`safe_commit.plan`'s `bases`)."""
    from adaptive_apex.governance import addendum_number as AN
    key = next((k for k in blobs if FCL.norm_path(k) == LEDGER), None)
    if key is None and LEDGER not in {FCL.norm_path(x) for x in paths}:
        return blobs, {}, None
    main = SC.working_tree_main(repo)
    head = SC.rev(repo, SC.branch_ref(str(main)) if main is not None else SC.branch_ref(repo))
    if key is not None:
        if not base:
            return blobs, {}, None                       # plan refuses a blob without --base
        src, built_on, source = blobs[key], SC.rev(repo, base), f"blob:{blobs[key]}"
    elif main is not None:
        src, built_on, source = os.path.join(repo, LEDGER), SC.rev(repo, "HEAD"), "worktree"
    else:
        return blobs, {}, None
    if built_on == head or not os.path.isfile(src):
        return blobs, {}, None
    base_b = SC.raw_blob(repo, f"{built_on}:{LEDGER}") or b""
    head_b = SC.raw_blob(repo, f"{head}:{LEDGER}") or b""
    if base_b == head_b:
        return blobs, {}, None                           # the line moved, the ledger did not
    with open(src, "rb") as fh:
        mine = fh.read()
    r = AN.rebase(base_b, mine, head_b)
    if r.data is None:
        return blobs, {}, LedgerRebase("REFUSED", built_on, head, r.why)
    out = os.path.join(tmpdir, "ledger-rebased")         # a private temp file, never a shared one
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(out, r.data)
    mine_sha = SC.git(repo, "hash-object", "-w", f"--path={LEDGER}", src).stdout.strip()
    new_blobs = {k: v for k, v in blobs.items() if k != key}
    new_blobs[LEDGER] = out
    return new_blobs, {LEDGER: head}, LedgerRebase(r.kind, built_on, head, mine_sha=mine_sha,
                                                   source=source, mine=mine,
                                                   wc=os.path.join(repo, LEDGER))


def _ledger_forward(repo: str, rb: "LedgerRebase", new: str) -> str:
    """CL-1069, after a rebased ledger landed FROM a linked worktree: the tree's
    own ledger still holds its OLD base plus the caller's lines, and git refuses
    to fast-forward the tree over a staged copy that differs from the commit. When
    that copy is byte for byte the caller's own change, it is replaced by the
    landed bytes (the line's ledger plus exactly those lines, so nothing of it is
    lost). Any other copy holds edits this landing did not carry: left as it is."""
    if not rb.wc or not os.path.isfile(rb.wc):
        return f"  {LEDGER} in this tree: absent, nothing brought forward"
    with open(rb.wc, "rb") as fh:
        have = fh.read()
    if have != rb.mine:
        return (f"  {LEDGER} in this tree: holds edits beyond the landed change; left as it is "
                "(the fast-forward may refuse: `tools/worktree.py sync`)")
    landed = SC._checkout_bytes(repo, f"{new}:{LEDGER}")
    if landed is None:
        return f"  {LEDGER} in this tree: the landed bytes could not be read; left as it is"
    from adaptive_apex.runtime import durable_replace as DR
    DR.write_bytes(rb.wc, landed)
    return f"  {LEDGER} in this tree: replaced by the landed bytes (it held exactly your change)"


def ledger_reasons(repo: str, p, a) -> list:
    """The ledger stager's proof, on the blob this plan would commit.

    `prove_stageable` (no HEAD line lost, no new duplicate heading, every
    travelling addendum has its seams) and `evidence_not_in_commit` (every
    file a carried addendum cites is in HEAD or in this commit). The commit's
    file set is HEAD's tree plus these paths — never the shared index, which
    is CL-173's defect in the stager and does not arise here.
    """
    pp = next((x for x in p.paths if x.path == LEDGER and x.blob), None)
    if pp is None:
        return []
    from adaptive_apex.governance.ledger_stage import (
        evidence_not_in_commit, prove_stageable)
    head = SC.show(repo, p.expected, LEDGER) or ""
    new = SC.blob_text(repo, pp.blob)
    v = prove_stageable(head, new, a.mine, a.allow_incomplete, a.note_under)
    in_head = SC.git(repo, "ls-tree", "-r", "--name-only",
                     p.expected).stdout.splitlines()
    e = evidence_not_in_commit(head, new, repo, a.mine, a.note_under,
                               a.allow_unstaged_evidence,
                               also_staged=[x.path for x in p.paths],
                               index=in_head)
    # F58 / CL-167: a carried citation of a live store must name an evidence
    # snapshot holding it (`ledger_stage.snapshot_citations`).
    from adaptive_apex.governance.ledger_stage import snapshot_citations
    snap_reasons, cites = snapshot_citations(head, new, repo, a.mine, a.note_under)
    for c in cites:
        if not c.mine and c.state in ("NO_TOKEN", "UNHELD"):
            print(f"  travelling addendum {c.number} cites live store {c.rel} "
                  f"with no evidence snapshot (named, not refused): {c.detail}")
    # F192 / CL-1069: a NEW addendum whose number ANOTHER session was issued is
    # refused; one nobody was issued lands, with a hint (`addendum_number`)
    from adaptive_apex.governance import addendum_number as AN
    try:
        rows = AN.read_rows(AN.store_path(repo))
    except (AN.Refused, OSError) as exc:
        rows = []
        print(f"  the addendum number store could not be read ({exc}); no number is refused")
    held = AN.landing_reasons(head, new, a.session, rows)
    for note in AN.landing_notes(head, new, a.session, rows):
        print(f"  {note}")
    out = [f"{LEDGER}: {r}" for r in (*v.reasons, *e.reasons, *snap_reasons, *held)]
    if not v.ok and not v.reasons:
        out.append(f"{LEDGER}: the ledger proof refused it")
    if not e.ok and not e.reasons:
        out.append(f"{LEDGER}: a carried addendum cites files neither HEAD nor "
                   "this commit holds")
    for n, title in v.travelling:
        print(f"  travelling (name it in the message): addendum {n} {title[:60]}")
    return out


def main(argv=None, repo: str = None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):                       # pragma: no cover
        pass
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-m", "--message")
    ap.add_argument("-F", "--message-file")
    ap.add_argument("--session", default=os.environ.get("AMOS_SESSION"))
    ap.add_argument("--base")
    ap.add_argument("--blob", action="append", default=[],
                    help="PATH=FILE: commit FILE's content as PATH")
    ap.add_argument("--claims", help="claims ledger (default: the estate's)")
    ap.add_argument("--dry-run", action="store_true")
    # 2026-10-09: the LEDGER through this route. When MILESTONE_LEDGER.md is
    # one of the paths, the stager's own proof (`ledger_stage`) is run on the
    # EXACT bytes being committed, so no shared-index staging step is needed.
    ap.add_argument("--mine", type=int, action="append", default=[],
                    help="ledger: an addendum number this session wrote")
    ap.add_argument("--note-under", type=int, action="append", default=[],
                    help="ledger: an EXISTING addendum you wrote a note inside")
    ap.add_argument("--allow-incomplete", type=int, action="append", default=[],
                    help="ledger: a travelling addendum known complete without a seam")
    ap.add_argument("--allow-unstaged-evidence", type=int, action="append",
                    default=[], help="ledger: ANOTHER session's addendum that may "
                    "travel without the files it cites, once its owner says so")
    # F58 / CL-167: take a tracked live store out of the tree, file kept on disk
    ap.add_argument("--untrack", action="append", default=[],
                    help="PATH: a tracked live store to remove from the tree "
                    "(the file stays on disk); only a class the CL-167 ruling "
                    "takes out of git")
    ap.add_argument("--untrack-file", help="a file listing --untrack paths, one per line")
    ap.add_argument("--allow-revert", action="append", default=[],
                    help="SHA: a commit whose lines this commit deliberately drops")
    ap.add_argument("--allow-eol-rewrite", action="append", default=[],
                    help="PATH: a path whose line endings this commit deliberately "
                         "rewrites on lines it keeps (CL-755; refused otherwise)")
    ap.add_argument("--allow-control-byte", action="append", default=[],
                    help="PATH: a text path this commit deliberately adds a raw "
                         "control byte to (F192 / CL-736; refused otherwise)")
    ap.add_argument("--allow-register-schema", action="append", default=[],
                    help="ROW-ID: a vault register row whose breach of the register "
                         "schema this commit deliberately adds (F46 / CL-1009; "
                         "refused otherwise)")
    ap.add_argument("--allow-import-break", action="append", default=[],
                    help="PATH: a module this commit knowingly leaves failing to "
                    "import in the landed tree (CL-533); recorded in the message")
    ap.add_argument("--repo", help="commit another repository (the vault) "
                    "through this route")
    ap.add_argument("paths", nargs="*")
    a = ap.parse_args(argv)
    # F21 / CL-865: the TARGET decides which guards run, never whether --repo
    # was typed. An empty or blank --repo (a shell variable lost in a broken
    # chain) is refused: it used to land in THIS repository with the estate's
    # guards off. --repo naming the estate, or a worktree of it, runs them.
    if a.repo is not None and not a.repo.strip():
        print("REFUSED: --repo is empty — name the repository to commit, or leave "
              "--repo out to commit this estate (CL-865: an empty --repo is never "
              "read as a default)")
        print("Nothing committed.")
        return 1
    repo = str(Path(a.repo).expanduser().resolve()) if a.repo is not None else str(repo or REPO)
    if a.repo is None:
        estate = True
    else:
        from adaptive_apex.governance import session_binding as _SB
        if _SB.where(repo)[0] is None:
            print(f"REFUSED: --repo {a.repo!r} is not a git repository ({repo})")
            print("Nothing committed.")
            return 1
        estate = _SB.in_estate(repo, estate_root=REPO)
        if estate:
            print(f"--repo {a.repo!r} is a tree of this estate's repository: "
                  f"the estate's guards run (CL-865)")
    # ARCH-06 §28.F(ii) (v1.7, addendum 932; F119 / CL-428): a landing in THIS
    # estate's repository comes only from the declared session's own tree
    if estate:
        from adaptive_apex.governance import session_binding as SB
        planned = list(a.paths) + [b.split("=", 1)[0] for b in a.blob if "=" in b]
        why_not = SB.route_refusal(a.session, repo, paths=planned)
        if why_not:
            print(why_not)
            print("Nothing committed.")
            return 1
    if not (a.message or a.message_file) and not a.dry_run:
        print("REFUSED: a message is required (-m or -F)")
        return 1
    message = a.message
    if a.message_file:
        message = Path(a.message_file).read_text(encoding="utf-8")
    blobs = {}
    for b in a.blob:
        if "=" not in b:
            print(f"REFUSED: --blob {b!r} is not PATH=FILE")
            return 1
        k, v = b.split("=", 1)
        blobs[k] = v
    # F119 / CL-428 (ARCH-06 §28.F): the claims ledger is the LIVE tree's,
    # which from a linked worktree is the main tree's
    from adaptive_apex.governance import live_root as _LR
    ledger = a.claims or os.path.join(str(_LR.live_root(REPO if a.repo else repo)), FCL.LEDGER_REL)
    base = a.base
    if base is None and a.session:
        st = FCL.fold(FCL.load(ledger))
        heads = [h.head for h in st.active.values()
                 if h.session == a.session and h.head]
        if heads:
            base = heads[0]
            print(f"base: {base[:9]} (the HEAD your claim recorded)")
    if a.dry_run:                     # a dry run lands nothing and takes no turn
        return _land(a, repo, estate, message, blobs, ledger, base)
    # F232 / CL-874: one landing at a time. The turn is taken BEFORE the plan
    # and held through every check and the CAS, so no route landing can move
    # the line under this one (`adaptive_apex/governance/landing_turn.py`)
    from adaptive_apex.governance import landing_turn as LT
    try:
        with LT.turn(repo, label=f"{a.session or '?'} safe_commit"):
            return _land(a, repo, estate, message, blobs, ledger, base, in_turn=True)
    except LT.TurnTimeout as exc:
        print(f"REFUSED: {exc}")
        print("Nothing committed.")
        return 1


def _land(a, repo: str, estate: bool, message, blobs, ledger, base, in_turn: bool = False) -> int:
    """Plan, check and land: `main`'s body from the plan on, run inside the
    landing turn for a real run (F232 / CL-874) and outside it for a dry run.

    F192 / CL-1069: the ledger is first re-applied onto the line as it stands
    (`ledger_rebase`), here, inside the turn, so a peer's landing between this
    session's dry run and its commit no longer refuses it."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="cl1069-") as tmpdir:
        return _land_in(a, repo, estate, message, blobs, ledger, base, in_turn, tmpdir)


def _land_in(a, repo, estate, message, blobs, ledger, base, in_turn, tmpdir) -> int:
    try:
        untrack = list(a.untrack)
        if a.untrack_file:
            untrack += [ln.strip() for ln in Path(a.untrack_file).read_text(
                encoding="utf-8").splitlines() if ln.strip()]
        blobs, bases, rb = ledger_rebase(repo, a.paths, blobs, base, tmpdir)
        if rb is not None and rb.kind == "REFUSED":
            print(f"REFUSED: {rb.describe()}")
            print("Nothing committed.")
            return 1
        p = SC.plan(repo, a.paths, blobs=blobs, base=base, session=a.session,
                    claims_ledger=ledger, untrack=untrack,
                    allow_revert=a.allow_revert, estate=estate,
                    allow_eol_rewrite=a.allow_eol_rewrite,
                    allow_control_byte=a.allow_control_byte,
                    allow_register_schema=a.allow_register_schema,
                    bases=bases)
    except SC.Refused as exc:
        print(f"REFUSED: {exc}")
        return 1
    if rb is not None:
        print(rb.describe())
    print(f"SAFE COMMIT on {p.branch} over {p.expected[:9]}"
          f"{' (dry run)' if a.dry_run else ''}")
    for pp in p.paths:
        fn = ""
        if pp.touched is not None:
            fn = f"  touches {', '.join(pp.touched) or '(nothing named)'}"
            if pp.new:
                fn += f"  [new: {', '.join(pp.new)}]"
        print(f"  {pp.path}  +{pp.added} -{pp.removed}  from {pp.source}{fn}")
        if pp.bytes is not None:            # CL-755: the change on bytes, not folded text
            print(f"    {pp.bytes.describe()}")
        if a.dry_run and pp.path in CG.PIN_REQUIRED and pp.text is not None:
            for ln in CG.shared_lines_report(pp.head_text, pp.text):
                print(ln)
    p.reasons.extend(ledger_reasons(repo, p, a))
    planned = {pp.path: (pp.source.split(":")[0], pp.blob) for pp in p.paths
               if pp.source != "untrack"}
    if rb is not None and LEDGER in planned:
        # CL-1069: the pin binds the caller's OWN bytes. Re-applying the same bytes
        # onto the same head is deterministic, so an unchanged own change is an
        # unchanged reviewed delta, whichever head the dry run saw
        planned[LEDGER] = (rb.source.split(":")[0], rb.mine_sha)
    if not a.dry_run:
        p.reasons.extend(CG.pin_reasons(repo, a.session, planned))
    texts = {pp.path: pp.text for pp in p.paths if pp.source != "untrack"}
    if estate:                                          # CL-678: a fault's class never lands before its vault row
        from adaptive_apex.governance import fault_order as FO
        head_bm = next((pp.head_text for pp in p.paths if pp.path == FO.BENCHMARK), None)
        p.reasons.extend(FO.class_order_reasons(texts, head_bm))
        # F118 / CL-841: a fold may not land a promotion carry citing the fault it folds
        from adaptive_apex.governance import promotion as PR
        p.reasons.extend(PR.carried_landing_reasons(texts, lambda path: CG.show(repo, p.expected, path)))
    if CG.census_relevant(texts):
        p.reasons.extend(CG.census_regressions(repo, p.expected, texts))
    # F22 / CL-830: the git_env census is a folder scan no focused set selects,
    # so it is read HERE, on the paths this commit changes: a NEW unscrubbed
    # scratch-repo git call or undeclared GIT_DIR setter is refused at landing;
    # one HEAD already carries is inherited and never refused
    from adaptive_apex.governance import git_env as GE
    heads = {pp.path: pp.head_text for pp in p.paths if pp.source != "untrack"}
    for f in GE.landing_regressions(heads, texts):
        p.reasons.append(f"{f['path']}:{f['line']}: a NEW git_env census finding, {f['kind']} "
                         f"({f['why']}) — take the env from git_env.scratch_env or "
                         f"git_env.scrubbed, or declare a planted setter in "
                         f"{GE.PLANTED_REL} in this same commit")
    # F280 / CL-1629 (R-CL1629-1, addendum 1980): the live account id is refused when it is ADDED, at landing,
    # not only by G4 at the night's push. Values from the CODE repository's home; never printed
    from adaptive_apex.governance import backup as _BK
    p.reasons.extend(_BK.private_landing_reasons(heads, texts, message, _BK.private_values(str(REPO))))
    # F74 / CL-863: a NEW research note R-24 (c) does not admit is refused at landing; the refusal itself
    # carries the four-step marker and its rule, so no session has to learn them from a message
    if estate:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import r24_conformance as R24C
        # F236 / CL-888: the note's declared leg, and the cutover record, are read in the tree this commit
        # LANDS: its own files first (landing_reasons does that), then HEAD's
        read_landed = lambda path: CG.show(repo, p.expected, path)    # noqa: E731
        p.reasons.extend(R24C.landing_reasons(heads, texts, read_landed))
        # F236 / CL-1524 (PROVISIONAL R-CL1524-1): a new or changed gate seed declaration that collapses its
        # fresh seed into a fixed one on a run day from this commit's day on is refused while its author is
        # here. The commit's day is the clock the commit itself carries (UTC); the guard takes it as a parameter
        import datetime as _dt
        p.reasons.extend(R24C.seed_landing_reasons(heads, texts, _dt.datetime.now(_dt.timezone.utc).date()))
        # F249 / CL-923: the ask-readiness reading of a research note's step headings, printed at the
        # commit that lands them, while a heading is still cheap to write readably. It refuses nothing.
        from adaptive_apex.governance import ask_readiness as AR
        for path, text in sorted(texts.items()):
            if (text is not None and path.startswith("research/R-") and path.endswith(".md")
                    and AR.headings(text) != AR.headings(heads.get(path) or "")):
                lines = AR.reading(text)
                # printed only when a heading names a step and is NOT read as it: a line on every healthy
                # step commit is the noise developers learn to ignore (Sadowski et al. 2018)
                if any(ln.startswith("NOT READ") for ln in lines):
                    print(f"  ask readiness, {path}'s step headings as they land (tools/ask_readiness.py):")
                    for ln in lines:
                        print(f"    {ln}")
    if estate and not p.reasons:
        # F21 / CL-533: the route proved the BYTES; this asks whether the tree
        # they land in still IMPORTS the modules the commit touches. Skipped
        # when the commit is already refused, and never a refusal when the
        # check itself cannot run.
        from adaptive_apex.governance import landed_imports as LI
        try:
            rd = LI.check(repo, p.expected, {pp.path: (pp.mode, pp.blob) for pp in p.paths})
        except Exception as exc:                      # git or the export failed
            rd = LI.Reading(LI.UNMEASURED, note=f"the import check could not run "
                            f"({type(exc).__name__}: {str(exc)[:120]}); nothing refused")
        for ln in LI.describe(rd):
            print(ln)
        p.reasons.extend(LI.reasons(rd, a.allow_import_break))
    if a.dry_run:
        # pinned whatever else this dry run reports: the pin is what was
        # REVIEWED, so a revert can be read here and named at the commit
        pin = CG.write_pin(repo, a.session, p.expected, {k: v[1] for k, v in planned.items()})
        print(f"PINNED the bytes above ({pin}); commit them unchanged, or dry-run again")
    for r in p.reasons:
        print(f"  REFUSED: {r}")
    if p.reasons:
        print("Nothing committed.")
        return 1
    if a.dry_run:
        return 0
    if a.allow_revert:
        message = (message.rstrip("\n") + "\n\nAcknowledged revert(s), named with "
                   "--allow-revert: " + ", ".join(a.allow_revert) + "\n")
    if a.allow_eol_rewrite:
        message = (message.rstrip("\n") + "\n\nAcknowledged line-ending rewrite(s), named "
                   "with --allow-eol-rewrite: " + ", ".join(a.allow_eol_rewrite) + "\n")
    if a.allow_control_byte:
        message = (message.rstrip("\n") + "\n\nAcknowledged control byte(s), named "
                   "with --allow-control-byte: " + ", ".join(a.allow_control_byte) + "\n")
    if a.allow_register_schema:
        message = (message.rstrip("\n") + "\n\nAcknowledged register-schema breach(es), "
                   "named with --allow-register-schema: "
                   + ", ".join(a.allow_register_schema) + "\n")
    if a.allow_import_break:
        message = (message.rstrip("\n") + "\n\nAcknowledged import break(s), named with "
                   "--allow-import-break: " + ", ".join(a.allow_import_break) + "\n")
    try:
        new = SC.land(repo, p, message, session=a.session)
    except SC.Refused as exc:
        print(f"REFUSED: {exc}")
        if in_turn and "MOVED" in str(exc):
            print("  the line moved while this landing HELD the landing turn: the mover came "
                  "from OUTSIDE the route (a plain git commit or a hand update-ref); "
                  "HC.governance.commit_route names it")
        print("Nothing committed.")
        return 1
    wt_main = SC.working_tree_main(repo) if estate else None
    if wt_main is not None:
        # F119 / CL-429: landed FROM a worktree onto the working line — the
        # tree fast-forwards behind it and the shared tree is merged forward
        print(f"COMMITTED {new} on {p.branch} (from the worktree {repo})")
        CG.clear_pin(repo, a.session)
        if rb is not None:
            print(_ledger_forward(repo, rb, new))
        landed = [pp.path for pp in p.paths if pp.source != "untrack"]
        for ln in SC.after_worktree_landing(repo, wt_main, landed, new,
                                            {pp.path: (pp.head_text, pp.text) for pp in p.paths}):
            print(ln)
        return 0
    err = SC.sync_index(repo, [pp.path for pp in p.paths])
    print(f"COMMITTED {new} on {p.branch}")
    CG.clear_pin(repo, a.session)
    for pp in p.paths:
        if pp.source.startswith("blob:") and pp.text is not None:
            r = CG.sync_worktree(repo, pp.path, pp.head_text, pp.text,   # CL-820: the commit's own endings
                                 committed_raw=SC._checkout_bytes(repo, f"{new}:{pp.path}"),
                                 history=(repo, f"{new}^"))           # CL-737 D1: the copy's own base
            print(f"  working tree {pp.path}: {r.state}{' - ' + r.detail if r.detail else ''}")
            if r.state not in CG.SYNCED_STATES:
                lacking = CG.record_lacking(repo, pp.path, new, pp.head_text, pp.text)
                if lacking:
                    print(f"    recorded: {lacking} committed line(s) the working "
                          "tree lacks; a working-tree commit dropping one is refused")
    if err:
        print(f"  the shared index was NOT re-synced ({err}); run: git reset -q "
              f"-- {' '.join(pp.path for pp in p.paths)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
