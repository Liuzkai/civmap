"""China citizen breakdown per city (workforce, age, commute, education, migration) matching DATA_CONTRACTS.md."""

from __future__ import annotations

import json

from ...core import paths
from ...core.store import load_interim, write_web

REQUIRES = ["cn_census", "cities.json"]
PRODUCES = ["citizens.json"]

FIGURES = {"workforce": 20, "age": 10, "commute": 10}
GROUPS = {
    "workforce": [
        {"key": "executive", "label": "企事业与行政管理", "icon": "c-executive", "lines": "七普职业分类"},
        {"key": "engineer", "label": "工程技术与研发", "icon": "c-engineer", "lines": "专业技术人员"},
        {"key": "scholar", "label": "教育文化专业人员", "icon": "c-scholar", "lines": "教育科研文化"},
        {"key": "healer", "label": "医护健康服务", "icon": "c-healer", "lines": "卫生专业人员"},
        {"key": "service", "label": "商业与生活服务", "icon": "c-service", "lines": "社会生产与生活服务"},
        {"key": "clerk", "label": "办事与文职人员", "icon": "c-clerk", "lines": "办事人员及有关人员"},
        {"key": "farmer", "label": "农林牧渔从业者", "icon": "c-farmer", "lines": "农林牧渔生产人员"},
        {"key": "builder", "label": "建筑与工程施工", "icon": "c-builder", "lines": "建筑业生产人员"},
        {"key": "maker", "label": "制造与交通运输", "icon": "c-maker", "lines": "生产制造与运输设备操作"},
    ],
    "age": [
        {"key": "child", "label": "0–14岁 少年儿童", "icon": "c-child", "lines": "七普年龄分组"},
        {"key": "young", "label": "15–34岁 青年", "icon": "c-young", "lines": "七普与城镇人口估算"},
        {"key": "midlife", "label": "35–64岁 中壮年", "icon": "c-midlife", "lines": "七普与城镇人口估算"},
        {"key": "elder", "label": "65岁及以上 长者", "icon": "c-elder", "lines": "七普老龄化统计"},
    ],
    "commute": [
        {"key": "drove_alone", "label": "私家车/驾车", "icon": "c-car", "lines": "城市交通出行结构估算"},
        {"key": "carpool", "label": "电动车/骑行", "icon": "c-bike", "lines": "两轮通勤与骑行"},
        {"key": "transit", "label": "地铁与公交", "icon": "c-transit", "lines": "城市公共交通"},
        {"key": "walk", "label": "步行通勤", "icon": "c-walk", "lines": "步行"},
        {"key": "other", "label": "班车/网约/其他", "icon": "c-other", "lines": "其他方式"},
        {"key": "home", "label": "居家/驻地办公", "icon": "c-home", "lines": "就地或居家就业"},
    ],
    "education": [
        {"key": "less_than_hs", "label": "初中及以下", "icon": "c-ed1", "lines": "七普受教育程度"},
        {"key": "high_school", "label": "高中/中职", "icon": "c-ed2", "lines": "七普受教育程度"},
        {"key": "some_college", "label": "大学专科", "icon": "c-ed3", "lines": "七普受教育程度"},
        {"key": "bachelors", "label": "大学本科", "icon": "c-ed4", "lines": "七普受教育程度"},
        {"key": "graduate", "label": "硕士及博士研究生", "icon": "c-ed5", "lines": "七普受教育程度"},
    ],
    "nativity": [
        {"key": "born_in_state", "label": "本省常住户籍人口", "icon": "c-local", "lines": "七普人户分离与流动人口"},
        {"key": "other_state", "label": "省外流入常住人口", "icon": "c-migrant", "lines": "跨省流入人口"},
        {"key": "native_abroad", "label": "港澳台居民", "icon": "c-hmt", "lines": "七普港澳台居民统计"},
        {"key": "foreign_born", "label": "外籍常住人员", "icon": "c-foreign", "lines": "七普外籍人员统计"},
    ],
}

ROWS = {
    "workforce": "16岁及以上就业人员职业构成",
    "age": "常住人口年龄构成",
    "commute": "城镇通勤方式结构估算",
    "education": "15岁及以上人口受教育程度",
    "nativity": "常住人口户籍与流入来源结构",
}


