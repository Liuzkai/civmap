// City View "Citizens" rows: the metro's people as rows of small figures (citizens.json, ACS 1-year).
//
//   citizensHtml(m, data) → HTML      the rows (placeholders for the figure canvases)
//   mountCitizens(host, m, data)       paints the figures and wires the hover / focus read-out
//
// Each row: N figures (workforce 20, ages 10, commute 10 from the file; education and origins 10, rounded here with
// the same largest-remainder method), a caption ("each figure ≈ 72K workers"), a read-out line that a hovered or
// focused figure fills ("1 in 7 workers in San Jose is an engineer, coder or scientist (US: 1 in 14)"), and a thin
// U.S. bar for comparison. A row Census left out is said so, never drawn as zeros.
import { esc, int, pct } from "../../format.js";
import { IS_CN, t } from "../../i18n.js";
import { compact } from "./fmt.js";
import { CATEGORY_COLOR, figureCanvas, loadPainter } from "./figures.js";

const ROWS = [
  { id: "workforce", title: t("Workforce", "职业构成"), sub: t("by occupation", "按职业大类"), noun: [t("worker", "从业者"), t("workers", "从业者")], n: null },
  { id: "age", title: t("Generations", "年龄代际"), sub: t("by age", "按年龄结构"), noun: [t("resident", "居民"), t("residents", "居民")], n: null },
  { id: "commute", title: t("Commute", "通勤方式"), sub: t("how workers get to work", "日常出行参考"), noun: [t("worker", "上班族"), t("workers", "上班族")], n: null },
  { id: "education", title: t("Education", "受教育程度"), sub: t("adults 25 and over", "成人学历结构"), noun: [t("adult", "成年居民"), t("adults 25+", "成年居民")], n: 10 },
  { id: "nativity", title: t("Origins", "户籍与迁移"), sub: t("where residents were born", "本地与流入人口"), noun: [t("resident", "居民"), t("residents", "居民")], n: 10 },
];

// [singular verb phrase, plural verb phrase] per category, for "1 in 7 workers in X is …" / "7 in 10 … are …".
const PHRASE = {
  workforce: {
    executive: [t("is an executive or manager", "为党政/企业管理人员"), t("are executives or managers", "为党政/企业管理人员")],
    engineer: [t("is an engineer, coder or scientist", "为工程技术与科研人员"), t("are engineers, coders or scientists", "为工程技术与科研人员")],
    scholar: [t("is a teacher, lawyer, artist or media worker", "为教育、法律及文媒从业者"), t("are teachers, lawyers, artists or media workers", "为教育、法律及文媒从业者")],
    healer: [t("works in health care", "从事医疗卫生保健工作"), t("work in health care", "从事医疗卫生保健工作")],
    service: [t("works in food, cleaning, care or protective service", "从事生活服务与公共安全工作"), t("work in food, cleaning, care or protective service", "从事生活服务与公共安全工作")],
    clerk: [t("works in sales or an office", "从事商业销售与行政办公"), t("work in sales or offices", "从事商业销售与行政办公")],
    farmer: [t("farms, fishes or works in forestry", "从事农林牧渔生产"), t("farm, fish or work in forestry", "从事农林牧渔生产")],
    builder: [t("builds, installs or repairs", "从事工程建造与设备维护"), t("build, install or repair", "从事工程建造与设备维护")],
    maker: [t("works in a factory, transport or a warehouse", "从事工业制造与交运仓储"), t("work in factories, transport or warehouses", "从事工业制造与交运仓储")],
  },
  age: {
    child: [t("is a child (under 18)", "为 0–14/18 岁青少年儿童"), t("are children (under 18)", "为 0–14/18 岁青少年儿童")],
    young: [t("is a young adult (18–34)", "为中青年劳动人口"), t("are young adults (18–34)", "为中青年劳动人口")],
    midlife: [t("is middle-aged (35–64)", "为中年及中壮年人口"), t("are middle-aged (35–64)", "为中年及中壮年人口")],
    elder: [t("is 65 or older", "为 65 岁及以上长者"), t("are 65 or older", "为 65 岁及以上长者")],
  },
  commute: {
    drove_alone: [t("drives to work alone", "驾车独立通勤"), t("drive to work alone", "驾车独立通勤")],
    carpool: [t("carpools to work", "拼车或班车通勤"), t("carpool to work", "拼车或班车通勤")],
    transit: [t("takes public transit to work", "乘地铁/公交绿色通勤"), t("take public transit to work", "乘地铁/公交绿色通勤")],
    walk: [t("walks to work", "步行通勤"), t("walk to work", "步行通勤")],
    other: [t("bikes or takes a taxi, motorcycle or other way to work", "骑行或两轮车通勤"), t("bike or take a taxi, motorcycle or other way to work", "骑行或两轮车通勤")],
    home: [t("works from home", "居家或弹性办公"), t("work from home", "居家或弹性办公")],
  },
  education: {
    less_than_hs: [t("has no high-school diploma", "为初中及以下学历"), t("have no high-school diploma", "为初中及以下学历")],
    high_school: [t("finished high school (or a GED) but no college", "为高中/中职学历"), t("finished high school (or a GED) but no college", "为高中/中职学历")],
    some_college: [t("has some college or an associate's degree", "为大学专科学历"), t("have some college or an associate's degree", "为大学专科学历")],
    bachelors: [t("has a bachelor's degree (and no higher)", "为大学本科学历"), t("have a bachelor's degree (and no higher)", "为大学本科学历")],
    graduate: [t("has a master's, professional degree or doctorate", "为硕士或博士研究生学历"), t("have a master's, professional degree or doctorate", "为硕士或博士研究生学历")],
  },
  nativity: {
    born_in_state: [t("was born in the state they live in", "为本省区户籍常住人口"), t("were born in the state they live in", "为本省区户籍常住人口")],
    other_state: [t("was born in another U.S. state", "为外省跨省流入常住人口"), t("were born in another U.S. state", "为外省跨省流入常住人口")],
    native_abroad: [t("was born a U.S. citizen abroad or in a U.S. territory", "为港澳台常住人员"), t("were born U.S. citizens abroad or in U.S. territories", "为港澳台常住人员")],
    foreign_born: [t("was born in another country", "为境外常住人员"), t("were born in another country", "为境外常住人员")],
  },
};

