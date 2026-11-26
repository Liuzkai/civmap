"""China map builder: 25 km Albers hex grid, PRC standard boundaries, South China Sea inset, relief, land cover, rivers."""

from __future__ import annotations

import math
from collections import Counter

from ...core.geo import CHINA_ALBERS, Albers, MapProjection, Shape, ShapeIndex
from ...core.hexgrid import SQRT3, HexGrid
from ...core.store import load_interim, save_interim, write_web

REQUIRES = ["cn_boundaries", "cn_natural_earth", "cn_etopo", "cn_landcover"]
PRODUCES = ["_world", "world.json"]

HEX_RADIUS_KM = 25.0
MARGIN_KM = 200.0
WATER, FOREIGN = -1, -2

LAND, OCEAN, COAST, LAKE = range(4)
TIDAL_SEA_SHARE = 0.5
COAST_DEPTH_M = -200
WATER_TABLE = [
    {"id": LAND, "name": "陆地", "rule": "六边形内 7 个采样点（中心+6角点）中至少 4 个位于中国或邻国陆地轮廓内（潮间带与近岸海湾以高程辅助修正）。"},
    {"id": OCEAN, "name": "深海", "color": "#1b4266", "rule": "水深超过 200 米且不与陆地相邻的海域。"},
    {"id": COAST, "name": "近海", "color": "#2d6d97", "rule": "与陆地相邻或水深浅于 200 米的近海大陆架海域。"},
    {"id": LAKE, "name": "湖泊", "color": "#3a80b0", "rule": "水域六边形中 Natural Earth 1:10m 湖泊采样点多于海洋，或海拔高于海平面的内陆湖泊。"},
]
WATER_NOTE = "中国疆域遵循自然资源部标准地图口径（含台湾省、香港、澳门、阿克塞钦、藏南及南海诸岛九段线附图）。"

FLAT, HILLS, MOUNTAINS, PEAKS = range(4)
LAND_MIN_ALT_M = -100
RELIEF_TABLE = [
    {"id": FLAT, "name": "平原", "rule": "六边形内高程标准差低于 85 米。"},
    {"id": HILLS, "name": "丘陵", "rule": "六边形内高程标准差 ≥ 85 米。"},
    {"id": MOUNTAINS, "name": "山地", "rule": "六边形内高程标准差 ≥ 260 米，或平均海拔 ≥ 2,300 米。"},
    {"id": PEAKS, "name": "高山", "rule": "平均海拔 ≥ 3,500 米（青藏高原、横断山脉及天山高山区）。"},
]
RELIEF_NOTE = "基于 AWS Terrain Tiles (Terrarium z=5，约 10 km 采样)；若六边形底部 60% 采样处于低海拔平缓谷地则适度降级以保留盆地与河谷特征。"

URBAN_MIN_PCT = 25
COVER = [
    (1, "forest_deciduous", "落叶阔叶林", "#4f7a35", ["f"], "森林为主且分布于暖温带至寒温带（如大兴安岭南部、华北山地、秦岭北坡）。"),
    (2, "forest_evergreen", "常绿与针叶林", "#2f5a3a", ["f"], "森林为主且分布于亚热带常绿林区（秦岭—淮河以南）、高寒针叶林或东北寒温带。"),
    (3, "forest_mixed", "针阔混交林", "#43703f", ["f"], "森林为主且位于过渡带（如长白山、小兴安岭及川滇山地）。"),
    (4, "scrub", "荒漠与灌丛", "#c9b07a", ["r"], "干燥荒漠、戈壁灌丛或高寒稀疏草甸灌丛（西北内陆与青藏高原西部）。"),
    (5, "grassland", "草原", "#a9b35a", ["r"], "温带草原、高寒草原与草甸（内蒙古高原、青藏高原东南部及新疆山地草原）。"),
    (6, "pasture", "牧场草地", "#8fb04e", ["r"], "农牧交错带人工与半人工草地。"),
    (7, "cropland", "耕地", "#c2b84e", ["c"], "耕地占比最高（东北平原、华北平原、长江中下游、四川盆地及河套灌区）。"),
    (8, "wetland", "湿地", "#4f8a6e", ["v"], "湿地与沼泽植被占比最高（三江平原、盘锦湿地及青藏高原若尔盖等）。"),
    (9, "urban", "城镇建成区", "#8a8378", ["u"], f"城市建成区像素占比 ≥ {URBAN_MIN_PCT}%（京津冀、长三角、珠三角及各大城市群核心）。"),
    (10, "barren", "裸地与戈壁", "#bfae95", ["b"], "沙漠、戈壁、高寒裸岩与盐碱荒漠占比最高（塔克拉玛干、巴丹吉林等）。"),
    (11, "ice", "冰川积雪", "#e8eef2", ["i"], "常年积雪与冰川占比最高（昆仑山、喀喇昆仑山、喜马拉雅山及念青唐古拉山）。"),
]
COVER_NOTE = "来自 Esri / Impact Observatory Sentinel-2 10m 地表覆盖分类（重采样至约 2.5 km），结合纬度与海拔区分落叶/常绿/混交林及草原/荒漠灌丛。"

