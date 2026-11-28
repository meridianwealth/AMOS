"""The forward stage's FIRST-CONSUMED record of the auxiliary INPUTS a frozen
rule reads — CL-663, R-CL486-2 as RULED (note under ledger addendum 1146).

**THE GAP, NAMED BEFORE THE BUILD (R3).** Since F125 (CL-486) the forward
rebuilds every aux input a frozen rule reads — VIX, the leader's closes, own
volume, the low-volatility membership over today's PASS peers — live, on every
replay. That is right for TODAY's decision. But nothing recorded what a past
date's input WAS when the forward first consumed it, so a later rewrite of a
consumed date (a vendor restating VIX, a PASS peer entering the set and moving
an earlier date's membership) reached T0 only as an unattributed data revision,
indistinguishable from a price restatement. F16 / CL-480 records exactly this
for PRICES (`holder_restatement.STORE_CONSUMED`); this module is its twin for
inputs, by Hussain's ruling: *"aux inputs are rebuilt live as built, and a
shadow record of the input values first consumed per date is kept, as F16
keeps for prices, so a rewrite of a consumed date is named exactly; freezing
inputs at admission is rejected."*

**What it does that the check does not require.** It names the input, the
date, the value first consumed and the value now — so T0 can say *"the peer
set changed"* rather than *"data revision"* — and it is keyed by the INPUT's
own store name (`family_scope.RuleInput.name`, which already carries the
ticker, the leader or the window), so two strategies reading one input share
one record and one rewrite is named once.

SHADOW ONLY. Nothing here decides anything (R-CL480-1's discipline for
prices): the record is written by the T1 runner, read back by both runners,
and never stops a step. Freezing the inputs is REJECTED by the ruling — VIX and
volume would stop updating, and a frozen peer set is survivorship the other way.

DETERMINISM. No clock: `consumed_on` is the runner's `--fetched-on`, threaded.
"""

from __future__ import annotations

import json
import pathlib
from typing import Dict, List, Mapping, Optional, Sequence

#: The record, one row per (input, date) the first time the forward consumed it.
#: A `.jsonl` under `data/`, so `live_stores.classify` reads it E (an evidence
#: ledger, out of git, snapshotted) by the existing rule, not a new one.
STORE_CONSUMED = "data/tester/consumed_inputs.jsonl"

#: The rewrites found, one row per (input, date, value now), appended only when
#: a NEW rewrite is seen, so a standing rewrite is named once, not every cycle.
STORE_REWRITES = "data/tester/input_rewrites.jsonl"


def _jsonl(path) -> list:
    p = pathlib.Path(path)
    if not p.exists():
        return []
    from adaptive_apex.governance import jsonl_rows as _jr
    return _jr.rows(p)


def _append(path, rows: Sequence[Mapping]) -> int:
    if not rows:
        return 0
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    from adaptive_apex.governance.locked_append import append_line
    for r in rows:
        append_line(path, json.dumps(r, ensure_ascii=False, sort_keys=True))
    return len(rows)


def _canon(v):
    """A value as JSON round-trips it, so a recorded value and a rebuilt one
    compare exactly (a float round-trips exactly; a tuple reads back a list)."""
    return json.loads(json.dumps(v))


def consumed_index(path) -> Dict[str, Dict[str, object]]:
    """input name -> {date: the value first consumed}. Read ONCE per run."""
    idx: Dict[str, Dict[str, object]] = {}
    for r in _jsonl(path):
        idx.setdefault(str(r.get("input")), {}).setdefault(
            str(r.get("date")), r.get("value"))
    return idx


def rewrites_index(path) -> set:
    return {(str(r.get("input")), str(r.get("date")),
             json.dumps(r.get("now"), sort_keys=True)) for r in _jsonl(path)}


def _window(rows: Mapping, start_after: str, last_bar: str):
    """The input's dates the forward consumed: after admission, up to the leg's
    newest kept bar (an input date past the bar was not consumed yet)."""
    for d in sorted(rows):
        ds = str(d)[:10]
        if ds > str(start_after)[:10] and (not last_bar or ds <= str(last_bar)[:10]):
            yield ds, rows[d]


def rewrites(index: Mapping, inputs, *, start_after: str, last_bar: str) -> List[dict]:
    """Every consumed date whose value TODAY differs from the value first
    consumed. Read-only. `inputs` is `family_scope.RuleInput`s; an absent
    input, or a file-fed one with no rows in hand, is skipped, never read as a
    rewrite of every date."""
    out = []
    for x in inputs:
        if getattr(x, "absent", None) or not getattr(x, "rows", None):
            continue
        seen = index.get(x.name) or {}
        for d, v in _window(x.rows, start_after, last_bar):
            if d in seen and _canon(v) != seen[d]:
                out.append({"input": x.name, "date": d, "first": seen[d],
                            "now": _canon(v)})
    return out


def record(path, index: Dict[str, Dict[str, object]], inputs, *,
           start_after: str, last_bar: str, consumed_on: str,
           strategy_id: str = "") -> int:
    """The T1 runner's call: write each input date in the consumed window the
    record does not yet carry, and update `index` in place. First write wins:
    a date already recorded is never rewritten here (its rewrite is
    `rewrites`' business)."""
    rows = []
    for x in inputs:
        if getattr(x, "absent", None) or not getattr(x, "rows", None):
            continue
        known = index.setdefault(x.name, {})
        for d, v in _window(x.rows, start_after, last_bar):
            if d in known:
                continue
            cv = _canon(v)
            known[d] = cv
            rows.append({"input": x.name, "date": d, "value": cv,
                         "consumed_on": str(consumed_on),
                         "first_strategy": str(strategy_id),
                         "producer": str(getattr(x, "producer", ""))[:200]})
    return _append(path, rows)


def record_rewrites(path, known: set, found: Sequence[Mapping], *,
                    seen_on: str, strategy_id: str = "") -> int:
    """Append the rewrites not already on the record; update `known`."""
    rows = []
    for r in found:
        k = (r["input"], r["date"], json.dumps(r["now"], sort_keys=True))
        if k in known:
            continue
        known.add(k)
        rows.append(dict(r, seen_on=str(seen_on), strategy_id=str(strategy_id)))
    return _append(path, rows)


def summary(found: Sequence[Mapping], limit: int = 3) -> Optional[str]:
    """One line naming the rewrites, for a runner's print and T0's row."""
    if not found:
        return None
    names = sorted({r["input"] for r in found})
    first = ", ".join(f"{r['input']}@{r['date']} {r['first']!r}->{r['now']!r}"
                      for r in list(found)[:limit])
    return (f"{len(found)} consumed input date(s) rewritten since first "
            f"consumed, in {names}: {first}")[:400]
