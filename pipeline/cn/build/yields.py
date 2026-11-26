"""China yield and economic profile mapping (CNY + industry workforce shares)."""

from __future__ import annotations

INDUSTRY_LABELS = {
    "agriculture": "农、林、牧、渔业",
    "mining": "采矿业",
    "construction": "建筑业",
    "manufacturing": "制造业",
    "wholesale": "批发和零售业（批发）",
    "retail": "批发和零售业（零售）",
    "transportation": "交通运输、仓储和邮政业",
    "utilities": "电力、热力、燃气及水生产和供应业",
    "information": "信息传输、软件和信息技术服务业",
    "finance": "金融业",
    "real_estate": "房地产业",
    "professional": "科学研究和技术服务业",
    "management": "企业管理与租赁商务服务",
    "admin": "居民服务与公共设施管理",
    "education": "教育",
    "health": "卫生和社会工作",
    "arts": "文化、体育和娱乐业",
    "accommodation": "住宿和餐饮业",
    "other": "其他服务业",
    "public_admin": "公共管理、社会保障和社会组织",
}

GDP_INDUSTRIES = {
    "agriculture": "第一产业（农林牧渔业）",
    "mining": "采矿与能源开采",
    "construction": "建筑业",
    "manufacturing": "制造业与工业",
    "wholesale": "批发贸易",
    "retail": "零售商贸",
    "transportation": "交通运输与仓储物流",
    "utilities": "电力燃气与水务供应",
    "information": "软件与信息技术服务",
    "finance": "金融业",
    "real_estate": "房地产业",
    "professional": "科学研究与技术服务",
    "management": "租赁和商务服务",
    "admin": "水利环境与公共设施管理",
    "education": "教育事业",
    "health": "卫生健康与社会保障",
    "arts": "文化体育与娱乐业",
    "accommodation": "住宿和餐饮业",
    "other": "其他服务业",
    "government": "公共管理与社会组织",
}

YIELDS = [
    {
        "key": "food",
        "icon": "y-food",
        "emoji": "🌾",
        "label": "粮食",
        "color": "#7fbf3f",
        "unit": "workers",
        "industries": ["agriculture"],
        "description": "农、林、牧、渔业从业人员规模（依据分省与分市产业结构推算）。",
    },
    {
        "key": "production",
        "icon": "y-production",
        "emoji": "⚙️",
        "label": "工业",
        "color": "#d9823b",
        "unit": "workers",
        "industries": ["manufacturing", "construction", "mining"],
        "description": "制造业、建筑业及采矿业从业人员规模。",
    },
    {
        "key": "gold",
        "icon": "y-gold",
        "emoji": "💰",
        "label": "经济",
        "color": "#f2c94c",
        "unit": "cny",
        "industries": [],
        "description": "地区生产总值（GDP，人民币元，2024年统计公报；港澳台按年均汇率折算）。",
    },
    {
        "key": "science",
        "icon": "y-science",
        "emoji": "🔬",
        "label": "科研",
        "color": "#4fa3e0",
        "unit": "workers",
        "industries": ["professional", "information"],
        "description": "科学研究、技术服务与信息软件从业人员规模。",
    },
    {
        "key": "culture",
        "icon": "y-culture",
        "emoji": "🎭",
        "label": "文化",
        "color": "#b07ce0",
        "unit": "workers",
        "industries": ["arts"],
        "description": "文化、体育和娱乐业从业人员规模。",
    },
]


