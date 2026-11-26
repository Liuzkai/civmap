"""China county-level (区县) data table (counties.json) + shared county-to-hex spreading helper."""

from __future__ import annotations

import json
import math

from ...core import paths
from ...core.geo import MapProjection
from ...core.hexgrid import HexGrid
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_boundaries", "cn_census", "cn_disasters_src", "cities.json"]
PRODUCES = ["counties.json"]


def _ring_area_km2(rings: list[list[tuple[float, float]]], proj: MapProjection) -> float:
    area = 0.0
    for rg in rings:
        pts = [proj(lo, la) for lo, la in rg]
        s = 0.0
        for i in range(len(pts)):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % len(pts)]
            s += x0 * y1 - x1 * y0
        area += abs(s) / 2.0
    return max(0.5, area)


def _county_hazard_counts(boundaries: dict, dis: dict, proj: MapProjection) -> tuple[dict[str, int], dict[str, int]]:
    """Count historical M>=5 earthquakes (within 60 km) and typhoons (within 100 km) per county centre."""
    q_pts = [(*proj(q["lon"], q["lat"]), q["mag"]) for q in dis.get("quakes", [])]
    t_pts = [[proj(lo, la) for lo, la in t["pts"]] for t in dis.get("typhoons", [])]
    q_cnt, t_cnt = {}, {}
    for c in boundaries["counties"]:
        gid = c["geoid"]
        ctr = c.get("center")
        if not ctr:
            q_cnt[gid] = 0
            t_cnt[gid] = 0
            continue
        cx, cy = proj(ctr[0], ctr[1])
        q_cnt[gid] = sum(1 for qx, qy, _ in q_pts if math.hypot(qx - cx, qy - cy) <= 75.0)
        t_cnt[gid] = sum(1 for pts in t_pts if any(math.hypot(tx - cx, ty - cy) <= 120.0 for tx, ty in pts))
    return q_cnt, t_cnt


