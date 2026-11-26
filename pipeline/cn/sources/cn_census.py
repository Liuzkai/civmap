"""China 7th Census county/prefecture population (leiii/census) + provincial & prefecture stats."""

from __future__ import annotations

import csv

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

BASE = "https://raw.githubusercontent.com/leiii/census/main/data/census"
CURATED = ROOT / "pipeline" / "cn" / "curated"


def _num(v):
    if v is None or v == "":
        return None
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


class CnCensus(Source):
    info = SourceInfo(
        id="cn_census",
        title="第七次全国人口普查及2024年分省分市国民经济公报汇编",
        publisher="国家统计局 / Lei Dong et al. (leiii/census) / 各地统计局",
        homepage="https://github.com/leiii/census",
        license="CC BY 4.0 / 国家统计局公开数据",
        description="整合第七次全国人口普查（2020）分县及分市人口年龄、城乡结构与2010–2020变化面板，以及2024年34个省级行政区与345座城市的人口、GDP、人均可支配收入与就业结构。",
        used_for=["城市与省份产出(Yields)及GDP", "区县人口密度与增长Lens", "市民结构与城镇化指标"],
    )

    FILES = ["census_city_2010-2020_v1.csv", "census_county_2010-2020_v1.csv"]

    def fetch(self, force=False):
        for fn in self.FILES:
            self.download(f"{BASE}/{fn}", fn, force=force)

    def process(self):
        cities_census = {}
        with open(self.raw_dir / "census_city_2010-2020_v1.csv", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                code = str(r.get("city_code") or "").strip()
                if not code:
                    continue
                cities_census[code] = {
                    "name": r.get("city"),
                    "pop_2020": _num(r.get("popu_2020")),
                    "pop_2010": _num(r.get("popu_2010")),
                    "urban_2020": _num(r.get("popu_urban_2020")),
                    "age_0_14": _num(r.get("age_0_14_2020")),
                    "age_15_59": _num(r.get("age_15_59_2020")),
                    "age_60": _num(r.get("age_60_2020")),
                    "age_65": _num(r.get("age_65_2020")),
                    "household": _num(r.get("household_2020")),
                    "sex_ratio": _num(r.get("male_female_2020")),
                }

        counties_census = {}
        with open(self.raw_dir / "census_county_2010-2020_v1.csv", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                code = str(r.get("county_code") or "").strip()
                if not code:
                    continue
                counties_census[code] = {
                    "name": r.get("county"),
                    "city_code": str(r.get("city_code") or "").strip(),
                    "pop_2020": _num(r.get("popu_2020")),
                    "pop_2010": _num(r.get("popu_2010")),
                    "age_0_14": _num(r.get("age_0_14_2020")),
                    "age_65": _num(r.get("age_65_2020")),
                    "household": _num(r.get("household_2020")),
                    "sex_ratio": _num(r.get("male_female_2020")),
                }

        with open(CURATED / "provinces.csv", encoding="utf-8", newline="") as f:
            provinces = list(csv.DictReader(f))
        with open(CURATED / "prefectures.csv", encoding="utf-8", newline="") as f:
            prefectures = list(csv.DictReader(f))

        print(f"    {len(provinces)} provinces, {len(prefectures)} prefectures, {len(counties_census)} census counties")
        return {
            "vintage": "2020 七普 + 2024 统计公报",
            "_files": list(self.FILES),
            "provinces": provinces,
            "prefectures": prefectures,
            "cities_census": cities_census,
            "counties_census": counties_census,
        }
