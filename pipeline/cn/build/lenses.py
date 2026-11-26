"""China hex lenses built from county metrics and Sentinel-2 land cover."""

from __future__ import annotations

import math

from ...core.hexgrid import SQRT3, HexGrid
from ...core.store import load_interim, write_web
from .counties import build_county_metrics

REQUIRES = ["_world", "cn_boundaries", "cn_census", "cn_landcover", "cn_disasters_src", "cities.json"]
PRODUCES = ["lenses.json"]

GROUPS = [
    {"id": "people", "name": "人口"},
    {"id": "prosperity", "name": "经济与民生"},
    {"id": "knowledge", "name": "科教"},
    {"id": "hazards", "name": "自然灾害"},
    {"id": "land", "name": "土地利用"},
]


def _nice(v: float, up: bool) -> float:
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def _domain(values: list, log: bool) -> list[float]:
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return [0, 1]
    lo = _nice(vals[int(0.02 * (len(vals) - 1))], False)
    hi = _nice(vals[int(0.98 * (len(vals) - 1))], True)
    if log and lo <= 0:
        lo = _nice(vals[0], False)
    return [lo, hi] if hi > lo else [lo, _nice(vals[-1], True) + 1]


def build() -> None:
    w = load_interim("_world")
    grid = HexGrid(**w["grid"])
    owner = w["owner"]
    pct = w["pct"]
    samples = w["county_samples"]
    n = grid.size
    hex_area_km2 = 1.5 * SQRT3 * grid.radius ** 2

    _, _, rows_dict, geoid_order = build_county_metrics()

    # Allocate each county's population across the hexes its samples hit (or its representative cell)
    county_hits: dict[int, list[int]] = {}
    for cell, s in enumerate(samples):
        if owner[cell] < 0 or not s:
            continue
        for k in s:
            if k >= 0:
                county_hits.setdefault(k, []).append(cell)

    cell_weights: list[dict[int, float]] = [{} for _ in range(n)]
    cell_land_share = [0.0] * n
    for cell, s in enumerate(samples):
        if owner[cell] >= 0:
            cell_land_share[cell] = (sum(1 for k in s if k >= 0) / len(s)) if s else 1.0

    for k, gid in enumerate(geoid_order):
        pop = rows_dict[gid]["population"]
        hits = county_hits.get(k)
        if hits:
            per = pop / len(hits)
            for cell in hits:
                cell_weights[cell][k] = cell_weights[cell].get(k, 0.0) + per
        else:
            c = rows_dict[gid]["cell"]
            if c is not None and owner[c] >= 0:
                cell_weights[c][k] = cell_weights[c].get(k, 0.0) + pop

    def spread(key: str, *, rnd: int | None = None) -> list[float | int | None]:
        out: list[float | int | None] = [None] * n
        for i in range(n):
            if owner[i] < 0:
                continue
            ws = cell_weights[i]
            if not ws:
                ci = w["county"][i]
                val = rows_dict[geoid_order[ci]].get(key) if ci >= 0 else None
            else:
                num = den = 0.0
                for k, wt in ws.items():
                    v = rows_dict[geoid_order[k]].get(key)
                    if v is not None:
                        num += v * wt
                        den += wt
                val = (num / den) if den > 0 else None
            if val is not None:
                out[i] = round(val) if rnd == 0 else (round(val, rnd) if rnd else val)
        return out

    # Density = population / hex land area
    density_vals = [None] * n
    for i in range(n):
        if owner[i] < 0:
            continue
        pop_i = sum(cell_weights[i].values())
        area_i = max(1.0, hex_area_km2 * (cell_land_share[i] or 1.0))
        density_vals[i] = round(pop_i / area_i, 1)

    lenses_spec = [
        ("density", "people", "人口密度", "l-people", "👥", "人 / km²", "float", "log", "neutral",
         ["#0c162b", "#1b3a66", "#2e6ea6", "#58b09c", "#d6d46b", "#fff5b8"], "cn_census",
         "各区县常住人口按采样面积加权摊入六边形后的密度分布（七普）。", None, density_vals),
        ("growth", "people", "十年人口增速", "l-growth", "📈", "% (2010–2020)", "float", "linear", "neutral",
         ["#7d2332", "#c85b4c", "#e5c391", "#8dc2b3", "#38818f", "#143d59"], "cn_census",
         "六普（2010）至七普（2020）区县常住人口增减幅度，直观呈现人口向珠三角、长三角与省会集聚。", None, spread("growth", rnd=1)),
        ("age", "people", "65岁+老龄化率", "l-age", "🎂", "占比", "pct", "linear", "neutral",
         ["#00224e", "#35456c", "#666970", "#948e77", "#c8b866", "#fee838"], "cn_census",
         "65岁及以上老年人口占常住人口比例（七普区县实测数据）。", None, spread("median_age", rnd=4)),
        ("foreign_born", "people", "跨省流入人口", "l-foreign-born", "🧭", "占比", "pct", "linear", "neutral",
         ["#0b0405", "#382a54", "#395d9c", "#3497a9", "#60ceac", "#def5e5"], "cn_census",
         "外省流入常住人口占比估算（基于分省流入率与城市梯度模型）。", "省级尺度结合城市能级估算，反映区域人口吸引力。", spread("foreign_born", rnd=4)),
        ("income", "prosperity", "人均可支配收入", "l-income", "💵", "元 / 年", "cny", "linear", "good",
         ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"], "cn_census",
         "2024年居民人均可支配收入（地市公报与城乡人口密度梯度估算）。", None, spread("income", rnd=0)),
        ("home", "prosperity", "参考房价水平", "l-home", "🏠", "90㎡参考总价（元）", "cny", "log", "neutral",
         ["#0b2a2e", "#165a5c", "#2f8f83", "#7cc29a", "#d4ecb0", "#ffffe0"], "cn_census",
         "按90平方米住宅估算的城市房价水平分布。", None, spread("home_value", rnd=0)),
        ("gdp_pc", "prosperity", "人均GDP", "l-gdp", "💰", "元 / 年", "cny", "log", "good",
         ["#1f122b", "#4e2a6b", "#8a488f", "#c97468", "#f0ba60", "#fff4b8"], "cn_census",
         "地级市人均地区生产总值空间分布（2024年）。", None, spread("gdp_pc", rnd=0)),
        ("bachelors", "knowledge", "大学学历占比", "l-degrees", "🎓", "占比", "pct", "linear", "good",
         ["#08203e", "#0f4c81", "#2a7fc1", "#5fa8e0", "#a6d1f2", "#eaf5ff"], "cn_census",
         "每十万人中拥有大学（大专及以上）文化程度人口占比。", None, spread("bachelors", rnd=4)),
        ("broadband", "knowledge", "宽带普及率", "l-broadband", "📡", "家庭接入率", "pct", "linear", "good",
         ["#1a0a2e", "#3f1d6b", "#6a3fa0", "#9a72c9", "#c9a9e6", "#f3e8ff"], "cn_census",
         "城乡宽带网络家庭普及率估算。", None, spread("broadband", rnd=4)),
        ("disasters", "hazards", "地震与台风灾害", "l-disasters", "🌪️", "影响次数", "int", "linear", "bad",
         ["#1a2433", "#38506e", "#706652", "#b87333", "#e34234", "#ffeb85"], "cn_disasters_src",
         "1975年以来周边5.0级以上地震与2000年以来热带气旋过境累计影响次数。", "地震与台风高频带叠加，不含洪涝旱灾次数。", spread("disasters", rnd=0)),
        ("forest", "land", "森林覆盖度", "l-forest", "🌲", "占比", "pct", "linear", "good",
         ["#1a1d17", "#36462b", "#4d6d3b", "#67964d", "#8fc46e", "#c9eba6"], "cn_landcover",
         "Sentinel-2 10米地表覆盖重采样统计的各六边形林地占比。", None,
         [round(pct["forest"][i] / 100.0, 2) if owner[i] >= 0 else None for i in range(n)]),
        ("farmland", "land", "耕地分布", "l-farmland", "🌾", "占比", "pct", "linear", "neutral",
         ["#1d1c16", "#4b4328", "#7d7136", "#ad9d42", "#d8c858", "#f7ee9e"], "cn_landcover",
         "Sentinel-2 10米地表覆盖统计的各六边形耕地占比（突出东北、华北、长江中下游与四川盆地粮仓）。", None,
         [round(pct["crop"][i] / 100.0, 2) if owner[i] >= 0 else None for i in range(n)]),
        ("developed", "land", "城镇建设强度", "l-developed", "🏙️", "占比", "pct", "linear", "neutral",
         ["#141923", "#303a4c", "#586375", "#998878", "#d9a066", "#ffe3a8"], "cn_landcover",
         "Sentinel-2 10米地表覆盖统计的各六边形城镇建成区比例。", None,
         [round(pct["developed"][i] / 100.0, 2) if owner[i] >= 0 else None for i in range(n)]),
    ]

    lenses = []
    for lid, grp, name, ic, em, unit, fmt, scale, hi, ramp, src, desc, note, vals in lenses_spec:
        entry = {
            "id": lid,
            "group": grp,
            "name": name,
            "icon": ic,
            "emoji": em,
            "unit": unit,
            "format": fmt,
            "scale": scale,
            "domain": _domain(vals, scale == "log"),
            "ramp": ramp,
            "higher_is": hi,
            "source": src,
            "description": desc + " 颜色范围覆盖第 2%–98% 分位。",
            "values": vals,
        }
        if note:
            entry["note"] = note
        lenses.append(entry)

    write_web("lenses.json", {"vintage": "七普 (2020) + 2024 统计公报", "groups": GROUPS, "lenses": lenses})
