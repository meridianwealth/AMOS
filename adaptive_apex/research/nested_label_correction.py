"""The regime label of a `-NESTED` trial written without one, read from its own judged row (F06 / CL-1479).

THE GAP, NAMED BEFORE THE BUILD (R3). CL-1469 (77d75999, addendum 1793)
labels every NEW nested regime-weight trial from the window its statistic
reads. The ones written before a release carries it (89 on 2026-12-21, 91 by
that evening, the loops still on r20261207-0ba5bb7) sit in
`data/trials/kc4_pool.jsonl` with `regime_label` None, and the pool is
append-only (S6), so nothing could say which regimes each one looked at:
every folding reader counted them as looks booked to no regime.

WHAT THIS DOES. For each such trial it reads the JUDGED ROW the creation loop
wrote in the same act (`data/loop_state/bg_failures.jsonl`,
`bg_passes.jsonl`, `bg_pending.jsonl`; the row whose
`regime_weight_station.result.trial_id` is the trial) and takes the label
from what that row recorded AT THE TIME: `regime_weights_in_sample.cells`,
the bar count of each FILTERED state over the development window, and
`inputs.labels.labeller`, the labeller version that made the labels. It then
appends ONE dated `CORRECTED` row through `trial_registry.correct_slot`.

WHY THAT RECORD IS THE TRIAL'S WINDOW, AND HOW EACH ROW PROVES IT. In the
judge (`scripts/loop_background.py` `judge_survivor`, the same in release
0ba5bb7 and on HEAD) the station is called with `dev_dated=dated[:dev_n]`
and the in-sample weights with `regime_returns_from(labels, dated[:dev_n])`:
one list, one label map, no reassignment between. The station's statistic
reads `dict(dev_dated)` and records its length as `result.bars`. So the
cell counts are the composition `join_regime_label(labels, dates)` would
have written, and **each row is checked, not assumed**: the cell counts must
sum to the station's own `bars`, or the trial is NOT derived (a window bar
without a label, or a repeated date, would break the sum). Measured on the
live stores 2026-12-21: 91 of 91 sum exactly, labeller FILTERED-2.

WHAT IT REFUSES, BY NAME (`NotDerivable`): a station that did not RAN; a row
with no in-sample cells, no labeller or no supplied labels; cells that do not
sum to the station's bars; two judged rows for one trial that disagree.
Nothing is ever RE-LABELLED today: no series is read and no labeller is run,
so neither a revised series nor a newer labeller can enter (no hindsight).

WHAT IT DOES NOT DO. It never replaces a label (`correct_slot` refuses), and
it corrects only trials whose id ends `-NESTED`: the one path CL-1469 found
unlabelled. Idempotent: a trial already labelled, by its writer or by an
earlier correction, is skipped.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Mapping, Sequence

from adaptive_apex.research import trial_registry as tr

#: The judged-row stores the creation loop writes the station record into,
#: relative to the repository root. `bg_pending` holds byte-identical copies
#: of rows that also reach `bg_failures` (measured 2026-12-21: 2 trials).
JUDGED_STORES = ("data/loop_state/bg_failures.jsonl",
                 "data/loop_state/bg_passes.jsonl",
                 "data/loop_state/bg_pending.jsonl")

SUFFIX = "-NESTED"

BASIS = ("F06 / CL-1479: the nested trial was registered before CL-1469 "
         "(77d75999) labelled it; its label is the FILTERED composition its "
         "judged row recorded at the time (regime_weights_in_sample cells over "
         "the same dated[:dev_n] the station read, summing to the station's "
         "own bars), with that row's labeller. Nothing re-labelled today.")


class NotDerivable(Exception):
    """The judged record cannot prove the trial's composition."""


@dataclass(frozen=True)
class Derivation:
    trial_id: str
    label: str
    source: str


