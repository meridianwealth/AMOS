import os, json
from datetime import datetime
from adaptive_apex.config import load_yaml
from adaptive_apex.tools.replay import replay_check

def build(extra:dict=None)->dict:
    cfg=load_yaml("config/system.yaml")
    log_path=os.path.join(cfg["paths"]["logs"],"decisions.jsonl")
    rep=replay_check(log_path, n=cfg["gates"]["replay"]["check_last_n"])
    bundle={
      "ts": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
      "replay": rep,
      "labels": {"would_fill_populated": None, "net_after_costs_populated": None},
      "stress": {"active_multiplier": None},
      "oos": {"purged_walkforward": None, "splits": None},
      "shadow": {"leaderboard": None},
      "go_no_go": "NO_GO_UNTIL_LABELS+REPLAY+OOS_OK"
    }
    if extra:
        bundle.update(extra)
    os.makedirs(cfg["paths"]["artifacts"], exist_ok=True)
    with open(os.path.join(cfg["paths"]["artifacts"],"proof_bundle.json"),"w") as f:
        json.dump(bundle,f,indent=2)
    return bundle
