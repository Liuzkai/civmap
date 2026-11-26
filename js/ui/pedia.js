// The Almanac: what every number means and exactly where it comes from.
import { resolveTables } from "../terrain.js";
import { esc } from "../format.js";
import { IS_CN, t } from "../i18n.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
// Glyph colour that reads on a resource medallion (dark on light faces such as nuclear yellow or silver).
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = {
  energy: t("Energy", "能源电力"),
  mineral: t("Minerals", "战略矿产"),
  agri: t("Agriculture", "农业资源"),
};

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = IS_CN ? {
    "关于本地图": () => `
      ${h2("pedia", "📖", "关于《中华文明志》地图")}
      <p>这是一张用文明战略图风格绘制的真实中国地图。每一块六边形地格、城市产出与区域指标均基于公开权威地理及统计数据构建，完整来源列于<i>数据来源</i>。</p>
      <h4>制图与投影方法</h4>
      <p>地图采用中国标准双标准纬线阿尔伯斯等面积圆锥投影（25°N / 47°N，中央经线 105°E），划分为 ${data.world.grid.cols}×${data.world.grid.rows}
      个正六边形地格（对角宽 ${data.world.grid.radius * 2} 千米），涵盖全国 34 个省级行政区及南海诸岛附图，确保各省、区、市、特别行政区与台湾省完整呈现。</p>
      <p><b>城市</b>覆盖全国地级市/自治州/盟、四大直辖市、港澳特别行政区及台湾主要城市共 345 座，结合第七次人口普查与 2024 年国民经济统计公报计算产出与就业结构。</p>
      <h4>快捷操作</h4>
      <p>拖拽或方向键/WASD 平移 · 滚轮/+/− 或双击缩放 · 点击城市或省份查看详情 · / 或 ⌘K 搜索 · L 切换滤镜 · R 显示/隐藏资源 · ? 查看快捷键 · Esc 关闭窗口。</p>`,
    "产出说明": () => `
      ${h2("y-production", "⚙️", "六大核心产出")}
      <p>将战略游戏中的六大产出映射为真实社会经济指标：粮食/工业/科研/文化对应各大产业就业人数，<b>黄金</b>对应年度地区生产总值（GDP），<b>宜居度</b>综合城镇居民人均可支配收入与住房负担能力。</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>`,
    "省份与城市": () => `
      ${h2("terrain", "🗺️", "省份与地级市")}
      <p>点击无城市图标的陆地地格即可打开对应省级行政区面板。省级数据直接采用国家统计局及港澳台 2024 年最新公报（${esc(data.nation.vintage)}${data.nation.gdp_vintage ? `；GDP：${esc(data.nation.gdp_vintage)}` : ""}），覆盖城乡全境人口与产值。</p>
      <p><b>排名</b>（如“第 3/34”）为全国 34 个省级行政区的对比名次（第 1 名最高）。</p>`,
    "地形地貌": () => {
      const tbl = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "地形与土地覆盖")}
      <p>高程数据源自全球多尺度地形采样，结合坡度起伏划定平原、丘陵与山地；土地利用综合 Sentinel-2 10米地表覆被分类确定主导地貌（森林、农田、草原、灌丛、湿地与城镇建设区）。</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} 地表覆被</h4>
      ${hasCover ? `<table>${tbl.cover.filter((x) => x.id > 0).map(row).join("")}</table>` : `<p class="muted">当前数据集未启用地表覆被分层。</p>`}
      <h4>地势起伏</h4>
      <table>${tbl.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} 水域</h4>
      <table>${tbl.water.filter((x) => x.id > 0).map(row).join("")}</table>`;
    },
    "数据滤镜": () => `
      ${h2("layers", "▤", "区县数据滤镜")}
      <p>滤镜基于全国 ~2,800 余个县级行政区（市辖区、县、县级市、旗）及 7 点地格采样插值构建（${esc(data.lenses.vintage)}）。悬停或拖动图例色阶条可筛选高亮特定数值区间。</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">尺度：${esc(l.scale)}，范围 ${l.domain[0].toLocaleString()}–${l.domain[1].toLocaleString()} ${esc(l.unit)}${l.source ? " · " + esc(srcName(l.source)) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    "战略资源": () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", "战略资源")}<p class="muted">当前数据构建未包含资源层。</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((tp) => tp.category || "other"))];
      return `
      ${h2("resources", "⛏️", "能源与矿产资源")}
      <p>标注全国核心能源枢纽（核电、巨型水电、风光基地、大型煤电/气电）及四大能源和战略矿产基地。按 <b>R</b> 键可切换显示。</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>类别</th><th>入选标准与来源</th><th>数量</th></tr>
        ${r.types.filter((tp) => (tp.category || "other") === c).map((tp) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(tp.color || "#24384f")};color:${inkOn(tp.color)}">${glyph(tp, 20)}</span></td>
          <td class="nm"><b>${esc(tp.name)}</b>${tp.unit ? `<br><span class="muted">单位：${esc(tp.unit)}</span>` : ""}</td>
          <td>${esc(tp.description || "")}<br><span class="muted">来源：${esc(srcName(tp.source))}</span></td>
          <td class="num">${count.get(tp.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    "数据来源": () => `
      ${h2("pedia", "📖", "公开数据源清单")}
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">官方主页</a></span></p>
        <table>${(s.files || []).map((f) => `<tr><td><code>${esc(f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(1)} MB</td></tr>`).join("")}</table>`).join("")}`,
  } : {
    "About this map": () => `
      ${h2("pedia", "📖", "About this map")}
      <p>This is the real United States, drawn like a strategy game. Nothing is invented: every tile, city and
      number comes from public data, listed under <i>Sources</i>.</p>
      <h4>How it's built</h4>
      <p>The lower 48 states are projected (Albers equal-area) and cut into ${data.world.grid.cols}×${data.world.grid.rows}
      hexes, each ${data.world.grid.radius * 2} km corner to corner. Each hex belongs to the state and county under its centre.
      Terrain comes from elevation samples inside each hex.</p>
      <p><b>Cities</b> are the metropolitan and micropolitan areas published in the ACS 1-year estimates (the Census Bureau
      includes areas of roughly 65,000+ people, so a few now fall slightly below that), placed at their principal city. Their numbers cover the whole metro area, not just the city proper.</p>
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click a city or a state to open it ·
      / or ⌘K to search · L to cycle lenses · R to show or hide resources · ? for all shortcuts · Esc to close.</p>
      <p>The address bar always holds a link to what you're looking at (lens, selection and view); use <i>Share</i> to copy it
      or to download a picture.</p>`,
    Yields: () => `
      ${h2("y-production", "⚙️", "Yields")}
      <p>Civilization's yields mapped onto real measures. Job-based yields count <i>residents</i> employed in an industry
      (where workers live, not where they work). <b>Gold is GDP</b>: output per year, counted where the work is done.</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      <h4>Amenities &amp; housing</h4>
      <p>Unemployment = unemployed ÷ civilian labour force (B23025). Rent ÷ income = median gross rent × 12 ÷ median household
      income: a rough affordability signal, not a household-level burden rate.</p>`,
    States: () => `
      ${h2("terrain", "🗺️", "States")}
      <p>Click any land hex without a city to open its state. A state's numbers are the state totals and medians from the
      same tables as the cities (${esc(data.nation.vintage)}${data.nation.gdp_vintage ? `; GDP from ${esc(data.nation.gdp_vintage)}` : ""}),
      not the sum of its cities, so rural areas count too.</p>
      <p><b>Ranks</b> ("#3 of 49") compare the 48 contiguous states and the District of Columbia; 1 is the largest. Alaska,
      Hawaii and the territories are not mapped yet, so they are not ranked.</p>
      <p>Metro areas that cross state lines (New York–Newark, Kansas City, Philadelphia…) are listed under every state they
      touch, with their whole-metro numbers.</p>
      ${data.states ? "" : `<p class="muted">This data build has no states.json, so state panels show names and cities only.</p>`}`,
    Terrain: () => {
      const tbl = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain")}
      <p>Each hex averages the ETOPO1 elevation samples inside it. Relief comes from the mean elevation and roughness
      (standard deviation) of those samples; shading comes from elevation differences with neighbouring hexes, lit from the
      north-west.</p>
      <h4>${icon("l-forest", "🌲", { size: 16 })} Land cover</h4>
      ${hasCover
        ? `<p>The base colour of each hex is its dominant land-cover group: the largest group among the land samples inside it.
           Small symbols show the mix: trees scale with the forest share, and fields, reeds, shrubs and grass tufts mark farmland,
           wetland, scrub and grassland.</p>
           <table>${tbl.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">This data build has no land-cover layer yet; land is coloured by elevation.</p>`}
      <h4>Relief</h4>
      <table>${tbl.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water</h4>
      <table>${tbl.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>Beyond the borders</h4>
      <p class="muted">Foreign land (Canada, Mexico, and in the Caribbean Cuba and the Bahamas) is drawn under a light fog:
      it is shown for context and not mapped in detail.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "Lenses")}
      <p>Lenses recolour the map by one measure, built from county data (${esc(data.lenses.vintage)}). Each hex is sampled
      at 7 points. A county covering some of them is assumed to cover that share of the hex. Small dense counties that no
      sample hits (Manhattan, Virginia's independent cities) are added to the hex containing their centre. Income and home
      value are averaged over the counties in a hex, weighted by population.</p>
      <p>The legend shows how many hexes fall at each value. Hover or drag on it to show only that range on the map.</p>
      ${(data.lenses.groups || [{ id: null, name: "" }]).map((g) => {
        const ls = data.lenses.lenses.filter((l) => !g.id || l.group === g.id);
        if (!ls.length) return "";
        return `${g.name ? `<h3 class="grp">${icon(`g-${g.id}`, "", { size: 16 })} ${esc(g.name)}</h3>` : ""}${ls.map((l) => `
          <div class="lens-entry"><div class="le-ic">${glyph(l, 26)}</div><div>
          <h4>${esc(l.name)}</h4><p>${esc(l.description)}<br>
          <i class="le-ramp" style="background:linear-gradient(90deg, ${(l.ramp || []).map(esc).join(",")})"></i>
          <span class="muted">Scale: ${esc(l.scale)}, ${l.domain[0].toLocaleString()}–${l.domain[1].toLocaleString()} ${esc(l.unit)}${
            l.higher_is === "good" ? " · higher is better" : l.higher_is === "bad" ? " · higher is worse" : ""}${l.source ? " · " + esc(srcName(l.source)) : ""}</span></p></div></div>`).join("")}`;
      }).join("")}`,
    Resources: () => {
      const r = data.resources;
      if (!r?.types?.length) return `${h2("resources", "⛏️", "Resources")}<p class="muted">This data build has no resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((tp) => tp.category || "other"))];
      return `
      ${h2("resources", "⛏️", "Resources")}
      <p>Resources mark the country's biggest power plants, mines and oil &amp; gas fields on the tiles where they are.
      Only meaningful sites are shown: each type's threshold is in its description. When zoomed out, a hex shows its
      highest-ranked resource; zoom in to see more. Press <b>R</b> to show or hide them.</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((tp) => (tp.category || "other") === c).map((tp) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(tp.color || "#24384f")};color:${inkOn(tp.color)}">${glyph(tp, 20)}</span></td>
          <td class="nm"><b>${esc(tp.name)}</b>${tp.unit ? `<br><span class="muted">value in ${esc(tp.unit)}</span>` : ""}</td>
          <td>${esc(tp.description || "")}<br><span class="muted">Source: ${esc(srcName(tp.source))}</span></td>
          <td class="num">${count.get(tp.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", "Sources")}
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">homepage</a></span></p>
        <table>${(s.files || []).map((f) => `<tr><td><code>${esc(f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(1)} MB</td></tr>`).join("")}</table>`).join("")}`,
  };

  const defaultPage = IS_CN ? "关于本地图" : "About this map";
  const show = (name) => {
    if (!pages[name]) name = defaultPage;
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">${t("Almanac", "统计年鉴")}</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
  nav.onclick = (e) => {
    const b = e.target.closest("button[data-page]");
    if (b) show(b.dataset.page);
  };
  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restoreFocus && document.contains(restoreFocus)) restoreFocus.focus();
    restoreFocus = null;
  };
  modal.onclick = (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  };
  // Keep Tab inside the dialog.
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = defaultPage) {
      if (modal.hidden) restoreFocus = document.activeElement;
      show(page);
      modal.hidden = false;
      (nav.querySelector("button.active") || card.querySelector("[data-close]"))?.focus();
    },
    close,
    get isOpen() {
      return !modal.hidden;
    },
  };
}
