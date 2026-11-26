"""Tests for China Albers projection, PNG decoding, country parameterization, and check validation."""

from __future__ import annotations

import struct
import unittest
import zlib

from pipeline import check
from pipeline.core import paths, store
from pipeline.core.geo import CHINA_ALBERS, Albers, MapProjection
from pipeline.core.png import decode_png


def _png_chunk(tag: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def _encode_png(width: int, height: int, color_type: int, scanlines: bytes, palette: bytes | None = None) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    parts = [b"\x89PNG\r\n\x1a\n", _png_chunk(b"IHDR", ihdr)]
    if palette is not None:
        parts.append(_png_chunk(b"PLTE", palette))
    parts.append(_png_chunk(b"IDAT", zlib.compress(scanlines)))
    parts.append(_png_chunk(b"IEND", b""))
    return b"".join(parts)


class TestChinaAlbers(unittest.TestCase):
    def test_china_albers_roundtrip(self):
        albers = Albers(**CHINA_ALBERS)
        pts = [
            ("Beijing", 116.4074, 39.9042),
            ("Taipei", 121.5654, 25.0330),
            ("Urumqi", 87.6168, 43.8256),
            ("Zengmu", 112.25, 3.97),
        ]
        for name, lon, lat in pts:
            x, y = albers(lon, lat)
            r_lon, r_lat = albers.inverse(x, y)
            self.assertAlmostEqual(lon, r_lon, places=5, msg=name)
            self.assertAlmostEqual(lat, r_lat, places=5, msg=name)

    def test_map_projection_to_dict(self):
        mp = MapProjection(min_x=-2500.0, max_y=2100.0, margin=200.0, **CHINA_ALBERS)
        d = mp.to_dict()
        for k, v in CHINA_ALBERS.items():
            self.assertEqual(d[k], v)


class TestPngDecoder(unittest.TestCase):
    def test_rgb_with_all_filters(self):
        # 2x5 RGB image exercising filters 0..4 cleanly
        w, h = 2, 5
        rows = [
            [(10, 20, 30), (40, 50, 60)],
            [(15, 25, 35), (50, 60, 70)],
            [(100, 110, 120), (130, 140, 150)],
            [(90, 80, 70), (60, 50, 40)],
            [(120, 130, 140), (200, 210, 220)],
        ]
        raw_rows = [bytes([b for px in r for b in px]) for r in rows]
        scanlines = bytearray()
        prev = bytes(w * 3)
        bpp = 3
        for y, row in enumerate(raw_rows):
            ftype = y % 5
            scanlines.append(ftype)
            for i in range(len(row)):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                if ftype == 0:
                    val = row[i]
                elif ftype == 1:
                    val = (row[i] - a) & 0xFF
                elif ftype == 2:
                    val = (row[i] - b) & 0xFF
                elif ftype == 3:
                    val = (row[i] - ((a + b) >> 1)) & 0xFF
                else:
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                    val = (row[i] - pr) & 0xFF
                scanlines.append(val)
            prev = row
        w_out, h_out, rgb = decode_png(_encode_png(w, h, 2, bytes(scanlines)))
        self.assertEqual((w_out, h_out), (w, h))
        self.assertEqual(rgb, b"".join(raw_rows))

    def test_grayscale_rgba_and_palette(self):
        # Grayscale (type 0)
        _, _, g_rgb = decode_png(_encode_png(2, 1, 0, bytes([0, 42, 200])))
        self.assertEqual(g_rgb, bytes([42, 42, 42, 200, 200, 200]))
        # RGBA (type 6) strips alpha
        _, _, a_rgb = decode_png(_encode_png(2, 1, 6, bytes([0, 1, 2, 3, 255, 9, 8, 7, 128])))
        self.assertEqual(a_rgb, bytes([1, 2, 3, 9, 8, 7]))
        # Indexed PLTE (type 3)
        pal = bytes([10, 20, 30, 200, 100, 50])
        _, _, p_rgb = decode_png(_encode_png(2, 1, 3, bytes([0, 1, 0]), palette=pal))
        self.assertEqual(p_rgb, bytes([200, 100, 50, 10, 20, 30]))


class TestCountryPaths(unittest.TestCase):
    def tearDown(self):
        paths.set_country("us")

    def test_switch_country_syncs_aliases(self):
        paths.set_country("cn")
        self.assertEqual(paths.COUNTRY, "cn")
        self.assertEqual(paths.WEB_DATA.name, "data-cn")
        self.assertEqual(store.WEB_DATA, paths.WEB_DATA)
        self.assertEqual(store.INTERIM, paths.INTERIM)
        paths.set_country("us")
        self.assertEqual(paths.WEB_DATA.name, "data")
        self.assertEqual(store.WEB_DATA, paths.WEB_DATA)


class TestCheckValidation(unittest.TestCase):
    def tearDown(self):
        paths.set_country("us")

    def test_built_datasets_pass_checks(self):
        us_dir = paths.WEB / "data"
        if (us_dir / "world.json").exists():
            paths.set_country("us")
            rep = check.run(us_dir, paths.DATA / "interim", quiet=True, country="us")
            self.assertEqual(rep.failed, 0)
        cn_dir = paths.WEB / "data-cn"
        if (cn_dir / "world.json").exists():
            paths.set_country("cn")
            rep = check.run(cn_dir, paths.DATA / "interim-cn", quiet=True, country="cn")
            self.assertEqual(rep.failed, 0)


if __name__ == "__main__":
    unittest.main()
