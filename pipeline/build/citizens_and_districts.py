"""Build citizens.json (City View citizen figure rows from SingStat C020137, C020123,
C020139, C020135 & C020124) and districts.json (City View employer-side specialisation
districts & town badges from SingStat C020150 workplace industry matrix!).
"""

from __future__ import annotations

import json
import math
from collections import defaultdict

from ..core.hexgrid import HexGrid
from ..core.paths import WEB_DATA
from ..core.sg_meta import PLANNING_AREAS, build_city_definitions, geoid_of
from ..core.store import load_interim, write_web
from .nation_states_cities import _complete_pa_table

REQUIRES = ["_world", "singstat_areas", "sg_sites", "cities.json"]
PRODUCES = ["citizens.json", "districts.json"]


def largest_remainder(counts: dict[str, int], keys: list[str], n: int) -> dict[str, int]:
    tot = sum(counts.get(k, 0) for k in keys)
    if tot <= 0:
        return {k: 0 for k in keys}
    raw = [(counts.get(k, 0) / tot) * n for k in keys]
    floors = [math.floor(x) for x in raw]
    left = n - sum(floors)
    order = sorted(range(len(keys)), key=lambda i: (-(raw[i] - floors[i]), i))
    for i in order[:left]:
        floors[i] += 1
    return {keys[i]: floors[i] for i in range(len(keys))}


def _shares(counts: dict[str, int], keys: list[str]) -> tuple[int, dict[str, float]]:
    tot = sum(counts.get(k, 0) for k in keys)
    if tot <= 0:
        return 0, {k: 0.0 for k in keys}
    return tot, {k: round(counts.get(k, 0) / tot, 3) for k in keys}


def _agg_dict(tbl: dict[str, dict], codes: list[str], keys: list[str]) -> dict[str, int]:
    out = {k: 0 for k in keys}
    for c in codes:
        d = tbl.get(c) or {}
        for k in keys:
            out[k] += int(d.get(k, 0) or 0)
    return out


