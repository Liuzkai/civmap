"""Minimal standard-library PNG decoder (8-bit grayscale, RGB, RGBA, and indexed PLTE)."""

from __future__ import annotations

import struct
import zlib

_SIG = b"\x89PNG\r\n\x1a\n"


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data: bytes) -> tuple[int, int, bytes]:
    """Decode an 8-bit non-interlaced PNG into `(width, height, rgb_bytes)`."""
    if not data.startswith(_SIG):
        raise ValueError("not a PNG file")
    pos = len(_SIG)
    width = height = 0
    bit_depth = color_type = interlace = 0
    palette: list[tuple[int, int, int]] = []
    idat = bytearray()

    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
        pos += 8
        chunk = data[pos : pos + length]
        pos += length + 4  # skip CRC
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", chunk)
            if bit_depth != 8 or comp != 0 or filt != 0 or interlace != 0:
                raise ValueError(
                    f"unsupported PNG format bit_depth={bit_depth} comp={comp} filt={filt} interlace={interlace}"
                )
        elif ctype == b"PLTE":
            palette = [(chunk[i], chunk[i + 1], chunk[i + 2]) for i in range(0, len(chunk), 3)]
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break

    if width <= 0 or height <= 0:
        raise ValueError("missing or invalid IHDR")
    bpp_map = {0: 1, 2: 3, 3: 1, 6: 4}
    if color_type not in bpp_map:
        raise ValueError(f"unsupported PNG color_type={color_type}")
    bpp = bpp_map[color_type]

    raw = zlib.decompress(bytes(idat))
    stride = width * bpp
    expected = height * (1 + stride)
    if len(raw) != expected:
        raise ValueError(f"decompressed PNG size {len(raw)} != expected {expected}")

    recon = bytearray(height * stride)
    prev = bytearray(stride)
    for y in range(height):
        src_off = y * (1 + stride)
        ftype = raw[src_off]
        row = bytearray(raw[src_off + 1 : src_off + 1 + stride])
        if ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + _paeth(a, b, c)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"unknown PNG filter type {ftype}")
        recon[y * stride : (y + 1) * stride] = row
        prev = row

    if color_type == 2:
        return width, height, bytes(recon)

    out = bytearray(width * height * 3)
    if color_type == 6:
        out[0::3] = recon[0::4]
        out[1::3] = recon[1::4]
        out[2::3] = recon[2::4]
    elif color_type == 0:
        out[0::3] = recon
        out[1::3] = recon
        out[2::3] = recon
    elif color_type == 3:
        if not palette:
            raise ValueError("indexed PNG missing PLTE")
        for i, idx in enumerate(recon):
            r, g, b = palette[idx]
            j = i * 3
            out[j] = r
            out[j + 1] = g
            out[j + 2] = b
    return width, height, bytes(out)
