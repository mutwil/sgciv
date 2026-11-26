// Antique Carta Marina / Civ-style folklore illustrations over Singapore's neighbours:
//   - Johor, Malaysia (north across the Johor Strait): creeping tropical jungle moss,
//     a Spiky Durian Dragon, Causeway 3-Hour Weekend Traffic Jam, Giant Monitor Lizard & Tiger
//   - Batam & Bintan, Indonesia (south across the Singapore Strait): mossy archipelago,
//     Komodo Sea Dragon & Weekend Ferry / Resort Umbrella
//   - Singapore Strait open waters: gilded compass rose, Strait Sea Serpent & Container-Ship Kraken
//
// Drawn strictly on foreign land (owner === -2) and open-sea spots via exact Albers projection
// — never covers a single Singapore hex!
import { hash01 } from "../../hex.js";
import { smoothstep } from "../../color.js";
import { FOREIGN, LABEL_FONT } from "../../world.js";

const TAU = Math.PI * 2;
const RAD = Math.PI / 180;
const RE = 6371.0088;
const INK = "rgba(14, 10, 6, 0.85)";
const GOLD = "#ecd08e";
const PARCHMENT = "#f3e2b8";

function makeProjector(p) {
  if (!p) return null;
  const p1 = p.lat1 * RAD, p2 = p.lat2 * RAD, p0 = p.lat0 * RAD, lon0 = p.lon0 * RAD;
  const n = (Math.sin(p1) + Math.sin(p2)) / 2;
  const c = Math.cos(p1) ** 2 + 2 * n * Math.sin(p1);
  const rho0 = (RE * Math.sqrt(c - 2 * n * Math.sin(p0))) / n;
  return (lon, lat) => {
    const rho = (RE * Math.sqrt(Math.max(0, c - 2 * n * Math.sin(lat * RAD)))) / n;
    const th = n * (lon * RAD - lon0);
    return [rho * Math.sin(th) - p.min_x + p.margin, p.max_y - (rho0 - rho * Math.cos(th)) + p.margin];
  };
}

let cachedProj = null, cachedRef = null;
function projOf(w) {
  const p = w?.raw?.projection;
  if (!p) return null;
  if (p !== cachedRef) { cachedRef = p; cachedProj = makeProjector(p); }
  return cachedProj;
}

