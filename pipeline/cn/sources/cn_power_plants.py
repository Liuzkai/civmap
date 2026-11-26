"""China power plants (WRI Global Power Plant Database v1.3.0) + curated post-2021 plants & mines."""

from __future__ import annotations

import csv

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

WRI_URL = "https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv"
EXTRA_CSV = ROOT / "pipeline" / "cn" / "curated" / "resources_extra.csv"

FUEL_MAP = {
    "Hydro": "hydro",
    "Nuclear": "nuclear",
    "Coal": "coal_plant",
    "Gas": "gas_plant",
    "Wind": "wind",
    "Solar": "solar",
    "Storage": "pumped_storage",
    "Geothermal": "geothermal",
}


class CnPowerPlants(Source):
    info = SourceInfo(
        id="cn_power_plants",
        title="WRI 全球电厂数据库 + 国家能源局/自然资源部重点能源矿产名录",
        publisher="World Resources Institute (WRI) / 国家能源局 / 自然资源部",
        homepage="https://datasets.wri.org/dataset/globalpowerplantdatabase",
        license="CC BY 4.0 / 公开统计资料",
        description="WRI 全球电厂数据库（v1.3.0）中国及台湾省大型电站坐标与装机容量，并补充2021年后投产的千万千瓦级水光风核枢纽与十四大煤炭/油气/关键矿产基地。",
        used_for=["地图资源图标（电厂、煤矿、油气田、金属与稀土矿）", "分省装机容量汇总"],
    )

    def fetch(self, force=False):
        self.download(WRI_URL, "global_power_plant_database.csv", force=force)

    def process(self):
        plants = []
        with open(self.raw_dir / "global_power_plant_database.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("country") not in ("CHN", "TWN"):
                    continue
                fuel = FUEL_MAP.get(r.get("primary_fuel"))
                if not fuel:
                    continue
                try:
                    cap = float(r["capacity_mw"])
                    lat = float(r["latitude"])
                    lon = float(r["longitude"])
                except (ValueError, KeyError):
                    continue
                plants.append({
                    "type": fuel,
                    "name": r.get("name") or "",
                    "lon": round(lon, 5),
                    "lat": round(lat, 5),
                    "value": round(cap, 1),
                    "owner": r.get("owner") or "",
                    "year": r.get("commissioning_year") or "",
                    "province": "台" if r.get("country") == "TWN" else None,
                    "source": "WRI v1.3.0",
                })

        extras = []
        with open(EXTRA_CSV, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                extras.append({
                    "type": r["type"],
                    "name": r["name"],
                    "province": r["province"],
                    "lon": float(r["lon"]),
                    "lat": float(r["lat"]),
                    "value": float(r["value"]),
                    "detail": r["detail"],
                    "source": r["source"],
                })
        print(f"    {len(plants)} WRI plants + {len(extras)} curated mega plants & mines")
        return {
            "vintage": "WRI v1.3.0 (2021) + 2024 重点能源矿产增补",
            "_files": ["global_power_plant_database.csv"],
            "plants": plants,
            "extras": extras,
        }
