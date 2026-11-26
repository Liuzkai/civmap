"""China energy and mineral resources (WRI power plants + curated mega plants, coal bases, oil/gas, strategic mines)."""

from __future__ import annotations

import json
import math

from ...core import paths
from ...core.geo import MapProjection
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_boundaries", "cn_power_plants", "cities.json"]
PRODUCES = ["resources.json"]

THRESHOLDS = {
    "nuclear": 200,
    "hydro": 600,
    "coal_plant": 1200,
    "gas_plant": 800,
    "pumped_storage": 600,
    "wind": 300,
    "solar": 300,
    "geothermal": 10,
}

TYPES = [
    {"id": "nuclear", "name": "核电站", "category": "energy", "emoji": "☢️", "icon": "r-nuclear", "color": "#e8d44d", "unit": "MW",
     "description": "在运核电基地（≥ 200 MW，含石岛湾高温气冷堆及华龙一号机组）。", "source": "cn_power_plants"},
    {"id": "hydro", "name": "大型水电站", "category": "energy", "emoji": "💧", "icon": "r-hydro", "color": "#4da6e8", "unit": "MW",
     "description": "大型水力发电枢纽（≥ 600 MW，含三峡、白鹤滩、乌东德、溪洛渡等）。", "source": "cn_power_plants"},
    {"id": "pumped_storage", "name": "抽水蓄能", "category": "energy", "emoji": "🔋", "icon": "r-battery", "color": "#58c4b8", "unit": "MW",
     "description": "大型抽水蓄能调节电站（≥ 600 MW，含丰宁等）。", "source": "cn_power_plants"},
    {"id": "coal_plant", "name": "大型火电", "category": "energy", "emoji": "🏭", "icon": "r-coal-plant", "color": "#8f7a68", "unit": "MW",
     "description": "大型燃煤火力发电厂（≥ 1,200 MW）。", "source": "cn_power_plants"},
    {"id": "gas_plant", "name": "燃气电站", "category": "energy", "emoji": "🔥", "icon": "r-gas-plant", "color": "#e07a3c", "unit": "MW",
     "description": "大型天然气联合循环电站（≥ 800 MW）。", "source": "cn_power_plants"},
    {"id": "wind", "name": "风电基地", "category": "energy", "emoji": "💨", "icon": "r-wind", "color": "#8bd4d9", "unit": "MW",
     "description": "大型陆上/海上风电基地（≥ 300 MW）。", "source": "cn_power_plants"},
    {"id": "solar", "name": "光伏基地", "category": "energy", "emoji": "☀️", "icon": "r-solar", "color": "#f5c242", "unit": "MW",
     "description": "大型集中式光伏电站与沙漠戈壁风光基地（≥ 300 MW）。", "source": "cn_power_plants"},
    {"id": "geothermal", "name": "地热电站", "category": "energy", "emoji": "♨️", "icon": "r-geothermal", "color": "#e05b5b", "unit": "MW",
     "description": "地热能发电站（≥ 10 MW，如西藏羊八井）。", "source": "cn_power_plants"},
    {"id": "coal", "name": "煤炭基地", "category": "mineral", "emoji": "🪨", "icon": "r-coal", "color": "#524c48", "unit": "百万吨/年",
     "description": "国家十四大大型煤炭基地与核心矿区。", "source": "cn_power_plants"},
    {"id": "oil", "name": "油田", "category": "energy", "emoji": "🛢️", "icon": "r-oil", "color": "#3d3935", "unit": "万吨/年",
     "description": "主力陆上与海上原油生产基地。", "source": "cn_power_plants"},
    {"id": "gas", "name": "气田与页岩气", "category": "energy", "emoji": "🔵", "icon": "r-gas", "color": "#5b9bd5", "unit": "亿方/年",
     "description": "主力常规天然气与页岩气生产区。", "source": "cn_power_plants"},
    {"id": "iron", "name": "铁矿基地", "category": "mineral", "emoji": "⛓️", "icon": "r-iron", "color": "#9ca6b0", "unit": "百万吨/年",
     "description": "国内重点大型铁矿及钒钛磁铁矿基地。", "source": "cn_power_plants"},
    {"id": "copper", "name": "铜镍矿", "category": "mineral", "emoji": "🟠", "icon": "r-copper", "color": "#d4754a", "unit": "万吨/年",
     "description": "国内大型斑岩型/夕卡岩铜矿及铜镍矿。", "source": "cn_power_plants"},
    {"id": "rare_earth", "name": "稀土与锂盐", "category": "mineral", "emoji": "✨", "icon": "r-lithium", "color": "#9e7fe0", "unit": "万吨/年",
     "description": "战略性稀土、锂矿及盐湖钾锂资源基地。", "source": "cn_power_plants"},
    {"id": "gold", "name": "金矿带", "category": "mineral", "emoji": "🥇", "icon": "r-gold", "color": "#f2cf4c", "unit": "吨/年",
     "description": "主要黄金成矿带核心矿山。", "source": "cn_power_plants"},
]


