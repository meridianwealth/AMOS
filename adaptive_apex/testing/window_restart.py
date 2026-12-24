"""A strategy's EVALUATION WINDOW under the release model — ruling 3 of ledger
addendum 717 (Hussain, 2026-10-15): *"a release restarts a strategy's
evaluation window only if the replay shows the new code changes that
strategy's decisions. Otherwise the window carries on, and the release id is
recorded on its rows."* Built for CL-244's full fix (addendum 783).

THE GAP, NAMED BEFORE THE BUILD (R3). A strategy's forward window is its T1
state path (`data/tester/t1_state.jsonl`, one snapshot per step), read by
`forward_exposure.bar_path` into the forward judge, the T2 gate, the proxy
fidelity reader and the paper runner's running score. Nothing could say
"this window starts HERE": a code change that altered a strategy's decisions
left its old equity path counted under the new rule, and a change that did
not alter them had no way to say so either.

WHAT THIS DOES.
* `restart(repo, strategy_id, on, release, reason, replay)` appends ONE row
  to the window-restart ledger: from this date, this strategy's window stands
  on rows from `on` onward, under `release`, because the replay found its
  decisions changed (the replay's summary travels on the row).
* `starts(repo)` folds the ledger: the NEWEST restart per strategy.
* `apply(rows, starts)` is what every forward-path reader calls on the state
  rows it loaded: a strategy with a restart keeps only rows whose `last_date`
  is on or after its restart date; a strategy with none keeps every row — the
  window CARRIES ON, and its rows already carry the release id (addendum 788).
  Legs (`S-BG-0238|ibkr`) follow their strategy by prefix, the convention
  `forward_exposure._belongs` and the proxy-fidelity reader use.

WHAT IT DOES NOT DO. It decides nothing about WHETHER decisions changed —
that is the replay (`scripts/replay_decisions.py`, run by `tools/release.py`
in the current and the candidate release) — and it never deletes a row: the
old path stays in the state file as history, the window reader just starts
later. A restart with no replay reference is refused: a window is never
restarted on a word.
"""
from __future__ import annotations

import json
import os
from typing import Dict, Iterable, List, Mapping, Optional
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

LEDGER_REL = os.path.join("data", "tester", "window_restarts.jsonl")


class WindowRestartMisuse(Exception):
    pass


def ledger_path(repo) -> str:
    return os.path.join(str(repo), LEDGER_REL)


