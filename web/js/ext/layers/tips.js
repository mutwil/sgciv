// Hover tooltips for the map-art layers (HTML strings; every data value is escaped). Each says where the number comes
// from and the caveat that matters for it (FAF values are model estimates; bases have no published headcount; the
// trade arc is a drawing aid; curated landmarks are an editorial pick).
import { esc, compact, int, pct } from "../../format.js";
import { FORT_KINDS, fortKind, WONDER_KINDS } from "../../render/art/sites.js";
import { MODE_STYLE } from "../../render/art/improvements.js";

const muted = (s) => `<span class="muted">${s}</span>`;
const num = (n, d = 1) => (n == null || !Number.isFinite(n) ? "–" : compact(n));
const sign = (x) => (x > 0 ? "+" : x < 0 ? "−" : "±");

function usd(n) {
  if (n == null || !Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e12) return `S$${(n / 1e12).toFixed(2)} trillion`;
  if (a >= 1e9) return `S$${(n / 1e9).toFixed(a >= 1e10 ? 1 : 2)} billion`;
  if (a >= 1e6) return `S$${(n / 1e6).toFixed(1)} million`;
  return `S$${int(n)}`;
}

const HUB_NAME = { L: "International hub", M: "Regional hub", S: "Domestic airport", N: "Local airfield" };
const PORT_TYPE = { coastal: "Seaport", great_lakes: "Fjord port", inland: "Inland port" };