def label_from_judged_row(row: Mapping) -> str:
    """The canonical FILTERED composition a judged row recorded for its
    nested trial, or `NotDerivable` with the reason."""
    st = row.get("regime_weight_station") or {}
    if st.get("status") != "RAN":
        raise NotDerivable(f"station {st.get('status')!r}, not RAN: no "
                           "statistic was computed, so there is no window")
    res = st.get("result") or {}
    bars = res.get("bars")
    if not isinstance(bars, int) or bars <= 0:
        raise NotDerivable(f"station recorded no bar count ({bars!r})")
    ins = row.get("regime_weights_in_sample") or {}
    if ins.get("window_kind") != "in_sample":
        raise NotDerivable("no in-sample regime record on the row")
    cells = ins.get("cells") or {}
    if not cells:
        raise NotDerivable("the in-sample record has no cells "
                           f"({ins.get('note')!r})")
    lab = (row.get("inputs") or {}).get("labels") or {}
    if not lab.get("supplied"):
        raise NotDerivable("the row records no supplied labels")
    labeller = lab.get("labeller")
    if not labeller:
        raise NotDerivable("the row does not name the labeller")
    counts = {}
    for state, cell in cells.items():
        n = (cell or {}).get("observations")
        if not isinstance(n, int) or n < 0:
            raise NotDerivable(f"cell {state!r} has no observation count")
        if n:
            counts[str(state)] = n
    total = sum(counts.values())
    if total != bars:
        raise NotDerivable(
            f"the in-sample cells sum to {total} bars, the station read "
            f"{bars}: the record does not prove the station's window")
    body = ", ".join(f"{s} {counts[s]}" for s in sorted(counts))
    label = f"{labeller} {total} bars: {body}"
    try:
        tr.parse_regime_label(label)
    except tr.TrialRegistryMisuse as exc:
        raise NotDerivable(f"the recorded composition is not canonical: {exc}")
    return label


def _judged_rows(root: Path, stores: Sequence[str]) -> dict:
    """{trial_id: [(store, row), ...]} for every judged row naming a nested trial."""
    out: dict = {}
    from adaptive_apex.governance import jsonl_rows as _jr
    for rel in stores:
        p = root / rel
        if not p.exists():
            continue
        for row in _jr.rows(p):
            res = ((row.get("regime_weight_station") or {}).get("result") or {})
            tid = res.get("trial_id")
            if isinstance(tid, str) and tid.endswith(SUFFIX):
                out.setdefault(tid, []).append((rel, row))
    return out


def plan(pool_path, root, *, stores: Sequence[str] = JUDGED_STORES) -> tuple:
    """(derivations, refusals): what `apply` would write, and every unlabelled
    nested trial it would not, with the reason. Reads only."""
    root = Path(root)
    targets = [t for t in tr.read(pool_path)
               if t.trial_id.endswith(SUFFIX) and t.regime_label is None]
    judged = _judged_rows(root, stores)
    derived: List[Derivation] = []
    refused: List[tuple] = []
    for t in targets:
        found = judged.get(t.trial_id) or []
        if not found:
            refused.append((t.trial_id, "no judged row names this trial"))
            continue
        labels, why = set(), None
        for rel, row in found:
            try:
                labels.add(label_from_judged_row(row))
            except NotDerivable as exc:
                why = f"{rel}: {exc}"
        if why is not None:
            refused.append((t.trial_id, why))
        elif len(labels) != 1:
            refused.append((t.trial_id, f"{len(found)} judged rows disagree: "
                                        f"{sorted(labels)}"))
        else:
            rel, row = found[0]
            rec = row.get("record") or {}
            src = (f"{rel} batch {row.get('batch_id')} run_on {row.get('run_on')} "
                   f"t_start {rec.get('t_start')} labels digest "
                   f"{((row.get('inputs') or {}).get('labels') or {}).get('digest')}")
            derived.append(Derivation(t.trial_id, labels.pop(), src))
    return tuple(derived), tuple(refused)


def apply(pool_path, root, *, corrected_on: str,
          stores: Sequence[str] = JUDGED_STORES) -> dict:
    """Append one CORRECTED row per derivable trial. Idempotent: a trial
    labelled since `plan` read it is skipped by `correct_slot`'s refusal and
    counted, never overwritten."""
    derived, refused = plan(pool_path, root, stores=stores)
    written, skipped = [], []
    for d in derived:
        try:
            tr.correct_slot(pool_path, d.trial_id, slot="regime_label",
                            value=d.label, corrected_on=corrected_on,
                            basis=BASIS, source=d.source)
            written.append(d.trial_id)
        except tr.TrialRegistryMisuse as exc:
            skipped.append((d.trial_id, str(exc)[:200]))
    return {"written": written, "skipped": skipped,
            "refused": [list(r) for r in refused]}