PCT_KEYS = ("forest", "crop", "pasture", "grass", "shrub", "wetland", "developed")

RIVER_CN = {
    "Yangtze": "长江", "Chang Jiang": "长江", "Jinsha": "金沙江", "Yalong": "雅砻江",
    "Yellow": "黄河", "Huang He": "黄河", "Wei": "渭河", "Fen": "汾河",
    "Amur": "黑龙江", "Heilongjiang": "黑龙江", "Songhua": "松花江", "Nen": "嫩江", "Ussuri": "乌苏里江",
    "Liao": "辽河", "Hai": "海河", "Huai": "淮河", "Qiantang": "钱塘江", "Min": "闽江",
    "Pearl": "珠江", "Xi": "西江", "Han": "汉江", "Xiang": "湘江", "Gan": "赣江",
    "Yuan": "沅江", "Minjiang": "岷江", "Jialing": "嘉陵江", "Wu": "乌江",
    "Yarlung Tsangpo": "雅鲁藏布江", "Brahmaputra": "雅鲁藏布江", "Mekong": "澜沧江",
    "Lancang": "澜沧江", "Salween": "怒江", "Nu": "怒江", "Tarim": "塔里木河",
    "Yarkand": "叶尔羌河", "Ili": "伊犁河", "Irtysh": "额尔齐斯河", "Red": "红河",
}


def _cn_river_name(name: str | None) -> str:
    if not name:
        return ""
    for k, v in RIVER_CN.items():
        if k.lower() in name.lower():
            return v
    return name


def _classify_relief(mean: float, std: float) -> int:
    if mean >= 3500:
        return PEAKS
    if std >= 260 or mean >= 2300:
        return MOUNTAINS
    if std >= 85:
        return HILLS
    return FLAT


def _is_valley_floor(samples: list[int]) -> bool:
    if len(samples) < 6:
        return False
    v = sorted(samples)
    lo = v[: max(3, int(len(v) * 0.6))]
    return lo[-1] < 400 and lo[-1] - lo[0] < 60


def _dominant_cover(counts: Counter, land: int, lon: float, lat: float, elev: float) -> tuple[int, dict[str, int]]:
    if not land:
        return 0, {k: 0 for k in PCT_KEYS}
    f = counts["f"]
    c = counts["c"]
    u = counts["u"]
    v = counts["v"]
    b = counts["b"]
    i = counts["i"]
    r = counts["r"]

    # Split rangeland ("r") between scrub/desert and steppe grassland by aridity/region
    arid = (lon < 106 and lat > 34) or (elev > 4000 and lon < 92)
    scrub_n = round(r * (0.72 if arid else 0.25))
    grass_n = r - scrub_n

    pct = {
        "forest": round(100 * f / land),
        "crop": round(100 * c / land),
        "pasture": 0,
        "grass": round(100 * grass_n / land),
        "shrub": round(100 * scrub_n / land),
        "wetland": round(100 * v / land),
        "developed": round(100 * u / land),
    }

    if pct["developed"] >= URBAN_MIN_PCT:
        return 9, pct

    candidates = {
        "forest": f,
        "crop": c,
        "grassland": grass_n,
        "scrub": scrub_n,
        "wetland": v,
        "barren": b,
        "ice": i,
    }
    best = max(candidates, key=lambda k: candidates[k])
    if candidates[best] == 0:
        return 0, pct
    if best == "forest":
        if lat >= 47.0 or elev >= 2600:
            return 2, pct  # conifer / alpine
        if lat <= 32.5:
            return 2, pct  # subtropical evergreen
        if 40.5 <= lat <= 47.0 and lon >= 120.0:
            return 3, pct  # NE mixed forest
        return 1, pct  # deciduous
    return {"crop": 7, "grassland": 5, "scrub": 4, "wetland": 8, "barren": 10, "ice": 11}[best], pct


