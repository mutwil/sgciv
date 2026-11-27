"""Build Singapore's 5 optional map-layer & advisor files:
  - infrastructure.json (9 LTA expressways, 6 MRT trunk lines, 5 PSA/Jurong ports, Changi & Seletar airports)
  - trade.json          (SingStat C020155 inter-region daily commuting corridors across the 5 URA Regions!)
  - military.json       (SAF — Army, RSAF, RSN bases, Tekong/Western live-firing ranges & MINDEF budget)
  - wonders.json        (8 Nature Reserves/Parks, 6 Autonomous Universities, 16 National Landmarks)
  - disasters.json      (Historic NEA/PUB monsoon surges, flash floods, heatwaves & haze events 2001–2025)
"""

from __future__ import annotations

import heapq
import json
import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.sg_meta import PLANNING_AREAS, REGIONS, REGION_BY_FIPS, city_id_of, geoid_of
from ..core.store import load_interim, write_web
from .nation_states_cities import nearest_land

REQUIRES = ["_world", "singstat_areas", "singstat_nation", "sg_sites", "cities.json", "states.json"]
PRODUCES = ["infrastructure.json", "trade.json", "military.json", "wonders.json", "disasters.json"]


def _hex_walk(grid: HexGrid, c0: int, c1: int) -> list[int]:
    if c0 == c1 or c0 < 0 or c1 < 0:
        return [c0] if c0 >= 0 else []
    tx, ty = grid.center(*grid.col_row(c1))
    path = [c0]
    cur = c0
    for _ in range(30):
        if cur == c1:
            break
        nbs = grid.neighbours(cur)
        nxt = min(nbs, key=lambda j: math.hypot(grid.center(*grid.col_row(j))[0] - tx, grid.center(*grid.col_row(j))[1] - ty))
        if nxt == cur or nxt in path:
            break
        path.append(nxt)
        cur = nxt
    return path