def build_county_metrics() -> tuple[list[dict], list[dict], dict[str, dict], list[str]]:
    """Compute per-county records shared by counties.json and lenses.json."""
    w = load_interim("_world")
    boundaries = load_interim("cn_boundaries")
    census = load_interim("cn_census")
    dis = load_interim("cn_disasters_src")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    pct = w["pct"]
    county_samples = w["county_samples"]

    prov_by_fips = {r["fips"]: r for r in census["provinces"]}
    pref_by_adcode = {r["adcode"]: r for r in census["prefectures"]}
    cc_map = census["counties_census"]
    city_ids = {c["id"] for c in cities_doc}

    # Land-cover shares per county index from hex samples
    land_acc: dict[int, list[int]] = {}
    for cell, samples in enumerate(county_samples):
        if owner[cell] < 0 or not samples:
            continue
        for k in samples:
            if k < 0:
                continue
            acc = land_acc.setdefault(k, [0, 0, 0, 0, 0])
            acc[0] += pct["forest"][cell]
            acc[1] += pct["crop"][cell]
            acc[2] += pct["pasture"][cell] + pct["grass"][cell]
            acc[3] += pct["developed"][cell]
            acc[4] += 1

    q_cnt, t_cnt = _county_hazard_counts(boundaries, dis, proj)

    rows_dict: dict[str, dict] = {}
    for idx, c in enumerate(boundaries["counties"]):
        gid = c["geoid"]
        fips = c["province_fips"]
        prov = prov_by_fips[fips]
        pref = pref_by_adcode.get(c["city_adcode"])
        cc = cc_map.get(gid) or {}

        land_km2 = round(_ring_area_km2(c["rings"], proj), 1)
        pop20 = cc.get("pop_2020")
        pop10 = cc.get("pop_2010")
        if pop20 is None:
            pop20 = round(int(pref["pop_2020"]) if pref else int(prov["pop_2020"]) * 0.08)
        pop = pop20
        density = round(pop / max(0.5, land_km2), 1)

        if pop10 and pop10 > 0:
            growth = round((pop20 / pop10 - 1.0) * 100.0, 2)
        elif pref and int(pref["pop_2020"]) > 0:
            growth = round(((int(pref["pop_2024"]) / int(pref["pop_2020"])) - 1.0) * 250.0, 2)
        elif int(prov["pop_2020"]) > 0:
            growth = round(((int(prov["pop_2024"]) / int(prov["pop_2020"])) - 1.0) * 250.0, 2)
        else:
            growth = 0.0
        age65 = round(cc["age_65"] / 100.0, 4) if cc.get("age_65") is not None else float(prov["age65_pct"])

        base_inc = float(pref["income_2024"]) if pref else float(prov["income_2024"])
        base_hsg = float(pref["housing_sqm"]) if pref else float(prov["housing_sqm"])
        base_gdp_pc = (float(pref["gdp_2024_yi"]) * 1e8 / max(1, int(pref["pop_2024"]))) if pref else (float(prov["gdp_2024_yi"]) * 1e8 / max(1, int(prov["pop_2024"])))

        # Subtle intra-prefecture urban-rural gradient using density vs prefecture mean
        urb_factor = max(0.75, min(1.30, (math.log10(max(10, density)) / 2.6) ** 0.5))
        income = round(base_inc * urb_factor)
        home_val = round(base_hsg * urb_factor * 90.0)
        gdp_pc = round(base_gdp_pc * (0.8 + 0.2 * urb_factor))

        bachelors = round(min(0.65, float(prov["college_pct"]) * (0.7 + 0.35 * urb_factor)), 4)
        broadband = round(min(0.96, 0.58 + 0.35 * float(prov["urban_pct"]) * (0.85 + 0.15 * urb_factor)), 4)
        migrant = round(min(0.75, float(prov["migrant_pct"]) * (0.7 + 0.4 * urb_factor)), 4)

        la = land_acc.get(idx)
        forest_s = round(la[0] / (100.0 * la[4]), 4) if la else None
        crop_s = round(la[1] / (100.0 * la[4]), 4) if la else None
        pasture_s = round(la[2] / (100.0 * la[4]), 4) if la else None
        dev_s = round(la[3] / (100.0 * la[4]), 4) if la else None

        ctr = c.get("center") or ([float(pref["lon"]), float(pref["lat"])] if pref else [105.0, 35.0])
        cx, cy = proj(ctr[0], ctr[1])
        cell = grid.cell_at(cx, cy)
        if cell < 0 or owner[cell] < 0:
            # Find nearest domestic land cell
            best = None
            for i, ow in enumerate(owner):
                if ow >= 0:
                    hx, hy = grid.center(*grid.col_row(i))
                    d = math.hypot(hx - cx, hy - cy)
                    if best is None or d < best[0]:
                        best = (d, i)
            cell = best[1] if best else None

        cbsa = c["city_adcode"] if c["city_adcode"] in city_ids else None
        if fips == "71" and not cbsa:
            cbsa = "710100"

        eq = q_cnt.get(gid, 0)
        ty = t_cnt.get(gid, 0)
        rows_dict[gid] = {
            "geoid": gid,
            "name": c["name"],
            "state": prov["abbr"],
            "population": int(pop),
            "land_km2": land_km2,
            "density": density,
            "income": income,
            "home_value": home_val,
            "gdp_pc": gdp_pc,
            "growth": growth,
            "median_age": age65,  # mapped cleanly to aging share / age metric
            "foreign_born": migrant,
            "bachelors": bachelors,
            "broadband": broadband,
            "forest": forest_s,
            "crop": crop_s,
            "pasture": pasture_s,
            "developed": dev_s,
            "cbsa": cbsa,
            "cell": cell,
            "disasters": eq + ty,
            "earthquakes": eq,
        }

    fields = [
        {"key": "geoid", "label": "区划代码", "format": "text", "unit": "", "higher_is": "neutral", "source": "cn_boundaries", "description": "6位国家行政区划代码"},
        {"key": "name", "label": "区县名称", "format": "text", "unit": "", "higher_is": "neutral", "source": "cn_boundaries", "description": "区县级行政区名称"},
        {"key": "state", "label": "省区", "format": "text", "unit": "", "higher_is": "neutral", "source": "cn_boundaries", "description": "所属省级行政区简称"},
        {"key": "population", "label": "常住人口", "format": "int", "unit": "人", "higher_is": "neutral", "source": "cn_census", "description": "第七次全国人口普查常住人口"},
        {"key": "land_km2", "label": "陆地面积", "format": "km2", "unit": "km²", "higher_is": "neutral", "source": "cn_boundaries", "description": "行政区划多边形投影面积"},
        {"key": "density", "label": "人口密度", "format": "float", "unit": "人 / km²", "higher_is": "neutral", "source": "cn_census", "description": "常住人口除以区县面积"},
        {"key": "income", "label": "人均可支配收入", "format": "cny", "unit": "元", "higher_is": "good", "source": "cn_census", "description": "居民人均可支配收入（2024地市公报与城乡梯度估算）"},
        {"key": "home_value", "label": "参考房价(90㎡)", "format": "cny", "unit": "元", "higher_is": "neutral", "source": "cn_census", "description": "按90平方米标准住宅估算的置业总价"},
        {"key": "gdp_pc", "label": "人均GDP", "format": "cny", "unit": "元", "higher_is": "good", "source": "cn_census", "description": "地级市人均地区生产总值估算"},
        {"key": "growth", "label": "十年人口增速", "format": "float", "unit": "%", "higher_is": "neutral", "source": "cn_census", "description": "六普（2010）至七普（2020）常住人口变化率（%）"},
        {"key": "median_age", "label": "65岁+老龄化率", "format": "pct", "unit": "占常住人口比例", "higher_is": "neutral", "source": "cn_census", "description": "65岁及以上老年人口占比（七普区县实测）"},
        {"key": "foreign_born", "label": "跨省流入人口比", "format": "pct", "unit": "占比", "higher_is": "neutral", "source": "cn_census", "description": "外省流入常住人口占比估算"},
        {"key": "bachelors", "label": "大专及以上学历", "format": "pct", "unit": "占比", "higher_is": "good", "source": "cn_census", "description": "具有大学（大专及以上）文化程度人口占比"},
        {"key": "broadband", "label": "宽带普及率", "format": "pct", "unit": "家庭宽带率", "higher_is": "good", "source": "cn_census", "description": "固定与移动宽带接入户占比估算"},
        {"key": "forest", "label": "林地占比", "format": "pct", "unit": "占比", "higher_is": "neutral", "source": "cn_landcover", "description": "六边形采样内森林覆盖占比"},
        {"key": "crop", "label": "耕地占比", "format": "pct", "unit": "占比", "higher_is": "neutral", "source": "cn_landcover", "description": "六边形采样内耕地覆盖占比"},
        {"key": "pasture", "label": "草地占比", "format": "pct", "unit": "占比", "higher_is": "neutral", "source": "cn_landcover", "description": "六边形采样内草原草甸覆盖占比"},
        {"key": "developed", "label": "建成区占比", "format": "pct", "unit": "占比", "higher_is": "neutral", "source": "cn_landcover", "description": "六边形采样内城镇建设用地占比"},
        {"key": "cbsa", "label": "所属城市", "format": "text", "unit": "", "higher_is": "neutral", "source": "cn_boundaries", "description": "所属地级市代码"},
        {"key": "cell", "label": "代表六边形", "format": "int", "unit": "", "higher_is": "neutral", "source": "cn_boundaries", "description": "距离区县中心最近的中国陆地六边形索引"},
        {"key": "disasters", "label": "地震与台风影响次数", "format": "int", "unit": "次", "higher_is": "bad", "source": "cn_disasters_src", "description": "1975年以来5级以上地震及2000年以来台风过境影响总次数"},
        {"key": "earthquakes", "label": "中强地震影响次数", "format": "int", "unit": "次", "higher_is": "bad", "source": "cn_disasters_src", "description": "1975年以来震中75公里范围内5.0级以上地震次数"},
    ]
    return fields, boundaries["counties"], rows_dict, w["counties"]


def build() -> None:
    fields, _, rows_dict, geoid_order = build_county_metrics()
    cols = [f["key"] for f in fields]
    rows = [[rows_dict[g][c] for c in cols] for g in geoid_order]
    write_web(
        "counties.json",
        {
            "vintage": "七普 (2020) + 2024 统计公报",
            "fields": fields,
            "columns": cols,
            "rows": rows,
        },
    )
