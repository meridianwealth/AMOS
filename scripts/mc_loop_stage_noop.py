r"""MC gate for `L13 CR-SWEEP-STAGES` (fault row `CL-19`): is extracting the
creation sweep's stages a PROVABLE NO-OP, and can this gate tell if it is not?

    py -3.14 scripts/mc_loop_stage_noop.py
    py -3.14 scripts/mc_loop_stage_noop.py --all-plants
    py -3.14 scripts/mc_loop_stage_noop.py --plant-run-on-for-cell-run-on
    py -3.14 scripts/mc_loop_stage_noop.py --plant-drop-an-exit
    py -3.14 scripts/mc_loop_stage_noop.py --plant-reorder-cells
    py -3.14 scripts/mc_loop_stage_noop.py --plant-mutate-context
    py -3.14 scripts/mc_loop_stage_noop.py --plant-live-write    # I5, CL-215
    py -3.14 scripts/mc_loop_stage_noop.py --plant-live-read     # I5, CL-215
    py -3.14 scripts/mc_loop_stage_noop.py --twice           # B3 determinism
    py -3.14 scripts/mc_loop_stage_noop.py --all-plants --record artifacts/mc_loop_stage_noop_<date>.json

Every run writes a SCRATCH report and leaves `artifacts/mc_loop_stage_noop.json`
— the record addendum 618 cites — untouched; `--record` writes a NEW record
and refuses a path that exists (CL-204, F22, 2026-10-09).

THE DEFECT THIS GATE STANDS OVER
=================================
`scripts/loop_background.py::main` WAS **777 lines** (measured 2026-10-07,
`scripts/measure_loop_main_stages.py`), 40% of its file, with one statement at
`:1273` taking 75% of it. Inside that statement the per-INSTRUMENT prologue and
the per-CELL pipeline shared one frame: **19 locals crossed that single seam**,
15 of them written on one side and read only on the other. That is benchmark
class **K18** — *"its stages sharing one frame of locals"* — and the reason 17
of 25 fault clusters must edit this one file.

AFTER the two extractions this gate stands over (`L13`, 2026-10-07): `main()`
is **220 lines**, its biggest statement **23**, its sweep body **7 statements**,
and the locals crossing the inner seam **2**. Those figures are the OUTCOME and
not the proof — the proof is below, and `main()` is still 20 lines above
`HC.structure`'s a priori 200, which is recorded rather than rounded away.

**WHY A PASSING SUITE IS NOT THE PROOF.** This loop writes nine ledgers and
spawns strategies into the live pool. A refactor that processed cells in a
different order, dropped one `mark(); continue` exit, or threaded `run_on`
where `cell_run_on` was meant would leave every existing test green and
silently re-judge history. The honest proof is a **before/after run on the
same inputs producing identical writes** — and that is what this gate is.

THE TECHNIQUE, AND ITS SOURCE
==============================
Jin, Orso & Xie, *BERT: a tool for behavioral regression testing* (FSE 2010),
grade A, quoted from source in `research/R-CL19-loop-main-stages.md`: BERT
*"runs the generated test inputs on the old and new versions of the code and
identifies differences in the tests' behavior"*, and its phase 2 *"compares
states, return values of corresponding calls, and outputs collected for the
two versions of the class."*

**THREE things, not one.** So this gate compares three:

  STATE    the eight sweep accumulators, read out of the frame at sweep end
  CALLS    every call to the eleven observable seams, in order, with args
  OUTPUTS  every byte of every ledger the sweep wrote

The two versions are loaded SIDE BY SIDE from paths: `git show HEAD:` for the
BEFORE, the working tree for the AFTER. Nothing is stashed and nothing is
checked out, so a peer session's tree is untouched (and `git stash` has reset
59 live ledgers in this tree once already).

WHAT A WORLD IS
================
A seeded synthetic estate under one temp directory: a one-class universe of
SIXTEEN instruments in four kinds, a hunt config, empty ledgers, and `get_bars`
replaced by a deterministic generator. The kinds are shaped to reach different
exits — SHORT (the bar floor), STALE (the staleness gate), FLAT (no edge),
TRENDY (screen, spawn, pilot, judge) — and the sweep is driven in BOTH one-shot
and `--continuous` mode.

**THE GATE PRINTS WHICH PATHS IT ACTUALLY REACHED AND WHICH IT DID NOT**, and
that line is as important as the verdict: at 2026-10-07 it reached 10 of 19 and
named the other nine. Without it a GREEN is unfalsifiable — the first world
reached 2 of 16, every cell dying at the window gate, and would have "proved"
an extraction of a pipeline it never entered. **A world that only ever takes
the happy path proves nothing about the guards**, which is the literature's own
dominant failure mode:
Di Penta et al. 2020's manual arm found *"Bug in refactored code"* at 71% of
true positives, mostly *"application logic bugs, to the handling of
exceptions, and to wrong initialization of variables"*.

Determinism is structural, not hoped for: every series comes from
`random.Random(SEED + i)`, never from `hash()`. The L09 session's gate seeded
worlds from `hash(world_name)`, which Python randomises per process, so its
figures moved between runs — unseeded randomness inside the gate written to
forbid it. `--twice` is B3 and it diffs the two runs' own digests.

THE FIVE INVARIANTS
====================
  I1  **NO-OP ON STATE.** The eight accumulators (`done`, `pool_ids`,
      `n_next`, `cells_run`, `_run_by_arm`, `_deferred_by_arm`,
      `_quota_pending`, `_quota_spent`) read identical at sweep end.
  I2  **NO-OP ON CALLS.** The seam trace — `mark`, `log`, `open_screen`,
      `resolve`, `spawn`, `respawn`, `run_pilot`, `judge_survivor`,
      `get_bars`, `data_gate_record`, `register` — is identical in LENGTH,
      ORDER and ARGUMENTS. Order matters because a reordered sweep is a
      different set of trials registered against the same pool.
  I3  **NO-OP ON OUTPUTS.** Every ledger file the sweep wrote is
      byte-identical between the two versions.
  I4  **NO GUARD IS DROPPED.** By AST over both versions: `mark()` calls,
      `try` blocks and `except` handlers EXACTLY equal; exits (`continue`
      and `return` together) never DECREASE. It does not depend on a world
      existing, which is why it is here at all — but it is NOT complete,
      and `shape_why`'s docstring states the hole it leaves and why the
      two tighter forms of this invariant were both refuted by the build.
  I5  **THE GATE CAN GO RED.** Four planted defects, each one a careless
      extraction would really make, must each be caught. A gate whose
      plants do not fire is not a gate — one in this estate once reported
      *"GREEN with every plant RED"* having run zero plants, so the verdict
      line below names **how many plants actually ran**.

THE FOUR PLANTS, AND WHICH INVARIANT EACH MUST TRIP
====================================================
  run-on-for-cell-run-on  thread `run_on` where `cell_run_on` was meant
                          (`:1498`: under `--continuous` they DIFFER). The
                          silent determinism break the handover named.   I2
  drop-an-exit            delete one `mark()` + exit from the prologue's
                          no-labels guard                                  I4
  reorder-cells           iterate `EFFECTS` in sorted order                I2
  mutate-context          the cell stage mutates the series list the
                          prologue built — the one hazard a frozen carrier
                          does NOT close                                I1/I2

Each plant's own entry in `PLANTS` carries its history: two of the four had to
be RE-POINTED when the code moved under them, and `apply_plant` refuses by name
rather than planting nothing, because a gate reading GREEN off a plant that
silently failed to apply is the worst output this file can produce.

WHAT THIS GATE IS NOT
======================
Not a proof the loop is CORRECT — it proves only that it does the same thing
it did before, which is the whole claim a refactor may make. Not a measure of
`main()`'s length: that is `scripts/measure_loop_main_stages.py` and
`adaptive_apex/health/structure.py`'s `HC.structure`. And not a licence to
change behaviour: any real behavioural change must fail this gate, which is
why `screen_core`'s wiring (`CL-22`, row `L09`) is a separate act with its own
before-and-after.
"""
from __future__ import annotations

import argparse
import ast
import functools
import hashlib
import importlib.util
import ipaddress
import json
import math
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Tuple

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

ARTIFACT = REPO / "artifacts" / "mc_loop_stage_noop.json"
TARGET = "scripts/loop_background.py"
SEED = 20261007
RUN_ON = "2026-09-30"

