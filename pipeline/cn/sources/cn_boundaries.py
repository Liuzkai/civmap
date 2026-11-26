"""Official PRC administrative boundaries from Aliyun DataV GeoAtlas (province, prefecture, county, nine-dash line)."""

from __future__ import annotations

import csv
import json
import urllib.error
from concurrent.futures import ThreadPoolExecutor

from ...core.geo import geojson_lines, geojson_rings, load_geojson
from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

BASE = "https://geo.datav.aliyun.com/areas_v3/bound"
PROVINCES_CSV = ROOT / "pipeline" / "cn" / "curated" / "provinces.csv"
HEADERS = {"Referer": "https://datav.aliyun.com/portal/school/atlas/area_selector"}


class CnBoundaries(Source):
    info = SourceInfo(
        id="cn_boundaries",
        title="阿里云 DataV GeoAtlas 中国标准行政区划边界",
        publisher="阿里云 DataV / 高德开放平台（国家标准行政区划口径）",
        homepage="https://datav.aliyun.com/portal/school/atlas/area_selector",
        license="Public geo-visualization boundary data",
        description="包含全国 34 个省级行政区（含台湾省、香港、澳门、阿克塞钦、藏南地区及南海诸岛九段线）、330+ 地级市与 2800+ 区县级边界矢量。",
        used_for=["海陆与国界（含台湾与南海九段线）", "省级行政区边界", "区县级统计单元映射"],
    )

    def _dl(self, adcode: str | int, full: bool = True) -> dict | None:
        suf = "_full" if full else ""
        fn = f"{adcode}{suf}.json"
        try:
            p = self.download(f"{BASE}/{fn}", fn, headers=HEADERS)
            return json.loads(p.read_text(encoding="utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404) and full:
                return self._dl(adcode, full=False)
            return None

    def fetch(self, force=False):
        self.download(f"{BASE}/100000.json", "100000.json", force=force, headers=HEADERS)
        top_path = self.download(f"{BASE}/100000_full.json", "100000_full.json", force=force, headers=HEADERS)
        top = json.loads(top_path.read_text(encoding="utf-8"))
        provs = [f["properties"] for f in top["features"] if str(f["properties"].get("adcode")) != "100000_JD"]

        city_tasks = []
        for p in provs:
            ad = p["adcode"]
            if (p.get("childrenNum") or 0) <= 0:
                self._dl(ad, full=False)
                continue
            pd = self._dl(ad, full=True)
            if not pd:
                continue
            for cf in pd.get("features", []):
                cp = cf["properties"]
                if (cp.get("childrenNum") or 0) > 0 and cp.get("level") == "city":
                    city_tasks.append(cp["adcode"])

        if city_tasks:
            with ThreadPoolExecutor(max_workers=6) as ex:
                list(ex.map(lambda c: self._dl(c, full=True), city_tasks))

    def _load(self, rel: str) -> list[dict] | None:
        p = self.raw_dir / rel
        if not p.exists():
            return None
        return load_geojson(p)

    def process(self):
        with open(PROVINCES_CSV, encoding="utf-8") as f:
            prov_meta = {r["adcode"]: r for r in csv.DictReader(f)}

        files = ["100000.json", "100000_full.json"]
        nat_feats = self._load("100000.json") or []
        national_rings = [r for f in nat_feats for r in geojson_rings(f["geometry"])]

        top_feats = self._load("100000_full.json") or []
        provinces = []
        nine_dash = []
        prefectures = []
        counties = []

        for f in top_feats:
            p = f["properties"]
            ad = str(p.get("adcode"))
            if ad == "100000_JD":
                geom = f["geometry"]
                nine_dash.extend(geojson_lines(geom))
                for rg in geojson_rings(geom):
                    nine_dash.append(rg)
                continue
            meta = prov_meta.get(ad, {})
            fips = ad[:2]
            abbr = meta.get("abbr") or p["name"][:1]
            provinces.append({
                "adcode": ad,
                "fips": fips,
                "abbr": abbr,
                "name": meta.get("name") or p["name"],
                "short_name": meta.get("short_name") or p["name"],
                "center": p.get("center") or p.get("centroid"),
                "rings": geojson_rings(f["geometry"]),
            })

            if (p.get("childrenNum") or 0) <= 0:
                # Taiwan (710000): province polygon doubles as county fallback
                counties.append({
                    "geoid": ad,
                    "name": meta.get("name") or p["name"],
                    "city_adcode": ad,
                    "province_fips": fips,
                    "center": p.get("center") or p.get("centroid"),
                    "rings": geojson_rings(f["geometry"]),
                })
                continue

            pf_rel = f"{ad}_full.json"
            pfeats = self._load(pf_rel)
            if pfeats is None:
                continue
            files.append(pf_rel)

            for sf in pfeats:
                sp = sf["properties"]
                sad = str(sp.get("adcode"))
                slevel = sp.get("level")
                if slevel == "district" or sad[2:4] == "90":
                    # Municipality districts (11/12/31/50), HK/MO districts (81/82), or prov-direct counties (xx90xx)
                    counties.append({
                        "geoid": sad,
                        "name": sp["name"],
                        "city_adcode": ad if slevel == "district" else sad,
                        "province_fips": fips,
                        "center": sp.get("center") or sp.get("centroid"),
                        "rings": geojson_rings(sf["geometry"]),
                    })
                    continue

                prefectures.append({
                    "adcode": sad,
                    "name": sp["name"],
                    "province_fips": fips,
                    "center": sp.get("center") or sp.get("centroid"),
                    "rings": geojson_rings(sf["geometry"]),
                })

                cf_rel = f"{sad}_full.json"
                cfeats = self._load(cf_rel)
                if (sp.get("childrenNum") or 0) > 0 and cfeats is not None:
                    files.append(cf_rel)
                    for df in cfeats:
                        dp = df["properties"]
                        dad = str(dp.get("adcode"))
                        counties.append({
                            "geoid": dad,
                            "name": dp["name"],
                            "city_adcode": sad,
                            "province_fips": fips,
                            "center": dp.get("center") or dp.get("centroid"),
                            "rings": geojson_rings(df["geometry"]),
                        })
                else:
                    # Leaf prefecture city without county subdivisions (Dongguan, Zhongshan, Jiayuguan, Danzhou, Sansha)
                    counties.append({
                        "geoid": sad,
                        "name": sp["name"],
                        "city_adcode": sad,
                        "province_fips": fips,
                        "center": sp.get("center") or sp.get("centroid"),
                        "rings": geojson_rings(sf["geometry"]),
                    })

        print(f"    {len(provinces)} provinces, {len(prefectures)} prefectures, {len(counties)} counties, {len(nine_dash)} maritime lines")
        return {
            "vintage": "DataV GeoAtlas v3 (PRC standard boundaries)",
            "_files": sorted(set(files)),
            "provinces": provinces,
            "prefectures": prefectures,
            "counties": counties,
            "nine_dash": nine_dash,
            "national_rings": national_rings,
        }
