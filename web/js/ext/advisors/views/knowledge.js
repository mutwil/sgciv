// Knowledge advisor: OpenAlex Singapore scientific output (NUS, NTU, A*STAR, Duke-NUS, SGH, SMU, SUTD),
// university degrees, PMET workforce concentration, MRT/transit adoption & the Science yield.
import { esc, fin, el as mk, ratio, colorScale, robustDomain, RAMPS } from "../core/util.js";
import { money, pct, int, count3, fmtShort } from "../core/fmt.js";
import { barList, histogram, rampLegend } from "../core/charts.js";
import { createTable } from "../core/table.js";
import { createScatter } from "../core/scatter.js";
import { section, tiles, segmented, mapPicker, frameBtn, sourcesHtml, topBy } from "../core/view.js";
import { rowsHighlight } from "../core/data.js";
import { scienceLens } from "../core/lenses.js";
import { focusPoint } from "../core/frame.js";

const METRO_MIN = 30000;

export async function mount(ctx) {
  const { app, data, el, link } = ctx;
  const sciData = await app.loadData("science").catch(() => null);
  const n = data.nat;
  const nation = app.data.nation;
  const { metros, counties } = data.levels;
  const sci = nation.yields?.find((y) => y.key === "science");
  const sgSci = n.yields?.science;
  const sgShare = ratio(sgSci, n.employed);
  const wavg = (k) => {
    if (!counties) return null;
    let a = 0, w = 0;
    for (const r of counties.rows) if (fin(r.v[k]) && fin(r.v.population)) { a += r.v[k] * r.v.population; w += r.v.population; }
    return w ? a / w : null;
  };

  const sn = sciData?.national;
  el.insertAdjacentHTML("beforeend", tiles([
    sn
      ? { label: "Scientific output", value: `${count3(sn.works_annual_avg)}/yr`, sub: `${sn.works_per_1k_yr} papers / 1K · ${int(sn.total_institutions)} SG institutions`, color: "#7aaef5" }
      : { label: "Science workers", value: count3(sgSci), sub: `${pct(sgShare)} of employed`, color: sci?.color },
    sn
      ? { label: "University grads", value: count3(sn.uni_graduates), sub: `${sn.uni_share_pct}% of residents 15+ · ${pct(wavg("pmet_share"))} PMET` }
      : { label: "University grads", value: pct(wavg("bachelors")), sub: "residents 15+" },
    { label: "Science & tech jobs", value: count3(sgSci), sub: `${pct(sgShare)} employed · NUS h=${sn?.top_inst_h || "–"}`, color: sci?.color },
  ]));

  const mapRow = mk("div", "adv-sec adv-mapsec");
  el.appendChild(mapRow);
  const picker = mapPicker(ctx, mapRow, {
    value: counties && app.lensById?.has("bachelors") ? "bachelors" : "science",
    options: [
      ...(counties && app.lensById?.has("sci_output") ? [{ value: "sci_output", label: "Research", lens: () => "sci_output" }] : []),
      ...(counties ? [{ value: "bachelors", label: "Degrees", lens: () => "bachelors" }] : []),
      ...(counties && app.lensById?.has("pmet_share") ? [{ value: "pmet_share", label: "PMETs", lens: () => "pmet_share" }] : []),
      { value: "science", label: "Science jobs", lens: () => scienceLens(data) },
      { value: "terrain", label: "Terrain", lens: () => null },
    ],
  });

  // --- OpenAlex Singapore research hubs -------------------------------------------------------------------------
  let instTable = null;
  const typeMeta = new Map((sciData?.types || []).map((t) => [t.type, t]));
  const typeColor = (t) => typeMeta.get(t)?.color || "#7aaef5";
  const typeLabel = (t) => typeMeta.get(t)?.label || t;
  const insts = sciData?.institutions || [];
  let sciBubbles = null;

  if (sciData && insts.length) {
    const oBody = section(el, {
      title: "Scientific output & research hubs",
      kicker: `OpenAlex · ${int(sn.total_institutions)} Singapore institutions`,
      note: `Singapore published ${int(sn.works_2025)} scholarly works in 2025 (~${int(sn.works_annual_avg)}/yr avg). Bubbles mark Singapore's top ${insts.length} universities, A*STAR institutes & academic hospitals (NUS, NTU, A*STAR, Duke-NUS, SGH, SMU, SUTD); click any row or bubble to fly to campus.`,
    });

    const flyInst = (it) => {
      if (!it || !fin(it.x) || !fin(it.y)) return;
      focusPoint(app, it.x, it.y, Math.min(app.cam.maxScale, Math.max(app.cam.scale, (app.cam.fitScale || 1) * 3.0)));
    };

    sciBubbles = ctx.bubbles("science", {
      rMax: 16, minR: 3.5, alpha: 0.34,
      tip: (b) => `<b>${esc(b.it.name)}</b><br>${esc(typeLabel(b.it.type))} · ${esc(b.it.city)} (${esc(b.it.state)})<br><b>${int(b.it.works)}</b> works · <b>${count3(b.it.citations)}</b> citations · h-index <b>${int(b.it.h_index)}</b>`,
      onHover: (b) => { instTable?.setHot(b ? b.key : null, false); },
      onClick: (b) => flyInst(b.it),
    });

    const activeTypes = new Set((sciData.types || []).slice(0, 6).map((t) => t.type));
    const chipRow = mk("div", "adv-chips");
    oBody.appendChild(chipRow);
    const vMax = Math.max(1, ...insts.map((x) => x.works));

    const drawChips = () => {
      chipRow.innerHTML = (sciData.types || []).filter((t) => insts.some((x) => x.type === t.type)).map((t) => {
        const on = activeTypes.has(t.type);
        const nIn = insts.filter((x) => x.type === t.type).length;
        return `<button type="button" class="adv-chip" role="checkbox" aria-checked="${on}" data-type="${esc(t.type)}" style="--cc:${esc(t.color)}"><i></i><span>${esc(t.label)}</span><span class="n">${nIn}</span></button>`;
      }).join("");
    };
    const syncInsts = () => {
      const vis = insts.filter((x) => activeTypes.has(x.type));
      sciBubbles.set(vis.map((x) => ({ key: x.id, x: x.x, y: x.y, value: x.works, color: typeColor(x.type), it: x })), { vMax });
      instTable?.setRows(vis);
    };
    chipRow.addEventListener("click", (e) => {
      const b = e.target.closest("[data-type]");
      if (!b) return;
      const t = b.dataset.type;
      if (activeTypes.has(t)) {
        if (activeTypes.size > 1) activeTypes.delete(t);
      } else {
        activeTypes.add(t);
      }
      drawChips();
      syncInsts();
    });
    drawChips();

    instTable = createTable(oBody, {
      caption: "Top Singapore research institutions (OpenAlex)", rank: true, maxHeight: 260, search: "Search NUS, NTU, A*STAR, Duke-NUS…",
      rowKey: (r) => r.id,
      rows: [],
      columns: [
        { key: "name", label: "Institution", align: "l", width: "minmax(0,1.9fr)", value: (r) => r.name, html: (r) => `<i class="dot" style="background:${esc(typeColor(r.type))}"></i>${esc(r.name)} <span class="sub">${esc(r.state)}</span>` },
        { key: "works", label: "Papers", value: (r) => r.works, text: (r) => count3(r.works), bar: { max: vMax, color: "rgba(74,134,214,.38)" } },
        { key: "citations", label: "Citations", value: (r) => r.citations, text: (r) => count3(r.citations) },
        { key: "h_index", label: "h-idx", value: (r) => r.h_index, text: (r) => int(r.h_index), hideBelow: 390 },
      ],
      sort: { key: "works", dir: "desc" },
      onHover: (r) => {
        sciBubbles.setHot(r ? r.id : null);
        const cr = r && counties ? counties.byKey.get(r.geoid) : null;
        link.hover(cr ? rowsHighlight(counties, [cr], { label: r.name }) : null);
      },
      onClick: (r) => flyInst(r),
    });
    syncInsts();

    const byYr = sciData.by_year || [];
    if (byYr.length) {
      oBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Annual Singapore scientific publications (${byYr[0].year}–${byYr.at(-1).year})</h4>`);
      oBody.appendChild(yearColumns(byYr, (y) => y.works, (y) => `${y.year}: ${int(y.works)} published works`, "#4a86d6"));
    }

    const flds = sciData.top_fields || [];
    if (flds.length) {
      oBody.insertAdjacentHTML("beforeend", `<h4 class="adv-h4">Top research fields (2020–2025 works)</h4>`);
      const fHost = mk("div");
      oBody.appendChild(fHost);
      barList(fHost, {
        rank: true, compact: true, ariaLabel: "Top Singapore research fields",
        rows: flds.slice(0, 10).map((f, i) => ({
          key: String(i), label: f.name, sub: pct(f.share, 1), value: f.works, text: count3(f.works), color: "#5fa8e0",
        })),
      });
    }
  }

  // --- Science yield --------------------------------------------------------------------------------------------
  const sBody = section(el, { title: "The Science yield", note: `${esc(sci?.description || "Workers in info-comm, R&D and professional services.")} Towns of ${count3(METRO_MIN)}+ residents for share ranking.` });
  const sHost = mk("div");
  let mode = "share";
  segmented(sBody, { label: "Rank by", value: mode, options: [{ value: "share", label: "Share of jobs" }, { value: "abs", label: "Most workers" }], onChange: (v) => { mode = v; drawSci(); } });
  const sMap = mk("button", "adv-mini");
  sMap.type = "button";
  sMap.textContent = "Colour the map by science jobs";
  sMap.addEventListener("click", () => picker.set("science"));
  sBody.querySelector(".adv-seg")?.after(sMap);
  sBody.appendChild(sHost);
  const share = (r) => ratio(r.v.y_science, r.v.employed);
  function drawSci() {
    sHost.innerHTML = "";
    const list = mode === "abs" ? topBy(metros.rows, (r) => r.v.y_science, { n: 12 }) : topBy(metros.rows, share, { n: 12, min: METRO_MIN });
    barList(sHost, {
      rank: true, ariaLabel: "Science leaders",
      rows: list.map((x) => ({ key: x.r.key, label: x.r.name, sub: mode === "abs" ? pct(share(x.r)) : `×${(share(x.r) / sgShare).toFixed(2)} SG`, value: x.v, text: mode === "abs" ? count3(x.v) : pct(x.v), color: sci?.color, row: x.r })),
      onHover: (r) => link.hover(r ? rowsHighlight(metros, [r.row]) : null),
      onClick: (r) => metros.focus(r.row),
    });
  }
  drawSci();

  if (!counties) return {};

  // --- Degrees vs Household Income ------------------------------------------------------------------------------
  const dBody = section(el, { title: "University degrees & household income", note: "Share of residents 15+ with a university degree against median annual household income; colour = PMET workforce share." });
  const dCtl = mk("div", "adv-row");
  dBody.appendChild(dCtl);
  let level = "counties";
  segmented(dCtl, { label: "Places", value: level, options: [{ value: "counties", label: "Planning Areas" }, { value: "metros", label: "Towns" }], onChange: (v) => { level = v; drawDeg(); } });
  const lv = () => data.levels[level];
  const inc = (r) => (level === "counties" ? r.v.income : r.v.median_income);
  const pmDom = robustDomain(counties.rows.map((r) => r.v.pmet_share), 0.05) || [0.4, 0.85];
  const pmColor = colorScale({ type: "seq", domain: pmDom, ramp: RAMPS.seq });
  const scatter = createScatter(dBody, {
    height: 290, points: [],
    x: { label: "University degree (15+)", fmt: (v) => fmtShort("pct", v) },
    y: { label: "Median annual household income (S$)", fmt: money, log: true },
    size: { label: "Residents", fmt: count3, max: 14, min: 2 },
    color: (c) => pmColor(c), colorLabel: "PMET share", colorFmt: (v) => pct(v),
    onHover: (p) => link.hover(p ? rowsHighlight(lv(), [p.row]) : null),
    onClick: (p) => lv().focus(p.row),
    onBrush: (set) => {
      const sel = set ? lv().rows.filter((r) => set.has(r.key)) : [];
      link.base(sel.length ? rowsHighlight(lv(), sel, { dim: true }) : null, { frame: sel.length > 1 });
      selInfo.innerHTML = sel.length ? `<b>${int(sel.length)}</b> places · ${count3(sel.reduce((a, r) => a + (r.v.population || 0), 0))} residents ${frameBtn()}<button type="button" class="adv-mini" data-clear>Clear</button>` : "";
    },
  });
  dBody.insertAdjacentHTML("beforeend", rampLegend({ ramp: RAMPS.seq, domain: pmDom, fmt: (v) => fmtShort("pct", v), label: "PMET share of employed residents" }));
  const selInfo = mk("div", "adv-brushinfo");
  dBody.appendChild(selInfo);
  const clearSel = () => { scatter.setSelected(null); link.base(null); selInfo.innerHTML = ""; };
  selInfo.addEventListener("click", (e) => { if (e.target.closest("[data-clear]")) clearSel(); });
  function drawDeg() {
    clearSel();
    const rows = lv().rows.filter((r) => fin(r.v.bachelors) && fin(inc(r)));
    scatter.update({
      points: rows.map((r) => ({ key: r.key, x: r.v.bachelors, y: inc(r), s: r.v.population, c: r.v.pmet_share ?? 0.6, label: r.name, sub: r.sub, row: r })),
      labels: topBy(rows, (r) => r.v.population, { n: 6 }).map((x) => x.r.key),
    });
  }
  drawDeg();

  // --- PMET distribution ----------------------------------------------------------------------------------------
  const bBody = section(el, { title: "PMET workforce by Planning Area", note: "Professionals, Managers, Executives & Technicians as a share of employed residents (SingStat C020137 2025)." });
  const bHost = mk("div");
  bBody.appendChild(bHost);
  const pmRows = counties.rows.filter((r) => fin(r.v.pmet_share));
  const pmMax = Math.max(0.8, ...pmRows.map((r) => r.v.pmet_share || 0));
  const pmHist = histogram(bHost, {
    values: pmRows.map((r) => ({ key: r.key, v: r.v.pmet_share })), bins: 18, domain: [0.35, Math.min(0.95, pmMax + 0.03)], height: 112,
    fmt: (v) => fmtShort("pct", v), unitLabel: "Planning Areas", label: "Histogram of PMET shares",
    colorOf: (_, t) => colorScale({ type: "seq", domain: [0, 1], ramp: RAMPS.seq })(t),
    onHover: (bin) => link.hover(bin ? rowsHighlight(counties, bin.keys.map((k) => counties.byKey.get(k)), { dim: true }) : null),
  });
  createTable(bBody, {
    caption: "Planning Area PMET & degree share", rank: true, maxHeight: 230, search: "Search Planning Areas",
    rows: pmRows,
    columns: [
      { key: "name", label: "Planning Area", align: "l", value: (r) => r.name, html: (r) => `${esc(r.name)} <span class="sub">${esc(r.sub)}</span>` },
      { key: "population", label: "Residents", value: (r) => r.v.population, text: (r) => count3(r.v.population) },
      { key: "pmet_share", label: "PMET %", value: (r) => r.v.pmet_share, text: (r) => pct(r.v.pmet_share), bar: { max: pmMax, color: "rgba(74,134,214,.4)" } },
      { key: "bachelors", label: "Degrees", value: (r) => r.v.bachelors, text: (r) => pct(r.v.bachelors) },
    ],
    sort: { key: "pmet_share", dir: "desc" },
    onHover: (r) => link.hover(r ? rowsHighlight(counties, [r]) : null),
    onClick: (r) => counties.focus(r),
  });

  el.insertAdjacentHTML("beforeend", sourcesHtml(data, ["openalex_sg", "singstat_areas"], [
    "Scientific output comes from OpenAlex (CC0), indexing 527 Singapore institutions (NUS, NTU, A*STAR, Duke-NUS, SGH, NUHS, SMU, SUTD & industry labs).",
    "University degrees (SingStat C020135) and PMET occupation shares (C020137) come from the General Household Survey 2025.",
  ]));

  return {
    onMapHover(h) {
      const r = h.cell >= 0 ? lv().rowAtCell(h.cell) : null;
      scatter.setHot(r ? r.key : null);
      const c = h.cell >= 0 ? counties.rowAtCell(h.cell) : null;
      pmHist.setHot(c ? pmHist.binOf(c.v.pmet_share)?.i ?? null : null);
    },
    onEscape() {
      if (scatter.selected) { clearSel(); return true; }
      return false;
    },
  };
}

function yearColumns(items, val, label, color) {
  const W = 400, H = 108, m = { l: 4, r: 4, t: 10, b: 18 };
  const max = Math.max(1, ...items.map(val));
  const bw = (W - m.l - m.r) / items.length;
  const div = mk("div", "adv-hist adv-cols-chart");
  const first = items[0]?.year, last = items.at(-1)?.year;
  div.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" preserveAspectRatio="none" role="img" aria-label="Annual publications">
    ${items.map((it, i) => {
      const v = val(it);
      const h = (v / max) * (H - m.t - m.b);
      return `<g class="bin"><rect class="hit" x="${(m.l + i * bw).toFixed(2)}" y="${m.t}" width="${bw.toFixed(2)}" height="${H - m.t - m.b}"/><rect class="bar" x="${(m.l + i * bw + 1.5).toFixed(2)}" y="${(H - m.b - h).toFixed(2)}" width="${Math.max(2, bw - 3).toFixed(2)}" height="${h.toFixed(2)}" fill="${esc(color)}"/><title>${esc(label(it))}</title></g>`;
    }).join("")}
    <line x1="${m.l}" x2="${W - m.r}" y1="${H - m.b + 0.5}" y2="${H - m.b + 0.5}" class="axis"/>
    <text x="${m.l}" y="${H - 5}" class="tick">${first ?? ""}</text>
    <text x="${W - m.r}" y="${H - 5}" text-anchor="end" class="tick">${last ?? ""}</text>
    <text x="${m.l + 2}" y="${m.t + 8}" class="tick">${esc(count3(max))} peak</text>
  </svg>`;
  return div;
}
