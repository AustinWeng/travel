"""北海道地圖限定檢查：生成同步、共用幾何、對比、可選 baseline 保護。

--baseline 指定執行 gen_hokkaido_map.py --update 前的手帖副本。
瀏覽器的尺寸、字型、鍵盤與視覺驗收另由 fresh context 執行。
"""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "2027-hokkaido/index.html"
GEN = ROOT / "scripts/gen_hokkaido_map.py"
START = "  <!-- hokkaido-map:generated:start -->"
END = "  <!-- hokkaido-map:generated:end -->"


def luminance(color):
    rgb = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
    return sum(v * w for v, w in zip(rgb, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    aa, bb = sorted((luminance(a), luminance(b)))
    return (bb + 0.05) / (aa + 0.05)


def check_makkari(frame, segments):
    data = json.loads((GEN.parent / "hokkaido" / f"{frame}.json").read_text())
    points = data["points"]
    paths = {
        key: [tuple(map(float, xy.split(","))) for xy in path.removeprefix("M").split("L")]
        for key, path in segments.items()
    }
    back = paths["makkariReturn"]
    assert math.dist(back[0], points["makkari"]) < 4
    if frame == "makkari":
        d2, d3 = paths["makkari"], paths["d3makkari"]
        # 去程只共用道道 66 號到道之驛，D3 不繞到水之驛。
        assert math.dist(d2[0], points["lunch"]) < 1
        assert math.dist(d3[0], points["hotel"]) < 1
        assert min(math.dist(p, points["lunch"]) for p in d3) > 100
        junction = (277, 188.1)
        assert d2[d2.index(junction):] == d3[d3.index(junction):]
        assert d3[-1] == back[0] and math.dist(d3[-1], points["makkari"]) < 1
        assert math.dist(back[-1], points["hotel"]) < 1
        assert data["_route_lonlat"]["returnVia"] == [
            [140.802221, 42.766733], [140.796088, 42.774907], [140.78891, 42.771996]
        ]
        bridge = (186.3, 141.8)
    else:
        assert data["_lonlat"]["bridge"] == [140.80235, 42.76865]
        assert data["_lonlat"]["record"] == [140.80225, 42.76778]
        assert points["turn"][1] < points["bridge"][1] < points["record"][1] < points["makkari"][1]
        assert math.dist(points["makkari"], points["bridge"]) > 100
        assert any(0 <= bearing <= 5 and y < points["bridge"][1] for x, y, bearing in data["arrows"])
        bridge = points["bridge"]
    # 主圖和村內放大圖都必須從南往北穿越橋心，再向西繞回；北向上時 y 遞減。
    bx, by = bridge
    crossings = [
        i for i, ((x, y), (xx, yy)) in enumerate(zip(back, back[1:]))
        if y >= by > yy and abs(x + (xx - x) * (by - y) / (yy - y) - bx) < 1
    ]
    assert len(crossings) == 1
    assert any(x < bx - 10 and y < by for x, y in back[crossings[0] + 1:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    html = PAGE.read_text()
    assert html.count(START) == html.count(END) == 1
    with tempfile.TemporaryDirectory(prefix="hokkaido-map-check-") as tmp:
        output = Path(tmp) / "map.html"
        subprocess.run([sys.executable, str(GEN), "--output", str(output)], check=True)
        embedded = html[html.index(START) : html.index(END) + len(END)] + "\n"
        assert embedded == output.read_text(), "generator 與嵌入產物不同步"
        # 再次生成必須拒絕覆蓋，且既有檔內容不變。
        original = output.read_bytes()
        retry = subprocess.run(
            [sys.executable, str(GEN), "--output", str(output)],
            capture_output=True,
            check=False,
        )
        assert retry.returncode and b"FileExistsError" in retry.stderr
        assert output.read_bytes() == original
    print("PASS 產物逐位元同步；--output 拒絕覆蓋")
    # 每個區域只嵌入一份幾何，桌機與手機共用同一份 SVG。
    svgs = [
        ET.fromstring(tag)
        for tag in re.findall(r'<svg class="gm-map".*?</svg>', embedded, re.DOTALL)
    ]
    ns = {"s": "http://www.w3.org/2000/svg"}
    frames = re.findall(r'class="gm-frame gm-map-([a-z0-9]+)"', embedded)
    assert len(frames) == len(svgs) == 10
    routes = {
        "region": {"d1", "d2", "b", "d5", "fv"},
        "lake": {"normal", "snow", "sairo"},
        "makkari": {"makkari", "d3makkari", "makkariReturn"},
        "village": {"makkariReturn"},
        "resort": {"walk", "rail"},
        "pass": {"b"},
        "b1": {"drive"},
        "b2": {"drive"},
        "b3": {"drive"},
        "b4": {"walk"},
    }
    assert set(frames) == routes.keys()
    for frame, svg in zip(frames, svgs):
        height = 310 if frame == "village" else 390
        assert svg.attrib["viewBox"] == f"0 0 460 {height}"
        assert svg.find("s:path[@class='gm-land']", ns).attrib["d"]
        segments = {
            p.attrib["data-line"]: p.attrib["d"]
            for p in svg.findall(".//s:path[@data-line]", ns)
        }
        assert segments.keys() == routes[frame] and all(segments.values()), frame
        if frame in ("makkari", "village"):
            check_makkari(frame, segments)
    for x, y in re.findall(r'data-xy="([\d.]+),([\d.]+)"', embedded):
        assert 0 <= float(x) <= 460 and 0 <= float(y) <= 390
    locators = re.findall(r'<svg class="gm-island".*?</svg>', embedded, re.DOTALL)
    assert len(locators) == 2
    for locator in locators:
        svg = ET.fromstring(locator)
        outline = svg.find("s:path", ns).attrib["d"]
        coords = [
            tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+),(-?[\d.]+)", outline)
        ]
        assert len(coords) > 90
        assert all(0 <= x <= 98 and 0 <= y <= 87 for x, y in coords)
        assert max(x for x, y in coords) - min(x for x, y in coords) >= 85
        box = svg.find("s:rect", ns)
        x, y, w, h = (float(box.attrib[k]) for k in ("x", "y", "width", "height"))
        assert 0 < x < x + w < 98 and 0 < y < y + h < 87
    print("PASS 手機與桌面共用十張圖、真狩別橋北向路線、點位及全島定位框")
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), "頁面 id 重複"
    for link in re.findall(r'href="#([^"]+)"', embedded):
        assert link in ids, link
    assert re.findall(r'data-pick="day" value="(\d)"', embedded) == list("012345")
    assert re.findall(r'class="gm-day-link" href="#day(\d)"', embedded) == list("12345")
    city = ["b1", "b2", "b3", "b4"]
    cards = re.findall(r'data-card="(\w+)"', embedded)
    prior_days = ["all", "d1", "normal", "makkari", "water", "sairo"]
    assert cards == [*prior_days, "ski", "d3makkari", "indoor", *city, "d5", "fv"]
    assert re.findall(r'data-pick="lake" value="(\w+)"', embedded) == ["a", "b"]
    assert 'data-pick="lake" value="a" aria-pressed="true"' in embedded
    assert re.findall(r'data-pick="afternoon" value="(\w+)"', embedded) == [
        "normal", "makkari"
    ]
    assert 'data-pick="afternoon" value="normal" aria-pressed="true"' in embedded
    assert re.findall(r'data-pick="lunch" value="(\w+)"', embedded) == ["water", "sairo"]
    for group, second in [("resort", "indoor"), ("morning", "d3makkari")]:
        assert re.findall(rf'data-pick="{group}" value="(\w+)"', embedded) == ["ski", second]
        assert f'data-pick="{group}" value="ski" aria-pressed="true"' in embedded
    assert re.findall(r'data-pick="city" value="(\w+)"', embedded) == city
    assert 'data-pick="city" value="b4" aria-pressed="true"' in embedded
    assert re.findall(r'data-pick="view" value="(\w+)"', embedded) == ["road", "city"]
    assert 'data-pick="pass"' not in embedded and "gm-alt" not in embedded
    assert not re.search(
        r"小樽|おたる水族館|毛無峠|札樽道|d4as?\b|d4-plan-a|兩座山口", html
    )
    nav = re.findall(r'data-trip-link="(\w+)"', embedded)
    base = re.findall(r'class="maplink" data-route="(\w+)"', html)
    assert len(base) == 15 and len(set(base)) == 14 and base.count("makkariReturn") == 2
    # A 案的兩張卡共用前段 d2，正文仍僅一條 d2 導航。
    assert Counter(nav) == Counter([*base, "d2", "fv"])
    assert all(re.search(rf"\b{key}: dir\(", html) for key in base)
    lake_stops = {}
    for key, links in {
        "normal": ["d2", "d2end"],
        "makkari": ["d2", "d2makkari", "makkariReturn"],
        "water": ["d2b"],
        "sairo": ["d2snow"],
    }.items():
        card = embedded.split(f'data-card="{key}"', 1)[1].split('class="gm-more"', 1)[0]
        assert re.findall(r'data-trip-link="(\w+)"', card) == links, key
        lake_stops[key] = re.findall(r"<li><span>([^<]+)</span>([^<]+)</li>", card)
        if key == "makkari":
            assert "水之驛起約 38 km・冬季車程估 85 分鐘" in card and "17:00 前預約付款" in card
        else:
            assert "真狩" not in card
    assert lake_stops["normal"][-1] == ("15:00", "留壽都本館入住")
    assert lake_stops["makkari"] == lake_stops["normal"][:-1] + [
        ("14:20", "水之驛出發"),
        ("15:00", "真狩道之驛停車拍照"),
        ("15:15", "最晚離開道之驛"),
        ("15:20", "預計北行過真狩別橋，副駕錄影，不停車"),
        ("16:00", "預計抵達留壽都本館"),
    ]
    assert 'class="gm-more" href="#d2-makkari">看即時影像與詳細行程' in embedded
    detour = embedded.split('class="gm-frame gm-map-makkari"', 1)[1].split("</div>", 1)[0]
    assert all(term in detour for term in ("水之驛", "真狩", "留壽都", "羊蹄山", "gm-peak"))
    direct = re.search(r"\bd2end: dir\(([^\n]+)\)", html)[1]
    assert direct == "'とうや水の駅食堂TSUDOU', 'ルスツリゾートホテル＆コンベンション'"
    village = embedded.split('class="gm-frame gm-map-village"', 1)[1].split("</div>", 1)[0]
    assert 'data-when="map-makkari"' in village and 'class="gm-arrow"' in village
    for term in ("真狩道之驛", "停車拍照", "真狩別橋", "北行不停車", "副駕開錄", "左轉往二世谷"):
        assert term in village
    station = "'道の駅 真狩フラワーセンター'"
    resort = "'ルスツリゾートホテル＆コンベンション'"
    assert f"d2makkari: dir('とうや水の駅食堂TSUDOU', {station}, ['42.739339,140.880522'])" in html
    assert f"d3makkari: dir({resort}, {station})" in html
    via = "['42.766733,140.802221', '42.774907,140.796088', '42.771996,140.788910']"
    assert f"makkariReturn: dir({station}, {resort}, {via})" in html
    assert f"makkariDirect: dir({station}, {resort})" in html
    view = "https://www.google.com/maps/@?api=1&amp;map_action=pano&amp;viewpoint=42.76865,140.80235&amp;heading=3&amp;pitch=0&amp;fov=20"
    for day, key in [("d2", "makkari"), ("d3", "d3makkari")]:
        detail = html.split(f'id="{day}-makkari"', 1)[1].split("</article>", 1)[0]
        assert detail.index(f'data-route="{day}makkari"') < detail.index('data-route="makkariReturn"')
        card = embedded.split(f'data-card="{key}"', 1)[1].split('class="gm-more"', 1)[0]
        assert f'data-trip-link="makkariReturn" href="#{day}-makkari"' in card
        assert view in detail and view in card
    assert 'class="gm-more" href="#d3-makkari">看即時影像與詳細行程' in embedded
    assert 'data-trip-link="d3makkari" href="#d3-makkari"' in embedded
    for label in ("留壽都本館", "真狩道之驛", "本館往返"):
        assert re.search(rf'data-when="d3makkari"[^>]*>(?:<b[^>]*>)?{label}', detour)
    assert '08:10–08:20' in detour and '07:40 去・09:05 回' in detour
    assert '15:00–15:15' in detour and '約 16:00' in detour
    ski = embedded.split('data-card="ski"', 1)[1].split('class="gm-more"', 1)[0]
    photo = embedded.split('data-card="d3makkari"', 1)[1].split('class="gm-more"', 1)[0]
    assert "真狩" not in ski and "data-trip-link" not in ski
    assert re.findall(r'data-trip-link="(\w+)"', photo) == ["d3makkari", "makkariReturn"]
    assert "往返約 25 km・冬季車程估 75 分鐘" in photo
    stop = r"<li><span>([^<]+)</span>([^<]+)</li>"
    normal = re.findall(stop, ski)
    assert normal[0] == ("09:00", "西山全家自由滑雪") and normal[1][0] == "11:30"
    assert re.findall(stop, photo) == [
        ("07:00", "早餐時看真狩即時影像、查路況"),
        ("07:40", "從留壽都本館出發"),
        ("08:10", "真狩道之驛停車拍照"),
        ("08:20", "最晚離開道之驛"),
        ("08:25", "預計北行過真狩別橋，副駕錄影，不停車"),
        ("09:05", "抵達本館"),
        ("09:15", "領雪具與纜車票"),
        ("10:00", "西山自由滑雪，11:15 收板"),
        *normal[1:],
    ]
    for card in (ski, photo):
        assert "犬橇集合圖" in card and "泛舟集合圖" in card
    dinner = [
        ("19:15", "建議抵達大通 BISSE 3F"),
        ("19:30", "耀い（已確認，已付款）"),
        ("21:10", "用餐結束（100 分鐘）"),
    ]
    assert embedded.count("<span>19:30</span>耀い") == 4
    for key, route in zip(city, ["d4b", "d4b2", "d4b3", "d4b4"]):
        card = embedded.split(f'data-card="{key}"', 1)[1].split('class="gm-more"', 1)[0]
        assert f'data-trip-link="{route}" href="#d4-{key}"' in card
        drive = re.search(rf"\b{route}: dir\(([^\n]+)\)", html)[1]
        assert "道の駅 望羊中山" in drive and "クロスホテル札幌" in drive
        assert "<span>10:45</span>望羊中山休息，晴天拍羊蹄山" in card
        evening = [("19:00", "從飯店步行到大通 BISSE")]
        if key == "b1":
            evening = [
                ("16:20", "離園回飯店"),
                ("17:00", "預計入住"),
                ("17:30", "逛大丸、ステラプレイス"),
                ("18:40", "回飯店放東西"),
                *evening,
            ]
        if key == "b4":
            evening = [
                ("15:30", "AOAO SAPPORO 入館"),
                ("17:45", "狸小路二丁目"),
                ("19:00", "從狸小路往北回大通 BISSE"),
            ]
        stops = re.findall(r"<li><span>([^<]+)</span>([^<]+)</li>", card)
        expected = evening + dinner
        assert stops[-len(expected):] == expected, key
        assert not re.search(r"18:00|18:30|待店家確認", card), key
        assert "07:30" in card and "中山峠" in card
    assert 'data-trip-link="d4b4walk" href="#d4-b4"' in embedded
    assert "氷雪の門" not in html and "d4hyosetsu" not in html
    walk = re.search(r"d4b4walk: dir\(([^\n]+)\)", html)[1]
    via = "['AOAO SAPPORO', '43.057566,141.355130']"
    assert all(term in walk for term in ("クロスホテル札幌", "耀い", via, "walking"))
    assert "狸小路二丁目" in embedded
    assert "耀い<small>大通 BISSE 3F</small>" in embedded
    assert "單軌" in embedded and "犬橇集合區" in embedded and "泛舟集合區" in embedded
    assert not re.search(
        r"<(?:iframe|img|link)\b|<script[^>]+src=|\bfetch\(|XMLHttpRequest",
        embedded,
        re.IGNORECASE,
    )
    print("PASS 五日錨點、14 組行程、15 條地圖導航、真狩分段導航與離線圖層")
    # 直接取頁面 token，不複製配色到測試中。
    palettes = re.findall(r"(?<!\w)#geomap\s*\{([^}]*--gm-ocean[^}]*)\}", html)
    assert len(palettes) == 3, "需含 light、system dark、explicit dark"
    ratios = []
    for palette in palettes:
        colors = dict(re.findall(r"--gm-([\w-]+):\s*(#[0-9A-Fa-f]{6})", palette))
        for fg, bg in [
            ("ink", "paper"),
            ("muted", "paper"),
            ("ink", "ocean"),
            ("muted", "ocean"),
            ("ink", "land"),
            ("muted", "land"),
            ("badge-ink", "badge"),
            ("drive", "paper"),
        ]:
            value = contrast(colors[fg], colors[bg])
            assert value >= 4.5, f"{fg}/{bg} 對比不足 {value:.2f}"
            ratios.append(value)
        for fg in ("drive", "rail"):
            for bg in ("land", "ocean"):
                assert contrast(colors[fg], colors[bg]) >= 3, f"{fg}/{bg} 路線對比不足"
    print(f"PASS 必要文字/徽章最低對比 {min(ratios):.2f}:1；路線對比 ≥3:1")
    assert (
        "prefers-reduced-motion:reduce" in html
        and "html:has(#geomap){scroll-behavior:auto}" in html
    )
    for value in ("110 km", "36 km", "80 km", "50 km", "280 km"):
        assert value in embedded, value
    if args.baseline:
        baseline = args.baseline.read_bytes()
        current = PAGE.read_bytes()
        start, end = START.encode(), END.encode()
        assert baseline.count(start) == baseline.count(end) == 1
        assert baseline.split(start)[0] == current.split(start)[0], "地圖前的內容有變"
        new_tail = current.split(end)[1]
        assert baseline.split(end)[1] == new_tail, "地圖後的內容有變"
        print("PASS 除自動生成的地圖區塊外，全部日程、訂單與導航逐位元未變")
        print("map-end 至頁尾 SHA256:", hashlib.sha256(new_tail).hexdigest())


if __name__ == "__main__":
    main()
