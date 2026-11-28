"""The close runner folds a PASSED cluster (F140 / CL-676 step 3; RULED by Hussain, "yes", ledger 1493bd2b).

THE GAP (R3). A cluster's fold was hand-edited by its builder after its close: `CL_DISPOSITION` in
`adaptive_apex/governance/id_registry.py`, `FOLDED_CL_IDS` and the ratchet pair in `tests/test_one_register.py`.
Every builder raced every other on the same two files, and a fold cost a session round trip after the close
(`research/R-CL676-close-does-the-fold.md`, Route and Results). Steps 1 and 2 built the builder's fold note
(`fold_note.py`) and the pure applier (`fold_apply.py`). This module is the act that was missing: after a close is
written CLOSED, the runner applies that cluster's note and lands it under its own declared name, `close-runner`.

THE ORDER, each act a seam so the orchestration is tested on the REAL applier with fake git:
  1. read the note; a refusal, or no note, writes nothing (`fold_none`, or `fold_deferred` with the reasons);
  2. read the two files at the working-line tip (git's blobs, never a working copy);
  3. `fold_apply.apply_dispositions`, then MEASURE the ratchet over the dispositions the fold now carries
     (`id_registry.measure_pin` through `measure`), then `fold_apply.apply_pin`. Both prove their own bytes;
  4. CLAIM the touched names as `close-runner` through the claims ledger. A peer's claim DEFERS the fold, never
     bypasses it: every existing check on the two files is kept, as ruled;
  5. land both files as HEAD-plus-fold blobs on the tip through `safe_commit`, then release the claim.
A moved HEAD re-reads the new tip and tries again, at most `FOLD_TRIES` times; past that the fold is DEFERRED,
never dropped, and `unapplied` names it on every runner pass until it lands.

WHAT THIS DOES NOT DO. It never folds a close that is not CLOSED; it never writes the vault register cell (a
separate repository, carried as a LEFTOVER by the ruling's own item 5); it never computes a count, since the pin is
`measure_pin`'s own result.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from adaptive_apex.governance import fold_apply as FA

#: The declared name the runner commits under (CL-676 item 4, the one amendment to 28.F's binding, as ruled).
RUNNER_NAME = "close-runner"
#: The two files a fold lands. Nothing else may be committed under `RUNNER_NAME`.
REGISTRY_REL = "adaptive_apex/governance/id_registry.py"
TEST_REL = "tests/test_one_register.py"
FOLD_PATHS = (REGISTRY_REL, TEST_REL)
#: The names a fold touches, as the claims ledger keys them (`fold_claims.touched_symbols`).
FOLD_NAMES = (f"{REGISTRY_REL}::module::CL_DISPOSITION", f"{TEST_REL}::module::FOLDED_CL_IDS",
              f"{TEST_REL}::module::UNFOLDED_CL_BASELINE", f"{TEST_REL}::module::UNFOLDED_CL_VAULT")
#: How many times a fold re-reads a moved tip before it is deferred to the next runner pass. Chosen a priori: the
#: same bound as `close_queue.MAX_ATTEMPTS`; a deferred fold is retried on the next pass, so the bound costs time,
#: never a fold.
FOLD_TRIES = 3

FOLDED, DEFERRED, NONE = "folded", "fold_deferred", "fold_none"


class Moved(Exception):
    """The working line's tip moved between reading it and landing on it."""


@dataclass
class Seams:
    """Every act the fold makes outside this module."""
    note_of: Callable[[str], tuple]                         # cluster -> (FoldNote | None, [refusal, ...])
    tip: Callable[[], str]                                  # the working line's tip
    read_at: Callable[[str, str], str]                      # (commit, rel) -> the blob's text
    measure: Callable[[Dict[str, str], set, str], Mapping]  # (new disposition, tip's keys, held pin) -> measured
    claim: Callable[[Sequence[str]], Optional[str]]         # names -> None, or why it must wait
    release: Callable[[], None]
    land: Callable[[Dict[str, str], str], str]              # ({rel: text}, base) -> commit; raises Moved


