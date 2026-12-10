"""F101 / CL-1183, four-step note step 1: each option broken alone on the live stores (read-only).

    py -3.14 research/measure_cl1183_options.py --root <live tree>

Reads data/tester/t2_status.json (each strategy's budget record and the framework's venue books) and
data/tester/t1_state.jsonl (each strategy's paper equity path). Writes nothing; prints the measurement.

Options measured:
  E-A  the record says no book-level ES clamp runs (no number moves)
  E-B  es_budget_fraction on the VENUE book's equity (read_book observes equity at fills only)
  E-C  es_budget_fraction on the PAPER book: the equal-weight mean of the T2 candidates' paper bar returns
  F-A  today: a range whose floor exceeds the evidence point is recommended AT the floor
  F-B  NOT FUNDABLE AT FRAMEWORK SIZE: no range where the floor exceeds the point (bound applied)
"""
from __future__ import annotations

import argparse, json, pathlib, sys
from collections import defaultdict


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    a = ap.parse_args(argv)
    root = pathlib.Path(a.root)
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from adaptive_apex.testing.dynamic_envelope import es_budget_fraction, MIN_FORWARD_OBS
    from adaptive_apex.testing.forward_exposure import bar_path

    st = json.loads((root / "data/tester/t2_status.json").read_text(encoding="utf-8"))
    print(f"t2_status as_of {st['as_of']}; {len(st['status'])} strategies")

    # ---- the venue books (E-B)
    for v, rec in (st.get("framework") or {}).get("book", {}).items():
        r = rec.get("reading") or {}
        print(f"E-B venue {v}: state {r.get('state')}, n_fills {r.get('n_fills')}, drawdown {r.get('drawdown')}; "
              f"equity points <= n_fills + 1 = {(r.get('n_fills') or 0) + 1} against the floor {MIN_FORWARD_OBS} "
              f"-> es_budget_fraction 0.0 (below the floor) wherever n_fills + 1 < {MIN_FORWARD_OBS}")

    # ---- the budget records (E-A, F-A, F-B)
    claims = sized = floor_over_point = 0
    by_status = defaultdict(int)
    for sid, row in sorted(st["status"].items()):
        b = row.get("budget") or {}
        if not b:
            continue
        by_status["viable" if b.get("viable") else ("not viable" if b.get("viable") is False else "unmeasured")] += 1
        if "clamps at allocation" in str(b.get("basis", "")):
            claims += 1
        if b.get("recommended_gbp"):
            sized += 1
            basis = b["basis"]
            point = float(basis.split("-> GBP")[1].split(" point")[0].replace(",", ""))
            lo, hi = b["recommended_gbp"]
            fw = basis.split("framework deployed size GBP")[1].split(" ")[0] if "framework deployed size" in basis else None
            over = b["floor_gbp"] > 1.5 * point
            floor_over_point += over
            print(f"F {sid}: point GBP{point:,.0f}, framework bound GBP{fw}, floor GBP{b['floor_gbp']:,.0f}, "
                  f"today (F-A) [{lo:,.0f}, {hi:,.0f}] = {hi / max(point, 1e-9):.1f}x the point; "
                  f"F-B: {'NOT FUNDABLE AT FRAMEWORK SIZE (no range)' if over else 'unchanged'}")
    print(f"budget records: {dict(by_status)}; claiming the ES clamp (E-A's sentence): {claims}; "
          f"with a recommended range: {sized}; of those with the floor above 1.5x the point: {floor_over_point}")

    # ---- the paper book (E-C)
    state = [json.loads(x) for x in (root / "data/tester/t1_state.jsonl").read_text(encoding="utf-8").splitlines()
             if x.strip()]
    from adaptive_apex.testing.window_restart import windowed
    state = windowed(root, state)    # as _budget_for reads it: the window starts at its newest restart
    per_day = defaultdict(list)
    n_paths = 0
    from adaptive_apex.testing.paper_rate import restated_bar_path
    from adaptive_apex.testing.series_seam import on_current
    tel = [json.loads(x) for x in (root / "data/tester/telemetry.jsonl").read_text(encoding="utf-8").splitlines()
           if x.strip()]
    trades = [r for r in on_current(tel) if r.get("shape") in ("trade", "bucket_fields", "series_rebase")]
    unmeasured = 0
    for sid in sorted(st["status"]):
        if not st["status"][sid].get("budget"):
            continue    # the sizer reads only the strategies it wrote a budget record for
        # the sizer's own path (t2_live_run._budget_for): replayed exactly at the judge day, rebases applied
        path = restated_bar_path(state, trades, sid, judge_day=st["as_of"][:10])
        if not isinstance(path, list):
            unmeasured += 1
            continue
        if len(path) < 2:
            continue
        n_paths += 1
        for (d0, e0), (d1, e1) in zip(path, path[1:]):
            if e0 > 0:
                per_day[d1].append(e1 / e0 - 1)
    big = sorted(((abs(x), d) for d, xs in per_day.items() for x in xs), reverse=True)[:3]
    print(f"E-C largest single-strategy steps on the windowed paths: {[(round(x, 4), d) for x, d in big]}")
    days = sorted(per_day)
    book = [sum(per_day[d]) / len(per_day[d]) for d in days]
    nonzero = sum(1 for x in book if abs(x) > 1e-12)
    f = es_budget_fraction(book) if book else 0.0
    print(f"E-C paper book: {n_paths} strategy paths ({unmeasured} UNMEASURED at the judge day), {len(book)} book days ({days[0] if days else '-'} to "
          f"{days[-1] if days else '-'}), {nonzero} non-zero; mean {sum(book) / max(len(book), 1):.6f}; "
          f"es_budget_fraction = {f}; {why_zero(book) if book and f == 0.0 else ''}")
    return 0



def why_zero(book):
    """Which of es_budget_fraction's branches zeroes the paper book (its own code, re-run step by step)."""
    from adaptive_apex.research.monte_carlo import path_risk
    from adaptive_apex.research.drawdown_limit import calculate
    try:
        risk = path_risk(list(book), seed=20260831)
    except Exception as exc:            # noqa: BLE001 — the measurement names the refusal
        return f"path_risk refused: {type(exc).__name__}: {str(exc)[:200]}"
    try:
        calculate(list(book), bootstrap_p95=risk.maxdd_p95)
    except Exception as exc:            # noqa: BLE001
        return (f"drawdown_limit.calculate refused: {type(exc).__name__}: {str(exc)[:200]} "
                f"(maxdd p95 {risk.maxdd_p95:.4f}, p99 {risk.maxdd_p99:.4f}, ruin {risk.ruin_threshold})")
    return f"no refusal: p99 maxDD {risk.maxdd_p99:.4f}, ruin {risk.ruin_threshold}"


if __name__ == "__main__":
    sys.exit(main())
