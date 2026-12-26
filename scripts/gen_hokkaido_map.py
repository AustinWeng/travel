"""組合北海道互動地圖。地理圖層與行程全部內嵌，可在本機檔案離線使用。
預設只自檢，--output 寫入新檔；--update 只替換 index.html 標記內的內容。
"""

import argparse
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "hokkaido"
PAGE = ROOT.parent / "2027-hokkaido/index.html"
START = "  <!-- hokkaido-map:generated:start -->"
END = "  <!-- hokkaido-map:generated:end -->"
DAYS = [
    ("新千歲到洞爺湖", "道央道・住乃の風 1 晚"),
    ("洞爺湖西岸到留壽都", "沿湖停靠・住度假村 2 晚"),
    ("留壽都度假村", "全家滑雪・晴天可去真狩補拍"),
    ("留壽都到札幌", "經中山峠・札幌 1 晚"),
    ("札幌到新千歲", "還車後搭接駁車到航廈"),
]

# 與各天的 maplink[data-route] 配對。fv 沿用 d5 的起訖點，加上北廣島。
DOG = "https://rusutsu.com/wp-content/uploads/dog-sledding_map.jpg"
RAFT = "https://rusutsu.com/wp-content/uploads/2020/03/snow-activityland_map.jpg"
TO_BISSE = ("19:00", "從飯店步行到大通 BISSE")
DINNER = [
    ("19:15", "建議抵達大通 BISSE 3F"),
    ("19:30", "耀い（已確認，已付款）"),
    ("21:10", "用餐結束（100 分鐘）"),
]
PASS = [("10:00", "留壽都退房出發"), ("10:45", "望羊中山休息，晴天拍羊蹄山")]
LAKE = [
    ("10:30", "乃の風退房"),
    ("11:00", "Lake Hill Farm 冰淇淋"),
    ("11:30", "SAIRO 展望台"),
    ("12:30", "浮見堂公園"),
    ("13:15", "水之驛 TSUDOU 午餐"),
]
TO_LUNCH = ("d2", "沿湖到水之驛")
BRIDGE_RETURN = ("makkariReturn", "② 北向過真狩別橋回本館")
BRIDGE_VIEW = (
    "https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=42.76865,140.80235&heading=3&pitch=0&fov=20",
    "真狩別橋北向街景",
)
BRIDGE_PASS = "預計北行過真狩別橋，副駕錄影，不停車"
SNOW = [
    ("10:30", "乃の風退房"),
    ("10:45", "火山科學館"),
    ("11:50", "Lake Hill Farm 冰淇淋"),
]
RESORT_AFTERNOON = [
    ("11:30", "南翼午餐"),
    ("12:20", "搭單軌到 Westin 側"),
    ("13:00", "犬橇・兩個孩子"),
    ("14:30", "雪上泛舟・全家"),
    ("15:15", "回本館還雪具"),
]
MEETING_MAPS = [(DOG, "犬橇集合圖"), (RAFT, "泛舟集合圖")]
D4_NOTE = "07:30 查國道 230 中山峠路況。若有通行管制或暴風雪，先留在度假村等候。"
# 名稱、車程、依序停靠、導航入口、提醒、詳細行程錨點
CARDS = {
    "d1": (
        "新千歲到洞爺湖",
        "道央道約 110 km・冬季預留 2 小時",
        [
            ("13:20", "新千歲降落"),
            ("14:30", "Toyota 預約取車"),
            ("15:15", "預計開車出發"),
            ("17:00", "預計抵達乃の風"),
            ("18:00", "飯店自助晚餐"),
        ],
        [("d1", "機場到乃の風")],
        "先搭接駁車到 Toyota ポプラ店取車。班機延誤時，先聯絡租車公司。",
        "day1",
    ),
    "normal": (
        "沿洞爺湖西岸北上",
        "午餐後直達・約 36 km・車程共約 85 分",
        LAKE + [("15:00", "留壽都本館入住")],
        [TO_LUNCH, ("d2end", "水之驛到留壽都")],
        "14:20 從水之驛出發，往留壽都還有約 19 km，預留 40 分鐘。",
        "d2-plan-a",
    ),
    "makkari": (
        "晴天去真狩拍羊蹄山",
        "水之驛起約 38 km・冬季車程估 85 分鐘",
        LAKE
        + [
            ("14:20", "水之驛出發"),
            ("15:00", "真狩道之驛停車拍照"),
            ("15:15", "最晚離開道之驛"),
            ("15:20", BRIDGE_PASS),
            ("16:00", "預計抵達留壽都本館"),
        ],
        [TO_LUNCH, ("d2makkari", "① 水之驛到真狩道之驛"), BRIDGE_RETURN, BRIDGE_VIEW],
        "若山頂不清楚、行程延誤或路況轉差，略過真狩，安全時直達飯店。隔天的犬橇和雪上泛舟須在 17:00 前預約付款。",
        "d2-makkari",
    ),
    "water": (
        "雪天・水之驛午餐",
        "火山科學館・北岸路況良好時",
        SNOW
        + [
            ("12:35", "水之驛 TSUDOU 午餐"),
            ("13:40", "出發往留壽都"),
            ("15:00", "本館入住"),
        ],
        [("d2b", "經水之驛到留壽都")],
        "略過浮見堂公園。從水之驛到留壽都約 19 km，冬季抓 40 分鐘。",
        "d2-plan-b",
    ),
    "sairo": (
        "雪天・展望台午餐",
        "沿國道 230・略過北岸湖邊",
        SNOW
        + [
            ("12:15", "SAIRO 展望台午餐"),
            ("午後", "沿國道往留壽都"),
            ("15:00", "本館入住"),
        ],
        [("d2snow", "經展望台到留壽都")],
        "若不下湖邊，直接在展望台用餐，提早到飯店可先寄行李。",
        "d2-plan-b",
    ),
    "ski": (
        "留壽都連住第 2 晚",
        "園區內移動・單軌約 5 分鐘",
        [("09:00", "西山全家自由滑雪"), *RESORT_AFTERNOON],
        MEETING_MAPS,
        "兩項體驗都要預約，圖上為建議時段。兩處集合點不同，依預約通知提早到場。",
        "day3",
    ),
    "d3makkari": (
        "早餐後去真狩補拍羊蹄山",
        "往返約 25 km・冬季車程估 75 分鐘",
        [
            ("07:00", "早餐時看真狩即時影像、查路況"),
            ("07:40", "從留壽都本館出發"),
            ("08:10", "真狩道之驛停車拍照"),
            ("08:20", "最晚離開道之驛"),
            ("08:25", BRIDGE_PASS),
            ("09:05", "抵達本館"),
            ("09:15", "領雪具與纜車票"),
            ("10:00", "西山自由滑雪，11:15 收板"),
            *RESORT_AFTERNOON,
        ],
        [("d3makkari", "① 本館到真狩道之驛"), BRIDGE_RETURN, BRIDGE_VIEW, *MEETING_MAPS],
        "看不清山頂、路況不佳或出發太晚，就留在園區滑雪。下午兩項體驗照原計畫，集合時間以預約通知為準。",
        "d3-makkari",
    ),
    "indoor": (
        "留在本館玩",
        "室內備案・當天不開車",
        [
            ("10:30", "蠟燭手作"),
            ("11:45", "午餐並確認活動通知"),
            ("13:00", "手環或攀岩擇一"),
            ("15:00", "南翼造浪池"),
            ("晚餐後", "互動球牆（需預約）"),
        ],
        [],
        "若只有纜車停駛，預約的兩項體驗仍開放，12:20 照原計畫搭單軌。",
        "d3-plan-b",
    ),
    "b1": (
        "白色戀人公園",
        "中山峠進札幌・市區到公園約 25 分",
        PASS
        + [
            ("12:30", "札幌午餐"),
            ("13:30", "入園"),
            ("15:00", "畫餅乾"),
            ("16:20", "離園回飯店"),
            ("17:00", "預計入住"),
            ("17:30", "逛大丸、ステラプレイス"),
            ("18:40", "回飯店放東西"),
            TO_BISSE,
            *DINNER,
        ],
        [("d4b", "經白色戀人公園")],
        D4_NOTE,
        "d4-b1",
    ),
    "b2": (
        "滝野雪世界",
        "約 89 km・園區到飯店抓 40–50 分",
        PASS
        + [
            ("12:05", "滝野園內午餐"),
            ("12:50", "雪圈玩雪"),
            ("15:30", "出發往飯店"),
            ("16:40", "預計入住"),
            TO_BISSE,
            *DINNER,
        ],
        [("d4b2", "經滝野公園")],
        D4_NOTE,
        "d4-b2",
    ),
    "b3": (
        "円山動物園",
        "經中山峠・動物園停留約 2 小時 20 分",
        PASS
        + [
            ("12:15", "円山午餐"),
            ("13:00", "逛動物園"),
            ("15:20", "回飯店休息"),
            TO_BISSE,
            *DINNER,
        ],
        [("d4b3", "經円山動物園")],
        D4_NOTE,
        "d4-b3",
    ),
    "b4": (
        "札幌市區看企鵝",
        "中山峠線約 80 km・一般車程 90 分",
        PASS
        + [
            ("12:30", "札幌湯咖哩"),
            ("14:30", "飯店停車、寄行李"),
            ("15:30", "AOAO SAPPORO 入館"),
            ("17:45", "狸小路二丁目"),
            ("19:00", "從狸小路往北回大通 BISSE"),
            *DINNER,
        ],
        [("d4b4", "開車到飯店"), ("d4b4walk", "步行經 AOAO、狸小路到耀い")],
        D4_NOTE,
        "d4-b4",
    ),
    "d5": (
        "札幌到新千歲",
        "約 50 km・冬季預留 80 分",
        [
            ("09:45", "退房取車"),
            ("11:15", "還車前加滿油"),
            ("11:30", "Toyota ポプラ店還車"),
            ("12:00", "抵達國際線航廈"),
            ("14:40", "CI131 起飛"),
        ],
        [("d5", "開車到還車店")],
        "還車後搭免費接駁車去航廈，車程約 9 分鐘，另留候車時間。",
        "d5-plan-b",
    ),
    "fv": (
        "北廣島玩雪後還車",
        "去程抓 60 分・往還車店再抓 45 分",
        [
            ("08:25", "札幌出發"),
            ("09:35", "F Village Snow Park"),
            ("10:55", "出發往機場"),
            ("11:55", "預計還車"),
            ("12:25", "抵達國際線航廈"),
            ("14:40", "CI131 起飛"),
        ],
        [("fv", "經 F Village 到還車店")],
        "先確認雪場最晚 09:30 開門，並把還車改到 12:00。兩項都確認後再走這條路線。",
        "d5-plan-a",
    ),
}


