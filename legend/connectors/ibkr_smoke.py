import json, os
from datetime import datetime
from adaptive_apex.config import load_yaml, ensure_dirs
from adaptive_apex.connectors.ibkr_adapter import IBKRAdapter, IBKRConfig

def _utc():
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

def _load_secrets(cfg):
    p = os.path.join(cfg["paths"]["secrets"], "connections.json")
    if not os.path.exists(p):
        return {}
    with open(p, "r") as f:
        return json.load(f)

def main():
    cfg = load_yaml("config/system.yaml")
    ensure_dirs(cfg)
    secrets = _load_secrets(cfg)
    ib = secrets.get("ibkr", {})
    gw = ib.get("gateway_url") or os.environ.get("IBKR_GATEWAY_URL") or "http://127.0.0.1:5000"

    a = IBKRAdapter(IBKRConfig(gateway_url=gw))
    out = {"ts": _utc(), "gateway_url": gw, "tickle": None, "auth": None, "heartbeat": None, "ok": False, "error": None}

    try:
        out["tickle"] = a.tickle()
        out["auth"] = a.is_authenticated()
        out["heartbeat"] = a.heartbeat()
        out["ok"] = bool(out["auth"])
        if not out["ok"]:
            out["error"] = "NOT_AUTHENTICATED (log into IBKR gateway / session expired)"
    except Exception as e:
        out["error"] = repr(e)

    with open(os.path.join(cfg["paths"]["artifacts"], "ibkr_smoke.json"), "w") as f:
        json.dump(out, f, indent=2)

    print("Wrote artifacts/ibkr_smoke.json")
    print(out)

if __name__ == "__main__":
    main()
