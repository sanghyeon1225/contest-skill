# 최소 OLE 복합문서 판독기: HWP 5.x 본문 텍스트 추출 (stdlib만 사용)
import struct, sys, zlib
d = open(sys.argv[1], 'rb').read()
ss = 1 << struct.unpack_from('<H', d, 30)[0]
mss = 1 << struct.unpack_from('<H', d, 32)[0]
ndifat_first, = struct.unpack_from('<I', d, 68)
dirstart, = struct.unpack_from('<I', d, 48)
minicut, = struct.unpack_from('<I', d, 56)
minifat_start, = struct.unpack_from('<I', d, 60)
difat = list(struct.unpack_from('<109I', d, 76))
nxt = ndifat_first
while nxt < 0xFFFFFFFA:
    blk = struct.unpack_from('<%dI' % (ss // 4), d, 512 + nxt * ss)
    difat += blk[:-1]; nxt = blk[-1]
fat = []
for s in difat:
    if s < 0xFFFFFFFA:
        fat += struct.unpack_from('<%dI' % (ss // 4), d, 512 + s * ss)
def chain(s, table):
    out = []
    while s < 0xFFFFFFFA:
        out.append(s); s = table[s]
    return out
def read(s):
    return b''.join(d[512 + x * ss: 512 + (x + 1) * ss] for x in chain(s, fat))
dirb = read(dirstart)
ents = []
for i in range(0, len(dirb), 128):
    e = dirb[i:i + 128]
    nl, = struct.unpack_from('<H', e, 64)
    name = e[:max(nl - 2, 0)].decode('utf-16le', 'replace')
    typ = e[66]
    left, right, child = struct.unpack_from('<III', e, 68)
    start, = struct.unpack_from('<I', e, 116)
    size, = struct.unpack_from('<Q', e, 120)
    ents.append((name, typ, left, right, child, start, size))
minifat = struct.unpack('<%dI' % (len(read(minifat_start)) // 4), read(minifat_start)) if minifat_start < 0xFFFFFFFA else ()
ministream = read(ents[0][5])
def stream(e):
    name, typ, l, r, c, start, size = e
    if size < minicut:
        return b''.join(ministream[x * mss:(x + 1) * mss] for x in chain(start, minifat))[:size]
    return read(start)[:size]
def walk(i, path, out):
    if i == 0xFFFFFFFF: return
    name, typ, l, r, c, start, size = ents[i]
    walk(l, path, out)
    out.append((path + name, ents[i]))
    if typ in (1, 5): walk(c, path + name + '/', out)
    walk(r, path, out)
allents = []
walk(ents[0][4], '', allents)
hdr = stream(dict(allents)['FileHeader'])
compressed = hdr[36] & 1
for p, e in sorted(allents):
    if p.startswith('BodyText/Section'):
        b = stream(e)
        if compressed: b = zlib.decompress(b, -15)
        pos = 0
        while pos < len(b):
            h, = struct.unpack_from('<I', b, pos); pos += 4
            tag, lvl, sz = h & 0x3FF, (h >> 10) & 0x3FF, h >> 20
            if sz == 0xFFF:
                sz, = struct.unpack_from('<I', b, pos); pos += 4
            if tag == 67:  # HWPTAG_PARA_TEXT
                rec = b[pos:pos + sz]; i = 0; s = []
                while i < len(rec):
                    c, = struct.unpack_from('<H', rec, i)
                    if c in (1, 2, 3, 11, 12, 14, 15, 16, 17, 18, 21, 22, 23, 4, 5, 6, 7, 8, 9, 19, 20):
                        i += 16
                        if c == 9: s.append('\t')
                        continue
                    if c >= 32: s.append(chr(c))
                    elif c in (10, 13): s.append('\n')
                    i += 2
                print(''.join(s))
            pos += sz
