"""China sources.json catalog generated from China source registry and manifests/curated files."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from ...core.fetch import read_manifest
from ...core.paths import ROOT
from ...core.store import load_interim_payload, write_web
from ..sources import SOURCES

REQUIRES: list[str] = []
PRODUCES = ["sources.json"]
RUN_LAST = True

CURATED_FALLBACK = {
    "cn_ports": "pipeline/cn/curated/ports_mot.csv",
    "cn_trade_src": "pipeline/cn/curated/trade_corridors.csv",
}


def _local_file_entry(rel: str) -> dict:
    p = ROOT / rel
    data = p.read_bytes()
    return {
        "file": rel,
        "url": f"curated://{rel}",
        "retrieved": datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat(timespec="seconds"),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def build() -> None:
    out = []
    for s in SOURCES:
        try:
            payload = load_interim_payload(s.id)
        except FileNotFoundError:
            payload = {}
        manifest = read_manifest(s.id)
        used = payload.get("files")
        names = sorted(manifest) if used is None else [f for f in sorted(used) if f in manifest]
        files = [
            {"file": name, "url": m["url"], "retrieved": m["retrieved"], "sha256": m["sha256"], "bytes": m["bytes"]}
            for name in names
            for m in [manifest[name]]
        ]
        if not files and s.id in CURATED_FALLBACK:
            files = [_local_file_entry(CURATED_FALLBACK[s.id])]
        out.append({**s.info.to_dict(), "vintage": payload.get("vintage"), "files": files})
    write_web("sources.json", out)
