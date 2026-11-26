"""Domestic inter-provincial freight corridors anchored to NBS provincial freight statistics."""

from __future__ import annotations

import csv

from ...core.paths import ROOT
from ...core.source import Source, SourceInfo

CURATED = ROOT / "pipeline" / "cn" / "curated"


class CnTradeSrc(Source):
    info = SourceInfo(
        id="cn_trade_src",
        title="国家统计局分省货运量与国家综合立体交通网主骨架走廊",
        publisher="中华人民共和国国家统计局 / 交通运输部",
        homepage="https://www.stats.gov.cn/sj/ndsj/",
        license="政府公开统计资料",
        description="基于国家统计局分省铁路、公路、水运货运量规模及国家综合立体交通网主骨架通道整理的省际重点货运走廊流量估算。",
        used_for=["地图商贸走廊连线", "商贸幕僚面板"],
    )

    def fetch(self, force=False):
        pass

    def process(self):
        with open(CURATED / "trade_corridors.csv", encoding="utf-8", newline="") as f:
            corridors = list(csv.DictReader(f))
        print(f"    {len(corridors)} domestic freight corridors loaded")
        return {
            "vintage": "2024 中国统计年鉴货运通道估算",
            "_files": [],
            "corridors": corridors,
        }
