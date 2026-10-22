import sys
def lines(p):
    return [l.rstrip(b"\r\n") for l in open(p,"rb").read().splitlines() if l.strip()]
cur = lines(sys.argv[1])
for p in sys.argv[2:]:
    old = lines(p)
    print(p.split("/")[-1], len(old), "rows; prefix of current:", cur[:len(old)] == old)
