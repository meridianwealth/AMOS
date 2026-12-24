"""R-CL1638-1 step 2: every quote in the note's step 2 occurs in its source's full text (session A2).
    py -3.14 research/data/R-CL1638-1/quote_check.py NOTE S1.txt S2.txt S3.txt S1.pdf S2.pdf S3.html
Normalises both sides the same way: a word hyphenated across a line break joined, whitespace collapsed,
a space before a hyphen dropped, typographic quotes and dashes made plain, and the 'fi' ligature pypdf
loses ('identifers') matched by mapping 'fi' -> 'f' on both sides."""
import hashlib, re, sys
sys.stdout.reconfigure(encoding="utf-8")
note, *paths = sys.argv[1:]
txts, raws = paths[:3], paths[3:]


def norm(s):
    s = s.replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-")
    s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)  # a word hyphenated across a PDF line break
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r" -", "-", s).replace("fi", "f")
    return s.lower()


src = {k: norm(open(p, encoding="utf-8").read()) for k, p in zip(("S1", "S2", "S3"), txts)}
body = open(note, encoding="utf-8").read()
sec = body.split("## 2. Step 2", 1)[1].split("\n## ", 1)[0]
ok = bad = 0
for para in sec.split("\n\n"):
    m = re.match(r"\*\*(S\d)", para.strip())
    if not m or m.group(1) not in src:
        continue
    for q in re.findall(r"\*\"(.+?)\"\*", para, flags=re.S):
        hit = norm(q) in src[m.group(1)]
        ok += hit
        bad += (not hit)
        print("OK  " if hit else "MISS", m.group(1), q[:90].replace("\n", " "))
for p in raws:
    print("sha256", hashlib.sha256(open(p, "rb").read()).hexdigest(), p.replace("\\", "/").split("/")[-1])
print(f"{ok} quotes found, {bad} missing")
sys.exit(1 if bad else 0)
