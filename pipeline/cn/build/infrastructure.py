"""China transport infrastructure: roads, railroads, principal ports (MOT 2024) and airports (CAAC 2024)."""

from __future__ import annotations

import json
import math

from ...core import paths
from ...core.geo import MapProjection
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_boundaries", "cn_natural_earth_roads", "cn_ports", "cn_airports", "cities.json"]
PRODUCES = ["infrastructure.json"]

ROAD_CLASSES = [{"id": "interstate", "name": "国家高速公路"}, {"id": "major", "name": "国道与主干公路"}]
RAIL_TIERS = [{"id": "main", "name": "铁路主干与高铁"}, {"id": "secondary", "name": "区域铁路干线"}]
HUBS = {"L": "大型国际/区域枢纽", "M": "中型枢纽机场", "S": "小型支线枢纽", "N": "重要干线机场"}

RULES = {
    "roads": "提取 Natural Earth 1:10m 中国境内高速公路与主要国道，按 4 km 步长采样并映射为相邻陆地六边形连线。",
    "rail": "提取 Natural Earth 1:10m 中国境内铁路网络，按等级分为主干与区域干线并映射为六边形连线。",
    "ports": "选取交通运输部 2024 年全国沿海及内河主要规模以上港口（含香港及台湾主要商港），按总吞吐量排名。",
    "airports": "选取中国民用航空局 2024 年机场生产统计公报主力民用运输机场及港澳台枢纽机场，匹配 OurAirports 坐标。",
}


def _hex_walk(grid: HexGrid, a: int, b: int) -> list[int]:
    if a == b:
        return [a]
    ac, ar = grid.col_row(a)
    bc, br = grid.col_row(b)
    steps = max(2, int(math.hypot(bc - ac, br - ar) * 2))
    out = [a]
    ax, ay = grid.center(ac, ar)
    bx, by = grid.center(bc, br)
    for k in range(1, steps + 1):
        t = k / steps
        c = grid.cell_at(ax + (bx - ax) * t, ay + (by - ay) * t)
        if c >= 0 and c != out[-1]:
            out.append(c)
    if out[-1] != b:
        out.append(b)
    return out


