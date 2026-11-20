"""F14 / R-F14L-3, PROVISIONAL (Hussain's direction, ledger 0766b79b): every judged
row names the reader its verdict assumes, its fill offset and that reader's
measured arrival. REPORT ONLY: no pass or fail word, no gate, UNMEASURED never
zero.

PLANT: the judge's row carried no such field. TWIN: a reader with no arrival
record reads UNMEASURED, and a measured one reads its summary.
"""

import ast
import json
from pathlib import Path

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import arrival_record as ar

REPO = Path(__file__).resolve().parents[1]
FILL = {"state": "PRICED", "plan": {"convention": "next_open", "reason": "x"}, "gates": False}


def test_plant_the_judged_row_carries_the_arrival_record():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "judge_survivor")
    body = ast.get_source_segment(src, fn)
    assert '"arrival": _arrival_block(inst_key, interval, _fill_block)' in body


def test_twin_a_reader_with_no_arrival_record_reads_unmeasured_never_zero():
    b = ar.block("AAPL.US", "1d", FILL, summary={"sources": {}})
    assert b["reader"] == "eodhd" and b["fill"]["convention"] == "next_open"
    assert b["arrival"]["state"] == "UNMEASURED" and "not zero" in b["arrival"]["reason"]
    assert b["gates"] is False
    text = json.dumps(b).upper()
    for word in ("PASS", "FAIL", "REFUSE"):
        assert word not in text


def test_a_measured_reader_reads_its_summary(tmp_path):
    root = tmp_path
    cache = root / "data" / "cache"
    cache.mkdir(parents=True)
    path = cache / "AAA_US_1h.csv"
    for k in range(32):
        rows = "".join(f"2026-10-{1 + j // 7:02d} {14 + j % 7}:00,{1 + j}\n" for j in range(k + 2))
        last_day = 1 + (k + 1) // 7
        md._publish(path, "date,value\n" + rows,
                    {"vendor": "eodhd-intraday", "fetched_on": f"2026-10-{last_day:02d}",
                     "observed_at": f"2026-10-{last_day + 1:02d}T06:{k % 60:02d}:00+00:00"})
    ar._SUMMARY.clear()
    b = ar.block("AAA.US", "1h", FILL, root=str(root))
    assert b["reader"] == "eodhd" and b["arrival"].get("source") == "eodhd-intraday"
    assert b["arrival"]["n"] >= 1 and b["arrival"]["as_of_observation"]


def test_the_block_never_raises_and_reads_no_clock():
    b = ar.block("NOT_A_SYMBOL", "7m", None, summary={"sources": {}})
    assert b["reader"] in ("unrouted",) or b["arrival"]["state"] == "UNMEASURED"
    src = (REPO / "adaptive_apex" / "research" / "arrival_record.py").read_text(encoding="utf-8")
    for clock in ("time.time", ".now(", ".today(", "utcnow"):
        assert clock not in src
