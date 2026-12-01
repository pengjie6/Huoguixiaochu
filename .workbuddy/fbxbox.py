import struct, sys

def parse(path):
    d = open(path,'rb').read()
    assert d[:20] == b'Kaydara FBX Binary  ', d[:20]
    ver = struct.unpack('<I', d[23:27])[0]
    wide = ver >= 7500
    off_len = 8 if wide else 4
    pos = 27
    arrays = []
    def read_node(pos):
        if wide:
            end, nprops, proplen = struct.unpack('<QQQ', d[pos:pos+24]); pos += 24
        else:
            end, nprops, proplen = struct.unpack('<III', d[pos:pos+12]); pos += 12
        nlen = d[pos]; pos += 1
        if end == 0: return None, pos - (24 if wide else 12)
        name = d[pos:pos+nlen].decode('latin-1'); pos += nlen
        for _ in range(nprops):
            t = chr(d[pos]); pos += 1
            if t == 'Y': pos += 2
            elif t in 'CB': pos += 1
            elif t == 'I': pos += 4
            elif t == 'F': pos += 4
            elif t == 'D': pos += 8
            elif t == 'L': pos += 8
            elif t in 'fdlib':
                n, enc, clen = struct.unpack('<III', d[pos:pos+12]); pos += 12
                raw = d[pos:pos+clen]; pos += clen
                if t == 'd':
                    arrays.append(('d', n, raw))
                elif t == 'f':
                    arrays.append(('f', n, raw))
        # children
        while pos < end:
            if wide:
                e2 = struct.unpack('<Q', d[pos:pos+8])[0]
            else:
                e2 = struct.unpack('<I', d[pos:pos+4])[0]
            if e2 == 0:
                pos += off_len
                break
            _, pos = read_node(pos)
        return name, end
    while pos < len(d) - 4:
        if wide:
            e = struct.unpack('<Q', d[pos:pos+8])[0]
        else:
            e = struct.unpack('<I', d[pos:pos+4])[0]
        if e == 0: break
        try:
            _, pos = read_node(pos)
        except Exception:
            break
    # 取最大的 double 数组作为顶点
    best = None
    for t, n, raw in arrays:
        if n >= 3 and n % 3 == 0 and (best is None or n > best[1]):
            best = (t, n, raw)
    if not best: return None
    t, n, raw = best
    fmt = '<%dd' % n if t == 'd' else '<%df' % n
    vals = struct.unpack(fmt, raw[:n * (8 if t=='d' else 4)])
    xs = vals[0::3]; ys = vals[1::3]; zs = vals[2::3]
    return dict(fmt=t, count=n//3,
                min=(min(xs), min(ys), min(zs)), max=(max(xs), max(ys), max(zs)),
                size=(max(xs)-min(xs), max(ys)-min(ys), max(zs)-min(zs)))

for p in sys.argv[1:]:
    try:
        r = parse(p)
        print(p.split('/')[-1], r)
    except Exception as e:
        print(p.split('/')[-1], 'ERR', type(e).__name__, e)
