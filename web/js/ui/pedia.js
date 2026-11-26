// The Almanac: what every number means and exactly where it comes from (sgciv — Singapore).
import { resolveTables } from "../terrain.js";
import { esc } from "../format.js";
import { parseHex, luminance } from "../color.js";
import { icon, glyph } from "./icon.js";

const COVER_ICON = { forest_deciduous: "l-forest", forest_evergreen: "l-forest", forest_mixed: "l-forest", cropland: "l-farmland", pasture: "l-farmland", urban: "l-developed" };
const inkOn = (hex) => {
  try { return /^#[0-9a-f]{6}$/i.test(hex || "") && luminance(parseHex(hex)) > 0.4 ? "#1c1710" : "#f8f0d8"; } catch { return "#f8f0d8"; }
};
const CATEGORY = { energy: "Power, Solar & Water Tech", mineral: "Refining & LNG Hubs", agri: "Urban Farms" };

export function initPedia(data) {
  const modal = document.getElementById("pedia");
  const card = modal.querySelector(".modal-card");
  const nav = document.getElementById("pedia-nav");
  const body = document.getElementById("pedia-body");
  const srcName = (id) => data.sources?.find((s) => s.id === id)?.title || id || "";
  let restoreFocus = null;

  const h2 = (ic, fb, text) => `<h2>${icon(ic, fb, { size: 24 })}<span>${esc(text)}</span></h2>`;

  const pages = {
    "About this map": () => `
      ${h2("pedia", "📖", "About this map")}
      <p>This is the real <b>Singapore</b>, drawn like a 4X strategy game. Nothing is invented: every hex, town,
      power plant, hawker centre, MRT corridor, lens and statistic comes from official public Singapore and international datasets, listed under <i>Sources</i>.</p>
      <h4>How it's built</h4>
      <p>Singapore — the main island plus Sentosa, Jurong Island, Pulau Ubin, Pulau Tekong and the Southern Islands — is projected
      (Albers equal-area conic centred on 103.82°E, 1.35°N) and cut into ${data.world.grid.cols}×${data.world.grid.rows}
      hexes, each ${(data.world.grid.radius * 2 * 1000).toFixed(0)} m corner to corner (~0.32 km²). Each hex belongs to the URA Planning Region
      and Planning Area under its centre. Elevation comes from Copernicus GLO-30 30 m radar DEM, land cover from ESA WorldCover 10 m Sentinel-2 imagery, and strait bathymetry from NOAA ETOPO1.</p>
      <p><b>Towns &amp; Hubs</b> partition all 55 URA Master Plan 2019 Planning Areas into 33 iconic hubs anchored by <b>Marina Bay ★</b> (Central Core). Resident totals reflect SingStat GHS 2025 Citizens &amp; PRs (4.20M); total population including 1.98M non-residents is 6.21M (SingStat M810001 2026).</p>
      <h4>Controls</h4>
      <p>Drag or arrow keys / WASD to pan · scroll, +/– or double-click to zoom · click a town or region to open it ·
      / or ⌘K to search · L to cycle lenses · R to show or hide energy &amp; water sites · ? for all shortcuts · Esc to close.</p>
      <p>Built on the MIT-licensed <i>usaciv</i> map engine, adapted for Singapore with real SingStat, URA, HDB, SPF, NEA, NParks, OpenAlex, Copernicus DEM and ESA WorldCover data.</p>`,
    Yields: () => `
      ${h2("y-production", "⚙️", "Yields")}
      <p>Strategy-game yields mapped onto real SingStat measures. Job-based yields count <i>employed residents</i> by industry (SingStat C020136). <b>Gold is GDP</b>: annual output in current Singapore dollars (S$) from SingStat M015731 (S$789.5B in 2025), apportioned across hubs by workplace jobs (C020150).</p>
      <table>${data.nation.yields.map((y) => `<tr><td class="ic" style="color:${esc(y.color)}">${glyph(y, 26)}</td><td><b style="color:${esc(y.color)}">${esc(y.label)}${y.key === "gold" ? " (GDP)" : ""}</b><br>${esc(y.description)}</td></tr>`).join("")}</table>
      <h4>Prosperity &amp; housing</h4>
      <p>Household income = median annual household employment income (SingStat C020145 × 12). HDB Resale Price = trailing 12-month median public-housing resale price from the HDB Resale Register (data.gov.sg). Homeownership = owner-occupied share (C020142).</p>`,
    Regions: () => `
      ${h2("terrain", "🗺️", "URA Planning Regions")}
      <p>Click any land hex without a town banner to open its URA Planning Region. Singapore is divided into <b>5 official Planning Regions</b> (Central, East, North-East, North and West) and <b>55 Master Plan 2019 Planning Areas</b>.</p>
      <p>All 55 individual Planning Areas are mapped across all 30 lenses and explorable individually in the <b>Explorer</b> advisor.</p>`,
    Terrain: () => {
      const t = data.w?.tables || resolveTables(data.world.tables);
      const hasCover = Array.isArray(data.world.cover);
      const row = (x) => `<tr><td class="nm">${x.color ? `<span class="swatch" style="background:${esc(x.color)}"></span>` : ""}${
        COVER_ICON[x.key] ? icon(COVER_ICON[x.key], "", { size: 15 }) + " " : ""}<b>${esc(x.name)}</b></td><td>${esc(x.rule || "")}</td></tr>`;
      return `
      ${h2("terrain", "🗺️", "Terrain")}
      <p>Each Singapore land hex averages 30 m Copernicus GLO-30 radar elevation (from reclaimed Marina Bay &amp; Tuas lowlands up to Bukit Timah Hill at 163.6 m, Bukit Gombak 133 m and Mount Faber 105 m), while ocean depths come from NOAA ETOPO1.</p>
      <h4>${icon("l-forest", "🌴", { size: 16 })} Land cover (ESA WorldCover 2021)</h4>
      ${hasCover
        ? `<p>The base colour of each Singapore hex comes from Sentinel-2 10 m satellite imagery sampled across 19 points per hex: primary equatorial rainforest (Central Catchment &amp; Bukit Timah), mangroves (Sungei Buloh, Chek Jawa), urban HDB towns, parks, Kranji farms and coastal reclamation.</p>
           <table>${t.cover.filter((x) => x.id > 0).map(row).join("")}</table>`
        : `<p class="muted">This data build has no land-cover layer yet.</p>`}
      <h4>Relief</h4>
      <table>${t.relief.map(row).join("")}</table>
      <h4>${icon("r-hydro", "💧", { size: 16 })} Water &amp; Reservoirs</h4>
      <table>${t.water.filter((x) => x.id > 0).map(row).join("")}</table>
      <h4>Beyond the straits</h4>
      <p class="muted">Southern Johor (Malaysia) across the Johor Strait to the north and Batam/Bintan (Indonesia) across the Singapore Strait to the south are drawn under affectionate Carta Marina fog of war.</p>`;
    },
    Lenses: () => `
      ${h2("layers", "▤", "Lenses")}
      <p>Lenses recolour the map by one real indicator across all 55 URA Planning Areas (${esc(data.lenses.vintage)}). Each hex is sampled at 7 points against official Master Plan 2019 boundaries and weighted by resident population.</p>
      <p>The legend histogram shows how many hexes fall at each value. Hover or drag on it to isolate a range on the map.</p>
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
      if (!r?.types?.length) return `${h2("resources", "⚡", "Resources")}<p class="muted">This data build has no resources layer.</p>`;
      const count = new Map();
      for (const it of r.items || []) count.set(it.type, (count.get(it.type) || 0) + 1);
      const cats = [...new Set(r.types.map((t) => t.category || "other"))];
      return `
      ${h2("resources", "⚡", "Energy, Water & Petrochemicals")}
      <p>Resources mark Singapore's CCGT power stations (Tuas, Senoko, Pulau Seraya, Merlimau, PacificLight), Tengeh 60 MWp floating solar farm &amp; HDB SolarNova clusters, Jurong Island &amp; Pulau Bukom refineries, Singapore LNG terminal, and PUB Four National Taps (NEWater &amp; desalination). Press <b>R</b> to toggle them.</p>
      ${cats.map((c) => `<h4>${esc(CATEGORY[c] || c)}</h4><table class="res-table">
        <tr><th></th><th>Type</th><th>What counts</th><th>Sites</th></tr>
        ${r.types.filter((t) => (t.category || "other") === c).map((t) => `<tr>
          <td class="ic"><span class="res-ic" style="background:${esc(t.color || "#24384f")};color:${inkOn(t.color)}">${glyph(t, 20)}</span></td>
          <td class="nm"><b>${esc(t.name)}</b>${t.unit ? `<br><span class="muted">value in ${esc(t.unit)}</span>` : ""}</td>
          <td>${esc(t.description || "")}<br><span class="muted">Source: ${esc(srcName(t.source))}</span></td>
          <td class="num">${count.get(t.id) || 0}</td></tr>`).join("")}</table>`).join("")}`;
    },
    Sources: () => `
      ${h2("pedia", "📖", "Sources")}
      ${data.sources.map((s) => `
        <h4>${esc(s.title)}</h4>
        <p>${esc(s.description)}<br>
        <span class="muted">${esc(s.publisher)} · ${esc(s.license)}${s.vintage ? " · " + esc(s.vintage) : ""} ·
        <a href="${esc(s.homepage)}" target="_blank" rel="noopener">homepage</a></span></p>
        <table>${(s.files || []).map((f) => `<tr><td><code>${esc(f.file || f.url)}</code></td><td class="muted" style="white-space:nowrap">${esc((f.retrieved || "").slice(0, 10))}<br>${((f.bytes || 0) / 1e6).toFixed(2)} MB</td></tr>`).join("")}</table>`).join("")}`,
  };

  const show = (name) => {
    if (name === "States" || name === "Provinces") name = "Regions";
    if (!pages[name]) name = "About this map";
    body.innerHTML = pages[name]();
    body.scrollTop = 0;
    nav.querySelectorAll("button").forEach((b) => {
      const on = b.dataset.page === name;
      b.classList.toggle("active", on);
      b.setAttribute("aria-current", on ? "page" : "false");
    });
  };
  nav.innerHTML = `<div class="hd">Almanac</div>` + Object.keys(pages).map((p) => `<button data-page="${esc(p)}">${esc(p)}</button>`).join("");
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
  modal.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    const f = [...card.querySelectorAll("button, a[href], [tabindex]:not([tabindex='-1'])")].filter((x) => x.offsetParent);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });

  return {
    open(page = "About this map") {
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