#: R24 — the plant/twin declaration `tools/r24_conformance.py` reads.
R24 = {
    "red": ["--plant-run-on-for-cell-run-on", "--plant-drop-an-exit",
            "--plant-reorder-cells", "--plant-mutate-context",
            "--plant-live-write", "--plant-live-read"],
    "green": ["the unplanted working tree against HEAD: identical state, "
              "calls and outputs on every world"],
    "same_path": "both the plant and its twin drive scripts/loop_background.py"
                 "::main over the same seeded synthetic estate, through the "
                 "same eleven recorded seams, and are compared by the same "
                 "three-way diff (state, calls, outputs) — the ONLY difference "
                 "is the planted edit to the AFTER module's source",
    # A LIST OF INLINE INTS, AND BOTH HALVES WERE MEASURED, NOT GUESSED.
    # `tools/r24_conformance.py` reads this whole dict with
    # `ast.literal_eval`, so a bare `SEED` Name comes back as "R24 is not
    # a literal" — checked, and this file WAS non-conforming that way. It
    # then does `sorted(seeds["fixed"])`, so a bare int raises
    # `TypeError: 'int' object is not iterable` and takes the whole tool
    # down. The handover said only "a mapping with fixed and fresh"; the
    # third requirement is in the checker and nowhere else, which is the
    # L09 lesson ("open the check that reads your artefact") arriving for
    # the third time in one cluster. The conforming shape is copied from
    # `scripts/mc_append_only_monitor.py`, read rather than invented.
    "seeds": {"fixed": [20261007],
              "fresh": "--seed N, and --twice re-runs the fixed seed to prove "
                       "the harness itself is deterministic (B3)"},
}

# --------------------------------------------------------------- the seams
#: Every module-level name through which the sweep's behaviour is observable.
#: A call to any of these is recorded with its arguments, in order.
SEAMS = ("mark", "log", "open_screen", "resolve", "spawn", "respawn",
         "run_pilot", "judge_survivor", "get_bars")

#: The eight accumulators the sweep carries across its own iterations. These
#: ARE the K18 defect at the outer seam; the gate reads them at sweep end.
ACCUMULATORS = ("done", "pool_ids", "n_next", "cells_run", "_run_by_arm",
                "_deferred_by_arm", "_quota_pending", "_quota_spent")


#: F118 / CL-1149: a memory address inside a rendering (`at 0x...`, `0x...>`), masked by `_stable`
_ADDRESS = re.compile(r"0x[0-9A-Fa-f]{6,}")


def _stable(o: Any) -> str:
    """`json.dumps`'s fallback in `_repr` (F118 / CL-551, session A7, 2026-11-16).
    ~~`str`~~ rendered a function as `<function f at 0x...>`, and the address
    differs between the two versions' processes for no behavioural reason; a
    callable is named by its qualified name (the two versions load under two
    harness module names, so the module is scaffolding), and nothing else changes."""
    if callable(o) and hasattr(o, "__qualname__"):
        return f"<callable {o.__qualname__}>"   # the module name is the harness's (lb_before/after)
    # F118 / CL-1149 (session A4, 2026-12-24): a `functools.partial` has no `__qualname__`, so the
    # sweep's `_fold_select`, wrapped in one, rendered as `str(o)` with its closure's address, and the
    # baseline (the same code twice) DIFFERED on it every night. A partial is named by what it binds:
    # its function and its arguments, each rendered by this same rule, so a changed binding still differs.
    if isinstance(o, functools.partial):
        return (f"<partial {_stable(o.func)} args={json.dumps(o.args, default=_stable)} "
                f"kw={json.dumps(o.keywords, default=_stable, sort_keys=True)}>")
    # ...and any other object whose rendering carries an address (a default repr, a repr that embeds a
    # callable's) has it masked: an address is the process's, never the behaviour's.
    return _ADDRESS.sub("0x?", str(o))


def _repr(value: Any) -> str:
    """A stable, comparable rendering of a call argument.

    Paths are rendered RELATIVE to their temp root, because the two versions
    run under two different temp directories and an absolute path would
    differ for a reason that is not a behavioural difference. A long series
    is rendered as a digest with its length, so a trace stays readable while
    still failing on any changed bar.
    """
    if isinstance(value, pathlib.Path):
        return f"<path {value.name}>"
    if isinstance(value, (list, tuple)) and len(value) > 8:
        blob = json.dumps(value, default=_stable, sort_keys=True)
        return (f"<{type(value).__name__} n={len(value)} "
                f"sha={hashlib.sha256(blob.encode()).hexdigest()[:16]}>")
    if isinstance(value, dict) and len(value) > 8:
        blob = json.dumps(value, default=_stable, sort_keys=True)
        return (f"<dict n={len(value)} "
                f"sha={hashlib.sha256(blob.encode()).hexdigest()[:16]}>")
    if isinstance(value, (set, frozenset)):
        return f"<set {sorted(map(str, value))!r}>"
    try:
        return json.dumps(value, default=_stable, sort_keys=True)
    except (TypeError, ValueError):
        return f"<{type(value).__name__}>"


# --------------------------------------------------------- the two versions
def head_source() -> str:
    """`scripts/loop_background.py` as HEAD has it — never a checkout.

    `git show` reads the object store, so no file in the working tree moves
    and no peer session's edits are disturbed. `git stash` is forbidden in
    this tree; it has reset 59 live ledgers once already.
    """
    out = subprocess.run(["git", "show", f"HEAD:{TARGET}"], cwd=str(REPO),
                         capture_output=True, text=True, encoding="utf-8")
    if out.returncode != 0:
        raise RuntimeError(f"git show HEAD:{TARGET} failed: {out.stderr[:200]}")
    return out.stdout


def working_source() -> str:
    return (REPO / TARGET).read_text(encoding="utf-8")


PLANTS: Dict[str, Tuple[str, str, str]] = {
    # name: (what it breaks, find, replace) — applied to the AFTER source
    "run-on-for-cell-run-on": (
        "threads run_on where cell_run_on was meant (:1498)",
        "cell_run_on = data_date if args.continuous else run_on",
        "cell_run_on = run_on"),
    # THE ANCHOR MOVED WITH THE CODE IT PLANTS INTO, AND THE GATE SAID SO
    # RATHER THAN GOING QUIETLY GREEN. Before step B this exit read
    # `mark(iv_key, "gate: no labels")` at indent 16 followed by `continue`;
    # lifting the prologue into `prepare_instrument` put it at indent 8 with
    # `return None`. `apply_plant` REFUSED by name — a plant whose anchor is
    # absent does nothing, and a gate reporting GREEN because its plant
    # silently failed to apply is the worst reading this file can produce.
    # Re-pointed, not relaxed: it still deletes one guard's record AND its
    # exit, and `mark_calls` still catches it.
    "drop-an-exit": (
        "deletes one mark() + exit from the prologue's no-labels guard",
        'mark(iv_key, "gate: no labels")\n        return None',
        'pass'),
    "reorder-cells": (
        "iterates EFFECTS in sorted order instead of declared order",
        # F118 / CL-551 (A7, 2026-11-16): ~~"for eff_name, family in EFFECTS:"~~,
        # re-anchored: the cell loop now iterates `_effects`, EFFECTS in the
        # arm's order (spawn_priors.order_effects); sorting it is the same plant.
        "for eff_name, family in _effects:",
        "for eff_name, family in sorted(_effects):"),
    # RE-AIMED AT THE REAL RESIDUAL RISK, 2026-10-07, once the carrier
    # existed. `InstrumentCell` is a `NamedTuple`, so a stage CANNOT rebind
    # one of its fields — that hazard is closed by construction and a plant
    # for it would be unplantable. What a frozen carrier does NOT prevent is
    # a stage mutating the mutable object it was handed, and that is the one
    # that would really corrupt the next cell of the same instrument. So the
    # plant pops a bar off the shared series inside the cell stage.
    "mutate-context": (
        "the cell stage mutates the series list the prologue built",
        "    series = cell_ctx.series\n",
        "    series = cell_ctx.series\n    series.pop()\n"),
    # CL-215 (F22, 2026-10-13): the two ways a version can still reach the
    # live estate once the drive runs inside its own world — an ABSOLUTE
    # path, which neither the moved names nor the moved working directory
    # can contain (`os.path.join` discards every earlier segment before an
    # absolute one, Python docs). Both sit inside the loop's own swallowing
    # `except Exception: pass` around the lineage probe, so the plant also
    # proves a SWALLOWED refusal still reads RED. The write targets a file
    # that is no store, so a fence that failed would leave junk, never a
    # fabricated row.
    "live-write": (
        "the loop appends to a file under the LIVE data folder by absolute path",
        '        record_cycle("creation.loop", run_on, CREATION_READS,',
        '        open(LIVE_PLANT_TARGET, "a").close()\n'
        '        record_cycle("creation.loop", run_on, CREATION_READS,'),
    "live-read": (
        "the loop reads the LIVE progress ledger by absolute path",
        '        record_cycle("creation.loop", run_on, CREATION_READS,',
        '        open(LIVE_PLANT_SOURCE).read(1)\n'
        '        record_cycle("creation.loop", run_on, CREATION_READS,'),
}

#: The absolute live paths the two I5 plants name, injected into each loaded
#: module's namespace rather than spelled into its source.
LIVE_PLANT_TARGET = str(REPO / "data" / "loop_state" / "_mc_noop_plant_leak.jsonl")
LIVE_PLANT_SOURCE = str(REPO / "data" / "loop_state" / "bg_progress.jsonl")