def read(name):
    return json.loads((DATA / (name + ".json")).read_text())


def when(keys):
    default = {"all", "map-region", "day0"}
    return f' data-when="{keys}"' + (
        "" if default.intersection(keys.split()) else ' hidden="hidden"'
    )


def controls(key, title, items, show=None, selected=None):
    selected = selected or items[0][0]
    attrs = when(show) if show else ""
    rows = [
        f'    <div class="gm-options gm-{key}" role="group" aria-label="{title}"{attrs}>'
    ]
    for value, text in items:
        pressed = str(value == selected).lower()
        rows.append(
            f'      <button type="button" data-pick="{key}" value="{value}" aria-pressed="{pressed}">{text}</button>'
        )
    return "\n".join(rows + ["    </div>"])


def chooser():
    dates = [("0", "全程<small>5 天</small>")]
    dates.extend((str(i), f"D{i}<small>1/{19 + i}</small>") for i in range(1, 6))
    return [
        controls("day", "選擇行程日", dates),
        controls(
            "lake", "洞爺湖方案", [("a", "A　湖畔散步"), ("b", "B　雪天備案")], "day2"
        ),
        controls(
            "afternoon",
            "水之驛午餐後的路線",
            [("normal", "直達留壽都"), ("makkari", "晴天去真狩拍羊蹄山")],
            "normal makkari",
        ),
        controls(
            "lunch",
            "雪天午餐",
            [("water", "水之驛午餐"), ("sairo", "展望台午餐")],
            "lunch",
        ),
        controls(
            "resort",
            "留壽都方案",
            [("ski", "A　滑雪與體驗"), ("indoor", "B　室內活動")],
            "day3",
        ),
        controls(
            "morning",
            "早餐後的行程",
            [("ski", "不開車・自由滑雪"), ("d3makkari", "晴天補拍真狩")],
            "ski d3makkari",
        ),
        controls(
            "city",
            "札幌下午行程",
            [
                ("b1", "B1<small>白色戀人</small>"),
                ("b2", "B2<small>滝野</small>"),
                ("b3", "B3<small>円山</small>"),
                ("b4", "B4<small>AOAO</small>"),
            ],
            "day4",
            "b4",
        ),
        controls(
            "back", "還車方案", [("b", "B　直接還車"), ("a", "A　北廣島玩雪")], "day5"
        ),
    ]


