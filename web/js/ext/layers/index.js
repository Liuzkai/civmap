// Map-art extension: tile improvements (Interstates and major highways, railroads, ports, airports),
// military forts and restricted ground, wonders and protected land, and freight trade routes, each as a static layer
// drawn into the cached map (nothing animates; an idle map draws no frames), with a switch in the "Map" menu.
//
// Data: infrastructure.json, military.json, wonders.json and trade.json (loaded eagerly by main.js right after the
// first frame; app.loadData returns the same promise). A missing file (null) leaves its layers off and their switches
// harmless. Defaults: roads, rail, ports & airports, military and wonders on (roads, rail and hubs only from the region
// view in: see each layer's minRpx), trade routes off.
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";
import { IS_CN, t } from "../../i18n.js";

const TOGGLES = [
  { id: "roads", label: t("Roads", "公路网"), icon: "t-road", def: true, title: t("Interstates and major highways (Natural Earth, as map art)", "高速公路与干线公路（Natural Earth）"), layers: ["roads"] },
  { id: "rail", label: t("Railroads", "铁路网"), icon: "t-rail", def: true, title: t("Main and secondary rail lines (Natural Earth, as map art)", "铁路与高铁干线网络（Natural Earth）"), layers: ["rail"] },
  { id: "hubs", label: t("Ports & airports", "港口与机场"), icon: "d-harbor", def: true, title: t("USACE principal ports by tonnage, FAA primary and cargo airports", "全国主要沿海内河港口与民航枢纽机场"), layers: ["hubs"] },
  ...(!IS_CN ? [{ id: "military", label: "Military", icon: "m-army", def: true, title: "DoD installations as forts, the largest ranges as restricted ground", layers: ["forts", "restricted", "plates"] }] : []),
  { id: "wonders", label: t("Wonders", "奇观名胜"), icon: "w-landmark", def: true, title: t("Most-visited parks, top research universities and curated landmarks", "世界遗产、国家公园、5A景区、双一流高校与超级工程"), layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: t("Trade routes", "货运走廊"), icon: "t-trade", def: false, title: t("The 40 largest freight flows between states (FAF5 estimates)", "跨省区大宗货流主走廊"), layers: ["trade"] },
];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((tg) => [tg.id, tg.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  for (const tg of TOGGLES) {
    app.ui.addMapToggle({
      id: tg.id, label: tg.label, icon: tg.icon, title: tg.title, default: tg.def,
      get: () => on[tg.id],
      set: (v) => {
        on[tg.id] = !!v;
        app.requestDraw();
      },
    });
  }

  const apply = (name, data) => {
    model.setData(name, data);
    app.requestDraw();
  };
  const FILES = IS_CN ? ["infrastructure", "wonders", "trade"] : ["infrastructure", "military", "wonders", "trade"];
  for (const name of FILES) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers };
}