export function drawNeighborFolklore(ctx, vp, w, { Rpx, s, lens, cells } = {}) {
  if (!w?.raw || Rpx < 2.2) return;
  const toXY = projOf(w);
  if (!toXY) return;
  const baseAlpha = lens ? 0.66 : 0.96;
  // Scale factor in world km proportional to hex radius (R = 0.35 km in sgciv vs 2.5 km in dkciv)
  const U = w.grid.R / 2.2;

  ctx.save();
  // 1. Creeping tropical rainforest moss, ferns & mushrooms on foreign land hexes (Johor & Batam)
  if (cells && Rpx >= 3.0) {
    drawForeignMoss(ctx, w, cells, Rpx, baseAlpha * (lens ? 0.55 : 0.9));
  }

  const vis = (x, y, pad = 10) => x + pad >= vp.x0 && x - pad <= vp.x1 && y + pad >= vp.y0 && y - pad <= vp.y1;

  // 2. Open-sea Carta Marina embellishments in the Singapore Strait
  ctx.globalAlpha = baseAlpha * 0.84;
  {
    const [cx, cy] = toXY(103.58, 1.19);
    if (vis(cx, cy, 8)) drawCompassRose(ctx, cx, cy, 20 * U);
  }
  {
    const [sx, sy] = toXY(103.80, 1.150);
    if (vis(sx, sy, 8)) {
      drawSeaSerpent(ctx, sx, sy, 1.05 * U);
      drawCartouche(ctx, sx, sy + 14 * U, "SINGAPORE STRAIT", "44.7M TEUs · Sea Serpent Lane", Rpx, s, 0.72);
    }
  }
  {
    const [kx, ky] = toXY(104.10, 1.24);
    if (vis(kx, ky, 8)) drawContainerKraken(ctx, kx, ky, 1.0 * U);
  }

  ctx.globalAlpha = baseAlpha;

  // 3. JOHOR, MALAYSIA (North of Johor Strait!)
  // 3a. Winged Durian Dragon over Johor Bahru / Kulai!
  {
    const [x, y] = toXY(103.85, 1.525);
    if (vis(x, y, 10)) {
      drawDurianDragon(ctx, x, y, 1.08 * U);
      drawCartouche(ctx, x, y + 22 * U, "HIC SVNT JOHOR", "RM 3.3× · Cheap Petrol & Durians", Rpx, s, 0.96);
    }
  }
  // 3b. Causeway 3-Hour Weekend Traffic Jam just north of Woodlands!
  {
    const [x, y] = toXY(103.745, 1.512);
    if (vis(x, y, 9)) {
      drawCausewayJam(ctx, x, y, 0.96 * U);
      drawCartouche(ctx, x, y + 17 * U, "CAUSEWAY JAM", "3-Hr Weekend Crawl · 3/4 Tank!", Rpx, s, 0.8);
    }
  }
  // 3c. Giant Mossy Monitor Lizard guarding Lok-Lok & Roti Prata in Iskandar Puteri (NW Johor)!
  {
    const [x, y] = toXY(103.615, 1.505);
    if (vis(x, y, 9)) {
      drawMonitorLizard(ctx, x, y, 0.98 * U);
      drawCartouche(ctx, x, y + 17 * U, "ISKANDAR MOSS", "Cheaper Lok-Lok & Prata", Rpx, s, 0.78);
    }
  }
  // 3d. Snoozing Tiger & Durian Pile in East Johor (Pasir Gudang / Pengerang)!
  {
    const [x, y] = toXY(103.93, 1.52);
    if (vis(x, y, 9)) {
      drawJungleTiger(ctx, x, y, 0.96 * U);
      drawCartouche(ctx, x, y + 17 * U, "PASIR GUDANG", "Jungle Moss & Chicken Rice Debates", Rpx, s, 0.76);
    }
  }

  // 4. BATAM & BINTAN, INDONESIA (South of Singapore Strait!)
  // 4a. Komodo Sea Dragon over Batam!
  {
    const [x, y] = toXY(104.015, 1.138);
    if (vis(x, y, 10)) {
      drawKomodoDragon(ctx, x, y, 1.02 * U);
      drawCartouche(ctx, x, y + 19 * U, "HIC SVNT BATAM", "45-Min Ferry · Seafood & Cheap Spa", Rpx, s, 0.9);
    }
  }
  // 4b. Weekend Resort Umbrella & Ferry off Bintan / East Riau!
  {
    const [x, y] = toXY(104.105, 1.155);
    if (vis(x, y, 8)) {
      drawResortFerry(ctx, x, y, 0.92 * U);
      drawCartouche(ctx, x, y + 16 * U, "BINTAN ESCAPE", "Kueh Lapis & Resorts", Rpx, s, 0.76);
    }
  }

  ctx.restore();
}

// --- 1. Tropical jungle moss mounds, ferns & mushrooms on foreign hexes (Johor & Batam) ---------------------------

