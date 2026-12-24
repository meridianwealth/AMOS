"""WHAT IS BLOCKING TRADING, read from the weekly record, and the order hands go in
because of it (F168 / CL-683, RULED as R-CL683-1, ledger note under addendum 1251,
b8fb8f98; research `research/R-F168-trading-first.md` sections 1-5 and the build's
note `research/R-CL683-trading-constraint.md`).

THE GAP, NAMED (R3). The dispatcher ordered hands by build wave and tier only
(`dispatcher.pick_next`). No record said which pipeline stage was holding trading
back, no cluster carried a pipeline class, and nothing measured the share of hands
that went to the trading pipeline. Today, in its absence, capacity goes wherever
the batch order puts it: about 48% of hands since 2026-11-12 went to the pipeline
by row tag, a tag the builder writes.

THE RULING, in four parts, and where each lives here:
  (1) the CONSTRAINT is the earliest stage of the R-CL685-1 ladder whose own weekly
      count is ZERO, or FALLING ACROSS FOUR WEEKS, read from the weekly record and
      never from a session's tag: `constraint`;
  (2) a cluster's PIPELINE CLASS is DERIVED from the owner-module paths of its
      mechanism (`fold_clusters.Cluster.files`), never chosen by the builder
      (Kerr 1975, A): `stages_of`, `pipeline_class`;
  (3) a FLOOR of 60% of hands to trading-pipeline clusters, constraint clusters
      handed first: `hand_share`, `order_for`; re-read after four headlines;
  (4) until the first weekly record exists, the dispatcher's present order stands:
      `order_for` returns None, and `pick_next` is then unchanged.

HIS DIRECTION, binding on every word this prints: the estate refuses the opinion
that the market holds no edge. A zero at a stage is edge NOT YET FOUND where or
when the search looked; constraint work widens where and when it looks and how it
captures, and never loosens a check (R3).

THE WEEKLY RECORD is `RECORD_REL` under the live root: one row per ISO week, the
headline's counts as measured on its Monday (`reporting/trading_headline.measure`),
appended by `scripts/loop_alerts.py` through `locked_append.append_line`. The first
row for a week is the week's record; a later row for the same week is ignored by
every reader here, so a re-measure can never rewrite what was read.

READINGS OF THE RULING THAT ARE THIS BUILD'S, stated (provisional, in the hand-off):
  * the count each stage is read on (`STAGE_COUNT`): the timing figure of each rung,
    holds apart, as the ladder keeps them apart;
  * "falling across four weeks" = the last FALL_WEEKS records STRICTLY decreasing
    (three falls in a row). On the timing-trade series 4, 3, 2, 2, 2, 6 it flags no
    window; non-strict would flag 4, 3, 2, 2 (`scripts/mc_cl683_trading_constraint.py`
    measures both on flat noise);
  * a cluster is PIPELINE when more of its classified owner paths sit on a stage than
    off one; a tie is estate, so one added path cannot reclassify a cluster;
  * the floor counts every hand (research-only included) on or after the first
    record's Monday, and is a priority, not a block: with no pipeline cluster to
    hand, an estate cluster is still handed.

Determinism: no clock is read here; every day is a parameter (S8).
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Sequence, Tuple

RECORD_REL = os.path.join("data", "governance", "trading_headline", "weeks.jsonl")

#: The ladder's stages (R-CL685-1), earliest first.
STAGES = {1: "creation", 2: "paper intake", 3: "paper trading", 4: "forward early read", 5: "G6-2"}

#: The count each stage is read on: the TIMING figure of its rung, holds apart.
STAGE_COUNT = {
    1: lambda r: r["created_timing"],
    2: lambda r: r["timing_legs"],
    3: lambda r: r["trades_timing"],
    4: lambda r: r["early_lower95_positive"] - r["early_lower95_positive_hold"],
    5: lambda r: r["g62_met"],
}

#: R-CL683-1 (1), amos-assistant's change accepted with Hussain's yes: four weeks,
#: chosen a priori, matching the four-headline re-read.
FALL_WEEKS = 4

#: R-CL683-1 (3): chosen a priori, grade E, the smallest round majority above the
#: measured 48% by tag. Re-read after four weekly headlines.
FLOOR = 0.60

#: Owner-module paths on the trading pipeline, and the stage(s) each serves. The
#: LONGEST matching prefix wins, so a named file overrides its folder. Anything not
#: matched is estate (governance, health, alerts, reporting, tools, release).
STAGE_PATHS: Dict[str, Tuple[int, ...]] = {
    # 1 creation: the search, its data and its judge
    "adaptive_apex/research/": (1,),
    "adaptive_apex/prospecting/": (1,),
    "adaptive_apex/alpha/": (1,),
    "adaptive_apex/features/": (1,),
    "adaptive_apex/indicators/": (1,),
    "adaptive_apex/strategy/": (1,),
    "adaptive_apex/strategy_testing/": (1,),
    "adaptive_apex/stats/": (1,),
    "adaptive_apex/series/": (1,),
    "adaptive_apex/data_vendors/": (1,),
    "adaptive_apex/replay/": (1,),
    "adaptive_apex/run_regime_backtest.py": (1,),
    "amos_creation_loop_v21.yaml": (1,),
    "scripts/loop_background.py": (1,),
    "scripts/run_specifications.py": (1,),
    "scripts/run_prospecting.py": (1,),
    "scripts/regime_loop.py": (1,),
    "scripts/cross_asset_loop.py": (1,),
    "scripts/build_cross_asset_panel.py": (1,),
    "scripts/plant_strategies.py": (1,),
    # 2 paper intake: the tester that puts a leg into paper
    "adaptive_apex/testing/": (2,),
    "adaptive_apex/run_strategy_tester.py": (2,),
    "scripts/loop_tester.py": (2,),
    "scripts/t0_parity_run.py": (2,),
    "scripts/t1_paper_run.py": (2, 3),
    "adaptive_apex/run_paper_bot.py": (2, 3),
    # 3 paper trading: the order path
    "adaptive_apex/execution/": (3,),
    "adaptive_apex/runtime/": (3,),
    "adaptive_apex/connectors/": (3,),
    "adaptive_apex/contracts/": (3,),
    "adaptive_apex/compliance/": (3,),
    "adaptive_apex/run_live_bot.py": (3,),
    "adaptive_apex/run_live_loop.py": (3,),
    "adaptive_apex/run_paper_live_loop.py": (3,),
    "scripts/loop_executor.py": (3,),
    "scripts/t2_live_run.py": (3,),
    "scripts/ibkr_quote_spread.py": (3,),
    "scripts/ibkr_probe_prepare.py": (3,),
    "scripts/capture_venue_telemetry.py": (3,),
    # estate inside a pipeline folder: the store-write helper every loop uses
    "adaptive_apex/runtime/durable_replace.py": (),
    # F168 / CL-1377 (session A12, 2026-12-11): every STANDING runner the estate starts (the daemon's LOOPS
    # and each scheduled scripts/*.cmd) is listed here, so an unlisted runner is told apart from a
    # deliberate estate one (`unlisted_runners`). Each takes the stage of the library it drives, the same
    # rule the folder entries above already apply; none is a new reading of R-CL683-1.
    "scripts/loop_bars.py": (3,),                       # runtime/bar_orders.py: the sub-day live order sender
    "scripts/venue_fee_measure.py": (3,),               # execution/cost_registry.py: what the venue charges
    "scripts/measure_per_instrument_cost.py": (3,),     # execution/per_instrument_cost.py
    "scripts/measure_kraken_kappa.py": (3,),            # execution/kappa_estimate.py
    "scripts/cost_sensitivity_weekly.py": (1,),         # research/cost_sensitivity.py: the creation judge's costs
    "scripts/loop_fabric.py": (1,),                     # prospecting/: screening and the learning inputs
    "scripts/run_phase_ledger.py": (1,),                # research/phase_ledger.py (F08 / CL-1555, A9)
    "scripts/replay_nightly.py": (1,),                  # research/replay_record.py: the judge replayed (F01 / CL-1294, A12)
    # standing runners that are estate, BY DECISION (each listed so it is not read as forgotten):
    "scripts/loop_alerts.py": (),                       # alerts and the weekly record's writer
    "scripts/loop_shared_watch.py": (),                 # the shared-file watcher
    "scripts/weekly_probe.py": (),                      # release assurance: a GBP 10 round trip, capital zero
    "scripts/run_backup.py": (),                        # scheduled: the nightly backup
    "scripts/run_health_checker.py": (),                # scheduled: the nightly checker
    "scripts/run_health_watcher.py": (),                # scheduled: the Health Watcher
    # 4 and 5: the forward judge, one set of modules for both rungs
    "adaptive_apex/testing/forward_judge.py": (4, 5),
    "adaptive_apex/testing/forward_exposure.py": (4, 5),
    "adaptive_apex/testing/evidence_sizing.py": (4, 5),
    "adaptive_apex/testing/dynamic_envelope.py": (4, 5),
    "adaptive_apex/research/forward_expectation.py": (4, 5),
}

#: Owner entries that vote for neither class: tests and a cluster's own `mc_` gate
#: (they test the mechanism, they are not it), records and documents, and config
#: (a parameter file is classed by the module that reads it, which votes itself).
UNCLASSIFIED_PREFIXES = ("tests/", "data/", "artifacts/", "vault:", "research/", "legend/",
                         "config/", "scripts/mc_")


# --------------------------------------------------------------------------
# (2) the pipeline class, derived from paths
# --------------------------------------------------------------------------

def _path(unit: str) -> str:
    return str(unit).split("::")[0].replace("\\", "/")


def stages_of(path: str) -> Optional[Tuple[int, ...]]:
    """The stages an owner path serves; () for an estate path; None when the entry
    votes for neither (a test, a record, a document)."""
    p = _path(path)
    if p.startswith(UNCLASSIFIED_PREFIXES) or p.endswith(".md") or "/" not in p and not p.endswith((".py", ".yaml")):
        return None
    best = _entry(p)
    return STAGE_PATHS[best] if best else ()


def _entry(p: str) -> str:
    best = ""
    for prefix in STAGE_PATHS:
        if (p == prefix or (prefix.endswith("/") and p.startswith(prefix))) and len(prefix) > len(best):
            best = prefix
    return best


def classed_explicitly(path: str) -> bool:
    """Whether a `STAGE_PATHS` entry (the file or its folder) classes the path, pipeline or estate; False
    when it is estate only because nothing matched (CL-1377)."""
    return bool(_entry(_path(path)))


def unlisted_runners(repo) -> Dict[str, str]:
    """F168 / CL-1377: every STANDING runner the estate starts, the daemon's `LOOPS` and each scheduled
    `scripts/*.cmd` script (read from the code by `store_write_census`), that no `STAGE_PATHS` entry
    classes. name -> script. Empty is the healthy state: a runner named here votes estate by default, which
    is indistinguishable from a decision until someone lists it, so the order R-CL683-1 puts on its
    clusters is unread. This names it; it decides no class."""
    from adaptive_apex.governance import store_write_census as SWC   # call-time: reads scripts/ by syntax
    runners = {**SWC.loop_scripts(repo), **SWC.scheduled_scripts(repo)}
    return {n: p for n, p in runners.items() if not classed_explicitly(p)}


@dataclass(frozen=True)
class PipelineClass:
    pipeline: bool
    stages: FrozenSet[int]
    on: int                       # owner paths on a stage
    off: int                      # owner paths off every stage


def pipeline_class(files: Iterable[str]) -> PipelineClass:
    """PIPELINE when more classified owner paths sit on a stage than off one (a tie
    is estate). `stages` are the stages of its on-pipeline paths, empty for estate."""
    on, off, st = 0, 0, set()
    for f in files:
        s = stages_of(f)
        if s is None:
            continue
        if s:
            on += 1
            st.update(s)
        else:
            off += 1
    pipe = on > off
    return PipelineClass(pipe, frozenset(st) if pipe else frozenset(), on, off)


# --------------------------------------------------------------------------
# (1) the weekly record and the constraint read from it
# --------------------------------------------------------------------------

def record_path(live) -> str:
    return os.path.join(str(live), RECORD_REL)


def read_record(live) -> List[dict]:
    """The weekly record, one row per ISO week in week order: the FIRST row written
    for a week stands. Read through `jsonl_rows.read_rows` (CL-544): a hard stop's
    NUL tail and a torn piece are left out, never guessed at. An absent file is an
    empty record (no headline yet), never an error."""
    from adaptive_apex.governance import jsonl_rows as JR
    weeks: Dict[str, dict] = {}
    for row in JR.read_rows(record_path(live)).rows:
        w = row.get("week") if isinstance(row, dict) else None
        if w and w not in weeks:
            weeks[w] = row
    return [weeks[w] for w in sorted(weeks)]


def record_week(live, *, day: str, root=None) -> Optional[dict]:
    """Append the headline for the ISO week that ended before `day` to the record,
    once: returns the row written, or None when that week is already recorded or
    `day` is not the headline weekday. Raises what `measure` raises; the caller
    (`scripts/loop_alerts.py`) names a failure and sends regardless."""
    from adaptive_apex.governance.locked_append import append_line
    from adaptive_apex.reporting import trading_headline as TH
    if not TH.is_headline_day(day):
        return None
    week = TH.week_ended_before(day)[0]
    if any(r.get("week") == week for r in read_record(live)):
        return None
    row = {**asdict(TH.measure(str(root if root is not None else live), day=day)), "recorded_on": str(day)[:10]}
    p = record_path(live)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    append_line(p, json.dumps(row, sort_keys=True))
    return row


@dataclass(frozen=True)
class Constraint:
    stage: int
    name: str
    week: str
    why: str


def falling(counts: Sequence[int], weeks: int = FALL_WEEKS) -> bool:
    """The last `weeks` counts strictly decreasing (weeks-1 falls in a row)."""
    tail = list(counts)[-weeks:]
    return len(tail) == weeks and all(b < a for a, b in zip(tail, tail[1:]))


def constraint(record: Sequence[Mapping]) -> Optional[Constraint]:
    """The earliest stage whose newest weekly count is zero, or falling across
    FALL_WEEKS weeks. None when the record is empty (R-CL683-1 (4))."""
    if not record:
        return None
    last = record[-1]
    for s in sorted(STAGES):
        series = [STAGE_COUNT[s](r) for r in record]
        if series[-1] == 0:
            why = "zero" + (", edge not yet found where or when the search looked" if s == 1 else "")
        elif falling(series):
            why = f"falling across {FALL_WEEKS} weeks ({', '.join(map(str, series[-FALL_WEEKS:]))})"
        else:
            continue
        return Constraint(s, STAGES[s], str(last.get("week")), f"stage {s} ({STAGES[s]}) {why} in week {last.get('week')}")
    return None


# --------------------------------------------------------------------------
# (3) the floor, and the order the dispatcher applies
# --------------------------------------------------------------------------

def hand_share(events: Iterable[Mapping], classes: Mapping[str, PipelineClass], since: str) -> Tuple[int, int]:
    """(pipeline hands, classified hands) among `handed` events on or after `since`.
    A hand of a cluster no longer on the board is not counted."""
    pipe = total = 0
    for e in events:
        if e.get("event") != "handed" or str(e.get("on", ""))[:10] < since:
            continue
        c = classes.get(str(e.get("cluster")))
        if c is None:
            continue
        total += 1
        pipe += c.pipeline
    return pipe, total


@dataclass(frozen=True)
class TradingOrder:
    """What `dispatcher.pick_next` applies ahead of its own order."""
    constraint: Optional[Constraint]
    constraint_clusters: FrozenSet[str]
    pipeline_clusters: FrozenSet[str]
    share: Tuple[int, int]
    under_floor: bool
    since: str
    notes: Tuple[str, ...] = field(default=())

    def key(self, cluster: str) -> Tuple[int, int]:
        """Sorts before the dispatcher's own key: constraint clusters first, then,
        while the share is under the floor, pipeline clusters before estate."""
        return (0 if cluster in self.constraint_clusters else 1,
                0 if self.under_floor and cluster in self.pipeline_clusters else 1)

    def why(self, cluster: str) -> str:
        if cluster in self.constraint_clusters:
            return f"on the CONSTRAINT, {self.constraint.why} (R-CL683-1: constraint clusters first)"
        if self.under_floor and cluster in self.pipeline_clusters:
            p, t = self.share
            return (f"a trading-pipeline cluster while the pipeline share is {p} of {t} hands since "
                    f"{self.since}, under the {FLOOR:.0%} floor (R-CL683-1)")
        return ""

    def line(self) -> str:
        p, t = self.share
        c = self.constraint.why if self.constraint else "none: no stage is zero or falling"
        return (f"TRADING CONSTRAINT: {c}; pipeline share {p} of {t} hands since {self.since}"
                f" (floor {FLOOR:.0%}, {'UNDER' if self.under_floor else 'met'})")


def order_for(record: Sequence[Mapping], clusters: Mapping[str, Iterable[str]],
              events: Iterable[Mapping]) -> Optional[TradingOrder]:
    """The order R-CL683-1 puts ahead of the dispatcher's, or None while no weekly
    record exists (the present order stands). `clusters` is key -> owner files."""
    if not record:
        return None
    classes = {k: pipeline_class(f) for k, f in clusters.items()}
    con = constraint(record)
    since = str(record[0].get("recorded_on") or record[0].get("end"))[:10]
    pipe, total = hand_share(events, classes, since)
    return TradingOrder(
        constraint=con,
        constraint_clusters=frozenset(k for k, c in classes.items() if con and con.stage in c.stages),
        pipeline_clusters=frozenset(k for k, c in classes.items() if c.pipeline),
        share=(pipe, total), under_floor=(total == 0 or pipe / total < FLOOR), since=since)
