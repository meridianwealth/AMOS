import os, json
import streamlit as st
from adaptive_apex.config import load_yaml, ensure_dirs
from adaptive_apex.tools.doctor import run as doctor_run
from adaptive_apex.tools.proof_bundle import build as proof_build

st.set_page_config(page_title="Adaptive Apex One-Click Console", layout="wide")
cfg = load_yaml("config/system.yaml")
ensure_dirs(cfg)

st.title("Adaptive Apex One-Click Console")
st.caption(cfg["meta"]["owner"] + " • " + cfg["meta"]["version"])

tab1, tab2, tab3, tab4 = st.tabs(["Status", "Connections", "Run", "Proof"])

with tab1:
    if st.button("Run Doctor"):
        st.json(doctor_run())
    st.json({"constraints": cfg["constraints"], "gates": cfg["gates"], "program": cfg["testing_program"], "learning_model": cfg["learning_model"]})

def secrets_path():
    return os.path.join(cfg["paths"]["secrets"], "connections.json")

def load_secrets():
    p=secrets_path()
    if not os.path.exists(p):
        return {}
    with open(p,"r") as f:
        return json.load(f)

def save_secrets(d):
    os.makedirs(cfg["paths"]["secrets"], exist_ok=True)
    with open(secrets_path(),"w") as f:
        json.dump(d,f,indent=2)

with tab2:
    st.warning("Keys stored locally in secrets/connections.json. Never paste keys into external tools.")
    secrets=load_secrets()
    # IBKR is the primary required connection
    st.subheader("IBKR (Required for go-live)")
    gw=st.text_input("IBKR gateway URL", value=secrets.get("ibkr",{}).get("gateway_url","http://127.0.0.1:5000"))
    user=st.text_input("IBKR user", value=secrets.get("ibkr",{}).get("user",""))
    pwd=st.text_input("IBKR password", value=secrets.get("ibkr",{}).get("pass",""), type="password")
    if st.button("Save IBKR"):
        secrets["ibkr"]={"gateway_url":gw,"user":user,"pass":pwd}
        save_secrets(secrets)
        st.success("Saved.")
    st.caption("Crypto keys optional. System can fully simulate without any keys.")

with tab3:
    st.write("Run the full importance-ordered program locally:")
    st.code("python -m adaptive_apex.run_oneclick_program --days 30 --trades_per_day 150 --asset_class CRYPTO")
    st.write("Or run from terminal: python -m adaptive_apex.run_oneclick_program")

with tab4:

    st.subheader("Safety Artifacts")
    for fn in ["reconciliation.json","paper_calibration.json","ibkr_smoke.json"]:
        p=os.path.join(cfg["paths"]["artifacts"], fn)
        st.write(fn)
        if os.path.exists(p):
            with open(p,"r") as f:
                st.json(json.load(f))
        else:
            st.info("Not generated yet.")

    pb_path=os.path.join(cfg["paths"]["artifacts"],"proof_bundle.json")
    if st.button("Refresh Proof Bundle View"):
        pass
    if os.path.exists(pb_path):
        with open(pb_path,"r") as f:
            st.json(json.load(f))
    else:
        st.info("No proof bundle yet. Run the program.")