// Short legend labels (the file's labels are long).
const SHORT = {
  workforce: { executive: t("Executives", "管理"), engineer: t("Engineers", "科研"), scholar: t("Teachers & arts", "科教文"), healer: t("Health", "医疗"), service: t("Service", "服务"),
    clerk: t("Sales & office", "商贸办公"), farmer: t("Farm", "农林牧渔"), builder: t("Builders", "建筑运维"), maker: t("Makers & movers", "制造交运") },
  age: { child: t("Under 18", "青少年"), young: t("18–34", "青年"), midlife: t("35–64", "中年"), elder: t("65+", "65岁+") },
  commute: { drove_alone: t("Drive alone", "私家车"), carpool: t("Carpool", "拼车班车"), transit: t("Transit", "公交地铁"), walk: t("Walk", "步行"), other: t("Bike & other", "骑行"), home: t("From home", "居家") },
  education: { less_than_hs: t("No diploma", "初中及以下"), high_school: t("High school", "高中中职"), some_college: t("Some college", "大专"), bachelors: t("Bachelor's", "本科"), graduate: t("Graduate", "硕博") },
  nativity: { born_in_state: t("This state", "本省"), other_state: t("Other state", "外省流入"), native_abroad: t("U.S. citizen abroad", "港澳台"), foreign_born: t("Other country", "境外") },
};

/** Largest-remainder rounding of counts into n figures (the pipeline's method, for rows without figures). */
export function largestRemainder(counts, keys, n) {
  const tot = keys.reduce((a, k) => a + (counts[k] || 0), 0);
  if (!(tot > 0)) return null;
  const raw = keys.map((k) => ((counts[k] || 0) / tot) * n);
  const out = raw.map(Math.floor);
  let left = n - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, j) => [v - Math.floor(v), j]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (let k = 0; k < left; k++) out[order[k][1]]++;
  return Object.fromEntries(keys.map((k, j) => [k, out[j]]));
}

/** "1 in 7", "3 in 10", "fewer than 1 in 1,000". */
export function oneIn(share) {
  if (share == null || !Number.isFinite(share)) return null;
  if (share <= 0) return { text: t("none", "极少"), plural: true };
  if (share < 0.001) return { text: t("fewer than 1 in 1,000", "不足千分之一"), plural: false };
  if (share >= 0.3) {
    const k = Math.round(share * 10);
    return k >= 10 ? { text: t("nearly all", "几乎全部"), plural: true } : { text: t(`${k} in 10`, `约十分之${k}`), plural: k !== 1 };
  }
  const n = Math.round(1 / share);
  return { text: t(`1 in ${int(n)}`, `每 ${int(n)} 人中有 1 人`), plural: false };
}