def _simplify(points: list[tuple[float, float]], min_km: float) -> list[tuple[float, float]]:
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) >= min_km:
            out.append(p)
    out.append(points[-1])
    return out


def _hex_samples(x: float, y: float, r: float) -> list[tuple[float, float]]:
    return [(x, y)] + [
        (x + 0.55 * r * math.cos(math.radians(a)), y + 0.55 * r * math.sin(math.radians(a)))
        for a in range(30, 390, 60)
    ]


def _build_inset(boundaries: dict, albers: Albers, map_w: float, map_h: float) -> dict:
    """Project the South China Sea (南海诸岛) into a cartographic inset box at the SE corner."""
    box_w, box_h = 540.0, 720.0
    box_x = map_w - box_w - 50.0
    box_y = map_h - box_h - 50.0
    pad = 24.0
    lon0, lon1 = 104.5, 123.5
    lat0, lat1 = 3.0, 24.5

    p00 = albers(lon0, lat0)
    p11 = albers(lon1, lat1)
    p01 = albers(lon0, lat1)
    p10 = albers(lon1, lat0)
    ax0 = min(p00[0], p01[0])
    ax1 = max(p10[0], p11[0])
    ay0 = min(p00[1], p10[1])
    ay1 = max(p01[1], p11[1])
    scale = min((box_w - 2 * pad) / (ax1 - ax0), (box_h - 2 * pad - 36) / (ay1 - ay0))
    ox = box_x + (box_w - (ax1 - ax0) * scale) / 2
    oy = box_y + 36 + (box_h - 36 - (ay1 - ay0) * scale) / 2

    def proj_pt(lon: float, lat: float) -> tuple[float, float]:
        ax, ay = albers(lon, lat)
        return round(ox + (ax - ax0) * scale, 1), round(oy + (ay1 - ay) * scale, 1)

    def clip_ring(pts):
        kept = [p for p in pts if lon0 - 2 <= p[0] <= lon1 + 2 and lat0 - 2 <= p[1] <= lat1 + 2]
        if len(kept) < 3:
            return None
        out = []
        for p in _simplify([proj_pt(lo, la) for lo, la in kept], 4.0):
            out.extend(p)
        return out if len(out) >= 6 else None

    land_polys = []
    for prov in boundaries["provinces"]:
        if prov["fips"] not in {"44", "45", "46", "35", "71", "81", "82"}:
            continue
        for rg in prov["rings"]:
            poly = clip_ring(rg)
            if poly:
                land_polys.append(poly)

    dash_lines = []
    for ln in boundaries.get("nine_dash", []):
        pts = [p for p in ln if lon0 - 2 <= p[0] <= lon1 + 2 and lat0 - 2 <= p[1] <= lat1 + 2]
        if len(pts) >= 2:
            flat = []
            for p in _simplify([proj_pt(lo, la) for lo, la in pts], 2.5):
                flat.extend(p)
            if len(flat) >= 4:
                dash_lines.append(flat)

    # Key island groups & landmarks inside South China Sea
    refs = [
        ("海南岛", 109.7, 19.2),
        ("台湾", 121.0, 23.6),
        ("东沙群岛", 116.7, 20.7),
        ("西沙群岛", 112.3, 16.5),
        ("中沙群岛", 114.5, 15.8),
        ("黄岩岛", 117.75, 15.15),
        ("南沙群岛", 114.3, 10.2),
        ("曾母暗沙", 112.25, 3.97),
    ]
    labels = [{"name": nm, "x": proj_pt(lo, la)[0], "y": proj_pt(lo, la)[1]} for nm, lo, la in refs]

    return {
        "title": "南海诸岛",
        "x": round(box_x, 1),
        "y": round(box_y, 1),
        "w": box_w,
        "h": box_h,
        "land": land_polys,
        "lines": dash_lines,
        "labels": labels,
    }