function drawForeignMoss(ctx, w, cells, Rpx, alpha) {
  const { grid } = w;
  const owner = w.raw.owner;
  const R = grid.R;
  const detail = smoothstep(4, 11, Rpx);

  ctx.save();
  ctx.globalAlpha = alpha;
  for (const i of cells) {
    if (owner[i] !== FOREIGN) continue;
    const h0 = hash01(i, 31);
    if (h0 > 0.64) continue;
    const cx = grid.cx(i), cy = grid.cy(i);
    const ox = (hash01(i, 32) - 0.5) * R * 0.95;
    const oy = (hash01(i, 33) - 0.5) * R * 0.85;
    const mx = cx + ox, my = cy + oy;
    const sc = (0.55 + hash01(i, 34) * 0.65) * R * 0.38;

    const hue = hash01(i, 35);
    const darkMoss = hue > 0.5 ? "#234a28" : "#2f5224";
    const midMoss = hue > 0.5 ? "#4a803c" : "#628c3a";
    const hiMoss = hue > 0.5 ? "#85b854" : "#a3c45c";

    ctx.fillStyle = darkMoss;
    ctx.beginPath();
    ctx.ellipse(mx, my + sc * 0.25, sc * 1.45, sc * 0.62, 0, 0, TAU);
    ctx.fill();

    ctx.fillStyle = midMoss;
    ctx.beginPath();
    ctx.arc(mx - sc * 0.55, my + sc * 0.08, sc * 0.65, Math.PI, 0);
    ctx.arc(mx + sc * 0.05, my - sc * 0.12, sc * 0.82, Math.PI, 0);
    ctx.arc(mx + sc * 0.68, my + sc * 0.1, sc * 0.56, Math.PI, 0);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = hiMoss;
    ctx.beginPath();
    ctx.arc(mx - sc * 0.05, my - sc * 0.28, sc * 0.44, Math.PI, 0);
    ctx.fill();

    if (detail > 0.25) {
      ctx.strokeStyle = "rgba(14, 28, 14, 0.55)";
      ctx.lineWidth = Math.max(0.03, sc * 0.12);
      ctx.beginPath();
      ctx.arc(mx + sc * 0.05, my - sc * 0.12, sc * 0.82, Math.PI * 1.08, -0.08);
      ctx.stroke();

      if (h0 < 0.13) {
        // Tiny tropical palm frond or red jungle mushroom
        const tx = mx + sc * 0.9, ty = my + sc * 0.25;
        ctx.fillStyle = "#e6d8b5";
        ctx.fillRect(tx - sc * 0.12, ty - sc * 0.35, sc * 0.24, sc * 0.42);
        ctx.fillStyle = "#d95b38";
        ctx.beginPath();
        ctx.arc(tx, ty - sc * 0.34, sc * 0.38, Math.PI, 0);
        ctx.closePath();
        ctx.fill();
      } else if (h0 < 0.3) {
        ctx.strokeStyle = hiMoss;
        ctx.lineWidth = Math.max(0.03, sc * 0.11);
        ctx.beginPath();
        ctx.moveTo(mx - sc * 0.95, my + sc * 0.22);
        ctx.quadraticCurveTo(mx - sc * 1.25, my - sc * 0.55, mx - sc * 0.65, my - sc * 0.72);
        ctx.stroke();
      }
    }
  }
  ctx.restore();
}

// --- 2. Winged Spiky Durian Dragon (Johor, Malaysia!) -------------------------------------------------------------

