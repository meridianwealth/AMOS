"""HC.governance.lens_record — the break-test lens's two rates, read every
night beside the thresholds they are judged against (F193 / CL-781; register
row I57 HC-LENS-RECORD).

THE GAP, NAMED BEFORE THE BUILD (R3). `X24`'s lens (ratified, addendum 602)
selects break-test items by claim type, and is justified ONLY inside two
measured bounds: above 6% skim (below it the fixed list is better) and below
20% misclassification (above it the lens is worse than the fixed list and is
withdrawn). `adaptive_apex/research/breaktest_record.py` turns both into
measurements from the record `data/research/break_tests.jsonl`. Nothing read
that record: only two MC gates import the module, so the limit the lens's
adoption rests on was a limit nobody reports, which is a limit nobody can
enforce (Leveson). The store also stopped growing on 2026-10-06 at three
tests, and nothing said so.

WHAT THIS DOES. One receipt a night: both rates WITH their denominators and
the two ratified thresholds beside them, read from `config/delegation_interval.yaml`
(`break_test_lens`), never copied here; UNMEASURED below the record's ruled
floor of 30 rather than a number; the misclassification rate declared a LOWER
BOUND over DISCOVERED faults; the store's size (rows, tests) so a store that
has stopped growing is visible night on night; and every row §25 does not
admit NAMED and NOT COUNTED (`breaktest_record.admissible`).

AMBER when the record says the lens should not stand as used: a measured skim
rate BELOW the skim threshold (the fixed list is better), a measured
misclassification rate ABOVE its threshold (the lens is worse than the fixed
list), or any inadmissible row in the store. GREEN when a rate is measured and
inside its bound; SKIPPED (UNMEASURED) when neither rate reaches its floor;
ERROR when the store or the thresholds cannot be read. What follows from an
AMBER — keeping, withdrawing or re-measuring the lens — is the owner's at the
sitting; this question changes nothing.

Born in SHADOW (H68): it measures from the first night and may not alarm until
the detector gate adopts it.
"""
from __future__ import annotations

import os
from typing import Optional, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.governance.lens_record"
COMPONENT = (50, "Harness itself")      # the estate's governance of its own build
INTERVAL_REL = os.path.join("config", "delegation_interval.yaml")


def _receipt(run_on: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CAPABILITY", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


def thresholds(repo_root: str = ".") -> Tuple[float, float]:
    """(skim, misclassification) from the ratified file. Raises when either
    is absent: no default, because a default here is a number nobody ruled."""
    import yaml
    with open(os.path.join(repo_root, INTERVAL_REL), encoding="utf-8") as fh:
        lens = (yaml.safe_load(fh) or {}).get("break_test_lens") or {}
    return float(lens["skim_threshold"]), float(lens["misclass_threshold"])


def _pct(v: Optional[float], have: int, floor: int) -> str:
    return f"UNMEASURED ({have} of {floor} needed)" if v is None else f"{v:.1%}"


def reading_for(repo_root: str = ".", *, store: Optional[str] = None,
                limits: Optional[Tuple[float, float]] = None) -> Tuple[str, str, str]:
    """(outcome, inputs note, detail). `store` and `limits` are injectable
    for tests and gates."""
    from adaptive_apex.research import breaktest_record as BR
    path = store or os.path.join(repo_root, BR.STORE_REL)
    skim_t, mis_t = limits if limits is not None else thresholds(repo_root)
    note = f"the lens record {path}; thresholds from {INTERVAL_REL}"
    if not os.path.exists(path):
        return "SKIPPED", note, "UNMEASURED - the lens record does not exist: nothing was ever prescribed"
    rows = BR._read(path)
    r = BR.rates(rows)
    floor = BR.OBSERVATION_FLOOR
    line = (f"skim {_pct(r.skim_rate, r.prescribed_items, floor)} "
            f"({r.skipped_items} skipped of {r.prescribed_items} prescribed, {r.tests} tests) "
            f"against {skim_t:.0%} (below it the FIXED list is better) || "
            f"misclassification {_pct(r.misclassification_rate, r.faults_found, floor)} "
            f"({r.misclassified} of {r.faults_found} found faults caught outside the "
            f"prescription) against {mis_t:.0%} (above it the lens is WORSE than the fixed "
            f"list) - a LOWER BOUND, over DISCOVERED faults only || "
            f"store: {len(rows)} rows, {len({x.get('test_id') for x in rows})} tests"
            # F231 / CL-881 (R-CL881-1, PROVISIONAL): a catch the break test made itself is never
            # outside its prescription, so it is shown and not counted; an unmarked one is counted
            + (f" || {r.in_test_catches} catch(es) by the break test itself, NOT counted"
               if r.in_test_catches else "")
            + (f" || {r.unmarked_catches} counted catch(es) carry no found mark and may be "
               "in-test catches (written before R-CL881-1)" if r.unmarked_catches else ""))
    bad = []
    if r.inadmissible:
        bad.append(f"{len(r.inadmissible)} row(s) section 25 does not admit, NOT counted: "
                   + "; ".join(r.inadmissible))
    if r.skim_rate is not None and r.skim_rate < skim_t:
        bad.append(f"skim {r.skim_rate:.1%} is below {skim_t:.0%}: the record says the "
                   "fixed list is better than the lens")
    if r.misclassification_rate is not None and r.misclassification_rate > mis_t:
        bad.append(f"misclassification {r.misclassification_rate:.1%} is above "
                   f"{mis_t:.0%}: the record says the lens is worse than the fixed list")
    if bad:
        return "AMBER", note, "; ".join(bad) + " || " + line
    if r.skim_rate is None and r.misclassification_rate is None:
        return "SKIPPED", note, "UNMEASURED - " + line
    return "GREEN", note, line


def lens_receipt(run_on: str, repo_root: str = ".", shadow: bool = False, **kw) -> CheckReceipt:
    try:
        outcome, note, detail = reading_for(os.path.abspath(repo_root), **kw)
    except Exception as exc:                     # a question never takes the nightly down
        return _receipt(run_on, "ERROR", "the lens record and its thresholds",
                        f"{type(exc).__name__}: {str(exc)[:200]}")
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW - not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return _receipt(run_on, outcome, note, detail)