def plan(note, registry_text: str, test_text: str, *, on: str, measure, folded_done: str = "DONE") -> dict:
    """The fold's two new texts from the tip's two texts: dispositions, then the pin MEASURED over them. Pure but
    for `measure`. Raises `fold_apply.FoldRefused` on a re-fold to another value or a proof that fails."""
    reg, test, applied, skipped = FA.apply_dispositions(note, registry_text, test_text, on=on,
                                                        folded_done=folded_done)
    held = FA._PIN.match(next(ln for ln in test.split(FA.eol(test)) if FA._PIN.match(ln))).group(1)
    tip_keys = set(FA.held_dispositions(registry_text, folded_done))
    measured = measure(FA.held_dispositions(reg, folded_done), tip_keys, held)
    test = FA.apply_pin(test, measured, on=on, cluster=note.cluster, session=note.session, addendum=note.addendum)
    files = {rel: text for rel, text, old in ((REGISTRY_REL, reg, registry_text), (TEST_REL, test, test_text))
             if text != old}
    return {"files": files, "applied": applied, "skipped": skipped, "measured": dict(measured)}


def fold_closed(cluster: str, seams: Seams, *, on: str, tries: int = FOLD_TRIES) -> dict:
    """One fold of a cluster whose close was written CLOSED: the outcome row's fields (`event` is FOLDED, DEFERRED or
    NONE). Never raises for a fold that cannot land now: it is DEFERRED with its reason."""
    note, why = seams.note_of(cluster)
    if note is None and why and all(w.startswith("no fold note") for w in why):
        return {"event": NONE, "cluster": cluster, "why": why}
    if note is None or why:
        return {"event": DEFERRED, "cluster": cluster, "why": list(why) or ["the note could not be read"]}
    wait = seams.claim(FOLD_NAMES)
    if wait:
        seams.release()                                     # a claim left WAITING would queue behind the peer
        return {"event": DEFERRED, "cluster": cluster, "why": [f"claim: {wait}"]}
    try:
        last = None
        for _ in range(max(1, tries)):
            base = seams.tip()
            try:
                p = plan(note, seams.read_at(base, REGISTRY_REL), seams.read_at(base, TEST_REL), on=on,
                         measure=seams.measure)
            except FA.FoldRefused as exc:
                return {"event": DEFERRED, "cluster": cluster, "why": [f"refused: {exc}"], "base": base}
            if not p["files"]:
                return {"event": FOLDED, "cluster": cluster, "noop": True, "base": base,
                        "skipped": p["skipped"]}
            try:
                sha = seams.land(p["files"], base)
            except Moved as exc:
                last = str(exc) or "the tip moved"
                continue
            except Exception as exc:                            # noqa: BLE001 - a refusal defers, never drops
                return {"event": DEFERRED, "cluster": cluster, "why": [f"land: {type(exc).__name__}: {exc}"],
                        "base": base}
            return {"event": FOLDED, "cluster": cluster, "commit": sha, "base": base,
                    "applied": p["applied"], "skipped": p["skipped"], "pin": p["measured"].get("pin"),
                    "count": p["measured"].get("count")}
        return {"event": DEFERRED, "cluster": cluster, "why": [f"the tip moved {tries} times: {last}"]}
    finally:
        seams.release()


def unapplied(closed_clusters: Iterable[str], note_of, disposition: Mapping[str, str]) -> List[str]:
    """Each CLOSED cluster whose fold note names an id the disposition map (HEAD's) does not hold: the fold the
    runner still owes, named until it lands."""
    out = []
    for c in closed_clusters:
        note, _why = note_of(c)
        if note is None:
            continue
        missing = sorted((n for n in note.dispositions if n not in disposition), key=int)
        if missing:
            out.append(f"{c}: CLOSED, its fold note's " + ", ".join(f"CL-{n}" for n in missing) +
                       " not yet in CL_DISPOSITION")
    return out


# ------------------------------------------------------------------ the live seams
def _git(live, *args) -> str:
    import subprocess
    r = subprocess.run(["git", "-C", str(live), *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])}: {r.stderr.strip()[:200]}")
    return r.stdout


