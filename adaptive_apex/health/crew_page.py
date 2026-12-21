"""The Crew page — one word per component, the failing checker, the
runbook line. Build step 9. Generated HTML, written under data/health/
(the harness's own surface; it edits no loop).

The 80/20 goal turns on here: an I/D/R symptom resolves from the page —
the runbook entry, its checks, its measured vindication label and its fix
class are ON the page, so the operator acts without a Claude Code session.
C and G rows carry their work-order id instead: those are the <= 20%.
"""

from __future__ import annotations

import html
import os
from typing import Dict, Iterable, List, Optional

from . import HEALTH_DATA_DIR
from .ledger import CheckReceipt, component_score
from .question_bank import COMPONENTS, build_bank, coverage, WIRED_AT_BUILD
from .runbooks import RUNBOOK, VindicationLedger
from .work_orders import WorkOrder

PAGE_BASENAME = "crew_page.html"


def _coverage_line(bank_cov: dict, mon: Optional[dict]) -> str:
    if mon is None:
        return (f"Question bank: {bank_cov['monitors']} monitors wired of "
                f"{bank_cov['total_questions']} registered questions "
                f"({bank_cov['share_wired']:.0%} — the rest are REGISTERED, "
                "visibly, not passing).")
    return (f"Question bank: all {mon['wired']} questions wired — "
            f"{mon['evaluated']} evaluated tonight "
            f"(green {mon['green']} / amber {mon['amber']} / "
            f"red {mon['red']}), {mon['measuring_or_waiting']} measuring or "
            f"waiting on a NAMED input ({mon['unnamed_skips']} unnamed — "
            "must be zero).")


def render_crew_page(receipts: List[CheckReceipt],
                     work_orders: Iterable[WorkOrder],
                     vindication: VindicationLedger,
                     run_on: str,
                     graded_checkers: Iterable[str],
                     out_root: str = HEALTH_DATA_DIR,
                     monitor_coverage: Optional[dict] = None) -> str:
    """Render and write the page; returns the path. Pure inputs -> same
    page: run_on is threaded in, no clock.

    ``monitor_coverage`` is monitors.coverage_of()'s dict from tonight's
    run — wired / evaluated / measuring-or-waiting, every skip naming its
    input. (2026-09-05: all bank questions are wired; the honest split is
    now evaluated vs waiting, and the page says which.)"""
    bank = build_bank(WIRED_AT_BUILD)
    cov = coverage(bank)
    by_comp: Dict[int, List[CheckReceipt]] = {}
    for r in receipts:
        by_comp.setdefault(r.component_no, []).append(r)

    rows = []
    for no in sorted(COMPONENTS):
        label, loop = COMPONENTS[no]
        score = component_score(by_comp.get(no, []),
                                graded_checkers=graded_checkers)
        word = html.escape(str(score["word"]))
        failing = score["failing_checker"] or ""
        rows.append(
            f"<tr><td>{no}</td><td>{html.escape(label)}</td>"
            f"<td>{html.escape(loop)}</td>"
            f"<td class='w-{word.replace(' ', '-')}'>{word}</td>"
            f"<td>{html.escape(failing)}</td></tr>")

    orders_rows = []
    for o in work_orders:
        orders_rows.append(
            f"<tr><td>{html.escape(o.order_id)}</td>"
            f"<td>{o.origin_component_no}</td>"
            f"<td>{html.escape(', '.join(o.lenses))}</td>"
            f"<td>{o.severity:.0f}</td>"
            f"<td>{html.escape(o.status)}</td></tr>")

    runbook_rows = []
    for e in RUNBOOK:
        runbook_rows.append(
            f"<tr><td>{e.entry_id}</td><td>{html.escape(e.symptom)}</td>"
            f"<td>{html.escape(e.checks)}</td>"
            f"<td>{html.escape(e.likely_cause)} — "
            f"{html.escape(vindication.label(e.entry_id))}</td>"
            f"<td>{html.escape(e.fix_class)}</td></tr>")

    page = f"""<title>AMOS Crew</title>
<style>
 body {{ font-family: -apple-system, 'Segoe UI', sans-serif; margin: 2rem;
        background: #f6f7f5; color: #1f2823; }}
 table {{ border-collapse: collapse; margin: 1rem 0 2rem; }}
 td, th {{ border-bottom: 1px solid #d9dfd9; padding: .3rem .7rem;
          font-size: .9rem; text-align: left; }}
 .w-fine {{ color: #3e7a4e; font-weight: 600; }}
 .w-watch {{ color: #96690f; font-weight: 600; }}
 .w-failing {{ color: #a83b31; font-weight: 700; }}
 .w-not-graded {{ color: #5c6862; }}
 h2 {{ margin-top: 2rem; }}
</style>
<h1>AMOS Crew — {html.escape(run_on)}</h1>
<p>{_coverage_line(cov, monitor_coverage)}
Graded checkers this run: {html.escape(', '.join(graded_checkers))}.</p>
<h2>Components</h2>
<table><tr><th>#</th><th>Component</th><th>Loop</th><th>Word</th>
<th>Failing checker</th></tr>{''.join(rows)}</table>
<h2>Open work orders (severity-ordered; WIP cap 8)</h2>
<table><tr><th>Order</th><th>Origin</th><th>Lenses</th><th>Severity</th>
<th>Status</th></tr>{''.join(orders_rows) or
    '<tr><td colspan=5>none</td></tr>'}</table>
<h2>Runbooks (I/D/R resolve from this page; C/G go to a work order)</h2>
<table><tr><th>#</th><th>Symptom</th><th>Checks</th><th>Cause</th>
<th>Fix class</th></tr>{''.join(runbook_rows)}</table>
"""
    os.makedirs(out_root, exist_ok=True)
    path = os.path.join(out_root, PAGE_BASENAME)
    from adaptive_apex.runtime import durable_replace as _dr
    _dr.write_text(path, page, encoding="utf-8")   # F98 / CL-1418: whole or not at all
    return path