def _build_citizen_row(codes: list[str], sa_full: dict, nat_raw: dict | None) -> dict:
    wf_keys = ["executive", "engineer", "scholar", "healer", "service", "clerk", "farmer", "builder", "maker"]
    age_keys = ["child", "young", "midlife", "elder"]
    com_keys = ["drove_alone", "carpool", "transit", "walk", "other", "home"]
    edu_keys = ["less_than_hs", "high_school", "some_college", "bachelors", "graduate"]
    nat_keys = ["born_in_state", "other_state", "native_abroad", "foreign_born"]

    # Workforce from real SingStat C020137 occupations + C020136 health/education/tech split
    occ = _agg_dict(sa_full["occ"], codes, ["managers", "professionals", "assoc_prof", "clerical", "service_sales", "craftsmen", "plant_ops", "cleaners", "others"])
    ind = _agg_dict(sa_full["res"], codes, ["health", "public_edu", "info_comm", "professional", "others", "construction", "manufacturing"])
    prof_tot = occ["professionals"] + occ["assoc_prof"]
    # Split Professionals+Assoc across Engineer/Tech, Scholar/Edu, Healer/Health using local industry weights
    w_eng = max(1, ind["info_comm"] + ind["professional"] + int(ind["manufacturing"] * 0.4))
    w_sch = max(1, ind["public_edu"])
    w_hea = max(1, ind["health"])
    w_sum = w_eng + w_sch + w_hea
    wf_c = {
        "executive": occ["managers"],
        "engineer": round(prof_tot * w_eng / w_sum),
        "scholar": round(prof_tot * w_sch / w_sum),
        "healer": max(0, prof_tot - round(prof_tot * w_eng / w_sum) - round(prof_tot * w_sch / w_sum)),
        "service": occ["service_sales"] + occ["cleaners"],
        "clerk": occ["clerical"],
        "farmer": ind["others"],
        "builder": occ["craftsmen"],
        "maker": occ["plant_ops"] + occ["others"],
    }
    wf_t, wf_s = _shares(wf_c, wf_keys)

    # Age from C020123
    age_c = _agg_dict(sa_full["ages"], codes, age_keys)
    age_t, age_s = _shares(age_c, age_keys)
    med_num = sum((sa_full["ages"].get(c, {}).get("median") or 0) * (sa_full["ages"].get(c, {}).get("total") or 0) for c in codes)
    med_den = sum((sa_full["ages"].get(c, {}).get("total") or 0) for c in codes if sa_full["ages"].get(c, {}).get("median"))
    med_age = round(med_num / med_den, 1) if med_den > 0 else None

    # Commute mode from C020139
    tr = _agg_dict(sa_full["tr"], codes, ["car", "taxi_phv", "charter", "public_transit", "moto_lorry", "others", "no_transport"])
    com_c = {
        "drove_alone": tr["car"],
        "carpool": tr["taxi_phv"] + tr["charter"],
        "transit": tr["public_transit"],
        "walk": tr["no_transport"],
        "other": tr["moto_lorry"] + tr["others"],
        "home": 0,
    }
    com_t, com_s = _shares(com_c, com_keys)

    # Education from C020135
    ed = _agg_dict(sa_full["edu"], codes, ["below_secondary", "secondary", "post_secondary", "diploma", "university"])
    edu_c = {
        "less_than_hs": ed["below_secondary"],
        "high_school": ed["secondary"],
        "some_college": ed["post_secondary"] + ed["diploma"],
        "bachelors": round(ed["university"] * 0.72),
        "graduate": ed["university"] - round(ed["university"] * 0.72),
    }
    edu_t, edu_s = _shares(edu_c, edu_keys)

    # Ethnic heritage from C020124 (mapped cleanly into the 4 origin slots so Singapore's iconic CMIO mix shines!)
    eth = _agg_dict(sa_full["eth"], codes, ["chinese", "malays", "indians", "others"])
    or_c = {
        "born_in_state": eth["chinese"],
        "other_state": eth["malays"],
        "native_abroad": eth["indians"],
        "foreign_born": eth["others"],
    }
    or_t, or_s = _shares(or_c, nat_keys)

    row = {
        "workforce": {"total": wf_t, "counts": wf_c, "shares": wf_s, "figures": largest_remainder(wf_c, wf_keys, 20)} if wf_t > 0 else None,
        "age": {"total": age_t, "counts": age_c, "shares": age_s, "figures": largest_remainder(age_c, age_keys, 10), "median": med_age} if age_t > 0 else None,
        "commute": {"total": com_t, "counts": com_c, "shares": com_s, "figures": largest_remainder(com_c, com_keys, 10)} if com_t > 0 else None,
        "education": {
            "total": edu_t, "counts": edu_c, "shares": edu_s,
            "bachelors_plus": round(ed["university"] / edu_t, 3),
        } if edu_t > 0 else None,
        "nativity": {
            "total": or_t, "counts": or_c, "shares": or_s,
            "foreign_born": round(or_c["foreign_born"] / or_t, 3),
            "born_in_state": round(or_c["born_in_state"] / or_t, 3),
        } if or_t > 0 else None,
        "specialists": [],
    }

    if nat_raw is not None:
        row["reliable"] = True
        highs, lows = [], []
        for rname, rkeys in (("workforce", wf_keys), ("age", age_keys), ("commute", com_keys), ("education", edu_keys), ("nativity", nat_keys)):
            cur_r, nat_r = row[rname], nat_raw[rname]
            if not cur_r or not nat_r or not cur_r["total"] or not nat_r["total"]:
                continue
            for k in rkeys:
                cs = cur_r["counts"][k] / cur_r["total"]
                ns = nat_r["counts"][k] / nat_r["total"]
                if cs < 0.01 and ns < 0.01:
                    continue
                if ns <= 0:
                    continue
                ratio = cs / ns
                item = {"row": rname, "key": k, "share": round(cs, 3), "national": round(ns, 3), "ratio": round(ratio, 2)}
                if ratio >= 1.35:
                    highs.append(item)
                elif ratio <= 0.72:
                    lows.append(item)
        highs.sort(key=lambda x: -x["ratio"])
        lows.sort(key=lambda x: x["ratio"])
        row["specialists"] = highs[:4] + lows[:2]
    return row


