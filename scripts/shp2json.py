"""국가기본도 자전거도로중심선 SHP(EPSG:5179) -> 앱용 JSON(위경도)."""
import json, math, struct, sys
from collections import Counter

# EPSG:5179 (GRS80, TM, 중앙경선 127.5, 원점위도 38, k0 0.9996, FE 1,000,000, FN 2,000,000)
a = 6378137.0; f = 1 / 298.257222101
k0, lon0, lat0, FE, FN = 0.9996, math.radians(127.5), math.radians(38.0), 1000000.0, 2000000.0
e2 = f * (2 - f); ep2 = e2 / (1 - e2)

def M(phi):
    return a * ((1 - e2/4 - 3*e2**2/64 - 5*e2**3/256) * phi
                - (3*e2/8 + 3*e2**2/32 + 45*e2**3/1024) * math.sin(2*phi)
                + (15*e2**2/256 + 45*e2**3/1024) * math.sin(4*phi)
                - (35*e2**3/3072) * math.sin(6*phi))

M0 = M(lat0)

def inv(x, y):
    m = M0 + (y - FN) / k0
    mu = m / (a * (1 - e2/4 - 3*e2**2/64 - 5*e2**3/256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3*e1/2 - 27*e1**3/32) * math.sin(2*mu) + (21*e1**2/16 - 55*e1**4/32) * math.sin(4*mu)
          + (151*e1**3/96) * math.sin(6*mu) + (1097*e1**4/512) * math.sin(8*mu))
    C1 = ep2 * math.cos(p1)**2; T1 = math.tan(p1)**2
    N1 = a / math.sqrt(1 - e2 * math.sin(p1)**2); R1 = a * (1 - e2) / (1 - e2 * math.sin(p1)**2)**1.5
    D = (x - FE) / (N1 * k0)
    lat = p1 - (N1 * math.tan(p1) / R1) * (D**2/2 - (5 + 3*T1 + 10*C1 - 4*C1**2 - 9*ep2) * D**4/24
                                          + (61 + 90*T1 + 298*C1 + 45*T1**2 - 252*ep2 - 3*C1**2) * D**6/720)
    lon = lon0 + (D - (1 + 2*T1 + C1) * D**3/6 + (5 - 2*C1 + 28*T1 - 3*C1**2 + 8*ep2 + 24*T1**2) * D**5/120) / math.cos(p1)
    return math.degrees(lat), math.degrees(lon)

def read_dbf(path, enc):
    f = open(path, 'rb').read()
    n = struct.unpack('<I', f[4:8])[0]; hl, rl = struct.unpack('<HH', f[8:12])
    fields = []; off = 32
    while f[off] != 0x0D:
        fields.append((f[off:off+11].split(b'\0')[0].decode(), f[off+16])); off += 32
    rows = []
    for i in range(n):
        r = f[hl + i*rl + 1: hl + (i+1)*rl]; p = 0; row = {}
        for nm, ln in fields:
            row[nm] = r[p:p+ln].decode(enc, 'replace').strip(); p += ln
        rows.append(row)
    return rows

def read_shp(path):
    f = open(path, 'rb').read(); off = 100; out = []
    while off < len(f):
        clen = struct.unpack('>i', f[off+4:off+8])[0] * 2; rec = f[off+8: off+8+clen]; off += 8 + clen
        st = struct.unpack('<i', rec[:4])[0]
        if st == 0: out.append([]); continue
        npart, npt = struct.unpack('<ii', rec[36:44])
        parts = list(struct.unpack(f'<{npart}i', rec[44:44+4*npart])) + [npt]
        pts = struct.unpack(f'<{2*npt}d', rec[44+4*npart: 44+4*npart+16*npt])
        xy = [(pts[2*i], pts[2*i+1]) for i in range(npt)]
        out.append([xy[parts[j]:parts[j+1]] for j in range(npart)])
    return out

def hav(p, q):
    R = 6371.0; la1, lo1, la2, lo2 = map(math.radians, (p[0], p[1], q[0], q[1]))
    h = math.sin((la2-la1)/2)**2 + math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2
    return 2 * R * math.asin(math.sqrt(h))

if __name__ == '__main__':
    base, out, updated = sys.argv[1], sys.argv[2], sys.argv[3]
    enc = open(base + '.cst').read().strip().lower().replace('euc-kr', 'cp949') if True else 'cp949'
    rows = read_dbf(base + '.dbf', enc); geoms = read_shp(base + '.shp')
    assert len(rows) == len(geoms)
    TYPE = {'BIW001': 'excl', 'BIW002': 'shared', 'BIW003': 'lane', 'BIW004': 'prio'}
    roads = []; km = Counter(); codes = Counter()
    for row, parts in zip(rows, geoms):
        code = row.get('bcyknd_se', ''); codes[code] += 1
        for part in parts:
            if len(part) < 2: continue
            c = [[round(v, 6) for v in inv(x, y)] for x, y in part]
            t = TYPE.get(code, 'shared')
            km[code] += sum(hav(c[i-1], c[i]) for i in range(1, len(c)))
            roads.append({'t': t, 'n': '', 'c': c})
    json.dump({'updated': updated, 'source': '국토지리정보원 국가기본도 자전거도로중심선', 'roads': roads},
              open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(len(roads), 'lines', {k: round(v, 1) for k, v in km.items()}, dict(codes))
