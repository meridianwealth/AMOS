import os, json
from adaptive_apex.config import load_yaml, ensure_dirs
from adaptive_apex.runtime.reconcile import ExpectedState, ExpectedPosition, ExpectedOrder, ReconcileConfig, reconcile
from adaptive_apex.connectors.ibkr_state_provider import IBKRStateProvider, IBKRStateConfig
from adaptive_apex.tools.paper_calibration import main as paper_calibration_main

def load_secrets(cfg):
    p = os.path.join(cfg["paths"]["secrets"], "connections.json")
    if not os.path.exists(p):
        return {}
    with open(p,"r") as f:
        return json.load(f)

def main():
    cfg=load_yaml("config/system.yaml")
    ensure_dirs(cfg)
    secrets=load_secrets(cfg)
    ib=secrets.get("ibkr", {})
    gw = ib.get("gateway_url","http://127.0.0.1:5000")

    provider = IBKRStateProvider(IBKRStateConfig(gateway_url=gw, account_id=ib.get("account_id")))

    # Expected state source: placeholder.
    # In production: derive from decision log + order intents store.
    expected = ExpectedState(ts="1970-01-01T00:00:00Z", positions=[], orders=[])

    rc = cfg.get("reconciliation", {})
    r_cfg = ReconcileConfig(
        artifacts_dir=cfg["paths"]["artifacts"],
        stale_seconds_max=int(rc.get("stale_seconds_max",5)),
        qty_tol=float(rc.get("qty_tol",1e-8)),
        avg_price_tol_pct=float(rc.get("avg_price_tol_pct",0.0025)),
        cancel_unknown_orders=bool(rc.get("cancel_unknown_orders",True)),
        cancel_all_on_fatal=bool(rc.get("cancel_all_on_fatal",True)),
        block_on=tuple(rc.get("block_on",["CRITICAL","FATAL"]))
    )

    # 1) Reconcile
    try:
        res = reconcile(provider, expected, r_cfg)
    except Exception as e:
        # fail closed if provider not implemented
        out={"ok_to_trade":False,"error":repr(e),"hint":"Implement IBKRStateProvider endpoints in ibkr_state_provider.py"}
        with open(os.path.join(cfg["paths"]["artifacts"],"reconciliation.json"),"w") as f:
            json.dump(out,f,indent=2)
        print(out)
        return

    # 2) Paper calibration gate (optional)
    if cfg.get("paper_calibration",{}).get("enabled", False):
        paper_calibration_main()

    print("Live guard complete. ok_to_trade=", res.ok_to_trade)

if __name__=="__main__":
    main()