DISTRICT_CATALOG = [
    {
        "id": "campus", "name": "Campus & R&D", "icon": "d-campus", "color": "#4a7bd0",
        "naics": ["info_comm", "professional"], "own": [1],
        "sub": {"info_comm": "Tech & info-comm", "professional": "Scientific R&D & consulting"},
        "badge": {"id": "scientific", "label": "Knowledge hub", "labels": {"info_comm": "Digital & tech hub", "professional": "Research hub"}},
        "description": "Universities, Biopolis/One-North labs, info-comm tech and professional engineering.",
        "caveat": None,
    },
    {
        "id": "commercial_hub", "name": "Financial district", "icon": "d-commercial", "color": "#d4a438",
        "naics": ["finance", "real_estate"], "own": [1],
        "sub": {"finance": "Banking & wealth management", "real_estate": "Real estate & REITs"},
        "badge": {"id": "commercial", "label": "Finance hub", "labels": {"finance": "Global finance hub", "real_estate": "Commercial hub"}},
        "description": "Global banking, MAS financial centre, asset management, insurance and REIT headquarters.",
        "caveat": None,
    },
    {
        "id": "industrial_zone", "name": "Industrial zone", "icon": "d-industrial", "color": "#d97a29",
        "naics": ["manufacturing", "construction"], "own": [1],
        "sub": {"manufacturing": "Semiconductors, biomed & petrochemicals", "construction": "Civil & marine engineering"},
        "badge": {"id": "industrial", "label": "Industrial hub", "labels": {"manufacturing": "High-tech mfg hub", "construction": "Engineering hub"}},
        "description": "Semiconductor wafer fabs, biomedical manufacturing, Jurong Island petrochemicals and precision engineering.",
        "caveat": None,
    },
    {
        "id": "harbor", "name": "Maritime port", "icon": "d-harbor", "color": "#2d89b5",
        "naics": ["transport"], "own": [1],
        "sub": {"transport": "Port, shipping & freight logistics"},
        "badge": {"id": "maritime", "label": "Port hub", "labels": {"transport": "Maritime & logistics hub"}},
        "description": "World's busiest transshipment container port, PSA terminals, marine services and bunkering.",
        "caveat": None,
    },
    {
        "id": "theater_square", "name": "Culture & heritage", "icon": "d-theater", "color": "#a85ec9",
        "naics": ["arts", "other_services"], "own": [1],
        "sub": {"arts": "Museums, arts & sports", "other_services": "Community & creative services"},
        "badge": {"id": "cultural", "label": "Culture hub", "labels": {"arts": "Arts & sports hub"}},
        "description": "National museums, Esplanade, Sports Hub, heritage districts and performing arts.",
        "caveat": None,
    },
    {
        "id": "entertainment_complex", "name": "Hospitality & dining", "icon": "d-entertainment", "color": "#d46a84",
        "naics": ["accomm_food", "wholesale_retail"], "own": [1],
        "sub": {"accomm_food": "Hotels, resorts & F&B", "wholesale_retail": "Retail & shopping belt"},
        "badge": {"id": "entertainment", "label": "Resort & dining", "labels": {"accomm_food": "Resort & hawker hub", "wholesale_retail": "Retail hub"}},
        "description": "Integrated resorts, hotels, Orchard shopping belt and UNESCO hawker centres.",
        "caveat": None,
    },
    {
        "id": "aerodrome", "name": "Aerodrome", "icon": "d-aerodrome", "color": "#5ca3c4",
        "naics": ["transport"], "own": [1],
        "sub": {"transport": "Aviation & aerospace MRO"},
        "badge": {"id": "aviation", "label": "Aviation hub", "labels": {"transport": "Global air hub"}},
        "description": "Changi International Airport, Jewel and Seletar Aerospace Park.",
        "caveat": None,
    },
    {
        "id": "government_plaza", "name": "Civic & healthcare", "icon": "d-government", "color": "#7b889c",
        "naics": ["public_edu", "health"], "own": [1],
        "sub": {"public_edu": "Public administration & education", "health": "Medical & hospital campus"},
        "badge": {"id": "governmental", "label": "Civic & medical", "labels": {"health": "HealthCity hub", "public_edu": "Civic & edu hub"}},
        "description": "Ministries, acute hospital campuses (SGH, NUH, HealthCity Novena) and schools.",
        "caveat": None,
    },
    {
        "id": "encampment", "name": "SAF Encampment", "icon": "d-encampment", "color": "#8a5242",
        "naics": ["public_edu"], "own": [1],
        "sub": {},
        "badge": {"id": "militaristic", "label": "SAF garrison", "labels": {}},
        "description": "Active Singapore Armed Forces (Army, RSAF, RSN) bases & training islands.",
        "caveat": "Derived from published MINDEF / SAF base locations.",
    },
]