def _nearest_domestic(grid: HexGrid, owner: list[int], x: float, y: float) -> int:
    ci = grid.cell_at(x, y)
    if ci >= 0 and owner[ci] >= 0:
        return ci
    best = None
    for i, ow in enumerate(owner):
        if ow < 0:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        d = math.hypot(cx - x, cy - y)
        if d <= 120.0 and (best is None or d < best[0]):
            best = (d, i)
    return best[1] if best else -1


def build() -> None:
    w = load_interim("_world")
    boundaries = load_interim("cn_boundaries")
    pp = load_interim("cn_power_plants")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    abbr_by_idx = [p["abbr"] for p in boundaries["provinces"]]

    county_to_city = {c["geoid"]: c["city_adcode"] for c in boundaries["counties"]}
    city_ids = {c["id"] for c in cities_doc}
    city_by_county_idx = [
        county_to_city.get(g) if county_to_city.get(g) in city_ids else None
        for g in w["counties"]
    ]

    type_ids = {t["id"] for t in TYPES}
    raw_items = []
    seen_names: set[str] = set()

    # Curated extras first (keep priority over WRI duplicates)
    for ex in pp["extras"]:
        if ex["type"] not in type_ids:
            continue
        raw_items.append(ex)
        seen_names.add(ex["name"])

    # WRI power plants above threshold, avoiding near-duplicate locations
    for pl in pp["plants"]:
        tid = pl["type"]
        if tid not in THRESHOLDS or pl["value"] < THRESHOLDS[tid]:
            continue
        if pl["name"] in seen_names:
            continue
        raw_items.append({
            "type": tid,
            "name": pl["name"],
            "province": pl.get("province"),
            "lon": pl["lon"],
            "lat": pl["lat"],
            "value": pl["value"],
            "detail": f"{pl.get('owner') or '电厂'} · {round(pl['value']):,} MW ({pl.get('source')})",
        })

    # De-duplicate same-type items in the same cell (keep largest per type+cell for wind/solar/coal_plant)
    items = []
    best_by_cell_type: dict[tuple[int, str], dict] = {}
    for it in raw_items:
        x, y = proj(it["lon"], it["lat"])
        cell = _nearest_domestic(grid, owner, x, y)
        if cell < 0:
            continue
        state = it.get("province") or abbr_by_idx[owner[cell]]
        ci = w["county"][cell]
        cbsa = city_by_county_idx[ci] if ci >= 0 else None
        rec = {
            "type": it["type"],
            "name": it["name"],
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            "value": round(it["value"], 1) if it.get("value") is not None else None,
            "detail": it.get("detail") or "",
            "state": state,
            "cbsa": cbsa,
        }
        key = (cell, it["type"])
        prev = best_by_cell_type.get(key)
        if prev is None or (rec["value"] or 0) > (prev["value"] or 0):
            best_by_cell_type[key] = rec

    items = sorted(best_by_cell_type.values(), key=lambda r: (r["type"], -(r["value"] or 0)))

    # Summary matching check.py rules (oil/gas basins are non-additive → value=None)
    NON_ADDITIVE = {"oil", "gas"}
    nat_sum = {}
    states_sum: dict[str, dict] = {}
    for t in TYPES:
        nat_sum[t["id"]] = {"count": 0, "value": None if t["id"] in NON_ADDITIVE else 0.0, "unit": t["unit"]}
    for it in items:
        t = it["type"]
        v = float(it["value"] or 0)
        nat_sum[t]["count"] += 1
        if t not in NON_ADDITIVE:
            nat_sum[t]["value"] += v
        st = it["state"]
        if st:
            sdict = states_sum.setdefault(st, {})
            if t not in sdict:
                unit = next(x["unit"] for x in TYPES if x["id"] == t)
                sdict[t] = {"count": 0, "value": None if t in NON_ADDITIVE else 0.0, "unit": unit}
            sdict[t]["count"] += 1
            if t not in NON_ADDITIVE:
                sdict[t]["value"] += v

    for t in TYPES:
        if nat_sum[t["id"]]["value"] is not None:
            nat_sum[t["id"]]["value"] = round(nat_sum[t["id"]]["value"], 1)
    for st in states_sum.values():
        for tid, rec in st.items():
            if rec["value"] is not None:
                rec["value"] = round(rec["value"], 1)

    write_web(
        "resources.json",
        {
            "types": TYPES,
            "items": items,
            "summary": {
                "note": "仅汇总达到地图显示门槛的重点电站与矿产基地，非全口径全国资源总量。",
                "national": nat_sum,
                "states": states_sum,
            },
        },
    )
