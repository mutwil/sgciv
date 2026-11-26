// People advisor: population, growth, density, age and immigration.
import { esc, fin, colorScale, robustDomain, RAMPS } from "../core/util.js";
import { pct, int, signedPct, count3, fmtShort, fmtValue } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, mapPicker, frameBtn, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { growthLens } from "../core/lenses.js";

const METRO_MIN = 40000;

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { states, metros, counties } = data.levels;
  const yrs = n.growth_years || [];

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "Residents", value: count3(n.population), sub: data.vintage },
    { label: `Growth ${yrs.map((y) => String(y).slice(-2)).join("–")}`, value: signedPct(n.growth, 2), sub: `Total pop: ${count3(n.total_population || 6208523)}` },
    { label: "Towns & Hubs", value: int(metros.rows.length), sub: counties ? `${int(counties.rows.length)} Planning Areas` : "" },
  ]));

  // --- the map: density by default, showing Singapore's high-rise estates --------------------------------------
  const mapRow = document.createElement("div");
  mapRow.className = "adv-sec adv-mapsec";
  el.appendChild(mapRow);
  const lensOpt = (value, label, id) => ({ value, label, lens: () => id });
  const picker = mapPicker(ctx, mapRow, {
    value: counties ? "density" : "terrain",
    options: [
      ...(counties ? [lensOpt("density", "Density", "density"), lensOpt("age", "Median age", "age"), lensOpt("senior_share", "Seniors 65+", "senior_share"), lensOpt("english_home", "English %", "english_home")] : []),
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  // --- youngest vs oldest Planning Areas (SingStat C020123) -----------------------------------------------------
  if (counties) {
    const ageRows = counties.rows.filter((r) => fin(r.v.median_age) && (r.v.population || 0) >= 15000);
    const oldest = topBy(ageRows, (r) => r.v.median_age, { n: 8 });
    const youngest = topBy(ageRows, (r) => r.v.median_age, { n: 8, asc: true });
    const gBody = section(el, { title: "Youngest & oldest estates", note: `Median resident age across Singapore's Planning Areas of 15K+ residents (SingStat GHS 2025 C020123). New BTO towns like Punggol & Sengkang are a decade younger than mature estates like Outram & Bukit Merah.` });
    const maxA = Math.max(...oldest.map((x) => x.v), 55);
    const mk = (list, tone) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: `${x.r.sub} · ${count3(x.r.v.population)}`, value: x.v, text: `${x.v.toFixed(1)} yrs`, tone, row: x.r }));
    const opts = {
      max: maxA,
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r.row]) : null),
      onClick: (r) => counties.focus(r.row),
    };
    gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Youngest Planning Areas (new BTO towns)</h4>`);
    barList(gBody, { ...opts, rows: mk(youngest, "good"), ariaLabel: "Youngest Planning Areas" });
    gBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Oldest Planning Areas (mature estates)</h4>`);
    barList(gBody, { ...opts, rows: mk(oldest, "bad"), ariaLabel: "Oldest Planning Areas" });
  }

  if (!counties) {
    el.insertAdjacentHTML("beforeend", `<p class="adv-empty pad">counties.json is not built, so the Planning Area charts are missing.</p>`);
    el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["singstat_areas"], []));
    return {};
  }

  // --- density --------------------------------------------------------------------------------------------------
  const dBody = section(el, { title: "How crowded", note: "Planning Areas by residents per km² (log scale). Switch to <i>people</i> to weight each area by its population: most Singaporeans live in high-rise estates of 15,000–35,000 residents/km². Hover a bar to highlight matching Planning Areas." });
  const dCtl = document.createElement("div");
  dCtl.className = "adv-row";
  dBody.appendChild(dCtl);
  let weighted = false, pinnedBin = null;
  segmented(dCtl, { label: "Count", value: "counties", options: [{ value: "counties", label: "Planning Areas" }, { value: "people", label: "People" }], onChange: (v) => { weighted = v === "people"; drawHist(); } });
  const dLens = document.createElement("button");
  dLens.type = "button";
  dLens.className = "adv-mini";
  dLens.textContent = "Colour the map by density";
  dLens.addEventListener("click", () => picker.set("density"));
  dCtl.appendChild(dLens);
  const histHost = document.createElement("div");
  dBody.appendChild(histHost);
  const binInfo = document.createElement("div");
  binInfo.className = "adv-brushinfo";
  dBody.appendChild(binInfo);
  let hist = null;
  const sgDensity = counties.rows.reduce((a, r) => a + (r.v.population || 0), 0) / counties.rows.reduce((a, r) => a + (r.v.land_km2 || 0), 0);
  const cByKey = counties.byKey;
  const densRamp = RAMPS.heat;
  function drawHist() {
    histHost.innerHTML = "";
    const vals = counties.rows.map((r) => ({ key: r.key, v: r.v.density, w: r.v.population }));
    const dom = [50, 45000];
    hist = histogram(histHost, {
      values: vals, log: true, bins: 22, domain: dom, weighted, height: 130,
      fmt: (v) => fmtShort("float", v), unitLabel: "Planning Areas", weightFmt: (w) => `${count3(w)} people`,
      label: "Histogram of Planning Area population density",
      colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: densRamp })(t),
      markers: [{ v: sgDensity, label: "Singapore average" }],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => cByKey.get(k)), { dim: true }) : null),
      onClick: (bin) => {
        pinnedBin = pinnedBin === bin.i ? null : bin.i;
        const rows = pinnedBin != null ? bin.keys.map((k) => cByKey.get(k)) : [];
        link.base(rows.length ? rowsHighlight(counties, rows, { dim: true }) : null, { frame: rows.length > 1 });
        binInfo.innerHTML = rows.length ? `<b>${int(rows.length)}</b> Planning Areas of ${fmtShort("float", bin.x0)}–${fmtShort("float", bin.x1)} people/km² · ${count3(rows.reduce((a, r) => a + (r.v.population || 0), 0))} people ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
      },
    });
  }
  binInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { pinnedBin = null; link.base(null); binInfo.innerHTML = ""; } });
  drawHist();

  // --- age and home language ------------------------------------------------------------------------------------
  const aBody = section(el, { title: "Age and home language", note: "Each dot is a Planning Area: median age across, English-at-home share up (SingStat C020127), size = residents, colour = density. Drag a rectangle to select areas on the map." });
  const aCtl = document.createElement("div");
  aCtl.className = "adv-row";
  aBody.appendChild(aCtl);
  aCtl.innerHTML = `<span class="adv-note">Colour the map by</span><button type="button" class="adv-mini" data-map="age">median age</button><button type="button" class="adv-mini" data-map="english_home">English at home</button>`;
  aCtl.addEventListener("click", (e) => { const v = e.target.closest("[data-map]")?.dataset.map; if (v) picker.set(v); });
  const dDom = robustDomain(counties.rows.map((r) => r.v.density), 0.02, true) || [200, 30000];
  const dColor = colorScale({ type: "seq", domain: dDom, log: true, ramp: RAMPS.heat });
  const big = topBy(counties.rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key);
  const scatter = createScatter(aBody, {
    height: 310,
    points: counties.rows.map((r) => ({ key: r.key, x: r.v.median_age, y: r.v.english_share, s: r.v.population, c: r.v.density, label: r.name, sub: r.sub, row: r })),
    x: { label: "Median age", fmt: (v) => String(+v.toFixed(0)) },
    y: { label: "English at home", fmt: (v) => fmtShort("pct", v) },
    size: { label: "Population", fmt: count3, max: 14, min: 1.8 },
    color: (c) => dColor(c), colorLabel: "Density", colorFmt: (v) => `${fmtValue("float", v)} /km²`,
    labels: big,
    refX: fin(medianOf(counties.rows, "median_age")) ? [{ v: medianOf(counties.rows, "median_age"), label: "median PA" }] : [],
    onHover: (p) => link.hover(p ? rowsHighlight(counties, [p.row]) : null),
    onClick: (p) => counties.focus(p.row),
    onBrush: (set) => {
      const sel = set ? counties.rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(counties, sel, { dim: true }) : null, { frame: sel.length > 1 });
      selInfo.innerHTML = sel.length ? selSummary(sel) : "";
    },
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: dDom, log: true, fmt: (v) => fmtShort("float", v), label: "People per km²" }));
  const selInfo = document.createElement("div");
  selInfo.className = "adv-brushinfo";
  aBody.appendChild(selInfo);
  function selSummary(sel) {
    const pop = sel.reduce((a, r) => a + (r.v.population || 0), 0);
    const top = [...sel].sort((a, b) => (b.v.population || 0) - (a.v.population || 0)).slice(0, 5);
    return `<b>${int(sel.length)}</b> Planning Areas · ${count3(pop)} residents (${pct(pop / n.population)} of SG)<br><span class="sub">Largest: ${top.map((r) => `${esc(r.name)}, ${esc(r.sub)}`).join(" · ")}</span> ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>`;
  }
  selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) { scatter.setSelected(null); link.base(null); selInfo.innerHTML = ""; } });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["singstat_areas", "singstat_nation"], [
    "Planning Area population, 5-year age brackets (C020123) and home language (C020127) come from SingStat GHS 2025 (4.20M Citizens & PRs).",
    "Total Singapore population including 1.98M non-residents is 6.21M (SingStat M810001, 2026).",
    "Density divides resident population by URA Master Plan 2019 Planning Area land area.",
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      hist?.setHot(r ? hist.binOf(r.v.density)?.i ?? null : null);
    },
    onEscape() {
      if (scatter.selected || pinnedBin != null) {
        scatter.setSelected(null); pinnedBin = null; link.base(null); selInfo.innerHTML = ""; binInfo.innerHTML = "";
        return true;
      }
      return false;
    },
  };
}

function medianOf(rows, k) {
  const s = rows.map((r) => r.v[k]).filter(fin).sort((a, b) => a - b);
  return s.length ? s[Math.floor(s.length / 2)] : null;
}
