"""Natural Earth 1:50m countries and 1:10m rivers/lakes/roads/railroads for China."""

from ...core.geo import bbox_intersects, geojson_lines, geojson_rings, load_geojson
from ...core.source import Source, SourceInfo

TAG = "v5.1.2"
BASE = f"https://raw.githubusercontent.com/nvkelso/natural-earth-vector/{TAG}/geojson"
BBOX = (68.0, 14.0, 142.0, 57.0)
OWN_ADM0 = {"CHN", "TWN", "HKG", "MAC"}


class CnNaturalEarth(Source):
    info = SourceInfo(
        id="cn_natural_earth",
        title="Natural Earth 1:50m 国界与 1:10m 河湖水系",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Public domain",
        description=f"周边国家陆地轮廓（雾化显示）以及 1:10m 主要江河与湖泊水系，版本固定为 {TAG}。",
        used_for=["周边国家陆地轮廓", "湖泊", "主要河流"],
    )

    FILES = ["ne_50m_admin_0_countries", "ne_10m_lakes", "ne_10m_rivers_lake_centerlines"]

    def _path(self, name):
        return f"{TAG}/{name}.geojson"

    def fetch(self, force=False):
        for name in self.FILES:
            self.download(f"{BASE}/{name}.geojson", self._path(name), force=force)

    def _features(self, name):
        return load_geojson(self.raw_dir / self._path(name))

    def process(self):
        countries = []
        for f in self._features("ne_50m_admin_0_countries"):
            if f["properties"].get("ADM0_A3") in OWN_ADM0:
                continue
            rings = [r for r in geojson_rings(f["geometry"]) if bbox_intersects(r, BBOX)]
            if rings:
                countries.append({"name": f["properties"]["ADMIN"], "rings": rings})
        lakes = []
        for f in self._features("ne_10m_lakes"):
            p = f["properties"]
            if (p.get("scalerank") or 10) > 6:
                continue
            rings = geojson_rings(f["geometry"])
            if rings and bbox_intersects(rings[0], BBOX):
                lakes.append({"name": p.get("name"), "rings": rings})
        rivers = []
        for f in self._features("ne_10m_rivers_lake_centerlines"):
            p = f["properties"]
            for line in geojson_lines(f["geometry"]):
                if bbox_intersects(line, BBOX):
                    rivers.append(
                        {"name": p.get("name"), "rank": p.get("scalerank", 10), "featurecla": p.get("featurecla"), "line": line}
                    )
        return {
            "vintage": f"Natural Earth {TAG} (1:50m / 1:10m)",
            "_files": [self._path(n) for n in self.FILES],
            "countries": countries,
            "lakes": lakes,
            "rivers": rivers,
        }


class CnNaturalEarthRoads(Source):
    info = SourceInfo(
        id="cn_natural_earth_roads",
        title="Natural Earth 1:10m 公路与铁路干线",
        publisher="Natural Earth",
        homepage="https://www.naturalearthdata.com/",
        license="Public domain",
        description=f"Natural Earth {TAG} 1:10m 国家级高速公路、主干公路与铁路干线矢量，用于地图交通连线示意。",
        used_for=["高速公路与国道干线", "铁路干线"],
    )

    FILES = ["ne_10m_roads", "ne_10m_railroads"]

    def _path(self, name):
        return f"{TAG}/{name}.geojson"

    def fetch(self, force=False):
        for name in self.FILES:
            self.download(f"{BASE}/{name}.geojson", self._path(name), force=force)

    def process(self):
        roads, rail = [], []
        for f in load_geojson(self.raw_dir / self._path("ne_10m_roads")):
            p = f["properties"]
            if p.get("featurecla") == "Ferry" or p.get("type") == "Ferry Route":
                continue
            lines = [ln for ln in geojson_lines(f["geometry"]) if bbox_intersects(ln, BBOX)]
            if not lines:
                continue
            roads.append({
                "level": p.get("level") or None,
                "type": p.get("type") or None,
                "name": (str(p.get("name")).strip() or None) if p.get("name") not in (None, "") else None,
                "expressway": 1 if p.get("expressway") == 1 else 0,
                "scalerank": p.get("scalerank"),
                "lines": [[(round(x, 4), round(y, 4)) for x, y in ln] for ln in lines],
            })
        for f in load_geojson(self.raw_dir / self._path("ne_10m_railroads")):
            p = f["properties"]
            lines = [ln for ln in geojson_lines(f["geometry"]) if bbox_intersects(ln, BBOX)]
            if lines:
                rail.append({
                    "scalerank": p.get("scalerank"),
                    "category": p.get("category"),
                    "lines": [[(round(x, 4), round(y, 4)) for x, y in ln] for ln in lines],
                })
        print(f"    {len(roads)} road features, {len(rail)} rail features in China map window")
        return {
            "vintage": f"Natural Earth {TAG} (1:10m)",
            "_files": [self._path(n) for n in self.FILES],
            "roads": roads,
            "rail": rail,
        }
