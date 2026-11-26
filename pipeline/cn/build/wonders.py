"""China wonders: National Parks, UNESCO World Heritage Sites, Double First-Class universities, and landmarks."""

from __future__ import annotations

import json
import math

from ...core import paths
from ...core.geo import MapProjection
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_boundaries", "cn_wonders_src", "cities.json"]
PRODUCES = ["wonders.json"]

RULES = [
    {"id": "national_park", "kind": "natural", "kinds": ["natural", "recreation", "coastal", "monument"], "year": 2024,
     "text": "首批 5 座国家公园及 10 处联合国教科文组织自然与双遗产圣地。"},
    {"id": "park_unit", "kind": "natural", "kinds": ["natural", "recreation", "coastal", "monument"], "year": 2024,
     "text": "全国 10 处代表性世界文化遗产与 5A 级人文名胜。"},
    {"id": "research_university", "kind": "university", "year": 2024,
     "text": "全国经费预算与科研实力居前列的 20 所双一流及港澳台顶尖研究型大学。"},
    {"id": "landmark", "kind": "landmark", "curated": True,
     "text": "精选 12 处中华文明标志性历史古迹与当代超级工程奇观。"},
]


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
    src = load_interim("cn_wonders_src")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    abbr_by_idx = [p["abbr"] for p in boundaries["provinces"]]
    geoids = w["counties"]
    county_to_city = {c["geoid"]: c["city_adcode"] for c in boundaries["counties"]}
    city_ids = {c["id"] for c in cities_doc}

    def place(lon: float, lat: float, st_hint: str | None = None):
        x, y = proj(lon, lat)
        cell = _snap_cell(grid, owner, x, y)
        if cell < 0:
            return None
        ci = w["county"][cell]
        gid = geoids[ci] if ci >= 0 else None
        cbsa = county_to_city.get(gid) if gid else None
        st = st_hint or abbr_by_idx[owner[cell]]
        return round(x, 1), round(y, 1), cell, gid, (cbsa if cbsa in city_ids else None), st

    wonders = []
    used_coords: list[tuple[float, float]] = []

    def too_close(lon: float, lat: float, min_deg: float = 0.25) -> bool:
        return any(math.hypot(lon - lo, lat - la) < min_deg for lo, la in used_coords)

    # 1. National Parks (5) + top 10 UNESCO Natural / Mixed sites
    np_extras = [e for e in src["extras"] if e["category"] == "national_park"]
    for idx, e in enumerate(np_extras, 1):
        lon, lat = float(e["lon"]), float(e["lat"])
        pl = place(lon, lat, e["province"])
        if not pl:
            continue
        used_coords.append((lon, lat))
        x, y, cell, gid, cbsa, st = pl
        cells = [cell] + [n for n in grid.neighbours(cell) if owner[n] >= 0][:3]
        wonders.append({
            "id": e["id"], "name": e["name"], "short": e["short_name"], "kind": "natural",
            "rule": "national_park", "rank": idx,
            "metrics": {"area_km2": float(e["metric1"]), "year": int(e["metric2"]), "unit_type": "国家公园", "detail": e["detail"]},
            "x": x, "y": y, "cell": cell, "cells": sorted(set(cells)),
            "county": gid, "cbsa": cbsa, "state": st, "curated": True,
        })

    nat_unesco = [u for u in src["unesco"] if u["category"] in ("Natural", "Mixed") and not too_close(u["lon"], u["lat"], 0.4)]
    for u in nat_unesco[:10]:
        pl = place(u["lon"], u["lat"])
        if not pl:
            continue
        used_coords.append((u["lon"], u["lat"]))
        x, y, cell, gid, cbsa, st = pl
        nm = u["name"].split("（")[0]
        wonders.append({
            "id": u["id"], "name": u["name"], "short": nm[:12], "kind": "natural",
            "rule": "national_park", "rank": sum(1 for w_ in wonders if w_["rule"] == "national_park") + 1,
            "metrics": {"year": u["year"], "unit_type": f"世界{u['category']}遗产", "detail": u["desc"][:140]},
            "x": x, "y": y, "cell": cell, "cells": [cell],
            "county": gid, "cbsa": cbsa, "state": st, "curated": False,
        })

    # 2. Park units: 10 Cultural UNESCO sites (distinct from curated landmarks below)
    landmarks = [e for e in src["extras"] if e["category"] == "landmark"]
    lm_coords = [(float(e["lon"]), float(e["lat"])) for e in landmarks]
    cult_unesco = [
        u for u in src["unesco"]
        if u["category"] == "Cultural"
        and not too_close(u["lon"], u["lat"], 0.5)
        and all(math.hypot(u["lon"] - lo, u["lat"] - la) >= 0.4 for lo, la in lm_coords)
    ]
    for rk, u in enumerate(cult_unesco[:10], 1):
        pl = place(u["lon"], u["lat"])
        if not pl:
            continue
        used_coords.append((u["lon"], u["lat"]))
        x, y, cell, gid, cbsa, st = pl
        nm = u["name"].split("（")[0]
        wonders.append({
            "id": u["id"], "name": u["name"], "short": nm[:12], "kind": "monument",
            "rule": "park_unit", "rank": rk,
            "metrics": {"year": u["year"], "unit_type": "世界文化遗产", "detail": u["desc"][:140]},
            "x": x, "y": y, "cell": cell, "cells": [cell],
            "county": gid, "cbsa": cbsa, "state": st, "curated": False,
        })

    # 3. Top 20 research universities
    unis = [e for e in src["extras"] if e["category"] == "university"]
    for rk, e in enumerate(unis[:20], 1):
        pl = place(float(e["lon"]), float(e["lat"]), e["province"])
        if not pl:
            continue
        x, y, cell, gid, cbsa, st = pl
        wonders.append({
            "id": e["id"], "name": e["name"], "short": e["short_name"], "kind": "university",
            "rule": "research_university", "rank": rk,
            "metrics": {"rd_usd": float(e["metric1"]), "year": 2024, "enrollment": int(e["metric2"]), "r1": True, "detail": e["detail"]},
            "x": x, "y": y, "cell": cell, "cells": None,
            "county": gid, "cbsa": cbsa, "state": st, "curated": True,
        })

    # 4. 12 Curated iconic landmarks & engineering wonders
    for rk, e in enumerate(landmarks, 1):
        pl = place(float(e["lon"]), float(e["lat"]), e["province"])
        if not pl:
            continue
        x, y, cell, gid, cbsa, st = pl
        wonders.append({
            "id": e["id"], "name": e["name"], "short": e["short_name"], "kind": "landmark",
            "rule": "landmark", "rank": rk,
            "metrics": {"designated": int(e["metric1"]), "detail": e["detail"]},
            "x": x, "y": y, "cell": cell, "cells": None,
            "county": gid, "cbsa": cbsa, "state": st, "curated": True,
        })

    write_web(
        "wonders.json",
        {
            "version": 1,
            "vintage": {
                "parks": "国家林草局首批国家公园 (2021) + UNESCO 世界遗产 (2025)",
                "universities": "教育部双一流高校 2024 预算统计",
                "landmarks": "全国重点文物保护单位与超级工程精选",
            },
            "sources": ["cn_wonders_src"],
            "rules": RULES,
            "national": {"park_visits": 59, "park_visits_year": 2025, "r1_universities": 147},
            "wonders": wonders,
        },
    )