def overview():
    rows = [
        '      <div data-card="all" class="gm-card">',
        '        <h3>道央五日自駕</h3><p class="gm-stat">四晚住三地・留壽都連住兩晚</p>',
        '        <div class="gm-days">',
    ]
    for i, (name, subtitle) in enumerate(DAYS, 1):
        rows.append(
            f'          <a class="gm-day-link" href="#day{i}"><b>D{i}</b>'
            f'<span>{name}<small>{subtitle}</small><span class="vh">，查看當日行程</span></span></a>'
        )
    return "\n".join(rows + ["        </div>", "      </div>"])


def card(key):
    title, stat, times, navigation, note, anchor = CARDS[key]
    items = [
        f'      <div class="gm-card" data-card="{key}" hidden>',
        f'        <h3>{title}</h3><p class="gm-stat">{stat}</p>',
        '        <ol class="gm-timeline">',
    ]
    for time, stop in times:
        items.append(f"          <li><span>{time}</span>{stop}</li>")
    items.extend(
        [
            "        </ol>",
            f'        <p class="gm-note">{note}</p>',
            '        <div class="gm-actions">',
        ]
    )
    if navigation and not navigation[0][0].startswith("https://"):
        items.append('          <span class="gm-provider">Google Maps 導航</span>')
    for route, name in navigation:
        if route.startswith("https://"):
            link = f'href="{escape(route)}" target="_blank" rel="noopener"'
        else:
            link = f'data-trip-link="{route}" href="#{anchor}"'
        items.append(
            f'          <a class="gm-go" {link}>{name}<span aria-hidden="true"> ↗</span></a>'
        )
    more = "看即時影像與詳細行程" if key in ("makkari", "d3makkari") else "查看詳細行程"
    items.append(f'          <a class="gm-more" href="#{anchor}">{more}</a>')
    return "\n".join(items + ["        </div>", "      </div>"])


