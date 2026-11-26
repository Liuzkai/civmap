"""Terrarium elevation PNG tiles (AWS Open Data / Mapzen) for China & surrounding seas."""

from __future__ import annotations

import math

from ...core.png import decode_png
from ...core.source import Source, SourceInfo

Z = 5
TX_RANGE = range(22, 29)  # lon ~67.5..146.25
TY_RANGE = range(10, 15)  # lat ~11.18..55.78
STEP = 4  # 256 / 4 = 64 samples per tile edge (~10 km spacing)
URL_TPL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"


def _tile_lonlat(z: int, x: float, y: float) -> tuple[float, float]:
    n = 2 ** z
    lon = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
    return lon, lat


class CnEtopo(Source):
    info = SourceInfo(
        id="cn_etopo",
        title="Mapzen / AWS 全球高程与海底地形瓦片 (Terrarium)",
        publisher="AWS Open Data / Mapzen (SRTM + ETOPO1 + GEBCO)",
        homepage="https://registry.opendata.aws/terrain-tiles/",
        license="Public domain / ODbL / CC-BY",
        description="基于 AWS 公开地形瓦片（z=5，约 10 km 采样间隔）的陆地高程与海底水深数据。用于计算各六边形的海拔、地貌起伏与山体阴影。",
        used_for=["地形起伏（丘陵、山地、高山）", "山体阴影", "海洋与近海深度"],
    )

    def _rel(self, tx: int, ty: int) -> str:
        return f"z{Z}/{tx}_{ty}.png"

    def fetch(self, force=False):
        for tx in TX_RANGE:
            for ty in TY_RANGE:
                self.download(
                    URL_TPL.format(z=Z, x=tx, y=ty),
                    self._rel(tx, ty),
                    force=force,
                    expect_binary=True,
                )

    def process(self):
        lat, lon, alt = [], [], []
        files = []
        for tx in TX_RANGE:
            for ty in TY_RANGE:
                rel = self._rel(tx, ty)
                files.append(rel)
                w, h, rgb = decode_png((self.raw_dir / rel).read_bytes())
                for py in range(STEP // 2, h, STEP):
                    _, la = _tile_lonlat(Z, tx, ty + py / h)
                    if not (14.0 <= la <= 56.5):
                        continue
                    row_off = py * w * 3
                    for px in range(STEP // 2, w, STEP):
                        lo, _ = _tile_lonlat(Z, tx + px / w, ty)
                        if not (69.0 <= lo <= 141.0):
                            continue
                        j = row_off + px * 3
                        r, g, b = rgb[j], rgb[j + 1], rgb[j + 2]
                        elev = (r * 256.0 + g + b / 256.0) - 32768.0
                        lat.append(round(la, 4))
                        lon.append(round(lo, 4))
                        alt.append(int(round(elev)))
        print(f"    {len(alt)} elevation samples across {len(files)} tiles")
        return {
            "vintage": "AWS Terrain Tiles (Terrarium z=5, ~10 km sampling)",
            "_files": files,
            "lat": lat,
            "lon": lon,
            "alt": alt,
        }
