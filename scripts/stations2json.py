"""전국자전거대여소표준데이터(CSV)에서 대전 타슈 대여소만 골라 data/stations.json으로 저장한다."""
import csv, io, json, sys

src, out = sys.argv[1], sys.argv[2]
raw = open(src, 'rb').read()
try:
    text = raw.decode('utf-8-sig')
except UnicodeDecodeError:
    text = raw.decode('cp949')
rows = [r for r in csv.DictReader(io.StringIO(text))
        if '대전' in (r['소재지도로명주소'] + r['소재지지번주소'] + r['제공기관명'])]
spots = []
for r in rows:
    try:
        lat, lng = float(r['위도']), float(r['경도'])
    except ValueError:
        continue
    if not (36.1 < lat < 36.6 and 127.2 < lng < 127.6):
        continue
    spots.append({'name': r['자전거대여소명'].strip(), 'at': [round(lat, 6), round(lng, 6)],
                  'racks': int(r['거치대수'] or 0),
                  'addr': (r['소재지도로명주소'] or r['소재지지번주소']).replace('대전광역시 ', '').strip()})
base = max(r['데이터기준일자'] for r in rows)
json.dump({'source': '전국자전거대여소표준데이터(대전광역시 시설관리공단)', 'updated': base, 'stations': spots},
          open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(len(rows), 'rows ->', len(spots), 'stations, 기준일', base)
