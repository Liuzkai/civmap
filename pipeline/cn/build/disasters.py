"""China disasters dataset: USGS earthquakes + NOAA IBTrACS typhoons + MEM historical major disasters."""

from __future__ import annotations

import math

from ...core.geo import MapProjection
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_boundaries", "cn_disasters_src"]
PRODUCES = ["disasters.json"]

TYPES = [
    {"id": "hurricane", "name": "台风与热带气旋", "incident_types": ["Typhoon", "Tropical Storm"]},
    {"id": "flood", "name": "洪涝与地质灾害", "incident_types": ["Flood", "Landslide"]},
    {"id": "fire", "name": "地震灾害", "incident_types": ["Earthquake"]},
    {"id": "severe_storm", "name": "强对流与暴雨", "incident_types": ["Severe Storm"]},
    {"id": "winter", "name": "低温雨雪冰冻", "incident_types": ["Winter Storm"]},
    {"id": "other", "name": "其他灾害", "incident_types": []},
]

MEM_TYPES = [
    {"id": "flood", "name": "洪涝灾害"},
    {"id": "earthquake", "name": "地震灾害"},
    {"id": "typhoon", "name": "台风风暴"},
    {"id": "winter_storm", "name": "低温雨雪"},
]


def build() -> None:
    w = load_interim("_world")
    boundaries = load_interim("cn_boundaries")
    dis = load_interim("cn_disasters_src")
    proj = MapProjection(**w["projection"])

    q_pts = [(*proj(q["lon"], q["lat"]), q) for q in dis.get("quakes", [])]
    t_pts = [([proj(lo, la) for lo, la in t["pts"]], t) for t in dis.get("typhoons", [])]

    prov_by_fips = {p["fips"]: p for p in boundaries["provinces"]}
    rows = []
    states_summary: dict[str, dict] = {
        p["abbr"]: {"total": 0, "statewide": 0, "by_type": {t["id"]: 0 for t in TYPES}}
        for p in boundaries["provinces"]
    }

    for c in boundaries["counties"]:
        gid = c["geoid"]
        abbr = prov_by_fips[c["province_fips"]]["abbr"]
        ctr = c.get("center")
        eq_n = ty_n = 0
        last_d = None
        if ctr:
            cx, cy = proj(ctr[0], ctr[1])
            for qx, qy, q in q_pts:
                if math.hypot(qx - cx, qy - cy) <= 75.0:
                    eq_n += 1
                    if not last_d or q["date"] > last_d:
                        last_d = q["date"]
            for pts, t in t_pts:
                if any(math.hypot(tx - cx, ty - cy) <= 120.0 for tx, ty in pts):
                    ty_n += 1
                    if not last_d or t["date"] > last_d:
                        last_d = t["date"]
        tot = eq_n + ty_n
        rows.append([gid, tot, ty_n, 0, eq_n, 0, 0, 0, last_d])
        st = states_summary[abbr]
        st["total"] += tot
        st["by_type"]["hurricane"] += ty_n
        st["by_type"]["fire"] += eq_n

    # Recent notable events (recent earthquakes M>=5.5 + recent typhoons + MEM 2023/2024 events)
    recent = []
    for q in sorted([x for x in dis["quakes"] if x["mag"] >= 5.5], key=lambda r: r["date"], reverse=True)[:15]:
        recent.append({
            "disaster": q["id"],
            "type": "fire",
            "incident_type": f"M{q['mag']} 地震",
            "title": f"{q['place']} {q['mag']}级地震",
            "date": q["date"],
            "state": "中国及邻区",
            "counties": [],
            "statewide": False,
            "areas": 1,
        })
    for t in sorted(dis["typhoons"], key=lambda r: r["date"], reverse=True)[:15]:
        recent.append({
            "disaster": t["id"],
            "type": "hurricane",
            "incident_type": "台风",
            "title": f"台风 {t['name']} ({t['season']})",
            "date": t["date"],
            "state": "东南沿海",
            "counties": [],
            "statewide": False,
            "areas": 1,
        })
    recent.sort(key=lambda r: r["date"], reverse=True)

    # MEM historical losses block (matching noaa contract keys)
    mem_events = dis["mem_events"]
    by_year_map: dict[int, dict] = {}
    mem_states: dict[str, dict] = {}
    costliest = []
    tot_cost = 0.0
    tot_deaths = 0
    for ev in mem_events:
        yr = int(ev["year"])
        cost = float(ev["cost_cny"])
        deaths = int(ev["deaths"])
        tp = ev["type"]
        st = ev["province"]
        tot_cost += cost
        tot_deaths += deaths
        yr_rec = by_year_map.setdefault(yr, {"year": yr, "events": 0, "cost_usd": 0.0})
        yr_rec["events"] += 1
        yr_rec["cost_usd"] += cost
        srec = mem_states.setdefault(
            st,
            {"count": {t["id"]: 0 for t in MEM_TYPES}, "cost_usd": {t["id"]: 0.0 for t in MEM_TYPES}},
        )
        if tp in srec["count"]:
            srec["count"][tp] += 1
            srec["cost_usd"][tp] += cost
        costliest.append({
            "name": ev["name"],
            "type": tp,
            "begin": ev["begin_date"],
            "cost_usd": cost,
            "deaths": deaths,
        })
    costliest.sort(key=lambda x: -x["cost_usd"])

    write_web(
        "disasters.json",
        {
            "version": 1,
            "sources": ["cn_disasters_src"],
            "vintage": {"fema": "USGS 地震 (1975–2025) + NOAA 台风 (2000–2025)", "noaa": "应急管理部重特大灾害汇编 (1998–2024)"},
            "fema": {
                "window": ["1975-01-01", "2025-12-31"],
                "as_of": "2025-12-31",
                "rule": "统计区县中心 75 km 内 5.0 级以上地震次数及 120 km 内热带气旋过境影响次数。",
                "types": TYPES,
                "counties": {"columns": ["geoid", "total", "hurricane", "flood", "fire", "severe_storm", "winter", "other", "last_date"], "rows": rows},
                "states": states_summary,
                "recent_days": 3650,
                "recent": recent[:30],
            },
            "noaa": {
                "years": [1998, 2024],
                "final": True,
                "unit": "人民币元（直接经济损失）",
                "rule": "依据应急管理部及历年灾情公报整理的代表性特大自然灾害直接经济损失与遇难人数。",
                "types": MEM_TYPES,
                "states": mem_states,
                "national": {
                    "events": len(mem_events),
                    "cost_usd": tot_cost,
                    "deaths": tot_deaths,
                    "by_year": [by_year_map[y] for y in sorted(by_year_map)],
                    "costliest": costliest[:10],
                },
            },
        },
    )