function drawDurianDragon(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  drawMossRock(ctx, 2, 11, 24, 8);

  // Far wing
  ctx.fillStyle = "#486b42";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(-2, -3);
  ctx.quadraticCurveTo(6, -24, 21, -21);
  ctx.quadraticCurveTo(16, -12, 18, -6);
  ctx.quadraticCurveTo(11, -9, 9, -3);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Sinuous green tail
  ctx.strokeStyle = INK;
  ctx.lineWidth = 5.2;
  ctx.beginPath();
  ctx.moveTo(5, 5);
  ctx.bezierCurveTo(18, 9, 27, 3, 24, -4);
  ctx.bezierCurveTo(22, -8, 17, -4, 20, 1);
  ctx.stroke();
  ctx.strokeStyle = "#5c8f4c";
  ctx.lineWidth = 3.2;
  ctx.stroke();

  // Body & neck facing south-west toward Singapore
  ctx.fillStyle = "#6c9e52";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(-13, -7);
  ctx.bezierCurveTo(-11, -15, -3, -13, 0, -4);
  ctx.bezierCurveTo(6, -3, 12, 2, 10, 8);
  ctx.bezierCurveTo(5, 11, -5, 10, -8, 5);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Golden belly
  ctx.fillStyle = "#e8c468";
  ctx.beginPath();
  ctx.ellipse(-1, 5.5, 6.8, 3, -0.1, 0, Math.PI);
  ctx.fill();

  // Near bat-wing
  ctx.fillStyle = "#87a855";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.1;
  ctx.beginPath();
  ctx.moveTo(0, -1);
  ctx.quadraticCurveTo(12, -24, 28, -17);
  ctx.quadraticCurveTo(22, -9, 23, -1);
  ctx.quadraticCurveTo(16, -5, 13, 1);
  ctx.quadraticCurveTo(8, -3, 4, 2);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Horned Dragon Head
  ctx.fillStyle = "#76ab5e";
  ctx.beginPath();
  ctx.moveTo(-12, -10);
  ctx.lineTo(-22, -7.5);
  ctx.lineTo(-20.5, -4);
  ctx.lineTo(-13, -4.5);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.strokeStyle = GOLD;
  ctx.lineWidth = 1.25;
  ctx.beginPath();
  ctx.moveTo(-13, -10); ctx.lineTo(-9, -16.5);
  ctx.moveTo(-15, -9.5); ctx.lineTo(-12, -15);
  ctx.stroke();
  ctx.fillStyle = "#ffe680";
  ctx.beginPath();
  ctx.arc(-16, -7.8, 1.3, 0, TAU);
  ctx.fill();

  // Golden-amber fiery aroma breath!
  const fg = ctx.createLinearGradient(-22, -5.5, -39, -4);
  fg.addColorStop(0, "rgba(255, 240, 140, 0.95)");
  fg.addColorStop(0.55, "rgba(235, 165, 45, 0.85)");
  fg.addColorStop(1, "rgba(180, 190, 50, 0)");
  ctx.fillStyle = fg;
  ctx.beginPath();
  ctx.moveTo(-21.5, -5.8);
  ctx.quadraticCurveTo(-29, -10, -37, -6.5);
  ctx.quadraticCurveTo(-31, -5, -38, -1.5);
  ctx.quadraticCurveTo(-28, -1.5, -21.5, -4.5);
  ctx.closePath();
  ctx.fill();

  // Giant spiky golden-green Musang King DURIAN clutched under its claw!
  const dx = -15, dy = 7.5;
  ctx.fillStyle = "#7fa33c";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 0.95;
  ctx.beginPath();
  for (let k = 0; k < 12; k++) {
    const a = (k / 12) * TAU;
    const r = k % 2 === 0 ? 6.6 : 4.6;
    const px = dx + Math.cos(a) * r, py = dy + Math.sin(a) * r * 1.15;
    if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  // Durian stem
  ctx.strokeStyle = "#5c4224";
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(dx, dy - 6.5); ctx.lineTo(dx + 1, dy - 10);
  ctx.stroke();

  ctx.restore();
}

// --- 3. Causeway Weekend Jam (Tiny Cars & Red Brake Lights!) -----------------------------------------------------

function drawCausewayJam(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  drawMossRock(ctx, 0, 6, 20, 6);

  // Asphalt causeway deck
  ctx.fillStyle = "#484d54";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1;
  ctx.fillRect(-16, -2, 32, 7);
  ctx.strokeRect(-16, -2, 32, 7);

  // Dashed white lane line
  ctx.strokeStyle = "#e8e4d4";
  ctx.lineWidth = 0.65;
  ctx.setLineDash([2.5, 2.5]);
  ctx.beginPath();
  ctx.moveTo(-14, 1.5); ctx.lineTo(14, 1.5);
  ctx.stroke();
  ctx.setLineDash([]);

  // 4 bumper-to-bumper cars with bright red brake lights!
  const carCols = ["#d94a38", "#e8bc38", "#4d8ac9", "#e6e0d2"];
  for (let k = 0; k < 4; k++) {
    const cx = -13 + k * 7.6;
    ctx.fillStyle = carCols[k];
    ctx.strokeStyle = INK;
    ctx.lineWidth = 0.75;
    ctx.fillRect(cx, -5.2, 5.8, 3.6);
    ctx.strokeRect(cx, -5.2, 5.8, 3.6);
    // Glowing red brake light dot!
    ctx.fillStyle = "#ff3b2f";
    ctx.beginPath();
    ctx.arc(cx + 0.5, -3.4, 1.1, 0, TAU);
    ctx.fill();
  }
  ctx.restore();
}

// --- 4. Giant Mossy Monitor Lizard (Iskandar Puteri) -------------------------------------------------------------

function drawMonitorLizard(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  drawMossRock(ctx, 0, 7, 19, 6);

  // Long banded tail
  ctx.strokeStyle = INK;
  ctx.lineWidth = 3.8;
  ctx.beginPath();
  ctx.moveTo(7, 3);
  ctx.quadraticCurveTo(18, 6, 22, -1);
  ctx.stroke();
  ctx.strokeStyle = "#6c7d48";
  ctx.lineWidth = 2.2;
  ctx.stroke();

  // Body & legs
  ctx.fillStyle = "#5c703e";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.ellipse(0, 2, 10, 4.2, -0.05, 0, TAU);
  ctx.fill();
  ctx.stroke();
  // Yellow water-monitor spots!
  ctx.fillStyle = "#e6ca6e";
  for (const [sx, sy] of [[-4, 1], [0, 0.6], [4, 1.3], [-1, 3], [3, 3]]) {
    ctx.beginPath();
    ctx.arc(sx, sy, 0.95, 0, TAU);
    ctx.fill();
  }
  // Head & forked tongue
  ctx.fillStyle = "#698047";
  ctx.beginPath();
  ctx.ellipse(-12, 0.5, 4.8, 2.5, -0.15, 0, TAU);
  ctx.fill();
  ctx.stroke();
  ctx.strokeStyle = "#d93b3b";
  ctx.lineWidth = 0.8;
  ctx.beginPath();
  ctx.moveTo(-16.5, 0.5); ctx.lineTo(-20.5, -0.5);
  ctx.moveTo(-19, 0); ctx.lineTo(-20.5, 1.5);
  ctx.stroke();

  ctx.restore();
}

// --- 5. Malayan Tiger Resting in Moss (East Johor) ---------------------------------------------------------------

function drawJungleTiger(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  drawMossRock(ctx, 0, 7, 18, 6);

  // Orange striped tiger body
  ctx.fillStyle = "#de8331";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.05;
  ctx.beginPath();
  ctx.ellipse(1, 2, 10, 5.5, 0, 0, TAU);
  ctx.fill();
  ctx.stroke();
  // Stripes
  ctx.strokeStyle = "#241910";
  ctx.lineWidth = 1.1;
  for (const sx of [-4, -1, 2, 5, 8]) {
    ctx.beginPath();
    ctx.moveTo(sx, -3); ctx.lineTo(sx - 0.8, 3);
    ctx.stroke();
  }
  // Tiger head & ears
  ctx.fillStyle = "#e8923e";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(-9.5, -1, 4.5, 0, TAU);
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#fff5d6";
  ctx.beginPath();
  ctx.arc(-11, -1.8, 0.9, 0, TAU);
  ctx.fill();
  ctx.restore();
}

// --- 6. Komodo Sea Dragon (Batam, Indonesia!) --------------------------------------------------------------------

function drawKomodoDragon(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  drawMossRock(ctx, 0, 9, 24, 7);

  // Coiled dragon tail
  ctx.strokeStyle = INK;
  ctx.lineWidth = 4.8;
  ctx.beginPath();
  ctx.moveTo(-5, 4);
  ctx.bezierCurveTo(-18, 8, -26, 1, -22, -6);
  ctx.stroke();
  ctx.strokeStyle = "#6c8c58";
  ctx.lineWidth = 3.0;
  ctx.stroke();

  // Komodo-dragon stout body & crest
  ctx.fillStyle = "#77995c";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.15;
  ctx.beginPath();
  ctx.ellipse(-1, 1, 10.5, 6.8, -0.1, 0, TAU);
  ctx.fill();
  ctx.stroke();

  // Tropical reef-fin wing
  ctx.fillStyle = "#4f8f82";
  ctx.beginPath();
  ctx.moveTo(-6, -3);
  ctx.quadraticCurveTo(-17, -18, -22, -9);
  ctx.quadraticCurveTo(-15, -5, -14, 0);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Head & coconut drink!
  ctx.fillStyle = "#85ab65";
  ctx.beginPath();
  ctx.moveTo(3, -4);
  ctx.quadraticCurveTo(7, -14, 15, -10.5);
  ctx.lineTo(15.5, -5.5);
  ctx.lineTo(5, -1.5);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#ffe680";
  ctx.beginPath();
  ctx.arc(11.5, -9, 1.1, 0, TAU);
  ctx.fill();

  // Fresh green coconut with pink straw!
  ctx.fillStyle = "#5c9e47";
  ctx.beginPath();
  ctx.arc(20, 2, 4.2, 0, TAU);
  ctx.fill();
  ctx.stroke();
  ctx.strokeStyle = "#f27494";
  ctx.lineWidth = 1.2;
  ctx.beginPath();
  ctx.moveTo(20, -1.8); ctx.lineTo(22.5, -7); ctx.lineTo(25, -7.5);
  ctx.stroke();

  ctx.restore();
}

// --- 7. Bintan Ferry & Beach Umbrella (Riau Islands) -------------------------------------------------------------

function drawResortFerry(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  drawMossRock(ctx, 0, 6, 16, 5);

  // Striped beach umbrella
  ctx.strokeStyle = "#d9caa2";
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.moveTo(-5, 5); ctx.lineTo(-7, -7);
  ctx.stroke();
  ctx.fillStyle = "#e0533c";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 0.9;
  ctx.beginPath();
  ctx.arc(-7, -7, 8, Math.PI, 0);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#fff4d6";
  ctx.beginPath();
  ctx.moveTo(-7, -15); ctx.lineTo(-10.5, -7); ctx.lineTo(-3.5, -7);
  ctx.closePath();
  ctx.fill();

  // Tiny white Batam/Bintan fast ferry
  ctx.fillStyle = "#f2eee2";
  ctx.beginPath();
  ctx.moveTo(4, 3); ctx.lineTo(15, 3); ctx.lineTo(17, -0.5); ctx.lineTo(5, -0.5);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = "#2b6eb5";
  ctx.fillRect(7, -3, 6, 2.5);
  ctx.strokeRect(7, -3, 6, 2.5);

  ctx.restore();
}

// --- 8. Singapore Strait Sea Serpent & Container-Ship Kraken -----------------------------------------------------

function drawSeaSerpent(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  ctx.strokeStyle = "rgba(185, 215, 232, 0.38)";
  ctx.lineWidth = 0.85;
  for (const [rx, ry, rw] of [[-12, 6, 10], [2, 7.5, 11], [15, 6, 9]]) {
    ctx.beginPath();
    ctx.ellipse(rx, ry, rw, 2.2, 0, 0, TAU);
    ctx.stroke();
  }
  const arch = (ax, ay, r, h) => {
    ctx.fillStyle = "#4d8a7e";
    ctx.strokeStyle = INK;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.arc(ax, ay, r, Math.PI, 0);
    ctx.lineTo(ax + r - h, ay);
    ctx.arc(ax, ay, Math.max(1, r - h), 0, Math.PI, true);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  };
  arch(15, 5.5, 6, 2.8);
  arch(2, 6.5, 7.8, 3.4);

  ctx.fillStyle = "#5ba08f";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1.05;
  ctx.beginPath();
  ctx.moveTo(-8, 6);
  ctx.quadraticCurveTo(-13, -7, -19, -8);
  ctx.lineTo(-24, -5);
  ctx.lineTo(-18, -3);
  ctx.quadraticCurveTo(-14, -1, -13, 6);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
  ctx.fillStyle = GOLD;
  ctx.beginPath();
  ctx.moveTo(-16, -8); ctx.lineTo(-14, -13); ctx.lineTo(-12.5, -6);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = "#ffe98a";
  ctx.beginPath();
  ctx.arc(-18.5, -6, 0.9, 0, TAU);
  ctx.fill();

  ctx.restore();
}

function drawContainerKraken(ctx, x, y, sc = 1) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(sc, sc);
  ctx.strokeStyle = "rgba(185, 215, 232, 0.35)";
  ctx.lineWidth = 0.85;
  ctx.beginPath();
  ctx.ellipse(0, 6, 16, 2.5, 0, 0, TAU);
  ctx.stroke();

  // Giant container vessel hull
  ctx.fillStyle = "#8a2d2b";
  ctx.strokeStyle = INK;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(-13, 4); ctx.lineTo(13, 4); ctx.lineTo(15, 0); ctx.lineTo(-12, 0);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Colourful stacked TEU containers
  const cols = ["#2b6eb5", "#d98a2b", "#4c8f58", "#c94a38"];
  for (let k = 0; k < 4; k++) {
    ctx.fillStyle = cols[k];
    ctx.fillRect(-10 + k * 5.2, -3.5, 4.6, 3.3);
    ctx.strokeRect(-10 + k * 5.2, -3.5, 4.6, 3.3);
  }
  // White bridge tower
  ctx.fillStyle = "#f2eee2";
  ctx.fillRect(10.5, -6.5, 3, 6.5);
  ctx.strokeRect(10.5, -6.5, 3, 6.5);

  ctx.restore();
}

