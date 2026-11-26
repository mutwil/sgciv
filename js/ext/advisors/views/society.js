// Crime & Facts advisor ("Chief Inspector & Chronicler"):
// Real SPF crime by Neighbourhood Police Centre (M890931 & M890941), Fascinating Singapore 12 record cards,
// HDB Million-Dollar Resale & COE Quota Premium surge, Singapore's 6-faith mosaic (C020134),
// and interactive Planning Area leaderboards (income, HDB prices, MRT/car commute, hawkers, homeownership & degrees).
import { esc, fin, el as mk, colorScale, robustDomain, RAMPS } from "../core/util.js";
import { money, pct, int, count3, signedPct, fmtShort } from "../core/fmt.js";
import { shareBar, rampLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, mapPicker, frameBtn, sourcesHtml } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";

const TREND_METRICS = [
  { key: "total", label: "All 5 major", color: "#d65a5a" },
  { key: "outrage_modesty", label: "Outrage modesty", color: "#e07655" },
  { key: "housebreaking", label: "Housebreaking", color: "#c95b7a" },
  { key: "vehicle_theft", label: "Vehicle theft", color: "#4a86d6" },
  { key: "robbery", label: "Robbery", color: "#d98a2b" },
];

const CURIOUS_BOARDS = [
  { id: "income", label: "HH Income", lens: "income", fmt: (v) => money(v), note: "Median annual household employment income in S$ (SingStat GHS 2025 C020145 × 12)." },
  { id: "home_value", label: "HDB Price", lens: "home", fmt: (v) => money(v), note: "Median transacted HDB public-housing resale price over the past 12 months (HDB Register)." },
  { id: "hdb_million", label: "S$1M+ HDB", lens: "hdb_million", fmt: (v) => `${int(v)} flats`, note: "Number of public HDB resale flats sold for S$1,000,000+ over the trailing 12 months." },
  { id: "transit_share", label: "MRT & Bus", lens: "transit_share", fmt: (v) => pct(v, 1), note: "Share of employed residents commuting to work by MRT/LRT & public bus (SingStat C020139)." },
  { id: "car_share", label: "Car Drive", lens: "car_share", fmt: (v) => pct(v, 1), note: "Share commuting by private car despite S$100K+ COEs (SingStat C020139)." },
  { id: "commute", label: "Commute", lens: "commute", fmt: (v) => `${v.toFixed(0)} min`, note: "Mean one-way travel time to work in minutes (SingStat C020140)." },
  { id: "hawker_count", label: "Hawkers", lens: "hawker_centres", fmt: (v) => `${int(v)} centres`, note: "Public NEA hawker centres (UNESCO Intangible Cultural Heritage) in each Planning Area." },
  { id: "homeownership", label: "Owners %", lens: "homeownership", fmt: (v) => pct(v, 1), note: "Share of resident households living in owner-occupied homes (SingStat C020142)." },
];

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const soc = await app.loadData("society").catch(() => null);
  const { states: stLevel, counties } = data.levels;

  if (!soc) {
    el.insertAdjacentHTML("beforeend", `<p class="adv-empty pad">society.json is not built.</p>`);
    return {};
  }

  const cn = soc.crime?.national || {};
  const hl = soc.highlights || {};
  const coe = hl.coe || {};
  const hdbNat = hl.hdb?.national || {};

  // --- Headline tiles -------------------------------------------------------------------------------------------
  el.insertAdjacentHTML("beforeend", tiles([
    {
      label: "SPF major crime",
      value: fin(cn.per_10k_tot) ? `${cn.per_10k_tot.toFixed(1)} / 10K` : "–",
      sub: `${int(cn.total)} cases in ${cn.year || 2025} · ${signedPct(cn.total_chg_10y, 0)} vs 2015`,
      color: "#7ad69e",
    },
    {
      label: `COE Cat A (${coe.month || "2026"})`,
      value: coe.cat_a ? money(coe.cat_a) : "–",
      sub: `10-yr car permit · 1st bid ${coe.cat_a_1st ? money(coe.cat_a_1st) : "–"}`,
      color: "#f09a7f",
    },
    {
      label: "S$1M+ HDB flats",
      value: hdbNat.million_dollar_12m ? `${int(hdbNat.million_dollar_12m)}/yr` : "–",
      sub: `Top: ${hdbNat.top_sale ? money(hdbNat.top_sale.price) + " (" + hdbNat.top_sale.town + ")" : "–"}`,
      color: "#e8c77a",
    },
  ]));

  // --- Map colour picker ----------------------------------------------------------------------------------------
  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const hasL = (id) => app.lensById?.has(id);
  const picker = mapPicker(ctx, mapRow, {
    value: hasL("crime_rate") ? "crime_rate" : "terrain",
    options: [
      ...(hasL("crime_rate") ? [{ value: "crime_rate", label: "SPF Crime", lens: () => "crime_rate" }] : []),
      ...(hasL("loanshark_rate") ? [{ value: "loanshark_rate", label: "Loanshark", lens: () => "loanshark_rate" }] : []),
      ...(hasL("hdb_million") ? [{ value: "hdb_million", label: "S$1M+ HDB", lens: () => "hdb_million" }] : []),
      ...(hasL("hawker_centres") ? [{ value: "hawker_centres", label: "Hawkers", lens: () => "hawker_centres" }] : []),
      ...(hasL("transit_share") ? [{ value: "transit_share", label: "MRT & Bus", lens: () => "transit_share" }] : []),
      ...(hasL("car_share") ? [{ value: "car_share", label: "Cars", lens: () => "car_share" }] : []),
      ...(hasL("faith_tradition") ? [{ value: "faith_tradition", label: "Faiths", lens: () => "faith_tradition" }] : []),
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  // --- Section 1: Fascinating Singapore (12 Record-Holder Fact Cards) -------------------------------------------
  const facts = soc.facts || [];
  if (facts.length) {
    const fSec = section(el, {
      title: "Fascinating Singapore",
      kicker: "12 real record-holders from Singapore public data",
      note: "Hover any card to outline the Planning Area on the map; click to switch to its lens and fly straight there.",
    });
    const grid = mk("div", "adv-facts");
    fSec.appendChild(grid);
    grid.innerHTML = facts.map((f, i) => `
      <button type="button" class="adv-fact-card" data-fi="${i}">
        <span class="adv-fact-top"><span class="adv-fact-tag">${esc(f.tag)}</span><span class="adv-fact-src">${esc(f.source)}</span></span>
        <b class="adv-fact-stat">${esc(f.stat)}</b>
        <span class="adv-fact-title">${esc(f.title)}</span>
        <span class="adv-fact-detail">${esc(f.detail)}</span>
      </button>
    `).join("");

    const factRow = (f) => {
      if (f.geoid && counties) {
        const r = counties.byKey.get(f.geoid);
        if (r) return { level: counties, row: r };
      }
      if (f.state_abbr && stLevel) {
        const s = stLevel.byKey.get(f.state_abbr);
        if (s) return { level: stLevel, row: s };
      }
      return null;
    };

    grid.addEventListener("pointerover", (e) => {
      const b = e.target.closest("[data-fi]");
      if (!b) return;
      const f = facts[+b.dataset.fi];
      const hit = factRow(f);
      link.hover(hit ? rowsHighlight(hit.level, [hit.row], { dim: true, label: f.title }) : null);
    });
    grid.addEventListener("pointerleave", () => link.hover(null));
    grid.addEventListener("click", (e) => {
      const b = e.target.closest("[data-fi]");
      if (!b) return;
      const f = facts[+b.dataset.fi];
      if (f.lens && app.lensById?.has(f.lens)) ctx.setLens(f.lens);
      const hit = factRow(f);
      if (hit) hit.level.focus(hit.row);
    });
  }

  // --- Section 2: Crime & Safety in Singapore (SPF M890931 & M890941) -------------------------------------------
  const cSec = section(el, {
    title: `SPF Major Offences (${cn.year || 2025})`,
    kicker: "Singapore Police Force · SingStat M890931 & M890941",
    note: `Across ${(hl.population_breakdown?.total / 1e6 || 6.2).toFixed(2)}M people, Singapore recorded just ${int(cn.total)} selected major physical offences in ${cn.year || 2025} (${int(cn.robbery)} robberies, ${int(cn.snatch_theft)} snatch thefts, ${int(cn.housebreaking)} housebreakings) plus ${int(cn.uml_total)} unlicensed moneylending cases.`,
  });

  const cats = soc.crime?.categories || [];
  if (cats.length) {
    cSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Major physical offences by category</h4>`);
    shareBar(cSec, {
      parts: cats.map((c) => ({ key: c.key, label: c.label, value: c.count, color: c.color, text: int(c.count) })),
      onClick: (p) => {
        if (p?.key === "housebreaking" && hasL("housebreaking")) ctx.setLens("housebreaking");
        else if (p?.key === "outrage_modesty" && hasL("outrage_modesty")) ctx.setLens("outrage_modesty");
        else picker.set("crime_rate");
      },
    });
  }

  const trend = soc.crime?.trend || [];
  if (trend.length) {
    cSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Ten-year SPF trend (${trend[0].year}–${trend.at(-1).year})</h4>`);
    let tKey = "housebreaking";
    const tCtrl = mk("div", "adv-row");
    cSec.appendChild(tCtrl);
    const tChartHost = mk("div");
    cSec.appendChild(tChartHost);
    const tCaption = mk("p", "adv-note");
    cSec.appendChild(tCaption);
    segmented(tCtrl, {
      label: "Offence", value: tKey,
      options: TREND_METRICS.map((m) => ({ value: m.key, label: m.label })),
      onChange: (v) => { tKey = v; drawTrend(); },
    });
    function drawTrend() {
      const m = TREND_METRICS.find((x) => x.key === tKey) || TREND_METRICS[0];
      tChartHost.innerHTML = "";
      tChartHost.appendChild(trendColumns(trend, (y) => y[m.key] || 0, (y) => `${y.year}: ${int(y[m.key])} ${m.label.toLowerCase()}`, m.color));
      const v0 = trend[0][m.key] || 0, v1 = trend.at(-1)[m.key] || 0;
      const ch = v0 ? (v1 - v0) / v0 : 0;
      tCaption.innerHTML = `<b>${esc(m.label)}</b>: ${int(v0)} (${trend[0].year}) → <b>${int(v1)}</b> (${trend.at(-1).year}), a <b class="${ch <= 0 ? "good" : "bad"}">${signedPct(ch, 1)}</b> decade change.`;
    }
    drawTrend();
  }

  let crimeTable = null;
  let scatter = null;
  const clearSelRef = { fn: null };
  if (counties) {
    cSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Planning Areas by SPF NPC crime rate (per 10,000 residents)</h4>`);
    const cRows = counties.rows.filter((r) => fin(r.v.crime_rate));
    const maxCr = Math.max(1, ...cRows.map((r) => r.v.crime_rate || 0));
    crimeTable = createTable(cSec, {
      caption: "SPF selected major offences per 10,000 residents", rank: true, maxHeight: 240, search: "Search Planning Areas",
      rows: cRows,
      columns: [
        { key: "name", label: "Planning Area", align: "l", width: "minmax(0,1.55fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "crime_rate", label: "Major / 10K", value: (r) => r.v.crime_rate, text: (r) => r.v.crime_rate.toFixed(1), bar: { max: maxCr, color: "rgba(214,90,90,.36)" } },
        { key: "outrage_modesty", label: "Modesty", value: (r) => r.v.outrage_modesty, text: (r) => (fin(r.v.outrage_modesty) ? r.v.outrage_modesty.toFixed(1) : "–") },
        { key: "loanshark_rate", label: "Loanshark", value: (r) => r.v.loanshark_rate, text: (r) => (fin(r.v.loanshark_rate) ? r.v.loanshark_rate.toFixed(1) : "–"), hideBelow: 390 },
      ],
      sort: { key: "crime_rate", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });

    // Scatter: Crime vs Density or Household Income
    cSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">SPF rate vs resident density &amp; household income</h4>`);
    let xAxis = "density";
    const sCtl = mk("div", "adv-row");
    cSec.appendChild(sCtl);
    segmented(sCtl, {
      label: "X axis", value: xAxis,
      options: [{ value: "density", label: "Density (log)" }, { value: "income", label: "Household income" }],
      onChange: (v) => { xAxis = v; drawScatter(); },
    });
    const lsDom = robustDomain(cRows.map((r) => r.v.loanshark_rate), 0.05) || [0, 8];
    const lsColor = colorScale({ type: "seq", domain: lsDom, ramp: RAMPS.heat });
    scatter = createScatter(cSec, {
      height: 250, points: [],
      y: { label: "SPF major / 10,000", fmt: (v) => v.toFixed(1) },
      size: { label: "Residents", fmt: count3, max: 13, min: 2 },
      color: (c) => lsColor(c), colorLabel: "Loanshark / 10K", colorFmt: (v) => `${v.toFixed(1)}`,
      onHover: (p) => link.hover(p ? rowsHighlight(counties, [p.row]) : null),
      onClick: (p) => counties.focus(p.row),
      onBrush: (set) => {
        const sel = set ? counties.rows.filter((r) => set.has(r.key)) : [];
        link.base(sel.length ? rowsHighlight(counties, sel, { dim: true }) : null, { frame: sel.length > 1 });
        selInfo.innerHTML = sel.length ? `<b>${int(sel.length)}</b> areas · ${count3(sel.reduce((a, r) => a + (r.v.population || 0), 0))} residents ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
      },
    });
    cSec.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: lsDom, fmt: (v) => `${v.toFixed(1)}`, label: "Unlicensed moneylending harassment / 10,000" }));
    const selInfo = mk("div", "adv-brushinfo");
    cSec.appendChild(selInfo);
    clearSelRef.fn = () => { scatter.setSelected(null); link.base(null); selInfo.innerHTML = ""; };
    selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) clearSelRef.fn(); });
    function drawScatter() {
      clearSelRef.fn();
      const isDens = xAxis === "density";
      scatter.update({
        x: isDens
          ? { label: "Residents / km²", fmt: (v) => fmtShort("int", v), log: true }
          : { label: "Median annual household income (S$)", fmt: (v) => fmtShort("usd", v), log: false },
        points: cRows.map((r) => ({ key: r.key, x: isDens ? r.v.density : r.v.income, y: r.v.crime_rate, s: r.v.population, c: r.v.loanshark_rate, label: r.name, sub: r.sub, row: r })),
        labels: ["70123", "70124", "70136", "70144", "70116", "70133", "70108"],
      });
    }
    drawScatter();
  }

  // --- Section 3: Only in Singapore — COE Surge, Million-Dollar HDBs & Multi-Faith Mosaic -----------------------
  const sgSec = section(el, {
    title: "Only in Singapore: COE, HDB & 6 Faiths",
    kicker: "SingStat M651121, C020134 & HDB Resale Register",
    note: "Three numbers that define modern Singapore: a S$100K+ car-ownership permit, booming public HDB resale values, and 6 major world religions living side by side.",
  });
  const coeHist = coe.cat_a_history || [];
  if (coeHist.length) {
    sgSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">COE Cat A quota premium (${coeHist[0].year}–${coeHist.at(-1).year}, S$)</h4>`);
    sgSec.appendChild(trendColumns(coeHist, (y) => y.sgd, (y) => `${y.year}: S$${int(y.sgd)} (Cat A COE permit)`, "#e88b45"));
  }
  const hdbYr = hl.hdb?.yearly || [];
  if (hdbYr.length) {
    sgSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Million-dollar HDB public flat sales per year (${hdbYr[0].year}–${hdbYr.at(-1).year})</h4>`);
    sgSec.appendChild(trendColumns(hdbYr, (y) => y.million_dollar, (y) => `${y.year}: ${int(y.million_dollar)} S$1M+ HDB flats (median S$${int(y.median_price)})`, "#e0b54c"));
  }
  const relNat = hl.religion_national || [];
  if (relNat.length) {
    sgSec.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Multi-faith harmony (residents 15+, SingStat C020134)</h4>`);
    shareBar(sgSec, {
      parts: relNat.map((r) => ({ key: r.key, label: r.label, value: r.count, color: r.color, text: pct(r.share, 1) })),
      onClick: () => hasL("faith_tradition") && ctx.setLens("faith_tradition"),
    });
  }

  // --- Section 4: Curious Singapore Leaderboards ----------------------------------------------------------------
  let boardTable = null;
  if (counties) {
    const kSec = section(el, {
      title: "Singapore Planning Area leaderboards",
      kicker: "All 55 URA Planning Areas",
      note: "Switch metrics to compare household income, HDB resale prices, million-dollar flats, MRT vs car commuting, travel time, hawker centres and homeownership.",
    });
    let activeBoard = CURIOUS_BOARDS[0].id;
    const bCtrl = mk("div", "adv-row");
    kSec.appendChild(bCtrl);
    const bNote = mk("p", "adv-note");
    kSec.appendChild(bNote);
    const bHost = mk("div");
    kSec.appendChild(bHost);

    segmented(bCtrl, {
      label: "Metric", value: activeBoard,
      options: CURIOUS_BOARDS.map((b) => ({ value: b.id, label: b.label })),
      onChange: (v) => { activeBoard = v; drawBoard(); },
    });
    const mapBtn = mk("button", "adv-mini");
    mapBtn.type = "button";
    mapBtn.textContent = "Show on map";
    mapBtn.addEventListener("click", () => {
      const b = CURIOUS_BOARDS.find((x) => x.id === activeBoard);
      if (b && hasL(b.lens)) ctx.setLens(b.lens);
    });
    bCtrl.appendChild(mapBtn);

    function drawBoard() {
      const b = CURIOUS_BOARDS.find((x) => x.id === activeBoard) || CURIOUS_BOARDS[0];
      bNote.textContent = b.note;
      const rows = counties.rows.filter((r) => fin(r.v[b.id]) && r.v[b.id] > 0);
      const vmax = Math.max(1e-6, ...rows.map((r) => r.v[b.id] || 0));
      if (boardTable) { boardTable.destroy(); boardTable = null; }
      bHost.innerHTML = "";
      boardTable = createTable(bHost, {
        caption: `${b.label} by Planning Area`, rank: true, maxHeight: 240, search: "Search Planning Areas",
        rows,
        columns: [
          { key: "name", label: "Planning Area", align: "l", width: "minmax(0,1.6fr)", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
          { key: "pop", label: "Residents", value: (r) => r.v.population, text: (r) => count3(r.v.population) },
          { key: b.id, label: b.label, value: (r) => r.v[b.id], text: (r) => b.fmt(r.v[b.id]), bar: { max: vmax, color: "rgba(201,164,92,.36)" } },
        ],
        sort: { key: b.id, dir: "desc" },
        onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
        onClick: (r) => {
          if (hasL(b.lens)) ctx.setLens(b.lens);
          counties.focus(r);
        },
      });
    }
    drawBoard();
  }

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["singstat_nation", "singstat_areas", "hdb_resale", "sg_boundaries", "openalex_sg"], [
    "SPF selected major offences (SingStat M890931) cover Robbery, Housebreaking, Snatch Theft, Theft of Motor Vehicle and Outrage of Modesty across all Neighbourhood Police Centres.",
    "COE quota premiums (SingStat M651121) reflect the 10-year right to register a vehicle in Singapore, excluding the vehicle price, ARF taxes and ERP.",
    "HDB resale metrics aggregate live public transactions from the HDB Resale Register via data.gov.sg over the trailing 12-month window.",
    "Resident Planning Area counts (4.20M) reflect Singapore Citizens & Permanent Residents (GHS 2025); total population including 1.98M non-residents is 6.21M (M810001 2026).",
  ]));

  return {
    onMapHover(h) {
      const c = h.cell >= 0 && counties ? counties.rowAtCell(h.cell) : null;
      crimeTable?.setHot(c ? c.key : null, false);
      boardTable?.setHot(c ? c.key : null, false);
      scatter?.setHot(c ? c.key : null);
    },
    onEscape() {
      if (scatter?.selected) { clearSelRef.fn?.(); return true; }
      return false;
    },
  };
}

