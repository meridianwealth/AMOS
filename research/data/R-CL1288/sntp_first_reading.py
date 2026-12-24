import socket, struct, time, json
NTP_DELTA = 2208988800
def q(host, timeout=2.0):
    pkt = bytearray(48); pkt[0] = 0x23  # LI 0, VN 4, mode 3
    t0 = time.time()
    struct.pack_into("!II", pkt, 40, int(t0)+NTP_DELTA, int((t0%1)*2**32))
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    try:
        s.sendto(pkt, (host, 123)); data, _ = s.recvfrom(512); t3 = time.time()
    finally: s.close()
    def ts(off):
        sec, frac = struct.unpack_from("!II", data, off); return sec - NTP_DELTA + frac/2**32
    t1, t2 = ts(32), ts(40)
    stratum = data[1]; li = data[0] >> 6
    return {"host": host, "offset_s": round(((t1-t0)+(t2-t3))/2, 4), "delay_s": round((t3-t0)-(t2-t1), 4), "stratum": stratum, "li": li}
for h in ["time.windows.com", "time.cloudflare.com", "time.google.com", "pool.ntp.org", "time.nist.gov"]:
    try: print(json.dumps(q(h)))
    except Exception as e: print(h, "ERR", repr(e))