function drawCompassRose(ctx, x, y, r = 18) {
  ctx.save();
  ctx.translate(x, y);
  ctx.strokeStyle = "rgba(236, 208, 142, 0.45)";
  ctx.lineWidth = r * 0.045;
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.72, 0, TAU);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(0, 0, r * 0.62, 0, TAU);
  ctx.stroke();

  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4 - Math.PI / 2;
    const len = k % 2 === 0 ? r : r * 0.62;
    const hw = k % 2 === 0 ? r * 0.16 : r * 0.1;
    const ca = Math.cos(a), sa = Math.sin(a);
    const px = -sa * hw, py = ca * hw;
    ctx.fillStyle = k === 0 ? "#ecd08e" : "rgba(236, 208, 142, 0.72)";
    ctx.beginPath();
    ctx.moveTo(0, 0); ctx.lineTo(ca * len, sa * len); ctx.lineTo(px, py); ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "rgba(92, 72, 38, 0.78)";
    ctx.beginPath();
    ctx.moveTo(0, 0); ctx.lineTo(ca * len, sa * len); ctx.lineTo(-px, -py); ctx.closePath();
    ctx.fill();
  }
  ctx.fillStyle = PARCHMENT;
  ctx.font = `700 ${Math.max(1, r * 0.34).toFixed(2)}px ${LABEL_FONT}`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText("N", 0, -r * 1.18);
  ctx.restore();
}