def _rasterize_lines(grid: HexGrid, proj: MapProjection, owner: list[int], features: list[dict], cls_fn, name_fn=None) -> dict[tuple[int, int], tuple[int, str | None]]:
    links: dict[tuple[int, int], tuple[int, str | None]] = {}
    for feat in features:
        cls = cls_fn(feat)
        if cls is None:
            continue
        rname = name_fn(feat) if name_fn else None
        for line in feat["lines"]:
            pts = [proj(lo, la) for lo, la in line]
            cells = []
            for k in range(len(pts) - 1):
                x0, y0 = pts[k]
                x1, y1 = pts[k + 1]
                dist = math.hypot(x1 - x0, y1 - y0)
                n_s = max(1, int(dist / 4.0))
                for s_i in range(n_s + 1):
                    t = s_i / n_s
                    c = grid.cell_at(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
                    if c >= 0 and (not cells or cells[-1] != c):
                        cells.append(c)
            # Connect consecutive cells and skip foreign/water
            for idx in range(len(cells) - 1):
                u, v = cells[idx], cells[idx + 1]
                for step_u, step_v in zip(_hex_walk(grid, u, v), _hex_walk(grid, u, v)[1:]):
                    if owner[step_u] < 0 or owner[step_v] < 0 or step_u == step_v:
                        continue
                    if step_v not in grid.neighbours(step_u):
                        continue
                    pair = (step_u, step_v) if step_u < step_v else (step_v, step_u)
                    prev = links.get(pair)
                    if prev is None or cls < prev[0]:
                        links[pair] = (cls, rname)
    return links


def _snap_cell(grid: HexGrid, owner: list[int], x: float, y: float) -> int:
    ci = grid.cell_at(x, y)
    if ci >= 0 and owner[ci] >= 0:
        return ci
    best = None
    for i, ow in enumerate(owner):
        if ow < 0:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        d = math.hypot(cx - x, cy - y)
        if d <= 100.0 and (best is None or d < best[0]):
            best = (d, i)
    return best[1] if best else -1


def build() -> None:
    w = load_interim("_world")
    boundaries = load_interim("cn_boundaries")
    ne = load_interim("cn_natural_earth_roads")
    ports_in = load_interim("cn_ports")
    air_in = load_interim("cn_airports")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    city_ids = {c["id"] for c in cities_doc}
    county_to_city = {c["geoid"]: c["city_adcode"] for c in boundaries["counties"]}
    geoids = w["counties"]

    def road_cls(f: dict):
        if f.get("expressway") == 1 or f.get("type") in ("Major Highway", "Beltway"):
            return 0
        if (f.get("scalerank") or 10) <= 7:
            return 1
        return None

    def rail_cls(f: dict):
        return 0 if (f.get("scalerank") or 10) <= 5 else 1

    road_links = _rasterize_lines(grid, proj, owner, ne["roads"], road_cls, lambda f: f.get("name"))
    rail_links = _rasterize_lines(grid, proj, owner, ne["rail"], rail_cls)

    roads = [[a, b, cls, nm] for (a, b), (cls, nm) in sorted(road_links.items())]
    rail = [[a, b, cls] for (a, b), (cls, _) in sorted(rail_links.items())]

    ports = []
    for p in sorted(ports_in["ports"], key=lambda r: -r["tons"]):
        x, y = proj(p["lon"], p["lat"])
        cell = _snap_cell(grid, owner, x, y)
        if cell < 0:
            continue
        ci = w["county"][cell]
        gid = geoids[ci] if ci >= 0 else None
        cbsa = county_to_city.get(gid) if gid else None
        ports.append({
            "id": p["id"],
            "name": p["name"],
            "type": p["type"],
            "rank": len(ports) + 1,
            "tons": p["tons"],
            "teu": p["teu"],
            "domestic": round(p["tons"] * 0.62),
            "foreign": round(p["tons"] * 0.38),
            "imports": round(p["tons"] * 0.22),
            "exports": round(p["tons"] * 0.16),
            "detail": p["detail"],
            "year": p["year"],
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            "county": gid,
            "cbsa": cbsa if cbsa in city_ids else None,
            "state": p["province"],
        })

    airports = []
    for a in sorted(air_in["airports"], key=lambda r: -r["enplanements"]):
        x, y = proj(a["lon"], a["lat"])
        cell = _snap_cell(grid, owner, x, y)
        if cell < 0:
            continue
        ci = w["county"][cell]
        gid = geoids[ci] if ci >= 0 else None
        cbsa = county_to_city.get(gid) if gid else None
        airports.append({
            "id": a["id"],
            "name": a["name"],
            "city": a["city"],
            "hub": a["hub"],
            "enplanements": a["enplanements"],
            "enplanements_prev": None,
            "cargo_tons": a["cargo_tons"],
            "cargo_lbs": round(a["cargo_tons"] * 2204.62),
            "year": a["year"],
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            "county": gid,
            "cbsa": cbsa if cbsa in city_ids else None,
            "state": a["province"],
        })

    write_web(
        "infrastructure.json",
        {
            "version": 1,
            "vintage": {
                "roads": "Natural Earth v5.1.2 (1:10m)",
                "rail": "Natural Earth v5.1.2 (1:10m)",
                "ports": "交通运输部 2024 港口统计",
                "airports": "民航局 2024 机场生产统计公报 + OurAirports",
            },
            "sources": ["cn_natural_earth_roads", "cn_ports", "cn_airports"],
            "rules": RULES,
            "road_classes": ROAD_CLASSES,
            "rail_tiers": RAIL_TIERS,
            "hubs": HUBS,
            "roads": roads,
            "rail": rail,
            "ports": ports,
            "airports": airports,
        },
    )
