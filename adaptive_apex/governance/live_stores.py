"""Which files under `data/` are LIVE stores, and what the CL-167 ruling does
with each class — the one table every other part of F58 reads.

THE RULING (Hussain, 2026-10-12, "yes"; dated note under ledger addendum
665): *"the live record files stop being tracked by git and stay where they
are (no code change); their history is kept as dated, hashed snapshots on a
separate evidence branch, weekly and at each addendum, and ledger citations
point at the snapshot; the kill switch and live-order state leave git
entirely; write-once files and fixtures stay in git."* Scope ruled: the D
and E classes leave git under the snapshot route; R, M, L, S and K leave
git; W and F stay tracked; `tester/strategy_metrics.json` and
`tester/t2_status.json` are treated as E.

THE CLASSES ARE PORTED, NOT RE-DERIVED. `CLASS_RULES` and `classify` are
`scripts/mc_cl167_live_stores.py`'s, the rules the ruling was given on
(`artifacts/cl167_2026-10-09/dispositions.json`), copied so library code
never imports a script. `tests/test_f58_live_stores.py` holds the two in
agreement on every tracked path, so a rule edited in one place fails.
Re-measured 2026-10-12 on HEAD 8fee97b: 604 tracked files under `data/`,
the same classes file for file, none unclassified.

A file NO rule claims is `U-UNCLASSIFIED` and is never defaulted into a
class: `safe_commit` refuses to commit one until a rule claims it, so a new
store is classified by a person reading its writer, once.

What this module does NOT decide: the kill switch reading ENABLED when its
file is missing (`adaptive_apex/runtime/kill_switch.py`
`MISSING_FILE_DEFAULT_ENABLED`) — the ruling names it as the runtime
owner's question. Leaving git makes a missing file MORE likely (a
`clean -x`), and `store_floor` reports it; it does not change the default.
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from typing import Dict, List, Optional, Tuple

F, W, R, L, K, M, D, E, S, U = ("F-FIXTURE", "W-WRITE-ONCE", "R-RUNTIME",
                                "L-LOG", "K-CONTROL", "M-MEMORY",
                                "D-DEDUP+EVIDENCE", "E-EVIDENCE-LEDGER",
                                "S-DERIVED", "U-UNCLASSIFIED")

#: the ruled disposition of each class
STAYS = frozenset({F, W})                  # tracked in git
SNAPSHOT = frozenset({D, E})               # leave git; history kept as snapshots
LEAVES = frozenset({R, L, K, M, D, E, S})  # leave git (SNAPSHOT is a subset)

#: Ruled: "Per the research note's §6, `tester/strategy_metrics.json` and
#: `tester/t2_status.json` are treated as E" (the 665 note). Both are
#: "the record" by a CLAUDE.md pointer while being rewritten whole.
PROMOTED_TO_E = frozenset({"data/tester/strategy_metrics.json",
                           "data/tester/t2_status.json"})

# ------------------------------------------------------------ the ported rules
FIXTURE_DIRS = {"plants", "backtests", "specifications", "infra_validation",
                "markets", "batches", "calibration", "receipts", "research"}
CLASS_RULES = [
    (K, lambda p: p in {"data/kill_switch.json", "data/live_state.json",
                        "data/loop_state/sim_kill_switch.json"}),
    (R, lambda p: p.startswith("data/daemon/") or "heartbeat" in p
        or p.endswith(("updates_offset.json", "watcher_state.json", "ask_pending.json.last",
                       "alerts/sitting.json"))),
    (L, lambda p: p.endswith(".log")),
    (D, lambda p: p in {
        "data/loop_state/bg_progress.jsonl", "data/trials/kc4_pool.jsonl",
        "data/trials/holdout_reservations.jsonl", "data/forward/processed.jsonl",
        "data/tester/loop_progress.jsonl", "data/prospecting/loop_progress.jsonl",
        "data/tester/t1_state.jsonl", "data/runs/runs.jsonl", "data/alerts/outbox.jsonl",
        "data/health/work_orders.jsonl", "data/loop_state/bg_passes.jsonl",
        "data/loop_state/bg_failures.jsonl", "data/compliance/screening_register.jsonl",
        "data/compliance/review_queue.jsonl", "data/compliance/kraken_listing_queue.jsonl",
        "data/forward/lesson_resolutions.jsonl", "data/tester/settled_parks.jsonl",
        "data/tester/t0_frozen.jsonl", "data/tester/registry.jsonl",
        "data/health/closure_chain.jsonl", "data/health/findings.jsonl",
        "data/health/backfill_done.json"}),
    (M, lambda p: any(k in p for k in (
        "alive_baselines", "alive_last_", "_state.json", "store_invariants.json",
        "append_only_snapshots.json", "append_only_prev/", "authority_ladder.json",
        "productive_baselines.json", "predictive_signals.json", "fix_queue.json",
        "targeting_table.json", "table_k.json", "frontier.json", "bucket_odds_v1.json",
        "screen_buckets.json", "presence_records.json", "decay_flags.json",
        "gate_feedback.json", "bg_data_gate.json", "bg_tier_rerule.json",
        "bg_regime_dials.json", "bg_regime_lag_live.json", "stamp_weights.json",
        "router_credits.jsonl", "cross_asset_panel"))),
    (W, lambda p: p.endswith("preregistration.md") or "/dossiers/" in p
        or re.search(r"\d{4}-\d{2}-\d{2}", p) is not None or "/mc_" in p
        or "/probe" in p or "sim_envelope" in p or p.endswith((
            "authority_signoff.json", "goal_contract.json", "opportunity_list.json",
            "t2_envelope_v1.json", "envelope_phase1.json", "cs_momentum_first_spawn.json",
            "bucket_cut_v1.json", "crowding_gate.json", "exploration_slice.json",
            "ratio_screen_report.json", "ask_plants.jsonl", "regime_estimator_accuracy.json",
            "hunt_arm_rates_measured.json", "regime_lag_dial.json",
            "conviction_register.json"))
        or "/forward/loop_" in p),
    (S, lambda p: p.endswith((
        "full_assurance_report.json", "full_assurance_report.txt", "reach.json",
        "layer_map.json", "capability_matrix.json", "spec_requirements.json",
        "structure.json", "crew_page.html", "loop_stages.json", "t2_status.json",
        "strategy_metrics.json", "blocked_snapshot.json", "blocked_snapshot_t1.json",
        "data_need.json", "effective_outcomes.json", "protocol_lens.json",
        "unverified_figures.json", "stage_plants.json", "field_reach.json",
        "blank_fields.json", "cost_sensitivity_latest.json", "freeze_board.json",
        "harmony_joints.json", "command_map.json", "fix_queue_register_rows.md",
        "runbook_vindication.json"))),
    (E, lambda p: p.endswith(".jsonl")),
]


def census_class(p: str) -> str:
    """The class the ruling was GIVEN on — the census script's own function,
    without the ruled promotions. Kept separate so the agreement test
    compares like with like."""
    parts = p.split("/")
    if len(parts) >= 3 and parts[1] in FIXTURE_DIRS:
        return F
    if len(parts) == 2 and p.endswith((".csv", ".provenance.json")):
        return F
    for cls, pred in CLASS_RULES:
        if pred(p):
            return cls
    return U


# ------------------------------------------- read after the census (CL-237)
#: The census rules above are the ones the ruling was GIVEN on, and they stay
#: equal to the census script. What a person later READ IN CODE — a census
#: class the writer contradicts, or a store born after the census — is
#: classified here, each entry with the writer and reader it was read from:
#: the act the module docstring requires ("classified by a person reading its
#: writer, once"). Every class here is a ruled class taking its ruled
#: disposition; nothing here invents one. `classify` applies this layer
#: first; `census_class` never does, so the agreement test is untouched.
#:
#: ask_plants is the one RECLASSIFIED path, and the reading is R-CL237-1
#: (~~self-resolved, provisional~~ RATIFIED by Hussain 2026-10-15, ledger
#: addendum 715, with the limit its break test found: the store is really a
#: mixed class D, same disposition — research note §5): the census named it
#: write-once, and the ruling's own words keep "write-once files" in git;
#: its writer APPENDS, so the ruling's words put it with the live records.
#:
#: The other classes here are R-CL237-2, RATIFIED the same day with the
#: wording the break test forced: three stood as read, and
#: `bg_trusted_prefix.json` is S, not M — its writer replaces it whole each
#: sweep from that sweep's own readings, so losing it loses nothing the next
#: sweep does not write again, and its one reader is a gate script.
AFTER_CENSUS: Dict[str, Tuple[str, str]] = {
    "data/alerts/ask_plants.jsonl": (E, (
        "census W, contradicted by its writer: `alerts/ask.py` record_plant APPENDS one row "
        "per plant result (called by `alerts/ask_plants.py` sweep from `scripts/loop_alerts.py`, "
        "weekly); read by `ask.compute_rung` through plants_green, where a GREEN plant stands "
        "the ask tier down - a ledger a decision is taken on")),
    "data/alerts/ask_rung.json": (K, (
        "written whole by `alerts/ask.py` write_rung; read by read_rung before an ask may "
        "start a run - a control, like the kill switch; since CL-265 (ruled 2026-10-15) a lost "
        "copy is rebuilt by replay under the ledgers' high-water mark, never read as ASK")),
    "data/live/execution_delay.json": (S, (
        "written whole by `scripts/measure_execution_delay.py` ('the latest reading; the "
        "journal is the record'), re-derived from the order-event journal each run")),
    "data/loop_state/bg_trusted_prefix.json": (S, (
        "written whole at sweep end by `scripts/loop_background.py` from THAT sweep's "
        "trusted-prefix readings (`tsx.fold` of _TRUSTED_READINGS), never read back by the "
        "loop; its one reader is the gate `scripts/mc_cl41_required_depth.py` - derived, "
        "re-derived every sweep (R-CL237-2 as ratified 2026-10-15: S, not M)")),
    # CL-244's release model (addenda 717/783, 2026-10-17): which release the
    # standing loops run. Written whole by `governance/release.py` adopt /
    # rollback, read by `scripts/daemon_manager.py` at every start and
    # `ensure` (a root that is not the current release stands down). A
    # control, like the kill switch: a lost copy returns the loops to the
    # working tree's management, so it is K and its history is the `history`
    # list the file itself carries plus the ledger's adopt lines.
    "data/governance/releases.json": (K, (
        "written whole by `governance/release.py` adopt and rollback; read by "
        "`scripts/daemon_manager.py` `_current_release` before any start or ensure — the "
        "control that says which release manages the loops (CL-244, addendum 717/783)")),
    # R-CL244-5 (2026-10-17): the two MACHINE-WRITTEN universe files leave
    # `config/` (the commit's frozen copy under the release model) for the
    # prospecting stores they are derived from. Each is rewritten WHOLE from
    # that run's own readings and re-derived at the next tick or night, so a
    # lost copy loses nothing the next run does not write again: S, like
    # `bg_trusted_prefix.json`. `adaptive_apex/prospecting/universe_files.py`
    # is the one owner of the path.
    "data/prospecting/instrument_universe_synced.yaml": (S, (
        "written whole by `prospecting/creation_universe_sync.py` write_synced from "
        "`data/prospecting/screen_buckets.json` at every fabric tick (through "
        "`scripts/run_prospecting.py`); read merged under the hand file by the creation "
        "loop, the tester's holds, the counterfactual and the monitors "
        "(`prospecting/universe_files.py` load_universe) — re-derived each tick")),
    # CL-244, addendum 717 rulings 3 and 4 (2026-10-17). The window-restart
    # ledger is the record a strategy's forward window STANDS ON (every path
    # reader drops rows before its newest restart): evidence, append-only,
    # snapshotted. The probe runs ledger is the weekly probe's own record (a
    # validate-only run each week; a live run only when armed): evidence. The
    # arm file is a CONTROL a person writes, like the kill switch: K.
    "data/tester/window_restarts.jsonl": (E, (
        "appended by `testing/window_restart.py` restart (from `governance/release.py` adopt "
        "when the replay shows a strategy's decisions changed); read by every forward-path "
        "reader through `window_restart.apply` — the record the evaluation window stands on")),
    "data/tester/probe_runs.jsonl": (E, (
        "appended by `scripts/weekly_probe.py` once a week per cycle (validate-only, or live when "
        "armed); the probe's own record, read by nothing that decides")),
    # F109 / CL-367 (2026-10-26, addendum of this date): the release-acts
    # chain — the genesis, every build's stamp digest, every adopt and
    # rollback with its authority, hash-chained in the receipt chain's format.
    # It is the record an adopt is checked against and the nightly reads, so
    # it is evidence: append-only and snapshotted, never re-derivable.
    "data/governance/release_acts.jsonl": (E, (
        "appended under its lock by `governance/adopt_authority.py` append_act (from "
        "`tools/release.py` build, `governance/release.py` adopt and rollback, and the genesis); "
        "read by `adopt_authority.check_adopt` before an adopt and by `health/release_authority.py` "
        "nightly — the record of who authorised each live code change (F109, CL-367)")),
    # F58 / CL-404 (2026-10-27, R-CL404-1, self-resolved and PROVISIONAL): the
    # receipt chain sits in a census FIXTURE directory (`receipts`), so the
    # census read it F and it stayed tracked; its writers APPEND. The ruling's
    # own words put a live record with the live records, as R-CL237-1 did for
    # ask_plants. D, not E: the backfill dedupes FROM it (`append_once`), so a
    # rewound chain is re-receipted, and its rows are cited by receipt id.
    "data/receipts/chain.jsonl": (D, (
        "appended under its lock by `reporting/receipts.py` append / append_once — from "
        "`scripts/receipt_events.py` (the tester loop's backfill, which dedupes from it), "
        "`runtime/command_executor.py` (the executor daemon's run receipts) and "
        "`scripts/run_kill_drill.py`; read by `reporting/l_emitter.py` and cited by receipt id "
        "in `data/runs/runs.jsonl` and `data/health/adversarial_runs.jsonl` - the estate's "
        "receipt authority (CL-404)")),
    "data/governance/probe_authorisation.json": (K, (
        "written by a person's act on Hussain's word only; read by `scripts/weekly_probe.py` before "
        "any live send — absent or unarmed, the probe is validate-only")),
    "data/prospecting/instrument_universe_discovered.yaml": (S, (
        "written whole by `prospecting/catalogue_discovery.py` write_discovered from the "
        "vendor catalogues each night (through `scripts/run_prospecting.py`); read merged "
        "under the hand file and the synced file by the same readers — re-derived nightly")),
}
#: Prefixes read the same way (a directory one writer owns).
AFTER_CENSUS_PREFIX: Tuple[Tuple[str, str, str], ...] = (
    ("data/governance/register_snapshots/", M,
     "written by `governance/register_shape.py` (DEFAULT_STORE): the last-known-good copies "
     "`tools/register_shape.py --repair` restores from - a memory the repair reads"),
    ("data/health/release_inventory/", L,
     "the path inventory's raw event lines and loop logs, one folder per release run "
     "(`tools/release.py inventory`, CL-244); the summary is the write-once record under "
     "`artifacts/release_inventory/` - these are the log it was folded from"),
)


#: FAMILIES: a store a writer creates under a NEW NAME every run, so no list of paths can hold it.
#: Each is (regex over the repo-relative path, class, the gitignore pattern, basis). The pattern is
#: written into the generated block as ONE line (`gitignore_block`), so a file born tonight is ignored
#: tonight, not when a session next regenerates the block. Admitted only on measured zero collateral:
#: CL-237's break test rejected per-CLASS globs because one ignored 3 plant logs.
#:
#: CL-253, RULED by Hussain 2026-10-15 ("E is accepted", ledger addendum 734): the nightly dated
#: universe snapshots. `scripts/run_prospecting.py` writes one a day and nothing committed them, so each
#: sat exposed to `git clean -fd` / `git stash -u` for a median 4.4 days (294 file-days over 45 files);
#: as E they leave git and their history is the evidence snapshots'. The pattern matched the 45 family
#: files and NOTHING else over 6,515 paths ever born (git's own matcher,
#: `artifacts/breaktest_cl253_2026-10-15/report.md`). Every reader globs the disk (point-in-time replay,
#: the stage probers, the alive monitor), so none changes. E3 of the break test (E's gap until a snapshot
#: holds a file, against W's exposure) FAILED as pre-registered on the evidence branch's age and is
#: re-measured about 2026-11-12; if it still fails, the class returns to him.
FAMILIES: Tuple[Tuple[str, str, str, str], ...] = (
    (r"^data/prospecting/universe_u-[^/]*\.json$", E, "data/prospecting/universe_u-*.json",
     "written once a day by `scripts/run_prospecting.py` (`save_universe`, a new dated name each run), "
     "read from disk by `scripts/measure_pit_replay.py`, `health/stage_probers.py` and "
     "`health/monitors.py` - CL-253, ruled E 2026-10-15 (addendum 734)"),
)


def family_of(p: str) -> Optional[Tuple[str, str, str, str]]:
    for fam in FAMILIES:
        if re.match(fam[0], p):
            return fam
    return None


def after_census_class(p: str) -> Optional[str]:
    """The class read after the census, or None where the census decides."""
    if p in AFTER_CENSUS:
        return AFTER_CENSUS[p][0]
    fam = family_of(p)
    if fam is not None:
        return fam[1]
    for prefix, cls, _basis in AFTER_CENSUS_PREFIX:
        if p.startswith(prefix):
            return cls
    return None


def classify(p: str) -> str:
    """The RULED class of a repo-relative path under `data/` (forward
    slashes). Outside `data/` nothing is a live store: F, by construction."""
    p = p.replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    if not p.startswith("data/"):
        return F
    if p in PROMOTED_TO_E:
        return E
    return after_census_class(p) or census_class(p)


def leaves_git(p: str) -> bool:
    return classify(p) in LEAVES


def snapshotted(p: str) -> bool:
    return classify(p) in SNAPSHOT


# ------------------------------------------------------------ the restart guard
#: The DEDUP memories a loop re-runs work from, by loop name in
#: `scripts/daemon_manager.py` `LOOPS`. ONLY stores whose writer was read in
#: code for the CL-167 research (its §1 table, "writer" column) — a guessed
#: attribution refuses the wrong loop. NOT guarded, deliberately:
#: `alerts/outbox.jsonl` (refusing the notifier would silence the P0 that
#: tells a person the other loops are down — a re-sent alert is the lesser
#: harm); `runs/runs.jsonl` (F52's nonce journal outside git already makes
#: the executor at-most-once); `trials/holdout_reservations.jsonl` (its
#: writer was not attributed to one loop). All three are still watched by
#: the append-only monitor and snapshotted.
GUARDED: Dict[str, Tuple[str, ...]] = {
    "creation": ("data/loop_state/bg_progress.jsonl", "data/trials/kc4_pool.jsonl",
                 "data/loop_state/bg_failures.jsonl", "data/loop_state/bg_passes.jsonl"),
    "tester": ("data/tester/t1_state.jsonl", "data/tester/loop_progress.jsonl",
               "data/forward/processed.jsonl"),
    "fabric": ("data/prospecting/loop_progress.jsonl",),
}


# ------------------------------------------------------------ git-facing helpers
def _git(repo: str, *args: str) -> Optional[str]:
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    except OSError:                                            # pragma: no cover
        return None
    if p.returncode != 0:
        return None
    return p.stdout.decode("utf-8", errors="replace")


def tracked(repo: str) -> List[str]:
    out = _git(repo, "ls-files", "-z", "--", "data")
    return [x for x in (out or "").split("\0") if x]


def tracked_leaving(repo: str) -> List[str]:
    """Tracked files the ruling takes out of git — the untrack act's worklist
    before it lands, and a regression after it (a live store re-committed)."""
    return sorted(p for p in tracked(repo) if leaves_git(p))


def not_ignored(repo: str, paths: List[str]) -> List[str]:
    """The members of `paths` git does NOT ignore, by `git check-ignore
    --stdin`. Fed BYTES with LF: given text on Windows the newlines go in as
    CRLF, every path carries a stray CR and nothing matches."""
    if not paths:
        return []
    try:
        p = subprocess.run(["git", "-C", repo, "check-ignore", "--stdin"],
                           input=("\n".join(paths) + "\n").encode("utf-8"),
                           capture_output=True)
    except OSError:                                            # pragma: no cover
        raise RuntimeError("git could not be run")
    if p.returncode not in (0, 1):             # 0 some ignored, 1 none ignored
        raise RuntimeError(f"git check-ignore failed: {p.stderr.decode(errors='replace')}")
    ignored = set(p.stdout.decode("utf-8", errors="replace").splitlines())
    return [x for x in paths if x not in ignored]


def drift(repo: str) -> Dict[str, List[str]]:
    """Where the class table and the tree have come apart (CL-237). READS only.

    THE GAP. The class table and the ignore block were set once, at the
    untrack act, and nothing re-read either against the tree. Measured
    2026-10-14 on HEAD: a store the census called write-once was being
    appended to under git; three stores and 57 register snapshots no rule
    claimed; and stores born AFTER the act — an evidence ledger among them —
    classified by rule but never ignored, so `git clean -fd` and `git stash
    -u`, which the standing rule does NOT forbid, delete them ("only files
    unknown to Git are removed"; "all untracked files are also stashed and
    then cleaned up", git-clean and git-stash documentation, A).

    Each key lists repo-relative paths; all empty is GREEN:
      unclassified       on disk, no rule claims it: `safe_commit` refuses it
                         and no snapshot, floor or monitor reads it
      exposed            a class that LEAVES git, untracked and not ignored:
                         `tools/evidence_snapshot.py gitignore --write` takes
                         it into the block
      tracked_leaving    a class that leaves git, still tracked: the untrack
                         act's worklist (`safe_commit --untrack`)
      tracked_written    a class that STAYS in git, tracked and changed in
                         the tree: something writes a file the table calls
                         write-once or a fixture — read its writer
      stays_uncommitted  a class that stays in git, untracked and not
                         ignored: ruled to be in git, and nobody committed it
      lost               a dedup or evidence store (D/E) that was SEEN on disk
                         or is held by the newest evidence snapshot, and is
                         gone now — unless a person retired it (`retire`)
      behind_snapshot    a D/E store on disk SHORTER than the newest evidence
                         snapshot's copy of it: a rewind
    Fixture directories are not walked (`on_disk`), as everywhere here.

    The last two were added 2026-10-15 (fault candidate 3 of the addendum 715
    break test, `f58/drift_loss.py` in its artifact folder): `git clean -fd`
    deleted an EXPOSED evidence store and the receipt turned GREEN, because
    `exposed` lists what is on disk and the store no longer was. Nothing that
    is gone can be listed from the disk; it is listed from what was seen
    (`note_seen`, written by the nightly, out of the tree) and from the
    snapshot manifest."""
    allc = frozenset({F, W, R, L, K, M, D, E, S, U})
    disk = on_disk(repo, allc)
    tracked_set = set(tracked(repo))
    untracked = [p for p in disk if p not in tracked_set]
    open_ = set(not_ignored(repo, untracked))
    changed = (_git(repo, "diff", "--name-only", "-z", "--", "data") or "").split("\0")
    return {
        "unclassified": [p for p in disk if classify(p) == U],
        "exposed": sorted(p for p in open_ if classify(p) in LEAVES),
        "tracked_leaving": tracked_leaving(repo),
        "tracked_written": sorted(p for p in changed if p and classify(p) in STAYS),
        "stays_uncommitted": sorted(p for p in open_ if classify(p) in STAYS),
        **lost_stores(repo),
    }


# ------------------------------------------- stores that went missing (2026-10-15)
SEEN = "seen_stores.json"


def _seen_path(repo: str, root: Optional[str] = None) -> str:
    return os.path.join(root or home(repo), SEEN)


def read_seen(repo: str, root: Optional[str] = None) -> dict:
    """{"seen": {path: {"first_on": day}}, "retired": {path: {"on", "reason"}}}."""
    import json
    p = _seen_path(repo, root)
    if not os.path.exists(p):
        return {"seen": {}, "retired": {}}
    with open(p, encoding="utf-8") as fh:
        d = json.load(fh)
    d.setdefault("seen", {})
    d.setdefault("retired", {})
    return d


def _write_seen(repo: str, d: dict, root: Optional[str] = None) -> None:
    import json
    from adaptive_apex.runtime.durable_replace import replace
    p = _seen_path(repo, root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = f"{p}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, sort_keys=True, indent=1)
    replace(tmp, p)


def note_seen(repo: str, on: str, root: Optional[str] = None) -> int:
    """Record every D/E store now on disk as SEEN, out of the tree, under the
    pair lock (the floors' discipline, CL-240). A store seen again after being
    retired is un-retired. Returns how many paths were new. The nightly calls
    it AFTER reading `drift`, so tonight's loss is judged against what an
    earlier night saw."""
    from adaptive_apex.governance.locked_append import pair_lock
    p = _seen_path(repo, root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with pair_lock(p):
        d = read_seen(repo, root)
        new = 0
        for rel in on_disk(repo, SNAPSHOT):
            if rel not in d["seen"]:
                d["seen"][rel] = {"first_on": on}
                new += 1
            d["retired"].pop(rel, None)
        _write_seen(repo, d, root)
    return new


def retire(repo: str, rel: str, reason: str, on: str, root: Optional[str] = None) -> dict:
    """A person's act: a D/E store that is gone ON PURPOSE stops reading as lost."""
    from adaptive_apex.governance.locked_append import pair_lock
    if not reason.strip():
        raise ValueError("a retirement needs its reason")
    p = _seen_path(repo, root)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with pair_lock(p):
        d = read_seen(repo, root)
        d["retired"][rel] = {"on": on, "reason": reason}
        _write_seen(repo, d, root)
    return d["retired"][rel]


def lost_stores(repo: str, root: Optional[str] = None) -> Dict[str, List[str]]:
    """`lost` and `behind_snapshot` (see `drift`). READS only. No seen record
    and no evidence branch read as nothing lost: there is nothing to have lost
    it against, and the first night writes the seen record."""
    try:
        seen = read_seen(repo, root)
    except (OSError, ValueError, RuntimeError):
        seen = {"seen": {}, "retired": {}}
    man: Dict[str, dict] = {}
    try:
        from adaptive_apex.governance import evidence_snapshot as ES
        tip = ES.newest(repo)
        man = ES.manifest(repo, tip) if tip else {}
    except Exception:
        man = {}
    held = {p: e for p, e in man.items() if classify(p) in SNAPSHOT}
    cands = (set(seen["seen"]) | set(held)) - set(seen["retired"])
    lost = sorted(p for p in cands if not os.path.exists(os.path.join(repo, p)))
    behind = sorted(p for p, e in held.items()
                    if p not in seen["retired"] and os.path.exists(os.path.join(repo, p))
                    and os.path.getsize(os.path.join(repo, p)) < int(e.get("bytes", 0)))
    return {"lost": lost, "behind_snapshot": behind}


def _fixture_dirs_with_live_stores() -> frozenset:
    """The census fixture directories that hold a path read after the census
    into a class that LEAVES git (CL-404)."""
    names = set()
    for p, (cls, _basis) in AFTER_CENSUS.items():
        parts = p.split("/")
        if len(parts) >= 3 and parts[1] in FIXTURE_DIRS and cls in LEAVES:
            names.add(parts[1])
    for prefix, cls, _basis in AFTER_CENSUS_PREFIX:
        parts = prefix.split("/")
        if len(parts) >= 3 and parts[1] in FIXTURE_DIRS and cls in LEAVES:
            names.add(parts[1])
    return frozenset(names)


def on_disk(repo: str, classes=SNAPSHOT) -> List[str]:
    """Files under `data/` ON DISK in `classes`, tracked or not — so a store
    born after the untrack act is snapshotted and watched without anyone
    adding it to a list. Fixture directories are not walked."""
    root = os.path.join(repo, "data")
    out = []
    # CL-404: a fixture directory holding a store read AFTER the census (the
    # receipt chain, in `receipts`) is walked; pruning it hid that store from
    # the snapshot, the ignore block and the `lost` record, whatever its class.
    live_in_fixture = _fixture_dirs_with_live_stores()
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, repo).replace("\\", "/")
        parts = rel_dir.split("/")
        if len(parts) == 2 and parts[1] in FIXTURE_DIRS and parts[1] not in live_in_fixture:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in dirnames if d != "cache"]
        for fn in filenames:
            rel = f"{rel_dir}/{fn}"
            # `.rwlock` (CL-237): `locked_append.pair_lock`'s sidecar, a
            # runtime artefact like `.lock`, was walked and read UNCLASSIFIED
            if fn.endswith((".tmp", ".lock", ".rwlock")) or ".tmp." in fn:
                continue
            if classify(rel) in classes:
                out.append(rel)
    return sorted(out)


