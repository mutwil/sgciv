"""SingStat Table Builder — GHS 2025 Planning Area Tables (15 live JSON tables).

Fetches official General Household Survey 2025 & Resident Population Register tables from
Singapore Department of Statistics (SingStat) across Planning Areas:
  - C020123: Resident Population by Planning Area/Subzone, Age Group & Sex (all 55 PAs)
  - C020124: Resident Population by Planning Area/Subzone & Ethnic Group (all 55 PAs)
  - C020127: Resident Population (5+) by Language Most Frequently Spoken at Home
  - C020134: Resident Population (15+) by Religion (Buddhism, Christianity, Islam, Taoism, Hinduism, No Religion)
  - C020135: Resident Population (15+) by Highest Qualification Attained
  - C020136: Employed Residents by Planning Area of Residence & Industry (14 industries)
  - C020150: Employed Residents by Planning Area of WORKPLACE & Industry (employer-side Civ Districts!)
  - C020137: Employed Residents by Occupation (9 SSOC groups — City View Citizens!)
  - C020138: Employed Residents by Gross Monthly Employment Income (brackets → exact median)
  - C020139: Employed Residents by Usual Mode of Transport to Work (MRT/Bus/Car/Walk)
  - C020140: Employed Residents by Travelling Time to Work (brackets → mean minutes)
  - C020141: Resident Households by Type of Dwelling (HDB / Condo / Landed)
  - C020142: Resident Households by Tenancy (Owner-Occupied / Rented)
  - C020145: Resident Households by Monthly Household Employment Income (brackets → exact median)
  - C020155: Commuting Flows — Planning Area of Workplace × Planning Region of Residence!
"""

from __future__ import annotations

import json
import re
from collections import defaultdict

from ..core.sg_meta import PLANNING_AREAS, normalize_pa_code
from ..core.source import Source, SourceInfo

BASE = "https://tablebuilder.singstat.gov.sg/api/table/tabledata"
TABLES = [
    "C020123", "C020124", "C020127", "C020134", "C020135", "C020136",
    "C020137", "C020138", "C020139", "C020140", "C020141", "C020142",
    "C020145", "C020150", "C020155",
]


def _num(v) -> float:
    if v is None:
        return 0.0
    s = str(v).strip().replace(",", "")
    if not s or s in ("-", "na", "n.a.", "..", "na1/"):
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def _flat_cols(row: dict) -> dict[str, float]:
    """Flatten 1-level columns into key -> float."""
    out = {}
    for c in row.get("columns") or []:
        if "columns" in c:
            for sc in c["columns"]:
                out[f"{c['key']} :: {sc['key']}"] = _num(sc.get("value"))
        else:
            out[c["key"]] = _num(c.get("value"))
    return out


def _pa_code_from_row(row_text: str, totals_only: bool = False) -> str | None:
    """Resolve a SingStat rowText to a 3-digit PA code, or 'TOTAL' / 'OTHERS', ignoring subzones.
    For subzone tables (C020123, C020124), pass totals_only=True so plain subzone rows that share
    a Planning Area's name (e.g. subzone 'Bukit Merah' under 'Bukit Merah - Total') never overwrite totals.
    """
    rt = (row_text or "").strip()
    low = rt.lower()
    if low == "total":
        return "TOTAL"
    if low.startswith("others"):
        return "OTHERS"
    if " - " in rt:
        left, right = rt.split(" - ", 1)
        if right.strip().lower() == "total":
            return normalize_pa_code(left)
        return None  # subzone row; skip
    if totals_only:
        return None
    return normalize_pa_code(rt)


def _median_from_brackets(brackets: list[tuple[float, float, float]]) -> float | None:
    """Interpolate median from [(lo, hi, count), ...]."""
    tot = sum(c for _, _, c in brackets if c > 0)
    if tot <= 0:
        return None
    half = tot / 2.0
    cum = 0.0
    for lo, hi, c in brackets:
        if c <= 0:
            continue
        if cum + c >= half:
            frac = (half - cum) / c
            return lo + frac * (hi - lo)
        cum += c
    return brackets[-1][0]


