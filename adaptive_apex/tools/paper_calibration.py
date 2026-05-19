import os, json, math, statistics
from datetime import datetime, timezone
from adaptive_apex.config import load_yaml, ensure_dirs

def utc_now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _percentile(xs, p):
    if not xs: return None
    xs_sorted=sorted(xs)
    k=(len(xs_sorted)-1)*p
    f=math.floor(k); c=math.ceil(k)
    if f==c: return xs_sorted[int(k)]
    d=xs_sorted[f]*(c-k) + xs_sorted[c]*(k-f)
    return d

def compute_from_samples(slippage_bps, latency_ms, fill_fail_flags, partial_flags):
    out={}
    if slippage_bps:
        out["slippage_bps"]={
            "n": len(slippage_bps),
            "mean": statistics.fmean(slippage_bps),
            "p50": _percentile(slippage_bps, 0.50),
            "p90": _percentile(slippage_bps, 0.90),
            "p99": _percentile(slippage_bps, 0.99),
        }
    if latency_ms:
        out["latency_ms"]={
            "n": len(latency_ms),
            "p50": _percentile(latency_ms, 0.50),
            "p90": _percentile(latency_ms, 0.90),
            "p99": _percentile(latency_ms, 0.99),
        }
    if fill_fail_flags:
        out["fill_fail_rate"]=sum(1 for x in fill_fail_flags if x)/len(fill_fail_flags)
    if partial_flags:
        out["partial_fill_rate"]=sum(1 for x in partial_flags if x)/len(partial_flags)
    return out

def main():
    cfg=load_yaml("config/system.yaml")
    ensure_dirs(cfg)

    # INPUT: you can later populate these from IBKR executions + order status.
    # For now, we read optional local sample files if present.
    samples_path=os.path.join(cfg["paths"]["data"], "paper_samples.json")
    samples={"slippage_bps":[], "latency_ms":[], "fill_fail":[], "partial":[], "notes":"Populate data/paper_samples.json from IBKR paper."}
    if os.path.exists(samples_path):
        with open(samples_path,"r") as f:
            samples=json.load(f)

    metrics=compute_from_samples(
        samples.get("slippage_bps", []),
        samples.get("latency_ms", []),
        samples.get("fill_fail", []),
        samples.get("partial", [])
    )

    gate=cfg.get("paper_calibration",{}).get("go_live_gate",{})
    status="INSUFFICIENT_DATA"
    if metrics.get("slippage_bps",{}).get("n",0) >= 50 and metrics.get("latency_ms",{}).get("n",0) >= 50:
        ok = True
        if metrics.get("fill_fail_rate") is not None and metrics["fill_fail_rate"] > gate.get("max_fill_fail_rate", 0.08): ok=False
        if metrics.get("slippage_bps",{}).get("p99") is not None and metrics["slippage_bps"]["p99"] > gate.get("max_p99_slippage_bps", 30.0): ok=False
        if metrics.get("latency_ms",{}).get("p99") is not None and metrics["latency_ms"]["p99"] > gate.get("max_p99_latency_ms", 2000): ok=False
        status="PASS" if ok else "FAIL"

    out={
        "ts": utc_now_iso(),
        "status": status,
        "metrics": metrics,
        "gate": gate,
        "next": [
            "If INSUFFICIENT_DATA: run paper for min_paper_days and populate data/paper_samples.json",
            "If FAIL: tighten EQS, enforce limit-only, raise PwC thresholds, or improve infra latency",
            "If PASS: allow micro-notional live (still fail-closed)"
        ]
    }

    os.makedirs(cfg["paths"]["artifacts"], exist_ok=True)
    with open(os.path.join(cfg["paths"]["artifacts"], "paper_calibration.json"),"w") as f:
        json.dump(out,f,indent=2)

    print("Wrote artifacts/paper_calibration.json")
    print(out)

if __name__=="__main__":
    main()
