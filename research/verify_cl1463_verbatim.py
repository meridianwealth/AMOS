import base64, hashlib, html, json, re, sys, unicodedata
from pathlib import Path
D = Path(sys.argv[1])
Q = {
 "S01": ["Figuring out which version introduced the breakage is called culprit finding.",
         "Approximately 60% of the items had a culprit version and 40% did not (as these were caused by a flaky failure).",
         "At Google we consider the passing status of a test to be 100% reliable."],
 "S02": ["with reruns, you do not understand the issue and you can ignore actual problems",
         "developers lose trust in test suites, disregard their signals and integrate features containing real failures"],
 "S03": ["Flaky tests have a strong fault-triggering capability, i.e., more than 1/3 of all regression faults are triggered by a test that exhibits flaky behaviour at some point in time.",
         "Nonetheless, 1,768 (76.2%) out of the 2,320 fault-triggering failures are mislabeled as flaky."],
 "S04": ["which guarantees reported test failures to indicate diff introducing a regression.",
         "Tickets are created for failing tests, which are then triaged either to their respective owners or authors of breaking changes."],
 "S05": ["A passing test indicates the absence of corresponding regression, while a failure is merely a hint to run the test again."],
 "S06": ["Tests that fail in 'without patch' should be ignored, since they're failing without the CL patched in.",
         "when a 'without patch' test fails with a different status, don't ignore it."],
 "S07": ["Existing failures: Tests that failed on both branches."],
 "S08": [],
}
def text_of(sid, raw):
    if sid == "S06":
        t = base64.b64decode(raw).decode("utf-8")
        return t, re.sub(r"\s*\n\s*#\s*", " ", t)   # join comment lines
    t = raw.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style).*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    return t, html.unescape(t)
def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s).strip().lower()
out = {}
for sid, qs in Q.items():
    raw = (D / f"{sid}.raw").read_bytes()
    full, flat = text_of(sid, raw)
    n = norm(flat)
    res = []
    for q in qs:
        hit = norm(q) in n
        near = None
        if not hit:
            k = norm(q)[:40]
            i = n.find(k)
            near = n[i:i+len(q)+40] if i >= 0 else None
        res.append({"quote": q, "verbatim": hit, "near": near})
    out[sid] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "text_chars": len(full), "quotes": res}
    if sid == "S06":
        out[sid]["without_patch_lines_after_100000"] = [m.start() for m in re.finditer("without.patch", full) if m.start() > 100000][:20]
        out[sid]["decoded_sha256"] = hashlib.sha256(full.encode()).hexdigest()
print(json.dumps(out, indent=1))
