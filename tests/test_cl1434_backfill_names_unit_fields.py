"""F79 / CL-1434 — the IBKR backfill says, before it writes, which executions
state no price unit, and names the Flex fields that state it.

The plant is a statement without proceeds and netCash (the unit unstated);
the twin is the same statement with them. Both run through the real
`tools/ibkr_backfill.py` `import` dry run.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ACCOUNT = "U0000001"


def _tool():
    spec = importlib.util.spec_from_file_location("ibkr_backfill_cl1434",
                                                  REPO / "tools" / "ibkr_backfill.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _statement(tmp_path, *, with_cash):
    t = {"accountId": ACCOUNT, "currency": "GBP", "assetCategory": "STK", "symbol": "ISUS",
         "conid": "1", "dateTime": "20261105;100000", "tradeDate": "20261105",
         "quantity": "1", "tradePrice": "7681", "ibCommission": "-3", "buySell": "BUY",
         "ibExecID": "E1", "levelOfDetail": "EXECUTION"}
    if with_cash:
        t.update({"proceeds": "-76.81", "netCash": "-79.81"})
    row = "<Trade " + " ".join(f'{k}="{v}"' for k, v in t.items()) + " />"
    p = tmp_path / "s.xml"
    p.write_bytes((f'<FlexQueryResponse queryName="amos" type="AF"><FlexStatements count="1">'
                   f'<FlexStatement accountId="{ACCOUNT}" fromDate="20261101" toDate="20261110" '
                   f'period="Custom" whenGenerated="20261111;101010"><Trades>{row}</Trades>'
                   f"</FlexStatement></FlexStatements></FlexQueryResponse>").encode())
    return p


def _dry_run(tmp_path, capsys, *, with_cash):
    s = _statement(tmp_path, with_cash=with_cash)
    rc = _tool().main(["import", str(s), "--account", ACCOUNT,
                       "--runs", str(tmp_path / "runs.jsonl"),
                       "--held", str(tmp_path / "held.jsonl"),
                       "--recorded-at", "2026-11-11T00:00:00Z"])
    out = capsys.readouterr().out
    assert rc == 0 and "DRY RUN" in out
    assert not (tmp_path / "held.jsonl").exists()        # nothing written
    return out


def test_cl1434_plant_a_statement_without_cash_fields_is_named_before_write(tmp_path, capsys):
    out = _dry_run(tmp_path, capsys, with_cash=False)
    assert "PRICE UNIT NOT STATED by 1 of 1" in out and "E1" in out
    assert "Proceeds" in out and "Net Cash" in out


def test_cl1434_twin_a_statement_with_cash_fields_states_its_unit(tmp_path, capsys):
    out = _dry_run(tmp_path, capsys, with_cash=True)
    assert "PRICE UNIT: stated by all 1 execution(s)" in out
    assert "NOT STATED" not in out
