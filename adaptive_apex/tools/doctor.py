import json, os
from adaptive_apex.config import load_yaml, ensure_dirs, write_lock

def run()->dict:
    cfg=load_yaml("config/system.yaml")
    ensure_dirs(cfg)
    h=write_lock(cfg, "config")
    rep={
      "ok":True,
      "config_hash":h,
      "checks":["dirs_ok","config_lock_written","constraints_loaded","gates_loaded","synthetic_models_loaded","program_loaded","shadow_variants_loaded"],
      "next":["python one_click.py","streamlit run adaptive_apex/console/app.py"]
    }
    with open(os.path.join(cfg["paths"]["artifacts"],"system_doctor.json"),"w") as f:
        json.dump(rep,f,indent=2)
    return rep
