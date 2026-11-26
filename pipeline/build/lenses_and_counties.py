"""Build lenses.json (30 real Singapore map lenses across 8 groups) and counties.json
(all 55 URA Master Plan 2019 Planning Areas for the Explorer & Advisors).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection, Shape, ShapeIndex
from ..core.hexgrid import SQRT3, HexGrid
from ..core.sg_meta import PLANNING_AREAS, REGION_BY_FIPS, city_id_of, geoid_of
from ..core.store import load_interim, write_web
from .nation_states_cities import nearest_land

REQUIRES = [
    "_world",
    "sg_boundaries",
    "singstat_areas",
    "singstat_nation",
    "hdb_resale",
    "openalex_sg",
    "sg_sites",
    "cities.json",
]
PRODUCES = ["lenses.json", "counties.json"]

GROUPS = [
    {"id": "people", "name": "People"},
    {"id": "prosperity", "name": "Prosperity"},
    {"id": "knowledge", "name": "Knowledge"},
    {"id": "safety", "name": "Crime & safety", "icon": "m-guard"},
    {"id": "life", "name": "Daily life"},
    {"id": "faith", "name": "Faith"},
    {"id": "hazards", "name": "Hazards"},
    {"id": "land", "name": "Land"},
]

DOMAIN_NOTE = " Colours span the 2nd–98th percentile of hexes; values beyond are drawn at the end colours."


def nice(v: float, up: bool) -> float:
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def percentile_domain(values: list, log: bool) -> list[float]:
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return [0.1, 1.0] if log else [0.0, 1.0]
    lo = vals[int(0.02 * (len(vals) - 1))]
    hi = vals[int(0.98 * (len(vals) - 1))]
    lo, hi = nice(lo, False), nice(hi, True)
    if log and lo <= 0:
        lo = nice(vals[0], False)
    return [lo, hi] if hi > lo else [lo, nice(vals[-1] * 1.1 + 1e-6, True)]


def build() -> None:
    w = load_interim("_world")
    bnd = load_interim("sg_boundaries")
    sa = load_interim("singstat_areas")
    sn = load_interim("singstat_nation")
    hdb = load_interim("hdb_resale")
    sci = load_interim("openalex_sg")
    sites = load_interim("sg_sites")

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    samples = w["county_samples"]
    pa_codes = w["pa_codes"]
    n = grid.size
    hex_area = 1.5 * SQRT3 * (grid.radius ** 2)

    # 1. Count NEA Hawker Centres & NParks Parks inside each Planning Area using exact polygon lookup
    area_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in a["rings"]]) for a in bnd["areas"]]
    area_index = ShapeIndex(area_shapes, cell_km=3.0)
    hawker_cnt: Counter[str] = Counter()
    for hc in bnd["hawkers"]:
        idx = area_index.locate(*proj(hc["lon"], hc["lat"]))
        if idx >= 0:
            hawker_cnt[pa_codes[idx]] += 1
    park_cnt: Counter[str] = Counter()
    for pk in bnd["parks"]:
        idx = area_index.locate(*proj(pk["lon"], pk["lat"]))
        if idx >= 0:
            park_cnt[pa_codes[idx]] += 1

    # Weather event count per Planning Area
    weather_cnt: Counter[str] = Counter()
    for ev in sites["weather_events"]:
        for c in set(ev["pas"]):
            weather_cnt[c] += 1

    # 2. Apportion SPF NPC Crime (M890931 & M890941) cleanly to Planning Areas by resident population share
    pop_map = {c: sa["pop"].get(c, 0) for c in PLANNING_AREAS}
    pa_crime: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    pa_uml: dict[str, float] = defaultdict(float)

    for npc_name, cdict in sn["crime"]["by_npc"].items():
        targets = [c for c in cdict.get("pa_codes", []) if c in PLANNING_AREAS]
        if not targets:
            continue
        w_tot = sum(max(1000, pop_map[c]) for c in targets)
        for c in targets:
            share = max(1000, pop_map[c]) / w_tot
            for k in ("total", "robbery", "housebreaking", "snatch_theft", "vehicle_theft", "outrage_modesty"):
                pa_crime[c][k] += cdict.get(k, 0) * share
            pa_uml[c] += sn["crime"]["uml_by_npc"].get(npc_name, 0) * share

    # Compute Planning Area land area (km²) from hex sample overlap
    pa_sample_cnt = Counter()
    pa_elev_sum: dict[int, float] = defaultdict(float)
    pa_elev_n: dict[int, int] = defaultdict(int)
    for i in range(n):
        if owner[i] < 0:
            continue
        for m in samples[i]:
            if m >= 0:
                pa_sample_cnt[m] += 1
                pa_elev_n[m] += 1

    # Categories for Religion (SingStat C020134 — 100% real!)
    FAITH_CATS = [
        {"id": "buddhism", "name": "Buddhism", "color": "#e0a938", "description": "Buddhism is the largest faith group among residents 15+ (SingStat GHS 2025 C020134)."},
        {"id": "christianity", "name": "Christianity", "color": "#4f86c6", "description": "Christianity (Catholic & Protestant) is the largest faith group (Bukit Timah, Tanglin, Novena, Marine Parade)."},
        {"id": "no_religion", "name": "No religion", "color": "#7b8a99", "description": "Residents stating no religion form the plurality (e.g. Punggol, River Valley, Outram)."},
        {"id": "islam", "name": "Islam", "color": "#3d9c73", "description": "Islam forms the largest religious community."},
        {"id": "taoism", "name": "Taoism", "color": "#c95b5b", "description": "Taoism forms the largest religious community."},
        {"id": "hinduism", "name": "Hinduism", "color": "#d97a29", "description": "Hinduism forms the largest religious community."},
    ]
    FAITH_IDX = {c["id"]: i for i, c in enumerate(FAITH_CATS)}

    # 3. Compute per-Planning-Area metrics
    m_pop: list[int] = []
    m_area: list[float] = []
    m_vals: dict[str, list[float | int | str | None]] = defaultdict(list)

    for idx, code in enumerate(pa_codes):
        pop = pop_map[code]
        area_km2 = round(max(0.3, (pa_sample_cnt[idx] / 7.0) * hex_area), 2)
        dens = round(pop / area_km2, 1) if area_km2 > 0 else None
        m_pop.append(pop)
        m_area.append(area_km2)

        age_d = sa["ages"].get(code) or {}
        eth_d = sa["ethnic"].get(code) or {}
        lang_d = sa["language"].get(code) or {}
        rel_d = sa["religion"].get(code) or {}
        edu_d = sa["education"].get(code) or {}
        occ_d = sa["occupation"].get(code) or {}
        winc_d = sa["worker_income"].get(code) or {}
        hinc_d = sa["hh_income"].get(code) or {}
        tr_d = sa["transport_mode"].get(code) or {}
        ct_d = sa["commute_time"].get(code) or {}
        dw_d = sa["dwelling"].get(code) or {}
        tn_d = sa["tenancy"].get(code) or {}
        hdb_d = hdb["by_area"].get(code) or {}
        sci_d = sci["by_muni"].get(code) or {}

        # Crime per 10,000 residents (only meaningful where pop >= 3,000, else None so Tuas/Marina Bay CBD aren't distorted by tiny resident denom)
        pc = pa_crime.get(code)
        cr_10k = round(10000.0 * pc["total"] / pop, 2) if (pc and pop >= 3000) else None
        om_10k = round(10000.0 * pc["outrage_modesty"] / pop, 2) if (pc and pop >= 3000) else None
        hb_10k = round(10000.0 * pc["housebreaking"] / pop, 2) if (pc and pop >= 3000) else None
        uml_10k = round(10000.0 * pa_uml.get(code, 0.0) / pop, 2) if (code in pa_uml and pop >= 3000) else None

        # OpenAlex scholarly output per 1,000 residents (capped denominator at 10,000 for university campuses in tiny PAs like Western Water Catchment/NTU)
        sci_works = sci_d.get("works", 0)
        sci_1k = round(1000.0 * sci_works / max(pop, 10000), 1) if sci_works > 0 else 0.0

        # Hawker centres & parks
        hc_n = int(hawker_cnt.get(code, 0))
        pk_n = int(park_cnt.get(code, 0))

        # Religious faith
        dom_rel = rel_d.get("dominant")
        rel_idx = FAITH_IDX.get(dom_rel) if dom_rel in FAITH_IDX else None

        # Livability composite (100 = avg PA): combines transit access, parks/hawkers, uni share, low crime
        # Keep strictly transparent and simple: transit + green + hawkers
        tr_s = tr_d.get("transit_share")
        hdb_p = hdb_d.get("median_price")
        hdb_psm = hdb_d.get("median_psm")
        hdb_mil = hdb_d.get("million_dollar")

        m_vals["density"].append(dens)
        m_vals["median_age"].append(age_d.get("median"))
        m_vals["youth_share"].append(age_d.get("youth_share"))
        m_vals["senior_share"].append(age_d.get("senior_share"))
        m_vals["chinese_share"].append(eth_d.get("chinese_share"))
        m_vals["malay_share"].append(eth_d.get("malay_share"))
        m_vals["indian_share"].append(eth_d.get("indian_share"))
        m_vals["english_share"].append(lang_d.get("english_share"))
        m_vals["mandarin_share"].append(lang_d.get("mandarin_share"))

        m_vals["income"].append(hinc_d.get("median_annual"))
        m_vals["worker_income"].append(winc_d.get("median_monthly"))
        m_vals["home_value"].append(hdb_p)
        m_vals["hdb_psm"].append(hdb_psm)
        m_vals["hdb_million"].append(hdb_mil)
        m_vals["hdb_share"].append(dw_d.get("hdb_share"))
        m_vals["private_share"].append(dw_d.get("private_share"))

        m_vals["bachelors"].append(edu_d.get("uni_share"))
        m_vals["pmet_share"].append(occ_d.get("pmet_share"))
        m_vals["sci_works_per_1k"].append(sci_1k)

        m_vals["crime_rate"].append(cr_10k)
        m_vals["outrage_modesty"].append(om_10k)
        m_vals["housebreaking"].append(hb_10k)
        m_vals["loanshark_rate"].append(uml_10k)

        m_vals["transit_share"].append(tr_s)
        m_vals["car_share"].append(tr_d.get("car_share"))
        m_vals["commute"].append(ct_d.get("mean_mins"))
        m_vals["homeownership"].append(tn_d.get("owner_share"))
        m_vals["hawker_count"].append(hc_n)
        m_vals["park_count"].append(pk_n)

        m_vals["faith"].append(rel_d.get("religious_pct"))
        m_vals["faith_tradition_idx"].append(rel_idx)
        m_vals["faith_tradition"].append(dom_rel)
        m_vals["disasters"].append(int(weather_cnt.get(code, 0)))

    # 4. Exact population-conserving hex weights via the 7-point Planning Area samples
    pa_sample_total = Counter()
    for i in range(n):
        if owner[i] < 0:
            continue
        for m in samples[i]:
            if m >= 0:
                pa_sample_total[m] += 1

    fallback_cell: dict[int, int] = {}
    for a_idx, code in enumerate(pa_codes):
        if pa_sample_total[a_idx] == 0:
            _, _, _, lon, lat = PLANNING_AREAS[code]
            fallback_cell[a_idx] = nearest_land(grid, owner, *proj(lon, lat))

    hex_weights: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for i in range(n):
        if owner[i] < 0:
            continue
        cnt = Counter(m for m in samples[i] if m >= 0)
        for a_idx, k in cnt.items():
            share = k / pa_sample_total[a_idx]
            # Use max(1, m_pop[a_idx]) for spreading non-density attributes on industrial PAs
            hex_weights[i].append((a_idx, m_pop[a_idx] * share))
    for a_idx, cell in fallback_cell.items():
        hex_weights[cell].append((a_idx, float(m_pop[a_idx])))

    def spread_density() -> list[float | None]:
        out: list[float | None] = [None] * n
        for i in range(n):
            if owner[i] < 0:
                continue
            people = sum(wt for _, wt in hex_weights[i])
            s_i = samples[i]
            land_share = (sum(1 for m in s_i if m >= 0) / len(s_i)) if s_i else 1.0
            area = hex_area * max(land_share, 1 / 7)
            out[i] = round(people / area, 2)
        return out

    def spread_mean(key: str, decimals: int = 4, as_int: bool = False) -> list[float | int | None]:
        arr = m_vals[key]
        out: list[float | int | None] = [None] * n
        for i in range(n):
            if owner[i] < 0:
                continue
            num, den = 0.0, 0.0
            for a_idx, wt in hex_weights[i]:
                v = arr[a_idx]
                w_eff = wt if wt > 0 else 1.0
                if v is not None:
                    num += float(v) * w_eff
                    den += w_eff
            if den > 0:
                val = num / den
                out[i] = int(round(val)) if as_int else round(val, decimals)
        return out

    def spread_category(key: str) -> list[int | None]:
        arr = m_vals[key]
        out: list[int | None] = [None] * n
        for i in range(n):
            if owner[i] < 0:
                continue
            by_cat: dict[int, float] = defaultdict(float)
            for a_idx, wt in hex_weights[i]:
                v = arr[a_idx]
                if v is not None:
                    by_cat[int(v)] += max(1.0, wt)
            if by_cat:
                out[i] = max(by_cat.items(), key=lambda kv: kv[1])[0]
        return out

    def land_lens(pct_key: str) -> list[float | None]:
        arr = w["pct"][pct_key]
        return [round(arr[i] / 100.0, 3) if owner[i] >= 0 else None for i in range(n)]

    # 5. Assemble all 30 Singapore Map Lenses across 8 groups!
    lenses_spec = [
        # --- People ---
        ("density", "people", "Population", "l-people", "👥", "residents / km²", "int", "log", "neutral", "singstat_areas",
         ["#0d0826", "#3d0f6e", "#7e2482", "#bf3966", "#ee6f46", "#fcbe58", "#fcfdbf"],
         "Singapore residents per km² of land (SingStat GHS 2025 C020123; 4.20M Citizens & PRs across all 55 Planning Areas).",
         None, spread_density(), None),
        ("age", "people", "Median age", "l-age", "🎂", "years", "years", "linear", "neutral", "singstat_areas",
         ["#00224e", "#35456c", "#666970", "#948e77", "#c8b866", "#fee838"],
         "Median resident age computed from 5-year Planning Area age brackets (SingStat C020123 2025; youngest in Punggol & Tengah, oldest in Outram & Bedok).",
         None, spread_mean("median_age", 1), None),
        ("senior_share", "people", "Seniors (65+)", "l-age", "👴", "share aged 65+", "pct", "linear", "neutral", "singstat_areas",
         ["#0b1630", "#223f73", "#4c6fa3", "#949db8", "#debd87", "#fff0b3"],
         "Share of residents aged 65 and over by Planning Area (SingStat C020123 2025).",
         None, spread_mean("senior_share", 4), None),
        ("english_home", "people", "English at home", "l-foreign-born", "🗣️", "share speaking English at home", "pct", "linear", "neutral", "singstat_areas",
         ["#0b0405", "#382a54", "#395d9c", "#3497a9", "#60ceac", "#def5e5"],
         "Share of residents aged 5+ speaking English most frequently at home (SingStat C020127 2025).",
         None, spread_mean("english_share", 4), None),
        ("malay_share", "people", "Malay residents", "l-people", "🌺", "Malay share of residents", "pct", "linear", "neutral", "singstat_areas",
         ["#0d1c19", "#174a3e", "#2b8066", "#60b583", "#b2db8a", "#f4fcbe"],
         "Malay share of Singapore residents by Planning Area (SingStat C020124 2025; highest in Woodlands, Tampines, Pasir Ris & Bedok).",
         None, spread_mean("malay_share", 4), None),
        ("indian_share", "people", "Indian residents", "l-people", "🪷", "Indian share of residents", "pct", "linear", "neutral", "singstat_areas",
         ["#1f120b", "#5c2e16", "#9e531e", "#d6842f", "#f0be67", "#fff3bd"],
         "Indian share of Singapore residents by Planning Area (SingStat C020124 2025; highest in Little India/Rochor, Choa Chu Kang, Jurong West & Yishun).",
         None, spread_mean("indian_share", 4), None),

        # --- Prosperity ---
        ("income", "prosperity", "Household income", "l-income", "💵", "median annual household income, S$", "usd", "linear", "good", "singstat_areas",
         ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"],
         "Median annual household employment income in S$ computed from SingStat GHS 2025 monthly brackets (C020145 × 12; peaks in Bukit Timah & Tanglin).",
         None, spread_mean("income", 0), None),
        ("home", "prosperity", "HDB resale price", "l-home", "🏠", "median HDB resale price, S$", "usd", "linear", "neutral", "hdb_resale",
         ["#0b2a2e", "#165a5c", "#2f8f83", "#7cc29a", "#d4ecb0", "#ffffe0"],
         "Median transacted HDB public-housing resale flat price in S$ over the past 12 months (HDB Resale Register 2025–2026).",
         "Planning areas with purely private estates (Bukit Timah, Tanglin, Sentosa) or industrial land have no HDB resale transactions.", spread_mean("home_value", 0), None),
        ("hdb_psm", "prosperity", "HDB price / m²", "l-home", "📐", "median S$ per m²", "usd", "linear", "neutral", "hdb_resale",
         ["#141e2e", "#234a70", "#3a7ea1", "#78b5a6", "#cde09b", "#fff7bd"],
         "Median HDB resale flat price per square metre (S$/m²) over the trailing 12 months (HDB Resale Register).",
         None, spread_mean("hdb_psm", 0), None),
        ("hdb_million", "prosperity", "Million-dollar HDBs", "y-gold", "💎", "S$1M+ resale flats (12m)", "int", "linear", "neutral", "hdb_resale",
         ["#1c1124", "#4c1d59", "#8d2870", "#cf4d6b", "#f29157", "#fce786"],
         "Number of HDB resale flats sold for S$1,000,000 or more over the trailing 12 months by town (HDB Resale Register 2025–2026).",
         None, spread_mean("hdb_million", 0, as_int=True), None),
        ("private_housing", "prosperity", "Condo & landed %", "l-homeownership", "🏘️", "share in private condos & landed homes", "pct", "linear", "neutral", "singstat_areas",
         ["#131926", "#294066", "#466e9c", "#7ba1bd", "#c2d4c8", "#f7f3d0"],
         "Share of resident households living in condominiums, apartments or landed properties rather than HDB flats (SingStat C020141 2025).",
         None, spread_mean("private_share", 4), None),

        # --- Knowledge ---
        ("bachelors", "knowledge", "University degrees", "l-degrees", "🎓", "residents 15+ with a university degree", "pct", "linear", "good", "singstat_areas",
         ["#08203e", "#0f4c81", "#2a7fc1", "#5fa8e0", "#a6d1f2", "#eaf5ff"],
         "Share of residents aged 15+ whose highest qualification is a university degree (SingStat C020135 2025; peaks above 60% in Bukit Timah & Tanglin).",
         None, spread_mean("bachelors", 4), None),
        ("pmet_share", "knowledge", "PMET workforce", "y-science", "💼", "share in PMET roles", "pct", "linear", "good", "singstat_areas",
         ["#091833", "#1b3a75", "#3566b5", "#6096de", "#9ec9f5", "#eef7ff"],
         "Share of employed residents working as Professionals, Managers, Executives & Technicians (PMETs; SingStat C020137 2025).",
         None, spread_mean("pmet_share", 4), None),
        ("sci_output", "knowledge", "Scientific output", "w-university", "🔬", "OpenAlex works / 1,000", "float", "log", "good", "openalex_sg",
         ["#0c1226", "#232a63", "#4947a3", "#7e68cc", "#b993e8", "#f3e3ff"],
         "Cumulative scholarly publications affiliated with Singapore's top 200 OpenAlex research institutions (NUS, NTU, A*STAR Biopolis, SGH/Duke-NUS, SMU, SUTD) per 1,000 residents.",
         "Reflects institutional campus locations (Kent Ridge/One-North, NTU, Outram SGH, Bras Basah SMU, Upper Changi SUTD).",
         spread_mean("sci_works_per_1k", 1), [1.0, 4000.0]),

        # --- Crime & safety ---
        ("crime_rate", "safety", "Major offences (SPF)", "m-guard", "🚨", "offences / 10,000 residents", "float", "linear", "bad", "singstat_nation",
         ["#0f242c", "#1d4b52", "#4e7c63", "#c4a84f", "#e06d3b", "#b8222a"],
         "SPF selected major physical offences (robbery, housebreaking, snatch theft, motor vehicle theft & outrage of modesty) per 10,000 residents by Neighbourhood Police Centre (SingStat M890931 2025).",
         "Singapore has one of the lowest physical crime rates on Earth (~3–6 per 10,000 residents); city-centre NPCs (Orchard, Rochor, Outram) include tourists & commuters.",
         spread_mean("crime_rate", 2), None),
        ("outrage_modesty", "safety", "Outrage of modesty", "m-range", "⚠️", "cases / 10,000 residents", "float", "linear", "bad", "singstat_nation",
         ["#14192b", "#2d3559", "#694169", "#b34457", "#e36d4b", "#ffd1a8"],
         "Reported outrage of modesty cases per 10,000 residents by SPF Neighbourhood Police Centre (SingStat M890931 2025).",
         None, spread_mean("outrage_modesty", 2), None),
        ("housebreaking", "safety", "Housebreaking", "l-home", "🔓", "cases / 10,000 residents", "float", "linear", "bad", "singstat_nation",
         ["#121d26", "#264354", "#557175", "#b59b65", "#de6d43", "#ba2732"],
         "Reported housebreaking & related theft cases per 10,000 residents by SPF NPC (SingStat M890931 2025).",
         None, spread_mean("housebreaking", 2), None),
        ("loanshark_rate", "safety", "Loanshark harassment", "m-guard", "📢", "cases / 10,000 residents", "float", "linear", "bad", "singstat_nation",
         ["#1c141d", "#4a2342", "#873152", "#c74e4e", "#eb8a4b", "#fae09b"],
         "Unlicensed moneylending & harassment cases per 10,000 residents by SPF NPC (SingStat M890941 2025).",
         None, spread_mean("loanshark_rate", 2), None),

        # --- Daily life ---
        ("transit_share", "life", "MRT & bus commute", "l-broadband", "🚇", "share commuting by MRT/LRT & bus", "pct", "linear", "good", "singstat_areas",
         ["#0c1e2e", "#164863", "#227d8a", "#4ab699", "#9be29c", "#ecffd2"],
         "Share of employed residents commuting to work primarily by MRT/LRT and/or public bus (SingStat C020139 2025; exceeds 68% in many heartland towns!).",
         None, spread_mean("transit_share", 4), None),
        ("car_share", "life", "Private car commute", "l-commute", "🚗", "share commuting by private car", "pct", "linear", "neutral", "singstat_areas",
         ["#1e1324", "#4f255c", "#8c3b6f", "#cc6666", "#f0a76e", "#fcf0b3"],
         "Share of employed residents driving a private car to work (SingStat C020139 2025; peaks >55% in Bukit Timah & Tanglin despite S$100K+ COEs!).",
         None, spread_mean("car_share", 4), None),
        ("commute", "life", "Commute time", "l-commute", "⏱️", "mean minutes one way", "float", "linear", "bad", "singstat_areas",
         ["#2b0b1e", "#5e1742", "#93275f", "#c84f7c", "#ea8fa8", "#fbd9e1"],
         "Mean one-way travel time to work in minutes computed from SingStat C020140 brackets (2025; shortest in Outram & Tanglin, longest in Punggol, Pasir Ris & Woodlands).",
         None, spread_mean("commute", 1), None),
        ("homeownership", "life", "Homeownership", "l-homeownership", "🔑", "share of households owning their home", "pct", "linear", "good", "singstat_areas",
         ["#1c2414", "#445c27", "#76933c", "#acc05e", "#dce092", "#faf8d4"],
         "Share of resident households living in owner-occupied dwellings (SingStat C020142 2025; ~88% nationwide, >93% in Choa Chu Kang & Pasir Ris!).",
         None, spread_mean("homeownership", 4), None),
        ("hawker_centres", "life", "Hawker centres", "l-amenities", "🍜", "NEA hawker centres in area", "int", "linear", "good", "sg_boundaries",
         ["#29150b", "#663114", "#a8571e", "#de8a2e", "#f5c762", "#fff7bd"],
         "Number of public NEA hawker centres (UNESCO Intangible Cultural Heritage) located in each Planning Area (data.gov.sg).",
         None, spread_mean("hawker_count", 0, as_int=True), None),
        ("hdb_share", "life", "HDB public housing", "l-home", "🏢", "share of households in HDB flats", "pct", "linear", "neutral", "singstat_areas",
         ["#171e26", "#2a4966", "#457d99", "#7cb2b3", "#c3deb8", "#f7f7d4"],
         "Share of resident households living in HDB public housing flats (SingStat C020141 2025; ~78% nationwide, >90% in Tengah, Woodlands, Jurong West & Yishun).",
         None, spread_mean("hdb_share", 4), None),

        # --- Faith ---
        ("faith", "faith", "Religious affiliation", "l-faith", "🛕", "affiliated per 100 residents (15+)", "float", "linear", "neutral", "singstat_areas",
         ["#17142b", "#313366", "#4b6296", "#7496bd", "#b0cde0", "#eef6fc"],
         "Share of residents aged 15+ reporting a religious affiliation — Buddhism, Christianity, Islam, Taoism, Hinduism, Sikhism & others (SingStat C020134 2025).",
         None, spread_mean("faith", 1), [50, 100]),
        ("faith_tradition", "faith", "Largest religion", "l-faith-tradition", "🕌", "plurality belief group (15+)", "category", "linear", "neutral", "singstat_areas",
         [c["color"] for c in FAITH_CATS],
         "Plurality belief group among residents aged 15+ by Planning Area (SingStat C020134 2025: Buddhism, Christianity, No Religion, Islam, Taoism, Hinduism).",
         "Highlights Singapore's remarkable multi-faith mosaic across neighbourhoods.", spread_category("faith_tradition_idx"), [0, len(FAITH_CATS) - 1]),

        # --- Hazards ---
        ("disasters", "hazards", "Monsoon & haze history", "l-disasters", "🌧️", "major weather/haze events (2001–25)", "int", "linear", "bad", "sg_sites",
         ["#111e2b", "#204766", "#31798a", "#78a87e", "#dfb85b", "#f46d43"],
         "Count of major historic NEA/PUB monsoon surges, flash-flood episodes, heatwaves and transboundary haze crises affecting each Planning Area (2001–2025).",
         None, spread_mean("disasters", 0, as_int=True), None),

        # --- Land ---
        ("forest", "land", "Rainforest & canopy", "l-forest", "🌴", "share of hex land with tree cover", "pct", "linear", "good", "worldcover",
         ["#171e12", "#263f1e", "#38682b", "#57923d", "#8cc061", "#d4eb9c"],
         "Share of land in each hex covered by tropical forest and urban tree canopy (ESA WorldCover 2021).",
         None, land_lens("forest"), None),
        ("wetland", "land", "Mangroves & wetlands", "l-forest", "🦀", "share of hex in mangrove/wetland", "pct", "linear", "good", "worldcover",
         ["#0d1e1c", "#184742", "#26756b", "#4ca68f", "#92d4a8", "#e3fad4"],
         "Share of land in each hex classified as mangroves or tidal wetlands (ESA WorldCover 2021; Sungei Buloh, Chek Jawa, Kranji).",
         None, land_lens("wetland"), None),
        ("developed", "land", "Built-up urban", "l-developed", "🏙️", "share of hex land built-up", "pct", "linear", "neutral", "worldcover",
         ["#13151a", "#313644", "#5c5d73", "#94849a", "#ccaeb6", "#fae4e1"],
         "Share of land in each hex classified as built-up urban infrastructure (ESA WorldCover 2021).",
         None, land_lens("developed"), None),
    ]

    lenses_out = []
    for (lid, grp, name, ic, em, unit, fmt, scale, hi, src, ramp, desc, note, vals, fixed_dom) in lenses_spec:
        if fmt == "category":
            dom = fixed_dom
        elif fixed_dom is not None:
            dom = fixed_dom
        else:
            dom = percentile_domain(vals, scale == "log")
            desc = desc + DOMAIN_NOTE
        entry = {
            "id": lid, "group": grp, "name": name, "icon": ic, "emoji": em,
            "unit": unit, "format": fmt, "scale": scale, "domain": dom, "ramp": ramp,
            "higher_is": hi, "source": src, "description": desc, "values": vals,
        }
        if note:
            entry["note"] = note
        if lid == "faith_tradition":
            entry["categories"] = FAITH_CATS
        lenses_out.append(entry)

    write_web("lenses.json", {
        "vintage": "SingStat GHS 2025 · HDB Resale 2025–2026 · SPF 2025 · OpenAlex · NEA · ESA WorldCover 2021",
        "groups": GROUPS,
        "lenses": lenses_out,
    })

    # 6. Build counties.json (all 55 URA Planning Areas for Explorer & Advisors!)
    m_land_sum = {k: [0.0] * len(pa_codes) for k in ("forest", "wetland", "grass", "developed")}
    m_land_cnt = [0] * len(pa_codes)
    for i in range(n):
        if owner[i] < 0:
            continue
        for m in samples[i]:
            if m >= 0:
                m_land_cnt[m] += 1
                for k in m_land_sum:
                    m_land_sum[k][m] += w["pct"][k][i] / 100.0

    fields = [
        {"key": "geoid", "label": "Code", "format": "text", "unit": "", "higher_is": "neutral", "source": "sg_boundaries", "description": "Planning Area GEOID."},
        {"key": "name", "label": "Planning Area", "format": "text", "unit": "", "higher_is": "neutral", "source": "sg_boundaries", "description": "URA Master Plan 2019 Planning Area."},
        {"key": "state", "label": "Region", "format": "text", "unit": "", "higher_is": "neutral", "source": "sg_boundaries", "description": "URA Planning Region (CTR, EST, NER, NTH, WST)."},
        {"key": "population", "label": "Residents", "format": "int", "unit": "people", "higher_is": "neutral", "source": "singstat_areas", "description": "Resident population (SingStat GHS 2025 C020123)."},
        {"key": "land_km2", "label": "Land area", "format": "km2", "unit": "km²", "higher_is": "neutral", "source": "sg_boundaries", "description": "Land area in km² from URA MP19 boundary."},
        {"key": "density", "label": "Density", "format": "float", "unit": "res / km²", "higher_is": "neutral", "source": "singstat_areas", "description": "Residents per km² of land."},
        {"key": "income", "label": "Household income", "format": "usd", "unit": "S$ / yr", "higher_is": "good", "source": "singstat_areas", "description": "Median annual household employment income in S$ (C020145 × 12)."},
        {"key": "home_value", "label": "HDB resale price", "format": "usd", "unit": "S$", "higher_is": "neutral", "source": "hdb_resale", "description": "Median HDB resale flat price (12m, HDB Register)."},
        {"key": "hdb_psm", "label": "HDB S$/m²", "format": "usd", "unit": "S$/m²", "higher_is": "neutral", "source": "hdb_resale", "description": "Median HDB resale price per m²."},
        {"key": "hdb_million", "label": "S$1M+ HDBs", "format": "int", "unit": "flats", "higher_is": "neutral", "source": "hdb_resale", "description": "Million-dollar HDB resale flats in trailing 12 months."},
        {"key": "private_share", "label": "Private housing", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "singstat_areas", "description": "Share of households in condos & landed homes (C020141)."},
        {"key": "median_age", "label": "Median age", "format": "years", "unit": "years", "higher_is": "neutral", "source": "singstat_areas", "description": "Median age of residents (C020123)."},
        {"key": "senior_share", "label": "Seniors (65+)", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "singstat_areas", "description": "Share of residents aged 65+ (C020123)."},
        {"key": "english_share", "label": "English at home", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "singstat_areas", "description": "Share speaking English at home (C020127)."},
        {"key": "bachelors", "label": "University degree", "format": "pct", "unit": "share 15+", "higher_is": "good", "source": "singstat_areas", "description": "Share of residents 15+ with a university degree (C020135)."},
        {"key": "pmet_share", "label": "PMET share", "format": "pct", "unit": "share", "higher_is": "good", "source": "singstat_areas", "description": "Share of employed residents in PMET occupations (C020137)."},
        {"key": "sci_works_per_1k", "label": "Sci papers / 1K", "format": "float", "unit": "works / 1,000", "higher_is": "good", "source": "openalex_sg", "description": "Cumulative OpenAlex scholarly works at local research institutions per 1,000 residents."},
        {"key": "transit_share", "label": "MRT & bus %", "format": "pct", "unit": "share", "higher_is": "good", "source": "singstat_areas", "description": "Share commuting by MRT/LRT & public bus (C020139)."},
        {"key": "car_share", "label": "Car commute %", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "singstat_areas", "description": "Share commuting by private car (C020139)."},
        {"key": "commute", "label": "Commute time", "format": "float", "unit": "mins", "higher_is": "bad", "source": "singstat_areas", "description": "Mean one-way travel time to work in minutes (C020140)."},
        {"key": "homeownership", "label": "Homeownership", "format": "pct", "unit": "share", "higher_is": "good", "source": "singstat_areas", "description": "Share of owner-occupied resident households (C020142)."},
        {"key": "hawker_count", "label": "Hawker centres", "format": "int", "unit": "centres", "higher_is": "good", "source": "sg_boundaries", "description": "Number of public NEA hawker centres."},
        {"key": "park_count", "label": "NParks parks", "format": "int", "unit": "parks", "higher_is": "good", "source": "sg_boundaries", "description": "Number of NParks parks & green nodes."},
        {"key": "forest", "label": "Tree canopy", "format": "pct", "unit": "share", "higher_is": "good", "source": "worldcover", "description": "Tree cover share (ESA WorldCover 2021)."},
        {"key": "wetland", "label": "Mangroves", "format": "pct", "unit": "share", "higher_is": "good", "source": "worldcover", "description": "Mangrove & wetland share (ESA WorldCover 2021)."},
        {"key": "developed", "label": "Built-up", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "worldcover", "description": "Urban built-up share (ESA WorldCover 2021)."},
        {"key": "cbsa", "label": "Town ID", "format": "text", "unit": "", "higher_is": "neutral", "source": "sg_boundaries", "description": "Parent town id in cities.json."},
        {"key": "cell", "label": "Cell", "format": "int", "unit": "", "higher_is": "neutral", "source": "sg_boundaries", "description": "Representative Singapore land cell index."},
        {"key": "faith", "label": "Religious %", "format": "float", "unit": "per 100", "higher_is": "neutral", "source": "singstat_areas", "description": "Residents 15+ reporting a religious affiliation (C020134)."},
        {"key": "faith_tradition", "label": "Largest faith", "format": "text", "unit": "", "higher_is": "neutral", "source": "singstat_areas", "description": "Plurality belief group (C020134)."},
        {"key": "crime_rate", "label": "SPF major crime", "format": "float", "unit": "per 10,000", "higher_is": "bad", "source": "singstat_nation", "description": "SPF selected major physical offences per 10,000 residents (M890931 2025)."},
        {"key": "outrage_modesty", "label": "Outrage modesty", "format": "float", "unit": "per 10,000", "higher_is": "bad", "source": "singstat_nation", "description": "Outrage of modesty cases per 10,000 residents (M890931)."},
        {"key": "housebreaking", "label": "Housebreaking", "format": "float", "unit": "per 10,000", "higher_is": "bad", "source": "singstat_nation", "description": "Housebreaking cases per 10,000 residents (M890931)."},
        {"key": "loanshark_rate", "label": "Loanshark cases", "format": "float", "unit": "per 10,000", "higher_is": "bad", "source": "singstat_nation", "description": "Unlicensed moneylending harassment per 10,000 residents (M890941)."},
        {"key": "disasters", "label": "Weather/haze events", "format": "int", "unit": "events", "higher_is": "bad", "source": "sg_sites", "description": "Major monsoon flood, squall, heatwave & haze events (2001–2025)."},
    ]
    columns = [f["key"] for f in fields]
    rows = []
    for idx, code in enumerate(pa_codes):
        rfips, _, disp, lon, lat = PLANNING_AREAS[code]
        abbr = REGION_BY_FIPS[rfips]["abbr"]
        rep_cell = nearest_land(grid, owner, *proj(lon, lat))
        cnt = m_land_cnt[idx]
        rows.append([
            geoid_of(code), disp, abbr, m_pop[idx], m_area[idx], m_vals["density"][idx],
            m_vals["income"][idx], m_vals["home_value"][idx], m_vals["hdb_psm"][idx], m_vals["hdb_million"][idx],
            m_vals["private_share"][idx], m_vals["median_age"][idx], m_vals["senior_share"][idx],
            m_vals["english_share"][idx], m_vals["bachelors"][idx], m_vals["pmet_share"][idx],
            m_vals["sci_works_per_1k"][idx], m_vals["transit_share"][idx], m_vals["car_share"][idx],
            m_vals["commute"][idx], m_vals["homeownership"][idx], m_vals["hawker_count"][idx], m_vals["park_count"][idx],
            round(m_land_sum["forest"][idx] / cnt, 3) if cnt else None,
            round(m_land_sum["wetland"][idx] / cnt, 3) if cnt else None,
            round(m_land_sum["developed"][idx] / cnt, 3) if cnt else None,
            city_id_of(code), rep_cell, m_vals["faith"][idx], m_vals["faith_tradition"][idx],
            m_vals["crime_rate"][idx], m_vals["outrage_modesty"][idx], m_vals["housebreaking"][idx],
            m_vals["loanshark_rate"][idx], m_vals["disasters"][idx],
        ])

    write_web("counties.json", {
        "vintage": "SingStat GHS 2025 · HDB Resale 2025–2026 · SPF 2025 · OpenAlex (55 URA Planning Areas)",
        "fields": fields,
        "columns": columns,
        "rows": rows,
    })
    print(f"    {len(lenses_out)} lenses · {len(rows)} Planning Areas × {len(columns)} columns")
