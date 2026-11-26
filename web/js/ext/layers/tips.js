// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it (FAF values are model estimates; bases have no published headcount; the
// trade arc is a drawing aid; curated landmarks are an editorial pick).
import { esc, compact, int, money, pct } from "../../format.js";
import { IS_CN, t } from "../../i18n.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  if (IS_CN) return money(n);
  const a = Math.abs(n);
  if (a >= 1e12) return `$${(n / 1e12).toFixed(2)} trillion`;
  if (a >= 1e9) return `$${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)} billion`;
  if (a >= 1e6) return `$${(n / 1e6).toFixed(1)} million`;
  return `$${int(n)}`;
}

const HUB_NAME = {
  L: t("Large hub", "大型枢纽机场"),
  M: t("Medium hub", "中型枢纽机场"),
  S: t("Small hub", "小型枢纽机场"),
  N: t("Nonhub primary airport", "干线机场"),
};
const PORT_TYPE = {
  coastal: t("Coastal port", "沿海港口"),
  great_lakes: t("Great Lakes port", "大湖港口"),
  inland: t("Inland river port", "内河港口"),
};

export const tips = {
  port(p) {
    const yr = p.year ?? "";
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(`${esc(PORT_TYPE[p.type] || t("Port", "港口"))}, ${esc(p.state || "")}`)}`,
      t(
        `#${esc(p.rank)} by tonnage · <b>${num(p.tons)}</b> short tons (${esc(yr)})`,
        `全国吞吐量第 ${esc(p.rank)} · <b>${num(p.tons)}</b> 吨 (${esc(yr)})`,
      ),
    ];
    if (IS_CN && p.teu != null) lines.push(`集装箱吞吐量 <b>${num(p.teu)}</b> TEU`);
    if (p.foreign != null || p.domestic != null) lines.push(t(`Foreign ${num(p.foreign)} · domestic ${num(p.domestic)}`, `外贸 ${num(p.foreign)} · 内贸 ${num(p.domestic)}`));
    if (p.imports != null || p.exports != null) lines.push(t(`Imports ${num(p.imports)} · exports ${num(p.exports)}`, `进口 ${num(p.imports)} · 出口 ${num(p.exports)}`));
    lines.push(muted(t("USACE principal ports; placed at the port area's centre (long river ports are approximate).", "交通运输部沿海/内河主要港口公报。")));
    return lines.join("<br>");
  },
  airport(a) {
    const lines = [`<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc([a.city, a.state].filter(Boolean).join(t(", ", " · "))))}`];
    lines.push(a.hub ? esc(HUB_NAME[a.hub] || a.hub) : t("All-cargo airport (not a primary passenger airport)", "全货运枢纽机场"));
    if (a.enplanements != null) {
      let ch = "";
      if (a.enplanements_prev > 0) {
        const r = a.enplanements / a.enplanements_prev - 1;
        ch = ` (${sign(r)}${Math.abs(r * 100).toFixed(1)}%${t(` on ${a.year - 1}`, " 同比")})`;
      }
      lines.push(t(`<b>${num(a.enplanements)}</b> boardings in ${esc(a.year)}${ch}`, `${esc(a.year)} 年旅客吞吐量 <b>${num(a.enplanements)}</b> 人次${ch}`));
    }
    if (a.cargo_lbs != null) lines.push(IS_CN ? `货邮参考 ${num(Math.round(a.cargo_lbs * 0.000453592))} 吨` : `All-cargo landed weight ${num(a.cargo_lbs)} lb`);
    lines.push(muted(t("FAA CY enplanements and all-cargo data.", "中国民航局运输机场生产统计公报 + OurAirports。")));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "Defense site";
    const tier = { major: "Major installation", base: "Base", site: "Site" }[f.tier] || "";
    const status = { act: "", semi: " · semi-active", care: " · caretaker status" }[f.status] ?? "";
    const lines = [
      `<b>${esc(f.name)}</b> ${muted(esc(f.state || ""))}`,
      `${esc(name)}${f.joint ? " · joint base" : ""} · ${esc(tier)}${esc(status)}`,
    ];
    if (f.area_km2 != null) lines.push(`Boundary ${int(f.area_km2)} km²`);
    lines.push(muted("DoD MIRTA. Sized by boundary area: no per-base headcount is published."));
    return lines.join("<br>");
  },
  range(r, m) {
    const comp = m.data.military?.components?.find((c) => c.id === r.component);
    return [
      `<b>${esc(r.name)}</b> ${muted(esc(r.state || ""))}`,
      `Restricted ground · ${esc(comp?.name || "")} · ${int(r.area_km2)} km²`,
      muted("One of the 30 largest DoD boundaries (MIRTA), drawn on the hexes it covers."),
    ].join("<br>");
  },
  wonder(x, m) {
    const k = t(WONDER_KINDS[x.kind]?.name || "Wonder", {
      park: "国家公园 / 5A名胜",
      university: "双一流顶尖高校",
      monument: "世界遗产 / 超级工程",
    }[x.kind] || "奇观地标");
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc([x.state].filter(Boolean).join("")))}`];
    if (x.kind === "university") {
      lines.push(t(`${esc(k)} · #${esc(x.rank)} by research spending`, `${esc(k)} · 位列第 ${esc(x.rank)}`));
      if (mt.rd_usd != null) lines.push(`R&amp;D ${usd(mt.rd_usd)} (FY${esc(mt.year)})${mt.federal_usd != null ? `, ${pct(mt.federal_usd / mt.rd_usd, 0)} federal` : ""}`);
      if (mt.enrollment != null) lines.push(t(`${int(mt.enrollment)} students (12-month headcount, ${esc(mt.enrollment_year)})`, `在校生规模约 ${int(mt.enrollment)} 人`));
    } else if (x.curated) {
      lines.push(t(`${esc(k)} · hand-picked (curated, not ranked by data)`, `${esc(k)} · 名录精选`));
      if (mt.visits != null) lines.push(t(`${num(mt.visits)} recreation visits (${esc(mt.year)})`, `年客流约 ${num(mt.visits)} 人次 (${esc(mt.year)})`));
      if (mt.designated) lines.push(t(`National Historic Landmark since ${esc(mt.designated)}`, `入选年份：${esc(mt.designated)}`));
    } else {
      lines.push(t(
        `${esc(k)} · #${esc(x.rank)} by visits${mt.unit_type ? ` among ${esc(mt.unit_type === "National Park" ? "National Parks" : "other park units")}` : ""}`,
        `${esc(k)}${mt.unit_type ? ` · ${esc(mt.unit_type)}` : ""}`,
      ));
      if (mt.visits != null) lines.push(t(`<b>${num(mt.visits)}</b> recreation visits (${esc(mt.year)})`, `年接待约 <b>${num(mt.visits)}</b> 人次 (${esc(mt.year)})`));
      if (mt.area_km2 != null) lines.push(`${int(mt.area_km2)} km²`);
    }
    if (rule?.text) lines.push(muted(esc(rule.text)));
    return lines.join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const tr = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const modeLabel = {
      truck: t("Truck", "公路货运"),
      rail: t("Rail", "铁路"),
      water: t("Water", "水运"),
      air: t("Air", "航空"),
    };
    const modes = Object.entries(r.modes || {}).filter(([, v]) => v >= 0.05).sort((p, q) => q[1] - p[1])
      .map(([k, v]) => `${esc(modeLabel[k] || MODE_STYLE[k]?.label || k)} ${Math.round(v * 100)}%`).join(" · ");
    const com = tr.commodities?.[r.top_commodity];
    const val = r.value_mcny != null ? usd(r.value_mcny * 1e6) : usd((r.value_musd || 0) * 1e6);
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(t(`trade route #${esc(r.rank)}`, `第 ${esc(r.rank)} 大货运走廊`))}`,
      t(
        `<b>${val}</b> of freight a year, ${num((r.tons_k || 0) * 1e3)} short tons (FAF ${esc(tr.year ?? "")} estimate)`,
        `年货值约 <b>${val}</b> · 货运量 ${num((r.tons_k || 0) * 1e3)} 吨 (${esc(tr.year ?? "")})`,
      ),
    ];
    if (modes) lines.push(modes);
    if (com) lines.push(t(`Top commodity: ${esc(com)}`, `主力货品：${esc(com)}`));
    lines.push(muted(t("Both directions summed. Drawn as an arc between each zone's largest city: FAF records where freight starts and ends, not its route.", "为省区中心城市间的示意走廊连线。")));
    return lines.join("<br>");
  },
};
