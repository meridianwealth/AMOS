import sys, pypdf
for p in sys.argv[1:]:
    r = pypdf.PdfReader(p)
    t = "\n".join((pg.extract_text() or "") for pg in r.pages)
    open(p[:-4] + ".txt", "w", encoding="utf-8").write(t)
    print(p, len(r.pages), "pages", len(t), "chars")
