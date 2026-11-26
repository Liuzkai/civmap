<div align="center">

# 🗺️ CivMap · 文明地图

### 用真实公开数据绘制的 4X 策略风格中国与美国地图

*六边形山河地貌、城市产出横幅、能源矿产资源、交通贸易航线、奇观地标、产业专业化城区与区县专题图层 — 全部源自公开权威统计与地理数据。*

[English](./README.md) | **简体中文**

[![在线预览 — 中国版](https://img.shields.io/badge/在线预览-🇨🇳_中国文明地图-c93b2b?style=for-the-badge)](https://liuzkai.github.io/civmap/cn.html)
[![在线预览 — 美国版](https://img.shields.io/badge/在线预览-🇺🇸_美国文明地图-2a4d8f?style=for-the-badge)](https://liuzkai.github.io/civmap/)
[![作者主页](https://img.shields.io/badge/作者主页-liuzkai.github.io-1f2937?style=for-the-badge&logo=githubpages&logoColor=white)](https://liuzkai.github.io/)

[![License: MIT](https://img.shields.io/badge/License-MIT-eab308.svg?style=flat-square)](./LICENSE)
[![Web: Zero Dependencies](https://img.shields.io/badge/纯前端-原生_ES_模块_%2B_Canvas_2D-0ea5e9.svg?style=flat-square)](#项目架构)
[![Python 3.12+](https://img.shields.io/badge/数据管线-Python_3.12%2B_标准库-3776ab.svg?style=flat-square&logo=python&logoColor=white)](#快速开始)
[![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-Live-22c55e?style=flat-square&logo=githubpages&logoColor=white)](https://liuzkai.github.io/civmap/cn.html)

<p>
  <a href="https://liuzkai.github.io/civmap/cn.html"><strong>🇨🇳 立即体验中国地图 ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://liuzkai.github.io/civmap/"><strong>🇺🇸 体验美国地图 ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="https://liuzkai.github.io/"><strong>访问作者主页 ↗</strong></a>
  &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a>
  &nbsp;·&nbsp;
  <a href="#数据来源">数据来源</a>
</p>

<img src="docs/images/hero.jpg" alt="CivMap 4X 策略风格六边形真实数据地图总览：手绘风格六边形地形、河流、疆界与城市产出横幅" width="100%">

</div>

> [!NOTE]
> 特别感谢原作者 [**Andrej Karpathy (@karpathy)**](https://github.com/karpathy) 创作并开源了 [**usaciv**](https://karpathy.ai/usaciv) 项目——正是他构建的零依赖 Canvas 2D 程序化六边形地图引擎与可复现公开数据管线，为 **CivMap** 与 **中国文明地图** 的诞生奠定了坚实基础。

---

## ✨ 核心特性

**CivMap** 是一个用回合制 4X 策略游戏视觉语言呈现真实世界地理与经济社会数据的交互式地图项目（数据可视化工具，而非游戏）：

- **纯静态零依赖前端**：基于原生 ES Modules 与 HTML5 Canvas 2D 构建（位于 `web/`），无需 `npm`、无需框架、无需打包构建，可直接托管于 GitHub Pages 等任意静态空间。
- **全代码程序化绘景**：森林、耕地、山地森林、雪峰山脉、盆地荒漠、湿地、平滑海岸线、水系河流、公路铁路、港口机场以及多格城市天际线，全部由代码实时/离屏绘制。
- **城市面板与产业城区（Districts）**：点击任意城市横幅，即可查看 **粮食 / 生产力 / 金币 / 科技 / 文化** 五维产出、人口结构小人阵列、基于产业区位熵（LQ）计算的真实专业化城区（学院、商业中心、工业区、港口、剧院广场、航空港等）、同类城市对比及都市区六边形范围。
- **多维区县专题图层（Lenses）**：支持直方图色阶拖拽/悬停筛选，附带透明的口径说明与缺失值提示。
- **完整的数据年鉴（Almanac）**：每个数值均可溯源至原始公开数据集、下载校验摘要与发布周期（`sources.json`）。
- **中 / 美双图一键切换**：可在页面内一键无缝切换 **中国版**（`cn.html`）与 **美国版**（`index.html`）。

<br>

<table>
  <tr>
    <td width="50%"><img src="docs/images/east-coast.jpg" alt="中焦距都市走廊视图：高速公路、铁路、港口、高校与城市横幅"></td>
    <td width="50%"><img src="docs/images/california.jpg" alt="近距离地形视图：雪山山脉、河谷农田、沿海港口与海岸线过渡"></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/images/rockies.jpg" alt="山地与盆地地貌：地形阴影与边界绘制效果"></td>
    <td width="50%"><img src="docs/images/lens-income.jpg" alt="区县级专题图层视图：支持悬停筛选的直方图图例"></td>
  </tr>
</table>

---

## 🌍 中国版 & 美国版对比一览

| 维度 | 🇨🇳 中国文明地图（[在线预览](https://liuzkai.github.io/civmap/cn.html)） | 🇺🇸 美国文明地图（[在线预览](https://liuzkai.github.io/civmap/)） |
|---|---|---|
| **入口与数据目录** | [`web/cn.html`](web/cn.html) · `web/data-cn/` | [`web/index.html`](web/index.html) · `web/data/` |
| **地图投影与网格** | 中国 Albers 等面积投影（25 km 六边形网格）+ 南海九段线附图 | 美国本土 Albers 等面积投影（25 km 六边形网格） |
| **行政覆盖范围** | **34** 个省级行政区（含港澳台）、**345** 座地级及以上城市、**2,875** 个区县单元 | **48** 个本土州、**约 385** 个都市区（MSA）、**约 3,100+** 个县 |
| **专题图层** | **11** 套专题图层（人均 GDP、人口密度、第三产业占比、人口增速、地形地貌等） | **14** 套专题图层（家庭收入、学历、贫困率、宽带、土地覆盖、灾害、健康等） |
| **奇观地标** | **30** 座精选奇观（UNESCO 世界遗产、5A 景区、重点高校与超级工程） | **52** 座奇观（热门国家公园、顶配科研高校、国家历史地标） |
| **资源与基建** | **15** 类能源矿产资源、干线公路、高铁/干线铁路、沿海/内河港、枢纽机场、货运走廊 | **14** 类能源矿产、州际公路、铁路、主要港口、繁忙机场、FAF5 贸易航线 |
| **界面语言** | 完整简体中文本地化（`web/js/i18n.js`） | 英文界面 |

---

## 🚀 快速开始

仓库已内置构建完成的静态地图数据（中国版 `web/data-cn/` 与美国版 `web/data/`），克隆后无需任何额外下载即可运行网页。

### 方式一：一键启动本地预览

任意静态 HTTP 服务器均可直接运行，推荐直接使用 Python 或 [uv](https://docs.astral.sh/uv/)：

```bash
# 直接使用 Python 标准库启动静态服务
python -m http.server -d web 8000

# 或通过项目内置 CLI 启动（自动准备 Python 环境）
uv run python -m pipeline serve --port 8765
```

启动后在浏览器打开：
- **中国文明地图**：`http://127.0.0.1:8000/cn.html`
- **美国文明地图**：`http://127.0.0.1:8000/`

### 方式二：从公开源重新构建数据管线

```bash
# 重新拉取、处理并校验中国版数据 -> web/data-cn/*.json
uv run python -m pipeline --country cn all

# 重新拉取、处理并校验美国版数据 -> web/data/*.json
uv run python -m pipeline --country us all

# 运行完整单元测试（仅依赖 Python 标准库，182 项测试）
uv run --no-project --python 3.12 python -m unittest discover -s tests
```

<details>
<summary><strong>更多 Pipeline CLI 命令</strong></summary>

```bash
uv run python -m pipeline --country cn list                 # 按依赖顺序查看数据源与构建器
uv run python -m pipeline --country cn fetch [source ...]   # 拉取原始公开数据（缓存于 data/raw-cn/）
uv run python -m pipeline --country cn process [source ...] # 清洗转换为 data/interim-cn/<source>.json
uv run python -m pipeline --country cn build [--deps]       # 生成 web/data-cn/*.json
uv run python -m pipeline --country cn check                # 依据 docs/DATA_CONTRACTS.md 执行数据质量检查
uv run python -m pipeline --country cn all --offline        # 仅使用本地缓存离线全量重建
```

</details>

---

## ⌨️ 操作指南

| 操作 | 快捷键 / 手势 |
|---|---|
| 平移地图 | 鼠标拖拽 / 方向键 `←` `↑` `→` `↓` / `W` `A` `S` `D` |
| 缩放视角 | 鼠标滚轮 / `+` `–` / 双击放大 / 触屏双指捏合 |
| 搜索城市与省/州 | `/` 或 `Ctrl+K`（`⌘K`） |
| 切换专题图层 | `L` / `Shift+L`（支持在图例直方图上悬停或刷选数值区间） |
| 显隐资源图标 | `R` |
| 查看城市 / 省份面板 | 点击城市横幅或任意陆地六边形 |
| 操作帮助 / 数据年鉴 | `?` / 点击顶部 **年鉴（Almanac）** 按钮 |
| 分享当前视图 | 复制带完整视角哈希的链接，或导出 **1600×900 高清 PNG 分享图** |

---

## 🏗️ 项目架构

```text
civmap/
├── pipeline/
│   ├── core/               # 多国路径与配置、可溯源缓存下载、Albers 投影、25km 六边形网格、原子 IO
│   ├── sources/            # 中/美公开数据源采集与归一化适配器（自动注册发现）
│   ├── build/              # 按 DAG 依赖顺序将空间/统计数据落盘至 web/data*/*.json
│   └── check.py            # 契约校验与数据质量报告门禁
├── tests/                  # 零外部依赖单元测试套件（182 tests）
├── docs/
│   ├── DATA_CONTRACTS.md   # Python 管线与前端共享的 JSON 数据契约文档
│   └── images/             # 项目预览图与文档截图
└── web/
    ├── index.html          # 美国版入口页
    ├── cn.html             # 中国版入口页
    ├── css/                # 暗色策略制图风格响应式样式表
    ├── data/               # 预构建美国地图静态 JSON 数据
    ├── data-cn/            # 预构建中国地图静态 JSON 数据
    ├── dev/                # 程序化美术图鉴 (/dev/art.html) 与浏览器端片花合成器
    └── js/
        ├── main.js         # 应用主入口
        ├── i18n.js         # 国家/语言切换与子路径兼容工具
        ├── render/         # 分层 Canvas 2D 渲染器与程序化图元绘制
        ├── ui/             # 面板、可刷选图例、数据年鉴、小地图
        ├── app/            # 扩展注册 API、全局搜索、URL 状态与分享图渲染器
        └── ext/            # 城市详情视图、顾问面板与叠加图层扩展
```

---

## 📊 数据来源

所有数据均源自无需 API Key 的公开权威数据发布，网页内顶部 **年鉴（Almanac）** 可随时查阅每项指标的来源与校验信息。

<details>
<summary><strong>🇨🇳 中国版主要数据来源</strong></summary>

| 领域 | 数据来源 | 用途 |
|---|---|---|
| **行政区划与疆界** | DataV / 国家基础地理信息数据、Natural Earth 1:10m | 国界线、南海九段线附图、34 省级区划、2,875 区县单元 |
| **高程与地形阴影** | NOAA ETOPO1 | 海拔高度、山体阴影、海域深度 |
| **地表覆盖** | ESA WorldCover / MODIS / Natural Earth | 森林、耕地、草原、荒漠、高原雪峰等地貌类型 |
| **人口与经济统计** | 国家统计局 / 第七次全国人口普查及各地统计公报 | 省/市人口、GDP、人均 GDP、产业结构与城镇化 |
| **能源与矿产** | WRI 全球电厂数据库及公开能源矿产名录 | 火电、水电、核电、风电、光伏电站与煤炭、油气、金属矿产 |
| **交通与贸易航线** | Natural Earth / 公开路网、主要港口与民航统计 | 高速与国道、高铁与干线铁路、沿海内河港、机场、货运流向 |
| **奇观与科教** | UNESCO 世界遗产、国家 5A 级景区、教育部高校名录 | 自然文化遗产、名胜地标、高校与科研枢纽 |

</details>

<details>
<summary><strong>🇺🇸 美国版主要数据来源（31 项公开数据集）</strong></summary>

- **地理与地形**：U.S. Census Cartographic Boundaries & Gazetteer、NOAA ETOPO1、USGS NLCD 2021、Natural Earth
- **经济与人口**：Census ACS 1-year / 5-year、BEA CAGDP2、BLS QCEW
- **能源与基建**：EIA-860M 电厂名录、MSHA 矿产、USACE 港口、FAA 机场、FHWA FAF5 货运流
- **人文与社会**：DoD、NPS 国家公园、NCES IPEDS、NSF HERD、CDC PLACES、FEMA、NOAA、ARDA

</details>

> **客观阅读提示**：地图借用了 4X 策略游戏的“产出”概念来映射真实数据（例如 **金币** = GDP，**粮食 / 生产力 / 科技 / 文化** = 对应产业就业或产出结构）。缺失数据始终保留为 `null` 而不会伪造为 `0`，各专题图层均在图例及 **年鉴** 中标明统计口径与局限性。

---

## 🙏 特别致谢

谨向本项目依赖的原作者与公开数据社区致以诚挚感谢：

- **原作者 — [Andrej Karpathy (@karpathy)](https://github.com/karpathy)**：衷心感谢他构思、开发并以 MIT 协议开源了原作 [**usaciv**](https://karpathy.ai/usaciv)。本项目直接继承并受益于他精巧的零依赖 Canvas 2D 程序化制图引擎、城市/顾问/专题图层交互界面以及仅依赖 Python 标准库的可复现数据管线架构，并在此基础上进一步抽象了多国家支持与完整的 **中国文明地图** 数据与中文本地化体验。
- **公开数据发布方与开源社区**：感谢国家统计局、DataV、Natural Earth、NOAA、USGS、U.S. Census Bureau、BEA、BLS、EIA、WRI、UNESCO 等机构与开源地图社区持续提供高质量公开数据（每项数据的具体来源、网址与校验摘要均已收录在网页内置的 **年鉴（Almanac）** 中）。

---

## 📄 开源协议

- 本仓库源代码采用 [**MIT License**](./LICENSE) 开源（同时保留原作者 `Andrej Karpathy` 对 `usaciv` 原始代码以及 `Liuzkai` 对 CivMap 与中国版扩展的版权声明）。
- 地图中的所有图标、纹理与地形美术均由代码程序化生成，本项目与任何游戏发行商无隶属或背书关系。
- 公开数据集分别遵循其各自原始发布方的使用条款与署名要求。
