"""Well-known project directories, parameterized by country ("us" or "cn")."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
WEB = ROOT / "web"

COUNTRY = "us"
RAW = DATA / "raw"  # untouched downloads, one folder per source (git-ignored)
INTERIM = DATA / "interim"  # per-source cleaned JSON (git-ignored)
WEB_DATA = WEB / "data"  # what the browser loads

COUNTRIES = {
    "us": ("raw", "interim", "data"),
    "cn": ("raw-cn", "interim-cn", "data-cn"),
}


def set_country(country: str) -> None:
    """Switch active data directories for `country` ('us' or 'cn').

    Also syncs module-level path aliases in already-imported pipeline modules so
    both `paths.WEB_DATA` and `unittest.mock.patch.object(store, ...)` work.
    """
    global COUNTRY, RAW, INTERIM, WEB_DATA
    if country not in COUNTRIES:
        raise ValueError(f"unknown country {country!r}; expected one of {sorted(COUNTRIES)}")
    raw_dir, interim_dir, web_dir = COUNTRIES[country]
    COUNTRY = country
    RAW = DATA / raw_dir
    INTERIM = DATA / interim_dir
    WEB_DATA = WEB / web_dir
    for mod_name, attrs in (
        ("pipeline.core.store", {"INTERIM": INTERIM, "WEB_DATA": WEB_DATA}),
        ("pipeline.core.fetch", {"RAW": RAW}),
        ("pipeline.core.source", {"RAW": RAW}),
        ("pipeline.__main__", {"INTERIM": INTERIM, "WEB_DATA": WEB_DATA}),
        ("pipeline.check", {"INTERIM": INTERIM, "WEB_DATA": WEB_DATA}),
    ):
        mod = sys.modules.get(mod_name)
        if mod is not None:
            for k, v in attrs.items():
                setattr(mod, k, v)
    main_mod = sys.modules.get("__main__")
    if main_mod is not None and getattr(main_mod, "__package__", None) == "pipeline":
        main_mod.INTERIM = INTERIM
        main_mod.WEB_DATA = WEB_DATA