def is_live_tree(repo: str) -> bool:
    """Is `repo` the working tree that OWNS its git directory — the one
    whose `data/` holds the live stores?

    FOUND BY RUNNING, 2026-10-12, the same day the route was built: the
    nightly smoke test and the health benchmark run the real nightly in an
    ESTATE COPY with `GIT_DIR` pointed at the REAL `.git`
    (`tests/test_health_nightly_smoke.py`, `health/benchmark.py`
    `make_estate_copy`). The first build let that copy write a snapshot onto
    the real evidence branch — dated by the test's fixed run day, holding
    the copy's stores, which in the benchmark are PLANTED — and leave a
    baseline directory under the real git dir per copy. A copy, a worktree
    or a planted estate is never the live tree: its toplevel is not the
    directory that holds the common git dir."""
    repo = _live_tree_of(repo)
    common = _git(repo, "rev-parse", "--git-common-dir")
    top = _git(repo, "rev-parse", "--show-toplevel")
    if common is None or top is None:
        return False
    common = common.strip()
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    common = os.path.normcase(os.path.abspath(common))
    top = os.path.normcase(os.path.abspath(top.strip()))
    # CL-358 (2026-10-23): an estate copy now carries its OWN repository, a
    # private clone at `<copy>/.git` (`git_env.private_clone`), instead of
    # the live GIT_DIR. Its toplevel holds its common dir, so the test below
    # would read it as live; the clone's mark keeps it what it was — a copy.
    from adaptive_apex.governance.git_env import CLONE_MARK
    if os.path.exists(os.path.join(common, CLONE_MARK)):
        return False
    return os.path.basename(common) == ".git" and os.path.dirname(common) == top


