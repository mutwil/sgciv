// Prosperity & Housing advisor: income vs home values, poverty, rents and unemployment.
import { esc, fin, colorScale, RAMPS } from "../core/util.js";
import { money, dollars, pct, int, count3, fmtShort } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, lensButton, sourcesHtml, topBy, frameBtn } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";

const METRO_MIN = 40000;
const BIG_METRO = 50000;

export function mount(ctx) {
  const { app, data, el, link } = ctx;
  const n = data.nat;
  const { states, metros, counties } = data.levels;

  el.insertAdjacentHTML("beforeend", tiles([
    { label: "Median HH income", value: dollars(n.median_income), sub: "per household / yr (GHS 2025)" },
    { label: "Median HDB resale", value: money(n.home_value), sub: `${(n.home_value / n.median_income).toFixed(1)}× HH income` },
    { label: "Resident unemp.", value: pct(n.unemployment), sub: "1.9% total · SingStat" },
  ]));

  // --- income vs home value -------------------------------------------------------------------------------------
  const aBody = section(el, { title: "What an HDB flat costs", note: "Trailing 12-month median HDB resale flat price (HDB Resale Register) against annualised median household income (SingStat C020145). Dashed lines mark 4×, 6× and 8× household income. Drag a rectangle to select areas." });
  const aCtl = document.createElement("div");
  aCtl.className = "adv-row";
  aBody.appendChild(aCtl);
  let level = counties ? "counties" : "metros";
  segmented(aCtl, { label: "Places", value: level, options: [...(counties ? [{ value: "counties", label: "Planning Areas" }] : []), { value: "metros", label: "Towns" }], onChange: (v) => { level = v; drawAfford(); } });
  for (const [id, label] of [["income", "Income lens"], ["home", "HDB price lens"]]) {
    const b = lensButton(app, id, label);
    if (b) aCtl.appendChild(b);
  }
  const ratioDomain = [2, 9];
  const ratioColor = colorScale({ type: "seq", domain: ratioDomain, ramp: RAMPS.heat });
  const lv = () => data.levels[level];
  const inc = (r) => (level === "counties" ? r.v.income : r.v.median_income);
  const ratioOf = (r) => (fin(r.v.home_value) && fin(inc(r)) && inc(r) > 0 ? r.v.home_value / inc(r) : null);
  const scatter = createScatter(aBody, {
    height: 310, points: [],
    x: { label: "Median HH income (yr)", fmt: money, log: true },
    y: { label: "Median HDB resale", fmt: money, log: true },
    size: { label: "Population", fmt: count3, max: 14, min: 1.8 },
    refLines: [{ k: 4, label: "4×" }, { k: 6, label: "6×" }, { k: 8, label: "8×" }],
    color: (c) => ratioColor(c), colorLabel: "HDB ÷ HH income", colorFmt: (v) => `×${(+v).toFixed(1)}`,
    onHover: (p) => { link.hover(p ? rowsHighlight(lv(), [p.row]) : null); affTable.setHot(p ? p.key : null, false); },
    onClick: (p) => lv().focus(p.row),
    onBrush: (set) => {
      const sel = set ? lv().rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(lv(), sel, { dim: true }) : null, { frame: sel.length > 1 });
      affTable.setSelected(set);
      selInfo.innerHTML = sel.length ? `<b>${int(sel.length)}</b> ${lv().label.toLowerCase()} selected · ${count3(sel.reduce((a, r) => a + (r.v.population || 0), 0))} people ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
    },
  });
  aBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.heat, domain: ratioDomain, fmt: (v) => `×${v}`, label: "HDB resale ÷ HH income" }));
  const selInfo = document.createElement("div");
  selInfo.className = "adv-brushinfo";
  aBody.appendChild(selInfo);
  const clearSel = () => { scatter.setSelected(null); affTable.setSelected(null); link.base(null); selInfo.innerHTML = ""; };
  selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) clearSel(); });
  aBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Affordability table</h4>`);
  const affTable = createTable(aBody, {
    caption: "HDB resale value to household income", rank: true, maxHeight: 260, rows: [], search: "Search places",
    columns: [
      { key: "name", label: "Place", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
      { key: "inc", label: "HH Income", value: inc, text: (r) => money(inc(r)) },
      { key: "home", label: "HDB resale", value: (r) => r.v.home_value, text: (r) => money(r.v.home_value) },
      { key: "ratio", label: "Ratio", value: (r) => ratioOf(r), html: (r) => fin(ratioOf(r)) ? `<span class="dot" style="background:${ratioColor(ratioOf(r))}"></span>×${ratioOf(r).toFixed(1)}` : "–" },
    ],
    sort: { key: "ratio", dir: "desc" },
    onHover: (r) => { link.hover(r ? rowsHighlight(lv(), [r]) : null); scatter.setHot(r ? r.key : null); },
    onClick: (r) => lv().focus(r),
  });
  function drawAfford() {
    clearSel();
    const rows = lv().rows.filter((r) => fin(ratioOf(r)));
    scatter.update({
      points: rows.map((r) => ({ key: r.key, x: inc(r), y: r.v.home_value, s: r.v.population, c: ratioOf(r), label: r.name, sub: r.sub, row: r })),
      labels: topBy(rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key),
    });
    affTable.setRows(rows);
  }
  drawAfford();

  // --- private vs public HDB housing ---------------------------------------------------------------------------
  let povHist = null;
  if (counties) {
    const pBody = section(el, { title: "Private vs public housing", note: "Planning Areas by private condo & landed housing share (SingStat C020141) vs HDB public estates." });
    const pCtl = document.createElement("div");
    pCtl.className = "adv-row";
    pBody.appendChild(pCtl);
    const lb = lensButton(app, "private_housing", "Private housing lens");
    if (lb) pCtl.appendChild(lb);
    const pHost = document.createElement("div");
    pBody.appendChild(pHost);
    const sgPriv = (() => {
      let a = 0, w = 0;
      for (const r of counties.rows) if (fin(r.v.private_share) && fin(r.v.population)) { a += r.v.private_share * r.v.population; w += r.v.population; }
      return w ? a / w : null;
    })();
    povHist = histogram(pHost, {
      values: counties.rows.map((r) => ({ key: r.key, v: r.v.private_share, w: r.v.population })), bins: 20, domain: [0, 1], height: 120,
      fmt: (v) => fmtShort("pct", v), unitLabel: "Planning Areas", label: "Histogram of Planning Area private housing share",
      colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: RAMPS.gold })(t),
      markers: fin(sgPriv) ? [{ v: sgPriv, label: `SG avg ${pct(sgPriv)}` }] : [],
      onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => counties.byKey.get(k)), { dim: true }) : null),
    });
    const povTable = createTable(pBody, {
      caption: "Planning Area private housing share", rank: true, maxHeight: 240, rows: counties.rows.filter((r) => fin(r.v.private_share)), search: "Search Planning Areas",
      columns: [
        { key: "name", label: "Planning Area", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
        { key: "population", label: "Residents", value: (r) => r.v.population, text: (r) => count3(r.v.population) },
        { key: "private_share", label: "Private %", value: (r) => r.v.private_share, text: (r) => pct(r.v.private_share), bar: { max: 1, color: "rgba(224,181,76,.45)" } },
        { key: "income", label: "HH Income", value: (r) => r.v.income, text: (r) => money(r.v.income) },
      ],
      sort: { key: "private_share", dir: "desc" },
      onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
      onClick: (r) => counties.focus(r),
    });
    ctx.cleanup(() => povTable.destroy());
  }

  // --- homeownership --------------------------------------------------------------------------------------------
  const hoHi = topBy(metros.rows, (r) => r.v.homeownership, { n: 8, min: METRO_MIN });
  const hoLo = topBy(metros.rows, (r) => r.v.homeownership, { n: 5, min: METRO_MIN, asc: true });
  if (hoHi.length) {
    const rBody = section(el, { title: "Homeownership by town", note: `Share of resident households owning their home (SingStat C020142; ~88% nationwide), for towns of ${count3(METRO_MIN)}+ residents.` });
    const hoRows = (list) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: x.r.sub, value: x.v, text: pct(x.v), row: x.r }));
    const rOpts = { onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null), onClick: (r) => metros.focus(r.row) };
    const rmax = Math.max(...hoHi.map((x) => x.v), 0.95);
    rBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Highest owner share</h4>`);
    barList(rBody, { ...rOpts, rows: hoRows(hoHi), max: rmax, ariaLabel: "Highest homeownership" });
    rBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Lowest owner share (more rentals &amp; city-fringe flats)</h4>`);
    barList(rBody, { ...rOpts, rows: hoRows(hoLo), max: rmax, ariaLabel: "Lowest homeownership" });
  }

  // --- unemployment ---------------------------------------------------------------------------------------------
  const uBody = section(el, { title: "Resident unemployment", note: `National resident unemployment rate (SingStat M182332, 2026: 2.9% resident / 1.9% total).` });
  const uHost = document.createElement("div");
  let uLevel = "states";
  segmented(uBody, { label: "Areas", value: uLevel, options: [{ value: "states", label: "Regions" }, { value: "metros", label: "Towns" }], onChange: (v) => { uLevel = v; drawU(); } });
  uBody.appendChild(uHost);
  function drawU() {
    uHost.innerHTML = "";
    const lvU = uLevel === "states" ? states : metros;
    const min = uLevel === "states" ? 0 : BIG_METRO;
    const high = topBy(lvU.rows, (r) => r.v.unemployment, { n: 8, min });
    const low = topBy(lvU.rows, (r) => r.v.unemployment, { n: 8, min, asc: true });
    const max = Math.max(...high.map((x) => x.v));
    const mk = (list) => list.map((x) => ({ key: x.r.key, label: x.r.name, sub: uLevel === "metros" ? x.r.sub : "", value: x.v, text: pct(x.v), tone: x.v > n.unemployment * 1.03 ? "bad" : x.v < n.unemployment * 0.97 ? "good" : null, row: x.r }));
    const o = { max, onHover: (r) => link.hover(r ? rowsHighlight(lvU, [r.row]) : null), onClick: (r) => lvU.focus(r.row) };
    uHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Highest</h4>`);
    barList(uHost, { ...o, rows: mk(high) });
    uHost.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Lowest</h4>`);
    barList(uHost, { ...o, rows: mk(low) });
  }
  drawU();

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["singstat_areas", "hdb_resale", "singstat_nation"], [
    "Home values reflect trailing 12-month median HDB public-housing resale flat prices in S$ (HDB Resale Register via data.gov.sg).",
    "Singapore's national Gini coefficient (SingStat C030036, 2025) is 0.452 on market income and 0.379 after government taxes and transfers.",
    "Household incomes (SingStat C020145 × 12), private dwelling share (C020141) and homeownership (C020142) come from the General Household Survey 2025.",
  ]));

  return {
    onMapHover(h) {
      const l = lv();
      const r = h.cell >= 0 ? l.rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      affTable.setHot(r ? r.key : null);
      if (povHist && counties) {
        const c = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
        povHist.setHot(c ? povHist.binOf(c.v.private_share)?.i ?? null : null);
      }
    },
    onEscape() {
      if (scatter.selected) { clearSel(); return true; }
      return false;
    },
  };
}
