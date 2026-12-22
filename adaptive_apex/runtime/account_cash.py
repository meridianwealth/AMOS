"""F268 / CL-1501 — the account's cash and holdings, read before an ENTRY is sent.

THE GAP (R3). `testing/t2_live_gate.net_book_check` (T-R9: *"the mandate gates
see the BOOK, not the strategy"*; no net short, no cost beyond cash) had no
caller. CL-1168's fix caps the live pilot book at the ruled envelope's count and
GBP ceiling from the order journal, which is what AMOS has SENT; nothing read
what the account can PAY for. An entry within the caps went whatever the cash,
and the venue's own funds refusal was the only bound.

WHAT THIS DOES. `entry_refusals(adapter, venue, entries)` reads the venue's
available cash ONCE for the batch, in each entry's quote currency, and runs
every entry through `net_book_check` in order, drawing the cash down by each
admitted entry's cost, so a batch of entries cannot together spend cash any one
of them would see. It returns a refusal reason per refused entry. An account
that cannot be read refuses every entry by name: never an unbounded send (the
same rule as CL-1168's unreadable envelope). No new number.

THE READINGS, per venue, each the adapter's own:
* Kraken: `get_account_snapshot()` -> `BalanceEx` `balance - hold_trade` of the
  pair's quote asset (`live_kraken_adapter._ASSETS`): the adapter's docstring
  quotes Kraken's *"available balance = balance + credit - credit_used -
  hold_trade"*; credit is not counted, so the figure is never above it. A
  `Balance` fallback carries no hold and is read as the balance.
* IBKR: `get_account_snapshot()` -> `cash` (`portfolio/summary`
  `totalcashvalue`, `connectors/ibkr_state_provider._account_summary`). It does
  not net open orders; CL-1168's pilot book bounds those.
* Holdings: the venue's position in the instrument where the adapter lists it
  under the venue's name (Kraken `symbol`; IBKR `ticker` or `contractDesc`),
  else 0. For an ENTRY (a buy) only a short book could make it net short.

UNITS. The cost is `quantity x sizing price`, in the order's quote unit, the
product T2 and the bar loop size to equal the GBP notional under their existing
1:1 a priori (`qty = notional_gbp / price`). The cash is compared in that same
convention. The conversion is CL-1118's, and it changes both sides together.
"""
from __future__ import annotations

from typing import Dict, List, Mapping, Optional, Sequence, Tuple


class AccountCashUnread(RuntimeError):
    """The venue's account could not be read: no entry may be sent unbounded."""


def _kraken_quote(vsym: str) -> Optional[str]:
    from adaptive_apex.execution import live_kraken_adapter as k
    return (getattr(k, "_ASSETS", {}).get(vsym) or (None, None))[1]


def available_cash(snapshot: Mapping, venue: str, vsym: str) -> Tuple[float, str]:
    """(cash, basis) from one account snapshot, or AccountCashUnread."""
    if venue == "kraken":
        quote = _kraken_quote(vsym)
        bal = (snapshot or {}).get("balances")
        if not quote or not isinstance(bal, Mapping) or quote not in bal:
            raise AccountCashUnread(f"kraken: no {quote or 'quote'} balance for {vsym} "
                                    f"in the account snapshot")
        held = float(((snapshot or {}).get("held") or {}).get(quote, 0.0) or 0.0)
        return (float(bal[quote]) - held,
                f"kraken {snapshot.get('basis') or 'balance'} {quote} balance less hold_trade")
    if venue == "ibkr":
        cash = (snapshot or {}).get("cash")
        if cash is None:
            raise AccountCashUnread("ibkr: portfolio/summary carried no totalcashvalue")
        return float(cash), f"ibkr totalcashvalue ({snapshot.get('currency') or 'currency unstated'})"
    raise AccountCashUnread(f"no account cash reading is defined for venue {venue!r}")


def held_quantity(positions: Sequence, venue: str, vsym: str) -> float:
    """The venue's position in `vsym`, 0 where none is listed under that name."""
    total = 0.0
    for p in positions or []:
        if not isinstance(p, Mapping):
            continue
        name = p.get("symbol") if venue == "kraken" else (p.get("ticker") or p.get("contractDesc"))
        if name == vsym:
            total += float((p.get("quantity") if venue == "kraken" else p.get("position")) or 0.0)
    return total


def entry_refusals(adapter, venue: str,
                   entries: Sequence[Tuple[str, str, float, float]]) -> Dict[str, str]:
    """`entries`: (key, venue symbol, quantity, sizing price), in send order.
    Returns {key: why} for each entry refused; an admitted entry is absent."""
    from adaptive_apex.testing.t2_live_gate import LiveGateMisuse, net_book_check
    if not entries:
        return {}
    try:
        snap = adapter.get_account_snapshot()
        positions = adapter.get_open_positions()
    except Exception as exc:                                   # noqa: BLE001
        why = (f"CL-1501: the {venue} account could not be read, so no entry is sent "
               f"unbounded: {type(exc).__name__}: {str(exc)[:120]}")
        return {k: why for k, *_ in entries}
    spent: Dict[str, float] = {}
    out: Dict[str, str] = {}
    for key, vsym, qty, px in entries:
        try:
            cash, basis = available_cash(snap, venue, vsym)
        except AccountCashUnread as exc:
            out[key] = f"CL-1501: no entry is sent unbounded: {exc}"
            continue
        pot = _kraken_quote(vsym) if venue == "kraken" else "account"
        left = cash - spent.get(pot, 0.0)
        try:
            net_book_check(instrument=vsym, live_positions={vsym: held_quantity(positions, venue, vsym)},
                           order_qty=float(qty), price=float(px), cash_available=left)
        except LiveGateMisuse as exc:
            out[key] = f"CL-1501 (T-R9, {basis}, {left:.2f} left in this batch): {exc}"
            continue
        spent[pot] = spent.get(pot, 0.0) + float(qty) * float(px)
    return out
