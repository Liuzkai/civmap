"""China wonders: UNESCO World Heritage Sites + 5A Scenic Areas + National Parks & Double First-Class universities."""

from __future__ import annotations

import csv
import json

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

WHC_URL = "https://data.unesco.org/api/explore/v2.1/catalog/datasets/whc001/exports/csv"
SCENIC_5A_URL = "https://loreroutes.com/data/china-5a-scenic-areas.csv"
EXTRA_CSV = ROOT / "pipeline" / "cn" / "curated" / "wonders_extra.csv"


class CnWondersSrc(Source):
    info = SourceInfo(
        id="cn_wonders_src",
        title="UNESCO 世界遗产 + 国家5A级景区 + 首批国家公园与双一流高校",
        publisher="联合国教科文组织 / 文旅部 / 国家林草局 / 教育部",
        homepage="https://whc.unesco.org/en/statesparties/cn",
        license="CC BY-SA 3.0 IGO / 公开名录",
        description="汇集联合国教科文组织中国世界遗产（含坐标与中文简介）、全国 5A 级旅游景区名录、首批 5 个国家公园以及全国顶尖双一流研究型大学与标志性文化工程。",
        used_for=["奇观（国家公园、世界遗产、5A景区、顶尖高校与超级工程）"],
    )

    def fetch(self, force=False):
        self.download(WHC_URL, "whc001.csv", force=force)
        self.download(SCENIC_5A_URL, "china-5a-scenic-areas.csv", force=force)

    def process(self):
        unesco = []
        with open(self.raw_dir / "whc001.csv", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                isos = [x.strip().lower() for x in (r.get("iso_codes") or "").split(",") if x.strip()]
                if "cn" not in isos:
                    continue
                raw_coord = (r.get("coordinates") or "").strip()
                lon = lat = None
                if raw_coord.startswith("{"):
                    try:
                        obj = json.loads(raw_coord)
                        ctype = obj.get("type")
                        pts = obj.get("coordinates") or []
                        if ctype == "Point" and len(pts) >= 2:
                            lon, lat = float(pts[0]), float(pts[1])
                        elif ctype == "MultiPoint" and pts:
                            cn_pts = [p for p in pts if len(p) >= 2 and 73 <= float(p[0]) <= 136 and 3 <= float(p[1]) <= 55]
                            chosen = cn_pts[0] if cn_pts else pts[0]
                            lon, lat = float(chosen[0]), float(chosen[1])
                    except (ValueError, TypeError, json.JSONDecodeError):
                        pass
                if lon is None or lat is None:
                    parts = raw_coord.split(",")
                    if len(parts) == 2:
                        try:
                            lat, lon = float(parts[0]), float(parts[1])
                        except ValueError:
                            continue
                    else:
                        continue
                unesco.append({
                    "id": f"whc-{r.get('id_no')}",
                    "name": r.get("name_zh") or r.get("name_en"),
                    "name_en": r.get("name_en"),
                    "category": r.get("category"),
                    "year": int(r["date_inscribed"]) if (r.get("date_inscribed") or "").isdigit() else None,
                    "lon": round(lon, 5),
                    "lat": round(lat, 5),
                    "desc": r.get("short_description_zh") or r.get("short_description_en") or "",
                })

        scenic_5a = []
        with open(self.raw_dir / "china-5a-scenic-areas.csv", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                try:
                    lat, lon = float(r["latitude"]), float(r["longitude"])
                except (ValueError, KeyError):
                    continue
                scenic_5a.append({
                    "slug": r.get("slug"),
                    "name": r.get("name_zh"),
                    "province_zh": r.get("province_zh"),
                    "city_zh": r.get("city_zh"),
                    "lon": round(lon, 5),
                    "lat": round(lat, 5),
                })

        with open(EXTRA_CSV, encoding="utf-8", newline="") as f:
            extras = list(csv.DictReader(f))

        print(f"    {len(unesco)} UNESCO sites, {len(scenic_5a)} 5A areas, {len(extras)} curated wonders")
        return {
            "vintage": "UNESCO WHC (2025) + 5A景区 + 国家公园 + 双一流高校",
            "_files": ["whc001.csv", "china-5a-scenic-areas.csv"],
            "unesco": unesco,
            "scenic_5a": scenic_5a,
            "extras": extras,
        }