def _parse_income_brackets(cols: dict[str, float], top_hi: float) -> tuple[float | None, float]:
    """Parse SingStat monthly income columns -> (median_monthly_sgd, total_count)."""
    brackets: list[tuple[float, float, float]] = []
    tot = 0.0
    for k, v in cols.items():
        kl = k.lower()
        if kl in ("total", "no employed person") or v <= 0:
            continue
        if "below" in kl:
            brackets.append((0.0, 1000.0, v))
            tot += v
        elif "& over" in kl or "and over" in kl:
            nums = [int(x.replace(",", "")) for x in re.findall(r"[\d,]+", k)]
            lo = float(nums[0]) if nums else top_hi * 0.8
            brackets.append((lo, top_hi, v))
            tot += v
        else:
            nums = [int(x.replace(",", "")) for x in re.findall(r"[\d,]+", k)]
            if len(nums) >= 2:
                brackets.append((float(nums[0]), float(nums[1]) + 1.0, v))
                tot += v
    brackets.sort(key=lambda x: x[0])
    med = _median_from_brackets(brackets)
    return (round(med) if med is not None else None), tot


class SingStatAreas(Source):
    info = SourceInfo(
        id="singstat_areas",
        title="SingStat General Household Survey 2025 — Planning Area Profiles",
        publisher="Singapore Department of Statistics (SingStat Table Builder)",
        homepage="https://tablebuilder.singstat.gov.sg/",
        license="Singapore Open Data Licence v1.0",
        description="Official Planning Area demographics, ethnicity, religion, home languages, education, "
        "residence & workplace industries, occupations, individual & household incomes, housing types, "
        "homeownership, commuting modes, commute times and inter-region commuting flows (GHS 2025).",
        used_for=[
            "All Planning Area lenses (Population, Age, Ethnicity, Language, Religion, Income, Education, Housing, Transit, Commute)",
            "City View Citizens & employer-side Districts",
            "Regional commuting flows & Explorer table",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        for tid in TABLES:
            self.download(f"{BASE}/{tid}", f"{tid}.json", force=force, timeout=90)

    def _load(self, tid: str) -> list[dict]:
        doc = json.loads((self.raw_dir / f"{tid}.json").read_text(encoding="utf-8"))
        return (doc.get("Data") or {}).get("row") or []

    def process(self) -> dict:
        # 1. C020123 — Population & Age by Planning Area (all 55 PAs!)
        pop: dict[str, int] = {}
        ages: dict[str, dict] = {}
        age_bounds = [
            ("0 - 4", 0, 5), ("5 - 9", 5, 10), ("10-14", 10, 15), ("10 - 14", 10, 15),
            ("15 - 19", 15, 20), ("20 - 24", 20, 25), ("25 - 29", 25, 30), ("30 - 34", 30, 35),
            ("35 - 39", 35, 40), ("40 - 44", 40, 45), ("45 - 49", 45, 50), ("50 - 54", 50, 55),
            ("55 - 59", 55, 60), ("60 - 64", 60, 65), ("65 - 69", 65, 70), ("70 - 74", 70, 75),
            ("75 - 79", 75, 80), ("80 - 84", 80, 85), ("85 - 89", 85, 90), ("90 & Over", 90, 100),
            ("90 Years & Over", 90, 100),
        ]
        for row in self._load("C020123"):
            code = _pa_code_from_row(row.get("rowText", ""), totals_only=True)
            if not code or code == "OTHERS":
                continue
            # Grab Total -> age group columns
            tot_block = next((c for c in (row.get("columns") or []) if c.get("key") == "Total"), None)
            if not tot_block or "columns" not in tot_block:
                continue
            cmap = {sc["key"].strip(): _num(sc.get("value")) for sc in tot_block["columns"]}
            p_tot = int(round(cmap.get("Total", 0)))
            pop[code] = p_tot
            brackets = []
            child = young = midlife = elder = 0
            for label, lo, hi in age_bounds:
                v = cmap.get(label, 0.0)
                if v <= 0:
                    continue
                brackets.append((float(lo), float(hi), v))
                if hi <= 20:
                    child += int(round(v))
                elif hi <= 35:
                    young += int(round(v))
                elif hi <= 65:
                    midlife += int(round(v))
                else:
                    elder += int(round(v))
            med = _median_from_brackets(brackets)
            ages[code] = {
                "total": p_tot,
                "child": child,
                "young": young,
                "midlife": midlife,
                "elder": elder,
                "median": round(med, 1) if med is not None else None,
                "youth_share": round(child / p_tot, 4) if p_tot > 0 else None,
                "senior_share": round(elder / p_tot, 4) if p_tot > 0 else None,
            }

        # 2. C020124 — Ethnic Group by Planning Area (all 55 PAs!)
        ethnic: dict[str, dict] = {}
        for row in self._load("C020124"):
            code = _pa_code_from_row(row.get("rowText", ""), totals_only=True)
            if not code or code == "OTHERS":
                continue
            by_grp = {}
            for c in row.get("columns") or []:
                g = c.get("key", "").strip()
                if "columns" in c:
                    tv = next((_num(sc.get("value")) for sc in c["columns"] if sc.get("key") == "Total"), 0.0)
                else:
                    tv = _num(c.get("value"))
                by_grp[g] = int(round(tv))
            tot = by_grp.get("Total", 0)
            if tot > 0:
                ethnic[code] = {
                    "total": tot,
                    "chinese": by_grp.get("Chinese", 0),
                    "malays": by_grp.get("Malays", 0),
                    "indians": by_grp.get("Indians", 0),
                    "others": by_grp.get("Others", 0),
                    "chinese_share": round(by_grp.get("Chinese", 0) / tot, 4),
                    "malay_share": round(by_grp.get("Malays", 0) / tot, 4),
                    "indian_share": round(by_grp.get("Indians", 0) / tot, 4),
                    "others_share": round(by_grp.get("Others", 0) / tot, 4),
                }

        # 3. C020127 — Language Spoken at Home (5+)
        language: dict[str, dict] = {}
        for row in self._load("C020127"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total", 0)))
            if tot <= 0:
                continue
            def _lang(*keys):
                for k in keys:
                    if k in cm and cm[k] > 0:
                        return int(round(cm[k]))
                return 0
            eng = _lang("English :: Total", "English :: Total1/", "English")
            man = _lang("Mandarin :: Total1/", "Mandarin :: Total", "Mandarin")
            dia = _lang("Chinese Dialects :: Total1/", "Chinese Dialects :: Total", "Chinese Dialects")
            mal = _lang("Malay :: Total1/", "Malay :: Total", "Malay")
            ind = _lang("Indian Languages :: Total", "Indian Languages :: Total1/", "Indian Languages", "Tamil")
            oth = _lang("Other Languages :: Total1/", "Other Languages :: Total") or max(0, tot - eng - man - dia - mal - ind)
            language[code] = {
                "total": tot, "english": eng, "mandarin": man, "dialects": dia, "malay": mal, "indian": ind, "other": oth,
                "english_share": round(eng / tot, 4),
                "mandarin_share": round(man / tot, 4),
                "malay_share": round(mal / tot, 4),
                "indian_share": round(ind / tot, 4),
            }

        # 4. C020134 — Religion (15+)
        religion: dict[str, dict] = {}
        for row in self._load("C020134"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total", 0)))
            if tot <= 0:
                continue
            none_r = int(round(cm.get("No Religion", 0)))
            budd = int(round(cm.get("Buddhism", 0)))
            tao = int(round(cm.get("Taoism1/", 0) or cm.get("Taoism", 0)))
            islam = int(round(cm.get("Islam", 0)))
            hindu = int(round(cm.get("Hinduism", 0)))
            chris = int(round(cm.get("Christianity - Catholic", 0) + cm.get("Christianity - Other Christians", 0) + cm.get("Christianity", 0)))
            oth = max(0, tot - none_r - budd - tao - islam - hindu - chris)
            counts = {
                "buddhism": budd, "christianity": chris, "no_religion": none_r,
                "islam": islam, "taoism": tao, "hinduism": hindu, "other": oth,
            }
            dom = max(counts.items(), key=lambda kv: kv[1])[0]
            # Largest *affiliated* religion for religious diversity lens too
            aff = {k: v for k, v in counts.items() if k != "no_religion"}
            dom_aff = max(aff.items(), key=lambda kv: kv[1])[0]
            religion[code] = {
                "total": tot,
                **counts,
                "religious_pct": round(100.0 * (tot - none_r) / tot, 1),
                "dominant": dom,
                "dominant_affiliated": dom_aff,
            }

        # 5. C020135 — Education (15+)
        education: dict[str, dict] = {}
        for row in self._load("C020135"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total", 0)))
            if tot <= 0:
                continue
            b_sec = int(round(cm.get("Below Secondary", 0)))
            sec = int(round(cm.get("Secondary", 0)))
            psec = int(round(cm.get("Post-Secondary (Non-Tertiary)", 0)))
            poly = int(round(cm.get("Polytechnic Diploma", 0) + cm.get("Professional Qualification & Other Diploma", 0)))
            uni = int(round(cm.get("University", 0)))
            education[code] = {
                "total": tot,
                "below_secondary": b_sec,
                "secondary": sec,
                "post_secondary": psec,
                "diploma": poly,
                "university": uni,
                "uni_share": round(uni / tot, 4),
                "diploma_plus_share": round((poly + uni) / tot, 4),
            }

        # 6 & 7. C020136 (Residence Industry) & C020150 (Workplace Industry!)
        def parse_ind_table(tid: str) -> dict[str, dict[str, int]]:
            out = {}
            for row in self._load(tid):
                code = _pa_code_from_row(row.get("rowText", ""))
                if not code:
                    continue
                cm = _flat_cols(row)
                tot = int(round(cm.get("Total", 0)))
                if tot <= 0:
                    continue
                def g(*keys):
                    for k in keys:
                        if k in cm:
                            return int(round(cm[k]))
                    return 0
                out[code] = {
                    "total": tot,
                    "manufacturing": g("Manufacturing"),
                    "construction": g("Construction"),
                    "wholesale_retail": g("Services :: Wholesale & Retail Trade"),
                    "transport": g("Services :: Transportation & Storage"),
                    "accomm_food": g("Services :: Accommodation & Food Services"),
                    "info_comm": g("Services :: Information & Communications1/", "Services :: Information & Communications"),
                    "finance": g("Services :: Financial & Insurance Services"),
                    "real_estate": g("Services :: Real Estate Services"),
                    "professional": g("Services :: Professional Services"),
                    "admin_support": g("Services :: Administrative & Support Services"),
                    "public_edu": g("Services :: Public Administration & Education"),
                    "health": g("Services :: Health & Social Services"),
                    "arts": g("Services :: Arts, Sports & Recreation"),
                    "other_services": g("Services :: Other Community, Social & Personal Services"),
                    "others": g("Others2/", "Others"),
                }
            return out

        jobs_res = parse_ind_table("C020136")
        jobs_work = parse_ind_table("C020150")

        # 8. C020137 — Occupation (SSOC — Citizen figure rows!)
        occupation: dict[str, dict[str, int]] = {}
        for row in self._load("C020137"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total", 0)))
            if tot <= 0:
                continue
            mgr = int(round(cm.get("Legislators, Senior Officials & Managers", 0)))
            prof = int(round(cm.get("Professionals", 0)))
            assoc = int(round(cm.get("Associate Professionals & Technicians", 0)))
            cler = int(round(cm.get("Clerical Support Workers", 0)))
            serv = int(round(cm.get("Service & Sales Workers", 0)))
            craft = int(round(cm.get("Craftsmen & Related Trades Workers", 0)))
            plant = int(round(cm.get("Plant & Machine Operators & Assemblers", 0)))
            clean = int(round(cm.get("Cleaners, Labourers & Related Workers", 0)))
            oth = int(round(cm.get("Others1/", 0) or cm.get("Others", 0)))
            occupation[code] = {
                "total": tot,
                "managers": mgr, "professionals": prof, "assoc_prof": assoc,
                "clerical": cler, "service_sales": serv, "craftsmen": craft,
                "plant_ops": plant, "cleaners": clean, "others": oth,
                "pmet_share": round((mgr + prof + assoc) / tot, 4),
            }

        # 9. C020138 — Individual Monthly Income (brackets → median monthly & annual!)
        worker_income: dict[str, dict] = {}
        for row in self._load("C020138"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            med_m, tot = _parse_income_brackets(_flat_cols(row), top_hi=30000.0)
            if med_m is not None:
                worker_income[code] = {"median_monthly": med_m, "median_annual": med_m * 12, "workers": int(round(tot))}

        # 10. C020139 — Mode of Transport to Work
        transport_mode: dict[str, dict] = {}
        for row in self._load("C020139"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total", 0)))
            if tot <= 0:
                continue
            bus = int(round(cm.get("Public Bus Only", 0)))
            rail = int(round(cm.get("Rail (MRT/LRT) Only", 0)))
            rail_bus = int(round(cm.get("Rail (MRT/LRT) & Public Bus Only", 0)))
            pub_mix = int(round(cm.get("Combination of Rail (MRT/LRT) and/or Public Bus, with Other Modes", 0)))
            public_tot = bus + rail + rail_bus + pub_mix
            car = int(round(cm.get("Car Only", 0)))
            taxi_phv = int(round(cm.get("Taxi/Private Hire Car Only", 0)))
            charter = int(round(cm.get("Private Chartered Bus/Van Only", 0)))
            moto_lorry = int(round(cm.get("Lorry/Pickup Only", 0) + cm.get("Motorcycle/Scooter Only", 0)))
            no_tr = int(round(cm.get("No Transport Required", 0)))
            oth = int(round(cm.get("Others", 0)))
            transport_mode[code] = {
                "total": tot,
                "public_transit": public_tot, "rail_only": rail, "bus_only": bus, "rail_bus": rail_bus,
                "car": car, "taxi_phv": taxi_phv, "charter": charter, "moto_lorry": moto_lorry,
                "no_transport": no_tr, "others": oth,
                "transit_share": round(public_tot / tot, 4),
                "car_share": round(car / tot, 4),
                "active_home_share": round(no_tr / tot, 4),
            }

        # 11. C020140 — Travelling Time to Work (mean minutes!)
        commute_time: dict[str, dict] = {}
        mid_mins = [
            ("Up to 15 mins", 10.0), ("16 - 30 mins", 23.0), ("31 - 45 mins", 38.0),
            ("46 - 60 mins", 53.0), ("More than 60 mins", 72.0),
        ]
        for row in self._load("C020140"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            num = den = over45 = 0.0
            for k, mid in mid_mins:
                v = cm.get(k, 0.0)
                if v > 0:
                    num += v * mid
                    den += v
                    if mid >= 50:
                        over45 += v
            if den > 0:
                commute_time[code] = {
                    "mean_mins": round(num / den, 1),
                    "over45_share": round(over45 / den, 4),
                    "workers": int(round(den)),
                }

        # 12. C020141 — Dwelling Type (HDB / Condo / Landed)
        dwelling: dict[str, dict] = {}
        for row in self._load("C020141"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total1/", 0) or cm.get("Total", 0)))
            if tot <= 0:
                continue
            hdb = int(round(cm.get("HDB Dwellings :: Total", 0) or cm.get("HDB Dwellings :: Total1/", 0) or cm.get("HDB Dwellings", 0)))
            condo = int(round(cm.get("Condominium & Other Apartments", 0)))
            landed = int(round(cm.get("Landed Properties", 0)))
            dwelling[code] = {
                "total": tot, "hdb": hdb, "condo": condo, "landed": landed,
                "hdb_share": round(hdb / tot, 4),
                "condo_share": round(condo / tot, 4),
                "landed_share": round(landed / tot, 4),
                "private_share": round((condo + landed) / tot, 4),
            }

        # 13. C020142 — Tenancy (Homeownership %)
        tenancy: dict[str, dict] = {}
        for row in self._load("C020142"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            cm = _flat_cols(row)
            tot = int(round(cm.get("Total1/", 0) or cm.get("Total", 0)))
            if tot <= 0:
                continue
            own = int(round(cm.get("Owner-Occupied", 0)))
            rent = int(round(cm.get("Rented", 0)))
            tenancy[code] = {"total": tot, "owner": own, "rented": rent, "owner_share": round(own / tot, 4)}

        # 14. C020145 — Monthly Household Income (brackets → exact median monthly & annual!)
        hh_income: dict[str, dict] = {}
        for row in self._load("C020145"):
            code = _pa_code_from_row(row.get("rowText", ""))
            if not code:
                continue
            med_m, tot = _parse_income_brackets(_flat_cols(row), top_hi=50000.0)
            if med_m is not None:
                hh_income[code] = {"median_monthly": med_m, "median_annual": med_m * 12, "households": int(round(tot))}

        # 15. C020155 — Inter-Region Commuting Flows (Workplace Planning Area × Region of Residence)
        reg_name_to_fips = {
            "Central Region": "01",
            "East Region": "02",
            "North-East Region": "03",
            "North Region": "04",
            "West Region": "05",
        }
        commute_flows: dict[str, int] = defaultdict(int)  # "res_fips->work_fips" -> commuters
        for row in self._load("C020155"):
            wcode = _pa_code_from_row(row.get("rowText", ""))
            if not wcode or wcode in ("TOTAL", "OTHERS") or wcode not in PLANNING_AREAS:
                continue
            wfips = PLANNING_AREAS[wcode][0]
            for c in row.get("columns") or []:
                rfips = reg_name_to_fips.get(c.get("key", ""))
                if not rfips:
                    continue
                if "columns" in c:
                    val = next((_num(sc.get("value")) for sc in c["columns"] if sc.get("key") == "Total"), 0.0)
                else:
                    val = _num(c.get("value"))
                if val > 0:
                    commute_flows[f"{rfips}->{wfips}"] += int(round(val))

        print(
            f"    SingStat GHS 2025: {len(pop)-1} PAs with pop (Total={pop.get('TOTAL',0):,}) · "
            f"{len(jobs_work)-1} workplace PAs · {len(religion)-1} religion PAs · {len(commute_flows)} region flow pairs"
        )
        return {
            "vintage": "SingStat General Household Survey 2025 (C020123–C020155)",
            "_files": [f"{t}.json" for t in TABLES],
            "year": 2025,
            "pop": pop,
            "ages": ages,
            "ethnic": ethnic,
            "language": language,
            "religion": religion,
            "education": education,
            "jobs_res": jobs_res,
            "jobs_work": jobs_work,
            "occupation": occupation,
            "worker_income": worker_income,
            "transport_mode": transport_mode,
            "commute_time": commute_time,
            "dwelling": dwelling,
            "tenancy": tenancy,
            "hh_income": hh_income,
            "commute_flows": dict(commute_flows),
        }