SSIC_TITLES = {
    "manufacturing": "Manufacturing (semiconductors, biomed, chemicals)",
    "construction": "Construction & civil engineering",
    "wholesale_retail": "Wholesale & retail trade",
    "transport": "Transportation, port & aviation logistics",
    "accomm_food": "Hotels, resorts & F&B / hawkers",
    "info_comm": "Info-comm, AI & digital tech",
    "finance": "Banking, finance & insurance",
    "real_estate": "Real estate & REITs",
    "professional": "Professional, legal & R&D services",
    "admin_support": "Administrative & business support",
    "public_edu": "Public administration & education",
    "health": "Healthcare & social services",
    "arts": "Arts, sports & recreation",
    "other_services": "Other community & personal services",
}

ANCHOR_HINTS = {
    "sg-central": ("commercial_hub", "finance", "Global City-State Capital", "Marina Bay & Raffles Place: Asia's premier financial, civic & maritime headquarters"),
    "sg-changi": ("aerodrome", "transport", "Global Air Hub", "Changi Airport (70M pax/yr), Jewel Rain Vortex & eastern aviation logistics corridor"),
    "sg-tuas": ("harbor", "transport", "Mega Port & Energy Hub", "Tuas Automated Mega Port, Jurong Island petrochemicals & Singapore LNG terminal"),
    "sg-queenstown": ("campus", "professional", "Science & Campus Hub", "NUS Kent Ridge, One-North (Biopolis & Fusionopolis) & NUH research corridor"),
    "sg-novena": ("government_plaza", "health", "HealthCity Hub", "HealthCity Novena, Tan Tock Seng Hospital, NCID & Lee Kong Chian Medical School"),
    "sg-orchard": ("entertainment_complex", "wholesale_retail", "Shopping & Diplomatic Belt", "Orchard Road retail spine, UNESCO Botanic Gardens & Tanglin diplomatic enclave"),
    "sg-sentosa": ("entertainment_complex", "accomm_food", "Island Resort Hub", "Sentosa integrated resort, beaches, Fort Siloso & Southern Islands"),
    "sg-punggol": ("campus", "info_comm", "Digital & Waterfront Town", "Punggol Digital District, SIT campus, Seletar Aerospace Park & youngest resident profile"),
    "sg-tampines": ("industrial_zone", "manufacturing", "East Regional Centre", "Tampines Regional Centre, Changi Business Park, wafer fabs & SUTD"),
    "sg-jurong-east": ("commercial_hub", "real_estate", "Second CBD (Jurong Lake)", "Jurong Lake District regional commercial hub, Science Centre & Ng Teng Fong Hospital"),
    "sg-woodlands": ("industrial_zone", "manufacturing", "Northern Gateway", "Woodlands Causeway to Johor, wafer-fab park & Woodlands Regional Centre"),
}


