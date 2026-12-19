"""한국도로교통공단 전국교통사고다발지역표준데이터(CSV)에서 대전 자전거 사고다발지역만 골라 data/accidents.json으로 저장한다."""
import csv, io, json, math, sys

src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
try:
    text = raw.decode('utf-8-sig')
except UnicodeDecodeError:
    text = raw.decode('cp949')
rows = [r for r in csv.DictReader(io.StringIO(text))
        if r['사고다발지역시도시군구'].startswith('대전') and r['사고유형구분'] == '자전거']

def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111000, (a[1] - b[1]) * 89500)

def short(name):
    return name.replace('대전광역시 ', '')

spots = []
for r in sorted(rows, key=lambda r: r['사고연도']):
    p = (float(r['위도']), float(r['경도']))
    s = next((s for s in spots if dist(s['at'], p) < 60 or
              (short(r['사고지역위치명']) == s['name'] and dist(s['at'], p) < 150)), None)
    if not s:
        s = {'at': p, 'name': short(r['사고지역위치명']), 'rows': []}
        spots.append(s)
    s['rows'].append(r)

data = []
for s in spots:
    rs = s['rows']; num = lambda k: sum(int(r[k] or 0) for r in rs)
    data.append({
        'name': short(rs[-1]['사고지역위치명']),
        'at': [round(sum(float(r['위도']) for r in rs) / len(rs), 6), round(sum(float(r['경도']) for r in rs) / len(rs), 6)],
        'years': sorted({int(r['사고연도']) for r in rs}),
        'acc': num('사고건수'), 'cas': num('사상자수'), 'dead': num('사망자수'), 'serious': num('중상자수'),
    })
data.sort(key=lambda d: (-max(d['years']), -d['acc']))
base = max(r['데이터기준일자'] for r in rows)
json.dump({'source': '한국도로교통공단 전국교통사고다발지역표준데이터', 'updated': base, 'spots': data},
          open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), 'rows ->', len(data), 'spots;', sum(max(d['years']) >= 2020 for d in data), 'recent')