def _largest_remainder(shares: dict[str, float], total_figs: int) -> dict[str, int]:
    raw = {k: v * total_figs for k, v in shares.items()}
    ints = {k: int(v) for k, v in raw.items()}
    rem = total_figs - sum(ints.values())
    for k in sorted(shares, key=lambda x: -(raw[x] - ints[x]))[:rem]:
        ints[k] += 1
    return ints


def _norm_row(total: int, raw_shares: dict[str, float], figs: int | None = None) -> dict:
    s_tot = sum(raw_shares.values()) or 1.0
    shares = {k: round(v / s_tot, 3) for k, v in raw_shares.items()}
    counts = {k: round(total * v / s_tot) for k, v in raw_shares.items()}
    out = {"total": int(total), "counts": counts, "shares": shares}
    if figs is not None:
        out["figures"] = _largest_remainder({k: v / s_tot for k, v in raw_shares.items()}, figs)
    return out


def build() -> None:
    census = load_interim("cn_census")
    cities_doc = json.loads((paths.WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    prov_by_abbr = {r["abbr"]: r for r in census["provinces"]}
    pref_by_ad = {r["adcode"]: r for r in census["prefectures"]}
    cc_map = census["cities_census"]

    def make_row(pop: int, emp: int, jobs: dict, prov: dict, pref: dict | None, c_cen: dict | None, tags: str) -> dict:
        # Workforce shares derived from real 20-industry jobs
        jtot = max(1, sum(jobs.values()))
        wf_raw = {
            "executive": (jobs["management"] + jobs["finance"] * 0.45 + jobs["public_admin"] * 0.35) / jtot,
            "engineer": (jobs["information"] + jobs["professional"] * 0.72) / jtot,
            "scholar": (jobs["education"] + jobs["arts"] * 0.65 + jobs["professional"] * 0.18) / jtot,
            "healer": jobs["health"] / jtot,
            "service": (jobs["retail"] + jobs["accommodation"] + jobs["admin"] + jobs["other"]) / jtot,
            "clerk": (jobs["public_admin"] * 0.65 + jobs["finance"] * 0.55 + jobs["real_estate"] + jobs["wholesale"] * 0.5) / jtot,
            "farmer": jobs["agriculture"] / jtot,
            "builder": jobs["construction"] / jtot,
            "maker": (jobs["manufacturing"] + jobs["mining"] + jobs["utilities"] + jobs["transportation"] + jobs["wholesale"] * 0.5) / jtot,
        }
        wf = _norm_row(emp, wf_raw, FIGURES["workforce"])

        # Age structure from leiii 7th census if available, else province
        if c_cen and c_cen.get("age_0_14") is not None and c_cen.get("age_65") is not None:
            a0 = c_cen["age_0_14"] / 100.0
            a65 = c_cen["age_65"] / 100.0
        else:
            a65 = float(prov["age65_pct"])
            a0 = max(0.10, min(0.24, 0.32 - a65))
        work_share = max(0.45, 1.0 - a0 - a65)
        y_frac = 0.44 if ("tech" in tags or float(prov["migrant_pct"]) > 0.2) else 0.36
        age_raw = {"child": a0, "young": work_share * y_frac, "midlife": work_share * (1.0 - y_frac), "elder": a65}
        age = _norm_row(pop, age_raw, FIGURES["age"])
        age["median"] = round(34.5 + a65 * 35.0 - a0 * 20.0, 1)

        # Commute structure based on city scale & metro/rail tags
        mega = pop >= 8_000_000 or "finance" in tags or "tech" in tags
        comm_raw = {
            "drove_alone": 0.26 if mega else 0.24,
            "carpool": 0.16 if mega else 0.25,
            "transit": 0.34 if mega else 0.16,
            "walk": 0.14 if mega else 0.22,
            "other": 0.06,
            "home": 0.04 if mega else 0.07,
        }
        commute = _norm_row(emp, comm_raw, FIGURES["commute"])

        # Education attainment
        col_base = float(prov["college_pct"])
        if pref and pref["tier"] == "mega":
            col_base = min(0.46, col_base * 1.25)
        elif pref and pref["tier"] == "prefecture":
            col_base = max(0.08, col_base * 0.88)
        grad = round(col_base * (0.14 if "tech" in tags else 0.07), 4)
        bach = round(col_base * 0.44, 4)
        some_c = max(0.02, col_base - grad - bach)
        hs = max(0.12, min(0.28, 0.15 + col_base * 0.25))
        less = max(0.15, 1.0 - grad - bach - some_c - hs)
        edu = _norm_row(round(pop * 0.82), {"less_than_hs": less, "high_school": hs, "some_college": some_c, "bachelors": bach, "graduate": grad})
        edu["bachelors_plus"] = round(bach + grad, 3)

        # Nativity / migration
        mig = float(prov["migrant_pct"])
        if pref and pref["tier"] == "mega":
            mig = min(0.65, mig * 1.35)
        nat_raw = {
            "born_in_state": max(0.30, 1.0 - mig - 0.008),
            "other_state": mig,
            "native_abroad": 0.005 if prov["abbr"] in ("粤", "沪", "京", "闽") else 0.001,
            "foreign_born": 0.006 if prov["abbr"] in ("沪", "京", "粤", "港", "澳") else 0.001,
        }
        nat = _norm_row(pop, nat_raw)
        nat["foreign_born"] = nat["shares"]["other_state"]
        nat["born_in_state"] = nat["shares"]["born_in_state"]
        return {"workforce": wf, "age": age, "commute": commute, "education": edu, "nativity": nat}

    # National baseline
    nat_pop = sum(int(p["pop_2024"]) for p in census["provinces"])
    nat_emp = round(sum(float(p["emp_total_w"]) * 1e4 for p in census["provinces"]))
    nat_jobs = {k: 0 for k in cities_doc[0]["jobs"]}
    for c in cities_doc:
        for k, v in c["jobs"].items():
            nat_jobs[k] += v
    avg_prov = {
        "age65_pct": str(round(sum(float(p["age65_pct"]) * int(p["pop_2024"]) for p in census["provinces"]) / nat_pop, 4)),
        "college_pct": str(round(sum(float(p["college_pct"]) * int(p["pop_2024"]) for p in census["provinces"]) / nat_pop, 4)),
        "migrant_pct": str(round(sum(float(p["migrant_pct"]) * int(p["pop_2024"]) for p in census["provinces"]) / nat_pop, 4)),
        "abbr": "国",
    }
    national = make_row(nat_pop, nat_emp, nat_jobs, avg_prov, None, None, "")
    national["specialists"] = []

    cities_out = {}
    for c in cities_doc:
        cid = c["id"]
        pref = pref_by_ad.get(cid)
        prov = prov_by_abbr[c["states"][0]]
        c_cen = cc_map.get(cid) or cc_map.get(cid[:2] + "0100")
        row = make_row(c["population"], c["employed"], c["jobs"], prov, pref, c_cen, pref.get("cluster_tags", "") if pref else "")

        # Compute specialists vs national shares
        highs, lows = [], []
        for rname in ("workforce", "age", "commute", "education", "nativity"):
            for cat, sh in row[rname]["shares"].items():
                nsh = national[rname]["shares"].get(cat, 0)
                if sh < 0.01 and nsh < 0.01:
                    continue
                if nsh <= 0:
                    continue
                ratio = sh / nsh
                item = {"row": rname, "key": cat, "share": sh, "national": nsh, "ratio": round(ratio, 2)}
                if ratio >= 1.45:
                    highs.append(item)
                elif ratio <= 0.67:
                    lows.append(item)
        highs.sort(key=lambda x: -x["ratio"])
        lows.sort(key=lambda x: x["ratio"])
        row["specialists"] = highs[:4] + lows[:2]
        row["reliable"] = True
        cities_out[cid] = row

    write_web(
        "citizens.json",
        {
            "version": 1,
            "vintage": "七普 (2020) + 2024 人口抽样结构",
            "year": 2024,
            "sources": ["cn_census"],
            "figures": FIGURES,
            "rows": ROWS,
            "groups": GROUPS,
            "rule": {
                "specialist_high": 1.45,
                "specialist_low": 0.67,
                "min_share": 0.01,
                "max_high": 4,
                "max_low": 2,
                "text": "与全国均值相比占比达 1.45× 以上或 0.67× 以下的特征群体标记为城市特色人口。",
            },
            "national": national,
            "cities": cities_out,
        },
    )