function sentence(rowId, key, share, natShare, cityName, noun) {
  const a = oneIn(share);
  if (!a) return "";
  const ph = PHRASE[rowId]?.[key] || [t("is in this group", "属于该类"), t("are in this group", "属于该类")];
  const us = oneIn(natShare);
  if (IS_CN) return `${cityName}${a.text}${noun[0]}${ph[0]}${us ? `（全国约${us.text}）` : ""}`;
  const lead = a.text.charAt(0).toUpperCase() + a.text.slice(1);
  return `${lead} ${noun[1]} in ${cityName} ${a.plural ? ph[1] : ph[0]}${us ? ` (US: ${us.text})` : ""}`;
}

function rowModel(rowDef, row, nat, groups, figuresN) {
  const keys = (groups[rowDef.id] || []).map((g) => g.key);
  const n = figuresN[rowDef.id] ?? rowDef.n ?? 10;
  const figs = row.figures || largestRemainder(row.counts || {}, keys, n);
  const natFigs = nat?.figures || (nat ? largestRemainder(nat.counts || {}, keys, n) : null);
  return { keys, n, figs, natFigs };
}

// Specialists by row/key from the file (ratios from unrounded shares).
function specMap(city) {
  const m = new Map();
  for (const s of city?.specialists || []) m.set(`${s.row}|${s.key}`, s);
  return m;
}

