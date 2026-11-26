"""China cities (345 prefecture-level cities + municipalities + HK/MO/TW) and nation.json."""

from __future__ import annotations

import math

from ...core.geo import MapProjection
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web
from .yields import GDP_INDUSTRIES, INDUSTRY_LABELS, YIELDS, build_economy

REQUIRES = ["_world", "cn_boundaries", "cn_census"]
PRODUCES = ["cities.json", "nation.json"]

CAPITAL_ID = "110000"
PEERS = 5
RANK_KEYS = ["population", "gdp", "gdp_per_capita", "growth"] + [y["key"] for y in YIELDS]


def ring_search(grid: HexGrid, start: int, max_rings: int):
    seen = {start}
    frontier = [start]
    yield 0, start
    for ring in range(1, max_rings + 1):
        nxt = []
        for c in frontier:
            for n in grid.neighbours(c):
                if n not in seen:
                    seen.add(n)
                    nxt.append(n)
                    yield ring, n
        frontier = nxt


def nearest_land(grid: HexGrid, owner: list[int], cell: int, x: float, y: float, state: int, max_rings: int = 8) -> int:
    found_ring = None
    best = None
    for ring, c in ring_search(grid, cell, max_rings):
        if found_ring is not None and ring > found_ring + 1:
            break
        if owner[c] < 0:
            continue
        found_ring = ring if found_ring is None else found_ring
        cx, cy = grid.center(*grid.col_row(c))
        score = (owner[c] != state, math.hypot(cx - x, cy - y))
        if best is None or score < best[0]:
            best = (score, c)
    return best[1] if best else -1


def free_cell(grid: HexGrid, owner: list[int], taken: set[int], cell: int, x: float, y: float, state: int, max_rings: int = 3) -> int | None:
    best = None
    for _, c in ring_search(grid, cell, max_rings):
        if owner[c] < 0 or c in taken:
            continue
        cx, cy = grid.center(*grid.col_row(c))
        score = (owner[c] != state, math.hypot(cx - x, cy - y))
        if best is None or score < best[0]:
            best = (score, c)
    return best[1] if best else None


def _add_ranks(cities: list[dict]) -> None:
    def val(c: dict, k: str):
        if k == "gdp_per_capita":
            return c["gdp"] / c["population"] if c.get("gdp") and c.get("population") else None
        return c.get(k) if k in ("population", "gdp", "growth") else c["yields"].get(k)

    for c in cities:
        c["ranks"] = {}
    for k in RANK_KEYS:
        ranked = sorted(
            [(val(c, k), c["population"], i) for i, c in enumerate(cities) if val(c, k) is not None],
            key=lambda t: (-t[0], -t[1], t[2]),
        )
        pos = {idx: rk for rk, (_, _, idx) in enumerate(ranked, 1)}
        for i, c in enumerate(cities):
            c["ranks"][k] = pos.get(i)

    pops = [c["population"] for c in cities]
    ids = [c["id"] for c in cities]
    for i, c in enumerate(cities):
        p = pops[i]
        near = sorted(
            (abs(math.log(p / pops[j])), abs(p - pops[j]), ids[j])
            for j in range(len(cities))
            if j != i
        )
        c["peers"] = [cid for _, _, cid in near[:PEERS]]


