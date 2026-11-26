"""China domestic trade & freight corridors routed along infrastructure hex links."""

from __future__ import annotations

import heapq
import json
import math

from ...core import paths
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_census", "cn_trade_src", "cities.json", "infrastructure.json"]
PRODUCES = ["trade.json"]

MODES = [
    {"id": "truck", "name": "公路货运"},
    {"id": "rail", "name": "铁路货运"},
    {"id": "water", "name": "水运航运"},
    {"id": "air", "name": "航空货运"},
    {"id": "multiple", "name": "多式联运"},
    {"id": "pipeline", "name": "管道运输"},
    {"id": "other", "name": "其他"},
]


def _shortest_path(grid: HexGrid, owner: list[int], adj: dict[int, list[tuple[int, float]]], start: int, goal: int) -> list[int]:
    if start == goal:
        return [start]
    gx, gy = grid.center(*grid.col_row(goal))
    pq = [(0.0, 0.0, start)]
    best = {start: 0.0}
    parent: dict[int, int] = {}
    while pq:
        _, g, u = heapq.heappop(pq)
        if u == goal:
            path = [u]
            while u in parent:
                u = parent[u]
                path.append(u)
            return list(reversed(path))
        if g > best.get(u, math.inf):
            continue
        # Local infrastructure links + fallback neighbour walk
        nbrs = dict(adj.get(u, ()))
        for v in grid.neighbours(u):
            if v in nbrs:
                cost = nbrs[v]
            elif owner[v] >= 0:
                cost = 3.5
            else:
                cost = 6.0  # coastal/maritime hop (Taiwan/Hainan/coastal)
            ng = g + cost
            if ng < best.get(v, math.inf):
                best[v] = ng
                parent[v] = u
                vx, vy = grid.center(*grid.col_row(v))
                h = math.hypot(gx - vx, gy - vy) / (grid.radius * 1.732)
                heapq.heappush(pq, (ng + h, ng, v))
    return [start, goal]


def build() -> None:
    w = load_interim("_world")
    census = load_interim("cn_census")
    tr_src = load_interim("cn_trade_src")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    infra_doc = json.loads((paths.WEB_DATA / "infrastructure.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    owner = w["owner"]

    # Build transport link graph from infrastructure.json
    adj: dict[int, list[tuple[int, float]]] = {}
    for a, b, cls, _ in infra_doc["roads"]:
        cost = 1.0 if cls == 0 else 1.4
        adj.setdefault(a, []).append((b, cost))
        adj.setdefault(b, []).append((a, cost))
    for a, b, tier in infra_doc["rail"]:
        cost = 1.2 if tier == 0 else 1.6
        adj.setdefault(a, []).append((b, cost))
        adj.setdefault(b, []).append((a, cost))

    # 34 Provincial domestic economic zones
    cities_by_prov: dict[str, list[dict]] = {}
    for c in cities_doc:
        cities_by_prov.setdefault(c["states"][0], []).append(c)

    zones_by_fips: dict[str, dict] = {}
    zones = []
    for p in census["provinces"]:
        fips = p["fips"]
        abbr = p["abbr"]
        clist = sorted(cities_by_prov.get(abbr, []), key=lambda c: -c["population"])
        anchor_city = clist[0] if clist else None
        if anchor_city:
            anchor = {"cell": anchor_city["cell"], "x": anchor_city["x"], "y": anchor_city["y"], "city": anchor_city["id"]}
        else:
            anchor = None
        z = {
            "id": fips,
            "faf": [fips],
            "name": p["name"],
            "short": p["short_name"],
            "kind": "metro",
            "states": [abbr],
            "cities": [c["id"] for c in clist],
            "counties": sum(len(c["counties"]) for c in clist),
            "anchor": anchor,
            "partners": [],
            "totals_musd": {
                "within": round(float(p["gdp_2024_yi"]) * 120),
                "other_zones": round(float(p["freight_mt"]) * 85),
                "import": round(float(p["gdp_2024_yi"]) * 18),
                "export": round(float(p["gdp_2024_yi"]) * 22),
            },
        }
        zones.append(z)
        zones_by_fips[fips] = z

    commodities: dict[str, str] = {}
    routes = []
    for rk, cor in enumerate(sorted(tr_src["corridors"], key=lambda r: -float(r["value_yi"])), 1):
        za, zb = zones_by_fips[cor["a"]], zones_by_fips[cor["b"]]
        if not (za["anchor"] and zb["anchor"]):
            continue
        val_m = round(float(cor["value_yi"]) * 100.0, 1)  # 亿元 -> 百万元 (million CNY)
        tons_k = round(float(cor["tons_w"]) * 10.0, 1)   # 万吨 -> 千吨
        sh_t, sh_r, sh_w, sh_a = (
            float(cor["truck_share"]), float(cor["rail_share"]), float(cor["water_share"]), float(cor["air_share"])
        )
        modes_dict = {"truck": sh_t, "rail": sh_r, "water": sh_w, "air": sh_a, "multiple": 0.0, "pipeline": 0.0, "other": 0.0}
        top_mode = max(modes_dict, key=lambda k: modes_dict[k])
        cid = f"c{rk}"
        commodities[cid] = cor["commodity"]

        ca, cb = za["anchor"]["cell"], zb["anchor"]["cell"]
        dist_km = round(math.hypot(za["anchor"]["x"] - zb["anchor"]["x"], za["anchor"]["y"] - zb["anchor"]["y"]))
        tmiles_m = round(tons_k * max(100, dist_km) / 1000.0, 1)
        path = _shortest_path(grid, owner, adj, ca, cb)

        routes.append({
            "a": cor["a"], "b": cor["b"], "rank": rk,
            "value_musd": val_m, "tons_k": tons_k, "tmiles_m": tmiles_m,
            "modes": modes_dict, "top_mode": top_mode, "top_commodity": cid,
            "dist_km": dist_km, "path": path, "note": cor["note"],
        })
        za["partners"].append([cor["b"], val_m, top_mode])
        zb["partners"].append([cor["a"], val_m, top_mode])

    for z in zones:
        z["partners"] = sorted(z["partners"], key=lambda x: -x[1])[:5]

    tot_dom = sum(z["totals_musd"]["other_zones"] + z["totals_musd"]["within"] for z in zones)
    tot_imp = sum(z["totals_musd"]["import"] for z in zones)
    tot_exp = sum(z["totals_musd"]["export"] for z in zones)

    write_web(
        "trade.json",
        {
            "version": 1,
            "vintage": "2024 国家统计局分省货运与重点交通走廊估算",
            "year": 2024,
            "sources": ["cn_trade_src", "cn_census"],
            "rule": "选取全国 40 条省际大宗能源、制造业与集装箱核心货运走廊（基于各省货运总量与干线通道估算）。",
            "path_note": "起讫点沿高速公路、主干铁路及沿海航道六边形网络寻径绘制，用于示意主要省际物资通道。",
            "units": {"value_musd": "百万元人民币", "tons_k": "千吨", "tmiles_m": "百万吨公里"},
            "modes": MODES,
            "commodities": commodities,
            "national_musd": {"domestic": round(tot_dom, 1), "import": round(tot_imp, 1), "export": round(tot_exp, 1)},
            "zones": sorted(zones, key=lambda z: z["id"]),
            "routes": routes,
        },
    )
