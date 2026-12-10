import sys, json
exec(open(sys.argv[2], encoding="utf-8").read().split("res = {}")[0])
truth = {d["id"]: d["label"] for d in json.load(open(sys.argv[3], encoding="utf-8"))}
must = {r for r, l in truth.items() if l != "NOT"}
struct = lambda c: tagwide(c) or bool(LOCUS.search(c[2]))
wordonly = lambda c: (not struct(c)) and bool(row("O1", c))
s = {r for r in truth if struct(cells[r])}
w = {r for r in truth if wordonly(cells[r])}
print("rows struct", len(s), "of which must", len(s & must), "| word-only", len(w), "must", len(w & must), "NOT", len(w - must))
print("struct rows labelled NOT:", sorted(s - must, key=lambda x: int(x[3:])))
cmust = {k for k, v in cl.items() if k.startswith("F203-") or any(r in must for r in v["open"])}
cstruct = {k for k, v in cl.items() if k.startswith("F203-") or any(struct(cells[r]) for r in v["open"] if r in cells)}
cword = {k for k, v in cl.items() if any(wordonly(cells[r]) for r in v["open"] if r in cells)} - cstruct
print("clusters kept by structure", len(cstruct), "| kept by words only", len(cword), "of which must", len(cword & cmust))
print("must clusters resting on words only:", sorted(cword & cmust))
