<div align="center">

# 🗺️ CivMap

### Real-World 4X Strategy Map Atlas — China & the United States

*Hex terrain, city yield banners, energy & mineral resources, trade routes, wonders, district specializations, and county-level thematic lenses — all synthesized from authoritative public data.*

**English** | [简体中文](./README.zh-CN.md)

[![Live Demo — China](https://img.shields.io/badge/Live_Demo-🇨🇳_China_Edition-c93b2b?style=for-the-badge)](https://liuzkai.github.io/civmap/cn.html)
[![Live Demo — US](https://img.shields.io/badge/Live_Demo-🇺🇸_US_Edition-2a4d8f?style=for-the-badge)](https://liuzkai.github.io/civmap/)
[![Author Homepage](https://img.shields.io/badge/Author-liuzkai.github.io-1f2937?style=for-the-badge&logo=githubpages&logoColor=white)](https://liuzkai.github.io/)

[![License: MIT](https://img.shields.io/badge/License-MIT-eab308.svg?style=flat-square)](./LICENSE)
[![Web: Zero Dependencies](https://img.shields.io/badge/Web-Vanilla_ES_Modules_%2B_Canvas_2D-0ea5e9.svg?style=flat-square)](#architecture)
[![Python 3.12+](https://img.shields.io/badge/Pipeline-Python_3.12%2B_Stdlib-3776ab.svg?style=flat-square&logo=python&logoColor=white)](#quick-start)
[![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-Live-22c55e?style=flat-square&logo=githubpages&logoColor=white)](https://liuzkai.github.io/civmap/)

<p>
  <a href="https://liuzkai.github.io/civmap/cn.html"><strong>Launch China Map ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://liuzkai.github.io/civmap/"><strong>Launch US Map ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://liuzkai.github.io/"><strong>Author Homepage ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="#quick-start">Quick Start</a>
  &nbsp;·&nbsp;
  <a href="#data-sources">Data Sources</a>
</p>

<img src="docs/images/hero.jpg" alt="CivMap — real-world geography rendered as a 4X strategy map with painted hex terrain, rivers, borders and city yield banners" width="100%">

</div>

> [!NOTE]
> Special thanks to [**Andrej Karpathy (@karpathy)**](https://github.com/karpathy), creator of the original [**usaciv**](https://karpathy.ai/usaciv) project — whose procedural Canvas 2D hex cartography engine and open-data pipeline made **CivMap** and the **China Edition** possible.

---

## ✨ Highlights

**CivMap** is an interactive data visualizer (not a game) that renders real contemporary China and the United States in the visual grammar of a turn-based 4X strategy map.

- **Zero-Dependency Static Frontend**: Pure ES modules + HTML5 Canvas 2D (`web/`), zero `npm`, zero frameworks, zero bundler — host anywhere (including GitHub Pages).
- **Procedural Cartographic Art**: Forests, croplands, wooded hills, snow-capped mountain ranges, basins, deserts, marshes, smoothed coastlines, rivers, highways, railways, ports, airports, and multi-hex city skylines drawn purely in code.
- **City View & District Specialization**: Click any city banner to inspect its economic yields (**Food / Production / Gold / Science / Culture**), citizen breakdown, industry **Location Quotients (LQ)** districts (Campus, Commercial Hub, Industrial Zone, Harbor, Theater Square, Aerodrome), peer cities, and hex footprint.
- **Interactive Thematic Lenses**: Colorize every county/district with a brushable histogram legend and transparent methodology caveats.
- **Full Provenance Almanac**: Every figure traces back to its original public publisher, checksum, and release date inside the in-app **Almanac** (`sources.json`).
- **One-Click Region Switcher**: Seamlessly toggle between **China Edition** (`cn.html`) and **US Edition** (`index.html`) directly from the map.

<br>

<table>
  <tr>
    <td width="50%"><img src="docs/images/east-coast.jpg" alt="Mid-zoom corridor view: highways, railroads, ports, universities, and city banners"></td>
    <td width="50%"><img src="docs/images/california.jpg" alt="Close-up terrain view: snowy peaks, agricultural valleys, coastal ports, and terrain transitions"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/rockies.jpg" alt="Mountain and basin geography with hill-shading and border styling"></td>
    <td width="50%"><img src="docs/images/lens-income.jpg" alt="County-level thematic lens with brushable histogram legend"></td>
  </tr>
</table>

---

## 🌍 Dual Editions at a Glance

| Dimension | 🇨🇳 China Edition ([Live](https://liuzkai.github.io/civmap/cn.html)) | 🇺🇸 US Edition ([Live](https://liuzkai.github.io/civmap/)) |
|---|---|---|
| **Entry Page & Data** | [`web/cn.html`](web/cn.html) · `web/data-cn/` | [`web/index.html`](web/index.html) · `web/data/` |
| **Projection & Grid** | China Albers Equal-Area (`EPSG:102025` / 25 km hex grid) + South China Sea nine-dash inset | Contiguous US Albers Equal-Area (25 km hex grid) |
| **Administrative Scope** | **34** provincial units (incl. Taiwan, Hong Kong, Macao), **345** prefecture/major cities, **2,875** counties | **48** contiguous states, **~385** metro areas (MSAs), **~3,100+** counties |
| **Lenses** | **11** thematic lenses (GDP per capita, population density, tertiary share, growth, topography, etc.) | **14** thematic lenses (income, degrees, poverty, growth, broadband, land cover, faith, disasters, etc.) |
| **Wonders & Landmarks** | **30** curated wonders (UNESCO World Heritage sites, 5A parks, C9 / Double First-Class universities, mega engineering) | **52** wonders (most-visited national parks, top R1 R&D universities, National Historic Landmarks) |
| **Resources & Infrastructure** | **15** resource types, highways, high-speed/trunk rail, major ports, hub airports, freight corridors | **14** resource types, Interstates, railroads, principal ports, busiest airports, FAF5 trade arcs |
| **UI Language** | Full Simplified Chinese localization (`web/js/i18n.js`) | English |

---

## 🚀 Quick Start

Pre-built datasets for both **China** (`web/data-cn/`) and **United States** (`web/data/`) are already committed in this repository, so you can launch the site immediately without downloading anything.

### Option 1: Instant Local Preview

Any static HTTP server works — for example with Python or [uv](https://docs.astral.sh/uv/):

```bash
# Using Python directly
python -m http.server -d web 8000

# Or via the project CLI (requires uv, fetches Python 3.12+ automatically)
uv run python -m pipeline serve --port 8765
```

Then open:
- **China Edition**: `http://127.0.0.1:8000/cn.html`
- **US Edition**: `http://127.0.0.1:8000/`

### Option 2: Rebuild Data Pipeline from Scratch

```bash
# Rebuild China dataset (fetch -> process -> build web/data-cn/*.json -> check)
uv run python -m pipeline --country cn all

# Rebuild US dataset (fetch -> process -> build web/data/*.json -> check)
uv run python -m pipeline --country us all

# Run the full unit test suite (standard library only)
uv run --no-project --python 3.12 python -m unittest discover -s tests
```

<details>
<summary><strong>More Pipeline CLI Commands</strong></summary>

```bash
uv run python -m pipeline --country cn list                 # List sources and builders in DAG order
uv run python -m pipeline --country cn fetch [source ...]   # Download raw files (cached in data/raw-cn/)
uv run python -m pipeline --country cn process [source ...] # Raw -> data/interim-cn/<source>.json
uv run python -m pipeline --country cn build [--deps]       # Interim -> web/data-cn/*.json
uv run python -m pipeline --country cn check                # Validate against docs/DATA_CONTRACTS.md
uv run python -m pipeline --country cn all --offline        # Rebuild using local cache only
```

</details>

---

## ⌨️ Controls & Navigation

| Action | Shortcut / Gesture |
|---|---|
| Pan map | Drag / `←` `↑` `→` `↓` / `W` `A` `S` `D` |
| Zoom | Mouse wheel / `+` `–` / Double-click / Pinch |
| Search cities & states/provinces | `/` or `Ctrl+K` (`⌘K`) |
| Cycle thematic lenses | `L` / `Shift+L` (or brush the legend histogram) |
| Toggle tile resources | `R` |
| Inspect city / province | Click any city banner or land tile |
| Keyboard & mouse help / Almanac | `?` / Top-bar **Almanac** button |
| Share view | Copy deep URL (state stored in hash) or export a **1600×900 PNG** card |

---

## 🏗️ Architecture

```text
civmap/
├── pipeline/
│   ├── core/               # Country registry, cached fetcher, Albers projections, 25km hex grid, IO
│   ├── sources/            # Data ingestors (US & China open-data adapters, auto-discovered)
│   ├── build/              # Dependency-ordered builders -> web/data*/*.json
│   └── check.py            # Schema & data-quality verification gate
├── tests/                  # Python stdlib unittest suite (182 tests)
├── docs/
│   ├── DATA_CONTRACTS.md   # Shared JSON contract between pipeline and browser
│   └── images/             # Showcase screenshots
└── web/
    ├── index.html          # US Edition entry
    ├── cn.html             # China Edition entry
    ├── css/                # Responsive dark cartographic UI styles
    ├── data/               # Pre-built US static JSON assets
    ├── data-cn/            # Pre-built China static JSON assets
    ├── dev/                # Procedural art gallery (/dev/art.html) & trailer studio
    └── js/
        ├── main.js         # App bootstrap
        ├── i18n.js         # Dual-country detection, localization & subpath switcher
        ├── render/         # Layered Canvas 2D map, hex terrain & procedural sprites
        ├── ui/             # Panels, brushable legend, Almanac, minimap
        ├── app/            # Extension API, search, URL state, PNG share composer
        └── ext/            # City View, Advisors & overlay extensions
```

---

## 📊 Data Sources

All data comes from public datasets requiring **no API keys**:

<details>
<summary><strong>🇨🇳 China Edition Sources (open & authoritative datasets)</strong></summary>

| Domain | Source / Publisher | Usage |
|---|---|---|
| **Administrative Boundaries** | DataV / National Geomatics Center & Natural Earth 1:10m | National border, South China Sea nine-dash line, 34 provinces, 2,875 counties |
| **Elevation & Relief** | NOAA ETOPO1 | Elevation, hill-shading, bathymetry |
| **Land Cover** | ESA WorldCover / MODIS / Natural Earth | Forest, cropland, grassland, barren, alpine biomes |
| **Demographics & Economy** | National Bureau of Statistics (NBS) / 7th Census & Statistical Yearbooks | Provincial & prefectural population, GDP, per-capita GDP, industrial structure, urbanization |
| **Energy & Mineral Resources** | WRI Global Power Plant Database & mineral inventories | Coal, hydro, nuclear, wind, solar plants; coal, iron, copper, oil & gas fields |
| **Infrastructure & Trade** | Natural Earth / OpenStreetMap / Port & Aviation Statistics | Expressways, high-speed & trunk rail, coastal/river ports, hub airports, freight arcs |
| **Wonders & Knowledge** | UNESCO World Heritage, Ministry of Culture & Tourism (5A), MOE Universities | Cultural & natural wonders, top universities, research hubs |

</details>

<details>
<summary><strong>🇺🇸 US Edition Sources (31 federal & public datasets)</strong></summary>

| Domain | Source / Publisher | Usage |
|---|---|---|
| **Geography & Elevation** | U.S. Census Cartographic Boundaries & Gazetteer, NOAA ETOPO1, USGS NLCD 2021, Natural Earth | Borders, coastlines, relief, land cover, roads, rail, rivers |
| **Economy & Demographics** | Census ACS 1-yr / 5-yr, Population Estimates, BEA CAGDP2, BLS QCEW | City/state yields, citizens breakdown, industry GDP, LQ districts, county lenses |
| **Energy & Resources** | EIA-860M, EIA Coal Production, MSHA Mines, EIA Tight Oil & Shale Gas Plays | Power plants, coal/metal mines, oil & gas plays |
| **Transport & Trade** | USACE Principal Ports, FAA Enplanements/Cargo, FHWA FAF5 | Ports, airports, interstate freight caravan routes |
| **Knowledge, Land & Civic** | DoD MIRTA/DMDC, NPS Parks & Landmarks, NCES IPEDS, NSF HERD, CDC PLACES, FEMA, NOAA, ARDA | Forts, wonders, universities, health/disaster/faith lenses |

</details>

> **Reading the Map Honestly:** Yields map real statistics onto 4X metaphors (**Gold** = GDP; **Food / Production / Science / Culture** = employment or output structure). Missing publisher data remains `null` (never coerced to `0`), and every thematic lens states its methodological caveats directly in its legend and the **Almanac**.

---

## 🙏 Acknowledgements

We extend our sincere gratitude to the original author and open-data communities:

- **Original Creator — [Andrej Karpathy (@karpathy)](https://github.com/karpathy):** Huge thanks for imagining, building, and open-sourcing [**usaciv**](https://karpathy.ai/usaciv) under the MIT License. CivMap builds directly upon his elegant zero-dependency Canvas 2D procedural map renderer, interactive city/advisor/lens UI, and reproducible Python standard-library data pipeline, extending them with multi-country abstraction and the full **China Edition**.
- **Open-Data Publishers:** Thanks to every public institution and open-data maintainer whose work powers the numbers behind the map — including the National Bureau of Statistics of China (NBS), DataV, Natural Earth, NOAA, USGS, U.S. Census Bureau, BEA, BLS, EIA, WRI, UNESCO, and more (full provenance is catalogued in the in-app **Almanac**).

---

## 📄 License

- Code in this repository is released under the [**MIT License**](./LICENSE) (preserving copyright to Andrej Karpathy for the original `usaciv` codebase and Liuzkai for CivMap & China Edition extensions).
- All terrain textures, icons, and banners are procedurally drawn in code; this project is not affiliated with or endorsed by any game publisher.
- Public datasets retain the licenses and attribution terms of their respective publishers.
