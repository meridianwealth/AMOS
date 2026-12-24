"""The nightly health-checker run — the harness's own runner.

Usage:
    python scripts/run_health_checker.py [--run-on YYYY-MM-DD] [--seed N]

Reads the wall clock ONCE, here at the edge (or takes --run-on), and
threads the value down — no decision path below reads a clock (the
determinism rule). Reads the loops' own ledgers read-only; writes ONLY
under data/health/ (the spec's posture line).

What one run does, in order:
  1. self-test: drills the harness's own suites, records recall into the
     authority ladder (the checker gets checked before it gets authority);
  2. GROUNDED: full deterministic pass over the screening register and the
     KC4 pool via the record resolvers (money/ruling stores — H17 full);
  3. ALIVE: stage observations from the three loops' progress ledgers
     (newest-mtime ages), recorded into measured baselines; deadlines
     enforce themselves once baselines mature (H16);
  4. PRODUCTIVE: chart points for screen yield; constraint receipt;
  5. CORRECT: mutation drill against the toy-station sandbox with a fresh
     seed (H9), planted worlds from the generators;
  6. Crew page rendered from everything above.

Zero KC4: nothing here touches the held-out or registers a trial.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import datetime as _dt
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


from adaptive_apex.health import HEALTH_DATA_DIR
from adaptive_apex.health.authority import AuthorityLadder
from adaptive_apex.health.checkers.alive import (
    AliveBaselines, StageObservation, check_alive)
from adaptive_apex.health.checkers.grounded import Citation, HaltBoard, run_grounded_check
from adaptive_apex.health.crew_page import render_crew_page
from adaptive_apex.health.ledger import CheckReceipt, HarnessLedger
from adaptive_apex.health.record_resolvers import (
    kc4_pool_resolver, screen_verdict_resolver)
from adaptive_apex.health.runbooks import VindicationLedger
from adaptive_apex.health.self_test import run_self_test

#: The three standing loops' progress ledgers — the ALIVE probe's inputs.
LOOP_LEDGERS = {
    "prospecting.loop": "data/prospecting/loop_progress.jsonl",
    "tester.loop": "data/tester/loop_progress.jsonl",
    "creation.loop": "data/loop_state/bg_progress.jsonl",
}

GRADED_CHECKERS = ("GROUNDED", "ALIVE", "PRODUCTIVE", "CORRECT")


#: The loop ledgers' components, as step 3 has always named them.
LOOP_COMPONENTS = {"prospecting.loop": 16, "tester.loop": 38, "creation.loop": 32}


def alive_step(run_on: str, now: float, baselines, root: str = ".") -> list:
    """Step 3, the ADOPTED ALIVE pass: each loop ledger in LOOP_LEDGERS, then
    each store in `store_liveness.ADOPTED_STORES`, judged by `check_alive` on
    the spacing between its own writes (age in days via mtime).

    F211 / CL-780 (b), session A6, 2026-12-03
    (research/R-CL780-2-panel-alarm-four-steps.md, B4; gate
    scripts/mc_cl780_2_panel_alarm.py). THE GAP: the cross-asset panel was
    graded only by HC.store_liveness, which the detector gate refuses (SHADOW,
    never raised), so a panel that stopped advancing while its loop lived
    alarmed nowhere. An adopted store keeps its stage key `store:<path>`, so
    the spacings the shadow pass learned carry over, and the shadow pass
    leaves it out (`store_liveness._wired`). The loop ledgers are judged
    exactly as before. `root` joins each path, for the gate and the tests;
    the nightly runs from the repository root and passes none."""
    from adaptive_apex.health.store_liveness import ADOPTED_STORES, STAGE_PREFIX
    looks = [(stage, path, LOOP_COMPONENTS[stage], stage)
             for stage, path in LOOP_LEDGERS.items()]
    looks += [(STAGE_PREFIX + rel, rel, comp, label)
              for rel, (comp, label) in ADOPTED_STORES.items()]
    out = []
    for stage, path, comp, label in looks:
        full = os.path.join(root, path)
        if not os.path.exists(full):
            continue
        age_days = (now - os.path.getmtime(full)) / 86400.0
        obs = StageObservation(run_on, stage, age_ticks=age_days,
                               queue_len=0, heartbeat_age=age_days,
                               observed_at=now)
        rec, _ = check_alive(obs, baselines, comp, label)
        out.append(rec)
    return out


def run_weekly_heavy(run_on: str, receipts: list, ladder) -> None:
    """The heavy-weekly tier: the harmony direction re-run (20-seed means,
    the provenance's own bases — single seeds are noisy by measurement),
    the governance enforcement-gap scan, and the H31 week reset."""
    import statistics as _stats
    from adaptive_apex.health.checkers.harmony import direction_receipt
    from adaptive_apex.health.checkers.architecture import enforcement_gaps
    from adaptive_apex.governance.ruling_register import RULINGS
    import adaptive_apex.research.design_sims.harmonysim_repro as hsim

    gains, chases = [], []
    for i in range(20):
        r = hsim.harmony_learning(seed=9000 + i)
        gains.append(r["matured_genuine_gain"])
        chases.append(r["chasing_false_multiple"])
    covs_q, covs_n = [], []
    for i in range(20):
        c = hsim.coverage_quota(seed=9100 + i)
        covs_q.append(c["coverage_quota"])
        covs_n.append(c["coverage_none"])
    receipts.append(direction_receipt(
        run_on,
        matured_gain=_stats.fmean(gains),
        chasing_false_multiple=_stats.fmean(chases),
        coverage_with_quota=_stats.fmean(covs_q),
        coverage_without_quota=_stats.fmean(covs_n)))

    binding = [r.ruling_id for r in RULINGS if r.binds]
    gaps = enforcement_gaps(binding)
    receipts.append(CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="ARCH.gaps",
        outcome="GREEN" if not gaps else "AMBER", seed=None,
        inputs_note=f"binding={len(binding)} scan=test-citations-only",
        detail=("every binding ruling has a test citation" if not gaps
                else f"{len(gaps)} binding rulings with no TEST citation "
                f"(refusal/pin enforcement not yet scanned — the spec "
                f"accepts all three): {gaps[:8]}...")))
    # H32 for all three loops' learners, measured from their own logs
    # (creation 2026-09-07; fabric + tester wired 2026-09-08).
    from adaptive_apex.health.learning_health import (
        analyze_creation_learning, analyze_fabric_learning,
        analyze_tester_learning)
    # F4 (2026-09-20): the allocator's learner, its own module.
    from adaptive_apex.health.allocator_learning import analyze_allocator_learning
    for analyze in (analyze_creation_learning, analyze_fabric_learning,
                    analyze_tester_learning, analyze_allocator_learning):
        learn_receipts, _ = analyze(run_on)
        receipts.extend(learn_receipts)

    # F6 (ruled 2026-09-22): H33/H41 escalation by the findings' GAP CLASS.
    # Before this the ladder was dead code - escalate_multilevel and
    # escalation_receipts were called from nowhere, so no class could ever
    # escalate however often it recurred. A class with no ruled process root
    # escalates with root `unmapped`, named, because the ruling says unmapped
    # is a visible state and never a skip. Guarded: escalation never breaks
    # the nightly.
    try:
        from adaptive_apex.health.gap_escalation import receipts as _gap_receipts
        receipts.extend(_gap_receipts(run_on))
    except Exception:                                        # noqa: BLE001
        pass

    # I23 HC-PLANT-WEEKLY (2026-10-03): the sealed-plant judge harness,
    # launched detached under a fresh seed (the run day); the receipts read
    # the newest COMPLETE run — a three-state door tally (a dead door
    # named), power against H2's 0.80 (R-3), and the LEVEL criterion for
    # the holdout leak, which a pass-rate criterion missed at full
    # strength. Guarded: the harness never breaks the nightly.
    try:
        from adaptive_apex.health.plant_weekly import plant_weekly_receipts
        receipts.extend(plant_weekly_receipts(run_on))
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=30,
            component_label="Judge gates 1–5", question_id="HC.plants.doors",
            outcome="ERROR", seed=None, inputs_note="plant_weekly raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))

    # F243 / CL-910 act (c) (R-CL99-4 4c RULED, ledger 10592b6b): the planted
    # exercises protocol items P1.1 and P1.2 name. Each detector reads its
    # plants first; a question the detector gate (H68) has not adopted is
    # asked in shadow. Guarded: never breaks the nightly.
    try:
        from adaptive_apex.health import registration_exercise as _rx
        from adaptive_apex.health.detector_changes import refused_questions as _refused
        in_shadow = set(_refused("."))
        _rx_shadow = []
        if "HC.plants.ex_ante" in in_shadow:
            _rx_shadow.append("HC.plants.ex_ante")
        if "HC.plants.ex_post" in in_shadow:
            _rx_shadow.append("HC.plants.ex_post")
        receipts.extend(_rx.receipts(run_on, ".", shadow=tuple(_rx_shadow)))
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=30,
            component_label="Judge gates 1–5", question_id="HC.plants.ex_ante",
            outcome="ERROR", seed=None, inputs_note="registration_exercise raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))

    ladder.reset_week()   # H31: the false-alarm budget is weekly.


def run_arch_light(run_on: str, receipts: list) -> None:
    """ARCHITECTURE nightly light: append-only snapshots over the
    load-bearing ledgers, orphan-citation scan over the health package."""
    from adaptive_apex.health.checkers.architecture import (
        AppendOnlyMonitor, estate_orphan_citations, orphan_citations,
        stale_exemptions)
    from adaptive_apex.governance.ruling_register import RULINGS
    import collections
    import glob as _glob
    mon = AppendOnlyMonitor()
    # F58 / CL-167 (2026-10-12): every D and E store the ruling takes out of
    # git, not four. Read from the classes ON DISK, so a store born later is
    # watched without a list to edit; whole-file `.json` members are
    # snapshotted but not prefix-checked (they are rewritten whole by
    # design). Measured before widening: 57 of 57 D/E `.jsonl` stores were
    # strict prefix-extensions across every committed version, and the one
    # apparent shrink in the history (bg_regime_proposals, 8482b47) was a
    # commit deleting the tracked store by accident — the hazard itself.
    from adaptive_apex.governance import live_stores as _LS
    live = [p for p in _LS.on_disk(".", _LS.SNAPSHOT) if p.endswith(".jsonl")]
    for p in ("data/trials/kc4_pool.jsonl", "data/prospecting/fabric_ledger.jsonl",
              "data/tester/telemetry.jsonl", "data/health/harness_ledger.jsonl"):
        if p not in live:          # the four it always watched: a missing one is RED
            live.append(p)
    _names = collections.Counter(os.path.basename(p) for p in live)
    for ledger_path in ["MILESTONE_LEDGER.md"] + sorted(live):
        verdict = mon.check_and_update(ledger_path)
        base = os.path.basename(ledger_path)
        qname = base if _names[base] <= 1 else ledger_path[len("data/"):]
        receipts.append(CheckReceipt(
            run_on=run_on, checker="ARCHITECTURE", component_no=48,
            component_label="Shared truth layer",
            question_id=f"ARCH.append_only.{qname}",
            outcome=verdict, seed=None, inputs_note=f"ledger={ledger_path}",
            detail=(("append-only holds" if verdict == "GREEN" else
                     "first sight — snapshot taken" if verdict == "SKIPPED"
                     else f"MUTATION: {ledger_path} history rewritten")
                    # I58 / CL-110: what changed, when anything did
                    + (f" — {mon.last[ledger_path]}" if mon.last.get(ledger_path) else ""))))
    # F58 / CL-167: the WEEKLY snapshot the ruling owes ("weekly and at each
    # addendum"), due from the nightly's own date, never the clock. Git
    # plumbing onto evidence/live-stores only: no working tree, no shared
    # index, no HEAD. A refusal is a receipt, never a crash of the nightly.
    try:
        from adaptive_apex.governance import evidence_snapshot as _ES
        if not _LS.is_live_tree("."):
            # an estate copy or planted run under the real git dir: never a
            # snapshot of its stores (found by running, 2026-10-12)
            outcome, detail = "SKIPPED", "not the live tree: no snapshot is taken here"
        elif _ES.weekly_due(".", run_on):
            snap = _ES.take(".", run_on, reason="weekly (nightly)")
            outcome = "GREEN" if not snap.not_captured else "AMBER"
            detail = (f"snapshot {snap.commit[:12] if snap.commit else 'unchanged'}: "
                      f"{len(snap.captured)} captured, {len(snap.carried)} carried"
                      + (f"; NOT captured {snap.not_captured}" if snap.not_captured else ""))
        else:
            outcome, detail = "GREEN", f"not due: newest snapshot {(_ES.newest('.') or '')[:12]}"
    except Exception as exc:                                  # said, never silent
        outcome, detail = "ERROR", f"could not run: {type(exc).__name__}: {exc}"
    receipts.append(CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="ARCH.evidence_snapshot",
        outcome=outcome, seed=None, inputs_note=f"ref={'refs/heads/evidence/live-stores'}",
        detail=detail))
    # F58 / CL-1072 (R-CL1072-1 PROVISIONAL): export the branch per data area for
    # upload, when its tip moved since the newest export; the newest 7 kept.
    # Written outside the repository; a refusal is a receipt, never a crash.
    try:
        from adaptive_apex.governance import evidence_export as _EX
        if not _LS.is_live_tree("."):
            outcome, detail = "SKIPPED", "not the live tree: no export is written here"
        else:
            ex = _EX.export(".", run_on)
            if ex.folder is None:
                outcome, detail = "GREEN", f"unchanged: tip {(ex.tip or 'none')[:12]} already exported"
            else:
                outcome = "AMBER" if ex.not_exported else "GREEN"
                detail = (f"exported {ex.folder}: changed {ex.changed or 'none'}"
                          + (f"; NOT EXPORTED {sorted(ex.not_exported)}" if ex.not_exported else "")
                          + (f"; pruned {len(ex.pruned)}" if ex.pruned else ""))
    except Exception as exc:                                  # said, never silent
        outcome, detail = "ERROR", f"could not run: {type(exc).__name__}: {exc}"
    receipts.append(CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="ARCH.evidence_export",
        outcome=outcome, seed=None, inputs_note="root=<parent of the live tree>/exports",
        detail=detail))
    # CL-237 (2026-10-14): has the class table come apart from the tree? The
    # table and the ignore block were set once at the untrack act and nothing
    # re-read them: a write-once store was being appended under git, stores
    # no rule claimed sat unread, and stores born later were deletable by the
    # `clean -fd` / `stash -u` the standing rule does not forbid. AMBER, never
    # RED: each finding is a person's act (classify, ignore, untrack, commit),
    # and an AMBER that persists becomes a work order (`receipt_findings`).
    try:
        if not _LS.is_live_tree("."):
            d_out, d_detail = "SKIPPED", "not the live tree: its data/ is not the estate's"
        else:
            # CL-636 (2026-11-12): PROTECT, then read. The night writes the
            # generated block into git's local exclude (untracked), so a store
            # born since is ignored without a person running the generator;
            # the receipt then names only what is still exposed. After the
            # read, `note_seen` records what is on disk (addendum 715's
            # fault candidate 3), all inside `live_stores.nightly_drift`.
            d_out, d_detail = _LS.nightly_drift(".", run_on)
    except Exception as exc:                                  # said, never silent
        d_out, d_detail = "ERROR", f"could not run: {type(exc).__name__}: {exc}"
    receipts.append(CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=48,
        component_label="Shared truth layer", question_id="ARCH.live_store_drift",
        outcome=d_out, seed=None, inputs_note="live_stores.drift over data/ on disk",
        detail=d_detail))
    ids = {r.ruling_id for r in RULINGS}
    # CL-115 (2026-10-07): the scope was the HEALTH PACKAGE, 102 files, so a
    # ruling cited anywhere else was invisible to this receipt -- which is why
    # R-ECON-1 and R-ECON-2 sat unregistered in config/system.yaml and
    # adaptive_apex/runtime/ for 47 days and were found by a session widening
    # this scan BY HAND, not by any standing check. Now 878 files: every .py
    # under adaptive_apex/, scripts/ and tools/, plus config/*.yaml. Markdown
    # stays OUT -- a ratified ruling may be deliberately unregistered there
    # (R-F16-1..3, addendum 625 under the 611 precedent), so a markdown orphan
    # would be WRONG rather than merely noisy. `orphan_citations` is unchanged
    # and still serves its own callers.
    orphans, exempted = estate_orphan_citations(ids)
    stale = stale_exemptions(ids)
    # The register SELF-DECLARES incompleteness ("NOT the full history"),
    # so an id absent from it is not proof of hallucination — it may be a
    # ratified-but-unregistered ruling, which is the R-GOV-1 gap class
    # itself (found live 2026-09-07: R-CL-28, ratified in addendum 196,
    # absent from the machine register). AMBER, named as what it is.
    receipts.append(CheckReceipt(
        run_on=run_on, checker="ARCHITECTURE", component_no=50,
        component_label="Harness itself", question_id="ARCH.orphans",
        outcome="GREEN" if not (orphans or stale) else "AMBER", seed=None,
        inputs_note=("scope=adaptive_apex/, scripts/, tools/ (.py) and "
                     "config/*.yaml; markdown excluded; register "
                     "self-declares partial"),
        detail=(("no citations outside the register" if not orphans else
                 f"ids cited but not in the machine register {orphans} — "
                 "either a hallucinated citation or a ratified ruling "
                 "owed its register entry (the R-GOV-1 class); resolve "
                 "against the ledger before treating as either")
                # Exemptions are NAMED every night, never silent: the
                # unnamed suppression is the one that rots (FSE 2025).
                + (f" || exempt, absence deliberate and recorded: {exempted}"
                   if exempted else "")
                + (f" || STALE EXEMPTION(S), no longer earned — remove: "
                   f"{stale}" if stale else ""))))


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-on", default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--weekly", action="store_true",
                    help="force the heavy-weekly tier (otherwise Sundays)")
    args = ap.parse_args()

    # THE ONE CLOCK READ, at the edge.
    now = time.time()
    run_on = args.run_on or _dt.date.fromtimestamp(now).isoformat()
    seed = args.seed if args.seed is not None else int(now) % (2**31)

    ledger = HarnessLedger()
    ladder = AuthorityLadder()
    board = HaltBoard()
    receipts = []

    # F120 / CL-1029: every step below is stamped into runner.log when it
    # starts and when it finishes (`health/nightly_phases.py`), so a night
    # cut at its limit names the step it was in and where its hours went.
    from adaptive_apex.health.nightly_phases import Steps as _Steps
    _steps = _Steps(time.time)
    _steps.begin()
    _steps.mark("0")
    # 0. F120 / CL-726 (2026-11-16): the nightly ends ITSELF at its task's own
    # limit, read from the scheduler (no new number). On 2026-11-13 a suite it
    # ran hung; the scheduler cut cmd.exe only, and this process and its pool
    # held runner.log for three days, so every later night died at cmd's
    # redirect. The bound names the receipt it had reached, ends the whole
    # tree and exits. research/R-CL726-nightly-orphan-and-silence.md.
    from adaptive_apex.health import nightly_task as _NT
    _nt_info = None                          # kept for the forward record's budget (R-CL880-1 B7)
    try:
        _nt_info = _NT.probe()
        _NT.arm_bound(_nt_info, lambda: _steps.at_cut(receipts))   # CL-1029: the step, its time, the longest
    except Exception as exc:                 # unbounded, as before; said, never fatal
        print(f"CL-726 bound NOT armed: {type(exc).__name__}: {str(exc)[:200]}", flush=True)

    _steps.mark("1")
    # 1. self-test first: authority rests on tonight's measured recall.
    # I02 HC-BOUNDARY (2026-10-02): the drills run in a TEMPORARY root. They
    # were handed the live health root, so `drill_alive` recorded its twenty
    # synthetic samples into the estate's own liveness baselines every night
    # (681 `drill.stage` samples by 2026-10-02). The recall still lands in
    # the live ladder — that is the ladder's job; the drill's scratch does not.
    with tempfile.TemporaryDirectory(prefix="health_selftest_") as drill_root:
        recalls = run_self_test(ladder, drill_root, seed=seed)
    # H12a run-history feed (2026-09-09, addendum 234): the floor's
    # revocation observable was never accumulating — record_run had no
    # caller, so "zero false alarms over N runs" could never be earned
    # OR revoked. Each self-test drill records one run.
    # I10 HC-OUTCOME (2026-10-03): false_alarm was a constant False here
    # because "real false alarms are recorded where they are adjudicated"
    # and no adjudication existed — 24 runs, zero false alarms, on every
    # suite, unmeasured. Now the two records that answer it are read first
    # (a DO_NOTHING act whose reason says the alarm was wrong; an order
    # cleared with no remediation applied, H10's own definition), each
    # charged once to its checker's drill suite, and the run is recorded
    # with the measured value. The storm counter is derived from that
    # ledger's trailing week — it was reset to zero at every load before.
    from adaptive_apex.health.false_alarms import (
        apply_to_ladder, false_alarm_receipt, record_false_alarms)
    _fa_new = record_false_alarms(run_on, ledger.receipts())
    apply_to_ladder(ladder, run_on, _fa_new, recalls)
    receipts.append(false_alarm_receipt(run_on, _fa_new, ladder))
    receipts.append(CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id="Q50.C1",
        outcome="GREEN" if all(r == 1.0 for r in recalls.values()) else "RED",
        seed=seed, inputs_note=f"suites={sorted(recalls)}",
        detail=f"self-test recalls: {recalls}"))

    _steps.mark("2")
    # 2. GROUNDED over the real money/ruling stores.
    # I13 HC-GROUNDED-PASS (2026-10-03): this resolved ONE citation written
    # here by hand — Citation("BTC-USD", "bucket", "approved") — and read
    # "all citations ground" every night about a constant. It now grounds
    # the claims the estate's outputs actually make (each pass's screening
    # PASS and kc4 pass, each registered strategy's instrument) through the
    # same resolvers; a hand-registered row is set aside by name. The
    # finding object is still not carried here: a RED receipt files through
    # the receipt inlet, as every other lens's does.
    # CL-556 (F20, 2026-11-11): the step cannot end the nightly. One NUL line
    # in the KC4 pool raised out of here and every later step never ran;
    # grounded_step names unreadable rows and turns anything still raised
    # into one ERROR receipt.
    from adaptive_apex.health.grounded_live import grounded_step
    _g_receipts, _g_findings = grounded_step(run_on, board)
    receipts.extend(_g_receipts)

    _steps.mark("3")
    # 3. ALIVE from the loops' own ledgers (age in days via mtime), and the
    # adopted stores (F211 / CL-780 (b)): see alive_step.
    receipts.extend(alive_step(run_on, now, AliveBaselines()))

    _steps.mark("4")
    # 4. PRODUCTIVE: the binding constraint. I15 (2026-10-03, ruling
    # R-14): there is no latency ledger, so days lost stays UNMEASURED and
    # the constraint is reported from the creation funnel in the unit it
    # measures — cells killed per gate in its window. An empty list here
    # read "UNMEASURED: no waiting attributed yet" every night while the
    # funnel measured 442 of 481 judged cells dying at one door.
    from adaptive_apex.health.funnel_constraint import funnel_constraint_receipt
    receipts.append(funnel_constraint_receipt(run_on))

    _steps.mark("5")
    # 5. CORRECT: fresh-seeded mutation drill on the REAL data gate.
    # I14 HC-DRILL-REAL (2026-10-03): this drilled `_toy_gate`, seven ifs
    # written here that caught the seven planted defects by their planted
    # field names, and filed "all planted defects caught" as component
    # 17's verdict every night. The real gate (research/data_gate.evaluate,
    # the creation loop's station 1) is drilled now, with the loop's own
    # parameters, and the receipt reports each defect in the gate's own
    # words: refused, waived, or passed — and whether the gate ever
    # claimed to see it.
    from adaptive_apex.health.drill_real import real_drill_receipt
    receipts.append(real_drill_receipt(run_on, seed))

    _steps.mark("6")
    # 6. THE FULL BANK: every wired monitor, one receipt each (2026-09-05).
    from adaptive_apex.health.monitors import (
        MonitorContext, coverage_of, run_all)
    from adaptive_apex.health.backfill import backfill
    ctx = MonitorContext(run_on=run_on, now=now)
    seeded = backfill(ctx)   # idempotent: history seeds baselines once
    if seeded:
        print(f"backfilled {len(seeded)} baselines from ledger history: "
              f"{sum(seeded.values())} samples")
    results = run_all(ctx)
    # I11 HC-HARMONY-NIGHTLY (2026-10-03): the three-ledger reconciliation
    # and the Make -> Prove joint on the loops' own stores, every night —
    # the HARMONY lens had one receipt a week (a simulation's direction).
    from adaptive_apex.health.harmony_nightly import joint_receipts, reconcile_receipt
    receipts.append(reconcile_receipt(run_on))
    receipts.extend(joint_receipts(run_on))
    # I09 HC-READ-ATTEST (2026-10-03): what the capped reads covered.
    from adaptive_apex.health.monitors import read_attestation
    from adaptive_apex.health.read_attest import read_attest_receipt
    receipts.append(read_attest_receipt(run_on, read_attestation(ctx)))
    lens_map = {"C": "CORRECT", "A": "ALIVE", "G": "GROUNDED",
                "P": "PRODUCTIVE"}
    for res in results:
        comp_no = int(res.qid.split(".")[0][1:])
        lens = lens_map[res.qid.split(".")[1][0]]
        from adaptive_apex.health.question_bank import COMPONENTS
        receipts.append(CheckReceipt(
            run_on=run_on, checker=lens, component_no=comp_no,
            component_label=COMPONENTS[comp_no][0], question_id=res.qid,
            outcome=res.outcome, seed=None,
            inputs_note=res.inputs_note or "see detail",
            detail=res.detail))
    mon_cov = coverage_of(results)

    _steps.mark("6b")
    # 6b. I03 HC-STALE-INPUT (2026-10-02): a dated input named in code that
    # has a newer sibling on disk. Three monitors read a September universe
    # snapshot for a month and nothing asked.
    from adaptive_apex.health.stale_inputs import stale_input_receipt
    receipts.append(stale_input_receipt(run_on, ".")[0])

    _steps.mark("6c")
    # 6c. I04 HC-BASELINE-PURGE (2026-10-02): is every liveness sample an
    # observation of the estate? 708 of 1,231 were not — a drill's and a
    # test's — and one deadline read 321 days.
    from adaptive_apex.health.baseline_integrity import integrity_receipt
    receipts.append(integrity_receipt(run_on))

    _steps.mark("6d")
    # 6d. I34 HC-ROW-INTEGRITY (2026-10-02): every row of every store the
    # loops fill parses, a store recorded as never repeating does not
    # repeat, and no date is after the run day. The benchmark planted all
    # three and the nightly said nothing about any.
    # A question the detector gate (H68, I21) has not adopted is asked in
    # shadow: it measures and may not alarm.
    from adaptive_apex.health.detector_changes import refused_questions
    in_shadow = set(refused_questions("."))
    from adaptive_apex.health.row_integrity import row_integrity_receipts
    _row_shadow = []
    if "HC.row.parse" in in_shadow:
        _row_shadow.append("HC.row.parse")
    if "HC.row.repeat" in in_shadow:
        _row_shadow.append("HC.row.repeat")
    if "HC.row.future" in in_shadow:
        _row_shadow.append("HC.row.future")
    receipts.extend(row_integrity_receipts(run_on, shadow=tuple(_row_shadow)))

    _steps.mark("6e")
    # 6e. I33 HC-SNAPSHOT-FRESH (2026-10-02): every store no component is
    # wired to, judged on the measured spacing between its own rewrites.
    from adaptive_apex.health.store_liveness import store_liveness_receipt
    receipts.append(store_liveness_receipt(
        run_on, now, shadow="HC.store_liveness" in in_shadow)[0])

    _steps.mark("6f")
    # 6f. I16 HC-DOOR-TALLY and I17 HC-VERDICT-REPLAY (2026-10-02): every
    # door record in the row stores - has it ever rejected, is its value
    # compared with itself, does its verdict follow from what it stored.
    from adaptive_apex.health.door_records import door_receipts
    receipts.extend(door_receipts(run_on))

    _steps.mark("6g")
    # 6g. I05 HC-CLOSURE-SCRIPTS (2026-10-02): is each running loop on the
    # code now on disk? Asked with the daemon manager's own fingerprint.
    from adaptive_apex.health.daemon_code import daemon_code_receipt
    receipts.append(daemon_code_receipt(run_on))

    _steps.mark("6h")
    # 6h. I20 HC-TWO-OWNER (2026-10-02): relations between stores, learned
    # from the stores, named when one breaks - two owners that disagree, an
    # id that joins to nothing, a unit that never came out.
    from adaptive_apex.health.store_invariants import store_relations_receipt
    receipts.append(store_relations_receipt(run_on)[0])

    _steps.mark("6i")
    # 6i. I10 HC-OUTCOME, the repeat-failure half (2026-10-02): a station
    # whose return code is non-zero cycle after cycle.
    from adaptive_apex.health.repeat_failure import repeat_failure_receipt
    receipts.append(repeat_failure_receipt(run_on))

    _steps.mark("6j")
    # 6j. I19 HC-REACH (2026-10-02): a module or a function that has joined
    # what nothing running reaches. The backlog is recorded, not re-alarmed.
    from adaptive_apex.health.reach import reach_receipt
    _reach_r, _reach_got = reach_receipt(run_on, shadow="HC.reach" in in_shadow)
    receipts.append(_reach_r)
    # F20 / CL-1141: index accuracy against matured truth (component 8), and tonight's dated presence
    # counts, the truth the fabric index and pass_yield will be scored against. Never breaks the nightly.
    try:
        from adaptive_apex.health.index_accuracy import index_accuracy_receipt, record_presence_deltas
        record_presence_deltas(run_on, ".")
        receipts.append(index_accuracy_receipt(
            run_on, ".", shadow="HC.learning.index_accuracy" in in_shadow))
    except Exception as _ia_exc:
        receipts.append(CheckReceipt(
            run_on=run_on, checker="PRODUCTIVE", component_no=8, component_label="Attention index",
            question_id="HC.learning.index_accuracy", outcome="ERROR", seed=None,
            inputs_note="index_accuracy",
            detail=f"the index accuracy reading raised: {type(_ia_exc).__name__}: {_ia_exc}"[:300]))
    # F20 / CL-1339: the runtime cross-check, run every night against tonight's static census: a module
    # static reach calls unreached that a standing root executed is a proof of a static miss.
    try:
        from adaptive_apex.health.runtime_reach import runtime_reach_receipt
        receipts.append(runtime_reach_receipt(
            run_on, _reach_got.get("unreached") or (), shadow="HC.reach.runtime" in in_shadow))
    except Exception as _rr_exc:
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=50, component_label="Harness itself",
            question_id="HC.reach.runtime", outcome="ERROR", seed=None, inputs_note="runtime_reach",
            detail=f"the runtime cross-check raised: {type(_rr_exc).__name__}: {_rr_exc}"[:300]))

    _steps.mark("6k")
    # 6k. I18 HC-BLANK-FIELD (2026-10-02): a slot every row carries and no
    # row fills. The backlog is recorded; what joins it is named.
    from adaptive_apex.health.blank_fields import blank_field_receipt
    receipts.append(blank_field_receipt(
        run_on, shadow="HC.blank_field" in in_shadow)[0])

    _steps.mark("6l")
    # 6l. I36 HC-FIELD-REACH (2026-10-02): a field a store carries that no
    # code and no page reads. The backlog is recorded; what joins it is named.
    from adaptive_apex.health.field_reach import field_reach_receipt
    receipts.append(field_reach_receipt(
        run_on, shadow="HC.field_reach" in in_shadow)[0])

    _steps.mark("6m")
    # 6m. I22 HC-FRESHNESS-WIRE (2026-10-03): the freshness module's answer,
    # per vendor, in missing bars against each venue's calendar.
    from adaptive_apex.health.freshness_wire import freshness_receipt
    receipts.append(freshness_receipt(run_on))

    _steps.mark("6n")
    # 6n. I38b HC-PROTOCOL-LENS (2026-10-04): the estate graded against the
    # EXTERNAL protocol reference, item by item, on reach (6j's census,
    # recomputed above) and exercise (the harness ledger's newest receipts
    # before tonight's). In shadow until the detector gate adopts it on
    # benchmark class K17.
    from adaptive_apex.health.protocol_lens import protocol_receipts
    receipts.extend(protocol_receipts(
        run_on, shadow="HC.protocol" in in_shadow))

    _steps.mark("6o")
    # 6o. I38c HC-STAGE-PLANTERS (2026-10-04): a planted truth per stage
    # (screen, pilot, intake, allocator) against the REAL stage function in
    # a temporary root, with its honest twin; a probe the stage admits is a
    # design absence demonstrated.
    from adaptive_apex.health.stage_plants import stage_plant_receipts
    receipts.extend(stage_plant_receipts(
        run_on, shadow="HC.stage" in in_shadow))

    _steps.mark("6p")
    # 6p. I38d HC-UNVERIFIED-FIGURES (2026-10-04): every published metric
    # block classified by its falsifier — the forward-evidence block the
    # T2 status already carries; a block with none is named.
    from adaptive_apex.health.unverified_figures import unverified_receipt
    receipts.append(unverified_receipt(run_on))

    _steps.mark("6q")
    # 6q. I38e HC-STRUCTURE (2026-10-04): functions longer than any
    # ordinary function here, with stages sharing one frame; the backlog
    # recorded, what joins it named.
    from adaptive_apex.health.structure import structure_receipt
    receipts.append(structure_receipt(
        run_on, shadow="HC.structure" in in_shadow)[0])

    _steps.mark("6r")
    # 6r. I56 HC-COMPONENT-VET (2026-10-05, CL-104): the components F17 cannot
    # join are VETTED by reach before any is reported as unimplemented; only a
    # vetted absence or an unwired build is raised. Reads 6j's census.
    from adaptive_apex.health.component_vetting import vetting_receipt
    receipts.append(vetting_receipt(
        run_on, shadow="HC.components.vetted" in in_shadow)[0])

    _steps.mark("6s")
    # 6s. I52 HC-GOV-INTERVAL (2026-10-05, CL-93): every self-resolved ruling
    # awaiting the owner's confirm, with its age, and AMBER where the sitting
    # cannot see it. In shadow until a sitting has scored a provisional.
    from adaptive_apex.health.governance_interval import interval_receipt
    receipts.append(interval_receipt(
        run_on, ".", shadow="HC.governance.interval" in in_shadow))

    _steps.mark("6t")
    # 6t. I51 HC-ARCH-DRIFT (2026-10-05): the reverse lens — a constant whose
    # comment claims its value from a ruling, H-rule or ARCH-06 section is
    # checked against that owner's text; a titled ruling id against the ruling
    # it names. In shadow until an unseen instance is caught.
    from adaptive_apex.health.cited_values import cited_values_receipt
    receipts.append(cited_values_receipt(
        run_on, ".", shadow="HC.arch.cited_values" in in_shadow)[0])

    _steps.mark("6t-b")
    # 6t-b. F20 / CL-92 (2026-11-20): the same drift read from the RULING. A
    # declared binding from each ruled figure to every site that carries it,
    # both ways: the ruling in force and still saying the quoted words, each
    # site holding the figure. Born in shadow (no unseen instance yet).
    from adaptive_apex.health.ruled_figures import ruled_figures_receipt
    receipts.append(ruled_figures_receipt(
        run_on, ".", shadow="HC.arch.ruled_figures" in in_shadow)[0])

    _steps.mark("6t-c")
    # 6t-c. F246 / CL-920 (2026-11-20): is a binding ruling's enforcement
    # PROVEN by a recorded plant, or only spelled in a test file? Reads the
    # whole-id links from each ruling to test nodes and code functions and
    # the plants recorded by scripts/run_ruled_behaviour.py. AMBER when a
    # recorded proof regressed, went stale, or a declared plant no longer
    # applies; the unreached and unplanted are counted, never graded. It
    # runs no test and breaks no code. Born in shadow.
    from adaptive_apex.health.ruled_behaviour import ruled_behaviour_receipt
    receipts.append(ruled_behaviour_receipt(
        run_on, ".", shadow="HC.arch.ruled_behaviour" in in_shadow,
        self_killed=True)[0])               # F246 / CL-920 E-C (addendum 1591): reported, never graded

    _steps.mark("6t-d")
    # 6t-d. F263 / CL-989 (2026-12-02, PROVISIONAL R-CL989-2): is a ruled
    # experiment's window over with its reserved exit decision undecided?
    # Reads each declared store under the live root and this tree's ledger;
    # decides nothing, acts on no experiment. Born in shadow.
    try:
        from adaptive_apex.governance import experiment_exits as _EE, live_root as _ee_lr
        receipts.append(_EE.receipt(
            run_on, _ee_lr.live_root("."),
            open("MILESTONE_LEDGER.md", encoding="utf-8", errors="replace").read(),
            shadow="HC.governance.experiment_exit" in in_shadow))
    except Exception as _ee_exc:            # noqa: BLE001 - named on the run's output, never silent
        print(f"EXPERIMENT EXITS ({run_on}): could not be read — {type(_ee_exc).__name__}: {_ee_exc}")
    # F256 / CL-944: the record is RENEWED here. The plants due tonight (new,
    # a moved site or node set, a flake, or a week old) are run by ONE
    # detached scripts/run_ruled_behaviour.py --due of HEAD, only on the live
    # tree and never beside a running one; its rows go to the live store
    # data/health/ruled_behaviour_reruns.jsonl and tomorrow's receipt reads
    # them. The nightly never waits on it and never goes down with it.
    try:
        from adaptive_apex.health.ruled_behaviour import due_now, start_due_rerun
        _rb_started, _rb_why = start_due_rerun(".", run_on=run_on, n_due=len(due_now(".", run_on)))
        print(f"RULED-BEHAVIOUR RENEWAL ({run_on}): {'STARTED' if _rb_started else 'not started'} — {_rb_why}")
    except Exception as _rb_exc:
        print(f"RULED-BEHAVIOUR RENEWAL ({run_on}): could not be started — {type(_rb_exc).__name__}: {_rb_exc}")

    _steps.mark("6v")
    # 6v. F24 / CL-99 (2026-10-08): `series/provenance.py` gets its first
    # reader on the creation path. Is each cached series the series its own
    # record describes, and is any of them loaded PAST the prefix R-TB-4
    # trusts? Born in shadow (H68) - the counts are on the record from the
    # first night either way, which is the point: 143 malformed records and
    # 315 series over the prefix were invisible because nothing asked.
    from adaptive_apex.series.cache_provenance import provenance_receipt
    receipts.append(provenance_receipt(
        run_on, ".", shadow="HC.data.series_provenance" in in_shadow)[0])

    _steps.mark("6v2")
    # 6v2. F43 / CL-873 (2026-11-19): did R-TB-4 REACH the cells the sweep
    # fitted? The loop's own fold (data/loop_state/bg_trusted_prefix.json)
    # named 1,120 of 2,518 cells it could not reach for 15 days and nothing
    # read it (CL-864). AMBER on any record/series disagreement or on the
    # record going dark. Born in shadow (H68).
    from adaptive_apex.health.trusted_prefix_reach import (
        trusted_prefix_reach_receipt)
    receipts.append(trusted_prefix_reach_receipt(
        run_on, ".", shadow="HC.data.trusted_prefix_reach" in in_shadow)[0])

    _steps.mark("6v3")
    # 6v3. F195 / CL-761 (2026-11-19): has the PAPER BOOK gone silent? Two
    # questions over data/tester/telemetry.jsonl. faults: each strategy's
    # LATEST word by cycle, STALE/BLOCKED/STUCK named with the engine's reason
    # (an admission with no first bar is graced for the stale limit). drought:
    # the timing book's no-trade run against each strategy's replay rate, and
    # the whole record's trades against those rates. AMBER only. Born in
    # shadow (H68).
    from adaptive_apex.health.paper_book import paper_book_receipts
    _pb_shadow = []
    if "HC.paper_book.faults" in in_shadow:
        _pb_shadow.append("HC.paper_book.faults")
    if "HC.paper_book.drought" in in_shadow:
        _pb_shadow.append("HC.paper_book.drought")
    receipts.extend(paper_book_receipts(run_on, ".", shadow=tuple(_pb_shadow)))

    _steps.mark("6u")
    # 6u. CL-20, the general form (2026-10-07, F20 / L14): has each of the
    # checker's OWN questions ever come out the other way — live, or under a
    # benchmark plant? UNPROVEN is named, never called broken; a GREEN streak
    # is not evidence (research/R-F20-health-estate.md). Born in shadow.
    from adaptive_apex.health.question_proof import question_proof_receipt
    receipts.append(question_proof_receipt(
        run_on, ".", shadow="HC.discrimination.questions" in in_shadow)[0])

    _steps.mark("6v")
    # 6v. F20 / CL-1214 (PROVISIONAL R-CL1214-1): the fault-class benchmark is LAUNCHED detached on the
    # weekly-heavy boundary, from the live tree only (its own estate copies run this nightly on the same date
    # and must not launch it again), and its age per class is read every night. Born in shadow (H68).
    # Guarded: the benchmark never breaks the nightly.
    try:
        from adaptive_apex.health.benchmark import stores_are_live as _bm_live
        from adaptive_apex.health.benchmark_cadence import nightly_receipts as _bm_receipts
        from adaptive_apex.health.scheduler import is_weekly_boundary as _bm_weekly
        receipts.extend(_bm_receipts(
            run_on, ".", weekly=_bm_weekly(run_on), shadow="HC.benchmark.age" in in_shadow,
            do_launch=_bm_live(os.path.abspath("."))))
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=50, component_label="Harness itself",
            question_id="HC.benchmark.age", outcome="ERROR", seed=None,
            inputs_note="benchmark_cadence raised", detail=f"could not run: {type(exc).__name__}: {exc}"))

    _steps.mark("6w")
    # 6w. F53 / CL-154 (2026-10-08): the CURRENT milestone's done-measures,
    # each read from its own record with its date - MET, NOT_MET, or
    # UNMEASURED with the reason and the distance; rows, never a tally. The
    # receipt's colour is the SCORER's soundness against the contract, never
    # the distance. Born in shadow (H68). Appends data/health/milestone_scores.jsonl.
    # F53 / CL-747 (2026-11-17): S1-4's evidence is the M14 gate run, which
    # nothing scheduled ever produced, so S1-4 aged past its shelf life and
    # stayed STALE. Re-run it (out of process) when the newest run is a week
    # old, before the scorer reads it; every attempt is a row of
    # data/gate/refresh_log.jsonl and a failure never stops the nightly.
    from adaptive_apex.scenarios.gate_refresh import refresh as _gate_refresh
    _gate_refresh(".", run_on)
    from adaptive_apex.health.milestone_score import milestone_receipt
    receipts.append(milestone_receipt(
        run_on, ".", shadow="HC.milestone.stage_exit" in in_shadow)[0])

    _steps.mark("6x")
    # 6x. Ruling 3 under ledger addendum 665 (2026-10-09): did every commit
    # dated run_on come through tools/safe_commit.py? The route stamps the
    # trailer `Commit-Route: safe_commit`; a commit without it after the
    # route's adoption is a BYPASS - SEEN, never blocked (a git hook was
    # measured and rejected: research/R-SITTING-K4-AND-COMMIT-ROUTE.md).
    # Born in shadow (H68).
    from adaptive_apex.health.commit_route import commit_route_receipt
    receipts.append(commit_route_receipt(
        run_on, ".", shadow="HC.governance.commit_route" in in_shadow)[0])

    # F118 / CL-990 (2026-12-01): CL-423 (C)'s ruled trigger, "the first
    # TIMEOUT under a three-times budget re-opens CL-423" (addendum 984), read
    # from the verdict store per budgeted gate. Changes no budget and no
    # verdict. Born in shadow (H68). Guarded: never breaks the nightly.
    try:
        from adaptive_apex.health.gate_budgets import budget_breach_receipt
        receipts.append(budget_breach_receipt(
            run_on, ".", shadow="HC.gates.budget_breach" in in_shadow)[0])
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=50,
            component_label="Harness itself", question_id="HC.gates.budget_breach",
            outcome="ERROR", seed=None, inputs_note="gate_budgets raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))

    # F236 / CL-1551 and CL-1518 (2026-12-22, PROVISIONAL R-CL1518-1): every
    # declared landing exception on a research note (CL-863's four-step line,
    # CL-1518's empty graded leg) still lacking a leg, aged from its first
    # commit; AMBER past DECLARED_MAX_AGE_DAYS. Born in shadow (H68). Guarded.
    try:
        from adaptive_apex.health.declared_exceptions import declared_exceptions_receipt
        receipts.append(declared_exceptions_receipt(
            run_on, ".", shadow="HC.research.declared_exceptions" in in_shadow)[0])
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CAPABILITY", component_no=50,
            component_label="Harness itself", question_id="HC.research.declared_exceptions",
            outcome="ERROR", seed=None, inputs_note="declared_exceptions raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))

    # F01 / CL-1671 (2026-12-24, session A12): the nightly replay of judged rows
    # (scripts/replay_nightly.py, CL-1294) had no checker reading its record. AMBER
    # on a CODE flip, a NONDETERMINISTIC row (every input recorded) or a replay
    # failing on today's code; pre-CL-1269 manifests (no reservation recorded)
    # counted apart, quiet. Born in shadow (H68). Guarded.
    try:
        from adaptive_apex.health.replay_reading import replay_reading_receipt
        receipts.append(replay_reading_receipt(
            run_on, ".", shadow="HC.replay.judged_rows" in in_shadow))
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="CORRECT", component_no=41,
            component_label="Promotion judge", question_id="HC.replay.judged_rows",
            outcome="ERROR", seed=None, inputs_note="replay_reading raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))

    _steps.mark("6y")
    # 6y. F66 / CL-205 (2026-10-12): the artifacts folder is append-only by
    # standing rule and nothing watched it - 27 committed records lost a word
    # or were deleted in its history, 12 in one plain commit, each found by
    # reading. Every commit that changed a committed record, and the working
    # tree against HEAD, judged by the ledger monitor's own rule
    # (architecture.record_change); losses before the census cut are counted,
    # not raised. Born in shadow (H68).
    from adaptive_apex.health.artifact_records import artifact_records_receipt
    receipts.append(artifact_records_receipt(
        run_on, ".", shadow="HC.arch.artifact_records" in in_shadow)[0])

    _steps.mark("6z")
    # 6z. F77 / CL-248 (2026-10-14): R5's yearly breadth record (addendum 533,
    # ratified 2026-10-03: "measured yearly ... may never fall") had no
    # scheduler. Due ANCHORED to the first record; on the first night a period
    # is open and unrecorded the record is TAKEN (the tool in a subprocess,
    # ~22 s once a year), write-once and point in time; RED past the grace.
    # The take runs in shadow too - only the colour is capped (H68). An estate
    # copy never takes it.
    from adaptive_apex.health.breadth_schedule import breadth_record_receipt
    from adaptive_apex.governance import live_stores as _LS77
    receipts.append(breadth_record_receipt(
        run_on, ".", live=_LS77.is_live_tree("."),
        shadow="HC.breadth.record" in in_shadow)[0])

    _steps.mark("6zf")
    # 6zf. F101 / CL-346 (RULED addendum 837): do the readers of a per-order
    # fixed fee - the evidence sizer, T2's restatement, creation - carry the
    # SAME flat at each one's size? Paper's share is T2's by ruling 737
    # condition 2. Reads the T2 status store; born in shadow (H68).
    from adaptive_apex.health.cost_parity import fixed_fee_parity_receipt
    receipts.append(fixed_fee_parity_receipt(
        run_on, ".", shadow="HC.cost.fixed_fee_parity" in in_shadow)[0])

    _steps.mark("6za")
    # 6za. F91 / CL-305 (2026-10-17, addendum 773): is every handed build being
    # FINISHED by its session? STALL (no progress for N run days), ORPHAN (an
    # open row in a closed cluster), RELEASED_OPEN (the claim let go with rows
    # open) and REOPENED (a closed assignment the verifier no longer passes,
    # reopened on the ledger - the ruled act, done in shadow too; never in an
    # estate copy). Born in shadow (H68); only the colour is capped.
    from adaptive_apex.health.assignment_health import assignments_receipts
    receipts.extend(assignments_receipts(
        run_on, ".", live=_LS77.is_live_tree("."),
        shadow="HC.governance.assignments" in in_shadow))

    _steps.mark("6zg")
    # 6zg. F108 / CL-379 (2026-10-23): is the CURRENT release still on the
    # interpreter and packages it was gated on, and does that interpreter
    # hold the committed requirements.lock? A `pip install -U` between two
    # adoptions changes what the loops compute with no commit; the release
    # tool sees it only at the next adopt. One probe of the recorded
    # interpreter (under a second). Born in shadow (H68).
    from adaptive_apex.health.environment_pins import environment_receipt
    receipts.append(environment_receipt(
        run_on, ".", shadow="HC.release.environment" in in_shadow))

    _steps.mark("6zh")
    # 6zh. F109 / CL-367 (2026-10-26, option A compensation 3 as RULED in
    # addendum 874): every adopt or rollback with no matching ruling, and
    # every place the release state, the release-acts chain, the current
    # junction and the stamps contradict each other. The receipt anchors the
    # chain's head, so the next night sees a rewrite. One git show of the
    # committed ledger (~0.2 s) and a read of three small records. Born in
    # shadow (H68).
    from adaptive_apex.health.release_authority import authority_receipt
    receipts.append(authority_receipt(
        run_on, ".", shadow="HC.release.authority" in in_shadow))

    _steps.mark("6zi")
    # 6zi. F119 / CL-427 (2026-10-28, ARCH-06 §28.B/C/E v1.7, R-GIT-3 ruled
    # in addendum 931): the live-ready line. FIRST the receipt — the ref, the
    # tags, the promotion chain and the release stamps must agree, and the
    # newest attempt names the day (a failed one, or none in two run days,
    # is a RED day). THEN tonight's attempt of the committed HEAD is started
    # DETACHED (about an hour; the nightly never waits on it, and only the
    # live tree starts one), so tomorrow's receipt reads it. Born in shadow
    # (H68).
    from adaptive_apex.health.release_promotion import promotion_receipt, start_daily_attempt
    receipts.append(promotion_receipt(
        run_on, ".", shadow="HC.release.promotion" in in_shadow))
    # F257 / CL-1087 (R-CL1087-1 PROVISIONAL): the machine probe, once a night, BEFORE the batch launch and the
    # promotion attempt: a fixed CPU and FILE workload timed with the load at that instant, holding no gate slot, one
    # line to data/health/machine_probe.jsonl. HC.gates.budget_breach reads it as a vote; it never takes the nightly
    # down. The clock is read here, at the edge (S8).
    try:
        from adaptive_apex.governance import live_tree as _LT2
        if _LT2.is_live_tree("."):
            from adaptive_apex.health import machine_probe as _MP
            _mp = _MP.record(".", run_on, time.monotonic)
            print(f"MACHINE PROBE ({run_on}): CPU {_mp['cpu_s']} s, FILE {_mp['file_s']} s, load {_mp['load']}")
    except Exception as _exc:                     # never takes the nightly down
        print(f"MACHINE PROBE ({run_on}): not run — {type(_exc).__name__}: {_exc}")
    # F257 / CL-946: the batched-close shadow's nightly launch (867cf91e) is REMOVED (section 41, R-CL946-6): it ran
    # inside the promotion's window on 12-05 and 12-07 (HARM STOP 3c372d81). The health watcher launches it in the
    # promotion's free window instead (`scripts/run_health_watcher.py`).
    try:
        _started, _why = start_daily_attempt(".", ".", run_on=run_on)
        print(f"PROMOTION ATTEMPT ({run_on}): {'STARTED' if _started else 'not started'} — {_why}")
    except Exception as _exc:                     # never takes the nightly down
        print(f"PROMOTION ATTEMPT ({run_on}): could not be started — {type(_exc).__name__}: {_exc}")

    _steps.mark("6zi2")
    # 6zi2. F119 / CL-1303, CL-1302 (2026-12-18): could a rollback be taken tonight, and would it restore
    # every loop? The previous release and its interpreter verified, the swap rehearsed on a COPY of the
    # state and chain (no junction made), and the newest one-pass runs of the pair compared loop by loop.
    # About 7 s. Born in shadow (H68).
    from adaptive_apex.health.release_promotion import rollback_receipt
    receipts.append(rollback_receipt(
        run_on, ".", shadow="HC.release.rollback" in in_shadow))

    _steps.mark("6zj")
    # 6zj. F119 / CL-429 (ARCH-06 §28.F(iii) v1.7, addendum 932): the board's
    # bound trees against the trees git knows — a bound tree removed or moved
    # by hand, a session tree nobody is bound to, a tree holding a junction.
    # One `git worktree list` and a walk of each linked tree's top levels.
    # Born in shadow (H68).
    from adaptive_apex.health.release_promotion import trees_receipt
    receipts.append(trees_receipt(
        run_on, ".", shadow="HC.governance.bound_trees" in in_shadow))

    _steps.mark("6zj2")
    # 6zj2. F119 / CL-649 (ARCH-06 §28.F(iii) v1.7, addendum 932): every routed
    # commit's declared session (Commit-Session) against the session the route
    # observed running it (Session-Observed, CL-643), over a week of history.
    # One git log. Born in shadow (H68).
    from adaptive_apex.health.release_promotion import identity_receipt
    receipts.append(identity_receipt(
        run_on, ".", shadow="HC.governance.session_identity" in in_shadow))

    _steps.mark("6zk")
    # 6zk. F120 / CL-434 (C) (RULED, addendum 954): THIS nightly's own
    # scheduled task — its limit, and the result of its last COMPLETED run as
    # the health watcher recorded it between nights (tonight's start has
    # already overwritten last night's result in the scheduler). A non-zero
    # result is named; 0x41306 is the cut at the limit. One PowerShell probe
    # (~1.6 s). The report prints it as the NIGHTLY TASK line. Born in shadow
    # (H68).
    from adaptive_apex.health.nightly_task import task_receipt
    receipts.append(task_receipt(
        run_on, ".", shadow="HC.nightly.task_result" in in_shadow)[0])
    # F120 / CL-1476 (R-CL1476-1, PROVISIONAL): each run-room command's worst duration against its own limit - the
    # emit CMD-006 runs, as the watcher sampled it under the current release, and every runner's runs. AMBER past a
    # third of the limit, RED at it. Born in shadow (H68). research/R-CL1476-command-headroom.md.
    try:
        from adaptive_apex.health.command_headroom import headroom_receipt
        receipts.append(headroom_receipt(run_on, ".", shadow="HC.command.headroom" in in_shadow)[0])
    except Exception as exc:                 # a question never takes the nightly down; said
        print(f"CL-1476 headroom receipt not filed: {type(exc).__name__}: {str(exc)[:200]}", flush=True)

    _steps.mark("6zl")
    # 6zl. F193 / CL-748 (2026-11-19): H45's gate measurement (ratified,
    # addendum 222) was built and never called. One receipt per gate - the
    # seven G1 doors, G1, KC4 and the final verdict - with its false-
    # negative and false-positive rates over the newest sound sealed-plant
    # seeds, as few as reach the ruled floor; SKIPPED below it. The truth is
    # the PLANTS' (live cells carry none) and every receipt says so. A
    # measurement is information: it never alarms (H45). Reads a few hundred
    # rows; guarded so it never takes the nightly down.
    try:
        from adaptive_apex.health.gate_measurement import measurement_receipts
        receipts.extend(measurement_receipts(run_on, "."))
    except Exception as _exc748:                              # noqa: BLE001
        print(f"H45 GATE MEASUREMENT ({run_on}): could not run - {type(_exc748).__name__}: {_exc748}")
    # F230 / CL-880: H45's LIVE half. One receipt per G1 door, G1 and the
    # final verdict from the newest forward record of the judged cells
    # (`scripts/forward_follow_record.py`): the forward SEPARATION of what the
    # gate refused from what it passed, never a false-negative rate (a forward
    # record cannot label one cell at today's depth; research/R-CL880). One
    # SKIPPED receipt while no record exists. Reads one JSON file; never alarms.
    try:
        from adaptive_apex.health.forward_separation import live_receipts
        receipts.extend(live_receipts(run_on, "."))
    except Exception as _exc880:                              # noqa: BLE001
        print(f"H45 LIVE SEPARATION ({run_on}): could not run - {type(_exc880).__name__}: {_exc880}")

    _steps.mark("6zl-b")
    # 6zl-b. F14 / CL-787 (G36 HC-DQ-SLO-WIRE, ratified in addendum 570,
    # built 2026-11-20): the vendor SLO COUNTING. `vendor_slo.aggregate` had
    # no caller but a scenario, so the dated counts G04's threshold is to be
    # derived from never accrued. One row per complete UTC day and per
    # (vendor, endpoint), every missed day caught up; the line is printed.
    # A count only: no threshold, no alarm and no receipt, per the ruling.
    # The day is this run's own clock read above, in UTC, or --run-on.
    try:
        from adaptive_apex.health import vendor_slo_counts as _vsc
        _vsc_as_of = args.run_on or _dt.datetime.fromtimestamp(
            now, _dt.timezone.utc).date().isoformat()
        _vsc_rec = _vsc.record(".", _vsc_as_of)
        print(_vsc_rec["line"])
        if _vsc_rec["reason"]:
            print(f"VENDOR SLO COUNT ({run_on}): {_vsc_rec['reason']}")
    except Exception as _exc787:                              # noqa: BLE001
        print(f"VENDOR SLO COUNT ({run_on}): could not run - {type(_exc787).__name__}: {_exc787}")

    _steps.mark("6zm")
    # 6zm. F193 / CL-781 (I57 HC-LENS-RECORD, 2026-11-19): the break-test
    # lens's skim and misclassification rates, each with its denominator,
    # beside the two thresholds X24 ratified (read from
    # config/delegation_interval.yaml); UNMEASURED below the floor of 30; the
    # misclassification rate a LOWER BOUND; every section-25-inadmissible row
    # named and never counted. One small file read. Born in shadow (H68).
    from adaptive_apex.health.lens_record import lens_receipt
    receipts.append(lens_receipt(
        run_on, ".", shadow="HC.governance.lens_record" in in_shadow))

    _steps.mark("6zm2")
    # 6zm2. F193 / CL-1139, CL-1210 (2026-12-21, R-CL1139-1 and R-CL1210-1
    # PROVISIONAL): R-F08-2's re-open condition read every night on the rows
    # the GATE decided, its other readings beside it (it changes no policy;
    # a re-open is Hussain's); and H71 run over the judged rows and the
    # forward judge's telemetry (refusal classes, two axes, luck a finding).
    # Both born in shadow (H68); each guarded so it never takes the nightly down.
    from adaptive_apex.health.f08_reopen import reopen_receipt
    from adaptive_apex.health.decision_quality import h71_receipt
    receipts.append(reopen_receipt(
        run_on, ".", shadow="HC.creation.f08_2_reopen" in in_shadow))
    receipts.append(h71_receipt(run_on, ".", shadow="H71" in in_shadow))

    _steps.mark("7")
    # 7. TIERS (fully-live wiring, 2026-09-07): ARCHITECTURE light every
    # night; H29 rotation attested; heavy-weekly on Sundays or --weekly.
    from adaptive_apex.health.scheduler import (
        calendar_cell, is_weekly_boundary, rotation_for_night)
    run_arch_light(run_on, receipts)
    # The watcher watches the estate; the nightly watches the watcher.
    # F20 / CL-1353, CL-1378: the age is measured against a clock read AFTER the file is
    # read (the start-of-night `now` made 61 of 94 ages negative, a watcher that stopped
    # after the nightly began read GREEN), and a torn or empty file is a RED receipt, never a
    # raise out of main(). The clock is passed, not read, inside the reader (S8).
    from adaptive_apex.health.watcher import (
        HEARTBEAT_BASENAME as _HB, notifier_heartbeat_receipt, watcher_heartbeat_receipt)
    receipts.append(watcher_heartbeat_receipt(
        run_on, os.path.join(HEALTH_DATA_DIR, _HB), time.time))
    # O1.1's exercise (protocol_reference.yaml): the notifier's liveness, once a night, GREEN
    # when fresh; the watcher writes this question only on RED, so the item could never pass.
    receipts.append(notifier_heartbeat_receipt(run_on, ".", time.time))
    # F20 / CL-1265: the off-machine dead-man's own state, read once a night; never GREEN while unconfigured.
    from adaptive_apex.health.deadman import deadman_receipt
    receipts.append(deadman_receipt(run_on, ".", time.time,
                                    shadow="HC.deadman.ping" in in_shadow))
    iso_week, weekday = calendar_cell(run_on)
    rotated = rotation_for_night(list(range(1, 51)), iso_week, weekday)
    # I15 (2026-10-03, ruling R-13): this read GREEN unconditionally. The
    # rotation is computed and NOTHING runs on it — no per-component heavy
    # suite exists — so the receipt is a named SKIP that says what it
    # would have run, never a GREEN about work that did not happen.
    receipts.append(CheckReceipt(
        run_on=run_on, checker="CORRECT", component_no=50,
        component_label="Harness itself", question_id="H29.rotation",
        outcome="SKIPPED", seed=None,
        inputs_note=f"iso_week={iso_week} weekday={weekday}",
        detail=(f"UNMEASURED — tonight's heavy-rotation seventh is {rotated}, "
                "and no per-component heavy suite exists to run on it; the "
                "weekly tier runs the harmony direction and the enforcement "
                "scan estate-wide, not per component")))
    weekly = args.weekly or is_weekly_boundary(run_on)
    if weekly:
        run_weekly_heavy(run_on, receipts, ladder)

    _steps.mark("8")
    # 8. v8 CAPABILITY light pass (2026-09-09, build steps 15-22): the
    # inventory reconciliation, replay surface, shadow-ledger report,
    # predictive signals and necessity lines — one call, its receipts
    # appended to ATTESTED by the module itself; degraded mode never
    # aborts the nightly.
    # R-HC-VIS fix 1 (2026-09-17): the call now sits AFTER the weekly
    # tier and passes tonight's full receipt list, so the report's words
    # on top grade what this nightly measured (they graded only the
    # assurance run's own ~15 receipts before — "not graded" x7 on every
    # report since 2026-09-09). The list is passed in memory because it
    # is appended to the ledger only below; fix 2's finding inlet rides
    # the same list.
    # I26 HC-AUTHORITY (2026-10-03): authority is consulted before any RED
    # acts. The pass runs over tonight's receipts with the ladder as step 1
    # left it, writes effective_outcomes.json for the freeze board, and
    # the assurance's finding inlet files at once only on an EFFECTIVE RED.
    from adaptive_apex.health.authority_gate import (
        authority_receipt, effective_outcomes, write_state)
    _eff = effective_outcomes(receipts, ledger.receipts(), ladder, run_on)
    write_state(run_on, _eff)
    receipts.append(authority_receipt(run_on, _eff, ladder))
    # I27 HC-FREEZE (2026-10-03, ruling R-7): the freeze board — one freeze
    # per EFFECTIVE RED, scoped by the component's loop per
    # freeze_policy.scope; empty while no suite holds RED_TRIGGER, which
    # freezes nothing. The loops read it at their gates, fail-open.
    from adaptive_apex.health.freeze_board import (board_line, build_board, freeze_receipt,
                                                   write_board)
    _board = build_board(run_on, _eff)
    write_board(_board)
    print(board_line(_board))
    # F201 / CL-114 (2026-11-19): the line above reached stdout only. The
    # board is now ASKED (HC.freeze, read back from disk, as the loops read
    # it) and CARRIED on the report's page and JSON, which the alerts read.
    receipts.append(freeze_receipt(run_on, _eff))
    # F268 / CL-1301 (2026-12-23): MX-08's quarterly kill drill (SHADOW, due on
    # its 90th day) and the drift survey were hooked only into
    # scripts/run_full_assurance.py, which no loop runs, so neither ran
    # after the hand-run of 2026-10-16; they run here, before the assurance pass reads the survey;
    # guarded inside, a drill problem is its own line, never the night's end.
    from adaptive_apex.health.scheduled_drills import run_nightly_hooks
    for _line in run_nightly_hooks(run_on, "."):
        print(_line)
    # F20 / CL-1653 (2026-12-24, session A11): the lines above were printed
    # and nothing graded them; HC.drill.kill_quarterly reads the drill STORE
    # after the hook had its chance (overdue AMBER, a failed leg RED). Born in
    # shadow (H68). Guarded: a reader fault is its own ERROR receipt.
    try:
        from adaptive_apex.health.kill_drill_reading import kill_drill_receipt
        receipts.append(kill_drill_receipt(
            run_on, ".", shadow="HC.drill.kill_quarterly" in in_shadow))
    except Exception as exc:                                 # noqa: BLE001
        receipts.append(CheckReceipt(
            run_on=run_on, checker="ALIVE", component_no=46,
            component_label="Kill switches & stop-outs",
            question_id="HC.drill.kill_quarterly", outcome="ERROR", seed=None,
            inputs_note="kill_drill_reading raised",
            detail=f"could not run: {type(exc).__name__}: {exc}"))
    from adaptive_apex.health.full_assurance import run_full_assurance
    cap_report = run_full_assurance(run_on, night_receipts=receipts, effective=_eff,
                                    freeze_board=_board)
    print(f"capability light pass: {cap_report['receipts']} receipts; "
          f"words graded from {cap_report['receipts_graded']}; "
          f"mechanical findings {cap_report['v9_surfaces'].get('mechanical_findings')}; "
          f"limitations={cap_report['assurance_limitations']}")

    for rec in receipts:
        ledger.append(rec)
    ladder.persist()

    _steps.mark("9")
    # 9. THE FAULT-TO-FIX LOOP (2026-10-05, register row I54): the checker's
    # step runs AFTER tonight's work orders and receipts are persisted, since
    # it reads both — it opens a row per firing condition, closes a row whose
    # detector has been GREEN three run days (and appends a CLOSED work order),
    # and inspects the handoff and the fix. Its receipts file into the ledger
    # here and reach the work-order inlet on the next night (persistence).
    from adaptive_apex.health.fix_loop import checker_step as _fix_step
    _fix_receipts, _fix_rec = _fix_step(run_on, HEALTH_DATA_DIR)
    for rec in _fix_receipts:
        if rec.question_id in in_shadow and rec.outcome == "AMBER":
            rec = CheckReceipt(**dict(asdict(rec), outcome="SKIPPED",
                                      detail="SHADOW — not adopted by the detector gate, so not "
                                             "raised; it would read AMBER: " + rec.detail))
        ledger.append(rec)
    print(f"fix loop: opened {_fix_rec['opened']}, closed {_fix_rec['closed']}; "
          f"queue {len(_fix_rec['queue'])} live; states {_fix_rec['by_state']}")

    _steps.mark("9-page")
    # I15 (2026-10-03): the page was rendered from the WHOLE ledger — an
    # all-history minimum per component, so one RED in September coloured
    # a component for ever — for four of the eight checkers, with no work
    # orders. It now renders tonight's receipts, grades every checker
    # that wrote one tonight, and lists the OPEN orders (superseded
    # duplicates excluded, addendum 521).
    from adaptive_apex.health.closure_chain import latest_orders as _latest_orders
    from types import SimpleNamespace as _NS
    _tonight = [r for r in ledger.receipts() if r.run_on == run_on]
    _graded = tuple(sorted({r.checker for r in _tonight}))
    _open = [_NS(order_id=o["order_id"], origin_component_no=o.get("origin_component_no", 0),
                 lenses=list(o.get("lenses") or []), severity=float(o.get("severity") or 0.0),
                 status=o.get("status", ""))
             for o in sorted(_latest_orders(HEALTH_DATA_DIR).values(), key=lambda o: o["order_id"])
             if o.get("status") == "OPEN"]
    page = render_crew_page(_tonight, _open, VindicationLedger(),
                            run_on, graded_checkers=_graded or GRADED_CHECKERS,
                            monitor_coverage=mon_cov)
    print(f"{run_on}: {len(receipts)} receipts appended "
          f"[tier={'weekly-heavy' if weekly else 'nightly-light'}]; "
          f"self-test recalls {recalls}; bank {mon_cov['evaluated']}/"
          f"{mon_cov['wired']} evaluated, "
          f"{mon_cov['measuring_or_waiting']} measuring/waiting "
          f"({mon_cov['unnamed_skips']} unnamed); crew page {page}")
    # F107 / CL-376: name the CODE that graded tonight. The nightly runs the
    # working copy's bytes, uncommitted edits included, which HEAD alone does
    # not name; every receipt it appended is claimed in the run-identity
    # record beside the ledger, and this line reads that record back. A
    # failure here costs the line, never the run.
    try:
        from adaptive_apex.health.receipt_identity import code_line, day_report
        print(code_line(day_report(run_on, root=ledger.root)))
        if ledger.unknown_keys:
            print(f"ledger rows carried keys this reader does not know (read, counted, "
                  f"CL-372): {dict(sorted(ledger.unknown_keys.items()))}")
    except Exception as exc:                        # pragma: no cover
        print(f"CODE: not read ({type(exc).__name__}: {exc})")
    _steps.mark("10")
    # 10. F230 / R-CL880-1 Part B (B7, PROVISIONAL): the forward record H45's
    # live half reads, written LAST, after every receipt and the page, so a
    # long walk can cost no receipt. Its budget is the step's own, capped by
    # what this run has left of its task's limit less a reserve: the
    # 2026-12-01 nightly was cut at PT3H, so the slack is not assumed. The
    # record it writes is read by tomorrow night's H45.live receipts. Held
    # behind forward_separation.NIGHTLY_WRITES until Hussain rules.
    try:
        from adaptive_apex.health import forward_separation as _FS
        if not _FS.NIGHTLY_WRITES:
            print(f"FORWARD RECORD ({run_on}): built, HELD - R-CL880-1 awaits Hussain's ruling; "
                  "nothing written")
        else:
            _fs_budget = _FS.nightly_budget(
                elapsed_s=time.time() - now,
                limit_s=_NT.limit_seconds((_nt_info or {}).get("limit")))
            print(_FS.nightly_step(".", run_on=run_on, budget_s=_fs_budget,
                                   clock=time.monotonic), flush=True)
    except Exception as exc:                        # pragma: no cover
        print(f"FORWARD RECORD ({run_on}): could not run - {type(exc).__name__}: {exc}")
    _steps.end()
    return 0


if __name__ == "__main__":
    # F20 / CL-1339: record what this process runs, for the nightly's runtime reach check. Armed
    # here and never in main(), so a test driving main() never claims this root; fail-open.
    try:
        from adaptive_apex.health.runtime_reach import arm_process
        arm_process("nightly")
    except Exception:
        pass
    sys.exit(main())
