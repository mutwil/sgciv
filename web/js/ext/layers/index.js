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

const TOGGLES = [
  { id: "roads", label: "Expressways", icon: "t-road", def: true, title: "Singapore's 9 expressways (PIE, AYE, CTE, ECP, SLE, BKE, TPE, KJE, MCE)", layers: ["roads"] },
  { id: "rail", label: "MRT lines", icon: "t-rail", def: true, title: "Singapore's 6 MRT trunk lines (NSL, EWL, NEL, CCL, DTL, TEL)", layers: ["rail"] },
  { id: "hubs", label: "Ports & airports", icon: "d-harbor", def: true, title: "Port of Singapore terminals (M650381) and Changi / Seletar airports (M650601)", layers: ["hubs"] },
  { id: "military", label: "Military", icon: "m-army", def: true, title: "SAF bases (Army, RSAF, RSN) and Pulau Tekong / Western training areas", layers: ["forts", "restricted", "plates"] },
  { id: "wonders", label: "Wonders", icon: "w-landmark", def: true, title: "Nature reserves, all 6 Autonomous Universities, and iconic Singapore landmarks", layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: "Commute corridors", icon: "t-trade", def: false, title: "Largest inter-region commuting flows (SingStat C020155)", layers: ["trade"] },
];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((t) => [t.id, t.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  for (const t of TOGGLES) {
    app.ui.addMapToggle({
      id: t.id, label: t.label, icon: t.icon, title: t.title, default: t.def,
      get: () => on[t.id],
      set: (v) => {
        on[t.id] = !!v;
        app.requestDraw();
      },
    });
  }

  const apply = (name, data) => {
    model.setData(name, data);
    app.requestDraw();
  };
  for (const name of ["infrastructure", "military", "wonders", "trade"]) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers };
}