export const tips = {
  port(p, m) {
    const yr = p.year ?? "";
    const lines = [
      `<b>${esc(p.name)}</b> ${muted(`${esc(PORT_TYPE[p.type] || "Seaport")}, ${esc(p.state || "")}`)}`,
      `#${esc(p.rank)} by cargo throughput · <b>${num(p.tons)}</b> tonnes (${esc(yr)})`,
    ];
    if (p.foreign != null || p.domestic != null) lines.push(`International ${num(p.foreign)} · domestic ${num(p.domestic)}`);
    if (p.imports != null || p.exports != null) lines.push(`Unloaded ${num(p.imports)} · loaded ${num(p.exports)}`);
    lines.push(muted("MPA / SingStat M650381 (Port of Singapore cargo & 44.7M TEU container throughput)."));
    return lines.join("<br>");
  },
  airport(a) {
    const lines = [`<b>${esc(a.id)} · ${esc(a.name)}</b> ${muted(esc([a.city, a.state].filter(Boolean).join(", ")))}`];
    lines.push(a.hub ? esc(HUB_NAME[a.hub] || a.hub) : "Cargo / regional airport");
    if (a.enplanements != null) {
      let ch = "";
      if (a.enplanements_prev > 0) {
        const r = a.enplanements / a.enplanements_prev - 1;
        ch = ` (${sign(r)}${Math.abs(r * 100).toFixed(1)}% on ${a.year - 1})`;
      }
      lines.push(`<b>${num(a.enplanements)}</b> passengers in ${esc(a.year)}${ch}`);
    }
    if (a.cargo_lbs != null) lines.push(`Air cargo ${num(Math.round(a.cargo_lbs * 0.000453592))} tonnes`);
    lines.push(muted("CAAS / SingStat M650601 (Changi Airport 70.0M passengers & 2.08M t air cargo)."));
    return lines.join("<br>");
  },
  fort(f, m) {
    const comp = m.data.military?.components?.find((c) => c.id === f.component);
    const name = comp?.name || FORT_KINDS[fortKind(f.component)]?.name || "SAF installation";
    const tier = { major: "Major installation", base: "Base", site: "Site" }[f.tier] || "";
    const status = { act: "", semi: " · semi-active", care: " · reserve" }[f.status] ?? "";
    const lines = [
      `<b>${esc(f.name)}</b> ${muted(esc(f.state || ""))}`,
      `${esc(name)}${f.joint ? " · joint base" : ""} · ${esc(tier)}${esc(status)}`,
    ];
    if (f.area_km2 != null) lines.push(`Site footprint ${f.area_km2 < 10 ? f.area_km2.toFixed(1) : int(f.area_km2)} km²`);
    lines.push(muted("Singapore Armed Forces (SAF) bases; sized by footprint area."));
    return lines.join("<br>");
  },
  range(r, m) {
    const comp = m.data.military?.components?.find((c) => c.id === r.component);
    return [
      `<b>${esc(r.name)}</b> ${muted(esc(r.state || ""))}`,
      `Restricted training ground · ${esc(comp?.name || "")} · ${int(r.area_km2)} km²`,
      muted("SAF live-firing & National Service training area."),
    ].join("<br>");
  },
  wonder(x, m) {
    const k = WONDER_KINDS[x.kind]?.name || "Wonder";
    const rule = m.data.wonders?.rules?.find((r) => r.id === x.rule);
    const mt = x.metrics || {};
    const lines = [`<b>${esc(x.name)}</b> ${muted(esc([x.state].filter(Boolean).join("")))}`];
    if (x.kind === "university") {
      lines.push(`${esc(k)} · #${esc(x.rank)} by research spending`);
      if (mt.rd_usd != null) lines.push(`R&amp;D ${usd(mt.rd_usd)} (${esc(mt.year)})`);
      if (mt.enrollment != null) lines.push(`${int(mt.enrollment)} students (${esc(mt.enrollment_year)})`);
    } else if (x.kind === "diving") {
      lines.push(`🤿 Scuba dive site · Depth <b>${esc(mt.depth_m || "–")}</b> · ${esc(mt.level || "")}`);
      if (mt.visibility) lines.push(`Visibility: ${esc(mt.visibility)} · 28–31°C`);
      if (x.listed_as) lines.push(esc(x.listed_as));
    } else if (x.curated) {
      lines.push(`${esc(k)} · UNESCO / national heritage`);
      if (mt.visits != null) lines.push(`${num(mt.visits)} annual visits (${esc(mt.year)})`);
      if (mt.designated) lines.push(`Designated / founded ${esc(mt.designated)}`);
    } else {
      lines.push(`${esc(k)} · #${esc(x.rank)} by annual visits${mt.unit_type ? ` (${esc(mt.unit_type)})` : ""}`);
      if (mt.visits != null) lines.push(`<b>${num(mt.visits)}</b> visits (${esc(mt.year)})${mt.visits_of ? ` ${muted(`(${esc(mt.visits_of)})`)}` : ""}`);
      if (mt.area_km2 != null) lines.push(`${int(mt.area_km2)} km²`);
    }
    if (rule?.text) lines.push(muted(esc(rule.text)));
    return lines.join("<br>");
  },
  route(rt, m) {
    const r = rt.route;
    const t = m.data.trade || {};
    const a = rt.a?.short || rt.a?.name || r.a, b = rt.b?.short || rt.b?.name || r.b;
    const modes = Object.entries(r.modes || {}).filter(([, v]) => v >= 0.05).sort((p, q) => q[1] - p[1])
      .map(([k, v]) => `${esc(MODE_STYLE[k]?.label || k)} ${Math.round(v * 100)}%`).join(" · ");
    const com = t.commodities?.[r.top_commodity];
    const lines = [
      `<b>${esc(a)} ⇄ ${esc(b)}</b> ${muted(`freight corridor #${esc(r.rank)}`)}`,
      `<b>${usd(r.value_musd * 1e6)}</b> estimated freight / yr, ${num(r.tons_k * 1e3)} tonnes (${esc(t.year ?? "")})`,
    ];
    if (modes) lines.push(modes);
    if (com) lines.push(`Top commodity: ${esc(com)}`);
    lines.push(muted("Both directions summed (SingStat C020155 inter-region daily commuting corridor)."));
    return lines.join("<br>");
  },
};