def _rasterize_line(grid: HexGrid, owner: list[int], proj: MapProjection, line: list[tuple[float, float]]) -> list[tuple[int, int]]:
    pts = [proj(lo, la) for lo, la in line]
    cells: list[int] = []
    for a, b in zip(pts, pts[1:]):
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, int(math.ceil(dist / 0.2)))
        for k in range(steps + 1):
            t = k / steps
            c = grid.cell_at(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if c < 0 or owner[c] == -2:
                continue
            if not cells or cells[-1] != c:
                cells.append(c)

    chain: list[int] = []
    for c in cells:
        if not chain:
            chain.append(c)
        elif c in grid.neighbours(chain[-1]):
            chain.append(c)
        else:
            chain.extend(_hex_walk(grid, chain[-1], c)[1:])

    cleaned = []
    for c in chain:
        if len(cleaned) >= 2 and c in grid.neighbours(cleaned[-2]):
            cleaned[-1] = c
        elif not cleaned or cleaned[-1] != c:
            cleaned.append(c)

    pairs = []
    for a, b in zip(cleaned, cleaned[1:]):
        if a == b or b not in grid.neighbours(a) or owner[a] == -2 or owner[b] == -2:
            continue
        pairs.append((min(a, b), max(a, b)))
    return pairs


def build() -> None:
    w = load_interim("_world")
    sa = load_interim("singstat_areas")
    sn = load_interim("singstat_nation")
    sites = load_interim("sg_sites")
    cities_json = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    states_json = json.loads((WEB_DATA / "states.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    county_arr = w["county"]
    pa_codes = w["pa_codes"]
    reg_abbrs = w["state_abbrs"]
    reg_idx_by_fips = {f: i for i, f in enumerate(w["states"])}
    state_by_abbr = {s["abbr"]: s for s in states_json}
    city_by_id = {c["id"]: c for c in cities_json}

    # --- 1. infrastructure.json (Expressways, MRT lines, Ports & Airports) ---
    road_links: dict[tuple[int, int], tuple[int, str | None]] = {}
    for rname, cls, ln in sites["expressways"]:
        for pair in _rasterize_line(grid, owner, proj, ln):
            prev = road_links.get(pair)
            if prev is None or cls < prev[0]:
                road_links[pair] = (cls, rname)

    rail_links: dict[tuple[int, int], int] = {}
    for lname, tier, ln in sites["mrt_lines"]:
        for pair in _rasterize_line(grid, owner, proj, ln):
            prev = rail_links.get(pair)
            if prev is None or tier < prev:
                rail_links[pair] = tier

    tot_cargo_t = sn["port"]["cargo_tonnes"]
    ports_out = []
    for rk, p in enumerate(sites["ports"], 1):
        x, y = proj(p["lon"], p["lat"])
        pa = p["pa"]
        rfips = PLANNING_AREAS[pa][0]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        ports_out.append({
            "id": p["id"], "name": p["name"], "type": p["type"], "rank": rk,
            "tons": round(tot_cargo_t * p["share"]),
            "domestic": None, "foreign": None, "imports": None, "exports": None,
            "year": sn["port"]["year"], "x": round(x, 1), "y": round(y, 1), "cell": cell,
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": REGION_BY_FIPS[rfips]["abbr"],
        })

    ch = sn["changi"]
    airports_out = []
    for a in sites["airports"]:
        x, y = proj(a["lon"], a["lat"])
        pa = a["pa"]
        rfips = PLANNING_AREAS[pa][0]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        pax = round(ch["passengers"] * a["share"])
        pax_prev = round(ch["passengers_prev"] * a["share"]) if ch["passengers_prev"] else None
        cargo_t = round(ch["cargo_tonnes"] * (1.0 if a["id"] == "SIN" else 0.002))
        airports_out.append({
            "id": a["id"], "name": a["name"], "city": a["city"],
            "hub": "L" if a["id"] == "SIN" else "S",
            "enplanements": pax, "enplanements_prev": pax_prev,
            "cargo_lbs": round(cargo_t * 2204.62), "cargo_tonnes": cargo_t,
            "year": ch["year"], "x": round(x, 1), "y": round(y, 1), "cell": cell,
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": REGION_BY_FIPS[rfips]["abbr"],
        })

    write_web("infrastructure.json", {
        "version": 1,
        "vintage": {
            "roads": "LTA Expressway Network (PIE, AYE, ECP, CTE, BKE, SLE, TPE, KPE, KJE)",
            "rail": "LTA MRT Trunk Network (NSL, EWL, NEL, CCL, DTL, TEL)",
            "ports": f"MPA / SingStat M650381 ({sn['port']['year']}: {sn['port']['containers_kteu']/1e3:.1f}M TEUs)",
            "airports": f"CAAS / SingStat M650601 ({ch['year']}: {ch['passengers']/1e6:.1f}M passengers)",
        },
        "sources": ["sg_sites", "singstat_nation"],
        "rules": {
            "roads": "All 9 LTA expressways and major cross-island arterials rasterised onto adjacent hex links.",
            "rail": "All 6 operational MRT trunk lines (North-South, East-West, North East, Circle, Downtown, Thomson-East Coast).",
            "ports": "Port of Singapore container & bulk terminals (world's busiest transshipment port; SingStat M650381).",
            "airports": "Singapore Changi Airport (SIN) & Seletar Airport (XSP) passenger and air cargo throughput (SingStat M650601).",
        },
        "road_classes": [{"id": "interstate", "name": "Expressway (PIE/AYE/ECP/CTE/BKE/SLE/TPE)"}, {"id": "major", "name": "Urban arterial / KPE / KJE"}],
        "rail_tiers": [{"id": "main", "name": "Core MRT (NSL / EWL / NEL)"}, {"id": "secondary", "name": "Orbital MRT (CCL / DTL / TEL)"}],
        "hubs": {"L": "Global aviation hub", "M": "Major hub", "S": "Regional & aerospace airport", "N": "Local"},
        "roads": [[a, b, cls, nm] for (a, b), (cls, nm) in sorted(road_links.items())],
        "rail": [[a, b, t] for (a, b), t in sorted(rail_links.items())],
        "ports": ports_out,
        "airports": airports_out,
    })

    # --- 2. trade.json (Inter-Region Commuting & Economic Corridors from SingStat C020155!) ---
    adj: dict[int, list[tuple[int, float]]] = defaultdict(list)
    road_cost = {pair: (1.0 if cls == 0 else 1.4) for pair, (cls, _) in road_links.items()}
    rail_set = set(rail_links)
    for i in range(grid.size):
        if owner[i] == -2:
            continue
        for j in grid.neighbours(i):
            if owner[j] == -2:
                continue
            pair = (min(i, j), max(i, j))
            if pair in rail_set:
                cost = 0.9
            elif pair in road_cost:
                cost = road_cost[pair]
            elif owner[i] >= 0 and owner[j] >= 0:
                cost = 3.2
            else:
                cost = 9.0
            adj[i].append((j, cost))

    def shortest_path(src: int, dst: int) -> list[int]:
        if src == dst:
            return [src]
        pq = [(0.0, src)]
        dist = {src: 0.0}
        prev = {src: -1}
        while pq:
            d, u = heapq.heappop(pq)
            if u == dst:
                break
            if d > dist.get(u, 1e18):
                continue
            for v, cost in adj[u]:
                nd = d + cost
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        if dst not in prev:
            return [src, dst]
        path, cur = [], dst
        while cur >= 0:
            path.append(cur)
            cur = prev[cur]
        return path[::-1]

    # Pick clean regional anchor hub for each of the 5 URA Regions
    anchor_city_by_reg = {"01": "sg-central", "02": "sg-tampines", "03": "sg-sengkang", "04": "sg-woodlands", "05": "sg-jurong-east"}
    zones = []
    zone_anchor = {}
    for r in REGIONS:
        rfips, abbr, rname = r["fips"], r["abbr"], r["name"]
        rcities = [c for c in cities_json if abbr in c["states"]]
        ac = city_by_id.get(anchor_city_by_reg[rfips]) or (rcities[0] if rcities else cities_json[0])
        anchor = {"cell": ac["cell"], "x": ac["x"], "y": ac["y"], "city": ac["id"]}
        zone_anchor[rfips] = anchor
        zones.append({
            "id": rfips, "faf": [rfips], "name": rname, "short": rname.replace(" Region", ""),
            "kind": "metro", "states": [abbr], "cities": [c["id"] for c in rcities],
            "counties": sum(1 for _, m in PLANNING_AREAS.items() if m[0] == rfips),
            "anchor": anchor, "partners": [],
            "totals_musd": {"within": 0.0, "other_zones": 0.0, "import": 0.0, "export": 0.0},
        })
    zone_by_id = {z["id"]: z for z in zones}

    # Combine C020155 commuting flows (valued at average S$75,000/yr labour economic flow = S$0.075M per commuter!)
    FLOW_MSGD_PER_COMMUTER = 0.075
    pair_flows: dict[tuple[str, str], int] = defaultdict(int)
    within_c: dict[str, int] = defaultdict(int)
    for k, cnt in sa["commute_flows"].items():
        a, b = k.split("->")
        if a == b:
            within_c[a] += cnt
        else:
            pair_flows[(min(a, b), max(a, b))] += cnt

    routes_raw = []
    partner_lists: dict[str, list] = defaultdict(list)
    for (a, b), cnt in pair_flows.items():
        if cnt < 5000:
            continue
        aa, ab = zone_anchor[a], zone_anchor[b]
        dist_km = round(math.hypot(aa["x"] - ab["x"], aa["y"] - ab["y"]), 1)
        val_m = round(cnt * FLOW_MSGD_PER_COMMUTER, 1)
        routes_raw.append({
            "a": a, "b": b, "value_musd": val_m, "tons_k": round(cnt / 1000.0, 1),
            "tmiles_m": round(cnt * dist_km / 1e6, 2),
            "modes": {"rail": 0.65, "truck": 0.35, "water": 0.0, "air": 0.0, "multiple": 0.0, "pipeline": 0.0, "other": 0.0},
            "top_mode": "rail", "top_commodity": "commuters", "dist_km": dist_km,
        })
        partner_lists[a].append([b, val_m, "rail"])
        partner_lists[b].append([a, val_m, "rail"])
        zone_by_id[a]["totals_musd"]["other_zones"] = round(zone_by_id[a]["totals_musd"]["other_zones"] + val_m, 1)
        zone_by_id[b]["totals_musd"]["other_zones"] = round(zone_by_id[b]["totals_musd"]["other_zones"] + val_m, 1)

    for z in zones:
        z["totals_musd"]["within"] = round(within_c[z["id"]] * FLOW_MSGD_PER_COMMUTER, 1)
        z["partners"] = sorted(partner_lists[z["id"]], key=lambda x: -x[1])[:4]

    routes_raw.sort(key=lambda r: -r["tons_k"])
    routes_out = []
    for rk, r in enumerate(routes_raw, 1):
        r["rank"] = rk
        r["path"] = shortest_path(zone_anchor[r["a"]]["cell"], zone_anchor[r["b"]]["cell"])
        routes_out.append(r)

    tot_dom = round(sum(r["value_musd"] for r in routes_raw) + sum(z["totals_musd"]["within"] for z in zones), 1)
    write_web("trade.json", {
        "version": 1,
        "vintage": "SingStat GHS 2025 Inter-Region Commuting Matrix (C020155) & MPA Port Trade",
        "year": 2025,
        "sources": ["singstat_areas", "singstat_nation"],
        "rule": "Daily inter-region labour & economic corridors across Singapore's 5 URA Regions (SingStat C020155), routed along the MRT and expressway hex grid.",
        "path_note": "SingStat publishes residence-to-workplace region flows; corridors follow shortest paths across MRT lines and expressways.",
        "units": {"value_musd": "million S$ (annualised labour flow)", "tons_k": "thousand daily commuters", "tmiles_m": "million commuter-km / day"},
        "modes": [
            {"id": "rail", "name": "MRT & Public Bus"},
            {"id": "truck", "name": "Expressway & Road"},
            {"id": "water", "name": "Maritime Port"},
            {"id": "air", "name": "Air Cargo (Changi)"},
            {"id": "multiple", "name": "Intermodal"},
            {"id": "pipeline", "name": "Pipeline"},
            {"id": "other", "name": "Other"},
        ],
        "commodities": {"commuters": "Daily cross-region workforce (MRT + road)"},
        "national_musd": {"domestic": tot_dom, "import": 610000.0, "export": 675000.0},
        "zones": zones,
        "routes": routes_out,
    })

    # --- 3. military.json (Singapore Armed Forces — SAF / MINDEF) ---
    insts_out, ranges_out = [], []
    city_mil: dict[str, dict] = {}
    for b in sites["saf_bases"]:
        x, y = proj(b["lon"], b["lat"])
        pa = b["pa"]
        rfips = PLANNING_AREAS[pa][0]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        cid = city_id_of(pa)
        cells = None
        if b.get("is_range"):
            r_cells = [cell] + [nb for nb in grid.neighbours(cell) if owner[nb] >= 0][: (5 if b["area_km2"] >= 15 else 2)]
            cells = sorted(set(r_cells))
            ranges_out.append({
                "id": b["id"], "name": b["name"], "component": b["component"],
                "area_km2": b["area_km2"], "cells": cells, "state": abbr, "hex_state": abbr, "installation": b["id"],
            })
        insts_out.append({
            "id": b["id"], "name": b["name"], "component": b["component"], "joint": b["joint"],
            "status": "act", "tier": b["tier"], "curated": b["tier"] == "major",
            "area_km2": b["area_km2"], "cells": cells, "x": round(x, 1), "y": round(y, 1), "cell": cell,
            "county": geoid_of(pa), "cbsa": cid, "state": abbr, "state_filed": abbr,
        })
        if b["tier"] in ("major", "base"):
            if cid not in city_mil:
                c_pop = max(5000, city_by_id.get(cid, {}).get("population", 50000))
                est_af = max(1200, round(sites["saf_regions"][abbr]["active"] * 0.28))
                city_mil[cid] = {
                    "tier": "fortress" if b["tier"] == "major" else "garrison",
                    "armed_forces": est_af,
                    "share": round(min(0.25, est_af / c_pop), 4),
                    "naval": b["component"] == "navy",
                    "installations": [b["id"]], "installation_count": 1,
                }
            else:
                city_mil[cid]["installations"].append(b["id"])
                city_mil[cid]["installation_count"] += 1

    mil_states = {}
    tot_act = tot_grd = tot_civ = 0
    tot_spend = 0.0
    for abbr, ms in sites["saf_regions"].items():
        s_obj = state_by_abbr.get(abbr, {})
        spop = s_obj.get("population") or 1
        sgdp = s_obj.get("gdp") or 1
        act, grd, civ, spend = ms["active"], ms["guard"], ms["civilian"], ms["spend_msgd"] * 1e6
        tot_act += act
        tot_grd += grd
        tot_civ += civ
        tot_spend += spend
        p_bases = [b for b in insts_out if b["state"] == abbr]
        af_n = round(act * 0.25) if any(b["component"] == "air_force" for b in p_bases) else round(act * 0.08)
        nv_n = round(act * 0.16) if any(b["component"] == "navy" for b in p_bases) else round(act * 0.04)
        ar_n = max(0, act - af_n - nv_n)
        mil_states[abbr] = {
            "personnel": {
                "active": {"army": ar_n, "navy": nv_n, "marines": 0, "air_force": af_n, "space_force": 0, "coast_guard": 0, "total": act},
                "guard_reserve": {"army_guard": grd, "army_reserve": 0, "navy_reserve": 0, "marine_reserve": 0, "air_guard": 0, "air_force_reserve": 0, "coast_guard_reserve": 0, "total": grd},
                "civilian": {"army": round(civ * 0.4), "navy": round(civ * 0.2), "marines": 0, "air_force": round(civ * 0.2), "defense_wide": civ - round(civ * 0.8), "total": civ},
                "total": act + grd + civ,
            },
            "spending": {
                "total": round(spend), "contracts": round(spend * 0.52), "grants": round(spend * 0.06), "payroll": round(spend * 0.42),
                "payroll_parts": {"civilian": round(spend * 0.12), "active_duty": round(spend * 0.22), "guard_reserve": round(spend * 0.08)},
                "pct_gdp": round(spend / sgdp, 4), "per_resident": round(spend / spop), "personnel": act + civ,
                "top_counties": [], "top_vendors": [],
            },
        }

    sg_gdp = sum(s.get("gdp") or 0 for s in states_json) or 1
    sg_pop = sum(s.get("population") or 0 for s in states_json) or 1
    write_web("military.json", {
        "version": 1,
        "vintage": {"installations": "MINDEF / SAF active installations 2025", "personnel": "IISS / MINDEF 2025", "spending": "Singapore FY2025 Budget (MINDEF ~S$23.4B)", "acs": "SingStat 2025"},
        "sources": ["sg_sites"],
        "rule": "A town gets an SAF Encampment when it hosts an active Singapore Army, RSAF or RSN base or training island.",
        "rules": {
            "tier": "Major = RSAF Air Bases, RSN Naval Bases, SAFTI MI, Pulau Tekong BMTC & MINDEF HQ; Base = divisional camps & armour/artillery garrisons.",
            "ranges": "Live-firing & National Service training areas (Western Catchment, Pulau Tekong, Pulau Sudong).",
            "encampment": "Towns hosting active SAF installations.",
            "installations": "Published SAF air bases, naval bases, camps and training islands.",
        },
        "flagships": ["Tengah Air Base (RSAF)", "Changi Air Base (RSAF)", "RSS Singapura — Changi Naval Base", "SAFTI Military Institute", "Pulau Tekong (BMTC)"],
        "caveats": "Base-level troop counts are not publicly disclosed; totals reflect published SAF active (~51K) & Operationally Ready NSmen (~250K) structure.",
        "components": [
            {"id": "army", "name": "Singapore Army", "codes": ["sg-army"]},
            {"id": "navy", "name": "Republic of Singapore Navy (RSN)", "codes": ["sg-navy"]},
            {"id": "air_force", "name": "Republic of Singapore Air Force (RSAF)", "codes": ["sg-rsaf"]},
            {"id": "army_guard", "name": "Operationally Ready NSmen (ORNS)", "codes": ["sg-ns"]},
            {"id": "other", "name": "Joint / DIS & MINDEF", "codes": ["sg-joint"]},
        ],
        "installations": insts_out,
        "ranges": ranges_out,
        "states": mil_states,
        "national": {
            "personnel": {
                "active": {"army": round(tot_act * 0.65), "navy": round(tot_act * 0.14), "marines": 0, "air_force": tot_act - round(tot_act * 0.79), "space_force": 0, "coast_guard": 0, "total": tot_act},
                "guard_reserve": {"army_guard": tot_grd, "total": tot_grd},
                "civilian": {"total": tot_civ},
                "total": tot_act + tot_grd + tot_civ,
            },
            "personnel_scope": "Singapore Armed Forces (Active Regulars & Full-Time NSFs + Operationally Ready NSmen Reservists + Civilian Staff)",
            "spending": {
                "total": round(tot_spend), "contracts": round(tot_spend * 0.52), "grants": round(tot_spend * 0.06),
                "payroll": round(tot_spend * 0.42), "pct_gdp": round(tot_spend / sg_gdp, 4),
                "per_resident": round(tot_spend / sg_pop), "scope": "Republic of Singapore FY2025 MINDEF expenditure (S$)",
            },
            "veterans": 950000,
            "armed_forces_resident": tot_act,
            "acs_scope": "Singapore National Service (NSmen & past NS cohorts)",
        },
        "cities": city_mil,
    })

    # --- 4. wonders.json (30 Singapore Wonders: 8 Nature Reserves + 6 Autonomous Universities + 16 Landmarks) ---
    wonders_list = []
    for pk in sites["parks"]:
        x, y = proj(pk["lon"], pk["lat"])
        pa = pk["pa"]
        rfips = PLANNING_AREAS[pa][0]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        rad = pk.get("radius_km", 1.0)
        p_cells = [
            i for i in range(grid.size)
            if owner[i] >= 0 and math.hypot(grid.center(*grid.col_row(i))[0] - x, grid.center(*grid.col_row(i))[1] - y) <= rad
        ]
        if cell not in p_cells:
            p_cells.append(cell)
        wonders_list.append({
            "id": pk["id"], "name": pk["name"], "short": pk["short"], "kind": pk["kind"], "rule": pk["rule"], "rank": pk["rank"],
            "metrics": pk["metrics"], "x": round(x, 1), "y": round(y, 1), "cell": cell, "cells": sorted(p_cells),
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": abbr, "curated": False,
        })

    for rk, u in enumerate(sorted(sites["universities"], key=lambda x: -x["rd_sgd"]), 1):
        x, y = proj(u["lon"], u["lat"])
        pa = u["pa"]
        rfips = PLANNING_AREAS[pa][0]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        wonders_list.append({
            "id": u["id"], "name": u["name"], "short": u["short"], "kind": "university", "rule": "research_university", "rank": rk,
            "metrics": {"rd_usd": u["rd_sgd"], "federal_usd": round(u["rd_sgd"] * 0.72), "year": 2024, "enrollment": u["enrollment"], "enrollment_year": 2024, "r1": True, "med_school": u["med"]},
            "x": round(x, 1), "y": round(y, 1), "cell": cell, "cells": None,
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": REGION_BY_FIPS[rfips]["abbr"], "curated": False,
        })

    for rk, lm in enumerate(sorted(sites["landmarks"], key=lambda l: l["short"]), 1):
        x, y = proj(lm["lon"], lm["lat"])
        pa = lm["pa"]
        rfips = PLANNING_AREAS[pa][0]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        wonders_list.append({
            "id": lm["id"], "name": lm["name"], "short": lm["short"], "kind": "landmark", "rule": "landmark", "rank": rk,
            "metrics": {"designated": lm["designated"]}, "x": round(x, 1), "y": round(y, 1), "cell": cell, "cells": None,
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": REGION_BY_FIPS[rfips]["abbr"], "curated": True, "listed_as": lm["listed_as"],
        })

    dive_sites_out = []
    for rk, ds in enumerate(sites.get("dive_sites", []), 1):
        x, y = proj(ds["lon"], ds["lat"])
        pa = ds["pa"]
        rfips = PLANNING_AREAS[pa][0]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        # Keep offshore reef/island dive sites at their exact Southern Islands coordinates!
        cell = grid.cell_at(x, y)
        if cell < 0:
            cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        wonders_list.append({
            "id": ds["id"], "name": ds["name"], "short": ds["short"], "kind": "diving", "rule": "dive_site", "rank": rk,
            "metrics": {"depth_m": ds["depth_m"], "max_depth": ds["max_depth"], "level": ds["level"], "visibility": ds["visibility"]},
            "x": round(x, 1), "y": round(y, 1), "cell": cell, "cells": [cell],
            "county": geoid_of(pa), "cbsa": city_id_of(pa), "state": abbr, "curated": True, "listed_as": ds["highlights"],
        })
        dive_sites_out.append({
            "id": ds["id"], "name": ds["name"], "short": ds["short"], "depth_m": ds["depth_m"],
            "max_depth": ds["max_depth"], "level": ds["level"], "visibility": ds["visibility"],
            "highlights": ds["highlights"], "x": round(x, 1), "y": round(y, 1), "cell": cell, "state": abbr,
        })

    dive_centers_out = []
    for dc in sites.get("dive_centers", []):
        x, y = proj(dc["lon"], dc["lat"])
        pa = dc["pa"]
        rfips = PLANNING_AREAS[pa][0]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        dive_centers_out.append({
            "id": dc["id"], "name": dc["name"], "agency": dc["agency"], "base": dc["base"],
            "focus": dc["focus"], "x": round(x, 1), "y": round(y, 1), "cell": cell, "state": abbr,
        })

    write_web("wonders.json", {
        "version": 1,
        "vintage": {"parks": "NParks Singapore (2024)", "universities": "MOE Autonomous Universities (2024)", "landmarks": "UNESCO & National Heritage Board", "diving": "NParks Sisters' Islands Marine Park & SG Dive Operators"},
        "sources": ["sg_sites"],
        "rules": [
            {"id": "national_park", "kind": "natural", "kinds": ["natural", "recreation", "coastal", "monument"], "year": 2024,
             "text": "Singapore's UNESCO Botanic Gardens, Bukit Timah primary rainforest, Central Catchment, Sungei Buloh & East Coast Park."},
            {"id": "park_unit", "kind": "natural", "kinds": ["natural", "recreation", "coastal", "monument"], "year": 2024,
             "text": "Pulau Ubin / Chek Jawa, Southern Ridges & Jurong Lake Gardens."},
            {"id": "dive_site", "kind": "diving", "curated": True,
             "text": "Southern Islands scuba diving & coral reefs: Pulau Hantu (macro heaven), Sisters' Islands Marine Park, Pulau Jong, Kusu, St. John's/Lazarus, Semakau & Raffles Lighthouse."},
            {"id": "research_university", "kind": "university", "year": 2024,
             "text": "All 6 official Singapore Autonomous Universities (NUS, NTU, SMU, SUTD, SIT, SUSS), ranked by annual R&D expenditure (S$)."},
            {"id": "landmark", "kind": "landmark", "curated": True,
             "text": "Iconic architectural wonders (Gardens by the Bay, Marina Bay Sands, Jewel Changi), UNESCO Hawker Culture markets & National Monuments."},
        ],
        "national": {"park_visits": sum(p["metrics"]["visits"] for p in sites["parks"]), "park_visits_year": 2024, "r1_universities": 6, "museum_visits": 9200000, "dive_sites": len(dive_sites_out), "dive_centers": len(dive_centers_out)},
        "diving": {
            "conditions": {
                "water_temp": "28–31°C",
                "visibility": "2–5 m",
                "visibility_note": "up to 8–10 m Apr–Jun; macro torch paradise",
                "marinas": ["Marina at Keppel Bay", "Republic of Singapore Yacht Club (RSYC)", "Raffles Marina", "ONE°15 Marina Sentosa Cove"],
                "note": "Despite sitting beside the world's busiest shipping lane, Singapore's Southern Islands host >250 species of hard corals (~1/3 of Earth's total!). Cyrene Reef (Terumbu Pandan), a submerged staghorn-coral & seagrass patch reef between Jurong Island and Pulau Bukom, remains a restricted biodiversity jewel.",
            },
            "sites": dive_sites_out,
            "centers": dive_centers_out,
        },
        "wonders": wonders_list,
    })

    # --- 5. disasters.json (Historic NEA/PUB Monsoon Surges, Flash Floods, Heatwaves & Haze 2001–2025) ---
    m_counts = {c: Counter() for c in pa_codes}
    m_last: dict[str, str | None] = {c: None for c in pa_codes}
    st_counts = {r["abbr"]: {"total": 0, "statewide": 0, "by_type": {"hurricane": 0, "flood": 0, "fire": 0, "severe_storm": 0, "winter": 0, "other": 0}} for r in REGIONS}
    st_costs = {r["abbr"]: {"count": {"flooding": 0, "severe_storm": 0, "wildfire": 0}, "cost_usd": {"flooding": 0, "severe_storm": 0, "wildfire": 0}} for r in REGIONS}
    by_year: dict[int, dict] = defaultdict(lambda: {"events": 0, "cost_usd": 0})
    recent_out = []

    for ev in sorted(sites["weather_events"], key=lambda e: e["date"], reverse=True):
        etype = ev["type"]
        ev_regs = set()
        for c in set(ev["pas"]):
            if c in m_counts:
                m_counts[c][etype] += 1
                m_counts[c]["total"] += 1
                if not m_last[c] or ev["date"] > m_last[c]:
                    m_last[c] = ev["date"]
                ev_regs.add(REGION_BY_FIPS[PLANNING_AREAS[c][0]]["abbr"])
        per_reg_cost = round(ev["cost_sgd"] / max(len(ev_regs), 1))
        noaa_k = "flooding" if etype in ("flood", "hurricane") else ("wildfire" if etype == "fire" else "severe_storm")
        for abbr in ev_regs:
            st_counts[abbr]["total"] += 1
            st_counts[abbr]["by_type"][etype] += 1
            st_costs[abbr]["count"][noaa_k] += 1
            st_costs[abbr]["cost_usd"][noaa_k] += per_reg_cost
        yr = int(ev["date"][:4])
        by_year[yr]["events"] += 1
        by_year[yr]["cost_usd"] += ev["cost_sgd"]
        inc_lbl = {"flood": "Monsoon / Flash Flood", "fire": "Transboundary Haze", "hurricane": "Equatorial Cyclone", "severe_storm": "Sumatra Squall", "other": "Extreme Heatwave"}.get(etype, "Weather")
        recent_out.append({
            "disaster": ev["id"], "type": etype, "incident_type": inc_lbl, "title": ev["name"], "date": ev["date"],
            "state": sorted(ev_regs)[0] if ev_regs else "SG",
            "counties": sorted(geoid_of(c) for c in set(ev["pas"]) if c in PLANNING_AREAS),
            "statewide": len(ev_regs) >= 4, "areas": len(set(ev["pas"])),
        })

    dis_rows = [
        [geoid_of(c), m_counts[c]["total"], m_counts[c]["hurricane"], m_counts[c]["flood"], m_counts[c]["fire"], m_counts[c]["severe_storm"], 0, m_counts[c]["other"], m_last[c]]
        for c in pa_codes
    ]
    costliest = sorted(sites["weather_events"], key=lambda e: -e["cost_sgd"])[:10]
    write_web("disasters.json", {
        "version": 1,
        "sources": ["sg_sites", "singstat_nation"],
        "vintage": {"fema": "NEA / PUB / MSS notable weather & haze episodes 2001–2025", "noaa": "Estimated economic impacts (S$)"},
        "fema": {
            "window": ["2001-12-01", "2025-12-31"], "as_of": "2025-12-31",
            "rule": "Notable NEA/PUB monsoon surges, flash floods, Sumatra squalls, record heatwaves and transboundary haze crises affecting each Planning Area (2001–2025).",
            "types": [
                {"id": "flood", "name": "Monsoon surges & flash floods", "incident_types": ["Monsoon", "Flash Flood"]},
                {"id": "fire", "name": "Transboundary haze crises", "incident_types": ["Haze"]},
                {"id": "severe_storm", "name": "Sumatra squalls & thunderstorms", "incident_types": ["Sumatra Squall"]},
                {"id": "hurricane", "name": "Equatorial tropical cyclone (Vamei)", "incident_types": ["Cyclone"]},
                {"id": "winter", "name": "Winter storms (0°N!)", "incident_types": []},
                {"id": "other", "name": "Record heatwaves (37.0°C)", "incident_types": ["Heatwave"]},
            ],
            "counties": {"columns": ["geoid", "total", "hurricane", "flood", "fire", "severe_storm", "winter", "other", "last_date"], "rows": dis_rows},
            "states": st_counts, "recent_days": 3650, "recent": recent_out[:8],
        },
        "noaa": {
            "years": [2001, 2025], "final": True, "unit": "S$ (estimated economic impact)",
            "rule": "Major historical weather, flood and transboundary haze impacts in Singapore (MSS / NEA / PUB).",
            "types": [
                {"id": "flooding", "name": "Monsoon floods & Cyclone Vamei"},
                {"id": "wildfire", "name": "Transboundary haze crises"},
                {"id": "severe_storm", "name": "Sumatra squalls & heatwaves"},
            ],
            "states": st_costs,
            "national": {
                "events": len(sites["weather_events"]),
                "cost_usd": sum(e["cost_sgd"] for e in sites["weather_events"]),
                "deaths": sum(e["deaths"] for e in sites["weather_events"]),
                "by_year": [{"year": yr, **d} for yr, d in sorted(by_year.items())],
                "costliest": [
                    {"name": e["name"], "type": e["type"], "begin": e["date"], "cost_usd": e["cost_sgd"], "deaths": e["deaths"]}
                    for e in costliest
                ],
            },
        },
    })
    print(f"    infra: {len(road_links)} road links, {len(rail_links)} MRT links, {len(ports_out)} ports, {len(airports_out)} airports · trade: {len(routes_out)} corridors · SAF: {len(insts_out)} bases · wonders: {len(wonders_list)} · weather: {len(sites['weather_events'])}")
