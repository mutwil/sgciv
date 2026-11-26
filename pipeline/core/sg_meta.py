"""Singapore administrative reference metadata:
  - 5 URA Planning Regions (states in sgciv's hierarchy)
  - 55 URA Master Plan 2019 Planning Areas (counties in sgciv's hierarchy)
  - 33 Towns & Urban Hubs (cities in sgciv's hierarchy, partitioning all 55 Planning Areas)
  - Mappings for HDB Resale Towns, SPF Neighbourhood Police Centres (NPCs), and OpenAlex institutions.
"""

from __future__ import annotations

# 5 URA Planning Regions
REGIONS = [
    {"fips": "01", "abbr": "CTR", "name": "Central Region", "ura": "CENTRAL REGION"},
    {"fips": "02", "abbr": "EST", "name": "East Region", "ura": "EAST REGION"},
    {"fips": "03", "abbr": "NER", "name": "North-East Region", "ura": "NORTH-EAST REGION"},
    {"fips": "04", "abbr": "NTH", "name": "North Region", "ura": "NORTH REGION"},
    {"fips": "05", "abbr": "WST", "name": "West Region", "ura": "WEST REGION"},
]

REGION_BY_FIPS = {r["fips"]: r for r in REGIONS}
REGION_BY_ABBR = {r["abbr"]: r for r in REGIONS}
REGION_BY_URA = {r["ura"]: r for r in REGIONS}

# All 55 URA Master Plan 2019 Planning Areas:
# code -> (region_fips, ura_upper_name, display_name, rep_lon, rep_lat)
PLANNING_AREAS: dict[str, tuple[str, str, str, float, float]] = {
    # --- Central Region (01, 22 areas) ---
    "101": ("01", "DOWNTOWN CORE", "Downtown Core", 103.854, 1.284),
    "102": ("01", "MARINA EAST", "Marina East", 103.871, 1.289),
    "103": ("01", "MARINA SOUTH", "Marina South", 103.864, 1.273),
    "104": ("01", "STRAITS VIEW", "Straits View", 103.858, 1.270),
    "105": ("01", "SINGAPORE RIVER", "Singapore River", 103.841, 1.290),
    "106": ("01", "MUSEUM", "Museum", 103.848, 1.297),
    "107": ("01", "OUTRAM", "Outram", 103.841, 1.282),
    "108": ("01", "ROCHOR", "Rochor", 103.854, 1.304),
    "109": ("01", "ORCHARD", "Orchard", 103.835, 1.304),
    "110": ("01", "TANGLIN", "Tanglin", 103.816, 1.308),
    "111": ("01", "RIVER VALLEY", "River Valley", 103.835, 1.296),
    "112": ("01", "NEWTON", "Newton", 103.838, 1.313),
    "113": ("01", "NOVENA", "Novena", 103.844, 1.324),
    "114": ("01", "BUKIT MERAH", "Bukit Merah", 103.819, 1.282),
    "115": ("01", "QUEENSTOWN", "Queenstown", 103.788, 1.296),
    "116": ("01", "BUKIT TIMAH", "Bukit Timah", 103.792, 1.331),
    "117": ("01", "TOA PAYOH", "Toa Payoh", 103.851, 1.335),
    "118": ("01", "BISHAN", "Bishan", 103.848, 1.351),
    "119": ("01", "KALLANG", "Kallang", 103.869, 1.309),
    "120": ("01", "GEYLANG", "Geylang", 103.890, 1.319),
    "121": ("01", "MARINE PARADE", "Marine Parade", 103.906, 1.303),
    "122": ("01", "SOUTHERN ISLANDS", "Southern Islands", 103.830, 1.250),
    # --- East Region (02, 6 areas) ---
    "123": ("02", "BEDOK", "Bedok", 103.930, 1.326),
    "124": ("02", "TAMPINES", "Tampines", 103.945, 1.353),
    "125": ("02", "PASIR RIS", "Pasir Ris", 103.949, 1.373),
    "126": ("02", "CHANGI", "Changi", 103.989, 1.358),
    "127": ("02", "CHANGI BAY", "Changi Bay", 104.022, 1.318),
    "128": ("02", "PAYA LEBAR", "Paya Lebar", 103.912, 1.359),
    # --- North-East Region (03, 7 areas) ---
    "129": ("03", "ANG MO KIO", "Ang Mo Kio", 103.846, 1.371),
    "130": ("03", "HOUGANG", "Hougang", 103.890, 1.368),
    "131": ("03", "SERANGOON", "Serangoon", 103.871, 1.356),
    "132": ("03", "SENGKANG", "Sengkang", 103.893, 1.391),
    "133": ("03", "PUNGGOL", "Punggol", 103.906, 1.404),
    "134": ("03", "SELETAR", "Seletar", 103.871, 1.412),
    "135": ("03", "NORTH-EASTERN ISLANDS", "North-Eastern Islands", 104.025, 1.411),
    # --- North Region (04, 8 areas) ---
    "136": ("04", "WOODLANDS", "Woodlands", 103.787, 1.437),
    "137": ("04", "YISHUN", "Yishun", 103.837, 1.429),
    "138": ("04", "SEMBAWANG", "Sembawang", 103.820, 1.451),
    "139": ("04", "SIMPANG", "Simpang", 103.850, 1.444),
    "140": ("04", "MANDAI", "Mandai", 103.798, 1.407),
    "141": ("04", "SUNGEI KADUT", "Sungei Kadut", 103.753, 1.418),
    "142": ("04", "LIM CHU KANG", "Lim Chu Kang", 103.719, 1.430),
    "143": ("04", "CENTRAL WATER CATCHMENT", "Central Water Catchment", 103.802, 1.368),
    # --- West Region (05, 12 areas) ---
    "144": ("05", "JURONG WEST", "Jurong West", 103.704, 1.341),
    "145": ("05", "JURONG EAST", "Jurong East", 103.739, 1.332),
    "146": ("05", "CLEMENTI", "Clementi", 103.765, 1.315),
    "147": ("05", "BUKIT BATOK", "Bukit Batok", 103.751, 1.351),
    "148": ("05", "BUKIT PANJANG", "Bukit Panjang", 103.769, 1.379),
    "149": ("05", "CHOA CHU KANG", "Choa Chu Kang", 103.745, 1.385),
    "150": ("05", "TENGAH", "Tengah", 103.729, 1.362),
    "151": ("05", "BOON LAY", "Boon Lay", 103.704, 1.320),
    "152": ("05", "PIONEER", "Pioneer", 103.679, 1.318),
    "153": ("05", "TUAS", "Tuas", 103.638, 1.316),
    "154": ("05", "WESTERN WATER CATCHMENT", "Western Water Catchment", 103.683, 1.367),
    "155": ("05", "WESTERN ISLANDS", "Western Islands", 103.700, 1.264),
}

