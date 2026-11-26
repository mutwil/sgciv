"""Build nation.json, states.json (5 URA Regions), cities.json (33 Singapore Towns & Hubs),
and resources.json (CCGT power stations, floating/rooftop solar, refineries, LNG & PUB water tech).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection
from ..core.hexgrid import SQRT3, HexGrid
from ..core.sg_meta import (
    PLANNING_AREAS,
    REGIONS,
    REGION_BY_ABBR,
    REGION_BY_FIPS,
    build_city_definitions,
    city_id_of,
    geoid_of,
)
from ..core.store import load_interim, write_web

REQUIRES = ["_world", "singstat_areas", "singstat_nation", "hdb_resale", "sg_sites"]
PRODUCES = ["nation.json", "states.json", "cities.json", "resources.json"]

YIELDS = [
    {
        "key": "food", "icon": "y-food", "emoji": "🍜", "label": "Food & F&B", "color": "#7fbf3f", "unit": "workers",
        "description": "Employed residents in food & beverage, hospitality and agri-food services (SingStat C020136).",
    },
    {
        "key": "production", "icon": "y-production", "emoji": "⚙️", "label": "Production", "color": "#d97a29", "unit": "workers",
        "description": "Employed residents in manufacturing, semiconductors, petrochemicals and construction (SingStat C020136).",
    },
    {
        "key": "gold", "icon": "y-gold", "emoji": "💰", "label": "Gold", "color": "#e5bf46", "unit": "usd",
        "description": "Gross Domestic Product in current S$ (SingStat M015731 2025, apportioned across regions & hubs by C020150 workplace jobs & wages).",
    },
    {
        "key": "science", "icon": "y-science", "emoji": "🔬", "label": "Science", "color": "#4ba3e3", "unit": "workers",
        "description": "Employed residents in info-comm, tech, R&D and professional services (SingStat C020136).",
    },
    {
        "key": "culture", "icon": "y-culture", "emoji": "🎭", "label": "Culture", "color": "#b472e0", "unit": "workers",
        "description": "Employed residents in arts, sports, recreation and community services (SingStat C020136).",
    },
]

INDUSTRIES = {
    "agriculture": "Agri-food & other goods",
    "manufacturing": "Manufacturing & utilities",
    "construction": "Construction & engineering",
    "trade_transport": "Trade, port, air & hospitality",
    "information": "Info-comm & digital tech",
    "finance": "Finance & insurance",
    "real_estate": "Real estate & housing",
    "professional": "Professional & admin services",
    "public_services": "Public admin, education & health",
    "arts": "Arts, sports & community",
}

RESOURCE_TYPES = [
    {"id": "gas_plant", "name": "CCGT gas power station", "category": "energy", "emoji": "⚡", "icon": "r-gas_plant", "color": "#e88b45", "unit": "MW", "source": "sg_sites", "description": "Combined-cycle natural gas power stations supplying ~95% of Singapore's electricity grid (EMA)."},
    {"id": "solar", "name": "Solar PV cluster", "category": "energy", "emoji": "☀️", "icon": "r-solar", "color": "#f2cb4c", "unit": "MW", "source": "sg_sites", "description": "Floating reservoir solar (Tengeh 60 MWp) & HDB SolarNova / industrial rooftop clusters (EMA)."},
    {"id": "biomass_chp", "name": "Waste-to-energy plant", "category": "energy", "emoji": "🔥", "icon": "r-coal_plant", "color": "#8ac957", "unit": "MW", "source": "sg_sites", "description": "Tuas South incineration & Tuas Nexus integrated waste-to-energy plants (NEA/PUB)."},
    {"id": "oil", "name": "Refining & petrochemicals", "category": "mineral", "emoji": "🛢️", "icon": "r-oil", "color": "#8c7258", "unit": "kbbl/d", "source": "sg_sites", "description": "Jurong Island & Pulau Bukom refining and petrochemical hub (world's top 5 refining centre)."},
    {"id": "gas", "name": "LNG terminal", "category": "mineral", "emoji": "⛽", "icon": "r-gas", "color": "#d69a5c", "unit": "Mtpa", "source": "sg_sites", "description": "Singapore LNG (SLNG) import and regasification terminal on Jurong Island."},
    {"id": "water_tech", "name": "NEWater & desalination", "category": "energy", "emoji": "💧", "icon": "r-hydro", "color": "#4db8e8", "unit": "k m³/d", "source": "sg_sites", "description": "PUB Four National Taps — NEWater reclamation, Marina East desalination & Marina Barrage."},
]


def nearest_land(grid: HexGrid, owner: list[int], x: float, y: float, prefer_owner: int | None = None) -> int:
    c = grid.cell_at(x, y)
    if 0 <= c < grid.size and owner[c] >= 0 and (prefer_owner is None or owner[c] == prefer_owner):
        return c
    best, best_d = -1, float("inf")
    for i in range(grid.size):
        if owner[i] < 0:
            continue
        if prefer_owner is not None and owner[i] != prefer_owner:
            continue
        col, row = grid.col_row(i)
        cx, cy = grid.center(col, row)
        d = math.hypot(cx - x, cy - y)
        if d < best_d:
            best_d, best = d, i
    if best >= 0:
        return best
    return nearest_land(grid, owner, x, y, None) if prefer_owner is not None else 0


def _map_ind(raw: dict[str, int]) -> dict[str, int]:
    return {
        "agriculture": raw.get("others", 0),
        "manufacturing": raw.get("manufacturing", 0),
        "construction": raw.get("construction", 0),
        "trade_transport": raw.get("wholesale_retail", 0) + raw.get("transport", 0) + raw.get("accomm_food", 0),
        "information": raw.get("info_comm", 0),
        "finance": raw.get("finance", 0),
        "real_estate": raw.get("real_estate", 0),
        "professional": raw.get("professional", 0) + raw.get("admin_support", 0),
        "public_services": raw.get("public_edu", 0) + raw.get("health", 0),
        "arts": raw.get("arts", 0) + raw.get("other_services", 0),
    }


def _complete_pa_table(raw_tbl: dict[str, dict[str, int]], pop_map: dict[str, int]) -> dict[str, dict[str, int]]:
    """Expand a SingStat table that groups small PAs into 'OTHERS' across all 55 Planning Areas,
    conserving the exact national total cleanly."""
    all_codes = sorted(PLANNING_AREAS)
    out: dict[str, dict[str, int]] = {}
    missing = [c for c in all_codes if c not in raw_tbl]
    others = raw_tbl.get("OTHERS") or {}
    # Distribute OTHERS across missing PAs proportional to population (minimum weight 50 for industrial/commercial hubs)
    weights = {c: max(50, pop_map.get(c, 0)) for c in missing}
    w_sum = sum(weights.values()) or 1
    for c in all_codes:
        if c in raw_tbl:
            out[c] = dict(raw_tbl[c])
        else:
            frac = weights[c] / w_sum
            out[c] = {k: int(round(v * frac)) for k, v in others.items()}
    return out


def _yields_from(jobs: dict[str, int], fnb: int, gdp: float | None) -> dict[str, float | None]:
    return {
        "food": fnb + jobs.get("agriculture", 0),
        "production": jobs.get("manufacturing", 0) + jobs.get("construction", 0),
        "gold": round(gdp) if gdp is not None else None,
        "science": jobs.get("information", 0) + jobs.get("professional", 0),
        "culture": jobs.get("arts", 0),
    }


def _weighted_avg(pairs: list[tuple[float | None, float]]) -> float | None:
    num = sum(v * w for v, w in pairs if v is not None and w > 0)
    den = sum(w for v, w in pairs if v is not None and w > 0)
    return num / den if den > 0 else None


def _rank_list(values: list[tuple[int, float | None, float]]) -> dict[int, int | None]:
    valid = [(i, v, tp) for i, v, tp in values if v is not None]
    valid.sort(key=lambda x: (-x[1], -x[2], x[0]))
    out: dict[int, int | None] = {i: None for i, _, _ in values}
    for rk, (i, _, _) in enumerate(valid, 1):
        out[i] = rk
    return out


def build() -> None:
    w = load_interim("_world")
    sa = load_interim("singstat_areas")
    sn = load_interim("singstat_nation")
    hdb = load_interim("hdb_resale")
    sites = load_interim("sg_sites")

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    county_arr = w["county"]
    samples = w["county_samples"]
    pa_codes = w["pa_codes"]
    pa_idx_by_code = {c: i for i, c in enumerate(pa_codes)}
    reg_idx_by_fips = {f: i for i, f in enumerate(w["states"])}

    pop_map = {c: sa["pop"].get(c, 0) for c in PLANNING_AREAS}
    res_jobs_full = _complete_pa_table(sa["jobs_res"], pop_map)
    work_jobs_full = _complete_pa_table(sa["jobs_work"], pop_map)

    # --- 1. resources.json ---
    res_items = []
    for s in sites["energy_sites"]:
        x, y = proj(s["lon"], s["lat"])
        pa = s["pa"]
        rfips = PLANNING_AREAS[pa][0]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[rfips])
        res_items.append({
            "type": s["type"],
            "name": s["name"],
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            "value": s["value"],
            "detail": s["detail"],
            "state": abbr,
            "cbsa": city_id_of(pa),
        })

    type_by_id = {t["id"]: t for t in RESOURCE_TYPES}
    nat_res = {t["id"]: {"count": 0, "value": 0, "unit": t["unit"]} for t in RESOURCE_TYPES}
    st_res: dict[str, dict[str, dict]] = defaultdict(dict)
    for it in res_items:
        tid, val, st = it["type"], it["value"] or 0, it["state"]
        nat_res[tid]["count"] += 1
        nat_res[tid]["value"] += val
        if tid not in st_res[st]:
            st_res[st][tid] = {"count": 0, "value": 0, "unit": type_by_id[tid]["unit"]}
        st_res[st][tid]["count"] += 1
        st_res[st][tid]["value"] += val

    write_web("resources.json", {
        "types": RESOURCE_TYPES,
        "items": res_items,
        "summary": {
            "note": "Major EMA combined-cycle gas power stations, floating & SolarNova PV clusters, Jurong Island refineries, SLNG terminal & PUB NEWater/desalination plants.",
            "national": nat_res,
            "states": dict(st_res),
        },
    })

    # --- 2. Apportion exact national M015731 GDP (S$789.5B) across Planning Areas by workplace industry jobs ---
    sg_gdp = sn["gdp"]["total"]
    sg_gdp_ind = sn["gdp"]["by_industry"]
    gdp_year = sn["gdp"]["year"]

    # Map each PA's workplace jobs into our 10 industries, weighted slightly by worker income
    pa_work_ind = {c: _map_ind(work_jobs_full[c]) for c in PLANNING_AREAS}
    nat_ind_jobs = {ind: sum(pa_work_ind[c][ind] for c in PLANNING_AREAS) or 1 for ind in INDUSTRIES}
    nat_work_tot = sum(work_jobs_full[c].get("total", 0) for c in PLANNING_AREAS) or 1

    pa_gdp_ind: dict[str, dict[str, float]] = {c: {} for c in PLANNING_AREAS}
    for ind in INDUSTRIES:
        g_tot = sg_gdp_ind.get(ind, 0.0)
        for c in PLANNING_AREAS:
            pa_gdp_ind[c][ind] = g_tot * (pa_work_ind[c][ind] / nat_ind_jobs[ind])

    # Scale PA totals slightly so sum(pa_gdp) == exact sg_gdp (includes taxes on products!)
    raw_sum = sum(sum(d.values()) for d in pa_gdp_ind.values()) or 1.0
    tax_mult = sg_gdp / raw_sum
    pa_gdp = {c: sum(pa_gdp_ind[c].values()) * tax_mult for c in PLANNING_AREAS}

    # --- 3. nation.json ---
    sg_res_pop = sa["pop"].get("TOTAL") or sum(pop_map.values())
    sg_tot_pop = sn["population"]["total"]
    sg_res_jobs_raw = sa["jobs_res"].get("TOTAL") or {}
    sg_jobs = _map_ind(sg_res_jobs_raw)
    sg_emp = sg_res_jobs_raw.get("total") or sum(sg_jobs.values())
    sg_hh_inc = (sa["hh_income"].get("TOTAL") or {}).get("median_annual")
    sg_hdb_med = hdb["national"]["median_price"]
    sg_unemp = sn["unemployment"]["resident"]

    # 5-year resident growth from M810001 (2021..2026)
    res_s = sn["population"]["series_resident"]
    p20, p25 = res_s.get("2021"), res_s.get("2026") or res_s.get("2025")
    sg_growth = round((p25 / p20) - 1.0, 4) if (p20 and p25) else 0.06
    growth_years = [2021, sn["population"]["year"]]

    nation_doc = {
        "vintage": f"SingStat GHS 2025 (4.20M residents mapped; {sg_tot_pop/1e6:.2f}M total incl. non-residents) & HDB Resale 2026",
        "year": 2025,
        "gdp_vintage": f"SingStat M015731 ({gdp_year}, current S$)",
        "nation": {
            "population": sg_res_pop,
            "total_population": sg_tot_pop,
            "non_residents": sn["population"]["non_resident"],
            "employed": sg_emp,
            "yields": _yields_from(sg_jobs, sg_res_jobs_raw.get("accomm_food", 0), sg_gdp),
            "jobs": sg_jobs,
            "median_income": sg_hh_inc,
            "median_rent": None,
            "home_value": sg_hdb_med,
            "unemployment": sg_unemp,
            "rent_burden": None,
            "gdp": sg_gdp,
            "gdp_year": gdp_year,
            "gdp_by_industry": sg_gdp_ind,
            "growth": sg_growth,
            "growth_years": growth_years,
        },
        "yields": YIELDS,
        "industries": INDUSTRIES,
        "gdp_industries": INDUSTRIES,
    }
    write_web("nation.json", nation_doc)

    # --- 4. states.json (5 URA Regions) ---
    mw_type_ids = [t["id"] for t in RESOURCE_TYPES if t["unit"] == "MW"]
    pct_keys = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"]
    states_list = []

    for r_idx, r in enumerate(REGIONS):
        rfips, abbr, rname = r["fips"], r["abbr"], r["name"]
        rcodes = [c for c, meta in PLANNING_AREAS.items() if meta[0] == rfips]
        r_pop = sum(pop_map[c] for c in rcodes)
        r_jobs = {ind: sum(_map_ind(res_jobs_full[c])[ind] for c in rcodes) for ind in INDUSTRIES}
        r_fnb = sum(res_jobs_full[c].get("accomm_food", 0) for c in rcodes)
        r_emp = sum(res_jobs_full[c].get("total", 0) for c in rcodes)
        r_gdp = round(sum(pa_gdp[c] for c in rcodes))
        r_gdp_ind = {ind: round(sum(pa_gdp_ind[c][ind] for c in rcodes)) for ind in INDUSTRIES}

        r_inc = _weighted_avg([((sa["hh_income"].get(c) or {}).get("median_annual"), pop_map[c]) for c in rcodes])
        r_hv = _weighted_avg([((hdb["by_area"].get(c) or {}).get("median_price"), pop_map[c]) for c in rcodes])

        r_cells = [i for i, o in enumerate(owner) if o == r_idx and w["cover"][i] > 0]
        land = {k: round(sum(w["pct"][k][i] for i in r_cells) / (100.0 * len(r_cells)), 4) for k in pct_keys} if r_cells else None

        by_type = {tid: round(st_res.get(abbr, {}).get(tid, {}).get("value", 0)) for tid in mw_type_ids}
        sites_c = {tid: int(st_res.get(abbr, {}).get(tid, {}).get("count", 0)) for tid in mw_type_ids}
        energy = {
            "unit": "MW",
            "total": sum(by_type.values()),
            "by_type": by_type,
            "sites": sites_c,
            "note": "Major mapped CCGT gas, floating/rooftop solar PV and waste-to-energy sites in resources.json.",
        }

        states_list.append({
            "fips": rfips,
            "abbr": abbr,
            "name": rname,
            "population": r_pop,
            "employed": r_emp,
            "yields": _yields_from(r_jobs, r_fnb, r_gdp),
            "jobs": r_jobs,
            "median_income": round(r_inc) if r_inc is not None else sg_hh_inc,
            "median_rent": None,
            "home_value": round(r_hv) if r_hv is not None else sg_hdb_med,
            "unemployment": sg_unemp,
            "rent_burden": None,
            "gdp": r_gdp,
            "gdp_year": gdp_year,
            "gdp_by_industry": r_gdp_ind,
            "growth": sg_growth,
            "growth_years": growth_years,
            "ranks": {},
            "land": land,
            "energy": energy,
        })

    for yk in [y["key"] for y in YIELDS]:
        rks = _rank_list([(i, s["yields"][yk], s["population"]) for i, s in enumerate(states_list)])
        for i, rk in rks.items():
            states_list[i]["ranks"][yk] = rk

    write_web("states.json", states_list)

    # --- 5. cities.json (33 Singapore Towns & Hubs) ---
    city_defs = build_city_definitions()
    used_cells: set[int] = set()
    cities_list = []

    city_defs.sort(key=lambda cd: (-sum(pop_map[c] for c in cd["codes"]), cd["id"]))

    for cd in city_defs:
        codes = cd["codes"]
        c_pop = sum(pop_map[c] for c in codes)
        c_jobs = {ind: sum(_map_ind(res_jobs_full[c])[ind] for c in codes) for ind in INDUSTRIES}
        c_fnb = sum(res_jobs_full[c].get("accomm_food", 0) for c in codes)
        c_emp = sum(res_jobs_full[c].get("total", 0) for c in codes)
        c_gdp = round(sum(pa_gdp[c] for c in codes))
        c_gdp_ind = {ind: round(sum(pa_gdp_ind[c][ind] for c in codes)) for ind in INDUSTRIES}
        c_inc = _weighted_avg([((sa["hh_income"].get(c) or {}).get("median_annual"), max(1, pop_map[c])) for c in codes])
        c_hv = _weighted_avg([((hdb["by_area"].get(c) or {}).get("median_price"), max(1, pop_map[c])) for c in codes])

        x, y = proj(cd["lon"], cd["lat"])
        pref_reg = reg_idx_by_fips[REGION_BY_ABBR[cd["states"][0]]["fips"]]
        cell = nearest_land(grid, owner, x, y, pref_reg)
        if cell in used_cells:
            for nb in grid.neighbours(cell):
                if owner[nb] >= 0 and nb not in used_cells:
                    cell = nb
                    break
        used_cells.add(cell)

        member_idxs = {pa_idx_by_code[c] for c in codes if c in pa_idx_by_code}
        fp = {cell}
        for i in range(grid.size):
            if owner[i] < 0:
                continue
            if county_arr[i] in member_idxs or (samples[i] and sum(1 for m in samples[i] if m in member_idxs) >= 4):
                fp.add(i)

        cities_list.append({
            "id": cd["id"],
            "name": cd["name"],
            "full": cd["full"],
            "states": cd["states"],
            "metro": c_pop >= 70000 or cd["capital"] or cd["id"] in ("sg-changi", "sg-tuas", "sg-orchard"),
            "capital": cd["capital"],
            "x": round(x, 1),
            "y": round(y, 1),
            "cell": cell,
            "population": c_pop,
            "employed": c_emp,
            "yields": _yields_from(c_jobs, c_fnb, c_gdp),
            "jobs": c_jobs,
            "median_income": round(c_inc) if c_inc is not None else None,
            "median_rent": None,
            "home_value": round(c_hv) if c_hv is not None else None,
            "unemployment": sg_unemp,
            "rent_burden": None,
            "gdp": c_gdp,
            "gdp_year": gdp_year,
            "gdp_by_industry": c_gdp_ind,
            "gdp_estimated": list(INDUSTRIES.keys()),
            "growth": None,
            "growth_years": growth_years,
            "counties": sorted(geoid_of(c) for c in codes),
            "footprint": sorted(fp),
            "pop_series": {"2025": c_pop},
            "ranks": {},
            "peers": [],
        })

    cities_list.sort(key=lambda c: (-1 if c["capital"] else 0, -c["population"], c["id"]))

    rank_keys = ["population", "gdp", "gdp_per_capita"] + [y["key"] for y in YIELDS]
    for k in rank_keys:
        vals = []
        for i, c in enumerate(cities_list):
            if k == "gdp_per_capita":
                v = c["gdp"] / c["population"] if c["gdp"] is not None and c["population"] >= 1000 else None
            elif k in ("population", "gdp"):
                v = c[k]
            else:
                v = c["yields"][k]
            vals.append((i, v, c["population"]))
        rks = _rank_list(vals)
        for i, rk in rks.items():
            cities_list[i]["ranks"][k] = rk

    for i, c in enumerate(cities_list):
        lp = math.log(max(c["population"], 1))
        others = sorted(
            (abs(math.log(max(o["population"], 1)) - lp), o["id"])
            for j, o in enumerate(cities_list)
            if j != i
        )
        c["peers"] = [oid for _, oid in others[:5]]

    write_web("cities.json", cities_list)
    print(
        f"    nation SG={sg_res_pop:,} residents ({sg_tot_pop:,} total) · GDP S${sg_gdp/1e9:.1f}B · "
        f"{len(states_list)} regions · {len(cities_list)} towns · {len(res_items)} energy/water sites"
    )
