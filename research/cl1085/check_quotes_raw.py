"""Compare every step-2 quote of R-CL1085-1 with the raw bytes of its source. Prints only."""
import difflib, hashlib, html, re, sys
from html.parser import HTMLParser
from pathlib import Path

RAW = Path(sys.argv[1])


class _T(HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, t, a):
        if t in ("script", "style"): self.skip += 1
    def handle_endtag(self, t):
        if t in ("script", "style") and self.skip: self.skip -= 1
    def handle_data(self, d):
        if not self.skip: self.out.append(d)


def text(name):
    b = (RAW / name).read_bytes()
    if b[:5] == b"%PDF-":
        from pypdf import PdfReader
        import io
        t = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(b)).pages)
    elif name.startswith("V4") and not name.endswith("d") or name.endswith(".md") or name == "V1md":
        t = b.decode("utf-8", "replace")
    else:
        p = _T(); p.feed(b.decode("utf-8", "replace")); t = " ".join(p.out)
        # docusaurus pages also carry the content as JSON/markdown in the bundle: search the raw too
        t = t + "\n" + html.unescape(b.decode("utf-8", "replace"))
    return b, t


def norm(s):
    s = html.unescape(s)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("—", "-").replace("–", "-").replace(" ", " ").replace("`", "")
    s = s.replace("\\n", " ").replace('\\"', '"')
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


Q = {
 "G1": ["The new RLP code also repurposed a flag that was formerly used to activate the Power Peg code.",
        "Despite the lack of use, the Power Peg functionality remained present and callable at the time of the RLP deployment.",
        "one of Knight's technicians did not copy the new code to one of the eight SMARS computer servers.",
        "Knight had no written procedures that required such a review.",
        "This action worsened the problem, causing additional incoming parent orders to activate the Power Peg code",
        "sufficient to ensure the orderly deployment of new code or to prevent the activation of code no longer intended for use"],
 "G2": ["system operators can disable the feature quickly if it performs unexpectedly",
        "permission to change values of feature toggles is granted to team members",
        "the information of who changes which toggle and when is recorded",
        "When a toggle is always on or always off, it should be removed.",
        "using feature toggles inappropriately may cause problems which can have a severe impact"],
 "G3": ["a change that implements a new feature can be released with a flag setting that configures that feature.",
        "binary releases and configuration changes are decoupled.",
        "configuration changes are a potential source of instability."],
 "G4": ["to separate feature launches from binary releases.",
        "you can selectively disable those features until the next build/release cycle can deploy a new binary."],
 "G5": ["It's most important to test the toggle configuration which you expect to become live in production",
        "It's also wise to test the fall-back configuration where those toggles you intend to release are also flipped Off.",
        "Managing toggle configuration via source control and re-deployments is preferable"],
 "G6": ["could not observe a statistically significant difference"],
 "V1": ["Trigger price for stop-loss, stop-loss-limit, take-profit, take-profit-limit",
        "Price signal used to trigger stop-loss",
        "Adds an alphanumeric client order identifier which uniquely identifies an open order for each client.",
        "If set to true the order will be validated only, it will not trade in the matching engine."],
 "V2": ["Validate inputs only; do not submit order."],
 "V3": ["Restrict results to given client order id", "Stop price (quote currency)",
        "triggered by stop price"],
 "V4": ["Updates open orders based on order list kept in the database.",
        "self.exchange.fetch_order_or_stoploss_order(",
        "the stoploss is cancelled manually on the exchange, then the bot will create a new stoploss order."],
 "V5": ["If the system is back up, OrderMassStatusRequest would be available again.",
        "The issue is obviously the gap between the system being up and running again"],
 "V6": ["in the event of a crash we will be able to recover the database using the log",
        "any changes that have not been applied to the data pages can be redone from the WAL records."],
}
FILES = {"G1": ["G1wb_34_70694.pdf", "G1wb_d613486dex101.htm"], "G2": ["G2"], "G3": ["G3"], "G4": ["G4"],
         "G5": ["G5"], "G6": ["G6"], "V1": ["V1", "V1md"], "V2": ["V2"], "V3": ["V3a", "V3b"],
         "V4": ["V4", "V4d"], "V5": ["V5"], "V6": ["V6"]}

for sid, qs in Q.items():
    texts = []
    for f in FILES[sid]:
        b, t = text(f)
        texts.append(norm(t))
        print(f"{sid} file {f} bytes {len(b)} sha256 {hashlib.sha256(b).hexdigest()[:16]}")
    for q in qs:
        nq = norm(q)
        hit = [f for f, t in zip(FILES[sid], texts) if nq in t]
        if hit:
            print(f"  VERBATIM in {hit}: {q[:90]}")
            continue
        best = ("", 0.0)
        for t in texts:
            words = nq.split()
            anchor = " ".join(words[:3])
            for m in re.finditer(re.escape(anchor), t):
                cand = t[m.start(): m.start() + len(nq) + 40]
                r = difflib.SequenceMatcher(None, nq, cand[:len(nq)]).ratio()
                if r > best[1]:
                    best = (cand[:len(nq) + 40], r)
        print(f"  NOT VERBATIM: {q[:90]}\n     nearest ({best[1]:.2f}): {best[0][:200]}")
