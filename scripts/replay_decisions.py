r"""The DECISION REPLAY — ruling 1 and ruling 3 of ledger addendum 717 (CL-244):
*"a replay of recent days showing which decisions change"*.

    py -3.14 scripts/replay_decisions.py --as-of 2026-10-17 --out replay.json [--bars 30]

Run by `tools/release.py build` TWICE on the same day with the same bars —
once with the CURRENT release's code, once with the candidate's — and the two
outputs are compared by `adaptive_apex/testing/window_restart.diff_replays`.
A strategy whose signals differ on any of the last `--bars` bars is CHANGED
and its evaluation window restarts at adoption; one whose signals agree
CARRIES ON with the release id on its rows; one either side could not replay
is UNMEASURED and is never restarted on a guess.

WHAT A DECISION IS HERE. The paper engine's rule signal per bar
(`adaptive_apex/testing/t0_parity._rule_signals`, the same function
`t1_paper.step_paper` steps on), for every paper strategy in
`data/tester/registry.jsonl`, per leg, over the series the paper runner would
load for it today (`scripts/t1_paper_run.py`'s own access: the asset-class
door for daily legs, `resolve_access` otherwise). Costs, fills and equity are
not replayed: they follow the signal, and a cost change is a registry act with
its own record (addendum 677).

`--bars` is `window_restart.REPLAY_BARS` (30 — derived from the ruled forward
floor, `evidence_sizing.MIN_FORWARD_OBS`). The output names the code it ran
(`code_hash`), so a replay file says which release produced it.

Determinism: the same code on the same cached bars gives the same signals;
`--as-of` is threaded in and no clock is read.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import scripts.run_specifications as rs                              # noqa: E402
from adaptive_apex.data_vendors.market_data import get_daily         # noqa: E402
from adaptive_apex.governance.live_root import code_hash             # noqa: E402
from adaptive_apex.testing.asset_access import (                     # noqa: E402
    Blocked, asset_class_of, leg_key, legs_of, resolve_access)
from adaptive_apex.testing.t0_parity import _rule_signals, series_spec  # noqa: E402
from adaptive_apex.testing.window_restart import REPLAY_BARS         # noqa: E402

REG = REPO / "data" / "tester" / "registry.jsonl"


def _registry(path=REG):
    if not pathlib.Path(path).exists():
        return []
    return [json.loads(l) for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def _series_for(inst: str, interval: str, fetched_on: str):
    """The paper runner's own series access, so the replay steps the bars the
    runner steps. Returns a list of (date, close) or raises."""
    spec = series_spec(inst)
    if interval == "1d" and spec:
        if asset_class_of(inst) is None:
            raise RuntimeError(f"class unresolved for {inst!r}")
        return get_daily(dict(spec, source="eodhd"), fetched_on=fetched_on)
    access = resolve_access(inst, interval, fetched_on=fetched_on)
    if isinstance(access, Blocked):
        raise RuntimeError(f"BLOCKED: {access.reason[:160]}")
    _cls, _cost, series = access
    return series


def replay(as_of: str, *, bars: int = REPLAY_BARS, registry=None) -> dict:
    """{leg key: {"dates": [...], "signals": [...]}} over the last `bars`
    bars, or {"error": ...} per leg that could not be replayed."""
    out = {"as_of": as_of, "bars": bars, "code": code_hash(REPO), "legs": {}}
    for s in (registry if registry is not None else _registry()):
        sid, family = s["strategy_id"], s["family"]
        interval = s.get("interval") or "1d"
        legs = legs_of(s)
        params = {} if family == "buy_and_hold" else rs.GRIDS[family][1]
        for inst in legs:
            key = leg_key(sid, inst, legs)
            try:
                series = _series_for(inst, interval, as_of)
                sigs = _rule_signals(family, params, series)        # {date: position signal}
                dates = [d for d, _ in series][-bars:]
                out["legs"][key] = {"dates": list(dates),
                                    "signals": [_jsonable(sigs.get(d)) for d in dates],
                                    "family": family, "instrument": inst}
            except Exception as exc:                       # noqa: BLE001 - recorded per leg
                out["legs"][key] = {"error": f"{type(exc).__name__}: {str(exc)[:160]}",
                                    "family": family, "instrument": inst}
    return out


def _jsonable(x):
    try:
        json.dumps(x)
        return x
    except TypeError:
        return str(x)


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bars", type=int, default=REPLAY_BARS)
    a = ap.parse_args(argv)
    r = replay(a.as_of, bars=a.bars)
    p = pathlib.Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(r, indent=1, sort_keys=True), encoding="utf-8")
    legs = r["legs"]
    errs = sum(1 for v in legs.values() if "error" in v)
    print(f"replayed {len(legs) - errs} leg(s) on code {r['code']}, {errs} could not be replayed -> {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