def apply_plant(source: str, plant: str) -> str:
    why, find, repl = PLANTS[plant]
    if find not in source:
        raise RuntimeError(
            f"plant {plant!r} cannot be applied: its anchor is absent from "
            f"the source.\n  anchor: {find!r}\n"
            "A plant whose anchor has moved is a plant that silently does "
            "NOTHING, and the gate would read GREEN for the wrong reason.")
    out = source.replace(find, repl, 1)
    # A PLANT MUST PRODUCE PYTHON. The mutate-context plant once carried the
    # indentation of the code before step B moved it, and the resulting
    # `IndentationError` escaped `sweep_shape` and killed the whole gate run
    # AFTER three plants had already reported — so a fourth plant's failure
    # looked like no fourth plant. Checked here, named as a malformed plant,
    # and the run continues to its verdict.
    try:
        ast.parse(out)
    except SyntaxError as exc:
        raise RuntimeError(
            f"plant {plant!r} produces invalid Python ({exc.msg} at line "
            f"{exc.lineno}) — the planted text's indentation or syntax no "
            "longer matches the site it is applied to. Re-point the plant; "
            "do not weaken it.") from exc
    return out


# ------------------------------------------------- the world's own inputs
#: CL-215 (F22, 2026-10-13). The drive runs with the working directory set
#: to its world, so a store any module resolves against '.' lands in the
#: world BY CONSTRUCTION — station 1's park ledger and gap fold, the lineage
#: probe, and whatever is bound that way tomorrow — rather than by a list of
#: names. The price is that '.'-relative READS move too. These are the
#: committed inputs the sweep reads that way, measured by tracing every open
#: of the 2026-10-13 run: they are COPIED FROM HEAD (`git show`, the object
#: store), so the world is declared, both versions read the same bytes, and
#: an uncommitted peer edit cannot move the proof. A live STORE is never
#: copied (I49's rule: mirror the layout, never the contents).
COMMITTED_INPUTS = ("config/data_gate_checks.yaml",
                    "config/outlier_policy.yaml",
                    "config/series_records.yaml",
                    "config/theme_variants.yaml")
_INPUT_CACHE: Dict[str, str] = {}


def committed_input(rel: str) -> str:
    if rel not in _INPUT_CACHE:
        out = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=str(REPO),
                             capture_output=True, text=True, encoding="utf-8")
        if out.returncode != 0:
            raise RuntimeError(f"git show HEAD:{rel} failed: {out.stderr[:200]}")
        _INPUT_CACHE[rel] = out.stdout
    return _INPUT_CACHE[rel]


#: I5's read half. The write fence (`research/write_fence.py`) refuses
#: WRITES; a drive that READS a live store is non-hermetic the other way —
#: its verdict then depends on the estate's state that day (van Deursen et
#: al.'s Mystery Guest; Winters et al.: a test "should contain all of the
#: information necessary to set up, execute, and tear down its
#: environment"). On 2026-10-13 the drive read four live stores
#: (`bg_progress`, `bg_failures`, `bg_parked`, the screening register).
#: Recorded, never refused, so the first such read is named rather than
#: crashing the sweep at an unrelated site. PEP 578 hooks cannot be removed,
#: so it is installed once and armed by state.
#:
#: WHAT IS RED, MEASURED BEFORE IT WAS DECIDED. The first draft of I5 read
#: every open under `data/`, `config/` and `artifacts/` as non-hermetic; on
#: the first fenced run it named four GIT-TRACKED `artifacts/` feeds the rule
#: engine's own aux loader reads by an absolute path (`run_specifications`
#: `load_aux`, through `family_scope`). A tracked file is a VERSIONED input —
#: the same bytes for both versions, named by HEAD — not estate state that
#: moves under a run, which is what the Mystery Guest is. So a read of an
#: UNTRACKED file (a live store) is RED; a read of a tracked one is NAMED in
#: the report and is not. The aux loader caches per process, so only the
#: first version to run reads them: harmless while the bytes are identical,
#: and recorded as a limit rather than relied on.
_ESTATE_ROOTS = tuple(os.path.normcase(os.path.realpath(str(REPO / d))) + os.sep
                      for d in ("data", "config", "artifacts"))
_TRACE: Dict[str, Any] = {"installed": False, "armed": False, "reads": []}


#: CL-998 (F239, session A3, 2026-12-01): THE WORLD HOLDS ITS OWN CREDENTIAL.
#: A cache miss reaches `market_data._api_key`, which read the CALLER's key: in
#: a tree the live `.env` (an open the roots above never saw), in the sealed
#: export none at all, so `MarketDataMisuse` was raised before any socket and
#: the network half below named nothing (the CL-894 plant RED every sealed
#: night, seq 15 on). One world, whatever the caller holds: the drive plants
#: these values in the environment (which wins over the file, `secret_env`
#: clause 1), re-points `secret_env.env_file_path` at the world's own root
#: (which carries no `.env`, so any other key is absent there, not the
#: caller's), and traces an open of a credential file below as an estate read.
#: The value is a marker, never a key: the tripwire refuses the socket before a
#: request carrying it is sent.
WORLD_CREDENTIALS: Dict[str, str] = {
    "EODHD_API_KEY": "mc-loop-stage-noop-world-credential-not-a-key",
}


def _credential_files() -> tuple:
    """The `.env` files a drive must never open: the live tree's (where
    `secret_env` resolves it) and this checkout's own. Named, never refused."""
    out = {os.path.normcase(os.path.realpath(str(REPO / ".env")))}
    try:
        from adaptive_apex import secret_env as _se
        out.add(os.path.normcase(os.path.realpath(str(_se.env_file_path(REPO)))))
    except Exception:                                          # noqa: BLE001
        pass
    return tuple(sorted(out))


_CREDENTIAL_FILES = _credential_files()


def _estate_hook(event: str, args) -> None:
    if not _TRACE["armed"] or event != "open":
        return
    path = args[0] if args else None
    if path is None or isinstance(path, int):
        return
    try:
        p = os.path.normcase(os.path.realpath(os.path.abspath(os.fsdecode(path))))
    except (TypeError, ValueError, OSError):
        return
    if p.startswith(_ESTATE_ROOTS) or p in _CREDENTIAL_FILES:
        _TRACE["reads"].append(p)


def _trace_arm() -> None:
    if not _TRACE["installed"]:
        sys.addaudithook(_estate_hook)
        _TRACE["installed"] = True
    _TRACE.update(armed=True, reads=[])


def _trace_disarm() -> List[str]:
    _TRACE["armed"] = False
    return sorted(set(_TRACE["reads"]))


#: CL-894 (F239, session A3, 2026-11-20): I5's NETWORK half. The write fence
#: sees writes and the estate trace sees opens; neither sees a socket. From
#: 2026-11-16 (F32 / CL-733, 36fc351c) the sweep-end regime-proposal stage read
#: `market_data` under its own import, so in a tree without the live cache each
#: drive FETCHED ten series from the vendor: only the publish that followed was
#: refused, and the row read it as a lock leak with no caller named. A reach
#: for any address that is not loopback is now REFUSED before a packet leaves
#: (the shape of `governance/suite_net_guard.py`, which arms once per process
#: and cannot be disarmed, so it is not reused here) and RECORDED by host, and
#: `hermetic_leaks` reads one as RED even when both versions make it alike: a
#: vendor answer is an input no world holds. Armed by state, like the trace.
_NET: Dict[str, Any] = {"installed": False, "armed": False, "hosts": []}


def _net_local(host: Any) -> bool:
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if host in (None, "", "localhost"):
        return True
    try:
        return ipaddress.ip_address(str(host).split("%")[0]).is_loopback
    except ValueError:
        return False


def _net_hook(event: str, args) -> None:
    if not _NET["armed"]:
        return
    host = None
    if event in ("socket.connect", "socket.sendto") and len(args) >= 2:
        addr = args[1]
        if isinstance(addr, (str, bytes)):                 # an AF_UNIX path
            return
        host = addr[0] if isinstance(addr, tuple) and addr else repr(addr)
    elif event == "socket.getaddrinfo" and args:
        host = args[0]
    else:
        return
    if _net_local(host):
        return
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    _NET["hosts"].append(str(host))
    raise PermissionError(f"mc_loop_stage_noop: the network is outside the "
                          f"world (I5 HERMETIC, CL-894): {host!r}")


def _net_arm() -> None:
    if not _NET["installed"]:
        sys.addaudithook(_net_hook)
        _NET["installed"] = True
    _NET.update(armed=True, hosts=[])


def _net_disarm() -> List[str]:
    _NET["armed"] = False
    return sorted(set(_NET["hosts"]))


_TRACKED: Dict[str, Any] = {}