# 點名、標籤位置、名稱、顯示條件。標籤採 HTML 保持小螢幕字級。
PINS = {
    "region": [
        ("cts", "top", "新千歲機場", "all"),
        ("cts", "left", "新千歲取車", "d1"),
        ("cts", "return", "新千歲還車", "d5 fv"),
        ("toya", "right", "洞爺湖", "all d1"),
        ("rusutsu", "left", "留壽都|連住兩晚", "all"),
        ("sapporo", "left", "札幌", "all d5 fv"),
        ("nakayama", "right", "中山峠", "all"),
        ("fv", "right", "F Village", "fv"),
    ],
    "lake": [
        ("hotel", "right", "乃の風"),
        ("museum", "left", "火山科學館", "lunch"),
        ("farm", "right", "Lake Hill Farm"),
        ("sairo", "left", "SAIRO 展望台", "normal sairo"),
        ("park", "right", "浮見堂公園", "normal"),
        ("lunch", "upper", "水之驛", "normal water"),
    ],
    "makkari": [
        ("lunch", "left", "水之驛|14:20 出發", "makkari"),
        ("makkari", "bottom", "真狩道之驛|15:00–15:15", "makkari"),
        ("hotel", "right", "留壽都|約 16:00", "makkari"),
        ("hotel", "top", "留壽都本館|07:40 去・09:05 回", "d3makkari"),
        ("makkari", "bottom", "真狩道之驛|08:10–08:20", "d3makkari"),
        ("yotei", "left", "羊蹄山"),
    ],
    "village": [
        ("makkari", "bottom", "真狩道之驛|停車拍照"),
        ("bridge", "right", "真狩別橋|北行不停車"),
        ("turn", "right", "左轉往二世谷"),
    ],
    "resort": [
        ("ski", "right", "西山滑雪區", "ski"),
        ("hotel", "right", "本館南翼"),
        ("rail", "left", "單軌站", "ski"),
        ("westin", "right", "Westin 側站", "ski"),
        ("dog", "left", "犬橇集合區", "ski"),
        ("raft", "left", "泛舟集合區", "ski"),
    ],
    "pass": [
        ("start", "right", "留壽都"),
        ("nakayama", "bottom", "中山峠"),
        ("sapporo", "left", "札幌"),
    ],
    "b1": [("park", "top", "白色戀人公園"), ("hotel", "top", "札幌飯店")],
    "b2": [("park", "right", "滝野雪世界"), ("hotel", "top", "札幌飯店")],
    "b3": [("park", "bottom", "円山動物園"), ("hotel", "top", "札幌飯店")],
    "b4": [
        ("hotel", "top", "札幌飯店"),
        ("aoao", "left", "AOAO"),
        ("tanuki", "right", "狸小路"),
        ("dinner", "left", "耀い|大通 BISSE 3F"),
    ],
}