def build() -> None:
    w = load_interim("_world")
    boundaries = load_interim("cn_boundaries")
    census = load_interim("cn_census")

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    state_idx_by_fips = {f: i for i, f in enumerate(w["states"])}
    prov_by_fips = {r["fips"]: r for r in census["provinces"]}

    # Map county geoid -> city_adcode, and build county sample footprints
    county_to_city = {c["geoid"]: c["city_adcode"] for c in boundaries["counties"]}
    city_counties: dict[str, list[str]] = {}
    for c in boundaries["counties"]:
        city_counties.setdefault(c["city_adcode"], []).append(c["geoid"])

    by_county_idx = [county_to_city.get(g) for g in w["counties"]]
    footprints: dict[str, set[int]] = {}
    for cell, samples in enumerate(w["county_samples"]):
        if not samples or owner[cell] < 0:
            continue
        votes: dict[str, int] = {}
        for k in samples:
            cid = by_county_idx[k] if k >= 0 else None
            if cid:
                votes[cid] = votes.get(cid, 0) + 1
        for cid, n in votes.items():
            if n >= 4:
                footprints.setdefault(cid, set()).add(cell)

    # Pre-sort prefectures by population descending for greedy unique banner cell placement
    prefs = sorted(census["prefectures"], key=lambda r: -int(r["pop_2024"]))
    taken: set[int] = set()
    cities: list[dict] = []

    for r in prefs:
        cid = r["adcode"]
        fips = r["province_fips"]
        prov = prov_by_fips[fips]
        s_idx = state_idx_by_fips[fips]
        lon, lat = float(r["lon"]), float(r["lat"])
        x, y = proj(lon, lat)
        raw_cell = grid.cell_at(x, y)
        if raw_cell < 0:
            # Clamp slightly into grid before nearest_land
            col = max(0, min(grid.cols - 1, round(x / (math.sqrt(3) * grid.radius))))
            row = max(0, min(grid.rows - 1, round(y / (1.5 * grid.radius))))
            raw_cell = grid.index(col, row)
        land_cell = raw_cell if owner[raw_cell] >= 0 else nearest_land(grid, owner, raw_cell, x, y, s_idx)
        cell = free_cell(grid, owner, taken, land_cell, x, y, s_idx)
        if cell is None:
            cell = land_cell
        taken.add(cell)

        pop24 = int(r["pop_2024"])
        pop20 = int(r["pop_2020"])
        econ = build_economy(
            pop=pop24,
            pop_2020=pop20,
            gdp_yi=float(r["gdp_2024_yi"]),
            p_share=float(r["gdp_p_pct"]),
            s_share=float(r["gdp_s_pct"]),
            t_share=float(r["gdp_t_pct"]),
            income_cny=float(r["income_2024"]),
            housing_sqm=float(r["housing_sqm"]),
            unemp=float(prov["unemployment"]),
            prov=prov,
            tags=r.get("cluster_tags") or "",
        )

        # Interpolate 2020..2024 yearly population series
        pop_series = {}
        for k, yr in enumerate(range(2020, 2025)):
            t = k / 4.0
            pop_series[str(yr)] = round(pop20 + (pop24 - pop20) * t)

        fp = set(footprints.get(cid, ()))
        fp.add(cell)
        c_list = sorted(city_counties.get(cid) or ([r["province_fips"] + "0000"] if fips == "71" else []))

        cities.append({
            "id": cid,
            "name": r["name"],
            "full": r["full"],
            "states": [r["province_abbr"]],
            "metro": r["tier"] in ("mega", "major"),
            "capital": cid == CAPITAL_ID,
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            **econ,
            "counties": c_list,
            "footprint": sorted(fp),
            "pop_series": pop_series,
        })

    # Assign Taiwan province land cells across its 6 major cities by proximity
    tw_idx = state_idx_by_fips.get("71")
    tw_cities = [c for c in cities if c["states"] == ["台"]]
    if tw_idx is not None and tw_cities:
        for cell_i, ow in enumerate(owner):
            if ow != tw_idx:
                continue
            cx, cy = grid.center(*grid.col_row(cell_i))
            nearest = min(tw_cities, key=lambda c: math.hypot(c["x"] - cx, c["y"] - cy))
            if cell_i not in nearest["footprint"]:
                nearest["footprint"].append(cell_i)
        for c in tw_cities:
            c["footprint"].sort()

    cities.sort(key=lambda c: -c["population"])
    _add_ranks(cities)
    write_web("cities.json", cities)

    # National totals summed cleanly over the 34 provincial units (mainland + HK/MO/TW)
    provs = census["provinces"]
    nat_pop24 = sum(int(p["pop_2024"]) for p in provs)
    nat_pop20 = sum(int(p["pop_2020"]) for p in provs)
    nat_gdp_yi = sum(float(p["gdp_2024_yi"]) for p in provs)
    nat_p_yi = sum(float(p["gdp_p_yi"]) for p in provs)
    nat_s_yi = sum(float(p["gdp_s_yi"]) for p in provs)
    nat_t_yi = sum(float(p["gdp_t_yi"]) for p in provs)
    nat_emp = round(sum(float(p["emp_total_w"]) * 1e4 for p in provs))
    nat_inc = sum(float(p["income_2024"]) * int(p["pop_2024"]) for p in provs) / nat_pop24
    nat_hsg = sum(float(p["housing_sqm"]) * int(p["pop_2024"]) for p in provs) / nat_pop24
    nat_rent = sum(float(p["rent_month"]) * int(p["pop_2024"]) for p in provs) / nat_pop24
    nat_unemp = sum(float(p["unemployment"]) * int(p["pop_2024"]) for p in provs) / nat_pop24

    # Aggregate jobs & GDP by industry across provinces
    nat_jobs = {k: 0 for k in INDUSTRY_LABELS}
    nat_gdp_ind = {k: 0 for k in GDP_INDUSTRIES}
    for p in provs:
        pg = float(p["gdp_2024_yi"])
        pe = build_economy(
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
        for k, v in pe["jobs"].items():
            nat_jobs[k] += v
        for k, v in pe["gdp_by_industry"].items():
            nat_gdp_ind[k] += v

    nat_gdp_cny = round(nat_gdp_yi * 1e8)
    nat_yields = {
        y["key"]: (nat_gdp_cny if y["key"] == "gold" else sum(nat_jobs[k] for k in y["industries"]))
        for y in YIELDS
    }
    nation_obj = {
        "population": nat_pop24,
        "employed": nat_emp,
        "yields": nat_yields,
        "jobs": nat_jobs,
        "median_income": round(nat_inc),
        "median_rent": round(nat_rent),
        "home_value": round(nat_hsg * 90.0),
        "unemployment": round(nat_unemp, 4),
        "rent_burden": round((nat_rent * 12.0) / nat_inc, 4),
        "gdp": nat_gdp_cny,
        "gdp_year": 2024,
        "gdp_by_industry": nat_gdp_ind,
        "growth": round(nat_pop24 / nat_pop20 - 1.0, 4),
        "growth_years": [2020, 2024],
    }

    write_web(
        "nation.json",
        {
            "vintage": "2024 统计公报 + 七普",
            "year": 2024,
            "gdp_vintage": "国家统计局及港澳台 2024 公报",
            "nation": nation_obj,
            "yields": YIELDS,
            "industries": INDUSTRY_LABELS,
            "gdp_industries": GDP_INDUSTRIES,
        },
    )
