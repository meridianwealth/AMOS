"""CL-702 step 3 measurement, READ-ONLY, WRITES NOTHING: each file of the live
artifacts/paper_test/ compressed with a STANDARD streaming format (zstd, the
stdlib `compression.zstd` of Python 3.14, level 19) into memory, then
decompressed by streaming and its sha256 compared with the source's. The
report goes to stdout.

    py -3.14 research/measure_cl702_zstd_roundtrip.py <live root>
"""
import hashlib, io, json, os, sys, time
from compression import zstd

CHUNK = 1 << 20


def roundtrip(src, level=19):
    h_src = hashlib.sha256()
    t0 = time.perf_counter()
    c = zstd.ZstdCompressor(level=level)
    parts = []
    with open(src, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h_src.update(b)
            parts.append(c.compress(b))
    parts.append(c.flush())
    frame = b"".join(parts)
    t1 = time.perf_counter()
    h_back = hashlib.sha256()
    n = 0
    with zstd.ZstdFile(io.BytesIO(frame), "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            n += len(b)
            h_back.update(b)
    t2 = time.perf_counter()
    return {"src_bytes": os.path.getsize(src), "zstd_bytes": len(frame), "back_bytes": n,
            "sha256_src": h_src.hexdigest(), "sha256_back": h_back.hexdigest(),
            "sha256_zstd": hashlib.sha256(frame).hexdigest(),
            "identical": h_src.hexdigest() == h_back.hexdigest(),
            "compress_s": round(t1 - t0, 1), "decompress_s": round(t2 - t1, 1), "level": level}


if __name__ == "__main__":
    d = os.path.join(sys.argv[1], "artifacts", "paper_test")
    rep = {n: roundtrip(os.path.join(d, n)) for n in sorted(os.listdir(d))}
    json.dump({"root": sys.argv[1], "files": rep}, sys.stdout, indent=1)