def pin(data, name, side, text, show=""):
    x, y = data["points"][name]
    height = data.get("height", 390)
    assert 0 <= x <= 460 and 0 <= y <= height
    attrs = when(show) if show else ""
    label, _, note = text.partition("|")
    extra = f"<small>{note}</small>" if note else ""
    marker = " gm-peak" if name == "yotei" else ""
    # 道之驛的東南方是往本館的車道，兩張圖的標籤都向左下方避讓。
    offset = ' style="transform:translate(-90%,11px)"' if name == "makkari" else ""
    return (
        f'        <span class="gm-label gm-{side}{marker}" data-xy="{x},{y}" style="left:{x / 4.6:.3f}%;top:{100 * y / height:.3f}%"{attrs}>'
        f"<b{offset}>{label}{extra}</b></span>"
    )


def frame(name, data, island):
    desc = (
        "道央五日路線，新千歲、洞爺湖、留壽都、中山峠、札幌"
        if name == "region"
        else "當日路線"
    )
    height = data.get("height", 390)
    ratio = f' style="aspect-ratio:460/{height}"' if height != 390 else ""
    layer = "map-" + name
    if name == "village":
        layer = "map-makkari"
        desc = "真狩村放大圖。道之驛停車拍照後往西，右轉向北，副駕在真狩別橋前開始錄影，過橋不停車。岔路左轉往二世谷，繞西側回本館。"
    clip = "gm-land-" + name
    rows = [
        f'      <div class="gm-frame gm-map-{name}" role="img" aria-label="{desc}"{when(layer)}>',
        f'        <svg class="gm-map" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 {height}" aria-hidden="true"{ratio}>',
        f'          <path class="gm-land" id="{clip}" d="{data["land"]}"/>',
        f'          <clipPath id="{clip}-clip"><use href="#{clip}"/></clipPath>',
        f'          <g clip-path="url(#{clip}-clip)">',
    ]
    for layer in ("districts", "road", "lakes"):
        if data[layer]:
            rows.append(f'            <path class="gm-{layer}" d="{data[layer]}"/>')
    rows.append("          </g>")
    for route, path in data["routes"].items():
        hidden = "" if route in ["d1", "d2", "b", "d5"] else ' hidden="hidden"'
        rows.append(
            f'          <path class="gm-route gm-route-{route}" data-line="{route}" d="{path}"{hidden}/>'
        )
    if name == "village":
        # 箭頭依道路順序和方位角繪製，讓共用回程的行駛方向在手機也看得清楚。
        for x, y, bearing in data["arrows"]:
            rows.append(
                f'          <path class="gm-arrow" transform="translate({x} {y}) rotate({bearing})" '
                'd="M0 -12L10 9L0 5L-10 9Z" fill="var(--gm-drive)" stroke="var(--gm-paper)" stroke-width="1.5"/>'
            )
    rows.append("        </svg>")
    if "rect" in data:
        x, y, w, h = data["rect"]
        rows.extend(
            [
                '        <svg class="gm-island" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 98 87" aria-hidden="true">',
                f'          <path class="gm-land" d="{island}"/>',
                f'          <rect data-box="{x},{y},{w},{h}" x="{x}" y="{y}" width="{w}" height="{h}"/>',
                "        </svg>",
            ]
        )
    rows.extend(pin(data, *spec) for spec in PINS[name])
    if name == "lake":
        rows.append(
            '        <span class="gm-north">往留壽都</span><span class="gm-lake-name">洞爺湖</span>'
        )
    if name == "makkari":
        rows.append(f'        <span class="gm-orient"{when("makkari")}>午餐後路線・北向上</span>')
        rows.append(f'        <span class="gm-orient"{when("d3makkari")}>本館往返・北向上</span>')
    if name == "village":
        x, y = data["points"]["record"]
        rows.append('        <span class="gm-orient">真狩村放大・↑ 羊蹄山</span>')
        rows.append(
            f'        <span class="gm-legend" style="top:{100*y/height:.3f}%;right:calc({100-x/4.6:.3f}% + 9px);bottom:auto;transform:translateY(-50%)">副駕開錄</span>'
        )
    if name == "resort":
        rows.append('        <span class="gm-orient">西山側在上・場區示意</span>')
    if name in ["b1", "b2", "b3", "b4"]:
        mode = "飯店出發步行" if name == "b4" else "景點開車回飯店"
        rows.append(f'        <span class="gm-legend">{mode}</span>')
    return "\n".join(rows + ["      </div>"])


