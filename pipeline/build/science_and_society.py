"""Build science.json (OpenAlex Singapore research powerhouse: NUS, NTU, A*STAR, Duke-NUS, SMU, SUTD)
and society.json (SPF major offences by NPC + 10-yr trend, COE/HDB/Hawker/Port/Changi/TFR/Religion
12 Fascinating Singapore record cards, and per-town local facts & safety strip for City View!).
"""

from __future__ import annotations

from collections import Counter, defaultdict

from ..core.geo import MapProjection, Shape, ShapeIndex
from ..core.hexgrid import HexGrid
from ..core.sg_meta import PLANNING_AREAS, REGION_BY_FIPS, build_city_definitions, city_id_of, geoid_of
from ..core.store import load_interim, write_web
from .nation_states_cities import nearest_land

REQUIRES = [
    "_world",
    "sg_boundaries",
    "singstat_areas",
    "singstat_nation",
    "hdb_resale",
    "openalex_sg",
    "cities.json",
]
PRODUCES = ["science.json", "society.json"]

INST_TYPE_META = {
    "education": ("Universities & Polytechnics", "#4a86d6"),
    "facility": ("A*STAR & Research Institutes", "#3f9c82"),
    "healthcare": ("Academic Medical Centres", "#d65a6e"),
    "company": ("Tech & Industry R&D", "#e0b54c"),
    "government": ("Public Agencies & Labs", "#9a7bc9"),
    "nonprofit": ("Foundations & Think Tanks", "#d98a2b"),
    "archive": ("Museums & Gardens", "#70a8b8"),
    "funder": ("Research Funders (NRF)", "#8a9ab0"),
    "other": ("Other Institutions", "#8a8880"),
}


def _pct_chg(old: float, new: float) -> float | None:
    return round((new - old) / old, 4) if old else None


