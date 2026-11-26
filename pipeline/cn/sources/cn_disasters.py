"""China natural hazards: USGS Earthquakes (M>=5.0), NOAA IBTrACS Typhoons, and MEM major disasters."""

from __future__ import annotations

import csv

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

USGS_URL = (
    "https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv"
    "&starttime=1975-01-01&endtime=2025-12-31"
    "&minlatitude=17&maxlatitude=55&minlongitude=72&maxlongitude=136&minmagnitude=5.0"
)
IBTRACS_URL = (
    "https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/"
    "v04r01/access/csv/ibtracs.WP.list.v04r01.csv"
)
MEM_CSV = ROOT / "pipeline" / "cn" / "curated" / "disasters_mem.csv"


class CnDisastersSrc(Source):
    info = SourceInfo(
        id="cn_disasters_src",
        title="USGS 地震目录 + NOAA IBTrACS 西北太平洋台风路径 + 应急管理部重特大灾害",
        publisher="USGS / NOAA NCEI / 中华人民共和国应急管理部",
        homepage="https://earthquake.usgs.gov/earthquakes/search/",
        license="Public domain / 应急管理部公报",
        description="1975年以来中国及周边5.0级以上地震目录、2000年以来进入中国近海/登陆台风轨迹，以及1998年以来重大洪涝、地震与低温雨雪灾害损失统计。",
        used_for=["自然灾害 Lens", "文化幕僚自然灾害分析面板"],
    )

    def fetch(self, force=False):
        self.download(USGS_URL, "usgs_eq_china.csv", force=force)
        self.download(IBTRACS_URL, "ibtracs_wp.csv", force=force)

    def process(self):
        quakes = []
        with open(self.raw_dir / "usgs_eq_china.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    lat, lon, mag = float(r["latitude"]), float(r["longitude"]), float(r["mag"])
                except (ValueError, KeyError):
                    continue
                quakes.append({
                    "id": r.get("id"),
                    "date": (r.get("time") or "")[:10],
                    "lat": round(lat, 4),
                    "lon": round(lon, 4),
                    "mag": round(mag, 1),
                    "place": r.get("place") or "",
                })

        # Group IBTrACS >= 2000 tracks near China coast/mainland (lon 100..126, lat 16..42)
        storms: dict[str, dict] = {}
        with open(self.raw_dir / "ibtracs_wp.csv", encoding="utf-8", errors="ignore", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            next(reader)  # units row
            idx = {h: i for i, h in enumerate(header)}
            i_sid, i_sea, i_name, i_time, i_lat, i_lon, i_wind = (
                idx["SID"], idx["SEASON"], idx["NAME"], idx["ISO_TIME"], idx["LAT"], idx["LON"], idx["WMO_WIND"]
            )
            for row in reader:
                if len(row) <= i_wind:
                    continue
                try:
                    season = int(row[i_sea])
                    if season < 2000:
                        continue
                    lat = float(row[i_lat])
                    lon = float(row[i_lon])
                except ValueError:
                    continue
                if not (16.0 <= lat <= 42.0 and 100.0 <= lon <= 125.0):
                    continue
                wind = int(float(row[i_wind])) if row[i_wind].strip() else 0
                sid = row[i_sid]
                st = storms.setdefault(
                    sid,
                    {
                        "id": sid,
                        "season": season,
                        "name": row[i_name].strip() or sid,
                        "date": row[i_time][:10],
                        "max_wind": wind,
                        "pts": [],
                    },
                )
                if wind > st["max_wind"]:
                    st["max_wind"] = wind
                st["pts"].append((round(lon, 2), round(lat, 2)))

        typhoons = [s for s in storms.values() if s["max_wind"] >= 45]  # Tropical storm+ near China
        with open(MEM_CSV, encoding="utf-8", newline="") as f:
            mem = list(csv.DictReader(f))

        print(f"    {len(quakes)} earthquakes (M>=5), {len(typhoons)} typhoons near China (>=2000), {len(mem)} MEM major events")
        return {
            "vintage": "USGS (1975–2025) + NOAA IBTrACS (2000–2025) + 应急管理部",
            "_files": ["usgs_eq_china.csv", "ibtracs_wp.csv"],
            "quakes": quakes,
            "typhoons": typhoons,
            "mem_events": mem,
        }
