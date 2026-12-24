r"""RELEASE — build, verify, inventory, adopt and roll back the frozen release
the standing loops run. CL-244's full fix (ledger addenda 717 and 783).

    py -3.14 tools/release.py build   [--commit HEAD] [--on 2026-10-17] [--no-suite] [--inventory]
    py -3.14 tools/release.py verify  <release id | path>
    py -3.14 tools/release.py inventory <release id | path> [--budget 180] [--loops a,b] [--out DIR]
    py -3.14 tools/release.py adopt   <release id> --by AUTHORITY --session NAME [--why TEXT] [--interim]
    py -3.14 tools/release.py rollback --by AUTHORITY-OR-REASON --why TEXT [--session NAME]
    py -3.14 tools/release.py genesis  [--on DATE]
    py -3.14 tools/release.py list | status

WHO MAY ADOPT (F109 / CL-367, option A RULED by Hussain, addendum 874).
`--by` is the AUTHORITY, never a name: `ADD-N` (an addendum recording his
ruling with his words), a ruling id (`R-CL244-10`) the COMMITTED ledger
records RULED or RATIFIED by Hussain, or a rulings ticket (`RT-n`) — and the
ruling's addendum or ticket must NAME this release (its id or its commit).
`--session` is who typed it. `adopt` also refuses a stamp whose digest differs
from the one the build recorded on the release-acts chain, and a release with
no build record. `--interim` bypasses the gate's PASS and the environment
pins, never the authority and never the digest. `rollback` is break-glass: it
reads and records its authority and is never refused for lacking one; the
nightly `HC.release.authority` names it. `genesis` writes the chain's first
row by hand (the first build, adopt or rollback writes it otherwise).
`adaptive_apex/governance/adopt_authority.py` carries the rules.

THE ACTS, and what each proves.
  build      `git archive` of ONE commit into `<releases>/<release id>` (a
             sibling of the repo under its parent), the live stores and
             `artifacts/` reached through junctions, every exported file's
             blob id checked against the commit's tree, the stamp written
             last. Then ruling 1's GATE, recorded on the stamp: the suite run
             INSIDE the release — pass/fail/skip counts and every failing
             node — compared with the previous release's; a NEW failure reads
             the gate FAIL. Then each CHANGED module's simulation gate, run
             inside the release (`release_gates.py`): a RED, TIMEOUT or ERROR
             reads the gate FAIL; gates that cannot signal and changed modules
             no gate imports are named. (`--no-suite` or `--no-mc-gates`
             records UNRUN; such a release can be adopted only with
             `--interim`, said out loud.)
  verify     the folder still is its stamp: manifest re-hashed, junctions
             present and pointing at the live tree, the commit's tree agreed,
             and every cached .pyc the interpreter would run in place of its
             source equal to a fresh compile of that source (F108 / CL-1355).
             The charter pin is read and printed (F108 / CL-1243).
  inventory  addendum 717's condition, RUN: each loop started from the
             release under the audit hook for a bounded time; writes into the
             frozen copy, git subprocesses, direct live-tree reads and
             everything outside both are listed per loop
             (`adaptive_apex/governance/path_inventory.py`). The record lands
             under `artifacts/release_inventory/<release id>/`.
  adopt      the live tree's release state names this release CURRENT and the
             `releases/current` junction is re-pointed. The manager inside
             the release does the restarts at its next `ensure`; every other
             root stands down from then on (`scripts/daemon_manager.py`).
  rollback   current and previous swap. Same mechanism, one word.

THE RELEASE'S OWN ENVIRONMENT (F112 / CL-385, R-CL385-1 part B, RULED
f86869d0). `build` clones the exported lock's closure OFFLINE from `--python`
into `<releases>/_env/<lock digest>` (`adaptive_apex/governance/release_env.py`)
and names it on the stamp; the gate runs on its interpreter, and the manager
launches the loops on it, refusing if it is absent. `adopt` and `verify`
re-hash every file it cloned. `--shared-interpreter` builds none, said out
loud and recorded. The scheduled task is untouched: it starts the manager on
the shared interpreter, and the manager starts the loops on the release's.

WHAT THIS DOES NOT DO. It never touches the scheduled task ("AMOS Loop
Manager"): pointing it at `releases/current/scripts/daemon_manager.py` is the
CUTOVER, an operator act taken only after Hussain has the before/after
(addendum 783). It never places an order (ruling 4's probe is its own build).
The date is read once, here at the edge, unless `--on` gives it.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import live_root as LR      # noqa: E402
from adaptive_apex.governance import release as R          # noqa: E402
from adaptive_apex.governance import git_env as _git_env  # noqa: E402
from adaptive_apex.governance import suite_lanes as _LN    # noqa: E402

#: The suite exactly as the estate runs it (CLAUDE.md, memory: xdist).
#: ~~one metamorphic test deselected because it is run serially~~ - struck
#: 2026-11-11, F157 / CL-653: that `--deselect` literal had no tail, so the
#: compared suite never ran the test and read PASS without it. The serial-only
#: set is `suite_lanes.SERIAL_ONLY` (one owner, each entry's measured basis);
#: every run below keeps it out of the pool and runs it serially after.
SUITE_ARGV = ["-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider", "-n", "16",
              "--dist", "worksteal", "-rfE"]
INVENTORY_RECORD_DIR = os.path.join("artifacts", "release_inventory")
#: What a loop's ONE-PASS form needs that its standing form implies: the venue
#: fee loop under `--continuous` measures everything, and without it exits 2
#: with "nothing asked" (found by running the first inventory, 2026-10-17).
ONE_PASS_EXTRA = {"venue_fees": ("--kraken-fees", "--kraken-spreads", "--drift")}
RAW_DIR = os.path.join("data", "health", "release_inventory")


def _live() -> Path:
    return LR.live_root(REPO)


def _resolve(ref: str) -> Path:
    p = Path(ref)
    if p.is_dir() and (p / LR.STAMP).is_file():
        return p.resolve()
    cand = LR.releases_dir(_live()) / ref
    if (cand / LR.STAMP).is_file():
        return cand
    raise SystemExit(f"no release at {ref!r} (looked in {LR.releases_dir(_live())})")


# ------------------------------------------------------------ the gate
_SUMMARY = re.compile(r"(?:(\d+) passed)?(?:, )?(?:(\d+) failed)?(?:, )?(?:(\d+) skipped)?")


def run_suite(root: Path, *, python: str) -> dict:
    """The suite inside `root`. Returns counts, the failing nodes, seconds."""
    # F118 / CL-860: every test under F140's per-test deadline, the plugin supplied from its own folder
    from adaptive_apex.governance import test_deadline as TDL
    env = TDL.with_plugin_path(dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
    t0 = time.monotonic()
    out = subprocess.run([python, SUITE_ARGV[0], SUITE_ARGV[1], *TDL.PLUGIN_ARGS, *SUITE_ARGV[2:],
                          *_LN.parallel_deselect()], cwd=str(root),
                         capture_output=True, text=True, env=env, encoding="utf-8", errors="replace")
    # F157 / CL-653: the serial-only tests, run serially after the pool, on the
    # same verdict - before, deselected here and run by nothing after
    tail = subprocess.run([python, "-m", "pytest", *TDL.PLUGIN_ARGS, "-q", "-p", "no:cacheprovider", "-rfE",
                           *_LN.serial_nodes()], cwd=str(root), capture_output=True,
                          text=True, env=env, encoding="utf-8", errors="replace")
    seconds = time.monotonic() - t0
    text = out.stdout + "\n" + out.stderr
    ttext = tail.stdout + "\n" + tail.stderr
    failed = sorted({m.group(1) for t in (text, ttext)
                     for m in re.finditer(r"^(?:FAILED|ERROR) (\S+)", t, flags=re.M)})
    counts = {"passed": 0, "failed": 0, "skipped": 0, "errors": 0}
    for key in counts:
        for t in (text, ttext):
            m = re.search(rf"(\d+) {key}", t)
            if m:
                counts[key] += int(m.group(1))
    m = re.search(r"collected (\d+) items", text)
    # a tail that did not pass makes the run's exit non-zero, never a pass
    code = out.returncode if tail.returncode == 0 else (out.returncode or tail.returncode)
    return {"collected": int(m.group(1)) if m else None, **counts,
            "failed_names": failed, "seconds": round(seconds), "exit": code,
            "serial": {"nodes": list(_LN.serial_nodes()), "exit": tail.returncode,
                       "tail": ttext[-600:]},
            "tail": text[-1500:]}


@contextlib.contextmanager
def _charter_for_gate(release_root: Path):
    """F108 / CL-1243: a COPY of the charter the stamp pins, named to every
    suite the gate runs by `APEX_CHARTER_ROOT` and removed when the gate
    ends. Before this the export had no charter beside it, the four bridge
    tests read SKIPPED in every gate, and the repo-to-charter interface was
    never exercised before an adoption. Yields the record the stamp carries."""
    import shutil
    import tempfile
    st = LR.stamp(release_root) or {}
    pin = st.get(R.CHARTER_KEY) or {}
    src = Path(pin.get("root") or R.default_charter_root(st.get("live_root") or REPO))
    if not (src / R.CHARTER_CHECKER).is_file() and not (src / "bridge" / "serve.py").is_file():
        yield {"status": "ABSENT", "from": str(src),
               "note": "no charter to copy: the bridge tests skip and the interface is unexercised"}
        return
    dest = Path(tempfile.mkdtemp(prefix="amos-gate-charter-")) / "charter"
    old = os.environ.get("APEX_CHARTER_ROOT")
    try:
        cp = R.charter_copy(src, dest)
        moved = [rel for rel in R.CHARTER_INTERFACE if pin and (pin.get("files") or {}).get(rel) != cp["files"][rel]]
        os.environ["APEX_CHARTER_ROOT"] = str(dest)
        yield {"status": "MOVED" if moved else ("COPIED" if pin else "COPIED-UNPINNED"),
               "from": str(src), "ran_with": str(dest), "files": cp["files"], "moved_since_pin": moved}
    finally:
        if old is None:
            os.environ.pop("APEX_CHARTER_ROOT", None)
        else:
            os.environ["APEX_CHARTER_ROOT"] = old
        shutil.rmtree(dest.parent, ignore_errors=True)


def gate(live: Path, release_root: Path, *, python: str, run_tests: bool,
         on: dt.date = None, run_mc: bool = True) -> dict:
    """Ruling 1's gate: no new test failure since the last release AND each
    changed module's simulation gate passing (`adaptive_apex/governance/
    release_gates.py`, the clause owed by R-CL244-7 and built 2026-10-20).
    F108 / CL-1243: run with a copy of the pinned charter (`_charter_for_gate`)."""
    prev_id = LR.release_state(live).get("current")
    prev = LR.stamp(LR.releases_dir(live) / prev_id) if prev_id else None
    if not run_tests:
        return {"status": "UNRUN", "baseline": prev_id, "note": "--no-suite: not eligible for a plain adopt"}
    # F100 / CL-342 item 2 (addendum 845): the suite and the simulation gates
    # read a SAVED vault - a committed copy - so a release's verdict is a
    # function of the repo commit and the vault commit, never of another
    # session's unsaved row. A vault that exists but cannot be copied FAILS
    # the gate rather than falling back to the live working copy.
    from adaptive_apex.governance import vault_path as VP
    from adaptive_apex.governance import estate_copies as EC
    try:
        # F137 / CL-537: every estate copy the body makes (the twin, the gates'
        # export, the compared suite's base) is removed when the gate ends
        with EC.collected(), _charter_for_gate(release_root) as crec, VP.gate_environment() as genv:
            if genv is None:
                g = _gate_body(live, release_root, prev, prev_id, python=python, on=on,
                               run_mc=run_mc, vault=None)
            else:
                with VP.pointed_at(Path(genv[VP.ENV])):
                    g = _gate_body(live, release_root, prev, prev_id, python=python, on=on,
                                   run_mc=run_mc, vault=VP.vault_mode(Path(genv[VP.ENV])))
            g["charter"] = crec
            return g
    except VP.VaultCopyFailed as exc:
        return {"status": "FAIL", "baseline": prev_id or "self (first release)",
                "new_failures": [], "note": f"a committed copy of the vault could not be made: {exc}"}


def _gate_body(live: Path, release_root: Path, prev, prev_id, *, python: str, on,
               run_mc: bool, vault) -> dict:
    """The gate's suite and simulation gates, run inside the vault mode `gate` set."""
    from adaptive_apex.governance import release_gates as RG
    # ~~prev_failed = the failed names STAMPED on the previous release~~ -
    # struck 2026-10-23, CL-370 (R-CL244-12): a stamp recorded days earlier on
    # other data read environment drift as regression (121 on identical code)
    # and could not see GREEN->SKIP, a missing test, or a regression inside a
    # base failure. The base is now the previous release's COMMIT, exported
    # beside the candidate onto the SAME data, run in this same call.
    compared = None
    twin, history = None, None
    if prev and prev.get("commit"):
        # F118 / CL-425's suite half (RULED by Hussain, ledger addendum 956):
        # the compared suite runs in the history-carrying THROWAWAY export the
        # gates use (the twin), never in the adoptable release, which carries
        # no .git; the twin is proven the release's own bytes by its manifest
        # digest, recorded on the release's stamp with the verdict
        twin, history = _twin_identity(live, release_root, on)
        compared = _compared_suite(live, twin["root"], prev["commit"], python=python, on=on)
        compared["twin"] = {k: v for k, v in twin.items() if k != "root"} | {
            "ran_in": str(twin["root"]), "history": history}
        if not twin["equal_to_release"]:
            compared["status"] = "INCOMPARABLE"
            compared["note"] = ("the twin's manifest digest differs from the release's: the "
                                "suite did not run on the release's bytes")
        suite = _suite_summary(compared)
        new = [x["item"] for x in compared["regressions"]]
    else:
        suite = run_suite(release_root, python=python)
        new = []
    if run_mc:
        # Run the gates in a HERMETIC export of the same commit over a copy of
        # the estate, never in the candidate: inside the candidate `artifacts/`
        # is a junction onto the live tree, and 143 gates still rewrite their
        # record in place (gate_report.LEGACY_RECORD_WRITERS), so a build would
        # rewrite append-only records. Same code, same stores, no live writer.
        head = (LR.stamp(release_root) or {}).get("commit")
        on_d = on or dt.date.today()
        base_commit = (prev or {}).get("commit")
        where = (twin["root"] if twin else
                 _hermetic_release(head, on_d, with_artifacts=True) if base_commit else release_root)
        # F118 / CL-425 (ledger addendum 938): a gate that reads history
        # (`git log`, `git show <old>:path`, ancestry) found no `.git` in the
        # export and read RED - 26 of r20261027-21e165f's 72. The THROWAWAY
        # export carries the history up to `head` (CL-411's own carry, through
        # `git_env.private_clone`), never the candidate, which is what a loop
        # runs; the carry is recorded, and one that failed is recorded and the
        # gates run as before - it can only remove a no-`.git` RED, never add one.
        if where != release_root and history is None:
            from adaptive_apex.governance import sealed_suite as SS
            try:
                history = SS.carry_history(live, where, head)
            except Exception as exc:                # noqa: BLE001 - recorded, never swallowed silently
                history = {"error": f"{type(exc).__name__}: {exc}"}
        mc = RG.gate_release(live, where, base_commit=base_commit, head_commit=head,
                             python=python, on=on_d.isoformat())
        mc["ran_in"] = str(where)
        mc["history"] = history
    else:
        mc = {"status": "UNRUN", "note": "--no-mc-gates: not eligible for a plain adopt"}
    # CL-365 / CL-366 (2026-10-23): an UNGATED or INCOMPLETE simulation-gate
    # reading is carried up as itself - before, anything but FAIL or UNRUN
    # read PASS here, so a change no gate checked adopted plainly
    # CL-370: a comparison that could not be made (two environments, or a
    # side with no result file) is carried up as itself, never PASS
    cmp_status = (compared or {}).get("status")
    status = "FAIL" if (new or suite["exit"] not in (0, 1, None) or mc["status"] == "FAIL") else (
        cmp_status if cmp_status in ("INCOMPARABLE", "INCOMPLETE", "NONE", "FLAKY", "UNGATED") else
        mc["status"] if mc["status"] in ("UNRUN", "UNGATED", "INCOMPLETE", "STATE") else "PASS")
    # F352 / CL-1658: each NEW failure is stamped WITH the candidate outcome the
    # comparison recorded for it, so a test gone from the candidate is never read
    # as a regression. `new_failures` keeps its bare-name shape (CL-370: a
    # missing test still COUNTS; the stamp digest and the adopt case read it).
    tagged = outcome_tagged((compared or {}).get("regressions") or [], release_root)
    tally: dict = {}
    for x in tagged:
        tally[_outcome_word(x)] = tally.get(_outcome_word(x), 0) + 1
    return {"status": status, "baseline": prev_id or "self (first release)",
            "new_failures": new, "new_failures_outcomes": tagged, "new_failures_by_outcome": tally,
            "suite": suite, "mc_gates": mc, "vault": vault,
            "comparison": compared}


def _test_in_source(root: Path, item: str):
    """True when the node's file is in `root` and defines the node's function;
    False when either is gone; None when the node id cannot be read. A test
    still in source but unreported is the worrying case (a crash or a
    collection error); one gone from source was removed or renamed, which
    this reading cannot tell apart from a file lost on export."""
    path, sep, rest = item.partition("::")
    if not sep or not rest:
        return None
    fn = rest.split("::")[-1].split("[", 1)[0]
    f = Path(root) / path
    if not f.is_file():
        return False
    try:
        txt = f.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return re.search(rf"^\s*(?:async\s+)?def\s+{re.escape(fn)}\s*\(", txt, re.M) is not None


def outcome_tagged(regressions, release_root: Path) -> list:
    """F352 / CL-1658: one {item, outcome, in_source} per regression the
    comparison recorded, in its order. `outcome` is the comparison's own
    candidate word (`suite_compare`: failed, error, skipped, missing); a
    `missing` one also says whether the candidate's own source still holds it."""
    out = []
    for r in regressions:
        outcome = r.get("candidate") or "unknown"
        out.append({"item": r["item"], "outcome": outcome,
                    "in_source": _test_in_source(release_root, r["item"]) if outcome == "missing" else None})
    return out


def _outcome_word(x: dict) -> str:
    if x.get("outcome") != "missing":
        return x.get("outcome") or "unknown"
    return {True: "missing (still in source)", False: "missing (gone from source)"}.get(
        x.get("in_source"), "missing (source unread)")


def new_failures_text(g: dict) -> str:
    """The printed NEW-failures reading: a count by outcome, then one tagged
    name per line. A gate stamped before CL-1658 carries no outcomes and is
    printed with its bare names, said to be untagged rather than given a tag."""
    names = g.get("new_failures") or []
    tagged = g.get("new_failures_outcomes")
    if not names:
        return "none"
    if tagged is None:
        return f"{len(names)} (outcome not recorded): {names}"
    tally: dict = {}
    for x in tagged:
        tally[_outcome_word(x)] = tally.get(_outcome_word(x), 0) + 1
    head = f"{len(names)} (" + ", ".join(f"{n} {w}" for w, n in tally.items()) + ")"
    if any(x.get("in_source") is False for x in tagged):
        head += ("; a test gone from the candidate's source still counts as new (CL-370): read its "
                 "commit to see whether it was removed or renamed")
    return "\n".join([head] + [f"      [{_outcome_word(x)}] {x['item']}" for x in tagged])


def _twin_identity(live: Path, release_root: Path, on) -> tuple:
    """F118 / CL-425 (addendum 956): the history-carrying throwaway export of
    the release's commit, and its proof of identity - its manifest digest with
    the carried `.git` left out, against the digest the release's stamp
    recorded. Returns ({root, manifest_digest, release_manifest_digest,
    equal_to_release}, the history carry's record)."""
    from adaptive_apex.governance import sealed_suite as SS
    st = LR.stamp(release_root) or {}
    on_d = on or dt.date.today()
    root = _hermetic_release(st.get("commit"), on_d, with_artifacts=True)
    try:
        history = SS.carry_history(live, root, st.get("commit"))
    except Exception as exc:                        # noqa: BLE001 - recorded, never swallowed silently
        history = {"error": f"{type(exc).__name__}: {exc}"}
    man = {k: v for k, v in R.manifest_of(root).items() if not k.startswith(".git/")}
    digest = R.manifest_digest(man)
    return ({"root": root, "manifest_digest": digest,
             "release_manifest_digest": st.get("manifest_digest"),
             "equal_to_release": digest == st.get("manifest_digest")}, history)


def _compared_suite(live: Path, release_root: Path, base_commit: str, *, python: str, on) -> dict:
    """CL-370: the previous release's commit exported beside the candidate,
    its junctions onto the candidate's own data, and both suites run in this
    one call (`adaptive_apex/governance/suite_compare.py`)."""
    from adaptive_apex.governance import suite_compare as SC
    link = (LR.stamp(release_root) or {}).get("live_root") or str(live)
    on_d = on or dt.date.today()
    from adaptive_apex.governance import estate_copies as EC
    base_dir = EC.make(EC.BASE) / "releases" / R.release_id_for(
        subprocess.run(["git", "-C", str(live), "rev-parse", "--verify", f"{base_commit}^{{commit}}"],
                       capture_output=True, text=True, check=True, env=_git_env.scrubbed()).stdout.strip(), on_d)
    R.export(live, base_commit, base_dir, on=on_d, link_to=link)
    # CL-425's suite half: the base side carries ITS commit's history too, so
    # a history-reading test reads alike on both sides (a function of each
    # commit, CL-411's argument), and both sides read the twin's estate copy
    if (Path(release_root) / ".git").exists():
        from adaptive_apex.governance import sealed_suite as SS
        try:
            base_history = SS.carry_history(live, base_dir, base_commit)
        except Exception as exc:                    # noqa: BLE001 - recorded on the result
            base_history = {"error": f"{type(exc).__name__}: {exc}"}
    else:
        base_history = None
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    # the quarantine (R-CL244-12, ruled addendum 869) is read from the
    # CANDIDATE's export, a commit, never a working tree; an entry without a
    # named reason is refused and named
    q = SC.load_quarantine(release_root)
    out = SC.run_compared(base_dir, release_root, python, SUITE_ARGV, env=env,
                          quarantine=q["accepted"], serial=_LN.serial_nodes())
    out["quarantine"] = q
    out["base_root"] = str(base_dir)
    out["base_history"] = base_history
    return out


def _suite_summary(compared: dict) -> dict:
    """The candidate side in the stamp's old shape, with `collected` read
    from the result file (it was null on every stamp before CL-370)."""
    from adaptive_apex.governance import suite_compare as SC
    c = compared.get("candidate_outcomes") or {}
    run = (compared.get("runs") or {}).get("candidate") or {}
    return {"collected": compared["collected"]["candidate"],
            "passed": sum(1 for v in c.values() if v == SC.PASSED),
            "failed": sum(1 for v in c.values() if v == SC.FAILED),
            "skipped": sum(1 for v in c.values() if v == SC.SKIPPED),
            "errors": sum(1 for v in c.values() if v == SC.ERROR),
            "failed_names": sorted(k for k, v in c.items() if v in (SC.FAILED, SC.ERROR)),
            "seconds": run.get("seconds"), "exit": run.get("exit"),
            "regressions": compared.get("regressions"), "flaky": compared.get("flaky"),
            "unstable": compared.get("unstable"), "unlisted_flaky": compared.get("unlisted_flaky"),
            "blind_spot": {"count": len(compared.get("blind_spot") or []),
                           "names": compared.get("blind_spot")}}


# ------------------------------------------------------------ the replay (ruling 3)
def run_replay(root: Path, *, python: str, on: dt.date, out: Path) -> dict:
    """`scripts/replay_decisions.py` run INSIDE `root` (the current or the
    candidate release), so each side replays with its own code on the same
    cached bars. Returns the file's content, or {"error": ...}."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([python, str(root / "scripts" / "replay_decisions.py"), "--as-of", on.isoformat(),
                        "--out", str(out)], cwd=str(root), capture_output=True, text=True, env=env,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0 or not out.exists():
        return {"error": f"exit {r.returncode}: {(r.stdout + r.stderr)[-400:]}"}
    with open(out, encoding="utf-8") as fh:
        return json.load(fh)


def replay_against_current(live: Path, candidate: Path, *, python: str, on: dt.date, run: bool = True) -> dict:
    """Ruling 3's reading for a candidate: which strategies' decisions the
    candidate changes against the CURRENT release, over the last REPLAY_BARS
    bars. No current release (the first) or an older release without the
    replay script: NONE, and every window carries on with the release id on
    its rows."""
    from adaptive_apex.testing import window_restart as WR
    state = LR.release_state(live)
    cur_id = state.get("current")
    if not run:
        return {"status": "UNRUN", "note": "--no-replay"}
    if not cur_id:
        return {"status": "NONE", "note": "first release: no current release to replay against",
                "changed": {}, "unchanged": [], "unmeasured": []}
    cur = LR.releases_dir(live) / cur_id
    if not (cur / "scripts" / "replay_decisions.py").exists():
        return {"status": "NONE", "note": f"current release {cur_id} predates the replay script",
                "changed": {}, "unchanged": [], "unmeasured": []}
    from adaptive_apex.governance import estate_copies as EC
    with EC.collected():                            # F137 / CL-537: the replay files are read, then removed
        tmp = EC.make(EC.REPLAY)
        a = run_replay(cur, python=python, on=on, out=tmp / "current.json")
        b = run_replay(candidate, python=python, on=on, out=tmp / "candidate.json")
    if "error" in a or "error" in b:
        return {"status": "FAILED", "current": a.get("error"), "candidate": b.get("error"),
                "changed": {}, "unchanged": [], "unmeasured": []}
    diff = WR.diff_replays(a.get("legs", {}), b.get("legs", {}))
    changed = WR.strategies_to_restart(diff)
    lists = WR.replay_lists(diff, changed)          # F16 / CL-1696: by strategy id, never a leg key
    return {"status": "RUN", "against": cur_id, "as_of": on.isoformat(), "bars": a.get("bars"),
            "changed": changed,
            "unchanged": lists["unchanged"],
            "unmeasured": lists["unmeasured"],
            "legs": diff}


# ------------------------------------------------------------ commands
def _env_line(rec) -> str:
    if not rec:
        return "UNRECORDED (the interpreter could not be asked; see the stamp's environment_error)"
    it = rec.get("interpreter") or {}
    return (f"{it.get('implementation')} {it.get('version')} at {it.get('executable')}, "
            f"{len(rec.get('distributions') or {})} distributions, "
            f"digest {str(rec.get('distributions_digest'))[:12]}")


def _env_refuses(reading) -> str:
    """Why an environment reading stops a plain adopt, or '' when it does
    not: no record, an unreadable interpreter, a changed interpreter, or a
    changed package INSIDE the lock. Drift outside the lock is reported
    only (the research note's numeric-closure rule: refusing on every
    unrelated package would make `--interim` routine, and a routine
    override is no refusal)."""
    from adaptive_apex.governance import environment as E
    if reading.status in (E.UNRECORDED, E.UNREADABLE):
        return reading.reason or reading.status
    if reading.status != E.DRIFT:
        return ""
    why = []
    if reading.interpreter_changed:
        why.append("interpreter " + ", ".join(sorted(reading.interpreter_changed)))
    if reading.in_lock():
        why.append("locked " + ", ".join(reading.in_lock()))
    return "; ".join(why)


def _charter_refuses(rel: Path) -> str:
    """F108 / CL-1243: why the charter stops a plain adopt, or ''. A checker
    or bridge file moved since the build (or a checker gone) is the gate's
    evidence being about another charter; the emitter's gate blocks every
    emit on a moved or absent checker the moment the loops restart. A
    release built before the pin (UNPINNED) is printed and not refused."""
    cs, csum = R.charter_reading(rel)
    print(f"  charter: {cs} — {csum}")
    return f"charter {cs}: {csum}" if cs in ("MOVED", "ABSENT") else ""


def _env_during_gate(dest: Path, python: str, g: dict) -> dict:
    """The environment re-read after the gate. A refusing drift turns a PASS
    into INCOMPLETE: the suite and the gates ran on two environments."""
    er = R.environment_reading(dest, python)
    bad = _env_refuses(er)
    out = {"status": er.status, "summary": er.summary(), "refuses": bad}
    if bad and g.get("status") == "PASS":
        g["status"] = "INCOMPLETE"
        out["note"] = "the environment moved while the gate ran; its PASS is not of one environment"
    print(f"  environment after the gate: {er.status} — {er.summary()}")
    return out


def _release_environment(live: Path, dest: Path, a) -> str:
    """F112 / CL-385 (R-CL385-1 part B, RULED f86869d0): the release's own
    environment, the exported lock's closure cloned offline from `--python`
    into `<releases>/_env/<lock digest>` (reused when one verifies), named on
    the stamp. The gate, the replay and the environment record all run on
    ITS interpreter, which is the one the manager will launch the loops on.
    `--shared-interpreter` names the old way out loud and records it."""
    from adaptive_apex.governance import environment as E
    from adaptive_apex.governance import release_env as RE
    if getattr(a, "shared_interpreter", False):
        R.update_stamp(dest, **{RE.STAMP_KEY: None, "release_env_said": "--shared-interpreter"})
        print("  release environment: NONE (--shared-interpreter, recorded on the stamp)")
        return a.python
    lockp = dest / E.LOCK_NAME
    rd = LR.releases_dir(live)
    root = RE.env_root_for(rd, RE.lock_digest(lockp))
    try:
        man = RE.build(a.python, lockp, root)
    except RE.EnvironmentRefused as exc:
        raise SystemExit(f"  release environment REFUSED: {exc}")
    entry = RE.stamp_entry(rd, root, man)
    R.update_stamp(dest, **{RE.STAMP_KEY: entry})
    print(f"  release environment: {entry['root']} ({entry['file_count']} files, "
          f"{entry['hashed']} hashed, {entry['bytes'] // 1_000_000} MB; lock {entry['lock_digest'][:12]})")
    return str(RE.env_python(root))


def _release_env_reading(rel: Path):
    """(the stamp's environment entry or None, its verify reading or None)."""
    from adaptive_apex.governance import release_env as RE
    st = LR.stamp(rel) or {}
    entry = st.get(RE.STAMP_KEY)
    if not entry:
        return None, None
    return entry, RE.verify(rel.resolve().parent / entry["root"])


def _env_bytecode(rel: Path, entry) -> tuple:
    """F108 / CL-1355, the release environment's half: F112's clone copies
    the `.pyc` files RECORD lists unhashed ("copied and counted, not
    verified"), and the loops' interpreter runs them in place of their
    sources exactly as in the release folder. (reading or None, refusal or '')."""
    if not entry:
        return None, ""
    bc = R.bytecode_reading(rel.resolve().parent / entry["root"])
    bad = "; ".join(f"{p}: {w}" for p, w in bc["differs"][:5])
    return bc, (f"release environment bytecode: {len(bc['differs'])} cached file(s) are not their "
                f"source ({bad})" if bc["differs"] else "")


def cmd_build(a) -> int:
    live = _live()
    on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    full = subprocess.run(["git", "-C", str(live), "rev-parse", "--verify", f"{a.commit}^{{commit}}"],
                          capture_output=True, text=True, check=True).stdout.strip()
    # F119 / CL-426 (ARCH-06 §28.A(ii) v1.7, addendum 932): the live-ready
    # line is the only source an export may be built from. An unpromoted
    # commit is refused BEFORE anything is exported, unless `--unpromoted` is
    # said out loud — and then it is recorded on the stamp, the `--interim`
    # pattern, so the build row on the release-acts chain carries it.
    from adaptive_apex.governance import promotion as PR
    promoted, why, prow = PR.is_promoted(live, live, full)
    if not promoted and not getattr(a, "unpromoted", False):
        print(PR.refusal(f"{full[:12]} is not a promoted commit ({why}). Promote it with "
                         "`tools/promote.py run`, or build with --unpromoted, which is recorded on "
                         "the stamp"))
        return 2
    promotion = ({"status": "PROMOTED", "tag": prow["event"].get("tag"), "chain_seq": prow["seq"],
                  "record_digest": prow["event"].get("record_digest"), "why": why} if promoted else
                 {"status": "UNPROMOTED", "said": "--unpromoted", "why": why})
    rid = R.release_id_for(full, on)
    dest = LR.releases_dir(live) / rid
    print(f"RELEASE {rid} from commit {full[:12]} -> {dest}")
    print(f"  promotion: {promotion['status']} — {why}")
    st = R.export(live, full, dest, on=on)
    print(f"  exported {st['files']} files; {st['tree_check']}; junctions {list(st['junctions'])}")
    # F108 / CL-1243: the charter checker and bridge files the loops will run
    # beside this commit, pinned on the stamp before the gate copies them
    cpin = R.record_charter(dest, R.default_charter_root(live))
    print(f"  charter: {str(cpin.get('commit'))[:7]} checker {str(cpin.get('checker'))[:12]}"
          + (f"; differs from its commit: {cpin['differs_from_commit']}" if cpin.get("differs_from_commit") else ""))
    # F108 (CL-379): the environment the gate is about to measure, recorded
    # BEFORE it runs, and read again after: a gate measured while the
    # interpreter or a locked package moved is not a gate of either one
    py = _release_environment(live, dest, a)
    env_before = R.record_environment(dest, py)
    print(f"  environment: {_env_line(env_before)}")
    g = gate(live, dest, python=py, run_tests=not a.no_suite, on=on,
             run_mc=not getattr(a, "no_mc_gates", False))
    g["replay"] = replay_against_current(live, dest, python=py, on=on,
                                         run=not getattr(a, "no_replay", False))
    g["environment"] = _env_during_gate(dest, py, g)
    R.update_stamp(dest, gate=g, promotion=promotion)
    # F109 (CL-367) compensation 2: the verdict is recorded in the LIVE state
    # the moment the stamp's last field is written, as the stamp's digest on
    # the release-acts chain; adopt refuses a stamp that no longer matches it
    from adaptive_apex.governance import adopt_authority as AA
    brow = AA.record_build(live, dest, on=on.isoformat())
    print(f"  build recorded on the release-acts chain: {brow['event']['stamp_digest'][:12]} "
          f"(gate {brow['event']['gate_status']}, row {brow['seq']})")
    rp = g["replay"]
    print(f"  replay: {rp['status']} — changed {sorted(rp.get('changed', {}))} / "
          f"unchanged {len(rp.get('unchanged', []))} / unmeasured {len(rp.get('unmeasured', []))}")
    if g["status"] == "UNRUN" and "suite" not in g:
        print(f"  gate: UNRUN ({g['note']})")
    else:
        s = g["suite"]
        print(f"  gate: {g['status']} — suite in the release: {s['collected']} collected, "
              f"{s['passed']} passed, {s['failed']} failed, {s['skipped']} skipped "
              f"({s['seconds']} s); baseline {g['baseline']}; NEW failures: {new_failures_text(g)}")
        m = g.get("mc_gates") or {}
        print(f"  mc gates: {m.get('status')} — {m.get('selected', 0)} selected for {m.get('changed_modules', 0)} "
              f"changed module(s); FAILING {m.get('failing') or 'none'}; no signal {len(m.get('no_signal', []))}; "
              f"needs args {len(m.get('needs_args', []))}; ungated modules {len(m.get('ungated', []))}")
    if a.inventory:
        return cmd_inventory(argparse.Namespace(release=str(dest), hermetic=None, budget=a.budget, loops=None,
                                                out=None, python=py, no_vendor_key=False))
    return 0 if g["status"] in ("PASS", "UNRUN") else 1


def cmd_verify(a) -> int:
    rel = _resolve(a.release)
    v = R.verify(rel)
    entry, rer = _release_env_reading(rel)
    ebc, ebad = _env_bytecode(rel, entry)
    ok = v.ok and (rer is None or rer.status == "OK") and not ebad
    print(("VERIFIED " if ok else "REFUSED ") + (v.stamp or {}).get("release_id", a.release))
    for r in v.reasons:
        print("  -", r)
    if rer is not None:
        print(f"  release environment {entry['root']}: {rer.status} — {rer.summary()}")
    # F108 / CL-1355 and CL-1243: what the folder's caches would run, and
    # whether the charter checker is still the one the build pinned
    for label, bc in (("bytecode", v.bytecode or {}), ("release environment bytecode", ebc)):
        if bc is not None:
            print(f"  {label}: {bc.get('files', 0)} cached files — "
                  + ", ".join(f"{k} {n}" for k, n in sorted((bc.get('counts') or {}).items()) if n))
    if ebad:
        print("  -", ebad)
    cs, csum = R.charter_reading(rel)
    print(f"  charter: {cs} — {csum}")
    return 0 if ok else 1


#: The gate estate copies `artifacts/` whole except files above this size
#: (measured 2026-10-20: 5,144 files, 4.1 GB, of which three files over 20 MB
#: hold 4.07 GB — the paper decisions log, the raw constituent volume, the
#: regime loop's old calls — and every other file is 0.24 GB). Chosen a priori
#: above every gate-read record seen; a gate that needs a skipped file reads
#: it absent in the copy and its run says so.
ARTIFACT_COPY_CAP = 64 * 1024 * 1024


def _copy_artifacts(live: Path, copy: Path, cap: int = ARTIFACT_COPY_CAP) -> list:
    """`artifacts/` into the copy, files above `cap` skipped and returned."""
    import shutil
    skipped = []
    src_root = live / "artifacts"
    for d, dirs, files in os.walk(src_root):
        rel = Path(d).relative_to(src_root)
        dirs[:] = [x for x in dirs if x not in ("__pycache__",)]
        for f in files:
            sp = Path(d) / f
            try:
                if sp.stat().st_size > cap:
                    skipped.append((rel / f).as_posix())
                    continue
                dp = copy / "artifacts" / rel / f
                dp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(sp, dp)
            except FileNotFoundError:
                # F118 / CL-1452: listed, then renamed or deleted by a live writer (an atomic writer's
                # <name>.<pid>.tmp) before it was copied. Only the source can be missing here: the stat is
                # of the source and the destination folder was made just before copy2. Gone from the source,
                # so gone from the copy. Judged at the failure, never by looking again (a writer under one
                # pid brings the same .tmp name straight back). Every other error propagates as before.
                continue
    return skipped


def _copy_declared(live: Path, copy: Path, *, commit: str) -> tuple:
    """F118 / CL-424 (RULED, ledger addendum 951): carry every live-state file
    the COMMIT's gate-state manifest declares into the estate copy, read
    shared (CL-351) so a publish is never blocked. A declared file live does
    not hold is named, and the gate that needs it then reads STATE."""
    import json
    from adaptive_apex.governance import release_gates as RG
    from adaptive_apex.runtime import durable_replace as DR
    shown = subprocess.run(["git", "-C", str(live), "show", f"{commit}:{RG.GATE_STATE_MANIFEST}"],
                           capture_output=True, text=True, env=_git_env.scrubbed())
    if shown.returncode != 0:
        return [], []
    carried, absent = [], []
    for e in json.loads(shown.stdout)["entries"]:
        src, dst = Path(live) / e["path"], Path(copy) / e["path"]
        if not src.is_file():
            absent.append(e["path"])
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(DR.read_shared_bytes(src))
        carried.append(e["path"])
    return carried, absent


def _hermetic_release(commit: str, on: dt.date, *, with_artifacts: bool = False) -> Path:
    """An estate COPY (the health benchmark's own copier: code, config, the
    stores without the 2.5 GB of intraday bars, never `.env`) and the real
    commit exported beside it, linked to the copy — so ten real loops can run
    one pass each with no second writer on the live stores. `with_artifacts`
    (the release gate's simulation gates, 2026-10-20) copies `artifacts/` too,
    so a gate that rewrites its record in place rewrites the COPY's."""
    from adaptive_apex.health import benchmark as HB
    live = _live()
    full = subprocess.run(["git", "-C", str(live), "rev-parse", "--verify", f"{commit}^{{commit}}"],
                          capture_output=True, text=True, check=True).stdout.strip()
    from adaptive_apex.governance import estate_copies as EC
    # F137 / CL-537: an OWNED folder (owner recorded first), removed by the
    # caller's `EC.collected()` scope, or swept once its owner is dead; a copy
    # that fails half-made is removed here before the failure is raised
    base = EC.make(EC.INVENTORY)
    try:
        copy = base / "estate_copy"
        print(f"  estate copy -> {copy} ...", end="", flush=True)
        t0 = time.monotonic()
        HB.make_estate_copy(str(live), str(copy))
        print(f" {time.monotonic() - t0:.0f} s")
        if with_artifacts:
            skipped = _copy_artifacts(live, copy)
            print(f"  artifacts copied; skipped over the cap: {skipped or 'none'}")
            carried, absent = _copy_declared(live, copy, commit=full)
            print(f"  declared gate state carried: {len(carried)}; absent from live: {absent or 'none'}")
        for rel in R.JUNCTIONS:                   # every junction target must exist in the copy
            (copy / Path(rel)).mkdir(parents=True, exist_ok=True)
        dest = base / "releases" / R.release_id_for(full, on)
        print(f"  export {full[:12]} -> {dest} ...", end="", flush=True)
        t0 = time.monotonic()
        st = R.export(live, full, dest, on=on, link_to=copy)
        print(f" {time.monotonic() - t0:.0f} s, {st['files']} files, {st['tree_check']}")
    except BaseException:
        why = EC.remove(base)
        if why:
            print(f"  half-made estate copy NOT removed: {why}", flush=True)
        raise
    return dest


def cmd_inventory(a) -> int:
    """F137 / CL-537: a `--hermetic` run's estate copy is removed when the
    inventory ends; the record and the raw logs are written under the LIVE
    root, never inside the copy."""
    from adaptive_apex.governance import estate_copies as EC
    with EC.collected():
        return _inventory(a)


def _inventory(a) -> int:
    from adaptive_apex.governance import path_inventory as PI
    hermetic = bool(getattr(a, "hermetic", None))
    adopted, asked = None, None
    if hermetic:
        rel = _hermetic_release(a.hermetic, dt.date.today())
    else:
        rel = _resolve(a.release)
        # F119 / CL-960 (ARCH-06 §28.A(iii), F109): only the ADOPTED current release runs against the
        # live stores. Any other release - a fresh build, a candidate, a NO-GO - runs its one pass on
        # an estate copy of its OWN stamped commit, never on the live root (r20261119-784e31a wrote a
        # live bg_events run_start and a live probe_runs row this way, 2026-11-20)
        cst = LR.stamp(rel) or {}
        asked = cst.get("release_id") or rel.name
        current = (LR.release_state(_live()) or {}).get("current")
        adopted = bool(current) and cst.get("release_id") == current
        if not adopted:
            if not cst.get("commit"):
                raise SystemExit(f"CL-960: {rel} is not the adopted release ({current}) and its stamp names "
                                 "no commit to run hermetic: refused, nothing ran")
            print(f"  {cst.get('release_id') or rel.name} is NOT the adopted release (current {current}): "
                  "its loops never run against the live stores (ARCH-06 §28.A(iii), CL-960); "
                  f"running HERMETIC on its own commit {str(cst['commit'])[:12]}")
            hermetic = True
            rel = _hermetic_release(cst["commit"], dt.date.today())
    st = LR.stamp(rel) or {}
    live = Path(st["live_root"])
    env = {}
    if not a.no_vendor_key:
        # the copy carries no `.env` (never copied); the vendor key travels in
        # the child's ENVIRONMENT only, so the fetch paths run as they do live
        from adaptive_apex import secret_env as SE
        k = SE.get("EODHD_API_KEY")
        if k:
            env["EODHD_API_KEY"] = k
    # the loop table is the RELEASE's own `scripts/daemon_manager.py`, read
    # from its source so this tool never imports a release's module
    loops = _loops_of(rel)
    names = [n.strip() for n in a.loops.split(",")] if a.loops else list(loops)
    record_root = _live() if hermetic else live
    today = dt.date.today().isoformat()
    stamp_name = st.get("release_id", rel.name) + ("-hermetic" if hermetic else "")
    # the raw event lines and loop logs are a LOG under the live health folder
    # (class L, out of git); the summary is a write-once RECORD under
    # artifacts/, through gate_report so an existing record is never overwritten
    run_tag = dt.datetime.now().strftime("%H%M%S")        # recorded only, never compared
    out_dir = Path(a.out) if a.out else record_root / RAW_DIR / stamp_name / f"{today}T{run_tag}"
    out_dir.mkdir(parents=True, exist_ok=True)
    record_path = record_root / INVENTORY_RECORD_DIR / stamp_name / f"{today}T{run_tag}.json"
    results = []
    for n in names:
        argv, _log = loops[n]
        argv = [today if x == "LAUNCH_DATE" else x for x in argv]
        # ONE pass, never the standing loop: drop --continuous and its interval;
        # a loop whose one-shot form asks nothing by default gets its asks
        one = list(ONE_PASS_EXTRA.get(n, ()))
        skip = False
        for x in argv[1:]:
            if skip:
                skip = False
                continue
            if x == "--continuous":
                continue
            if x == "--interval-seconds":
                skip = True
                continue
            one.append(x)
        print(f"  {n:16s} {argv[0]} {' '.join(one)} (budget {a.budget}s) ...", end="", flush=True)
        r = PI.run_loop_inventory(n, argv[0], one, release_root=str(rel), live_root=str(live),
                                  junctions=list((st.get("junctions") or {}).keys()),
                                  out_dir=str(out_dir), budget_seconds=a.budget, python=a.python,
                                  env=env)
        c = r.to_json()["counts"]
        print(f" {r.ended}; inside {c['INSIDE_RELEASE']}, writes-into-release {c['INSIDE_WRITE']}, "
              f"junction {c['JUNCTION']}, live-direct {c['LIVE_DIRECT']}, git {c['GIT']}, outside {c['OUTSIDE']}")
        results.append(r)
    verdict = PI.condition_holds(results)
    record = {"release_id": st.get("release_id"), "commit": st.get("commit"), "on": today,
              "budget_seconds": a.budget, "hermetic": hermetic, "adopted": adopted, "asked_for": asked, "release_root": str(rel),
              "live_root": str(live), "env_carried": sorted(env),
              "condition": verdict, "loops": [r.to_json() for r in results]}
    from adaptive_apex.governance import gate_report
    written = gate_report.write_record(json.dumps(record, indent=1, sort_keys=True), record_path)
    # CL-960: the line a reviewer relays says WHERE the loops ran, not only the record's flag
    where = ("on an estate copy (hermetic)" if hermetic
             else f"against the LIVE stores (the adopted release {st.get('release_id')})")
    print(f"CONDITION {'HOLDS' if verdict['holds'] else 'DOES NOT HOLD'} {where}: "
          f"writes into the release {verdict['inside_writes'] or 'none'}; "
          f"git subprocesses {list(verdict['git_subprocesses']) or 'none'}; "
          f"live-direct reads in {list(verdict['live_direct']) or 'none'}; never ran {verdict['never_ran'] or 'none'}")
    print(f"record: {written}   (raw events and logs: {out_dir})")
    return 0 if verdict["holds"] else 1


def _loops_of(rel: Path) -> dict:
    """`LOOPS` from the release's manager, read by executing only that
    assignment (the table is literals), never importing the module."""
    import ast
    src = (rel / "scripts" / "daemon_manager.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    ns = {"LAUNCH_DATE": "LAUNCH_DATE"}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "LOOPS" for t in node.targets):
            ns["LOOPS"] = eval(compile(ast.Expression(node.value), "<LOOPS>", "eval"), {}, ns)
    return ns["LOOPS"]


def cmd_adopt(a) -> int:
    live = _live()
    rel = _resolve(a.release)
    st = LR.stamp(rel) or {}
    # F109 (CL-367) compensations 1 and 2, before anything else is read from
    # the stamp: the authority and the stamp's digest against its build record.
    # --interim bypasses NEITHER.
    from adaptive_apex.governance import adopt_authority as AA
    chk = AA.check_adopt(live, rel, a.by, git_root=st.get("git_root") or live)
    au = chk.authority
    print(f"  authority: {au.token} reads {au.status}"
          + (f" — addendum {au.addendum}, \"{au.quote[:60]}\", bound by {au.bound_by}" if au.ok else ""))
    if not chk.ok:
        raise SystemExit(f"{st.get('release_id')}: not adopted —\n  - " + "\n  - ".join(chk.reasons))
    print(f"  stamp digest {str(chk.stamp_digest)[:12]} agrees with its build record {chk.build_receipt}")
    g = (st.get("gate") or {}).get("status")
    if g != "PASS" and not a.interim:
        raise SystemExit(f"{st.get('release_id')}: gate reads {g}; adopt it only with --interim, "
                         f"which names the act as one taken without ruling 1's gate")
    # F108 (CL-379): the gate measured the environment the stamp records; an
    # interpreter or a LOCKED package that has moved since makes the gate's
    # verdict one about another environment — refused like a gate that did
    # not pass (R-CL365-1's rule: a plain adopt refuses, `--interim` names
    # the act). Drift outside the lock is printed and does not refuse.
    er = R.environment_reading(rel)
    env_bad = _env_refuses(er)
    print(f"  environment: {er.status} — {er.summary()}")
    # F112 / CL-385 part B: the release's own environment, every hashed file
    # re-read against what the build cloned — an edit inside an installed
    # file at an unchanged version is refused here, where F108 cannot see it
    entry, rer = _release_env_reading(rel)
    if entry is None:
        print("  release environment: none on the stamp (the loops run on the shared interpreter)")
    else:
        print(f"  release environment: {rer.status} — {rer.summary()}")
        if rer.status != "OK":
            env_bad = "; ".join(x for x in (env_bad, f"release environment {rer.status}: {rer.summary()}") if x)
        _, ebad = _env_bytecode(rel, entry)
        env_bad = "; ".join(x for x in (env_bad, ebad) if x)
    # F108 / CL-1243: a checker moved since the build blocks every emit the
    # moment the loops restart; a plain adopt refuses it like a moved package
    cbad = _charter_refuses(rel)
    env_bad = "; ".join(x for x in (env_bad, cbad) if x)
    if env_bad and not a.interim:
        raise SystemExit(f"{st.get('release_id')}: environment reads {er.status} "
                         f"({env_bad}); adopt it only with --interim, which names the act "
                         f"as one taken on an environment the gate did not measure")
    on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    why = (a.why or "") + (" [INTERIM: gate %s]" % g if g != "PASS" else "")
    if env_bad:
        why += f" [INTERIM: environment {er.status}: {env_bad}]"
    state = R.adopt(live, rel, on=on, by=a.by, why=why, authority=au.to_json(), session=a.session)
    print(f"CURRENT: {state['current']} (previous {state['previous']}); "
          f"state {live / LR.STATE_REL}; link {LR.releases_dir(live) / LR.CURRENT_LINK}")
    # ruling 3: a strategy whose decisions this release changes has its
    # window restarted from today; every other window carries on
    from adaptive_apex.testing import window_restart as WR
    rp = (st.get("gate") or {}).get("replay") or {}
    changed = rp.get("changed") or {}
    for sid, reading in sorted(changed.items()):
        row = WR.restart(live, sid, on=on.isoformat(), release=st["release_id"],
                         reason=f"replay against {rp.get('against')}: {reading.get('bars_differing')} of "
                                f"{reading.get('bars_compared')} bars differ (leg {reading.get('leg')})",
                         replay=reading)
        print(f"  window RESTARTED: {sid} from {row['from_date']} ({row['reason']})")
    print(f"  windows carrying on: {len(rp.get('unchanged', []))}; unmeasured: {rp.get('unmeasured', [])}; "
          f"replay status {rp.get('status', 'NONE')}")
    print("the manager inside the release replaces the loops at its next `ensure`; every other root stands down")
    return 0


def cmd_rollback(a) -> int:
    """Break-glass (R-F109-1, provisional): the authority is read and
    recorded, never required; one that does not read AUTHORISED is named by
    the nightly. The previous release's stamp is checked against its build
    record and the result printed, never refused."""
    from adaptive_apex.governance import adopt_authority as AA
    live = _live()
    on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    prev = LR.release_state(live).get("previous")
    au = None
    if prev:
        pst = LR.stamp(LR.releases_dir(live) / prev) or {}
        from adaptive_apex.alerts import rulings as RL
        au = AA.resolve(a.by, ledger_text=AA.committed_ledger(pst.get("git_root") or live),
                        release_id=prev, commit=pst.get("commit") or "", tickets=RL.tickets(str(live)))
        print(f"  authority: {au.token!r} reads {au.status}"
              + ("" if au.ok else f" — recorded; HC.release.authority will name it ({au.reason})"))
        rows, _post = AA.read_acts(live)
        b = AA.build_record(rows, prev)
        same = b is not None and b["event"].get("stamp_digest") == AA.stamp_digest(pst)
        print(f"  {prev}'s stamp " + ("agrees with its build record" if same else
                                     "has NO matching build record (built before F109, or edited) — rolled back regardless"))
    state = R.rollback(live, on=on, by=a.by, why=a.why, authority=au.to_json() if au else None,
                       session=a.session)
    print(f"CURRENT: {state['current']} (previous {state['previous']})")
    if state["history"][-1].get("chain_error"):
        print(f"  !! the act is NOT on the release-acts chain: {state['history'][-1]['chain_error']}")
    return 0


def cmd_genesis(a) -> int:
    from adaptive_apex.governance import adopt_authority as AA
    live = _live()
    on = dt.date.fromisoformat(a.on) if a.on else dt.date.today()
    row = AA.record_genesis(live, on=on.isoformat())
    ev = row["event"]
    print(f"GENESIS on {AA.acts_path(live)}: history of {ev['history_len']} act(s) frozen at "
          f"{ev['history_digest'][:12]}; {len(ev['stamps'])} release stamp(s) attested")
    return 0


def cmd_list(a) -> int:
    live = _live()
    state = LR.release_state(live)
    print(f"live tree: {live}\nreleases:  {LR.releases_dir(live)}\ncurrent:   {state.get('current')}  previous: {state.get('previous')}")
    for name, s in R.list_releases(live):
        g = (s.get("gate") or {}).get("status", "?")
        print(f"  {name:22s} commit {s['commit'][:8]} exported {s['exported_on']} files {s['files']:5d} gate {g}"
              + ("  <-- CURRENT" if name == state.get("current") else ""))
    cur = state.get("current")
    if cur:
        # F108: only the current release is asked (one interpreter probe)
        er = R.environment_reading(LR.releases_dir(live) / cur)
        print(f"environment of {cur}: {er.status} — {er.summary()}")
    return 0


def main(argv=None) -> int:
    # F118 / CL-535: never a silent file for hours. Only a real text stream has
    # `reconfigure`: a caller that captures `main` into a StringIO (the F109 gate,
    # scripts/mc_f109_adopt_authority.py) crashed here (F118, 2026-11-09).
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    if callable(getattr(sys.stdout, "reconfigure", None)):
        sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--commit", default="HEAD"); b.add_argument("--on")
    b.add_argument("--no-suite", action="store_true"); b.add_argument("--inventory", action="store_true")
    b.add_argument("--no-replay", action="store_true")
    b.add_argument("--no-mc-gates", action="store_true")
    b.add_argument("--unpromoted", action="store_true",
                   help="export a commit the live-ready line did not promote (ARCH-06 §28.A); recorded on the stamp")
    b.add_argument("--budget", type=float, default=180.0); b.add_argument("--python", default=sys.executable)
    b.add_argument("--shared-interpreter", action="store_true",
                   help="build no release environment; the loops run on the shared interpreter (recorded)")
    b.set_defaults(fn=cmd_build)
    v = sub.add_parser("verify"); v.add_argument("release"); v.set_defaults(fn=cmd_verify)
    i = sub.add_parser("inventory"); i.add_argument("release", nargs="?")
    i.add_argument("--hermetic", metavar="COMMIT", help="build an estate copy and export COMMIT beside it, then run")
    i.add_argument("--budget", type=float, default=180.0)
    i.add_argument("--loops"); i.add_argument("--out"); i.add_argument("--python", default=sys.executable)
    i.add_argument("--no-vendor-key", action="store_true")
    i.set_defaults(fn=cmd_inventory)
    ad = sub.add_parser("adopt"); ad.add_argument("release")
    ad.add_argument("--by", required=True, help="the AUTHORITY: ADD-N, a ruling id, or RT-n")
    ad.add_argument("--session", required=True, help="who is acting (recorded; not an authority)")
    ad.add_argument("--why"); ad.add_argument("--on"); ad.add_argument("--interim", action="store_true")
    ad.set_defaults(fn=cmd_adopt)
    rb = sub.add_parser("rollback"); rb.add_argument("--by", required=True); rb.add_argument("--why", required=True)
    rb.add_argument("--session"); rb.add_argument("--on"); rb.set_defaults(fn=cmd_rollback)
    gn = sub.add_parser("genesis"); gn.add_argument("--on"); gn.set_defaults(fn=cmd_genesis)
    for name in ("list", "status"):
        sub.add_parser(name).set_defaults(fn=cmd_list)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