def live_seams(live, cluster: str, *, on: str, vault=None, ledger=None, scratch=None, python=None) -> Seams:
    """The seams over the live estate: git of the main tree (`live`), the note as committed at the tip, the
    assignments ledger, `id_registry.measure_pin` over the vault, the claims ledger, and `tools/safe_commit.py`
    under `RUNNER_NAME` with HEAD-plus-fold blobs on the tip. `scratch` holds the blob files."""
    import os
    import sys
    import tempfile
    from pathlib import Path
    from adaptive_apex.governance import fold_claims as FCL
    from adaptive_apex.governance import fold_note as FN
    from adaptive_apex.governance import id_registry as IR
    live = Path(live)
    ledger = ledger or str(live / FCL.LEDGER_REL)
    tip = lambda: _git(live, "rev-parse", "HEAD").strip()                      # noqa: E731
    read_at = lambda c, rel: _git(live, "show", f"{c}:{rel}")                  # noqa: E731

    def note_of(c):
        head = tip()
        rel = f"{FN.NOTES_REL}/{c}.json"
        try:
            text = read_at(head, rel)
        except RuntimeError:
            return None, [f"no fold note at {rel} at {head[:10]}"]
        note, why = FN.parse(text)
        if note is None:
            return None, why
        from adaptive_apex.governance import assignments as AS
        cur = AS.current(c, state=AS.load())
        if cur is None:
            why.append(f"{c} has no hand in the assignments ledger")
        held = FA.held_dispositions(read_at(head, REGISTRY_REL), IR.FOLDED_DONE)
        why += FN.refusals(note, filed_as=c, cluster_rows=cur.all_rows if cur else [], disposition=held,
                           folded_done=IR.FOLDED_DONE)
        return note, why

    def measure(new_disposition, tip_keys, held):
        from adaptive_apex.governance import vault_path as VP
        vroot = Path(vault) if vault else VP.vault_root()
        vhead = _git(vroot, "rev-parse", "HEAD").strip()
        return IR.measure_pin(vroot, vhead, held, disposition=new_disposition, old_disposition=tip_keys)

    def claim(names):
        d = FCL.claim(ledger, RUNNER_NAME, cluster, names, on=on, head=tip())
        if d.verb == "claim":
            return None
        return f"{d.verb}: " + "; ".join(f"{s}/{k}" for s, k in d.holders) + (f" ({d.reason})" if d.reason else "")

    def release():
        FCL.release(ledger, RUNNER_NAME, cluster, on=on)

    def land(files, base):
        import subprocess
        from adaptive_apex.runtime import durable_replace as DR
        work = Path(scratch or tempfile.mkdtemp(prefix="amos_fold_"))
        work.mkdir(parents=True, exist_ok=True)
        blobs = []
        for rel, text in files.items():
            f = work / rel.replace("/", "__")
            DR.write_bytes(str(f), text.encode("utf-8"))            # git's blob bytes: LF, as read (F98)
            blobs += ["--blob", f"{rel}={f}"]
        msg = work / "message.txt"
        DR.write_bytes(str(msg), (f"Fold of {cluster} by the close runner (CL-676): its fold note applied to "
                         f"{', '.join(sorted(files))} at {base[:10]}, the pin measured with id_registry.measure_pin. "
                         "Commit-Route: the close runner, ruling 1493bd2b.\n").encode("utf-8"))
        r = subprocess.run([python or sys.executable, str(live / "tools" / "safe_commit.py"), "--session", RUNNER_NAME,
                            "-F", str(msg), "--base", base, *blobs, *sorted(files)], cwd=str(live),
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env={**os.environ, "PYTHONUTF8": "1"})
        out = r.stdout + r.stderr
        if r.returncode == 0:
            import re
            m = re.search(r"COMMITTED ([0-9a-f]{40})", out)
            return m.group(1) if m else tip()
        if "MOVED since" in out or "changed on the working line since" in out:
            raise Moved(out.strip().splitlines()[-1][:300])
        raise RuntimeError(" | ".join(ln.strip() for ln in out.splitlines() if "REFUSED" in ln)[:600] or out[-600:])

    return Seams(note_of=note_of, tip=tip, read_at=read_at, measure=measure, claim=claim, release=release, land=land)


def owed(rows: Iterable[dict], closed: str = "CLOSED") -> List[tuple]:
    """(job id, cluster) of each close finished CLOSED whose fold has not been settled on the close record: no
    `folded` and no `fold_none` row names it. A `fold_deferred` row leaves it owed. Oldest first. Pure."""
    rows = list(rows)
    cluster = {r.get("id"): r.get("cluster") for r in rows if r.get("event") == "submitted"}
    settled = {r.get("id") for r in rows if r.get("event") in (FOLDED, NONE)}
    out, seen = [], set()
    for r in rows:
        jid = r.get("id")
        if r.get("event") == "finished" and r.get("outcome") == closed and jid not in settled and jid not in seen:
            seen.add(jid)
            out.append((jid, cluster.get(jid)))
    return out