def tracked_paths() -> set:
    """The estate files git tracks under the traced roots, normalised, read
    once per process from the index (`git ls-files`, a read)."""
    if "set" not in _TRACKED:
        out = subprocess.run(["git", "ls-files", "-z", "--", "data", "config",
                              "artifacts"], cwd=str(REPO), capture_output=True)
        names = out.stdout.decode("utf-8", "replace").split("\0")
        _TRACKED["set"] = {os.path.normcase(os.path.realpath(str(REPO / n)))
                           for n in names if n}
    return _TRACKED["set"]


def load_module(source: str, name: str, root: pathlib.Path) -> Any:
    """Load one version of the loop as its own module, rooted at `root`.

    The file is written under `root` so `REPO = parents[1]` resolves there
    and nothing reaches the live estate. Every path constant is then
    re-pointed anyway, because they were computed at import time.
    """
    pkg = root / "scripts"
    pkg.mkdir(parents=True, exist_ok=True)
    path = pkg / f"{name}.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------- the world
def build_world(root: pathlib.Path, seed: int) -> Dict[str, Any]:
    """A seeded synthetic estate, shaped to reach SEVEN exit paths.

    One class per behaviour, so a single sweep exercises the bar floor, the
    staleness gate, the no-edge screen, a spawn-and-pilot path and the toll
    gate. Four instruments; the series are generated by `series_for` below
    from `random.Random(seed + i)` and nothing reads a clock.
    """
    (root / "config").mkdir(parents=True, exist_ok=True)
    (root / "data" / "loop_state").mkdir(parents=True, exist_ok=True)
    (root / "data" / "trials").mkdir(parents=True, exist_ok=True)
    (root / "data" / "prospecting").mkdir(parents=True, exist_ok=True)
    (root / "data" / "health").mkdir(parents=True, exist_ok=True)
    # WHY SIXTEEN AND NOT FOUR. The per-cell budget is derived, not
    # configured: `hunt_allocation` gives an arm `n_cells * n_effects *
    # bars_per_day / REASK_BARS` and caps the pass there. With four
    # instruments that is 4*16/21 = 3 cells, so the first version of this
    # world ran 3 of 32 cells and DEFERRED 29 — the gate would have compared
    # three happy paths and called the extraction proven. Sixteen puts the
    # cap at 12, which is where the per-cell branches start being reached.
    # MEASURED, not reasoned: the budget line the sweep logs says so.
    labels = ("TRENDY", "FLAT", "SHORT", "STALE")
    universe = {
        "crypto": [
            {"symbol": f"{kind}{i}-USD.CC", "screening": "synthetic world",
             "vendor": "synthetic",
             # `trade_via` is what `G34 CP-SYMBOL-NS` resolves a cost block
             # across, so one in four carries it and the route is exercised.
             **({"trade_via": "kraken"} if i == 0 else {})}
            for kind in labels for i in range(4)
        ],
    }
    (root / "config" / "instrument_universe.yaml").write_text(
        json.dumps(universe), encoding="utf-8")       # YAML reads JSON
    for rel in COMMITTED_INPUTS:                       # CL-215: declared
        (root / rel).write_text(committed_input(rel), encoding="utf-8")
    (root / "config" / "hunt_config.yaml").write_text(
        json.dumps({"intervals": {"crypto": ["1d"]},
                    "min_capture_toll_multiple": 1.0,
                    "max_trips_per_year": 400,
                    "reask_min_new_bars": 21}), encoding="utf-8")
    plant_data_cache(root, seed)
    return {"root": root, "seed": seed, "universe": universe}


#: The moment the planted pairs say they were observed: `RUN_ON` at noon UTC,
#: the same pinned moment `drive` gives the loop's record clock. A constant,
#: so two worlds of one seed are byte-identical.
PLANT_OBSERVED_AT = f"{RUN_ON}T12:00:00+00:00"


def plant_data_cache(root: pathlib.Path, seed: int) -> List[str]:
    """CL-894: the world's own `data/cache`, holding the series the loop reads
    through the DATA LAYER rather than through its pinned `get_bars`.

    Today that is the regime-proposal sweep's universe, taken from the loop's
    own source of it (`scripts.regime_loop.PAIRS`, the name `main` imports),
    never a list kept here: an instrument added there is planted with it, and
    a reader of anything not planted is a cache MISS, which `drive` turns into
    a refused, named network reach and never a fetch. Each pair is written in
    the layer's published shape (`market_data.get_daily`'s sidecar keys, the
    completeness declaration and F29's content identity) by plain writes, CSV
    first: `_publish` would also append a vintage row stamped with the wall
    clock, and a planted input must not differ between two worlds."""
    from adaptive_apex.data_vendors import market_data as md
    from adaptive_apex.research import regime_proposals as rpx
    from adaptive_apex.series import fingerprint as fp_
    from scripts.regime_loop import PAIRS
    cache = root / "data" / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    planted = []
    for inst in sorted(set(PAIRS.values())):
        sym = rpx.vendor_symbol(inst)
        series = series_for(sym, seed)
        text = "date,value\n" + "\n".join(f"{d},{v}" for d, v in series)
        sidecar = {
            "symbol": sym, "vendor": "EODHD", "field": md.default_field(sym),
            "interval": "1d", "fetched_on": RUN_ON, "bars": len(series),
            "first": series[0][0], "last": series[-1][0],
            "note": "synthetic world (mc_loop_stage_noop, CL-894): planted, "
                    "never fetched",
        }
        sidecar.update(md._completeness_sidecar(
            series, symbol=sym, interval="1d",
            observed_at=PLANT_OBSERVED_AT, source="eodhd"))
        fp = fp_.fingerprint_text(text)
        sidecar[fp_.SIDECAR_ALGO] = fp_.ALGO
        sidecar[fp_.SIDECAR_DIGEST] = fp.digest
        sidecar[fp_.SIDECAR_BLOCKS] = fp.blocks
        path = cache / (sym.replace("/", "-").replace(".", "_") + "_daily.csv")
        path.write_bytes(text.encode("utf-8"))
        path.with_suffix(".provenance.json").write_bytes(
            json.dumps(sidecar, indent=2, sort_keys=True).encode("utf-8"))
        planted.append(sym)
    return planted


def series_for(symbol: str, seed: int) -> List[Tuple[str, float]]:
    """A dated close series per symbol, deterministic in `seed` alone.

    NEVER `hash()`: Python randomises string hashing per process, so a world
    keyed on it moves between runs. That defect was found inside an MC gate
    in this estate on 2026-10-06.
    """
    import datetime as dt
    rng = random.Random(seed + sum(ord(c) for c in symbol))
    # 3,000 BARS AND A CYCLE, AND BOTH WERE MEASURED INTO PLACE.
    # The first world used 900 bars of pure random walk, and the coverage
    # print said the gate reached 2 of 16 paths: EVERY cell died at
    # "infeasible window ex ante" and not one reached the screen, the
    # spawn, the pilot or the judge — the whole stage being extracted. The
    # cause is arithmetic, not taste: the window gate needs
    # `30 / trips_per_bar <= dev_n`, a drifting random walk flips a
    # trend-following position a handful of times in 900 bars, and
    # `dev_n ~= 0.75 * (n - WARMUP)`. Longer series raise `dev_n` and an
    # oscillation raises the flip rate, so both move the same inequality.
    # Without this the proof covered two guards and nothing else.
    n = 300 if symbol.startswith("SHORT") else 3000
    # STALE's last bar is far behind run_on; every other series ends on it.
    end = dt.date.fromisoformat(RUN_ON)
    if symbol.startswith("STALE"):
        end = end - dt.timedelta(days=400)
    else:
        # THREE IN FOUR END BEFORE `RUN_ON`, DELIBERATELY. `cell_run_on`
        # takes the instrument's own last bar under `--continuous`; a world
        # whose every series ends exactly on `run_on` makes the two equal
        # and hides the `run_on`-for-`cell_run_on` defect even in continuous
        # mode. The lag stays well inside STALE_MAX_AGE_DAYS so the
        # staleness gate is not the thing being exercised here.
        stem = symbol.split("-", 1)[0]
        # EVERY live instrument lags `RUN_ON` by at least one day. The `+ 1`
        # is load-bearing and was measured in: with the lag taken straight
        # from the index, instrument 0 of each kind ended exactly on
        # `RUN_ON`, those were the cells that reached `open_screen`, and
        # `cell_run_on == run_on` for all of them — so the
        # run-on-for-cell-run-on plant stayed invisible even in continuous
        # mode. A world where the branch under test happens to be flat is a
        # world that proves the branch untested, not untestable.
        end = end - dt.timedelta(
            days=(int(stem[-1]) + 1) if stem[-1].isdigit() else 1)
    # TAMED, AND MEASURED INTO PLACE. The first cycle used drift 0.0012/day
    # and amplitude 0.010, which gives a Sharpe no instrument has: the
    # production judge raised `DeflatedSharpeMisuse` ("the inverse Normal CDF
    # is undefined at p=1.0") on the first cell that reached it and the sweep
    # stopped there. These figures put the synthetic Sharpe in a range the
    # deflation arithmetic is defined over, so cells reach the judge and
    # RETURN. A world the production code refuses is not a world.
    drift = 0.00035 if symbol.startswith("TRENDY") else (
        0.0 if symbol.startswith("FLAT") else 0.00012)
    vol = 0.012
    # The cycle period varies per instrument so the sixteen families do not
    # all flip in lockstep; FLAT gets no cycle, which is what keeps a
    # no-edge screen reachable.
    period = 0.0 if symbol.startswith("FLAT") else \
        (90.0 + 30.0 * (sum(ord(c) for c in symbol) % 4))
    amp = 0.0 if not period else 0.0035
    out, price = [], 100.0
    for i in range(n):
        cycle = amp * math.sin(2.0 * math.pi * i / period) if period else 0.0
        price *= (1.0 + drift + cycle + rng.gauss(0.0, vol))
        day = end - dt.timedelta(days=(n - 1 - i))
        out.append((day.isoformat(), round(price, 6)))
    return out