/** The Citizens rows. data = citizens.json (or null / undefined while loading). */
export function citizensHtml(m, data) {
  const c = m.city;
  if (data === undefined) return `<p class="muted cv-note">${t("Loading the citizen mix…", "正在加载市民构成…")}</p>`;
  if (!data || !data.cities) return `<p class="muted cv-note">${t("The citizen mix is not available.", "市民构成数据暂不可用。")}</p>`;
  const row0 = data.cities[c.id];
  if (!row0) {
    return `<p class="muted cv-note">${t(
      `Census published none of the citizen tables for ${esc(c.name)} in the ${esc(data.vintage || "ACS 1-year")} release (it leaves out small areas), so there are no citizen figures here.`,
      `未公布 ${esc(c.name)} 的市民分项表。`,
    )}</p>`;
  }
  const nat = data.national || {};
  const groups = data.groups || {};
  const specs = specMap(row0);
  const label = Object.fromEntries(Object.entries(groups).map(([r, gs]) => [r, Object.fromEntries(gs.map((g) => [g.key, g.label]))]));

  // Headline: median age, degrees, foreign-born, and the "great person" call-out (the strongest specialist).
  const med = row0.age?.median, usMed = nat.age?.median;
  const ba = row0.education?.bachelors_plus, usBa = nat.education?.bachelors_plus;
  const fb = row0.nativity?.foreign_born ?? row0.nativity?.shares?.foreign_born;
  const usFb = nat.nativity?.foreign_born ?? nat.nativity?.shares?.foreign_born;
  const chip = (v, us, fmt, lbl, tip) => (v == null ? "" : `<div class="cv-cz-chip" title="${esc(tip)}"><b>${fmt(v)}</b><span>${esc(lbl)}</span>${us != null ? `<small>${t("US", "全国")} ${fmt(us)}</small>` : ""}</div>`);
  const top = (row0.specialists || []).find((s) => s.ratio >= (data.rule?.specialist_high ?? 1.5));
  const topRow = ROWS.find((r) => r.id === top?.row);
  const great = top && topRow ? `<div class="cv-great" style="--fc:${esc(CATEGORY_COLOR[top.row]?.[top.key] || "#c9a45c")}">
      <span class="cv-great-fig" data-great="${esc(top.row)}|${esc(top.key)}" aria-hidden="true"></span>
      <div><small>${t("Standout citizens", "城市突出群体")}</small><b>${esc(label[top.row]?.[top.key] || top.key)}</b>
      <span>${t(
        `${pct(top.share, 1)} of ${esc(topRow.noun[1])} here, ${pct(top.national, 1)} nationally: ${top.ratio.toFixed(1)}× the U.S. share.`,
        `占本地 ${pct(top.share, 1)}，全国均值 ${pct(top.national, 1)}（全国均值的 ${top.ratio.toFixed(1)} 倍）。`,
      )}</span></div></div>` : "";

  const rows = ROWS.map((rd) => {
    const row = row0[rd.id];
    const head = `<div class="cv-cz-h"><b>${esc(rd.title)}</b><span>${esc(rd.sub)}</span></div>`;
    if (!row) {
      return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}
        <p class="muted cv-note">${t(`Census did not publish this table for ${esc(c.name)}.`, `暂无该城市该项市民统计。`)}</p></div>`;
    }
    const { keys, n, figs } = rowModel(rd, row, nat[rd.id], groups, data.figures || {});
    if (!figs) return `<div class="cv-cz-row missing" data-row="${rd.id}">${head}<p class="muted cv-note">${t("No counts for this row.", "暂无数据。")}</p></div>`;
    const per = row.total / n;
    const cells = [];
    for (const k of keys) {
      for (let j = 0; j < (figs[k] || 0); j++) {
        const sp = specs.get(`${rd.id}|${k}`);
        const mark = sp ? (sp.ratio >= 1 ? "up" : "down") : "";
        // One tab stop per category (its first figure), not one per figure.
        cells.push(`<span class="cv-fig${mark ? ` ${mark}` : ""}" tabindex="${j ? -1 : 0}" role="img" data-k="${esc(k)}" aria-label="${esc(label[rd.id]?.[k] || k)}"></span>`);
      }
    }
    // Legend: every category, with its share, the U.S. share and a chevron for specialists. Categories that
    // round to no figure are still listed (greyed), so nothing silently disappears.
    const legend = keys.map((k) => {
      const sh = row.shares?.[k], us = nat[rd.id]?.shares?.[k];
      const sp = specs.get(`${rd.id}|${k}`);
      const chev = sp ? `<em class="${sp.ratio >= 1 ? "up" : "down"}" title="${t(`${sp.ratio.toFixed(1)}× the U.S. share`, `全国均值 ${sp.ratio.toFixed(1)} 倍`)}">${sp.ratio >= 1 ? "▲" : "▼"}</em>` : "";
      return `<span class="cv-cz-k${figs[k] ? "" : " zero"}" data-k="${esc(k)}" title="${esc(label[rd.id]?.[k] || k)}: ${sh != null ? pct(sh, 1) : "–"}${us != null ? ` (${t("US", "全国")} ${pct(us, 1)})` : ""}${figs[k] ? "" : t(". Rounds to no figure.", "（人数不足 1 人像比例）")}"><i style="background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}"></i>${esc(SHORT[rd.id]?.[k] || k)} <small>${sh != null ? pct(sh, 0) : "–"}</small>${chev}</span>`;
    }).join("");
    // U.S. comparison bar (shares), aligned with the figures' order.
    const usBar = nat[rd.id]?.shares ? `<div class="cv-cz-us" title="${t("U.S. mix, same order", "全国平均比例对照")}"><span>${t("US", "全国")}</span><div>${keys.map((k) => {
      const s = nat[rd.id].shares[k] || 0;
      return s > 0 ? `<i style="flex:${s};background:${esc(CATEGORY_COLOR[rd.id]?.[k] || "#888")}" title="${esc(SHORT[rd.id]?.[k] || k)}: ${pct(s, 1)}"></i>` : "";
    }).join("")}</div></div>` : "";
    const cap = t(
      `Each figure ≈ ${compact(per)} ${rd.noun[1]} · ${compact(row.total)} in all${rd.n && !row.figures ? " · rounded here" : ""}`,
      `每个人像 ≈ ${compact(per)} ${rd.noun[0]} · 合计 ${compact(row.total)}`,
    );
    const extra = rd.id === "age" && med != null ? ` · ${t("median age", "中位年龄参照")} ${med.toFixed(1)}${usMed != null ? ` (${t("US", "全国")} ${usMed.toFixed(1)})` : ""}` : "";
    return `<div class="cv-cz-row" data-row="${rd.id}" style="--n:${n}">${head}
      <div class="cv-figs" role="group" aria-label="${esc(rd.title)}: ${keys.filter((k) => figs[k]).map((k) => `${figs[k]}/${n} ${SHORT[rd.id]?.[k] || k}`).join(", ")}">${cells.join("")}</div>
      ${usBar}
      <div class="cv-cz-out" aria-live="polite" data-default="${esc(cap + extra)}">${esc(cap + extra)}</div>
      <div class="cv-cz-legend">${legend}</div>
    </div>`;
  }).join("");

  const unreliable = row0.reliable === false
    ? `<p class="cv-warn">${t("Micropolitan area: the 1-year survey's margins of error are large here, so read these figures as rough.", "一般城市参考值。")}</p>` : "";
  return `
    <div class="cv-cz-top">
      ${chip(med, usMed, (v) => v.toFixed(1), t("median age", "中位年龄"), t("Median age", "人口中位年龄"))}
      ${chip(ba, usBa, (v) => pct(v, 0), t("have a degree", "大专以上学历"), t("College or above share", "高等教育学历占比"))}
      ${chip(fb, usFb, (v) => pct(v, 0), t("born abroad", "跨区流入/境外"), t("Non-local / overseas share", "外省及境外常住参考比重"))}
    </div>
    ${great}
    ${unreliable}
    <div class="cv-cz${row0.reliable === false ? " unreliable" : ""}">${rows}</div>
    <p class="cv-note">${esc(data.vintage || "ACS 1-year")} · ${t("Figures are rounded (largest remainder) so each row adds up; hover or tap a figure for its share. ▲▼ = at least 1.5× or at most 0.67× the U.S. share.", "人像按最大余额法取整；悬停或点击人像可看详细比例。▲▼ 表示占全国均值 1.5 倍以上或 0.67 倍以下。")}</p>`;
}

/** Paint the figure canvases and wire the read-outs. */
export function mountCitizens(host, m, data) {
  if (!host || !data?.cities?.[m.city.id]) return;
  const row0 = data.cities[m.city.id];
  const nat = data.national || {};
  const dpr = Math.min(3, Math.max(1, Math.round((devicePixelRatio || 1) * 2) / 2));
  const paintAll = () => {
    host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
      const rid = rowEl.dataset.row;
      rowEl.querySelectorAll(".cv-fig").forEach((el) => {
        const src = figureCanvas(rid, el.dataset.k, 36, dpr);
        const cv = document.createElement("canvas");
        cv.width = src.width;
        cv.height = src.height;
        cv.getContext("2d").drawImage(src, 0, 0);
        el.replaceChildren(cv);
      });
    });
    const g = host.querySelector("[data-great]");
    if (g) {
      const [rid, k] = g.dataset.great.split("|");
      const src = figureCanvas(rid, k, 36, dpr);
      const cv = document.createElement("canvas");
      cv.width = src.width;
      cv.height = src.height;
      cv.getContext("2d").drawImage(src, 0, 0);
      g.replaceChildren(cv);
    }
  };
  paintAll();
  // Once the citizen painter (render/art/people.js) loads, repaint the figures.
  loadPainter().then(() => { if (host.isConnected) paintAll(); });

  host.querySelectorAll(".cv-cz-row[data-row]").forEach((rowEl) => {
    const rid = rowEl.dataset.row;
    const rd = ROWS.find((r) => r.id === rid);
    const row = row0[rid];
    const out = rowEl.querySelector(".cv-cz-out");
    if (!row || !out) return;
    const show = (k) => {
      rowEl.querySelectorAll("[data-k]").forEach((el) => el.classList.toggle("lit", el.dataset.k === k));
      rowEl.classList.toggle("focus", !!k);
      if (!k) {
        out.textContent = out.dataset.default;
        out.classList.remove("on");
        return;
      }
      const sh = row.shares?.[k], us = nat[rd.id]?.shares?.[k];
      out.innerHTML = `${esc(sentence(rid, k, sh, us, m.city.name, rd.noun))}<small>${sh != null ? pct(sh, 1) : "–"}${t(" here", "（本地）")}${us != null ? ` · ${pct(us, 1)}${t(" in the U.S.", "（全国）")}` : ""}${row.counts?.[k] != null ? ` · ≈${compact(row.counts[k])}${t(" people", "人")}` : ""}</small>`;
      out.classList.add("on");
    };
    let pinned = null;
    rowEl.addEventListener("pointerover", (e) => {
      const el = e.target.closest("[data-k]");
      if (el && rowEl.contains(el)) show(el.dataset.k);
    });
    rowEl.addEventListener("pointerleave", () => show(pinned));
    rowEl.addEventListener("focusin", (e) => {
      const el = e.target.closest("[data-k]");
      if (el) show(el.dataset.k);
    });
    rowEl.addEventListener("focusout", () => show(pinned));
    // A tap pins the category (phones have no hover); another tap on it lets go.
    rowEl.addEventListener("click", (e) => {
      const el = e.target.closest("[data-k]");
      if (!el) return;
      pinned = pinned === el.dataset.k ? null : el.dataset.k;
      show(pinned);
    });
  });
}
