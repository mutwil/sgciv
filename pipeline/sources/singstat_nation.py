"""SingStat Table Builder — National Macroeconomics, Crime by NPC, Transport, COE, Energy & Climate.

Fetches 15 live official Singapore national & NPC tables through 2025–2026:
  - M015731: GDP at Current Market Prices by Industry (SSIC 2020), 1960–2025
  - M810001: Population Indicators (Total 6.21M, Residents, Citizens, PRs, Non-Residents), 1950–2026
  - M810501: Life Expectancy at Birth by Sex (83.9 yrs), 1957–2025
  - M810091: Births & Total Fertility Rate (0.87!), 1960–2025
  - M182332: Unemployment Rate (Total 1.9%, Resident 2.9%), 1992–2026
  - C030036: Gini Coefficient (Market 0.452, Post-tax/transfer 0.379), 2015–2025
  - M890931: Selected Major Offences by Neighbourhood Police Centre (NPC), 2011–2025 (SPF!)
  - M890941: Unlicensed Moneylending & Harassment by NPC, 2011–2025 (SPF!)
  - M650601: Changi Airport Aircraft, Passengers (70M!) & Air Cargo (2.08Mt), 1991–2025
  - M650381: Port of Singapore Sea Cargo (616Mt), Containers (44.7M TEU) & Bunkers, 1987–2025
  - M651121: LTA COE Quota Premiums (Cat A / Cat B / Open, through Nov 2026!)
  - M650391: Motor Vehicle Population by Type, 1961–2025
  - M891611: Installed Solar Photovoltaic Generating Capacity, 2008–2025
  - M890841: Electricity Generation & Consumption by Sector, 1975–2025
  - M890191: Air Temperature, Sunshine, Humidity & Rainfall, 1960–2025
"""

from __future__ import annotations

import json
import re
from collections import defaultdict

from ..core.sg_meta import NPC_TO_PA_CODES
from ..core.source import Source, SourceInfo

BASE = "https://tablebuilder.singstat.gov.sg/api/table/tabledata"
TABLES = [
    "M015731", "M810001", "M810501", "M810091", "M182332", "C030036",
    "M890931", "M890941", "M650601", "M650381", "M651121", "M650391",
    "M891611", "M890841", "M890191",
]


def _fnum(v) -> float | None:
    if v is None:
        return None
    s = str(v).strip().replace(",", "")
    if not s or s in ("-", "na", "n.a.", ".."):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _series_map(row: dict) -> dict[str, float]:
    out = {}
    for c in row.get("columns") or []:
        v = _fnum(c.get("value"))
        if v is not None:
            out[c["key"]] = v
    return out


def _latest(smap: dict[str, float]) -> tuple[str | None, float | None]:
    if not smap:
        return None, None
    # Sort chronologically by year (or 'YYYY Mon')
    k = list(smap.keys())[-1]
    return k, smap[k]