def _live_tree_of(repo: str) -> str:
    """CL-244's release model (addendum 717/783): a RELEASE is a frozen export
    beside the repo whose `data/` is a junction onto the live tree's and which
    has no `.git`. Asked about a release, every reader here answers for the
    live tree its stamp names — the 2026-10-15 inventory found this guard
    otherwise raising "not a git working tree" from a release root, which the
    manager records as NOT JUDGED and fails OPEN. Anything that is not a
    release is its own live tree, exactly as before."""
    try:
        from adaptive_apex.governance import live_root as _LR
        if _LR.is_release(repo):
            return str(_LR.live_root(repo))
    except Exception:
        pass
    return repo


def home(repo: str) -> str:
    """Where F58's OUT-OF-TREE records live: under git's common directory,
    which no working-tree operation touches — `stash --all` and `clean -x`
    included, the two that delete an ignored store (git-stash and git-clean
    documentation; the CL-167 break test reproduced both). One subdirectory
    per working tree, so a worktree's copies never share a floor with the
    live tree's."""
    repo = _live_tree_of(repo)            # a release answers for its live tree
    common = _git(repo, "rev-parse", "--git-common-dir")
    top = _git(repo, "rev-parse", "--show-toplevel")
    if common is None or top is None:
        raise RuntimeError(f"{repo}: not a git working tree")
    common = common.strip()
    if not os.path.isabs(common):
        common = os.path.join(repo, common)
    key = hashlib.sha1(os.path.normcase(os.path.abspath(top.strip())).encode()).hexdigest()[:12]
    return os.path.join(os.path.abspath(common), "amos-live-stores", key)