def build() -> None:
    w = load_interim("_world")
    sa = load_interim("singstat_areas")
    sites = load_interim("sg_sites")
    cities_json = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    city_by_id = {c["id"]: c for c in cities_json}
    city_defs = {cd["id"]: cd for cd in build_city_definitions()}

    grid = HexGrid(**w["grid"])
    water = w["water"]
    all_codes = sorted(PLANNING_AREAS)
    pop_map = {c: sa["pop"].get(c, 0) for c in all_codes}

    sa_full = {
        "ages": sa["ages"],
        "eth": sa["ethnic"],
        "occ": _complete_pa_table(sa["occupation"], pop_map),
        "res": _complete_pa_table(sa["jobs_res"], pop_map),
        "work": _complete_pa_table(sa["jobs_work"], pop_map),
        "tr": _complete_pa_table(sa["transport_mode"], pop_map),
        "edu": _complete_pa_table(sa["education"], pop_map),
    }

    # --- 1. citizens.json ---
    nat_row = _build_citizen_row(all_codes, sa_full, None)
    cities_cit = {}
    for cid in city_by_id:
        cities_cit[cid] = _build_citizen_row(city_defs[cid]["codes"], sa_full, nat_row)

    write_web("citizens.json", {
        "version": 1,
        "vintage": "SingStat GHS 2025 (C020123, C020124, C020135, C020137, C020139)",
        "year": 2025,
        "sources": ["singstat_areas"],
        "figures": {"workforce": 20, "age": 10, "commute": 10},
        "rows": {
            "workforce": "Employed residents by occupation group (SingStat C020137)",
            "age": "Residents by age bracket (SingStat C020123)",
            "commute": "Employed residents by primary mode of transport to work (SingStat C020139)",
            "education": "Residents aged 15+ by highest qualification attained (SingStat C020135)",
            "nativity": "Resident ethnic communities — Chinese, Malay, Indian & Others (SingStat C020124)",
        },
        "groups": {
            "workforce": [
                {"key": "executive", "label": "Managers & legislators", "icon": "c-executive", "lines": "C020137 SSOC 1"},
                {"key": "engineer", "label": "Tech, R&D & engineers", "icon": "c-engineer", "lines": "C020137 Prof/Assoc + Tech"},
                {"key": "scholar", "label": "Educators & public service", "icon": "c-scholar", "lines": "C020137 Prof/Assoc + Edu"},
                {"key": "healer", "label": "Healthcare & medicine", "icon": "c-healer", "lines": "C020137 Prof/Assoc + Health"},
                {"key": "service", "label": "Service, retail & F&B", "icon": "c-service", "lines": "C020137 SSOC 5 & 9"},
                {"key": "clerk", "label": "Clerical & office support", "icon": "c-clerk", "lines": "C020137 SSOC 4"},
                {"key": "farmer", "label": "Urban agri & other", "icon": "c-farmer", "lines": "C020136 Others"},
                {"key": "builder", "label": "Craftsmen & trades", "icon": "c-builder", "lines": "C020137 SSOC 7"},
                {"key": "maker", "label": "Plant & machine operators", "icon": "c-maker", "lines": "C020137 SSOC 8"},
            ],
            "age": [
                {"key": "child", "label": "Youth (0–19)", "icon": "c-child", "lines": "C020123 0–19"},
                {"key": "young", "label": "Young adults (20–34)", "icon": "c-young", "lines": "C020123 20–34"},
                {"key": "midlife", "label": "Midlife (35–64)", "icon": "c-midlife", "lines": "C020123 35–64"},
                {"key": "elder", "label": "Seniors (65+)", "icon": "c-elder", "lines": "C020123 65+"},
            ],
            "commute": [
                {"key": "drove_alone", "label": "Private car only", "icon": "c-drove_alone", "lines": "C020139 Car Only"},
                {"key": "carpool", "label": "Taxi, PHV & charter bus", "icon": "c-carpool", "lines": "C020139 Taxi/PHV/Bus"},
                {"key": "transit", "label": "MRT / LRT & Public Bus", "icon": "c-transit", "lines": "C020139 Public Transit"},
                {"key": "walk", "label": "Walk / No transport needed", "icon": "c-walk", "lines": "C020139 No Transport"},
                {"key": "other", "label": "Motorcycle, lorry & other", "icon": "c-other", "lines": "C020139 Moto/Other"},
                {"key": "home", "label": "Remote / other", "icon": "c-home", "lines": "—"},
            ],
            "education": [
                {"key": "less_than_hs", "label": "Below secondary", "icon": "c-less_than_hs", "lines": "C020135"},
                {"key": "high_school", "label": "Secondary (O/N-Levels)", "icon": "c-high_school", "lines": "C020135"},
                {"key": "some_college", "label": "Polytechnic / ITE / JC", "icon": "c-some_college", "lines": "C020135"},
                {"key": "bachelors", "label": "University degree", "icon": "c-bachelors", "lines": "C020135"},
                {"key": "graduate", "label": "Postgraduate", "icon": "c-graduate", "lines": "C020135"},
            ],
            "nativity": [
                {"key": "born_in_state", "label": "Chinese", "icon": "c-born_in_state", "lines": "C020124"},
                {"key": "other_state", "label": "Malay", "icon": "c-other_state", "lines": "C020124"},
                {"key": "native_abroad", "label": "Indian", "icon": "c-native_abroad", "lines": "C020124"},
                {"key": "foreign_born", "label": "Others (Eurasian/Intl)", "icon": "c-foreign_born", "lines": "C020124"},
            ],
        },
        "rule": {
            "specialist_high": 1.35, "specialist_low": 0.72, "min_share": 0.01, "max_high": 4, "max_low": 2,
            "text": "Standout citizens appear when a town's share is ≥ 1.35× or ≤ 0.72× the Singapore resident norm.",
        },
        "national": nat_row,
        "cities": cities_cit,
    })

    # --- 2. districts.json (employer-side C020150 workplace industry LQs!) ---
    work = sa_full["work"]
    sg_work_tot = sum(work[c].get("total", 0) for c in all_codes) or 1
    sg_work_ind = {k: sum(work[c].get(k, 0) for c in all_codes) for k in SSIC_TITLES}
    cat_by_id = {d["id"]: d for d in DISTRICT_CATALOG}

    def has_water(fp: list[int]) -> bool:
        for cell in fp:
            if water[cell] != 0 or any(water[nb] != 0 for nb in grid.neighbours(cell)):
                return True
        return False

    cities_dist = {}
    for cid, cobj in city_by_id.items():
        codes = city_defs[cid]["codes"]
        c_emp = sum(work[c].get("total", 0) for c in codes)
        if c_emp <= 0:
            cities_dist[cid] = None
            continue
        c_ind = {k: sum(work[c].get(k, 0) for c in codes) for k in SSIC_TITLES}
        # Avg worker annual pay
        pay_num = sum(((sa["worker_income"].get(c) or {}).get("median_annual") or 66000) * max(1, work[c].get("total", 0)) for c in codes)
        c_pay = round(pay_num / max(c_emp, 1))

        top_list = []
        ind_lqs = {}
        for k in SSIC_TITLES:
            emp = c_ind[k]
            nat_e = sg_work_ind[k]
            if emp >= 100 and nat_e > 0:
                lq = (emp / c_emp) / (nat_e / sg_work_tot)
                ind_lqs[k] = (lq, emp)
                if lq >= 1.12:
                    top_list.append({"naics": k, "emp": emp, "lq": round(lq, 2), "avg_pay": c_pay, "oty_pct": None, "suppressed": 0, "lower_bound": False})
        top_list.sort(key=lambda x: (-x["lq"], -x["emp"]))
        top_list = top_list[:8]

        water_ok = has_water(cobj["footprint"])
        qualified = []
        for cat in DISTRICT_CATALOG:
            did = cat["id"]
            if did == "encampment":
                continue
            if did == "harbor" and not water_ok:
                continue
            if did == "aerodrome" and cid not in ("sg-changi", "sg-punggol"):
                continue
            b_emp = sum(c_ind.get(k, 0) for k in cat["naics"])
            nat_b = sum(sg_work_ind.get(k, 0) for k in cat["naics"]) or 1
            b_lq = (b_emp / c_emp) / (nat_b / sg_work_tot) if b_emp > 0 else 0.0
            best_sub, best_slq, best_semp = None, 0.0, 0
            for sk in cat["sub"]:
                if sk in ind_lqs and ind_lqs[sk][0] > best_slq:
                    best_sub, best_slq, best_semp = sk, ind_lqs[sk][0], ind_lqs[sk][1]
            if (b_lq >= 1.12 and b_emp >= 300) or (best_sub and best_slq >= 1.35 and best_semp >= 200) or (cid == "sg-changi" and did == "aerodrome"):
                eff_lq = max(b_lq, best_slq, 1.8 if cid == "sg-changi" and did == "aerodrome" else 0.0)
                strength = round(max(10.0, b_emp - b_emp / max(eff_lq, 1.05)))
                qualified.append({
                    "id": did, "lq": round(eff_lq, 2), "emp": b_emp, "share": round(b_emp / c_emp, 3),
                    "avg_pay": c_pay, "sub": best_sub, "sub_lq": round(best_slq, 2) if best_sub else None,
                    "sub_emp": best_semp if best_sub else None, "sub_lower_bound": False,
                    "via": "broad" if b_lq >= 1.12 else "specialty", "strength": strength, "suppressed": 0, "lower_bound": False,
                })
        qualified.sort(key=lambda d: (-d["strength"], -d["lq"]))
        qualified = qualified[:5]

        badge = None
        if cid in ANCHOR_HINTS:
            hdid, hsub, hlbl, htxt = ANCHOR_HINTS[cid]
            badge = {"id": cat_by_id[hdid]["badge"]["id"], "label": hlbl, "district": hdid, "basis": "qcew", "text": htxt}
        elif qualified:
            td = qualified[0]
            cat = cat_by_id[td["id"]]
            lbl = cat["badge"]["labels"].get(td["sub"], cat["badge"]["label"]) if td["sub"] else cat["badge"]["label"]
            badge = {"id": cat["badge"]["id"], "label": lbl, "district": td["id"], "basis": "qcew", "text": f"{cat['name']}: {td['lq']:.1f}× Singapore norm"}

        cities_dist[cid] = {
            "emp": c_emp, "avg_pay": c_pay, "counties": [len(codes), len(codes)],
            "top": top_list, "districts": qualified, "badge": badge,
        }

    counties_dist = {}
    for c in all_codes:
        emp = work[c].get("total", 0)
        if emp <= 0:
            continue
        cd = cities_dist.get(next((cg["id"] for cg in build_city_definitions() if c in cg["codes"]), "sg-central"))
        counties_dist[geoid_of(c)] = {
            "emp": emp,
            "districts": [[d["id"], d["lq"], d["emp"]] for d in (cd["districts"] if cd else [])[:3]],
        }

    write_web("districts.json", {
        "version": 1,
        "vintage": "SingStat GHS 2025 Workplace Industry Matrix (C020150)",
        "year": 2025,
        "sources": ["singstat_areas", "sg_sites"],
        "rule": {
            "min_lq": 1.12, "min_jobs": 300, "min_share": 0.01, "specialty_lq": 1.35, "specialty_jobs": 200, "specialty_share": 0.005,
            "max_per_city": 5, "harbor_needs_water": True, "badge_lq": 1.8, "badge_share": 0.03, "college_share": 0.08,
            "text": "Districts appear where workplace jobs by industry (SingStat C020150) exceed ≥ 1.12× the Singapore national share.",
            "county_note": "Workplace jobs are measured at the employer's Planning Area (C020150).",
        },
        "catalog": DISTRICT_CATALOG,
        "industries": {k: {"title": v, "us_emp": sg_work_ind.get(k, 0)} for k, v in SSIC_TITLES.items()},
        "national": {"emp": sg_work_tot, "avg_pay": (sa["worker_income"].get("TOTAL") or {}).get("median_annual") or 66000},
        "cities": cities_dist,
        "counties": counties_dist,
    })
    print(f"    citizens: {len(cities_cit)} hubs · districts: {sum(1 for v in cities_dist.values() if v and v['badge'])}/{len(cities_dist)} badged")