function drawMossRock(ctx, x, y, rx, ry) {
  ctx.fillStyle = "rgba(18, 28, 14, 0.5)";
  ctx.beginPath();
  ctx.ellipse(x, y + ry * 0.25, rx * 1.06, ry * 0.9, 0, 0, TAU);
  ctx.fill();
  ctx.fillStyle = "#486b38";
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry * 0.78, 0, 0, TAU);
  ctx.fill();
  ctx.fillStyle = "#6c9448";
  ctx.beginPath();
  ctx.ellipse(x - rx * 0.12, y - ry * 0.2, rx * 0.68, ry * 0.45, 0, 0, TAU);
  ctx.fill();
}

function drawCartouche(ctx, x, y, title, sub, Rpx, s, size = 1) {
  const pxScale = 1 / Math.max(0.001, s);
  const titlePx = Math.max(8, Math.min(13.5, 11.2 * size * smoothstep(2.4, 8, Rpx)));
  const subPx = Math.max(7, titlePx * 0.78);
  if (titlePx < 7.5) return;

  ctx.save();
  ctx.translate(x, y);
  ctx.scale(pxScale, pxScale);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.lineJoin = "round";

  ctx.font = `700 ${titlePx.toFixed(1)}px ${LABEL_FONT}`;
  ctx.lineWidth = 3.2;
  ctx.strokeStyle = "rgba(12, 16, 18, 0.88)";
  ctx.strokeText(title, 0, 0);
  ctx.fillStyle = PARCHMENT;
  ctx.fillText(title, 0, 0);

  if (sub && Rpx >= 4.2) {
    ctx.font = `italic 600 ${subPx.toFixed(1)}px ${LABEL_FONT}`;
    ctx.lineWidth = 2.6;
    ctx.strokeStyle = "rgba(12, 16, 18, 0.85)";
    ctx.strokeText(sub, 0, titlePx * 1.12);
    ctx.fillStyle = "rgba(232, 214, 174, 0.92)";
    ctx.fillText(sub, 0, titlePx * 1.12);
  }
  ctx.restore();
}