def render():
    day4 = read("day4")
    local = read("local")
    layers = {
        "region": read("region"),
        "lake": local["d2"],
        "makkari": read("makkari"),
        "village": read("village"),
        "resort": local["d3"],
        "pass": day4,
        **read("sapporo"),
    }
    rows = [
        START,
        '  <div class="gm-panel">',
        *chooser(),
        '    <div class="gm-layout">',
        '    <div class="gm-visual">',
    ]
    rows.extend(frame(name, data, day4["inset"]) for name, data in layers.items())
    rows += [
        controls(
            "view",
            "地圖範圍",
            [("road", "看中山峠路線"), ("city", "看下午動線")],
            "day4",
        ),
        "    </div>",
        '    <div class="gm-copy">',
        overview(),
    ]
    rows.extend(card(key) for key in CARDS)
    rows += [
        "    </div>",
        "    </div>",
        '    <div class="gm-footer"><span>下載手帖後可離線看圖・導航用 Google Maps</span>',
        (
            '      <details><summary>地圖來源</summary><p>北海道 <a href="https://www.harp.lg.jp/opendata/dataset/1379.html">地圖 GIS 資料</a>（加工）、'
            '<a href="https://github.com/dataofjapan/land">dataofjapan</a>、'
            '<a href="https://openfreemap.org/">OpenFreeMap</a>、<a href="https://openmaptiles.org/">© OpenMapTiles</a>、'
            '<a href="https://project-osrm.org/">OSRM</a>、<a href="https://rusutsu.com/">留壽都度假村</a>。'
            "以手帖各段里程相加，第二天走湖畔並從水之驛直達留壽都、第五天直接還車，全程經中山峠約 280 km，未計真狩和市區繞行。圖上路線為示意，實際行駛以當日路況與導航為準。</p></details>"
        ),
        '      <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a></div>',
        '    <span class="vh" role="status" aria-live="polite"></span>',
        "  </div>",
        "  <script>",
        (DATA / "map.js").read_text().rstrip(),
        "  </script>",
        END,
    ]
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--output", type=Path)
    action.add_argument("--update", action="store_true")
    args = parser.parse_args()
    result = render()
    if args.output:
        with args.output.open("x") as output:
            output.write(result)
    elif args.update:
        old = PAGE.read_text()
        assert old.count(START) == old.count(END) == 1
        PAGE.write_text(
            old[: old.index(START)] + result.rstrip() + old[old.index(END) + len(END) :]
        )
    print(
        f"北海道地圖：{len(PINS)} 張圖，{len(CARDS)} 組行程，共 {len(result.encode())} bytes"
    )


if __name__ == "__main__":
    main()
