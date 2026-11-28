from __future__ import annotations
import json, os, hashlib
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple, Protocol

def utc_now_iso(now: Optional[datetime] = None) -> str:
    if now is None:
        now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")

def sha256_json(obj: Any) -> str:
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()

class BrokerStateProvider(Protocol):
    def get_broker_state(self) -> Dict[str, Any]: ...
    def cancel_order(self, order_id: str) -> Dict[str, Any]: ...
    def cancel_all_orders_for_symbol(self, symbol: str) -> Dict[str, Any]: ...

@dataclass
class ExpectedOrder:
    order_id: str
    symbol: str
    side: str
    qty: float
    order_type: str
    status: str = "EXPECTED"

@dataclass
class ExpectedPosition:
    symbol: str
    qty: float
    avg_price: float
    protective_orders_required: bool = True

@dataclass
class ExpectedState:
    ts: str
    last_decision_id: Optional[str] = None
    positions: List[ExpectedPosition] = field(default_factory=list)
    orders: List[ExpectedOrder] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ts": self.ts,
            "last_decision_id": self.last_decision_id,
            "positions": [asdict(p) for p in self.positions],
            "orders": [asdict(o) for o in self.orders],
        }

@dataclass
class DriftItem:
    kind: str
    severity: str  # INFO/WARN/CRITICAL/FATAL
    symbol: Optional[str]
    details: Dict[str, Any]

@dataclass
class ReconcileResult:
    ts: str
    ok_to_trade: bool
    stale: bool
    drift_severity: str
    drift_items: List[DriftItem]
    actions_taken: List[Dict[str, Any]]
    broker_hash: str
    expected_hash: str

@dataclass
class ReconcileConfig:
    artifacts_dir: str = "artifacts"
    stale_seconds_max: int = 5
    qty_tol: float = 1e-8
    avg_price_tol_pct: float = 0.0025
    cancel_unknown_orders: bool = True
    cancel_all_on_fatal: bool = True
    block_on: Tuple[str, ...] = ("CRITICAL", "FATAL")

def _rank(sev: str) -> int:
    return {"NONE":0,"INFO":1,"WARN":2,"CRITICAL":3,"FATAL":4}.get(sev, 4)

def _max(items: List[DriftItem]) -> str:
    if not items: return "NONE"
    return max(items, key=lambda x: _rank(x.severity)).severity

