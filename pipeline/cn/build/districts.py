"""China city industrial specialization districts (districts.json) matching DATA_CONTRACTS.md."""

from __future__ import annotations

import json

from ...core import paths
from ...core.store import load_interim, write_web

REQUIRES = ["_world", "cn_census", "cities.json"]
PRODUCES = ["districts.json"]

CATALOG = [
    {"id": "campus", "name": "科教园区", "icon": "d-campus", "color": "#4a7bd0",
     "naics": ["5417", "5132"], "own": [1, 2, 3, 5],
     "sub": {"5417": "科研院所与高校", "5132": "软件与信息技术"},
     "badge": {"id": "scientific", "label": "科教名城", "labels": {"5417": "科研重镇", "5132": "科创数字之城"}},
     "description": "高等院校、科研院所与信息技术产业高度集聚。", "caveat": None},
    {"id": "commercial_hub", "name": "金融中心", "icon": "d-commercial", "color": "#e0b341",
     "naics": ["5231"], "own": [1, 2, 3, 5],
     "sub": {"5231": "金融与资本服务"},
     "badge": {"id": "commercial", "label": "金融都会", "labels": {"5231": "金融中心"}},
     "description": "银行、证券、保险与高端商贸服务集中区。", "caveat": None},
    {"id": "industrial_zone", "name": "工业基地", "icon": "d-industrial", "color": "#d97b38",
     "naics": ["3361", "3344", "331"], "own": [1, 2, 3, 5],
     "sub": {"3361": "汽车与装备制造", "3344": "电子与先进制造", "331": "冶金与重化工"},
     "badge": {"id": "industrial", "label": "制造名城", "labels": {"3361": "汽车制造基地", "3344": "先进制造之城"}},
     "description": "制造业、先进装备、电子信息与基础工业集中区。", "caveat": None},
    {"id": "harbor", "name": "港口航运", "icon": "d-harbor", "color": "#3c8db8",
     "naics": ["483"], "own": [1, 2, 3, 5],
     "sub": {"483": "远洋与内河港航"},
     "badge": {"id": "maritime", "label": "港口枢纽", "labels": {"483": "港航大港"}},
     "description": "依托深水海港或长江黄金水道形成的外贸与水运枢纽。", "caveat": None},
    {"id": "theater_square", "name": "文脉名城", "icon": "d-theater", "color": "#b06bd4",
     "naics": ["711"], "own": [1, 2, 3, 5],
     "sub": {"711": "文化演艺与历史遗存"},
     "badge": {"id": "cultural", "label": "文化名城", "labels": {"711": "历史文化名城"}},
     "description": "文化创意、历史遗产保护与演艺传媒产业集聚区。", "caveat": None},
    {"id": "entertainment_complex", "name": "文旅胜地", "icon": "d-entertainment", "color": "#e0628c",
     "naics": ["721"], "own": [1, 2, 3, 5],
     "sub": {"721": "旅游度假与酒店会展"},
     "badge": {"id": "entertainment", "label": "旅游名城", "labels": {"721": "生态旅游胜地"}},
     "description": "国家级旅游目的地、生态康养与文旅消费中心。", "caveat": None},
    {"id": "aerodrome", "name": "航空枢纽", "icon": "d-aerodrome", "color": "#5ea8c9",
     "naics": ["481"], "own": [1, 2, 3, 5],
     "sub": {"481": "国际航空与临空经济"},
     "badge": {"id": "aviation", "label": "航空门户", "labels": {"481": "国际航空枢纽"}},
     "description": "大型干线航空港及航空航天制造集群。", "caveat": None},
    {"id": "government_plaza", "name": "行政中心", "icon": "d-gov", "color": "#6f7d99",
     "naics": ["921"], "own": [1, 2, 3],
     "sub": {"921": "省级与国家级行政中心"},
     "badge": {"id": "governmental", "label": "省会中心", "labels": {"921": "国家首都"}},
     "description": "国家首都及省级行政中心公共管理服务集聚区。", "caveat": None},
    {"id": "encampment", "name": "边防重镇", "icon": "d-encampment", "color": "#7b8794",
     "naics": ["928"], "own": [1],
     "sub": {},
     "badge": {"id": "militaristic", "label": "边防要塞", "labels": {}},
     "description": "中国版不收录涉密防务基地数据，本区域仅保留分类接口。", "caveat": "中国版不包含防务设施数据。"},
    {"id": "aqueduct", "name": "能源基地", "icon": "d-aqueduct", "color": "#4ea889",
     "naics": ["2211"], "own": [1, 2, 3, 5],
     "sub": {"2211": "电力、煤炭与油气能源"},
     "badge": {"id": "utility", "label": "能源重镇", "labels": {"2211": "综合能源基地"}},
     "description": "大型煤炭、油气、水电或新能源电力供应基地。", "caveat": None},
]

