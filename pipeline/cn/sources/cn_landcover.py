"""Esri / Impact Observatory Sentinel-2 10m Land Cover (PNG tiles via ArcGIS ImageServer)."""

from __future__ import annotations

from ...core.png import decode_png
from ...core.source import Source, SourceInfo

LON_MIN, LON_MAX = 70.0, 140.0
LAT_MIN, LAT_MAX = 15.0, 56.0
TILE_W, TILE_H = 1400, 820  # 2x2 grid -> 2800x1640 (~0.025 deg ≈ 2.5 km pixels)
TILES = [
    ("sw", 70.0, 15.0, 105.0, 35.5),
    ("se", 105.0, 15.0, 140.0, 35.5),
    ("nw", 70.0, 35.5, 105.0, 56.0),
    ("ne", 105.0, 35.5, 140.0, 56.0),
]

BASE = (
    "https://ic.imagery1.arcgis.com/arcgis/rest/services/"
    "Sentinel2_10m_LandCover/ImageServer/exportImage"
)

# Verified exact RGB values from Esri Sentinel-2 10m Land Cover Cartographic Renderer
PALETTE = [
    ((26, 91, 171), "w"),   # Water
    ((53, 130, 33), "f"),   # Trees / Forest
    ((135, 209, 158), "v"), # Flooded vegetation / Wetland
    ((255, 219, 92), "c"),  # Crops
    ((237, 2, 42), "u"),    # Built area / Urban
    ((237, 233, 228), "b"), # Bare ground
    ((242, 250, 255), "i"), # Snow / Ice
    ((239, 207, 168), "r"), # Rangeland (grass / scrub)
    ((200, 200, 200), "."), # Clouds / NoData
    ((0, 0, 0), "."),       # Mask / NoData
]

CLASSES = {
    "w": "水体",
    "f": "森林",
    "v": "湿地",
    "c": "耕地",
    "u": "建成区",
    "b": "裸地与戈壁",
    "i": "冰雪",
    "r": "草地与灌丛",
}


def _nearest_code(r: int, g: int, b: int) -> str:
    best_c, best_d = ".", 10**9
    for (pr, pg, pb), code in PALETTE:
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < best_d:
            best_d = d
            best_c = code
            if d == 0:
                break
    return best_c


class CnLandcover(Source):
    info = SourceInfo(
        id="cn_landcover",
        title="Esri / Impact Observatory Sentinel-2 10m 全球地表覆盖",
        publisher="Esri / Impact Observatory (Sentinel-2)",
        homepage="https://livingatlas.arcgis.com/landcover/",
        license="CC BY 4.0",
        description="基于欧空局哨兵二号（Sentinel-2）10米影像的土地利用分类（经重采样至约 2.5 km 网格），用于判定森林、耕地、草地灌丛、荒漠、湿地与城市建成区占比。",
        used_for=["六边形土地覆盖（生物群系）", "森林/耕地/草地/建成区比例"],
    )

    def fetch(self, force=False):
        for tag, x0, y0, x1, y1 in TILES:
            url = (
                f"{BASE}?bbox={x0},{y0},{x1},{y1}&bboxSR=4326&imageSR=4326"
                f"&size={TILE_W},{TILE_H}&format=png&interpolation=RSP_NearestNeighbor&f=image"
            )
            self.download(url, f"s2_lc_{tag}.png", force=force, expect_binary=True)

    def process(self):
        cols = TILE_W * 2
        rows_n = TILE_H * 2
        grid_rows = [bytearray(b"." * cols) for _ in range(rows_n)]
        lut: dict[tuple[int, int, int], int] = {}
        files = []

        # NW = top-left (rows 0..TILE_H-1, cols 0..TILE_W-1)
        # NE = top-right (rows 0..TILE_H-1, cols TILE_W..cols-1)
        # SW = bottom-left (rows TILE_H..rows_n-1, cols 0..TILE_W-1)
        # SE = bottom-right (rows TILE_H..rows_n-1, cols TILE_W..cols-1)
        offsets = {"nw": (0, 0), "ne": (0, TILE_W), "sw": (TILE_H, 0), "se": (TILE_H, TILE_W)}
        for tag, _, _, _, _ in TILES:
            fn = f"s2_lc_{tag}.png"
            files.append(fn)
            w, h, rgb = decode_png((self.raw_dir / fn).read_bytes())
            if w != TILE_W or h != TILE_H:
                raise ValueError(f"{fn}: expected {TILE_W}x{TILE_H}, got {w}x{h}")
            ry0, cx0 = offsets[tag]
            for y in range(h):
                row_buf = grid_rows[ry0 + y]
                base = y * w * 3
                for x in range(w):
                    j = base + x * 3
                    key = (rgb[j], rgb[j + 1], rgb[j + 2])
                    ch = lut.get(key)
                    if ch is None:
                        ch = ord(_nearest_code(*key))
                        lut[key] = ch
                    row_buf[cx0 + x] = ch

        dlon = (LON_MAX - LON_MIN) / cols
        dlat = -(LAT_MAX - LAT_MIN) / rows_n
        return {
            "vintage": "Esri Sentinel-2 10m Land Cover (~2.5 km grid)",
            "_files": files,
            "lon0": LON_MIN + dlon / 2,
            "dlon": dlon,
            "lat0": LAT_MAX + dlat / 2,
            "dlat": dlat,
            "cols": cols,
            "rows_n": rows_n,
            "classes": CLASSES,
            "rows": [r.decode("ascii") for r in grid_rows],
        }