def build() -> None:
    w = load_interim("_world")
    bnd = load_interim("sg_boundaries")
    sa = load_interim("singstat_areas")
    sn = load_interim("singstat_nation")
    hdb = load_interim("hdb_resale")
    sci = load_interim("openalex_sg")

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    pa_codes = w["pa_codes"]
    sg_res_pop = sa["pop"].get("TOTAL") or sum(sa["pop"].get(c, 0) for c in PLANNING_AREAS)
    sg_tot_pop = sn["population"]["total"]

    def _pa_pt(code: str) -> tuple[float, float, int]:
        _, _, _, lon, lat = PLANNING_AREAS[code]
        x, y = proj(lon, lat)
        return round(x, 2), round(y, 2), nearest_land(grid, owner, x, y)

    # =========================================================================
    # 1. science.json (OpenAlex Singapore + SingStat C020135 University Grads)
    # =========================================================================
    nat_sci = sci["national"]
    tot_uni = (sa["education"].get("TOTAL") or {}).get("university", 0)
    tot_edu = (sa["education"].get("TOTAL") or {}).get("total", 1)

    projected_insts = []
    type_agg: dict[str, dict] = defaultdict(lambda: {"count": 0, "works": 0, "citations": 0})
    for inst in sci["institutions"]:
        t = inst["type"] if inst["type"] in INST_TYPE_META else "other"
        type_agg[t]["count"] += 1
        type_agg[t]["works"] += inst["works"]
        type_agg[t]["citations"] += inst["citations"]
        if len(projected_insts) < 100:
            x, y = proj(inst["lon"], inst["lat"])
            cell = nearest_land(grid, owner, x, y)
            projected_insts.append({
                "id": inst["id"], "name": inst["name"], "type": t, "city": inst["city"],
                "muni": inst["muni"], "geoid": geoid_of(inst["muni"]), "state": inst["state"],
                "x": round(x, 2), "y": round(y, 2), "cell": cell,
                "works": inst["works"], "citations": inst["citations"],
                "h_index": inst["h_index"], "citedness_2yr": inst["citedness_2yr"],
            })

    type_summary = [
        {"type": t, "label": INST_TYPE_META[t][0], "color": INST_TYPE_META[t][1], "count": d["count"], "works": d["works"], "citations": d["citations"]}
        for t, d in sorted(type_agg.items(), key=lambda kv: -kv[1]["works"])
    ]

    tot_field_works = sum(f["works"] for f in sci["top_fields"]) or 1
    top_fields = [{**f, "share": round(f["works"] / tot_field_works, 4)} for f in sci["top_fields"][:12]]
    top_inst = projected_insts[0] if projected_insts else {}

    science_doc = {
        "vintage": "OpenAlex Singapore (2015–2025) & SingStat GHS 2025 (C020135)",
        "national": {
            "total_institutions": nat_sci["total_institutions"],
            "mapped_institutions": nat_sci["mapped_institutions"],
            "works_2024": nat_sci["works_2024"],
            "works_2025": nat_sci["works_2025"],
            "works_annual_avg": nat_sci["works_annual_avg"],
            "works_per_1k_yr": round(1000.0 * nat_sci["works_annual_avg"] / sg_tot_pop, 2) if sg_tot_pop else None,
            "top200_works": nat_sci["top200_works"],
            "top200_citations": nat_sci["top200_citations"],
            "uni_graduates": tot_uni,
            "uni_share_pct": round(100.0 * tot_uni / tot_edu, 1),
            "top_inst_name": top_inst.get("name"),
            "top_inst_works": top_inst.get("works"),
            "top_inst_citations": top_inst.get("citations"),
            "top_inst_h": top_inst.get("h_index"),
        },
        "types": type_summary,
        "by_year": sci["by_year"],
        "top_fields": top_fields,
        "institutions": projected_insts,
    }
    write_web("science.json", science_doc)

    # =========================================================================
    # 2. society.json (SPF Crime by NPC + HDB/COE/Hawker/Port/Changi/Religion Facts)
    # =========================================================================
    cr = sn["crime"]
    cr_nat = cr["national"]
    trend = cr["trend"]
    t_first = trend[0] if trend else {}
    t_last = trend[-1] if trend else {}

    tot_off = cr_nat.get("total", 0) or 1
    crime_categories = [
        {"key": "outrage_modesty", "label": "Outrage of modesty", "count": cr_nat.get("outrage_modesty", 0), "color": "#e07655"},
        {"key": "housebreaking", "label": "Housebreaking & theft", "count": cr_nat.get("housebreaking", 0), "color": "#c95b7a"},
        {"key": "vehicle_theft", "label": "Motor vehicle theft", "count": cr_nat.get("vehicle_theft", 0), "color": "#4a86d6"},
        {"key": "robbery", "label": "Robbery", "count": cr_nat.get("robbery", 0), "color": "#d64848"},
        {"key": "snatch_theft", "label": "Snatch theft", "count": cr_nat.get("snatch_theft", 0), "color": "#d98a2b"},
    ]
    for cat in crime_categories:
        cat["share"] = round(cat["count"] / tot_off, 4)

    crime_national = {
        **cr_nat,
        "year": cr["year"],
        "per_10k_res": round(10000.0 * cr_nat.get("total", 0) / sg_res_pop, 2) if sg_res_pop else None,
        "per_10k_tot": round(10000.0 * cr_nat.get("total", 0) / sg_tot_pop, 2) if sg_tot_pop else None,
        "uml_total": cr["uml_national"],
        "total_chg_10y": _pct_chg(t_first.get("total", 0), t_last.get("total", 0)),
        "housebreaking_chg_10y": _pct_chg(t_first.get("housebreaking", 0), t_last.get("housebreaking", 0)),
        "robbery_chg_10y": _pct_chg(t_first.get("robbery", 0), t_last.get("robbery", 0)),
        "vehicle_chg_10y": _pct_chg(t_first.get("vehicle_theft", 0), t_last.get("vehicle_theft", 0)),
    }

    # Count hawker centres per PA for records & City View strip
    area_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in a["rings"]]) for a in bnd["areas"]]
    area_index = ShapeIndex(area_shapes, cell_km=3.0)
    hc_cnt: Counter[str] = Counter()
    for hc in bnd["hawkers"]:
        idx = area_index.locate(*proj(hc["lon"], hc["lat"]))
        if idx >= 0:
            hc_cnt[pa_codes[idx]] += 1

    # Apportion NPC crime to Planning Areas
    pop_map = {c: sa["pop"].get(c, 0) for c in PLANNING_AREAS}
    pa_crime: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    pa_uml: dict[str, float] = defaultdict(float)
    for npc_name, cdict in cr["by_npc"].items():
        targets = [c for c in cdict.get("pa_codes", []) if c in PLANNING_AREAS]
        if not targets:
            continue
        w_tot = sum(max(1000, pop_map[c]) for c in targets)
        for c in targets:
            sh = max(1000, pop_map[c]) / w_tot
            for k in ("total", "robbery", "housebreaking", "snatch_theft", "vehicle_theft", "outrage_modesty"):
                pa_crime[c][k] += cdict.get(k, 0) * sh
            pa_uml[c] += cr["uml_by_npc"].get(npc_name, 0) * sh

    # Per-PA dictionary for picking exact records & computing City View strips
    m_data = {}
    for code, (rfips, _, disp, lon, lat) in PLANNING_AREAS.items():
        pop = pop_map[code]
        pc = pa_crime.get(code)
        hdb_d = hdb["by_area"].get(code) or {}
        m_data[code] = {
            "code": code, "name": disp, "state": REGION_BY_FIPS[rfips]["abbr"], "pop": pop,
            "crime_rate": round(10000.0 * pc["total"] / pop, 2) if (pc and pop >= 3000) else None,
            "outrage_modesty": round(10000.0 * pc["outrage_modesty"] / pop, 2) if (pc and pop >= 3000) else None,
            "housebreaking": round(10000.0 * pc["housebreaking"] / pop, 2) if (pc and pop >= 3000) else None,
            "loanshark_rate": round(10000.0 * pa_uml.get(code, 0) / pop, 2) if (code in pa_uml and pop >= 3000) else None,
            "hdb_price": hdb_d.get("median_price"),
            "hdb_million": hdb_d.get("million_dollar"),
            "hh_income": (sa["hh_income"].get(code) or {}).get("median_annual"),
            "transit_share": (sa["transport_mode"].get(code) or {}).get("transit_share"),
            "car_share": (sa["transport_mode"].get(code) or {}).get("car_share"),
            "commute_mins": (sa["commute_time"].get(code) or {}).get("mean_mins"),
            "homeownership": (sa["tenancy"].get(code) or {}).get("owner_share"),
            "uni_share": (sa["education"].get(code) or {}).get("uni_share"),
            "median_age": (sa["ages"].get(code) or {}).get("median"),
            "hawkers": int(hc_cnt.get(code, 0)),
            "sci_works": (sci["by_muni"].get(code) or {}).get("works", 0),
        }

    def _pick(key: str, highest: bool = True, min_pop: int = 10000):
        cands = [m for m in m_data.values() if m[key] is not None and m["pop"] >= min_pop]
        return max(cands, key=lambda m: m[key]) if highest else min(cands, key=lambda m: m[key])

    safest_pa = _pick("crime_rate", False, 30000)
    top_hdb_mil = _pick("hdb_million", True, 5000)
    top_hdb_price = _pick("hdb_price", True, 5000)
    top_income = _pick("hh_income", True, 10000)
    top_transit = _pick("transit_share", True, 30000)
    top_car = _pick("car_share", True, 10000)
    youngest_pa = _pick("median_age", False, 20000)
    oldest_pa = _pick("median_age", True, 10000)
    top_hawker = _pick("hawkers", True, 5000)
    top_commute = _pick("commute_mins", True, 30000)
    short_commute = _pick("commute_mins", False, 10000)

    def _fact(fid, tag, title, stat, detail, source, lens, pa_code=None, state_abbr=None):
        f = {"id": fid, "tag": tag, "title": title, "stat": stat, "detail": detail, "source": source, "lens": lens}
        if pa_code and pa_code in PLANNING_AREAS:
            x, y, cell = _pa_pt(pa_code)
            rfips = PLANNING_AREAS[pa_code][0]
            f.update({
                "geoid": geoid_of(pa_code), "muni": PLANNING_AREAS[pa_code][2],
                "city_id": city_id_of(pa_code), "state": rfips,
                "state_abbr": REGION_BY_FIPS[rfips]["abbr"], "x": x, "y": y, "cell": cell,
            })
        elif state_abbr:
            f["state_abbr"] = state_abbr
        return f

    coe_a = sn["coe"]["cat_a"]
    coe_1st = sn["coe"].get("cat_a_1st") or coe_a
    coe_2nd = sn["coe"].get("cat_a_2nd") or coe_a
    hdb_nat = hdb["national"]
    changi = sn["changi"]
    port = sn["port"]
    clim = sn["climate"]
    rel_tot = sa["religion"].get("TOTAL") or {}
    rel_n = rel_tot.get("total") or 1
    ntu = next((x for x in sci["institutions"] if "nanyang technological" in x["name"].lower()), None)

    facts = [
        _fact(
            "coe_permit", "Transport", f"S${coe_a:,} just for the car permit!",
            f"S${coe_a:,} COE (Cat A)",
            f"In {sn['coe']['month']}, a 10-year Cat A (≤1600cc) Certificate of Entitlement hit S${coe_1st:,} (1st bid) / S${coe_2nd:,} (2nd bid; PQP S${coe_a:,}) — before buying the car itself! Only {sn['vehicles']['private_cars']:,} private cars serve {sg_tot_pop/1e6:.2f}M people.",
            "SingStat M651121 & M650391", "car_share", pa_code=top_car["code"],
        ),
        _fact(
            "million_hdb", "Public housing", f"{hdb_nat['million_dollar_12m']:,} million-dollar HDB flats",
            f"Top: S${hdb_nat['top_sale']['price']/1e6:.2f}M",
            f"Over the past 12 months, {hdb_nat['million_dollar_12m']:,} public HDB resale flats sold for S$1M+, peaking at S${hdb_nat['top_sale']['price']:,} in {hdb_nat['top_sale']['town']}. {top_hdb_mil['name']} led with {top_hdb_mil['hdb_million']:,} S$1M+ deals.",
            "HDB Resale Register 2025–2026", "hdb_million", pa_code=top_hdb_mil["code"],
        ),
        _fact(
            "world_port", "Maritime", "World's busiest transshipment port",
            f"{port['containers_kteu']/1e3:.1f}M TEUs / yr",
            f"Port of Singapore handled {port['cargo_tonnes']/1e6:.1f}M tonnes of cargo, {port['containers_kteu']/1e3:.1f}M containers (TEUs) and {port['bunker_kt']/1e3:.1f}M tonnes of marine bunkers in {port['year']} — with {port['ships_registered']:,} SG-flagged vessels.",
            f"SingStat M650381 ({port['year']})", "developed", pa_code="153",
        ),
        _fact(
            "changi_pax", "Aviation", f"Changi: {changi['passengers']/1e6:.1f}M passengers!",
            f"{changi['passengers']/1e6:.1f}M pax / yr",
            f"Changi Airport handled {changi['passengers']:,} passengers (>11× Singapore's total population!) and {changi['cargo_tonnes']/1e6:.2f}M tonnes of air freight across {changi['aircraft']:,} flights in {changi['year']}.",
            f"SingStat M650601 ({changi['year']})", "developed", pa_code="126",
        ),
        _fact(
            "ultra_safe", "Crime & safety", f"Safest major town: {safest_pa['name']}",
            f"{safest_pa['crime_rate']:.1f} / 10,000",
            f"Across all 6.2M people, SPF recorded just {cr_nat.get('robbery',0)} robberies, {cr_nat.get('snatch_theft',0)} snatch thefts and {cr_nat.get('housebreaking',0)} housebreakings in {cr['year']} (down {abs(crime_national['housebreaking_chg_10y']*100):.0f}% in 10 yrs!).",
            f"SingStat M890931 ({cr['year']})", "crime_rate", pa_code=safest_pa["code"],
        ),
        _fact(
            "science_titan", "Science", "Asia's research-per-capita powerhouse",
            f"{science_doc['national']['works_per_1k_yr']:.1f} papers / 1K / yr",
            f"Singapore produced {nat_sci['works_2025']:,} scholarly works in 2025 across {nat_sci['total_institutions']} OpenAlex institutions: NUS alone holds {top_inst.get('citations',0)/1e6:.1f}M citations (h={top_inst.get('h_index',0)})"
            + (f", and NTU holds {ntu['citations']/1e6:.1f}M (h={ntu['h_index']})." if ntu else "."),
            "OpenAlex 2015–2025", "sci_output", pa_code="115",
        ),
        _fact(
            "hawker_unesco", "UNESCO Culture", f"{len(bnd['hawkers'])} public NEA hawker centres",
            f"Most: {top_hawker['name']} ({top_hawker['hawkers']})",
            f"Inscribed on UNESCO's Intangible Cultural Heritage list, Singapore's {len(bnd['hawkers'])} NEA hawker centres serve affordable meals across every town — led by {top_hawker['name']} ({top_hawker['hawkers']} centres).",
            "NEA / data.gov.sg", "hawker_centres", pa_code=top_hawker["code"],
        ),
        _fact(
            "tfr_longevity", "Demographics", f"0.87 fertility vs {sn['life_exp']['total']:.1f}-yr life",
            f"TFR {sn['fertility']['tfr']} · {sn['life_exp']['total']} yrs",
            f"Singapore combines one of Earth's longest life expectancies ({sn['life_exp']['total']} yrs; women {sn['life_exp']['female']}!) with a record-low Total Fertility Rate of {sn['fertility']['tfr']}. Youngest town: {youngest_pa['name']} ({youngest_pa['median_age']} yrs) vs {oldest_pa['name']} ({oldest_pa['median_age']} yrs).",
            "SingStat M810091 & M810501", "age", pa_code=youngest_pa["code"],
        ),
        _fact(
            "mrt_nation", "Transit", f"MRT & bus champion: {top_transit['name']}",
            f"{top_transit['transit_share']*100:.1f}% public transit",
            f"{top_transit['transit_share']*100:.1f}% of {top_transit['name']} workers commute by MRT/LRT or bus (vs {top_car['car_share']*100:.1f}% driving cars in {top_car['name']}). Mean commute spans {short_commute['commute_mins']:.0f} min ({short_commute['name']}) to {top_commute['commute_mins']:.0f} min ({top_commute['name']}).",
            "SingStat C020139 & C020140", "transit_share", pa_code=top_transit["code"],
        ),
        _fact(
            "multi_faith", "Society", "6 major world faiths side by side",
            f"{100*rel_tot.get('buddhism',0)/rel_n:.0f}% Bud · {100*rel_tot.get('no_religion',0)/rel_n:.0f}% None",
            f"Among residents 15+, {100*rel_tot.get('buddhism',0)/rel_n:.1f}% identify as Buddhist, {100*rel_tot.get('no_religion',0)/rel_n:.1f}% No Religion, {100*rel_tot.get('christianity',0)/rel_n:.1f}% Christian, {100*rel_tot.get('islam',0)/rel_n:.1f}% Muslim, {100*rel_tot.get('taoism',0)/rel_n:.1f}% Taoist and {100*rel_tot.get('hinduism',0)/rel_n:.1f}% Hindu.",
            "SingStat C020134 (GHS 2025)", "faith_tradition", pa_code="116",
        ),
        _fact(
            "bukit_timah_rich", "Prosperity", f"Top household income: {top_income['name']}",
            f"S${top_income['hh_income']/1000:.0f}K / yr",
            f"Median household income in {top_income['name']} reaches S${top_income['hh_income']:,}/yr (with {top_income['uni_share']*100:.0f}% university grads), while nationwide homeownership stands at {(sa['tenancy'].get('TOTAL') or {}).get('owner_share',0.88)*100:.1f}%.",
            "SingStat C020145 & C020142", "income", pa_code=top_income["code"],
        ),
        _fact(
            "equatorial_rain", "Climate", f"{clim['rainfall_mm']:.0f} mm rain & {clim['rainy_days']} rainy days",
            f"{clim['mean_min_c']:.1f}°C – {clim['mean_max_c']:.1f}°C",
            f"Just 1.35° north of the equator, Singapore logged {clim['rainfall_mm']:.0f} mm of rain across {clim['rainy_days']} rainy days in {clim['year']} (peak day: {clim['max_daily_rain_mm']:.0f} mm) and {clim['humidity_pct']:.0f}% humidity — while powering {sn['energy']['consumption_gwh']/1000:.1f} TWh of electricity.",
            f"SingStat M890191 ({clim['year']})", "disasters", pa_code="143",
        ),
    ]

    # Breakdown of Singapore's unique indicators (used by the redesigned Society Advisor panel!)
    highlights = {
        "coe": sn["coe"],
        "hdb": {"national": hdb_nat, "yearly": hdb["yearly"]},
        "port": port,
        "changi": changi,
        "fertility": sn["fertility"],
        "life_exp": sn["life_exp"],
        "climate": clim,
        "vehicles": sn["vehicles"],
        "hawkers_total": len(bnd["hawkers"]),
        "parks_total": len(bnd["parks"]),
        "population_breakdown": sn["population"],
        "religion_national": [
            {"key": k, "label": lbl, "count": rel_tot.get(k, 0), "share": round(rel_tot.get(k, 0) / rel_n, 4), "color": col}
            for k, lbl, col in [
                ("buddhism", "Buddhism", "#e0a938"),
                ("no_religion", "No religion", "#7b8a99"),
                ("christianity", "Christianity", "#4f86c6"),
                ("islam", "Islam", "#3d9c73"),
                ("taoism", "Taoism", "#c95b5b"),
                ("hinduism", "Hinduism", "#d97a29"),
            ]
        ],
    }

    # Per-town local facts & safety strip for City View
    by_city = {}
    metrics_wavg = ["crime_rate", "outrage_modesty", "housebreaking", "loanshark_rate", "hdb_price", "transit_share", "car_share", "commute_mins", "homeownership", "uni_share"]
    for cdef in build_city_definitions():
        codes = cdef["codes"]
        row = {}
        for k in metrics_wavg:
            num = den = 0.0
            for mc in codes:
                mv, mp = m_data[mc][k], max(1, m_data[mc]["pop"])
                if mv is not None:
                    num += mv * mp
                    den += mp
            row[k] = round(num / den, 4 if k in ("transit_share", "car_share", "homeownership", "uni_share") else 2) if den > 0 else None
        row["hawkers"] = sum(m_data[mc]["hawkers"] for mc in codes)
        row["hdb_million"] = sum((m_data[mc]["hdb_million"] or 0) for mc in codes)
        row["sci_works"] = sum(m_data[mc]["sci_works"] for mc in codes)
        by_city[cdef["id"]] = row

    nat_strip = {
        "crime_rate": crime_national["per_10k_res"],
        "hdb_price": hdb_nat["median_price"],
        "transit_share": (sa["transport_mode"].get("TOTAL") or {}).get("transit_share"),
        "car_share": (sa["transport_mode"].get("TOTAL") or {}).get("car_share"),
        "commute_mins": (sa["commute_time"].get("TOTAL") or {}).get("mean_mins"),
        "homeownership": (sa["tenancy"].get("TOTAL") or {}).get("owner_share"),
        "uni_share": (sa["education"].get("TOTAL") or {}).get("uni_share"),
        "hawkers": len(bnd["hawkers"]),
        "hdb_million": hdb_nat["million_dollar_12m"],
        "coe_cat_a": coe_a,
    }

    write_web("society.json", {
        "vintage": "SingStat 2025–2026 (M890931, M890941, M651121, M650601, M650381, C020134–C020145) · HDB · NEA · OpenAlex",
        "crime": {"year": cr["year"], "national": crime_national, "categories": crime_categories, "trend": trend},
        "highlights": highlights,
        "facts": facts,
        "national": nat_strip,
        "by_city": by_city,
    })
    print(f"    science.json ({len(projected_insts)} SG institutions, {len(top_fields)} fields) · society.json ({len(facts)} facts, {len(by_city)} towns)")