def restart(repo, strategy_id: str, *, on: str, release: str, reason: str,
            replay: Mapping) -> dict:
    """Append the restart row. `replay` is the replay's reading for this
    strategy (bars compared, bars differing, the two releases) — required,
    so the row says what it stands on."""
    if not strategy_id or not on or not release:
        raise WindowRestartMisuse("a restart names its strategy, its date and its release")
    if not replay or not replay.get("bars_differing"):
        raise WindowRestartMisuse(
            f"{strategy_id}: a window is restarted only on a replay that shows differing "
            f"decisions (bars_differing > 0); got {dict(replay or {})}")
    row = {"strategy_id": strategy_id, "from_date": on, "release": release,
           "reason": reason, "replay": dict(replay)}
    try:
        from adaptive_apex.governance.locked_append import append_line
        append_line(ledger_path(repo), json.dumps(row, sort_keys=True, ensure_ascii=False))
    except ImportError:                                   # pragma: no cover
        p = ledger_path(repo)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open_append(p, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
    return row


def rows(repo) -> List[dict]:
    p = ledger_path(repo)
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in _jsonl_rows.lines(fh):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue                                  # a torn trailing line is not a restart
    return out


def starts(repo) -> Dict[str, str]:
    """{strategy_id: the newest restart date}."""
    out: Dict[str, str] = {}
    for r in rows(repo):
        sid, d = r.get("strategy_id"), r.get("from_date")
        if sid and d and (sid not in out or d > out[sid]):
            out[sid] = d
    return out


def _owner(row_sid: str, sids: Iterable[str]) -> Optional[str]:
    """The restarted strategy a state row belongs to, by the leg convention
    (`<strategy_id>` or `<strategy_id>::<leg>`, the legacy `|<leg>` read too),
    longest match first. F16 / CL-1058: read through `leg_keys`, which owns
    the grammar `asset_access.leg_key` writes; this matched `|` only."""
    from adaptive_apex.testing.leg_keys import owner_of
    return owner_of(row_sid, sids)


def apply(state_rows: Iterable[Mapping], window_starts: Mapping[str, str]) -> List[Mapping]:
    """The state rows each forward-path reader should see: a restarted
    strategy's rows from its restart date on (by the row's own `last_date`),
    every other strategy's rows untouched, order kept."""
    if not window_starts:
        return list(state_rows)
    out = []
    for r in state_rows:
        sid = _owner(str(r.get("strategy_id", "")), window_starts)
        if sid is None:
            out.append(r)
            continue
        d = str(r.get("last_date") or "")
        if d and d >= window_starts[sid]:
            out.append(r)
    return out


def windowed(repo, state_rows: Iterable[Mapping]) -> List[Mapping]:
    """`apply` with the live ledger's starts — the one-call form for readers."""
    return apply(state_rows, starts(repo))


# ------------------------------------------------------------ the replay's reading
#: The bars a replay compares per leg — DERIVED from the estate's own ruled
#: floor: `evidence_sizing.MIN_FORWARD_OBS` (30, ruled) is the fewest forward
#: observations a window is judged on, so a decision change inside the last
#: thirty bars is one the window's next judgement would feel; an older one is
#: already in a judged past. A replay of "recent days" (addendum 717) is read
#: as these bars.
REPLAY_BARS = 30


def diff_replays(current: Mapping, candidate: Mapping) -> Dict[str, dict]:
    """Per leg key, the replay's reading from two decision replays of the SAME
    bars: {key: {bars_compared, bars_differing, first_differing, status}}.
    `status` is CHANGED, UNCHANGED, or UNMEASURED (a leg one side could not
    replay — never counted as unchanged, never restarted on a guess)."""
    out: Dict[str, dict] = {}
    for key in sorted(set(current) | set(candidate)):
        a, b = current.get(key), candidate.get(key)
        if not a or not b or a.get("error") or b.get("error"):
            out[key] = {"bars_compared": 0, "bars_differing": 0, "first_differing": None,
                        "status": "UNMEASURED",
                        "reason": (a or {}).get("error") or (b or {}).get("error") or "one side has no replay"}
            continue
        da, db = list(a.get("dates", [])), list(b.get("dates", []))
        common = [d for d in da if d in set(db)]
        sa = dict(zip(da, a.get("signals", [])))
        sb = dict(zip(db, b.get("signals", [])))
        diff = [d for d in common if sa.get(d) != sb.get(d)]
        out[key] = {"bars_compared": len(common), "bars_differing": len(diff),
                    "first_differing": diff[0] if diff else None,
                    "status": "CHANGED" if diff else ("UNCHANGED" if common else "UNMEASURED")}
    return out


def strategies_to_restart(diff: Mapping[str, Mapping]) -> Dict[str, dict]:
    """{strategy_id: the leg reading that changed} — a strategy whose ANY leg's
    decisions differ restarts; a leg key `S::inst` (or the legacy `S|inst`)
    belongs to `S` (F16 / CL-1058: this split on `|` only, so a `::` leg
    restarted an id no strategy has)."""
    from adaptive_apex.testing.leg_keys import strategy_of
    out: Dict[str, dict] = {}
    for key, r in diff.items():
        if r.get("status") != "CHANGED":
            continue
        sid = strategy_of(key)
        prev = out.get(sid)
        if prev is None or r["bars_differing"] > prev["bars_differing"]:
            out[sid] = dict(r, leg=key)
    return out


def replay_lists(diff: Mapping[str, Mapping], changed: Mapping[str, object]) -> Dict[str, list]:
    """{"unchanged": [...], "unmeasured": [...]}: the replay's other two lists, by STRATEGY id, read
    through the leg key's one grammar (`leg_keys.strategy_of`) as `strategies_to_restart` reads
    `changed` (F16 / CL-1696: the release tool split each key on `|`, so a `S::inst` leg was listed
    by its leg key, and a strategy with one leg changed stayed in `unchanged` under the other).

    The three lists partition the strategies: one any of whose legs CHANGED is in `changed` only
    (it restarts); otherwise one any of whose legs is UNMEASURED is in `unmeasured` (never counted
    unchanged, `diff_replays`' own rule); otherwise it is `unchanged`."""
    from adaptive_apex.testing.leg_keys import strategy_of
    statuses: Dict[str, set] = {}
    for key, r in diff.items():
        statuses.setdefault(strategy_of(key), set()).add(r.get("status"))
    rest = {sid: st for sid, st in statuses.items() if sid not in changed}
    return {"unchanged": sorted(s for s, st in rest.items() if "UNMEASURED" not in st),
            "unmeasured": sorted(s for s, st in rest.items() if "UNMEASURED" in st)}