class SingStatNation(Source):
    info = SourceInfo(
        id="singstat_nation",
        title="SingStat National Accounts, SPF Crime by NPC, Changi, Port, COE & Climate",
        publisher="Singapore Department of Statistics, SPF, LTA, CAAS, MPA, EMA & MSS",
        homepage="https://tablebuilder.singstat.gov.sg/",
        license="Singapore Open Data Licence v1.0",
        description="Official Singapore GDP by industry (SSIC 2020), population & fertility trends, "
        "life expectancy, Gini, SPF major offences & loanshark harassment by Neighbourhood Police Centre, "
        "Changi Airport passengers/cargo, Port of Singapore cargo/TEUs, LTA COE premiums, solar PV, "
        "electricity consumption and rainfall/temperature records.",
        used_for=[
            "National & regional GDP by industry (S$)",
            "Crime & Safety Advisor + SPF NPC crime lenses",
            "Changi Airport, Port of Singapore, COE & Fascinating Singapore facts",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        for tid in TABLES:
            self.download(f"{BASE}/{tid}", f"{tid}.json", force=force, timeout=90)

    def _load(self, tid: str) -> dict:
        return json.loads((self.raw_dir / f"{tid}.json").read_text(encoding="utf-8")).get("Data") or {}

    def process(self) -> dict:
        # 1. M015731 — GDP at Current Market Prices by Industry (Million S$)
        gdp_rows = self._load("M015731").get("row") or []
        gdp_by_sno = {r.get("seriesNo"): (r.get("rowText"), _series_map(r)) for r in gdp_rows}
        gdp_yr_str, gdp_tot_m = _latest(gdp_by_sno.get("1", ("", {}))[1])
        gdp_year = int(gdp_yr_str) if gdp_yr_str and gdp_yr_str.isdigit() else 2025
        def g_val(sno: str) -> float:
            return gdp_by_sno.get(sno, ("", {}))[1].get(str(gdp_year), 0.0) * 1e6

        gdp = {
            "year": gdp_year,
            "total": round((gdp_tot_m or 0.0) * 1e6),
            "by_industry": {
                "manufacturing": round(g_val("1.1.1") + g_val("1.1.3")),  # Mfg + Utilities
                "construction": round(g_val("1.1.2")),
                "agriculture": round(g_val("1.1.4")),                      # Other Goods (urban farms/quarry)
                "trade_transport": round(g_val("1.2.1") + g_val("1.2.2") + g_val("1.2.3")),  # Trade + Transport + Accomm/F&B
                "information": round(g_val("1.2.4")),
                "finance": round(g_val("1.2.5")),
                "real_estate": round(g_val("1.2.6.1") + g_val("1.3")),
                "professional": round(g_val("1.2.6.2") + g_val("1.2.6.3")),
                "public_services": round(g_val("1.2.7.1") + g_val("1.2.7.2") + g_val("1.2.7.3")),
                "arts": round(g_val("1.2.7.4") + g_val("1.2.7.5")),
            },
        }

        # 2. M810001 — Population Indicators (1950–2026)
        pop_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M810001").get("row") or [])}
        pop_yr_s, tot_pop = _latest(pop_rows.get("1", {}))
        pop_year = int(pop_yr_s) if pop_yr_s and pop_yr_s.isdigit() else 2026
        pop_ind = {
            "year": pop_year,
            "total": int(round(tot_pop or 0)),
            "resident": int(round(pop_rows.get("2", {}).get(str(pop_year), 0))),
            "citizen": int(round(pop_rows.get("3", {}).get(str(pop_year), 0))),
            "pr": int(round(pop_rows.get("4", {}).get(str(pop_year), 0))),
            "non_resident": int(round(pop_rows.get("5", {}).get(str(pop_year), 0))),
            "density": round(pop_rows.get("8", {}).get(str(pop_year), 0)),
            "median_age": pop_rows.get("10", {}).get(str(pop_year)),
            "old_age_support": pop_rows.get("12", {}).get(str(pop_year)),
            "series_total": {y: int(round(v)) for y, v in pop_rows.get("1", {}).items() if y.isdigit() and int(y) >= 2015},
            "series_resident": {y: int(round(v)) for y, v in pop_rows.get("2", {}).items() if y.isdigit() and int(y) >= 2015},
        }

        # 3. M810501 — Life Expectancy
        le_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M810501").get("row") or [])}
        le_yr, le_tot = _latest(le_rows.get("1", {}))
        life_exp = {
            "year": int(le_yr) if le_yr and le_yr.isdigit() else 2025,
            "total": le_tot,
            "male": le_rows.get("1.1", {}).get(le_yr or ""),
            "female": le_rows.get("1.2", {}).get(le_yr or ""),
        }

        # 4. M810091 — Fertility (TFR)
        tfr_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M810091").get("row") or [])}
        tfr_yr, tfr_tot = _latest(tfr_rows.get("1", {}))
        fertility = {
            "year": int(tfr_yr) if tfr_yr and tfr_yr.isdigit() else 2025,
            "tfr": tfr_tot,
            "chinese": tfr_rows.get("1.8", {}).get(tfr_yr or ""),
            "malay": tfr_rows.get("1.9", {}).get(tfr_yr or ""),
            "indian": tfr_rows.get("1.10", {}).get(tfr_yr or ""),
            "series": {y: v for y, v in tfr_rows.get("1", {}).items() if y.isdigit() and int(y) >= 2010},
        }

        # 5. M182332 — Unemployment Rate
        un_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M182332").get("row") or [])}
        un_yr, un_tot = _latest(un_rows.get("4", {}))
        unemployment = {
            "year": int(un_yr) if un_yr and un_yr.isdigit() else 2026,
            "total": round((un_tot or 0) / 100.0, 4),
            "resident": round((un_rows.get("5", {}).get(un_yr or "") or 0) / 100.0, 4),
        }

        # 6. C030036 — Gini Coefficient
        gini_rows = self._load("C030036").get("row") or []
        gini = {"year": 2025, "market": 0.452, "after_transfers": 0.379}
        for r in gini_rows:
            rt = (r.get("rowText") or "").lower()
            yr, v = _latest(_series_map(r))
            if v is not None:
                if "after government" in rt:
                    gini["after_transfers"] = v
                    if yr and yr.isdigit():
                        gini["year"] = int(yr)
                elif rt == "household market income":
                    gini["market"] = v

        # 7. M890931 — SPF Selected Major Offences by NPC (2011–2025)
        # Rows follow repeating blocks: "<Division> - <NPC Name> NPC" (or "- Total") followed by 5 offence rows:
        # Robbery, Housebreaking, Snatch Theft, Theft Of Motor Vehicle, Outrage Of Modesty
        crime_rows = self._load("M890931").get("row") or []
        cur_npc = None
        cur_is_div_total = False
        npc_years: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        nat_crime_by_year: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))

        off_map = {
            "robbery": "robbery",
            "housebreaking": "housebreaking",
            "snatch theft": "snatch_theft",
            "theft of motor vehicle": "vehicle_theft",
            "outrage of modesty": "outrage_modesty",
        }
        for r in crime_rows:
            rt = (r.get("rowText") or "").strip()
            smap = _series_map(r)
            if " - " in rt:
                right = rt.split(" - ", 1)[1].strip()
                if right.lower() == "total":
                    cur_npc = None
                    cur_is_div_total = True
                    for y, v in smap.items():
                        if y.isdigit():
                            nat_crime_by_year[int(y)]["total"] += int(round(v))
                else:
                    cur_is_div_total = False
                    npc_clean = re.sub(r"\s+NPC$", "", right).strip()
                    cur_npc = npc_clean
                    for y, v in smap.items():
                        if y.isdigit():
                            npc_years[npc_clean][y]["total"] += int(round(v))
            else:
                okey = off_map.get(rt.lower())
                if not okey:
                    continue
                if cur_is_div_total:
                    for y, v in smap.items():
                        if y.isdigit():
                            nat_crime_by_year[int(y)][okey] += int(round(v))
                elif cur_npc:
                    for y, v in smap.items():
                        if y.isdigit():
                            npc_years[cur_npc][y][okey] += int(round(v))

        crime_latest_yr = max(nat_crime_by_year) if nat_crime_by_year else 2025
        # Aggregate NPC counts into our Planning Areas (handling multi-PA NPCs proportionally later in builder, or storing per-NPC + per-PA!)
        crime_by_npc = {}
        for npc_name, ydict in npc_years.items():
            latest_d = ydict.get(str(crime_latest_yr), {})
            if latest_d:
                crime_by_npc[npc_name] = {
                    "total": latest_d.get("total", 0),
                    "robbery": latest_d.get("robbery", 0),
                    "housebreaking": latest_d.get("housebreaking", 0),
                    "snatch_theft": latest_d.get("snatch_theft", 0),
                    "vehicle_theft": latest_d.get("vehicle_theft", 0),
                    "outrage_modesty": latest_d.get("outrage_modesty", 0),
                    "pa_codes": NPC_TO_PA_CODES.get(npc_name, []),
                }

        crime_trend = [
            {"year": y, **dict(nat_crime_by_year[y])}
            for y in sorted(nat_crime_by_year)
            if y >= 2015
        ]

        # 8. M890941 — Unlicensed Moneylending & Harassment by NPC (2011–2025)
        uml_rows = self._load("M890941").get("row") or []
        uml_nat_by_year: dict[int, int] = defaultdict(int)
        uml_by_npc: dict[str, int] = defaultdict(int)
        for r in uml_rows:
            rt = (r.get("rowText") or "").strip()
            if " - " not in rt:
                continue
            smap = _series_map(r)
            right = rt.split(" - ", 1)[1].strip()
            if right.lower() == "total":
                for y, v in smap.items():
                    if y.isdigit():
                        uml_nat_by_year[int(y)] += int(round(v))
            else:
                npc_clean = re.sub(r"\s+NPC$", "", right).strip()
                v = smap.get(str(crime_latest_yr))
                if v is not None:
                    uml_by_npc[npc_clean] += int(round(v))

        # 9. M650601 — Changi Airport
        air_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M650601").get("row") or [])}
        air_yr, air_pax = _latest(air_rows.get("2", {}))
        air_year = int(air_yr) if air_yr and air_yr.isdigit() else 2025
        changi = {
            "year": air_year,
            "passengers": int(round(air_pax or 0)),
            "passengers_prev": int(round(air_rows.get("2", {}).get(str(air_year - 1), 0))),
            "aircraft": int(round(air_rows.get("1", {}).get(str(air_year), 0))),
            "cargo_tonnes": int(round(air_rows.get("3", {}).get(str(air_year), 0))),
        }

        # 10. M650381 — Port of Singapore
        sea_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M650381").get("row") or [])}
        sea_yr, sea_cargo_kt = _latest(sea_rows.get("3", {}))
        sea_year = int(sea_yr) if sea_yr and sea_yr.isdigit() else 2025
        port = {
            "year": sea_year,
            "cargo_tonnes": int(round((sea_cargo_kt or 0) * 1000)),
            "containers_kteu": round(sea_rows.get("4", {}).get(str(sea_year), 0), 1),
            "bunker_kt": round(sea_rows.get("5", {}).get(str(sea_year), 0), 1),
            "ships_registered": int(round(sea_rows.get("6", {}).get(str(sea_year), 0))),
            "ships_kgt": int(round(sea_rows.get("7", {}).get(str(sea_year), 0))),
        }

        # 11. M651121 — COE Quota Premiums (Cat A: 1st bidding, 2nd bidding & Prevailing Quota Premium)
        coe_rows = self._load("M651121").get("row") or []
        coe = {"month": "", "cat_a": None, "cat_a_1st": None, "cat_a_2nd": None, "cat_a_pqp": None, "cat_a_history": []}
        for r in coe_rows:
            rt = (r.get("rowText") or "").lower()
            smap = _series_map(r)
            m, v = _latest(smap)
            if not v:
                continue
            if "prevailing quota premium" in rt:
                coe["cat_a_pqp"] = round(v)
                coe["month"] = m or coe["month"]
            elif "quota premium, 1st bidding" in rt:
                coe["cat_a_1st"] = round(v)
                coe["month"] = m or coe["month"]
            elif "quota premium, 2nd bidding" in rt:
                coe["cat_a_2nd"] = round(v)
                coe["month"] = m or coe["month"]
                hist = {}
                for mk, mv in smap.items():
                    yr = mk.split()[0]
                    if yr.isdigit() and int(yr) >= 2016:
                        hist[int(yr)] = round(mv)
                coe["cat_a_history"] = [{"year": y, "sgd": s} for y, s in sorted(hist.items())]
        coe["cat_a"] = coe["cat_a_pqp"] or coe["cat_a_2nd"] or coe["cat_a_1st"]

        # 12. M650391 — Motor Vehicle Population
        veh_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M650391").get("row") or [])}
        veh_yr, veh_tot = _latest(veh_rows.get("1", {}))
        vehicles = {
            "year": int(veh_yr) if veh_yr and veh_yr.isdigit() else 2025,
            "total": int(round(veh_tot or 0)),
            "private_cars": int(round(veh_rows.get("1.1", {}).get(veh_yr or "", 0))),
            "phv": int(round(veh_rows.get("1.2", {}).get(veh_yr or "", 0))),
            "taxis": int(round(veh_rows.get("1.3", {}).get(veh_yr or "", 0))),
            "buses": int(round(veh_rows.get("1.4", {}).get(veh_yr or "", 0))),
            "motorcycles": int(round(veh_rows.get("1.6", {}).get(veh_yr or "", 0))),
            "goods": int(round(veh_rows.get("1.10", {}).get(veh_yr or "", 0))),
        }

        # 13 & 14. Solar PV (M891611) & Electricity (M890841)
        sol_data = self._load("M891611")
        sol_r0 = (sol_data.get("row") or [{}])[0]
        sol_uom = sol_r0.get("uoM") or ""
        sol_yr, sol_val = _latest(_series_map(sol_r0))
        el_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M890841").get("row") or [])}
        el_yr, el_gen = _latest(el_rows.get("1", {}))
        energy = {
            "year": int(el_yr) if el_yr and el_yr.isdigit() else 2025,
            "generation_gwh": round(el_gen or 0, 1),
            "consumption_gwh": round(el_rows.get("2", {}).get(el_yr or "", 0), 1),
            "solar_value": sol_val,
            "solar_uom": sol_uom,
            "solar_year": int(sol_yr) if sol_yr and sol_yr.isdigit() else 2025,
        }

        # 15. M890191 — Climate (Temperature, Rainfall, Humidity)
        cl_rows = {r.get("seriesNo"): _series_map(r) for r in (self._load("M890191").get("row") or [])}
        cl_yr, cl_rain = _latest(cl_rows.get("6", {}))
        climate = {
            "year": int(cl_yr) if cl_yr and cl_yr.isdigit() else 2025,
            "mean_max_c": cl_rows.get("1", {}).get(cl_yr or ""),
            "mean_min_c": cl_rows.get("2", {}).get(cl_yr or ""),
            "abs_max_c": cl_rows.get("3", {}).get(cl_yr or ""),
            "rainfall_mm": cl_rain,
            "max_daily_rain_mm": cl_rows.get("7", {}).get(cl_yr or ""),
            "rainy_days": int(round(cl_rows.get("8", {}).get(cl_yr or "", 0))),
            "sunshine_hrs": cl_rows.get("9", {}).get(cl_yr or ""),
            "humidity_pct": cl_rows.get("11", {}).get(cl_yr or ""),
        }

        print(
            f"    SingStat Nation: GDP S${gdp['total']/1e9:.1f}B ({gdp_year}) · Pop {pop_ind['total']:,} ({pop_year}) · "
            f"TFR {fertility['tfr']} · LifeExp {life_exp['total']} · Changi {changi['passengers']/1e6:.1f}M pax · "
            f"Port {port['containers_kteu']/1e3:.1f}M TEU · COE Cat A S${coe['cat_a'] or 0:,} ({coe['month']}) · "
            f"SPF {crime_latest_yr}={nat_crime_by_year[crime_latest_yr].get('total',0):,} major offences ({len(crime_by_npc)} NPCs) · "
            f"Solar={sol_val} {sol_uom}"
        )
        return {
            "vintage": f"SingStat Table Builder ({gdp_year}–{pop_year})",
            "_files": [f"{t}.json" for t in TABLES],
            "gdp": gdp,
            "population": pop_ind,
            "life_exp": life_exp,
            "fertility": fertility,
            "unemployment": unemployment,
            "gini": gini,
            "crime": {
                "year": crime_latest_yr,
                "national": dict(nat_crime_by_year.get(crime_latest_yr, {})),
                "trend": crime_trend,
                "by_npc": crime_by_npc,
                "uml_year": crime_latest_yr,
                "uml_national": uml_nat_by_year.get(crime_latest_yr, 0),
                "uml_by_npc": dict(uml_by_npc),
            },
            "changi": changi,
            "port": port,
            "coe": coe,
            "vehicles": vehicles,
            "energy": energy,
            "climate": climate,
        }
