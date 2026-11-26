"""China civil airports (OurAirports + CAAC 2024) and principal ports (MOT 2024)."""

from __future__ import annotations

import csv

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

AIRPORTS_URL = "https://raw.githubusercontent.com/davidmegginson/ourairports-data/main/airports.csv"
CURATED = ROOT / "pipeline" / "cn" / "curated"


class CnAirports(Source):
    info = SourceInfo(
        id="cn_airports",
        title="民航局 2024 机场生产统计公报 + OurAirports 全球机场坐标库",
        publisher="中国民用航空局 (CAAC) / OurAirports",
        homepage="https://ourairports.com/data/",
        license="Public domain / CAAC 统计公报",
        description="结合 OurAirports 实时机场坐标与中国民用航空局 2024 年全国民用运输机场旅客吞吐量及货邮吞吐量排名（含港澳台主要机场）。",
        used_for=["地图机场图标", "商贸幕僚航空枢纽排行"],
    )

    def fetch(self, force=False):
        self.download(AIRPORTS_URL, "ourairports.csv", force=force)

    def process(self):
        coords_iata, coords_icao = {}, {}
        with open(self.raw_dir / "ourairports.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r.get("iso_country") not in ("CN", "HK", "MO", "TW"):
                    continue
                try:
                    lat = float(r["latitude_deg"])
                    lon = float(r["longitude_deg"])
                except (ValueError, KeyError):
                    continue
                if r.get("iata_code"):
                    coords_iata[r["iata_code"].strip()] = (lon, lat)
                if r.get("ident"):
                    coords_icao[r["ident"].strip()] = (lon, lat)

        airports = []
        with open(CURATED / "airports_caac.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                pos = coords_iata.get(r["iata"]) or coords_icao.get(r["icao"])
                if not pos:
                    continue
                airports.append({
                    "id": r["iata"],
                    "icao": r["icao"],
                    "name": r["name"],
                    "city": r["city"],
                    "province": r["province"],
                    "lon": round(pos[0], 5),
                    "lat": round(pos[1], 5),
                    "enplanements": int(r["passengers_2024"]),
                    "cargo_tons": int(r["cargo_tons_2024"]),
                    "hub": r["hub"] or None,
                    "year": 2024,
                })
        print(f"    {len(airports)} Chinese airports matched with OurAirports coordinates")
        return {
            "vintage": "CAAC 2024 机场公报 + OurAirports",
            "_files": ["ourairports.csv"],
            "airports": airports,
        }


class CnPorts(Source):
    info = SourceInfo(
        id="cn_ports",
        title="交通运输部 2024 全国主要港口货物与集装箱吞吐量",
        publisher="中华人民共和国交通运输部 (MOT)",
        homepage="https://www.mot.gov.cn/tongjishuju/",
        license="政府公开统计数据",
        description="2024 年全国沿海及长江、珠江内河主要港口货物吞吐量（吨）及集装箱吞吐量（标箱），含香港与台湾主要商港。",
        used_for=["地图港口图标", "商贸幕僚港口排名"],
    )

    def fetch(self, force=False):
        pass  # curated CSV in repository

    def process(self):
        with open(CURATED / "ports_mot.csv", encoding="utf-8", newline="") as f:
            ports = [
                {
                    "id": r["id"],
                    "name": r["name"],
                    "type": r["type"],
                    "province": r["province"],
                    "lon": float(r["lon"]),
                    "lat": float(r["lat"]),
                    "tons": int(r["tons_2024"]),
                    "teu": int(r["teu_2024"]),
                    "detail": r["detail"],
                    "year": 2024,
                }
                for r in csv.DictReader(f)
            ]
        print(f"    {len(ports)} major Chinese ports loaded")
        return {
            "vintage": "交通运输部 2024 港口统计",
            "_files": [],
            "ports": ports,
        }