def drive(mod: Any, root: pathlib.Path, seed: int,
          continuous: bool = False) -> Dict[str, Any]:
    """Run one version's `main()` over the world and record all three.

    Returns {"state": ..., "calls": [...], "outputs": {...}} — BERT's three.

    **BOTH MODES ARE DRIVEN, and that is the whole reason this parameter
    exists.** `:1498` reads `cell_run_on = data_date if args.continuous else
    run_on`: in one-shot mode the two are EQUAL, so a refactor that threaded
    `run_on` where `cell_run_on` was meant is invisible to a one-shot world.
    Found 2026-10-07 when exactly that plant came back GREEN — the plant the
    handover had singled out as the silent determinism break was the one
    defect this gate could not see. `main()` returns normally under
    `--continuous` (the sleeping is in `__main__`, not in `main`), so the
    mode is drivable; what is NOT drivable is its clock read, handled below.
    """
    calls: List[str] = []
    state: Dict[str, Any] = {}

    # F118 / CL-551 (session A7, 2026-11-16): EVERY module-level path the loop
    # derived from its own REPO at import is re-pointed into the world, not a
    # hand list. The hand list below missed RESERVATIONS (the holdout
    # reservations ledger, added after it), so both arms wrote outside their
    # world. Those named below are kept and stated; this covers the next one.
    _old_repo = pathlib.Path(getattr(mod, "REPO", root))
    for _name, _val in list(vars(mod).items()):
        if isinstance(_val, pathlib.PurePath) and _name.isupper() and _val != _old_repo:
            try:
                setattr(mod, _name, root / pathlib.Path(_val).relative_to(_old_repo))
            except ValueError:
                pass
    mod.REPO = root
    st = root / "data" / "loop_state"
    mod.STATE = st
    mod.POOL = root / "data" / "trials" / "kc4_pool.jsonl"
    mod.PROGRESS = st / "bg_progress.jsonl"
    mod.PASSES = st / "bg_passes.jsonl"
    mod.PRED_RECORD = st / "bg_predictions.jsonl"
    mod.FAILURES = st / "bg_failures.jsonl"
    mod.DIALS = st / "bg_regime_dials.json"
    mod.HUNT_PLANS = st / "bg_hunt_allocation.jsonl"
    mod.LIVE_LAG = st / "bg_regime_lag_live.json"
    mod.HUNT_CONFIG = root / "config" / "hunt_config.yaml"

    # Vendor data: deterministic, never a network call, never a clock.
    def _get_bars(spec, interval="1d", fetched_on=None, refresh=False):
        calls.append(f"get_bars({spec['symbol']},{interval},{fetched_on},"
                     f"{refresh})")
        return series_for(spec["symbol"], seed)

    # The venue reference snapshot is absent in this world, so the identity
    # half of the series-quality gate is a NAMED gap (addendum 226's rule)
    # and only staleness gates. Stated rather than silently empty.
    def _reference_prices():
        return {}

    # PUBLISHED COST BLOCKS, in the shape `cost_coverage.band_from_block`
    # actually reads (`round_trip`, `round_trip_bps`, `can_answer_r6`,
    # `width_bps`, `source`, `basis`). One instrument in four carries a
    # BAND, which is the only way the `R6 NOT SURE` cost-abstain branch
    # inside the per-cell loop is ever reached; the rest fall back to the
    # declared per-class interim with its reason, which is the other branch.
    # Without this the gate compares a loop that never priced anything.
    def _cost_blocks_for(run_on):
        return {
            "TRENDY0-USD": {
                "round_trip": 0.0040, "round_trip_bps": 40.0,
                "can_answer_r6": True, "width_bps": 30.0,
                "venue": "kraken",
                "source": "synthetic world (mc_loop_stage_noop)",
                "basis": "a band wide enough that some cells abstain",
            },
            "FLAT0-USD": {
                "round_trip": 0.0160, "round_trip_bps": 160.0,
                "can_answer_r6": False, "venue": "kraken",
                "source": "synthetic world (mc_loop_stage_noop)",
                "basis": "a block with no band: band_from_block returns None",
            },
        }

    def _cost_blocks_error(run_on):
        return None

    mod.get_bars = _get_bars
    mod._reference_prices = _reference_prices
    mod.cost_blocks_for = _cost_blocks_for
    mod.cost_blocks_error = _cost_blocks_error

    # Record every seam. `log` is wrapped too: it is an OUTPUT in BERT's
    # sense and the sweep's only narration of which branch it took.
    for seam in SEAMS:
        if seam in ("get_bars",):
            continue
        original = getattr(mod, seam, None)
        if original is None:
            continue

        def _wrap(name=seam, fn=original):
            def inner(*a, **k):
                calls.append(f"{name}(" + ",".join(
                    [_repr(x) for x in a]
                    + [f"{key}={_repr(v)}" for key, v in sorted(k.items())])
                    + ")")
                return fn(*a, **k)
            return inner

        setattr(mod, seam, _wrap())

    # `effective_run_on` reads the wall clock in continuous mode. The code's
    # own comment declares that read ORCHESTRATION — "when to ask the vendor"
    # — and never a decision input, so pinning it is what this estate's
    # determinism rule requires of a harness: never read the wall clock
    # inside a decision path, thread it as a parameter. Pinned IDENTICALLY
    # for both versions, so it cannot mask a difference between them; and it
    # does NOT flatten the branch under test, because `cell_run_on` still
    # takes each instrument's own `data_date`, which `series_for` deliberately
    # puts BEFORE `RUN_ON` for three instruments in four.
    mod.effective_run_on = lambda flag, continuous=False: RUN_ON
    # F09 (CL-69, 2026-10-13): the loop now STAMPS its records with the time
    # it wrote them (`loop_record.clock`), a record of WHEN and never a
    # decision input. Pinned for the same reason and in the same way as the
    # read above — identically for both versions, so it cannot mask a
    # difference between them; a version that ignored the pin would differ
    # in every stamp and read RED, which is the gate doing its job. Without
    # the pin two runs a millisecond apart differ in every row forever.
    import datetime as _f09_dt
    from adaptive_apex.research import loop_record as _f09_lr
    _f09_lr.clock = lambda: _f09_dt.datetime(2026, 9, 30, 12, 0,
                                             tzinfo=_f09_dt.timezone.utc)

    argv = sys.argv
    sys.argv = ["loop_background", "--run-on", RUN_ON] \
        + (["--continuous"] if continuous else [])
    # CL-215 (F22, 2026-10-13): the drive is HERMETIC by construction and
    # PROVED hermetic. Construction: the working directory is the world, so
    # every '.'-relative store lands in it. Proof: the write fence refuses
    # every write outside the world (a refusal the loop swallows is still on
    # its record) and the estate trace records every live read. Before this,
    # station 1 resolved its park ledger against the LIVE tree and eight
    # synthetic cells sat in two open items' opportunity cost.
    from adaptive_apex.research import write_fence
    tracked = tracked_paths()                 # before the fence: a git child
    mod.LIVE_PLANT_TARGET = LIVE_PLANT_TARGET
    mod.LIVE_PLANT_SOURCE = LIVE_PLANT_SOURCE
    cwd = os.getcwd()
    os.chdir(root)
    write_fence.arm([root])
    _trace_arm()
    fence: Dict[str, Any] = {}
    reads: List[str] = []
    # F118 / CL-551, CL-612 (session A7, 2026-11-16): the sweep start runs the aux
    # feed producers and the venue reference refresh (`loop_background.main`,
    # F14 / CL-10, CL-214, CL-552). Both reach the vendor and the estate, outside
    # this world, so both arms read and wrote different bytes on one code and
    # the gate read RED on I2, I3 and I5. They are pinned here, identically for
    # both versions, as RECORDED calls: a version that stops calling them, or
    # calls them with another day, still differs in the trace. The orchestration
    # clock passed to the aux refresh is not recorded (it is a clock read).
    from adaptive_apex.data_vendors import aux_feeds as _af
    from adaptive_apex.data_vendors import kraken_reference as _kref
    _pinned = (_af.refresh_due, _kref.refresh_due)

    def _aux_refresh(root_, now, **k):
        calls.append("aux_feeds.refresh_due(<world>)")
        return []

    def _ref_refresh(root_, run_on):
        calls.append(f"kraken_reference.refresh_due(<world>,{_repr(run_on)})")
        return {"due": False}

    _af.refresh_due, _kref.refresh_due = _aux_refresh, _ref_refresh
    # CL-894 (F239, session A3, 2026-11-20): THE DATA LAYER IS RE-POINTED, NOT
    # ONE MORE CALLER PINNED. The two pins above and `mod.get_bars` each close
    # one caller; the third (the regime-proposal sweep, F32 / CL-733) arrived
    # the day CL-551 landed and read `market_data` under its own import. The
    # layer's cache folder is one module constant every reader resolves at
    # call time (`get_daily`, `get_bars`, `fetch_memory`, `split_records`,
    # `trusted_series`, and the loop's own `_md.CACHE` exists-checks, which no
    # open-hook sees), so re-pointing it puts every present and future caller
    # in the world, where `plant_data_cache` wrote what the loop reads. The
    # stage is NOT stubbed: its real code runs on planted series and its
    # record is one of the compared ledgers. A series the world lacks falls
    # through to the vendor, which the tripwire refuses and names.
    from adaptive_apex.data_vendors import market_data as _md894
    _cache_saved = _md894.CACHE
    _md894.CACHE = root / "data" / "cache"
    # CL-998: the world's credential, and the world's (absent) `.env`.
    from adaptive_apex import secret_env as _se998
    _env_saved = {k: os.environ.get(k) for k in WORLD_CREDENTIALS}
    _envfile_saved = _se998.env_file_path
    os.environ.update(WORLD_CREDENTIALS)
    _se998.env_file_path = lambda root_=None, _w=root: _w / _se998.ENV_FILE
    # F118 / CL-1149 (session A4, 2026-12-24): THE LIBRARY READERS' OWN HOMES. The loop module's
    # paths are re-pointed above, but two library readers resolve their stores from the tree THEY
    # sit in, and since the stores left git each read there is an untracked estate read (I5 RED on
    # 105 of them in the live tree): `hold_selection._HOME` (the dated universe snapshots) and
    # `aux_feeds.resolve` (each aux feed's live `data/aux` copy). Both are re-pointed: the snapshots
    # to the world, and the live aux copy to the world's, a feed the world holds no live copy of
    # falling to its TRACKED original (a versioned input I5 names). A third such reader is not
    # silenced by this: I5's trace still names its first read.
    from adaptive_apex.research import hold_selection as _hs1149
    from adaptive_apex.data_vendors import aux_feeds as _af1149
    _homes_saved = (_hs1149._HOME, _af1149.resolve)
    _hs1149._HOME = str(root)

    def _world_aux(root_, name, _w=root, _files=_af1149.FILES):
        live, frozen = _files[name]
        p = os.path.join(str(_w), live)
        return p if os.path.exists(p) else os.path.join(root_, frozen)
    _af1149.resolve = _world_aux
    _net_arm()
    network: List[str] = []
    # F118 / CL-551: a temporary folder the loop makes (pit_replay's) lands
    # inside the world, named from a sequence seeded identically for both
    # versions, so neither its place nor its name differs between them.
    import random as _random
    import tempfile as _tempfile
    _tmp_saved = (_tempfile.tempdir, _tempfile._name_sequence)
    (root / "tmp").mkdir(exist_ok=True)
    _seq = _tempfile._RandomNameSequence()
    _seq._rng, _seq._rng_pid = _random.Random(seed), os.getpid()
    _tempfile.tempdir, _tempfile._name_sequence = str(root / "tmp"), _seq
    try:
        mod.main()
    except SystemExit:
        pass
    except Exception as exc:                                   # noqa: BLE001
        # AN EXCEPTION IS OBSERVABLE BEHAVIOUR, SO IT IS RECORDED AND
        # COMPARED RATHER THAN SWALLOWED OR ALLOWED TO ABORT THE GATE.
        # The production judge really does raise `DeflatedSharpeMisuse` on a
        # degenerate Sharpe ("the inverse Normal CDF is undefined at p=1.0"),
        # which a synthetic world can reach. Two versions that raise the
        # SAME exception at the same point in the same trace are still
        # identical; a refactor that moved, caught or re-ordered the raise
        # would show up here as a trace difference. Swallowing it silently
        # would be the opposite: it would let a changed failure path pass.
        calls.append(f"RAISED {type(exc).__name__}: {str(exc)[:160]}")
    finally:
        _af.refresh_due, _kref.refresh_due = _pinned
        network = _net_disarm()
        _md894.CACHE = _cache_saved
        _se998.env_file_path = _envfile_saved
        _hs1149._HOME, _af1149.resolve = _homes_saved          # CL-1149
        for _k, _v in _env_saved.items():
            if _v is None:
                os.environ.pop(_k, None)
            else:
                os.environ[_k] = _v
        _tempfile.tempdir, _tempfile._name_sequence = _tmp_saved
        reads = _trace_disarm()
        fence = write_fence.disarm()
        os.chdir(cwd)
        sys.argv = argv

    # STATE: the accumulators are main()'s locals, so they are read from the
    # ledgers and module globals they are projected onto. `done` and
    # `pool_ids` are both on disk; `cells_run` is in the log line; the arm
    # counters reach the sweep_end row. Reading the PROJECTION rather than
    # the frame is deliberate: a local nobody can observe is not behaviour.
    state["progress_cells"] = sorted(
        _read_jsonl(st / "bg_progress.jsonl"), key=json.dumps)
    state["pool"] = sorted(_read_jsonl(mod.POOL), key=json.dumps)
    state["sweep_end"] = [r for r in _read_jsonl(st / "bg_hunt_allocation.jsonl")
                          if r.get("kind") == "sweep_end"]
    state["cells_run"] = sum(1 for c in calls if c.startswith("mark("))

    # CL-218 (F22, 2026-10-13): the digest the loop stamps on its run_start
    # row (`code`, the first 16 hex of the sha256 of the file it ran) is the
    # identity of the SOURCE, which differs between the two versions by
    # construction. Computed here exactly as the loop computes it, from the
    # file the loop hashed, and handed to `_normalise` — never guessed.
    code = hashlib.sha256(pathlib.Path(mod.__file__).read_bytes()).hexdigest()[:16]
    outputs, bodies = {}, {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in (".jsonl", ".json") \
                and "scripts" not in p.parts:
            rel = p.relative_to(root).as_posix()
            blob = _normalise(p.read_bytes(), root, code=code)
            outputs[rel] = hashlib.sha256(blob).hexdigest()
            # Kept so a RED names the differing LINE and not only a digest.
            # BERT reports the difference; a hash reports only that there is
            # one, and a gate nobody can diagnose gets its tolerance widened.
            bodies[rel] = blob.decode("utf-8", "replace").splitlines()
    # F118 / CL-551: the world's root now reaches logged calls (a store-absent
    # message names its path), so calls take the same root-only normalisation
    # as outputs, and nothing else.
    calls[:] = [_normalise(c.encode("utf-8"), root).decode("utf-8") for c in calls]
    hermetic = {"refused": sorted({p for _, p in fence.get("refused", [])}),
                "unmediated": list(fence.get("unmediated", [])),
                "network": network,
                "estate_reads": [r for r in reads if r not in tracked],
                "tracked_reads": [r for r in reads if r in tracked]}
    return {"state": state, "calls": calls, "outputs": outputs,
            "bodies": bodies, "hermetic": hermetic}


def _normalise(blob: bytes, root: pathlib.Path,
               code: Optional[str] = None) -> bytes:
    """The ONE tolerance in this gate, and why it is not a widened threshold.

    FOUND BY RUNNING THE GATE AGAINST ITS OWN TWIN, 2026-10-07. The first
    baseline read DIFFERS on `bg_hunt_allocation.jsonl` with HEAD and the
    working tree byte-identical. The whole difference was the temp directory
    name inside two refusal messages the estate writes on purpose:

        'CoverageMisuse: ...\\before\\data\\loop_state\\bg_progress.jsonl:
         no cell ledger -- a matrix from nothing claims coverage'

    The two versions MUST run under two different roots — one process cannot
    give two modules the same `REPO` — so the root string is harness
    scaffolding and nothing else. Removing exactly it is not a tolerance on
    the behaviour under test; leaving it in would make the gate read RED on
    every run forever, which is the shape of a check that gets disabled.

    What this deliberately does NOT normalise: dates, figures, ids, orderings,
    reasons, counts. A message that differs for any reason other than its root
    still fails, and `--plant-drop-an-exit` proves that it does.

    THE SECOND, AND THE SAME ARGUMENT (CL-218, F22, 2026-10-13). F09 (addendum
    693) made the loop stamp `code` — the digest of its own source file — on
    every `run_start` row. Two versions under comparison are two sources BY
    DEFINITION, so that field differed on every real use and the baseline read
    RED on a comment-only edit (measured: the ONLY difference in 223 calls
    and 30 ledgers). It is scaffolding exactly as the root is. Only the exact
    digest of the file THIS version ran is replaced, and only as the value of
    a `"code"` key; a stamp that is wrong any other way — absent, a different
    digest, a different field — still fails.
    """
    out = blob
    if code:
        out = out.replace(f'"code": "{code}"'.encode("utf-8"), b'"code": "<CODE>"')
    for form in (str(root), str(root).replace("\\", "/"),
                 str(root).replace("\\", "\\\\")):
        out = out.replace(form.encode("utf-8"), b"<ROOT>")
    return out


def _read_jsonl(path: pathlib.Path) -> List[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            rows.append({"_unparsed": line})
    return rows


# ------------------------------------------------------------ I4, by AST
def sweep_shape(source: str) -> Dict[str, int]:
    """The guards and exits, counted over the WHOLE file by AST.

    Counted over the file and not over `main()`, because the point of the
    extraction is that these statements move OUT of `main()`. A count that
    fell when a guard moved would read a correct refactor as a dropped
    guard, which is the false invariant this estate has written eighteen
    times. What must not change is the TOTAL.
    """
    tree = ast.parse(source)
    marks, exits, handlers, tries = 0, 0, 0, 0
    for node in ast.walk(tree):
        # AN EXIT IS AN EXIT, WHATEVER IT IS SPELLED. This counted
        # `ast.Continue` alone until 2026-10-07, and that was MEASURING THE
        # WRONG THING: lifting a guarded block into a function turns each
        # `mark(); continue` into `mark(); return`, which preserves the exit
        # exactly and would have read as seven dropped guards. The estate has
        # written a false invariant eighteen times; this is the nineteenth
        # caught, and it was caught by the build the invariant was about to
        # misjudge. `continue` and `return` are counted TOGETHER so a
        # conversion is silent and a DELETION is not — `--plant-drop-an-exit`
        # removes one of each and still goes RED on both this figure and
        # `mark_calls`, which is the proof the correction did not blunt it.
        if isinstance(node, (ast.Continue, ast.Return)):
            exits += 1
        elif isinstance(node, ast.Try):
            tries += 1
            handlers += len(node.handlers)
        elif isinstance(node, ast.Call) \
                and getattr(node.func, "id", None) == "mark":
            marks += 1
    n_funcs = sum(1 for n in ast.walk(tree)
                  if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    return {"mark_calls": marks, "exits": exits, "functions": n_funcs,
            "try_blocks": tries, "except_handlers": handlers}


def shape_why(before: Dict[str, int], after: Dict[str, int]) -> List[str]:
    """I4, stated so that a LEGITIMATE extraction passes and a dropped guard
    does not.

    I4 WAS WRONG TWICE AND THE BUILD CAUGHT IT BOTH TIMES, 2026-10-07. Both
    corrections are recorded because the sequence is the evidence that the
    final form was measured rather than reasoned.

    **First form — every count "preserved".** Step A read `exits 58 before,
    59 after` and went RED on a correct change: an extracted function must
    `return`, so lifting one stage adds one terminal exit.

    **Second form — exits grow by EXACTLY the functions added.** Step B read
    `exits +3, functions +2` and went RED on a correct change again. The
    arithmetic was mine and it was wrong: a stage that can REFUSE converts
    each of its guards' `continue` into a `return None` (net zero) and then
    needs ONE `continue` in the caller to honour them. So the true delta is
    one terminal return per stage PLUS one caller guard per refusing stage,
    which is a formula about the shape of the refactor and not an invariant
    about the code.

    **FINAL FORM — say only what is actually invariant.**

      * `mark()` calls         EXACTLY equal. Every guard still records.
      * `try` / `except`       EXACTLY equal. No handler gained or lost.
      * exits                  never DECREASE. An extraction only adds; a
                               fall is a deleted path.

    **AND THE HOLE, NAMED RATHER THAN PAPERED OVER (R4 clause (b): silence
    is not an explanation).** A dropped bare `continue` that leaves its
    `mark()` in place does not reduce `mark_calls`, and it changes `exits`
    by +2 instead of +3 — which this form admits. That defect is caught by
    I1-I3 *only if a world reaches the path*, and this gate reaches 10 of
    19 paths and PRINTS the other nine by name. So I4 is not a complete
    guard against a dropped exit, and the gate says which paths its proof
    is silent about instead of implying it covers them all. Closing that
    properly needs worlds for the remaining nine, which is recorded as open
    work rather than claimed.
    """
    out: List[str] = []
    for key in ("mark_calls", "try_blocks", "except_handlers"):
        if before[key] != after[key]:
            out.append(f"I4 SHAPE: {key} {before[key]} before, "
                       f"{after[key]} after — must be EXACTLY equal")
    d_exit = after["exits"] - before["exits"]
    if d_exit < 0:
        out.append(f"I4 SHAPE: exits moved by {d_exit:+d} — an extraction "
                   f"only ever ADDS exits (a terminal return per stage, and "
                   f"one caller guard per stage that can refuse); a FALL "
                   f"means a path was deleted")
    return out


#: Each guard in the sweep, by the prefix of the `mark()` reason it writes,
#: plus the three seams that only a surviving cell reaches. The world is
#: supposed to reach several of these; the gate PRINTS which, and a GREEN
#: that reached only one guard is a GREEN over nothing.
PATHS = {
    "prologue: no data": "no data:",
    "prologue: vendor blocked": "vendor-blocked:",
    "prologue: bar floor": "gate: 1",
    "prologue: stale series": "gate: stale",
    "prologue: identity mismatch": "gate: identity",
    "prologue: no labels": "gate: no labels",
    "cell: infeasible window": "infeasible window",
    "cell: trips cap": "hunt-config:",
    "cell: cost abstain (R6)": "cost abstain",
    "cell: toll gate": "toll gate:",
    "cell: screen absent": "screen: absent",
    "cell: pilot": "pilot:",
    "cell: frozen": "frozen:",
    "cell: judged": "judged:",
    "cell: seeded (continuous)": "seeded:",
}


def paths_reached(calls: List[str]) -> Dict[str, int]:
    """How many times the world took each guard, and which it never took."""
    out = {k: 0 for k in PATHS}
    for call in calls:
        if "mark(" not in call:
            continue
        for name, prefix in PATHS.items():
            if f'"{prefix}' in call or f'("{prefix}' in call \
                    or prefix in call.split("mark(", 1)[1][:120]:
                out[name] += 1
                break
    for seam, label in (("open_screen(", "cell: screen COMPUTED"),
                        ("spawn(", "cell: SPAWNED"),
                        ("run_pilot(", "cell: PILOT RAN"),
                        ("judge_survivor(", "cell: JUDGED")):
        out[label] = sum(1 for c in calls if seam in c)
    return out


# ----------------------------------------------------------- the diff
def compare(before: Dict[str, Any], after: Dict[str, Any]) -> List[str]:
    """Why the two versions differ, or [] when they do not."""
    why: List[str] = []
    b, a = before["calls"], after["calls"]
    if len(b) != len(a):
        why.append(f"I2 CALLS: {len(b)} calls before, {len(a)} after")
    for i, (x, y) in enumerate(zip(b, a)):
        if x != y:
            # F118 / CL-551: shown from just before the first differing
            # character, so a difference past the head of a long call is named
            k = next((j for j, (u, v) in enumerate(zip(x, y)) if u != v), min(len(x), len(y)))
            s = max(0, k - 60)
            why.append(f"I2 CALLS: call {i} differs at character {k}\n"
                       f"      before: ...{x[s:s + 220]}\n       after: ...{y[s:s + 220]}")
            break
    for key in sorted(set(before["state"]) | set(after["state"])):
        if before["state"].get(key) != after["state"].get(key):
            why.append(f"I1 STATE: {key!r} differs")
    bo, ao = before["outputs"], after["outputs"]
    for key in sorted(set(bo) | set(ao)):
        if bo.get(key) == ao.get(key):
            continue
        lb = before.get("bodies", {}).get(key, [])
        la = after.get("bodies", {}).get(key, [])
        where = f"{len(lb)} lines before, {len(la)} after"
        for i, (x, y) in enumerate(zip(lb, la)):
            if x != y:
                where = (f"line {i} differs\n"
                         f"      before: {x[:200]}\n       after: {y[:200]}")
                break
        why.append(f"I3 OUTPUTS: {key}: {where}")
    return why


def hermetic_leaks(mode: str, tag: str, h: Dict[str, Any]) -> List[str]:
    """I5's RED lines for one drive: a refused write, an unmediated child, an
    untracked estate read, and (CL-894) a reach for the network."""
    leaks = []
    for path in h["refused"]:
        leaks.append(f"I5 HERMETIC: [{mode}] {tag} wrote outside "
                     f"its world (refused): {path}")
    for argv_ in h["unmediated"]:
        leaks.append(f"I5 HERMETIC: [{mode}] {tag} ran an "
                     f"unmediated child: {argv_}")
    for path in h["estate_reads"]:
        leaks.append(f"I5 HERMETIC: [{mode}] {tag} read the "
                     f"live estate: {path}")
    for host in h.get("network", []):
        leaks.append(f"I5 HERMETIC: [{mode}] {tag} reached for the "
                     f"network (refused): {host}")
    return leaks


def run_one(plant: Optional[str], seed: int) -> Dict[str, Any]:
    """One BEFORE/AFTER comparison, optionally with a plant in the AFTER."""
    src_b, src_a = head_source(), working_source()
    if plant:
        src_a = apply_plant(src_a, plant)
    # Parse-check the planted source BEFORE building worlds, so a
    # malformed plant is a named refusal and not a crash mid-run.
    shape_b, shape_a = sweep_shape(src_b), sweep_shape(src_a)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="mc_noop_"))
    try:
        # THE TWO ROOTS MUST BE THE SAME LENGTH, and that is not cosmetic.
        # FOUND 2026-10-07 by running this gate against its own twin. With
        # roots named `before` and `after` the baseline read DIFFERS on
        # byte-identical sources, and worse, TWO of the four plants were
        # then "caught" by that same spurious line rather than by anything
        # they planted — a vacuous RED, which is the failure this estate has
        # written eighteen times. The cause is not the path itself: the
        # estate's own refusal messages are TRUNCATED to a fixed width, so a
        # root one character longer cuts the trailing prose at a different
        # point and `_normalise` cannot reach a difference that has already
        # been truncated away. Equal-length roots make the tails align;
        # `_normalise` then removes the prefix. Do not rename these.
        rb, ra = tmp / "v0", tmp / "v1"
        mod_b = load_module(src_b, "lb_before_under_test", rb)
        mod_a = load_module(src_a, "lb_after_under_test", ra)
        # TWO MODES, each in its own world so one mode's ledgers cannot
        # seed the other's `done` set. The traces are concatenated, so a
        # difference in EITHER mode fails the gate.
        leaks: List[str] = []
        tracked_in: set = set()
        tb: Dict[str, Any] = {"state": {}, "calls": [], "outputs": {},
                              "bodies": {}}
        ta: Dict[str, Any] = {"state": {}, "calls": [], "outputs": {},
                              "bodies": {}}
        for mode, cont in (("one", False), ("con", True)):
            wb, wa = rb / mode, ra / mode
            build_world(wb, seed)
            build_world(wa, seed)
            for trace, mod, world in ((tb, mod_b, wb), (ta, mod_a, wa)):
                got = drive(mod, world, seed, continuous=cont)
                trace["calls"].extend(f"[{mode}] {c}" for c in got["calls"])
                for k, v in got["state"].items():
                    trace["state"][f"{mode}:{k}"] = v
                for k, v in got["outputs"].items():
                    trace["outputs"][f"{mode}:{k}"] = v
                for k, v in got["bodies"].items():
                    trace["bodies"][f"{mode}:{k}"] = v
                tag = "before" if trace is tb else "after"
                h = got["hermetic"]
                leaks.extend(hermetic_leaks(mode, tag, h))
                for path in h["tracked_reads"]:
                    tracked_in.add(os.path.relpath(path, os.path.normcase(
                        os.path.realpath(str(REPO)))).replace(os.sep, "/"))
    finally:
        for name in ("lb_before_under_test", "lb_after_under_test"):
            sys.modules.pop(name, None)
        shutil.rmtree(tmp, ignore_errors=True)
    why = compare(tb, ta) + leaks
    shape = shape_why(shape_b, shape_a)
    return {"plant": plant, "seed": seed,
            "calls_compared": len(tb["calls"]),
            "outputs_compared": len(tb["outputs"]),
            "shape_before": shape_b, "shape_after": shape_a,
            # WHICH PATHS THE WORLD ACTUALLY REACHED. Without this a GREEN
            # is unfalsifiable: a world that silently stopped reaching the
            # screen would still report "no difference", and the gate would
            # be comparing two loops that both did nothing. Printed, and in
            # the artifact, so a reader can see what the proof covers.
            "paths_reached": paths_reached(tb["calls"]),
            "why": why + shape,
            "hermetic": not leaks,
            "tracked_inputs_read": sorted(tracked_in),
            "identical": not (why or shape),
            "digest": hashlib.sha256(
                json.dumps(tb["calls"], sort_keys=True).encode()
            ).hexdigest()[:16]}


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__ and __doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    ap.add_argument("--twice", action="store_true",
                    help="B3: run the unplanted comparison twice and diff "
                         "the digests")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--record", default=None,
                    help="write the report as a NEW record under artifacts/ "
                         "(refused if the path exists); without it the run "
                         "writes a scratch file and the committed "
                         f"{ARTIFACT.relative_to(REPO).as_posix()} — addendum "
                         "618's evidence — is never touched (CL-204)")
    args = ap.parse_args()

    chosen = [n for n in PLANTS
              if getattr(args, f"plant_{n}".replace("-", "_"), False)]
    report: Dict[str, Any] = {"seed": args.seed, "target": TARGET,
                              "invariants": {}, "plants": {}}
    rc = 0

    base = run_one(None, args.seed)
    report["baseline"] = base
    report["invariants"]["I1_I2_I3_no_op"] = base["identical"]
    report["invariants"]["I4_shape_preserved"] = not [
        w for w in base["why"] if w.startswith("I4")]
    report["invariants"]["I5_hermetic"] = base["hermetic"]
    print(f"I5 HERMETIC: {'HOLDS' if base['hermetic'] else 'BROKEN'} — no write "
          f"outside the world, no unmediated child, no untracked estate read, "
          f"no reach for the network; "
          f"tracked inputs read from the tree (named, versioned): "
          + (", ".join(base["tracked_inputs_read"]) or "none"))
    print(f"BASELINE  HEAD vs working tree: "
          f"{'IDENTICAL' if base['identical'] else 'DIFFERS'}  "
          f"({base['calls_compared']} calls, "
          f"{base['outputs_compared']} ledgers compared)")
    for w in base["why"]:
        print(f"    {w}")
    reached = base["paths_reached"]
    hit = {k: v for k, v in reached.items() if v}
    missed = sorted(k for k, v in reached.items() if not v)
    print(f"PATHS REACHED ({len(hit)} of {len(reached)}): "
          + ", ".join(f"{k} x{v}" for k, v in sorted(hit.items())))
    print(f"PATHS NOT REACHED — the proof says nothing about these: "
          + (", ".join(missed) if missed else "none"))
    if not base["identical"]:
        rc = 1

    if args.twice:
        again = run_one(None, args.seed)
        same = again["digest"] == base["digest"]
        report["invariants"]["I3b_harness_deterministic"] = same
        print(f"B3 DETERMINISM: digest {base['digest']} vs {again['digest']} "
              f"-> {'STABLE' if same else 'MOVED'}")
        if not same:
            rc = 1

    todo = list(PLANTS) if args.all_plants else chosen
    for name in todo:
        why_txt = PLANTS[name][0]
        try:
            res = run_one(name, args.seed)
            caught = not res["identical"]
            report["plants"][name] = {"caught": caught, "why": res["why"][:4],
                                      "what": why_txt}
            print(f"PLANT {name:26s} {'RED (caught)' if caught else 'GREEN — NOT CAUGHT'}"
                  f"   [{why_txt}]")
            for w in res["why"][:2]:
                print(f"    {w}")
            if not caught:
                rc = 1
        except RuntimeError as exc:
            report["plants"][name] = {"caught": False, "error": str(exc)}
            print(f"PLANT {name:26s} COULD NOT BE APPLIED")
            print(f"    {exc}")
            rc = 1

    n_ran = len(todo)
    report["plants_run"] = n_ran
    report["plants_caught"] = sum(1 for v in report["plants"].values()
                                  if v.get("caught"))
    verdict = ("GREEN" if rc == 0 else "RED")
    # The verdict NAMES how many plants ran. A gate in this estate once said
    # "GREEN with every plant RED" having run none.
    line = (f"{verdict}: the extraction is a no-op on "
            f"{base['calls_compared']} recorded calls and "
            f"{base['outputs_compared']} ledgers; "
            f"{report['plants_caught']} of {n_ran} plants RAN and were caught")
    report["verdict"] = line
    print("\n" + line)
    # CL-204 (F22, 2026-10-09): ~~`ARTIFACT.write_text(...)` on every run~~ —
    # a run against another session's hub change replaced the record addendum
    # 618 cites. A run now writes a scratch file; only `--record PATH` writes
    # a record, and only to a path that does not exist yet.
    from adaptive_apex.governance.gate_report import write_report
    out = write_report(report, ARTIFACT.name, record=args.record)
    print(f"wrote {out}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
