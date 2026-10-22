import sys, os, json
sys.path.insert(0, r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
from adaptive_apex.governance import live_stores as LS
repo = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
d = LS.drift(repo)
for k, v in d.items():
    print(k, len(v))
    for p in v[:15]:
        st = os.stat(os.path.join(repo, p)) if os.path.exists(os.path.join(repo,p)) else None
        import datetime
        print("   ", p, LS.classify(p), datetime.datetime.fromtimestamp(st.st_mtime).isoformat()[:16] if st else "-")
