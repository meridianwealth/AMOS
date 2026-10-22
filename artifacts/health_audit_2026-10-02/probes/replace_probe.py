"""Does os.replace onto a file fail on this machine while another handle
has the destination open for reading? Temp dir only."""
import os
import sys
import tempfile

d = tempfile.mkdtemp(prefix="replace_probe_")
dst = os.path.join(d, "series.csv")
tmp = os.path.join(d, "series.csv.tmp")
with open(dst, "w", encoding="utf-8") as fh:
    fh.write("old\n")


def attempt(label):
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(f"new-{label}\n")
    try:
        os.replace(tmp, dst)
        return "OK"
    except OSError as exc:
        return f"{type(exc).__name__}: winerror={getattr(exc, 'winerror', None)} {exc.strerror}"


print("python", sys.version.split()[0], "platform", sys.platform)
print("1. no reader open            ->", attempt("a"))
r = open(dst, "r", encoding="utf-8")          # the way the readers open it
print("2. reader holds open() handle ->", attempt("b"))
print("   reader still sees          ->", repr(r.read()))
r.close()
print("3. after reader closes        ->", attempt("c"))
with open(dst, encoding="utf-8") as fh:
    print("   final content              ->", repr(fh.read()))
# a reader that opens, reads fully and closes (path.read_text) holds the
# handle only for the read; the window is the read duration.