def _split_jobs(emp_total: int, prov: dict, p_share: float, s_share: float, t_share: float, tags: str = "") -> dict[str, int]:
    """Distribute total employment across the 20 standard industries cleanly."""
    mining_r = float(prov.get("emp_mining_pct") or 0.01)
    const_r = float(prov.get("emp_const_pct") or 0.08)
    sci_r = float(prov.get("emp_sci_pct") or 0.06)
    cult_r = float(prov.get("emp_cult_pct") or 0.015)
    fin_r = float(prov.get("emp_fin_pct") or 0.03)
    trade_r = float(prov.get("emp_trade_pct") or 0.14)
    trans_r = float(prov.get("emp_trans_pct") or 0.07)
    pub_r = float(prov.get("emp_pub_pct") or 0.045)

    # Adjust by city specialization tags
    if "tech" in tags:
        sci_r *= 1.65
    if "finance" in tags:
        fin_r *= 1.8
    if "culture" in tags or "entertainment" in tags:
        cult_r *= 1.5
    if "harbor" in tags or "aerodrome" in tags or "trade" in tags:
        trans_r *= 1.25
    if "gov" in tags:
        pub_r *= 1.45

    agri = max(0.002, p_share * 1.15)
    sec_base = max(0.04, s_share * 0.88)
    mining = min(sec_base * 0.35, mining_r * (1.4 if "aqueduct" in tags else 1.0))
    const = min(sec_base * 0.45, const_r)
    util = max(0.006, sec_base * 0.05)
    mfg = max(0.01, sec_base - mining - const - util)

    tert_pool = max(0.05, 1.0 - agri - mining - const - util - mfg)
    raw_t = {
        "wholesale": trade_r * 0.40,
        "retail": trade_r * 0.60,
        "transportation": trans_r,
        "information": sci_r * 0.52,
        "finance": fin_r,
        "real_estate": fin_r * 0.55,
        "professional": sci_r * 0.48,
        "management": sci_r * 0.35,
        "admin": 0.032,
        "education": 0.058,
        "health": 0.042,
        "arts": cult_r,
        "accommodation": trade_r * 0.38,
        "other": 0.045,
        "public_admin": pub_r,
    }
    sum_t = sum(raw_t.values()) or 1.0
    shares = {"agriculture": agri, "mining": mining, "construction": const, "manufacturing": mfg, "utilities": util}
    for k, v in raw_t.items():
        shares[k] = tert_pool * (v / sum_t)

    out = {k: round(emp_total * shares[k]) for k in INDUSTRY_LABELS}
    return out


def _split_gdp(gdp_cny: float, p_share: float, s_share: float, t_share: float, jobs: dict[str, int]) -> dict[str, int]:
    """Derive 20-industry GDP breakdown in CNY matching primary/secondary/tertiary shares."""
    sec_keys = ("mining", "construction", "manufacturing", "utilities")
    tert_keys = [k for k in GDP_INDUSTRIES if k not in ("agriculture",) + sec_keys]

    out: dict[str, int] = {"agriculture": round(gdp_cny * p_share)}

    sec_weights = {k: max(1, jobs.get(k, 1)) * (1.8 if k in ("mining", "utilities") else 1.1 if k == "manufacturing" else 0.75) for k in sec_keys}
    sw_tot = sum(sec_weights.values()) or 1.0
    for k in sec_keys:
        out[k] = round(gdp_cny * s_share * (sec_weights[k] / sw_tot))

    mult = {"finance": 2.4, "real_estate": 2.2, "information": 1.9, "professional": 1.4, "government": 1.0}
    tert_weights = {}
    for k in tert_keys:
        jk = "public_admin" if k == "government" else k
        tert_weights[k] = max(1, jobs.get(jk, 1)) * mult.get(k, 1.0)
    tw_tot = sum(tert_weights.values()) or 1.0
    for k in tert_keys:
        out[k] = round(gdp_cny * t_share * (tert_weights[k] / tw_tot))
    return out


def build_economy(
    pop: int,
    pop_2020: int,
    gdp_yi: float,
    p_share: float,
    s_share: float,
    t_share: float,
    income_cny: float,
    housing_sqm: float,
    unemp: float,
    prov: dict,
    *,
    emp_total: int | None = None,
    rent_month: float | None = None,
    tags: str = "",
) -> dict:
    """Build the standard economic profile dict matching docs/DATA_CONTRACTS.md."""
    gdp_cny = round(gdp_yi * 1e8)
    if emp_total is None:
        emp_ratio = float(prov["emp_total_w"]) * 1e4 / max(1, float(prov["pop_2024"]))
        emp_total = round(pop * emp_ratio)
    jobs = _split_jobs(emp_total, prov, p_share, s_share, t_share, tags=tags)
    employed = sum(jobs.values())
    gdp_ind = _split_gdp(gdp_cny, p_share, s_share, t_share, jobs)

    if rent_month is None:
        rent_month = round(max(850.0, housing_sqm * 0.088))
    home_val = round(housing_sqm * 90.0)  # 90㎡ standard household unit value (CNY)
    rent_burden = round(min(0.85, (rent_month * 12.0) / max(1.0, income_cny)), 4)
    growth = round(pop / pop_2020 - 1.0, 4) if pop_2020 > 0 else None

    yields = {}
    for y in YIELDS:
        if y["key"] == "gold":
            yields["gold"] = gdp_cny
        else:
            yields[y["key"]] = sum(jobs[k] for k in y["industries"])

    return {
        "population": int(pop),
        "employed": int(employed),
        "yields": yields,
        "jobs": jobs,
        "median_income": round(income_cny),
        "median_rent": round(rent_month),
        "home_value": home_val,
        "unemployment": round(unemp, 4),
        "rent_burden": rent_burden,
        "gdp": gdp_cny,
        "gdp_year": 2024,
        "gdp_by_industry": gdp_ind,
        "growth": growth,
        "growth_years": [2020, 2024],
    }