PA_CODE_BY_NAME: dict[str, str] = {}
for _code, (_, _ura, _disp, _, _) in PLANNING_AREAS.items():
    PA_CODE_BY_NAME[_ura.upper()] = _code
    PA_CODE_BY_NAME[_disp.upper()] = _code


def normalize_pa_code(name: str) -> str | None:
    """Resolve a SingStat / URA / HDB Planning Area name to its 3-digit code."""
    s = (name or "").strip().upper()
    s = s.replace("1/", "").replace("2/", "").replace("3/", "").strip()
    if s in PA_CODE_BY_NAME:
        return PA_CODE_BY_NAME[s]
    # Handle minor aliases
    aliases = {
        "CENTRAL AREA": "101",
        "CENTRAL": "101",
        "KALLANG/WHAMPOA": "119",
        "SENTOSA": "122",
        "PULAU UBIN": "135",
        "PULAU TEKONG": "135",
        "JURONG ISLAND": "155",
    }
    return aliases.get(s)


def geoid_of(code: str) -> str:
    """5-digit Planning Area GEOID (70 + 3-digit code)."""
    return f"70{int(code):03d}"


# 33 Iconic Singapore Towns & Urban Hubs (partitioning all 55 Planning Areas)
CITY_GROUPS: list[dict] = [
    # --- Central Region (12 hubs) ---
    {
        "id": "sg-central", "name": "Marina Bay", "full": "Central Core / Marina Bay, CTR",
        "capital": True, "lon": 103.854, "lat": 1.284, "region": "01",
        "codes": ["101", "102", "103", "104", "105", "106", "107", "108"],
    },
    {
        "id": "sg-orchard", "name": "Orchard", "full": "Orchard & Tanglin, CTR",
        "capital": False, "lon": 103.829, "lat": 1.306, "region": "01",
        "codes": ["109", "110", "111", "112"],
    },
    {
        "id": "sg-novena", "name": "Novena", "full": "Novena, CTR",
        "capital": False, "lon": 103.844, "lat": 1.324, "region": "01",
        "codes": ["113"],
    },
    {
        "id": "sg-bukit-merah", "name": "Bukit Merah", "full": "Bukit Merah, CTR",
        "capital": False, "lon": 103.819, "lat": 1.282, "region": "01",
        "codes": ["114"],
    },
    {
        "id": "sg-queenstown", "name": "Queenstown", "full": "Queenstown & Kent Ridge, CTR",
        "capital": False, "lon": 103.788, "lat": 1.296, "region": "01",
        "codes": ["115"],
    },
    {
        "id": "sg-bukit-timah", "name": "Bukit Timah", "full": "Bukit Timah, CTR",
        "capital": False, "lon": 103.792, "lat": 1.331, "region": "01",
        "codes": ["116"],
    },
    {
        "id": "sg-toa-payoh", "name": "Toa Payoh", "full": "Toa Payoh, CTR",
        "capital": False, "lon": 103.851, "lat": 1.335, "region": "01",
        "codes": ["117"],
    },
    {
        "id": "sg-bishan", "name": "Bishan", "full": "Bishan, CTR",
        "capital": False, "lon": 103.848, "lat": 1.351, "region": "01",
        "codes": ["118"],
    },
    {
        "id": "sg-kallang", "name": "Kallang", "full": "Kallang & Sports Hub, CTR",
        "capital": False, "lon": 103.869, "lat": 1.309, "region": "01",
        "codes": ["119"],
    },
    {
        "id": "sg-geylang", "name": "Geylang", "full": "Geylang & Paya Lebar Qtr, CTR",
        "capital": False, "lon": 103.890, "lat": 1.319, "region": "01",
        "codes": ["120"],
    },
    {
        "id": "sg-marine-parade", "name": "Marine Parade", "full": "Marine Parade & East Coast, CTR",
        "capital": False, "lon": 103.906, "lat": 1.303, "region": "01",
        "codes": ["121"],
    },
    {
        "id": "sg-sentosa", "name": "Sentosa", "full": "Sentosa & Southern Islands, CTR",
        "capital": False, "lon": 103.830, "lat": 1.250, "region": "01",
        "codes": ["122"],
    },
    # --- East Region (4 hubs) ---
    {
        "id": "sg-bedok", "name": "Bedok", "full": "Bedok, EST",
        "capital": False, "lon": 103.930, "lat": 1.326, "region": "02",
        "codes": ["123"],
    },
    {
        "id": "sg-tampines", "name": "Tampines", "full": "Tampines Regional Centre, EST",
        "capital": False, "lon": 103.945, "lat": 1.353, "region": "02",
        "codes": ["124", "128"],
    },
    {
        "id": "sg-pasir-ris", "name": "Pasir Ris", "full": "Pasir Ris, EST",
        "capital": False, "lon": 103.949, "lat": 1.373, "region": "02",
        "codes": ["125"],
    },
    {
        "id": "sg-changi", "name": "Changi", "full": "Changi Airport & Village, EST",
        "capital": False, "lon": 103.989, "lat": 1.358, "region": "02",
        "codes": ["126", "127"],
    },
    # --- North-East Region (6 hubs) ---
    {
        "id": "sg-ang-mo-kio", "name": "Ang Mo Kio", "full": "Ang Mo Kio, NER",
        "capital": False, "lon": 103.846, "lat": 1.371, "region": "03",
        "codes": ["129"],
    },
    {
        "id": "sg-hougang", "name": "Hougang", "full": "Hougang, NER",
        "capital": False, "lon": 103.890, "lat": 1.368, "region": "03",
        "codes": ["130"],
    },
    {
        "id": "sg-serangoon", "name": "Serangoon", "full": "Serangoon, NER",
        "capital": False, "lon": 103.871, "lat": 1.356, "region": "03",
        "codes": ["131"],
    },
    {
        "id": "sg-sengkang", "name": "Sengkang", "full": "Sengkang, NER",
        "capital": False, "lon": 103.893, "lat": 1.391, "region": "03",
        "codes": ["132"],
    },
    {
        "id": "sg-punggol", "name": "Punggol", "full": "Punggol & Seletar, NER",
        "capital": False, "lon": 103.906, "lat": 1.404, "region": "03",
        "codes": ["133", "134"],
    },
    {
        "id": "sg-ubin-tekong", "name": "Pulau Ubin", "full": "Pulau Ubin & Tekong, NER",
        "capital": False, "lon": 103.962, "lat": 1.412, "region": "03",
        "codes": ["135"],
    },
    # --- North Region (4 hubs) ---
    {
        "id": "sg-woodlands", "name": "Woodlands", "full": "Woodlands & Causeway, NTH",
        "capital": False, "lon": 103.787, "lat": 1.437, "region": "04",
        "codes": ["136", "141"],
    },
    {
        "id": "sg-yishun", "name": "Yishun", "full": "Yishun & Mandai, NTH",
        "capital": False, "lon": 103.837, "lat": 1.429, "region": "04",
        "codes": ["137", "140", "143"],
    },
    {
        "id": "sg-sembawang", "name": "Sembawang", "full": "Sembawang, NTH",
        "capital": False, "lon": 103.820, "lat": 1.451, "region": "04",
        "codes": ["138", "139"],
    },
    {
        "id": "sg-lim-chu-kang", "name": "Kranji / LCK", "full": "Lim Chu Kang & Sungei Buloh, NTH",
        "capital": False, "lon": 103.720, "lat": 1.434, "region": "04",
        "codes": ["142"],
    },
    # --- West Region (7 hubs) ---
    {
        "id": "sg-jurong-west", "name": "Jurong West", "full": "Jurong West & Boon Lay, WST",
        "capital": False, "lon": 103.704, "lat": 1.341, "region": "05",
        "codes": ["144", "151"],
    },
    {
        "id": "sg-jurong-east", "name": "Jurong East", "full": "Jurong East Lake District, WST",
        "capital": False, "lon": 103.739, "lat": 1.332, "region": "05",
        "codes": ["145"],
    },
    {
        "id": "sg-clementi", "name": "Clementi", "full": "Clementi, WST",
        "capital": False, "lon": 103.765, "lat": 1.315, "region": "05",
        "codes": ["146"],
    },
    {
        "id": "sg-bukit-batok", "name": "Bukit Batok", "full": "Bukit Batok & Tengah, WST",
        "capital": False, "lon": 103.751, "lat": 1.351, "region": "05",
        "codes": ["147", "150"],
    },
    {
        "id": "sg-bukit-panjang", "name": "Bukit Panjang", "full": "Bukit Panjang, WST",
        "capital": False, "lon": 103.769, "lat": 1.379, "region": "05",
        "codes": ["148"],
    },
    {
        "id": "sg-choa-chu-kang", "name": "Choa Chu Kang", "full": "Choa Chu Kang & NTU, WST",
        "capital": False, "lon": 103.745, "lat": 1.385, "region": "05",
        "codes": ["149", "154"],
    },
    {
        "id": "sg-tuas", "name": "Tuas & Jurong Is.", "full": "Tuas Mega Port & Jurong Island, WST",
        "capital": False, "lon": 103.655, "lat": 1.318, "region": "05",
        "codes": ["152", "153", "155"],
    },
]