def build() -> None:
    boundaries = load_interim("cn_boundaries")
    ne = load_interim("cn_natural_earth")
    etopo = load_interim("cn_etopo")
    lc = load_interim("cn_landcover")

    albers = Albers(**CHINA_ALBERS)
    provs = boundaries["provinces"]
    # Bounding box from mainland + Hainan + Taiwan + coastal islands (lat >= 18)
    all_pts = [
        albers(lo, la)
        for p in provs
        for r in p["rings"]
        for lo, la in r
        if la >= 18.0
    ]
    min_x = min(x for x, _ in all_pts)
    max_x = max(x for x, _ in all_pts)
    min_y = min(y for _, y in all_pts)
    max_y = max(y for _, y in all_pts)

    proj = MapProjection(min_x=min_x, max_y=max_y, margin=MARGIN_KM, **CHINA_ALBERS)
    width = (max_x - min_x) + 2 * MARGIN_KM
    height = (max_y - min_y) + 2 * MARGIN_KM
    grid = HexGrid.covering(width, height, HEX_RADIUS_KM)

    prov_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in p["rings"]]) for p in provs]
    prov_idx = ShapeIndex(prov_shapes)

    counties = boundaries["counties"]
    county_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in c["rings"]]) for c in counties]
    county_idx = ShapeIndex(county_shapes)

    foreign_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in c["rings"]]) for c in ne["countries"]]
    foreign_idx = ShapeIndex(foreign_shapes)

    lake_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in lk["rings"]]) for lk in ne["lakes"]]
    lake_idx = ShapeIndex(lake_shapes)

    owner = [WATER] * grid.size
    county = [-1] * grid.size
    county_samples: list[list[int]] = [[] for _ in range(grid.size)]
    water = [OCEAN] * grid.size

    for i in range(grid.size):
        cx, cy = grid.center(*grid.col_row(i))
        pts = _hex_samples(cx, cy, HEX_RADIUS_KM)
        p_votes = [prov_idx.locate(x, y) for x, y in pts]
        p_hits = [v for v in p_votes if v >= 0]
        if len(p_hits) >= 4:
            owner[i] = Counter(p_hits).most_common(1)[0][0]
            water[i] = LAND
            c_votes = [county_idx.locate(x, y) for x, y in pts]
            county_samples[i] = c_votes
            c_hits = [v for v in c_votes if v >= 0]
            if c_hits:
                county[i] = Counter(c_hits).most_common(1)[0][0]
            continue

        f_hits = [v for x, y in pts if (v := foreign_idx.locate(x, y)) >= 0]
        if len(f_hits) >= 4:
            owner[i] = FOREIGN
            water[i] = LAND
            continue

        lk_hits = sum(1 for x, y in pts if lake_idx.locate(x, y) >= 0)
        if lk_hits >= 3:
            water[i] = LAKE

    # ETOPO / Terrarium elevation sampling per cell
    elev_samples: list[list[int]] = [[] for _ in range(grid.size)]
    for la, lo, al in zip(etopo["lat"], etopo["lon"], etopo["alt"]):
        x, y = proj(lo, la)
        if 0 <= x <= width and 0 <= y <= height:
            ci = grid.cell_at(x, y)
            if ci >= 0:
                elev_samples[ci].append(al)

    elev = [0] * grid.size
    elev_max = [0] * grid.size
    relief = [FLAT] * grid.size
    for i in range(grid.size):
        s = elev_samples[i]
        if owner[i] != WATER:
            land_s = [v for v in s if v >= LAND_MIN_ALT_M] or s or [0]
            mean = sum(land_s) / len(land_s)
            var = sum((v - mean) ** 2 for v in land_s) / len(land_s)
            rel = _classify_relief(mean, math.sqrt(var))
            if rel > FLAT and _is_valley_floor(land_s):
                rel -= 1
            elev[i] = int(round(mean))
            elev_max[i] = max(0, max(land_s))
            relief[i] = rel
        else:
            sea_s = [v for v in s if v <= 0]
            if water[i] == LAKE:
                elev[i] = min(0, int(round(sum(s) / len(s)))) if s else 0
            else:
                elev[i] = int(round(sum(sea_s) / len(sea_s))) if sea_s else -2000

    # Refine coast vs ocean
    for i in range(grid.size):
        if water[i] in (OCEAN, COAST):
            if elev[i] >= COAST_DEPTH_M or any(water[n] == LAND for n in grid.neighbours(i)):
                water[i] = COAST
            else:
                water[i] = OCEAN

    # Land cover sampling (Esri Sentinel-2 EPSG:4326 grid)
    lon0, dlon = lc["lon0"], lc["dlon"]
    lat0, dlat = lc["lat0"], lc["dlat"]
    lc_cols, lc_rows_n, lc_rows = lc["cols"], lc["rows_n"], lc["rows"]

    cover = [0] * grid.size
    pct = {k: [0] * grid.size for k in PCT_KEYS}
    step_km = 2.5
    off_max = int(HEX_RADIUS_KM / step_km) + 1
    offsets = []
    for dy_i in range(-off_max, off_max + 1):
        for dx_i in range(-off_max, off_max + 1):
            dx, dy = dx_i * step_km, dy_i * step_km
            if abs(dx) <= SQRT3 * HEX_RADIUS_KM * 0.5 and abs(dy) <= HEX_RADIUS_KM:
                offsets.append((dx, dy))

    for i in range(grid.size):
        if owner[i] < 0:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        counts: Counter = Counter()
        land_n = 0
        for dx, dy in offsets:
            x, y = cx + dx, cy + dy
            if grid.cell_at(x, y) != i:
                continue
            lo, la = proj.inverse(x, y)
            col = round((lo - lon0) / dlon)
            row = round((la - lat0) / dlat)
            if 0 <= col < lc_cols and 0 <= row < lc_rows_n:
                ch = lc_rows[row][col]
                if ch not in (".", "w"):
                    counts[ch] += 1
                    land_n += 1
        clo, cla = proj.inverse(cx, cy)
        cid, pdict = _dominant_cover(counts, land_n, clo, cla, elev[i])
        cover[i] = cid
        for k, v in pdict.items():
            pct[k][i] = v

    # Rivers clipped to map rectangle
    rivers = []
    for rv in ne["rivers"]:
        if (rv.get("rank") or 10) > 7:
            continue
        pts_km = [proj(lo, la) for lo, la in rv["line"]]
        # Keep vertices inside map
        segs: list[list[tuple[float, float]]] = []
        cur: list[tuple[float, float]] = []
        for x, y in pts_km:
            if 0 <= x <= width and 0 <= y <= height:
                cur.append((x, y))
            else:
                if len(cur) >= 2:
                    segs.append(cur)
                cur = []
        if len(cur) >= 2:
            segs.append(cur)
        cname = _cn_river_name(rv.get("name"))
        for seg in segs:
            simp = _simplify(seg, 6.0)
            if len(simp) >= 2:
                flat = []
                for x, y in simp:
                    flat.extend((round(x, 1), round(y, 1)))
                rivers.append({"name": cname, "rank": int(rv.get("rank") or 5), "pts": flat})

    # Maritime boundary lines inside main map rectangle (northern nine-dash segments)
    maritime_lines = []
    for ln in boundaries.get("nine_dash", []):
        pts_km = [proj(lo, la) for lo, la in ln]
        cur = [(round(x, 1), round(y, 1)) for x, y in pts_km if 0 <= x <= width and 0 <= y <= height]
        if len(cur) >= 2:
            flat = []
            for x, y in _simplify(cur, 4.0):
                flat.extend((x, y))
            if len(flat) >= 4:
                maritime_lines.append(flat)

    inset = _build_inset(boundaries, albers, width, height)

    states_meta = [{"fips": p["fips"], "abbr": p["abbr"], "name": p["name"]} for p in provs]
    counties_meta = [{"geoid": c["geoid"], "name": c["name"]} for c in counties]

    tables = {
        "water": WATER_TABLE,
        "relief": RELIEF_TABLE,
        "cover": [
            {"id": cid, "key": key, "name": name, "color": color, "nlcd": codes, "rule": rule}
            for cid, key, name, color, codes, rule in COVER
        ],
    }

    world_doc = {
        "version": 2,
        "country": "cn",
        "grid": grid.to_dict(),
        "width": round(width, 1),
        "height": round(height, 1),
        "margin": MARGIN_KM,
        "projection": proj.to_dict(),
        "owner": owner,
        "county": county,
        "elev": elev,
        "elev_max": elev_max,
        "water": water,
        "relief": relief,
        "cover": cover,
        "pct": pct,
        "tables": tables,
        "states": states_meta,
        "counties": counties_meta,
        "rivers": rivers,
        "maritime_lines": maritime_lines,
        "inset": inset,
    }
    write_web("world.json", world_doc)

    save_interim(
        "_world",
        {
            "grid": grid.to_dict(),
            "projection": proj.to_dict(),
            "width": round(width, 1),
            "height": round(height, 1),
            "owner": owner,
            "county": county,
            "county_samples": county_samples,
            "states": [p["fips"] for p in provs],
            "counties": [c["geoid"] for c in counties],
            "water": water,
            "cover": cover,
            "pct": pct,
        },
    )
