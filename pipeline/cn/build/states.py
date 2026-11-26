"""China provincial-level summary (34 units: 23 provinces, 5 autonomous regions, 4 municipalities, 2 SARs)."""

from __future__ import annotations

import math

from ...core import paths
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web
from .yields import YIELDS, build_economy

REQUIRES = ["_world", "cn_census", "resources.json"]
PRODUCES = ["states.json"]

ENERGY_NOTE = "仅统计 resources.json 中达到门槛并标绘在地图上的大型电站装机容量（非省级全口径电源装机）。"


def _label_anchor(grid: HexGrid, cells: list[int], name: str) -> dict | None:
    if not cells:
        return None
    pts = [grid.center(*grid.col_row(c)) for c in cells]
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    syy = sum((y - my) ** 2 for _, y in pts)
    sxy = sum((x - mx) * (y - my) for x, y in pts)
    angle = 0.5 * math.atan2(2 * sxy, sxx - syy)
    if angle > math.pi / 2:
        angle -= math.pi
    elif angle < -math.pi / 2:
        angle += math.pi
    # Keep labels readable (mostly horizontal)
    if abs(math.degrees(angle)) > 55:
        angle = 0.0
    ca, sa = math.cos(angle), math.sin(angle)
    proj_u = [(x - mx) * ca + (y - my) * sa for x, y in pts]
    span = (max(proj_u) - min(proj_u)) + 2 * grid.radius
    size = max(16.0, min(95.0, span * 0.55 / max(len(name), 2)))
    return {
        "x": round(mx, 1),
        "y": round(my, 1),
        "angle": round(math.degrees(angle), 1),
        "size": round(size, 1),
    }


def build() -> None:
    import json

    w = load_interim("_world")
    census = load_interim("cn_census")
    grid = HexGrid(**w["grid"])
    owner = w["owner"]
    cover = w["cover"]
    pct = w["pct"]

    prov_by_fips = {r["fips"]: r for r in census["provinces"]}
    res_path = paths.WEB_DATA / "resources.json"
    res_doc = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else None

    mw_types = [t["id"] for t in res_doc["types"] if t.get("unit") == "MW"] if res_doc else []
    res_items = res_doc["items"] if res_doc else []

    cells_by_state: list[list[int]] = [[] for _ in w["states"]]
    for i, ow in enumerate(owner):
        if ow >= 0:
            cells_by_state[ow].append(i)

    states = []
    for idx, fips in enumerate(w["states"]):
        p = prov_by_fips[fips]
        pg = float(p["gdp_2024_yi"])
        econ = build_economy(
            pop=int(p["pop_2024"]),
            pop_2020=int(p["pop_2020"]),
            gdp_yi=pg,
            p_share=float(p["gdp_p_yi"]) / pg,
            s_share=float(p["gdp_s_yi"]) / pg,
            t_share=float(p["gdp_t_yi"]) / pg,
            income_cny=float(p["income_2024"]),
            housing_sqm=float(p["housing_sqm"]),
            unemp=float(p["unemployment"]),
            prov=p,
            emp_total=round(float(p["emp_total_w"]) * 1e4),
            rent_month=float(p["rent_month"]),
        )
        scells = cells_by_state[idx]
        cov_cells = [c for c in scells if cover[c] > 0]
        land = (
            {k: round(sum(pct[k][c] for c in cov_cells) / (100.0 * len(cov_cells)), 4) for k in pct}
            if cov_cells
            else None
        )

        if res_doc is not None:
            by_type = {t: 0.0 for t in mw_types}
            sites = {t: 0 for t in mw_types}
            for it in res_items:
                if it.get("state") == p["abbr"] and it["type"] in by_type:
                    by_type[it["type"]] += float(it.get("value") or 0)
                    sites[it["type"]] += 1
            by_type = {t: round(v) for t, v in by_type.items()}
            energy = {
                "unit": "MW",
                "total": sum(by_type.values()),
                "by_type": by_type,
                "sites": sites,
                "note": ENERGY_NOTE,
            }
        else:
            energy = None

        states.append({
            "fips": fips,
            "abbr": p["abbr"],
            "name": p["name"],
            **econ,
            "label": _label_anchor(grid, scells, p["short_name"]),
            "land": land,
            "energy": energy,
            "ranks": {},
        })

    # Ranks 1..N per yield
    for y in YIELDS:
        k = y["key"]
        order = sorted(
            [(s["yields"][k], i) for i, s in enumerate(states) if s["yields"].get(k) is not None],
            key=lambda t: -t[0],
        )
        for rk, (_, idx) in enumerate(order, 1):
            states[idx]["ranks"][k] = rk

    write_web("states.json", states)