_PA_TO_CITY_ID: dict[str, str] = {}
for _cg in CITY_GROUPS:
    for _c in _cg["codes"]:
        _PA_TO_CITY_ID[_c] = _cg["id"]


def city_id_of(code: str) -> str:
    return _PA_TO_CITY_ID.get(code, "sg-central")


def build_city_definitions() -> list[dict]:
    out = []
    for cg in CITY_GROUPS:
        abbr = REGION_BY_FIPS[cg["region"]]["abbr"]
        out.append({
            "id": cg["id"],
            "name": cg["name"],
            "full": cg["full"],
            "states": [abbr],
            "capital": cg["capital"],
            "lon": cg["lon"],
            "lat": cg["lat"],
            "codes": list(cg["codes"]),
        })
    return out


# Mapping from Singapore Police Force Neighbourhood Police Centres (M890931 / M890941)
# to the exact Planning Area codes they police (one NPC often serves 1–2 planning areas).
NPC_TO_PA_CODES: dict[str, list[str]] = {
    "Bukit Merah East": ["114", "107"],
    "Kampong Java": ["112", "113"],
    "Marina Bay": ["101", "102", "103", "104", "105", "106", "122"],
    "Rochor": ["108", "119"],
    "Bukit Merah West": ["114"],
    "Clementi": ["146"],
    "Jurong East": ["145"],
    "Queenstown": ["115"],
    "Bukit Timah": ["116"],
    "Orchard": ["109", "110", "111"],
    "Toa Payoh": ["117"],
    "Bishan": ["118"],
    "Ang Mo Kio North": ["129"],
    "Ang Mo Kio South": ["129"],
    "Hougang": ["130"],
    "Punggol": ["133", "134"],
    "Sengkang": ["132"],
    "Serangoon": ["131"],
    "Sembawang": ["138", "139"],
    "Yishun": ["137"],
    "Yishun North": ["137", "140"],
    "Yishun South": ["137", "143"],
    "Woodleigh": ["118", "131", "117"],
    "Bedok": ["123"],
    "Bedok North": ["123"],
    "Bedok South": ["123"],
    "Changi": ["126", "127", "135"],
    "Geylang": ["120"],
    "Marine Parade": ["121"],
    "Pasir Ris": ["125"],
    "Tampines": ["124", "128"],
    "Bukit Batok": ["147", "150"],
    "Bukit Panjang": ["148"],
    "Choa Chu Kang": ["149"],
    "Jurong West": ["144", "151"],
    "Nanyang": ["144", "152", "153", "154", "155"],
    "Woodlands": ["136"],
    "Woodlands East": ["136"],
    "Woodlands West": ["136", "141", "142"],
    "Checkpoint": ["136"],
}