# ------------------------------------------------------------ .gitignore block
GITIGNORE_BEGIN = "# >>> CL-167 live stores (F58) — generated by tools/evidence_snapshot.py gitignore; do not hand-edit"
GITIGNORE_END = "# <<< CL-167 live stores (F58)"


def gitignore_block(paths) -> str:
    lines = [GITIGNORE_BEGIN,
             "# Ruled 2026-10-12 (ledger addendum 665): these live stores leave git and",
             "# stay at their paths; D and E keep their history as snapshots on the",
             "# evidence/live-stores branch. A leading slash anchors each to the root."]
    # CL-253: each family is ONE pattern line; a path a family covers is never listed besides it
    lines += ["/" + fam[2] for fam in FAMILIES]
    lines += ["/" + p for p in sorted(set(paths)) if family_of(p) is None and "*" not in p]
    lines.append(GITIGNORE_END)
    return "\n".join(lines) + "\n"


def splice_gitignore(text: str, paths) -> str:
    """`text` with the generated block replaced (or appended). Every line
    outside the block is kept byte for byte."""
    block = gitignore_block(paths)
    if GITIGNORE_BEGIN in text:
        head, rest = text.split(GITIGNORE_BEGIN, 1)
        if GITIGNORE_END not in rest:
            raise ValueError(".gitignore carries the CL-167 begin marker without its end")
        tail = rest.split(GITIGNORE_END, 1)[1]
        tail = tail[1:] if tail.startswith("\n") else tail
        return head + block + tail
    sep = "" if text.endswith("\n") or not text else "\n"
    return text + sep + "\n" + block


def ignored_block_paths(text: str) -> List[str]:
    if GITIGNORE_BEGIN not in text:
        return []
    body = text.split(GITIGNORE_BEGIN, 1)[1].split(GITIGNORE_END, 1)[0]
    # a family's pattern line is the generator's own (`FAMILIES`), never a listed path
    return [ln[1:] for ln in body.splitlines() if ln.startswith("/") and "*" not in ln]
