// Keyboard & mouse cheat-sheet.
import { IS_CN, t } from "../i18n.js";
import { icon } from "../ui/icon.js";

const isMac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || "");
const MOD = isMac ? "⌘" : "Ctrl";

const ROWS = IS_CN ? [
  ["移动与缩放", [
    [["拖拽", "←↑→↓", "WASD"], "平移地图"],
    [["滚轮", "+", "–"], "放大与缩小"],
    [["双击"], "放大至点击位置"],
    [["双指"], "双指捏合缩放、拖拽平移（触屏）"],
    [["小地图"], "点击或拖拽快速跳转"],
  ]],
  ["探索地图", [
    [["点击城市"], "打开城市详情与城市视图"],
    [["点击陆地"], "打开对应省份面板"],
    [["/", `${MOD} K`], "搜索城市与省份"],
    [["L", "Shift L"], "切换上一个 / 下一个专题图层"],
    [["图例"], "悬停或拖拽色阶条筛选数值区间"],
    [["R"], "显示或隐藏资源图标"],
  ]],
  ["面板与工具", [
    [["?"], "打开操作说明"],
    [["Esc"], "依次关闭帮助、搜索、年鉴或当前面板"],
  ]],
] : [
  ["Move", [
    [["Drag", "←↑→↓", "WASD"], "Pan the map"],
    [["Scroll", "+", "–"], "Zoom in and out"],
    [["Double-click"], "Zoom in on a spot"],
    [["Two fingers"], "Pinch to zoom, drag to pan (touch)"],
    [["Minimap"], "Click or drag to jump"],
  ]],
  ["Explore", [
    [["Click city"], "Open the city screen"],
    [["Click land"], "Open that state"],
    [["/", `${MOD} K`], "Search cities and states"],
    [["L", "Shift L"], "Next / previous lens"],
    [["Legend"], "Hover or drag the scale to show only that range"],
    [["R"], "Show or hide resources"],
  ]],
  ["Panels", [
    [["?"], "This help"],
    [["Esc"], "Close help, search, Almanac, then the panel"],
  ]],
];

export function initHelp() {
  const modal = document.getElementById("help");
  if (!modal) return { open() {}, close() {}, get isOpen() { return false; } };
  const card = modal.querySelector(".help-card");
  let restore = null;
  card.innerHTML = `
    <button class="icon-btn help-close" data-close aria-label="${t("Close help", "关闭帮助")}">${icon("close", "✕", { size: 13 })}</button>
    <h2 id="help-title">${icon("help", "?", { size: 22 })}<span>${t("Controls", "操作指南")}</span></h2>
    <div class="help-cols">${ROWS.map(([title, rows]) => `
      <section><h3>${title}</h3>${rows.map(([keys, what]) => `
        <div class="help-row"><span class="keys">${keys.map((k) => `<kbd>${k}</kbd>`).join("")}</span><span>${what}</span></div>`).join("")}
      </section>`).join("")}</div>
    <p class="help-foot">${IS_CN
      ? `所有数据均源于公开权威发布：可在顶部 <b>年鉴</b> 查看完整来源说明。地址栏链接可随时还原当前视角与图层。
      源码仓库：<a href="https://github.com/Liuzkai/civmap" target="_blank" rel="noopener noreferrer">Liuzkai/civmap</a>（MIT 协议，基于 <a href="https://github.com/karpathy" target="_blank" rel="noopener noreferrer">usaciv</a> 扩展）· 作者主页：<a href="https://liuzkai.github.io/" target="_blank" rel="noopener noreferrer">liuzkai.github.io</a>。`
      : `Every number traces back to public data: open the <b>Almanac</b> for sources.
      The link in the address bar always reopens this exact view.
      Source code: <a href="https://github.com/Liuzkai/civmap" target="_blank" rel="noopener noreferrer">Liuzkai/civmap</a> (MIT; based on usaciv) · Homepage: <a href="https://liuzkai.github.io/" target="_blank" rel="noopener noreferrer">liuzkai.github.io</a>.`}</p>`;

  const close = () => {
    if (modal.hidden) return;
    modal.hidden = true;
    if (restore && document.contains(restore)) restore.focus();
    restore = null;
  };
  modal.addEventListener("click", (e) => {
    if (e.target === modal || e.target.closest("[data-close]")) close();
  });
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    e.preventDefault(); // the only focusable control is the close button
    card.querySelector("[data-close]").focus();
  });

  return {
    open() {
      if (!modal.hidden) return;
      restore = document.activeElement;
      modal.hidden = false;
      card.querySelector("[data-close]").focus();
    },
    close,
    toggle() { modal.hidden ? this.open() : close(); },
    get isOpen() { return !modal.hidden; },
  };
}