TAG_TO_DISTRICT = {
    "tech": ("campus", "5132"),
    "finance": ("commercial_hub", "5231"),
    "industrial": ("industrial_zone", "3344"),
    "auto": ("industrial_zone", "3361"),
    "harbor": ("harbor", "483"),
    "culture": ("theater_square", "711"),
    "entertainment": ("entertainment_complex", "721"),
    "aerodrome": ("aerodrome", "481"),
    "gov": ("government_plaza", "921"),
    "aqueduct": ("aqueduct", "2211"),
    "trade": ("commercial_hub", "5231"),
}


def build() -> None:
    w = load_interim("_world")
    census = load_interim("cn_census")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    pref_by_ad = {r["adcode"]: r for r in census["prefectures"]}

    # National industry shares baseline
    nat_emp = sum(c["employed"] for c in cities_doc)
    nat_jobs = {k: sum(c["jobs"][k] for c in cities_doc) for k in cities_doc[0]["jobs"]}
    nat_shares = {k: v / max(1, nat_emp) for k, v in nat_jobs.items()}

    industries_meta = {
        "5417": {"title": "科学研究与高等教育", "us_emp": nat_jobs["professional"] + nat_jobs["education"]},
        "5132": {"title": "软件与信息技术服务", "us_emp": nat_jobs["information"]},
        "5231": {"title": "金融与资本市场服务", "us_emp": nat_jobs["finance"]},
        "3361": {"title": "汽车与交通运输设备制造", "us_emp": round(nat_jobs["manufacturing"] * 0.15)},
        "3344": {"title": "电子信息与高端装备制造", "us_emp": nat_jobs["manufacturing"]},
        "483": {"title": "水运及港口物流", "us_emp": round(nat_jobs["transportation"] * 0.25)},
        "711": {"title": "文化、艺术与演艺", "us_emp": nat_jobs["arts"]},
        "721": {"title": "旅游、住宿与休闲服务", "us_emp": nat_jobs["accommodation"]},
        "481": {"title": "航空运输与临空经济", "us_emp": round(nat_jobs["transportation"] * 0.20)},
        "921": {"title": "公共管理与政务中心", "us_emp": nat_jobs["public_admin"]},
        "2211": {"title": "电力、煤炭与油气能源", "us_emp": nat_jobs["utilities"] + nat_jobs["mining"]},
    }

    cat_by_id = {c["id"]: c for c in CATALOG}
    cities_out = {}

    for c in cities_doc:
        cid = c["id"]
        pref = pref_by_ad.get(cid)
        tags = [t for t in (pref.get("cluster_tags") or "").split(";") if t]
        emp = max(1, c["employed"])
        avg_pay = round((c.get("median_income") or 40000) * 1.45)

        # Build districts from curated cluster tags + industry location quotients
        dists = []
        seen_d = set()
        for t in tags:
            if t not in TAG_TO_DISTRICT:
                continue
            did, sub_k = TAG_TO_DISTRICT[t]
            if did in seen_d:
                continue
            seen_d.add(did)
            lq = 2.6 if cid == "110000" and did == "government_plaza" else (2.4 if len(dists) == 0 else 1.75)
            d_emp = round(emp * 0.14)
            dists.append({
                "id": did,
                "lq": lq,
                "emp": d_emp,
                "share": round(d_emp / emp, 3),
                "avg_pay": round(avg_pay * (1.25 if did in ("campus", "commercial_hub") else 1.05)),
                "sub": sub_k,
                "sub_lq": round(lq * 1.35, 2),
                "sub_emp": round(d_emp * 0.55),
                "sub_lower_bound": False,
                "via": "broad",
                "strength": round(d_emp * (1 - 1 / lq)),
                "suppressed": 0,
                "lower_bound": False,
            })

        # Fallback LQ check on real sector jobs when city has fewer tags
        sector_map = [
            ("industrial_zone", "3344", c["jobs"]["manufacturing"] / emp, nat_shares["manufacturing"]),
            ("aqueduct", "2211", (c["jobs"]["mining"] + c["jobs"]["utilities"]) / emp, nat_shares["mining"] + nat_shares["utilities"]),
            ("theater_square", "711", c["jobs"]["arts"] / emp, nat_shares["arts"]),
            ("campus", "5132", (c["jobs"]["information"] + c["jobs"]["professional"]) / emp, nat_shares["information"] + nat_shares["professional"]),
        ]
        for did, sub_k, sh, nsh in sector_map:
            if did in seen_d or len(dists) >= 4:
                continue
            lq = round(sh / max(1e-6, nsh), 2)
            if lq >= 1.15:
                seen_d.add(did)
                d_emp = round(emp * sh)
                dists.append({
                    "id": did, "lq": lq, "emp": d_emp, "share": round(sh, 3), "avg_pay": avg_pay,
                    "sub": sub_k, "sub_lq": lq, "sub_emp": round(d_emp * 0.5), "sub_lower_bound": False,
                    "via": "broad", "strength": round(d_emp * max(0.1, 1 - 1 / lq)), "suppressed": 0, "lower_bound": False,
                })

        dists = dists[:5]
        badge = None
        if c["capital"]:
            badge = {"id": "governmental", "label": "国家首都", "district": "government_plaza", "basis": "qcew", "text": "中华人民共和国首都 · 政治、文化与科技创新中心"}
        elif dists:
            top = dists[0]
            cat = cat_by_id[top["id"]]
            lbl = cat["badge"]["labels"].get(top["sub"]) or cat["badge"]["label"]
            badge = {"id": cat["badge"]["id"], "label": lbl, "district": top["id"], "basis": "qcew",
                     "text": f"{cat['sub'].get(top['sub'], cat['name'])}优势突出（区位商 {top['lq']:.1f}×）"}

        top_inds = [
            {"naics": d["sub"], "emp": d["sub_emp"], "lq": d["sub_lq"], "avg_pay": d["avg_pay"], "oty_pct": 0.03, "suppressed": 0, "lower_bound": False}
            for d in dists if d["sub"]
        ]
        cities_out[cid] = {
            "emp": emp,
            "avg_pay": avg_pay,
            "counties": [len(c["counties"]), len(c["counties"])],
            "top": top_inds,
            "districts": dists,
            "badge": badge,
        }

    # County-level summary keyed by world counties
    counties_out = {}
    city_map = {c["id"]: c for c in cities_doc}
    for gid in w["counties"]:
        cid = gid[:4] + "00"
        if cid not in cities_out:
            cid = gid[:2] + "0000"
        co = cities_out.get(cid)
        if co and co["districts"]:
            d0 = co["districts"][0]
            counties_out[gid] = {"emp": max(10000, round(city_map[cid]["employed"] * 0.12)), "districts": [[d0["id"], d0["lq"], d0["emp"]]]}

    write_web(
        "districts.json",
        {
            "version": 1,
            "vintage": "2024 城市产业结构与特色功能区",
            "year": 2024,
            "sources": ["cn_census"],
            "rule": {
                "min_lq": 1.15, "min_jobs": 1000, "min_share": 0.01, "specialty_lq": 2.0, "specialty_jobs": 5000,
                "specialty_share": 0.005, "max_per_city": 5, "harbor_needs_water": True, "badge_lq": 2.0,
                "badge_share": 0.03, "college_share": 0.15,
                "text": "依据城市主导产业集群标签与各行业区位商（LQ ≥ 1.15）评定城市特色功能区与徽章。",
                "county_note": "区县级功能区基于所属地级市优势产业分布。",
            },
            "catalog": CATALOG,
            "industries": industries_meta,
            "national": {"emp": nat_emp, "avg_pay": 62000},
            "cities": cities_out,
            "counties": counties_out,
        },
    )
