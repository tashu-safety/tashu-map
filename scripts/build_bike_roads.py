"""오픈스트리트맵(Overpass API)에서 대전광역시 자전거도로를 받아 data/bike-roads.json으로 저장한다."""
import datetime
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
QUERY = """[out:json][timeout:90];
area["name"="대전광역시"]["admin_level"="4"]->.a;
(
  way["highway"="cycleway"](area.a);
  way["highway"~"^(footway|path|pedestrian)$"]["bicycle"="designated"](area.a);
  way["cycleway"~"^(lane|track|shared_lane|opposite_lane)$"](area.a);
  way["cycleway:both"~"^(lane|track|shared_lane)$"](area.a);
  way["cycleway:left"~"^(lane|track|shared_lane)$"](area.a);
  way["cycleway:right"~"^(lane|track|shared_lane)$"](area.a);
);
out tags geom;"""


def classify(tags):
    highway = tags.get("highway", "")
    if highway == "cycleway":
        shared = tags.get("foot") in ("designated", "yes") or "segregated" in tags
        return "shared" if shared else "excl"
    if highway in ("footway", "path", "pedestrian"):
        return "shared"
    return "lane"


def convert(raw):
    roads = []
    for e in raw.get("elements", []):
        geom = e.get("geometry") or []
        if e.get("type") != "way" or len(geom) < 2:
            continue
        tags = e.get("tags", {})
        roads.append({
            "t": classify(tags),
            "n": tags.get("name", ""),
            "c": [[round(g["lat"], 5), round(g["lon"], 5)] for g in geom],
        })
    return {
        "updated": datetime.date.today().isoformat(),
        "source": "OpenStreetMap",
        "roads": roads,
    }


def fetch():
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    headers = {"User-Agent": "tashu-map/1.0 (github.com/tashu-safety/tashu-map)"}
    for attempt in range(3):
        for url in ENDPOINTS:
            try:
                req = urllib.request.Request(url, data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=180) as r:
                    raw = json.load(r)
                if raw.get("elements"):
                    return raw
                print(f"{url}: 결과 없음", file=sys.stderr)
            except Exception as exc:  # 다음 서버로 넘어간다
                print(f"{url} 실패: {exc}", file=sys.stderr)
        time.sleep(30 * (attempt + 1))
    sys.exit("모든 Overpass 서버에서 데이터를 받지 못했습니다.")


if __name__ == "__main__":
    data = convert(fetch())
    if not data["roads"]:
        sys.exit("자전거도로가 0건이라 저장하지 않습니다.")
    out = pathlib.Path("data/bike-roads.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"자전거도로 {len(data['roads'])}개 구간 저장")
