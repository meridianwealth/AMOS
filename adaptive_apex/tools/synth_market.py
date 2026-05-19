import os, json
from datetime import datetime, timedelta
import numpy as np

def _block_schedule(days:int, blocks:int, regimes:list):
    rng=np.random.default_rng(42)
    cut = np.sort(rng.choice(np.arange(1,days), size=blocks-1, replace=False))
    seg=[0]+cut.tolist()+[days]
    schedule=[]
    for i in range(len(seg)-1):
        schedule += [regimes[i % len(regimes)]] * (seg[i+1]-seg[i])
    rng.shuffle(schedule)
    return schedule

def generate(cfg:dict, out_dir:str="data/markets"):
    os.makedirs(out_dir, exist_ok=True)
    model=cfg["synthetic_market_model"]
    days=model["days_generate"]
    bar="5m"  # fixed
    bars_per_day=288
    regimes=model["regimes"]
    schedule=_block_schedule(days, blocks=12, regimes=regimes)

    rng=np.random.default_rng(123)
    start=datetime(2025,1,1)

    def gen_symbol(asset_class, symbol):
        px=100.0 + rng.normal(0,1)
        rows=[]
        for d in range(days):
            reg=schedule[d]
            vol=model["volatility"][reg]
            drift=model["drift"][reg]
            ent=model["entropy_by_regime"][reg]
            for b in range(bars_per_day):
                ts=start + timedelta(days=d, minutes=5*b)
                ret = drift/bars_per_day + vol/np.sqrt(bars_per_day)*rng.normal()
                px = max(0.01, px*(1+ret))
                # OHLCV simplified: o=h=l=c=px with noise
                o=px*(1+rng.normal(0,0.0005))
                c=px*(1+rng.normal(0,0.0005))
                h=max(o,c)*(1+abs(rng.normal(0,0.001)))
                l=min(o,c)*(1-abs(rng.normal(0,0.001)))
                v=abs(rng.normal(0,1))*1000
                spread_bps = model["spread_bps_base"][asset_class] * (1+0.2*(reg=="SHOCK"))
                rows.append({
                  "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  "symbol": symbol,
                  "asset_class": asset_class,
                  "ohlcv": {"o":float(o),"h":float(h),"l":float(l),"c":float(c),"v":float(v)},
                  "price": float(c),
                  "volume": float(v),
                  "spread_bps": float(spread_bps),
                  "regime": reg,
                  "entropy": int(ent)
                })
        p=os.path.join(out_dir,f"{asset_class}_{symbol.replace('/','-')}.jsonl")
        with open(p,"w") as f:
            for r in rows:
                f.write(json.dumps(r)+"\n")
        return p, len(rows)

    manifest=[]
    for ac, syms in model["symbols"].items():
        for s in syms:
            p,n=gen_symbol(ac,s)
            manifest.append({"asset_class":ac,"symbol":s,"path":p,"rows":n})
    with open(os.path.join(out_dir,"MANIFEST.json"),"w") as f:
        json.dump({"generated":len(manifest),"bar_interval":bar,"days":days,"items":manifest}, f, indent=2)
    return manifest
