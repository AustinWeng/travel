"""北海道地圖限定檢查：生成同步、共用幾何、對比、可選 baseline 保護。

python3 scripts/check_hokkaido_map.py --baseline /path/to/index.baseline.html
瀏覽器的尺寸、字型、鍵盤與視覺驗收另由 fresh context 執行。
"""

import argparse
import hashlib
import re
import subprocess
import sys
import tempfile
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    html = PAGE.read_text()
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
    assert len(frames) == len(svgs) == 8
    routes = {
        "region": {"d1", "d2", "a", "b", "d5", "fv"},
        "lake": {"normal", "snow", "sairo"},
        "resort": {"walk", "rail"},
        "pass": {"a", "b"},
        "b1": {"drive"},
        "b2": {"drive"},
        "b3": {"drive"},
        "b4": {"walk"},
    }
    assert set(frames) == routes.keys()
    for frame, svg in zip(frames, svgs):
        assert svg.attrib["viewBox"] == "0 0 460 390"
        assert svg.find("s:path[@class='gm-land']", ns).attrib["d"]
        segments = {
            p.attrib["data-line"]: p.attrib["d"]
            for p in svg.findall(".//s:path[@data-line]", ns)
        }
        assert segments.keys() == routes[frame] and all(segments.values()), frame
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
    print("PASS 手機與桌面共用八張圖、路線、點位及全島定位框")
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), "頁面 id 重複"
    for link in re.findall(r'href="#([^"]+)"', embedded):
        assert link in ids, link
    assert re.findall(r'data-pick="day" value="(\d)"', embedded) == list("012345")
    assert re.findall(r'class="gm-day-link" href="#day(\d)"', embedded) == list("12345")
    cards = re.findall(r'data-card="(\w+)"', embedded)
    assert len(cards) == len(set(cards)) == 14
    nav = re.findall(r'data-trip-link="(\w+)"', embedded)
    base = re.findall(r'class="maplink" data-route="(\w+)"', html)
    assert len(base) == 13 and set(nav) == set(base) | {"fv"}
    assert all(re.search(rf"\b{key}: dir\(", html) for key in base)
    assert embedded.count("<span>18:30</span>耀い（已付，待店家確認）") == 5
    assert "氷雪の門" not in html and "d4hyosetsu" not in html
    walk = re.search(r"d4b4walk: dir\(([^\n]+)\)", html)[1]
    assert all(term in walk for term in ("耀い", "AOAO SAPPORO", "walking"))
    assert "耀い<small>大通 BISSE 3F</small>" in embedded
    assert "單軌" in embedded and "犬橇集合區" in embedded and "泛舟集合區" in embedded
    assert not re.search(
        r"<(?:iframe|img|link)\b|<script[^>]+src=|\bfetch\(|XMLHttpRequest",
        embedded,
        re.IGNORECASE,
    )
    print("PASS 五日錨點、13 組行程、14 條導航及離線圖層")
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
    if args.baseline:
        baseline = args.baseline.read_text()
        marker = '<article class="day" id="day1">'
        old_tail = baseline[baseline.index(marker) :]
        new_tail = html[html.index(marker) :]
        assert old_tail == new_tail, "day1 之後內容有變"

        def outside_map(text):
            text = re.sub(
                r"/\* 北海道地圖專屬.*?(?=/\* ---------- day card)",
                "",
                text,
                flags=re.DOTALL,
            )
            return re.sub(
                r'<section id="geomap".*?</section>', "", text, flags=re.DOTALL
            )

        # 舊手帖漏計還車當天。基準僅容許這一行里程摘要及地圖區更新。
        prior = outside_map(baseline).replace(
            "自駕 3 天 <b>約 240 km</b>（小樽案約 275 km）",
            "自駕 4 天 <b>約 280 km</b>（小樽案約 320 km）",
        )
        assert prior == outside_map(html), "地圖與自駕摘要以外有變"
        for value in ("110 km", "36 km", "80 km", "125 km", "50 km"):
            assert value in embedded, value
        print("PASS 全部日程、訂單與原導航逐位元未變，地圖及自駕摘要以外無差異")
        print("day1-end SHA256:", hashlib.sha256(new_tail.encode()).hexdigest())


if __name__ == "__main__":
    main()