def _is_stale(ts_iso: str, max_s: int, now: datetime) -> bool:
    try:
        bt = datetime.strptime(ts_iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except Exception:
        return True
    age = (now - bt).total_seconds()
    return age > max_s

def reconcile(
    provider: BrokerStateProvider,
    expected: ExpectedState,
    cfg: ReconcileConfig,
    now: Optional[datetime] = None,
) -> ReconcileResult:
    if now is None:
        now = datetime.now(timezone.utc)

    broker = provider.get_broker_state()
    broker_hash = sha256_json(broker)
    expected_hash = sha256_json(expected.to_dict())

    stale = _is_stale(broker.get("ts",""), cfg.stale_seconds_max, now)
    drift: List[DriftItem] = []
    actions: List[Dict[str, Any]] = []

    b_pos = {p["symbol"]: p for p in broker.get("positions", [])}
    b_orders = {str(o["order_id"]): o for o in broker.get("orders", [])}
    e_pos = {p.symbol: p for p in expected.positions}
    e_orders = {str(o.order_id): o for o in expected.orders}

    # expected -> broker
    for sym, ep in e_pos.items():
        bp = b_pos.get(sym)
        if bp is None:
            if abs(ep.qty) > cfg.qty_tol:
                drift.append(DriftItem("MISSING_BROKER_POSITION","CRITICAL",sym,{"expected_qty":ep.qty,"expected_avg_price":ep.avg_price}))
            continue
        bq = float(bp.get("qty", 0.0))
        if abs(bq - ep.qty) > cfg.qty_tol:
            drift.append(DriftItem("POSITION_QTY_MISMATCH","CRITICAL",sym,{"broker_qty":bq,"expected_qty":ep.qty}))
        bap = float(bp.get("avg_price", 0.0))
        if ep.avg_price > 0 and abs(bq) > cfg.qty_tol:
            diff_pct = abs(bap - ep.avg_price) / ep.avg_price
            if diff_pct > cfg.avg_price_tol_pct:
                drift.append(DriftItem("AVG_PRICE_MISMATCH","WARN",sym,{"broker_avg_price":bap,"expected_avg_price":ep.avg_price,"diff_pct":diff_pct}))

    # broker -> expected (most important)
    for sym, bp in b_pos.items():
        if sym not in e_pos and abs(float(bp.get("qty", 0.0))) > cfg.qty_tol:
            drift.append(DriftItem("UNKNOWN_BROKER_POSITION","FATAL",sym,{"broker_qty":float(bp.get("qty",0.0)),"avg_price":float(bp.get("avg_price",0.0))}))

    # orders
    for oid, eo in e_orders.items():
        if oid not in b_orders and eo.status not in ("FILLED","CANCELED"):
            drift.append(DriftItem("MISSING_BROKER_ORDER","WARN",eo.symbol,{"expected_order_id":oid,"expected_status":eo.status}))
    for oid, bo in b_orders.items():
        if oid not in e_orders:
            st = str(bo.get("status","")).upper()
            sev = "CRITICAL" if st in ("SUBMITTED","WORKING","PRESUBMITTED") else "WARN"
            drift.append(DriftItem("UNKNOWN_BROKER_ORDER",sev,bo.get("symbol"),{"broker_order":bo}))

    # fills traceability (keep WARN by default)
    for f in broker.get("fills", [])[-50:]:
        if not f.get("order_id"):
            drift.append(DriftItem("UNTRACEABLE_FILL","WARN",f.get("symbol"),{"fill":f}))

    if stale:
        drift.append(DriftItem("STALE_BROKER_STATE","CRITICAL",None,{"max_seconds":cfg.stale_seconds_max}))

    drift_sev = _max(drift)

    # safe auto repair
    if cfg.cancel_unknown_orders and _rank(drift_sev) >= _rank("CRITICAL"):
        for item in drift:
            if item.kind == "UNKNOWN_BROKER_ORDER" and item.severity in ("CRITICAL","FATAL"):
                oid = str(item.details.get("broker_order",{}).get("order_id",""))
                if oid:
                    try:
                        res = provider.cancel_order(oid)
                        actions.append({"action":"CANCEL_UNKNOWN_ORDER","order_id":oid,"result":res})
                    except Exception as e:
                        actions.append({"action":"CANCEL_UNKNOWN_ORDER_FAILED","order_id":oid,"error":repr(e)})

    if cfg.cancel_all_on_fatal and drift_sev == "FATAL":
        for oid in list(b_orders.keys()):
            try:
                res = provider.cancel_order(oid)
                actions.append({"action":"CANCEL_ALL_ON_FATAL","order_id":oid,"result":res})
            except Exception as e:
                actions.append({"action":"CANCEL_ALL_ON_FATAL_FAILED","order_id":oid,"error":repr(e)})

    ok_to_trade = (drift_sev not in cfg.block_on) and (not stale)

    out = ReconcileResult(
        ts=utc_now_iso(now),
        ok_to_trade=ok_to_trade,
        stale=stale,
        drift_severity=drift_sev,
        drift_items=drift,
        actions_taken=actions,
        broker_hash=broker_hash,
        expected_hash=expected_hash
    )

    os.makedirs(cfg.artifacts_dir, exist_ok=True)
    from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
    _dr.write_text(os.path.join(cfg.artifacts_dir,"reconciliation.json"), json.dumps({
            "ts": out.ts,
            "ok_to_trade": out.ok_to_trade,
            "stale": out.stale,
            "drift_severity": out.drift_severity,
            "broker_hash": out.broker_hash,
            "expected_hash": out.expected_hash,
            "drift_items": [asdict(x) for x in out.drift_items],
            "actions_taken": out.actions_taken
        }, indent=2))

    return out