function trendColumns(items, val, label, color) {
  const W = 400, H = 104, m = { l: 4, r: 4, t: 10, b: 18 };
  const max = Math.max(1, ...items.map(val));
  const bw = (W - m.l - m.r) / items.length;
  const div = mk("div", "adv-hist adv-cols-chart");
  const first = items[0]?.year, last = items.at(-1)?.year;
  div.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="none" role="img" aria-label="Trend chart">
    ${items.map((it, i) => {
      const v = val(it);
      const h = (v / max) * (H - m.t - m.b);
      return `<g class="bin"><rect class="hit" x="${(m.l + i * bw).toFixed(2)}" y="${m.t}" width="${bw.toFixed(2)}" height="${H - m.t - m.b}"/><rect class="bar" x="${(m.l + i * bw + 1.5).toFixed(2)}" y="${(H - m.b - h).toFixed(2)}" width="${Math.max(2, bw - 3).toFixed(2)}" height="${h.toFixed(2)}" fill="${esc(color)}"/><title>${esc(label(it))}</title></g>`;
    }).join("")}
    <line x1="${m.l}" x2="${W - m.r}" y1="${H - m.b + 0.5}" y2="${H - m.b + 0.5}" class="axis"/>
    <text x="${m.l}" y="${H - 5}" class="tick">${first ?? ""}</text>
    <text x="${W - m.r}" y="${H - 5}" text-anchor="end" class="tick">${last ?? ""}</text>
    <text x="${m.l + 2}" y="${m.t + 8}" class="tick">${esc(count3(max))} max</text>
  </svg>`;
  return div;
}
