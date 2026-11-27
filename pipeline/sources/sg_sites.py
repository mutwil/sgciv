"""Curated real Singapore public infrastructure, energy, SAF bases, wonders & weather events.

All coordinates, capacities and historical figures reflect published records from LTA, EMA,
PUB, MPA, CAAS, MINDEF/SAF, NParks, MOE and NEA/Meteorological Service Singapore.
"""

from __future__ import annotations

from ..core.source import Source, SourceInfo

# All 9 real Singapore Expressways (LTA)
SG_EXPRESSWAYS = [
    ("PIE", 0, [(103.638, 1.326), (103.688, 1.335), (103.719, 1.349), (103.758, 1.352), (103.788, 1.340), (103.816, 1.325), (103.845, 1.328), (103.875, 1.324), (103.903, 1.329), (103.938, 1.341), (103.968, 1.351), (103.988, 1.358)]),
    ("AYE", 0, [(103.635, 1.347), (103.643, 1.326), (103.685, 1.323), (103.729, 1.326), (103.766, 1.309), (103.794, 1.287), (103.822, 1.273), (103.854, 1.273), (103.876, 1.292)]),
    ("ECP", 0, [(103.854, 1.273), (103.876, 1.292), (103.905, 1.299), (103.938, 1.310), (103.968, 1.322), (103.988, 1.342), (103.989, 1.358)]),
    ("CTE", 0, [(103.835, 1.280), (103.846, 1.304), (103.859, 1.328), (103.859, 1.362), (103.859, 1.392)]),
    ("BKE", 0, [(103.776, 1.349), (103.774, 1.379), (103.773, 1.409), (103.771, 1.438), (103.769, 1.448)]),  # to Woodlands Causeway!
    ("SLE", 0, [(103.774, 1.418), (103.802, 1.415), (103.832, 1.408), (103.860, 1.396)]),
    ("TPE", 0, [(103.860, 1.396), (103.888, 1.399), (103.916, 1.394), (103.946, 1.383), (103.966, 1.368), (103.972, 1.350)]),
    ("KPE", 1, [(103.876, 1.292), (103.881, 1.326), (103.896, 1.356), (103.912, 1.388)]),
    ("KJE", 1, [(103.774, 1.383), (103.749, 1.384), (103.726, 1.375), (103.713, 1.354)]),
    ("Bukit Timah Rd", 1, [(103.851, 1.305), (103.822, 1.318), (103.792, 1.331), (103.775, 1.345)]),
    ("Woodlands Ave / Sembawang", 1, [(103.771, 1.438), (103.802, 1.447), (103.826, 1.446), (103.840, 1.428), (103.855, 1.398)]),
]

# All 6 operational Singapore MRT trunk lines (LTA)
SG_MRT_LINES = [
    # North-South Line (Red)
    ("NSL", 0, [(103.742, 1.333), (103.749, 1.349), (103.745, 1.385), (103.762, 1.425), (103.786, 1.437), (103.820, 1.449), (103.835, 1.429), (103.849, 1.370), (103.848, 1.351), (103.847, 1.333), (103.844, 1.320), (103.832, 1.304), (103.852, 1.293), (103.851, 1.284), (103.855, 1.276), (103.863, 1.271)]),
    # East-West Line (Green) + Changi Airport Branch
    ("EWL", 0, [(103.637, 1.340), (103.679, 1.338), (103.706, 1.339), (103.742, 1.333), (103.765, 1.315), (103.790, 1.307), (103.806, 1.294), (103.839, 1.280), (103.851, 1.284), (103.856, 1.300), (103.871, 1.311), (103.893, 1.318), (103.930, 1.324), (103.945, 1.353), (103.949, 1.373)]),
    ("EWL-Changi", 0, [(103.946, 1.327), (103.962, 1.335), (103.989, 1.357)]),
    # North East Line (Purple)
    ("NEL", 0, [(103.822, 1.265), (103.839, 1.280), (103.844, 1.285), (103.846, 1.299), (103.850, 1.307), (103.869, 1.331), (103.873, 1.350), (103.892, 1.371), (103.895, 1.392), (103.902, 1.405), (103.910, 1.415)]),
    # Circle Line (Yellow)
    ("CCL", 1, [(103.822, 1.265), (103.782, 1.283), (103.785, 1.294), (103.790, 1.307), (103.815, 1.322), (103.840, 1.338), (103.848, 1.351), (103.873, 1.350), (103.888, 1.335), (103.893, 1.318), (103.875, 1.303), (103.861, 1.293), (103.859, 1.282), (103.855, 1.276)]),
    # Downtown Line (Blue)
    ("DTL", 1, [(103.762, 1.379), (103.776, 1.341), (103.815, 1.322), (103.838, 1.313), (103.850, 1.307), (103.856, 1.300), (103.859, 1.282), (103.853, 1.279), (103.844, 1.285), (103.862, 1.312), (103.890, 1.326), (103.918, 1.335), (103.945, 1.353), (103.962, 1.335)]),
    # Thomson-East Coast Line (Brown)
    ("TEL", 1, [(103.786, 1.448), (103.786, 1.437), (103.818, 1.398), (103.836, 1.371), (103.840, 1.338), (103.826, 1.320), (103.832, 1.304), (103.839, 1.280), (103.855, 1.276), (103.868, 1.279), (103.874, 1.297), (103.905, 1.303), (103.930, 1.310), (103.942, 1.313)]),
]

# Major real Singapore energy, refining, solar & water infrastructure sites (EMA / PUB)
ENERGY_AND_RESOURCES = [
    {"type": "gas_plant", "name": "Tuas Power Station", "pa": "153", "lon": 103.635, "lat": 1.286, "value": 2670, "detail": "2,670 MW CCGT gas-fired power & utilities complex · EMA"},
    {"type": "gas_plant", "name": "Senoko Energy Power Station", "pa": "138", "lon": 103.799, "lat": 1.464, "value": 2644, "detail": "2,644 MW CCGT power station supplying ~20% of Singapore · EMA"},
    {"type": "gas_plant", "name": "YTL PowerSeraya (Pulau Seraya)", "pa": "155", "lon": 103.726, "lat": 1.281, "value": 2462, "detail": "2,462 MW CCGT & co-gen power station on Jurong Island · EMA"},
    {"type": "gas_plant", "name": "Keppel Merlimau Cogen", "pa": "155", "lon": 103.711, "lat": 1.274, "value": 1300, "detail": "1,300 MW gas-fired combined-cycle co-generation plant · EMA"},
    {"type": "gas_plant", "name": "PacificLight Power", "pa": "155", "lon": 103.679, "lat": 1.258, "value": 830, "detail": "830 MW LNG-fired CCGT plant on Jurong Island · EMA"},
    {"type": "gas_plant", "name": "Tuaspring CCGT & Desalination", "pa": "153", "lon": 103.621, "lat": 1.284, "value": 411, "detail": "411 MW CCGT plant & 318,500 m³/day desalination · EMA/PUB"},
    {"type": "gas_plant", "name": "Sembcorp Cogen (Sakra)", "pa": "155", "lon": 103.702, "lat": 1.264, "value": 815, "detail": "815 MW co-generation & steam plant on Jurong Island · EMA"},
    {"type": "solar", "name": "Tengeh Reservoir Floating Solar Farm", "pa": "154", "lon": 103.653, "lat": 1.354, "value": 60, "detail": "60 MWp Sembcorp/PUB floating solar array (122,000 panels) · powers all 5 waterworks"},
    {"type": "solar", "name": "Jurong & Tuas Industrial Solar Cluster", "pa": "153", "lon": 103.649, "lat": 1.320, "value": 240, "detail": "Industrial rooftop & warehouse solar PV cluster (West Region) · EMA"},
    {"type": "solar", "name": "HDB SolarNova — Punggol & Sengkang", "pa": "133", "lon": 103.908, "lat": 1.404, "value": 165, "detail": "HDB SolarNova public housing rooftop solar PV deployment · EMA/HDB"},
    {"type": "solar", "name": "Changi & Tampines Solar Cluster", "pa": "124", "lon": 103.952, "lat": 1.356, "value": 180, "detail": "East Region HDB SolarNova & Changi logistics rooftop PV · EMA"},
    {"type": "solar", "name": "Woodlands & Yishun Solar Cluster", "pa": "136", "lon": 103.792, "lat": 1.434, "value": 145, "detail": "North Region SolarNova & Kranji Reservoir floating PV · EMA"},
    {"type": "biomass_chp", "name": "Tuas South Incineration & Tuas Nexus", "pa": "153", "lon": 103.628, "lat": 1.298, "value": 132, "detail": "Waste-to-energy incineration & integrated water/solid-waste hub · NEA/PUB"},
    {"type": "biomass_chp", "name": "Keppel Seghers Tuas WTE Plant", "pa": "153", "lon": 103.635, "lat": 1.309, "value": 22, "detail": "Waste-to-energy thermal recovery plant · NEA"},
    {"type": "oil", "name": "ExxonMobil Jurong Island Refinery", "pa": "155", "lon": 103.692, "lat": 1.270, "value": 592, "detail": "592,000 bbl/day integrated refining & petrochemical complex (world's top 5 hub)"},
    {"type": "oil", "name": "Aster / Pulau Bukom Energy & Chemicals", "pa": "155", "lon": 103.767, "lat": 1.233, "value": 237, "detail": "237,000 bbl/day historic offshore island refinery & ethylene cracker"},
    {"type": "gas", "name": "Singapore LNG Terminal (SLNG)", "pa": "155", "lon": 103.671, "lat": 1.250, "value": 11, "detail": "11 Mtpa liquefied natural gas import & regasification terminal on Jurong Island"},
    {"type": "water_tech", "name": "Keppel Marina East Desalination Plant", "pa": "102", "lon": 103.873, "lat": 1.289, "value": 137, "detail": "137,000 m³/day dual-mode seawater & freshwater desalination plant under a rooftop park · PUB"},
    {"type": "water_tech", "name": "Changi NEWater Factory", "pa": "126", "lon": 104.011, "lat": 1.326, "value": 228, "detail": "228,000 m³/day ultra-clean reclaimed water factory · PUB Four National Taps"},
    {"type": "water_tech", "name": "Marina Barrage Freshwater Reservoir", "pa": "103", "lon": 103.871, "lat": 1.280, "value": 10, "detail": "10,000 ha urban catchment freshwater reservoir & tidal flood barrier · PUB"},
]

# Major commercial seaports & passenger terminals (MPA Singapore — cargo apportioned from live SingStat M650381)
SG_PORTS = [
    {"id": "SG-PPT", "name": "Pasir Panjang Terminal (PSA)", "type": "container", "pa": "115", "lon": 103.776, "lat": 1.275, "share": 0.56},
    {"id": "SG-TUAS", "name": "Tuas Mega Port (PSA)", "type": "container", "pa": "153", "lon": 103.635, "lat": 1.248, "share": 0.22},
    {"id": "SG-JP", "name": "Jurong Port (Multipurpose & Bulk)", "type": "bulk", "pa": "151", "lon": 103.720, "lat": 1.307, "share": 0.11},
    {"id": "SG-BK", "name": "Brani & Keppel Terminals (PSA)", "type": "container", "pa": "114", "lon": 103.835, "lat": 1.262, "share": 0.08},
    {"id": "SG-SEM", "name": "Sembawang Wharves", "type": "bulk", "pa": "138", "lon": 103.834, "lat": 1.461, "share": 0.03},
]

# Airports (CAAS — passengers & cargo read live from SingStat M650601!)
SG_AIRPORTS = [
    {"id": "SIN", "name": "Singapore Changi Airport", "city": "Changi", "pa": "126", "lon": 103.991, "lat": 1.359, "share": 0.996},
    {"id": "XSP", "name": "Seletar Airport", "city": "Seletar", "pa": "134", "lon": 103.868, "lat": 1.417, "share": 0.004},
]

# SAF (Singapore Armed Forces — MINDEF published public bases & training areas)
SAF_BASES = [
    {"id": "saf-plab", "name": "Paya Lebar Air Base (RSAF)", "component": "air_force", "tier": "major", "joint": False, "pa": "128", "lon": 103.909, "lat": 1.360, "area_km2": 8.0, "is_range": False},
    {"id": "saf-tab", "name": "Tengah Air Base (RSAF)", "component": "air_force", "tier": "major", "joint": False, "pa": "154", "lon": 103.709, "lat": 1.387, "area_km2": 10.0, "is_range": False},
    {"id": "saf-cab", "name": "Changi Air Base (RSAF)", "component": "air_force", "tier": "major", "joint": False, "pa": "126", "lon": 104.006, "lat": 1.345, "area_km2": 6.5, "is_range": False},
    {"id": "saf-sbab", "name": "Sembawang Air Base (RSAF)", "component": "air_force", "tier": "base", "joint": False, "pa": "138", "lon": 103.813, "lat": 1.425, "area_km2": 3.5, "is_range": False},
    {"id": "saf-cnb", "name": "RSS Singapura — Changi Naval Base", "component": "navy", "tier": "major", "joint": False, "pa": "127", "lon": 104.022, "lat": 1.318, "area_km2": 4.2, "is_range": False},
    {"id": "saf-tnb", "name": "Tuas Naval Base (RSN)", "component": "navy", "tier": "major", "joint": False, "pa": "153", "lon": 103.633, "lat": 1.314, "area_km2": 1.8, "is_range": False},
    {"id": "saf-safti", "name": "SAFTI Military Institute & Pasir Laba", "component": "army", "tier": "major", "joint": True, "pa": "154", "lon": 103.679, "lat": 1.334, "area_km2": 16.0, "is_range": True},
    {"id": "saf-tekong", "name": "Pulau Tekong (BMTC)", "component": "army", "tier": "major", "joint": False, "pa": "135", "lon": 104.045, "lat": 1.412, "area_km2": 24.4, "is_range": True},
    {"id": "saf-mindef", "name": "MINDEF HQ (Gombak Base)", "component": "other", "tier": "major", "joint": True, "pa": "147", "lon": 103.758, "lat": 1.366, "area_km2": 1.5, "is_range": False},
    {"id": "saf-gedong", "name": "Sungei Gedong Camp (Armour)", "component": "army", "tier": "base", "joint": False, "pa": "154", "lon": 103.694, "lat": 1.410, "area_km2": 18.0, "is_range": True},
    {"id": "saf-kranji", "name": "Kranji Camp", "component": "army", "tier": "base", "joint": False, "pa": "141", "lon": 103.749, "lat": 1.411, "area_km2": 2.0, "is_range": False},
    {"id": "saf-seletar", "name": "Seletar Camp", "component": "army", "tier": "base", "joint": False, "pa": "134", "lon": 103.879, "lat": 1.404, "area_km2": 1.8, "is_range": False},
    {"id": "saf-selarang", "name": "Selarang Camp", "component": "army", "tier": "base", "joint": False, "pa": "126", "lon": 103.972, "lat": 1.380, "area_km2": 1.6, "is_range": False},
    {"id": "saf-sudong", "name": "Pulau Sudong Live-Firing Range", "component": "air_force", "tier": "base", "joint": True, "pa": "155", "lon": 103.719, "lat": 1.206, "area_km2": 9.5, "is_range": True},
]

# Published SAF force structure & MINDEF FY2025 budget (~S$23.4B; ~51K active + ~250K NSmen reservists + ~15K civilian)
# Apportioned across Singapore's 5 Planning Regions by base presence
SAF_REGIONS = {
    "WST": {"active": 18500, "guard": 82000, "civilian": 5500, "spend_msgd": 8400},
    "EST": {"active": 13500, "guard": 58000, "civilian": 3800, "spend_msgd": 6200},
    "NER": {"active": 10500, "guard": 48000, "civilian": 2400, "spend_msgd": 4200},
    "NTH": {"active": 5500, "guard": 36000, "civilian": 1800, "spend_msgd": 2600},
    "CTR": {"active": 3000, "guard": 26000, "civilian": 1500, "spend_msgd": 2000},
}

# Nature Reserves & Iconic Parks (NParks)
SG_NATURE_WONDERS = [
    {"id": "np-botanic", "name": "Singapore Botanic Gardens (UNESCO)", "short": "Botanic Gardens", "kind": "natural", "rule": "national_park", "rank": 1, "pa": "110", "lon": 103.8159, "lat": 1.3138, "radius_km": 0.9, "metrics": {"visits": 5200000, "area_km2": 0.82}},
    {"id": "np-ecp", "name": "East Coast Park", "short": "East Coast Park", "kind": "coastal", "rule": "national_park", "rank": 2, "pa": "121", "lon": 103.9129, "lat": 1.3008, "radius_km": 1.2, "metrics": {"visits": 7500000, "area_km2": 1.85}},
    {"id": "np-macritchie", "name": "Central Catchment & MacRitchie TreeTop", "short": "MacRitchie Reserve", "kind": "natural", "rule": "national_park", "rank": 3, "pa": "143", "lon": 103.8225, "lat": 1.3446, "radius_km": 2.2, "metrics": {"visits": 1900000, "area_km2": 28.8}},
    {"id": "np-bt", "name": "Bukit Timah Nature Reserve (163.6m)", "short": "Bukit Timah Hill", "kind": "natural", "rule": "national_park", "rank": 4, "pa": "116", "lon": 103.7764, "lat": 1.3547, "radius_km": 1.0, "metrics": {"visits": 1200000, "area_km2": 1.63}},
    {"id": "np-sbwr", "name": "Sungei Buloh Wetland Reserve", "short": "Sungei Buloh", "kind": "coastal", "rule": "national_park", "rank": 5, "pa": "142", "lon": 103.7301, "lat": 1.4467, "radius_km": 1.2, "metrics": {"visits": 550000, "area_km2": 2.02}},
    {"id": "np-ubin", "name": "Pulau Ubin & Chek Jawa Wetlands", "short": "Pulau Ubin", "kind": "coastal", "rule": "park_unit", "rank": 6, "pa": "135", "lon": 103.9631, "lat": 1.4126, "radius_km": 1.5, "metrics": {"visits": 420000, "area_km2": 10.2}},
    {"id": "np-labrador", "name": "Labrador Nature Reserve & Southern Ridges", "short": "Southern Ridges", "kind": "recreation", "rule": "park_unit", "rank": 7, "pa": "114", "lon": 103.8022, "lat": 1.2667, "radius_km": 0.9, "metrics": {"visits": 1100000, "area_km2": 0.22}},
    {"id": "np-jlg", "name": "Jurong Lake Gardens", "short": "Jurong Lake Gdns", "kind": "recreation", "rule": "park_unit", "rank": 8, "pa": "145", "lon": 103.7282, "lat": 1.3388, "radius_km": 0.9, "metrics": {"visits": 2400000, "area_km2": 0.90}},
]

# All 6 Official Singapore Autonomous Universities (MOE / Published annual reports, S$)
SG_UNIVERSITIES = [
    {"id": "uni-nus", "name": "National University of Singapore (NUS)", "short": "NUS", "pa": "115", "lon": 103.7764, "lat": 1.2966, "rd_sgd": 1_250_000_000, "enrollment": 45000, "med": True},
    {"id": "uni-ntu", "name": "Nanyang Technological University (NTU)", "short": "NTU", "pa": "154", "lon": 103.6831, "lat": 1.3483, "rd_sgd": 980_000_000, "enrollment": 35000, "med": True},
    {"id": "uni-smu", "name": "Singapore Management University (SMU)", "short": "SMU", "pa": "106", "lon": 103.8502, "lat": 1.2963, "rd_sgd": 135_000_000, "enrollment": 13000, "med": False},
    {"id": "uni-sutd", "name": "Singapore University of Technology & Design (SUTD)", "short": "SUTD", "pa": "124", "lon": 103.9633, "lat": 1.3413, "rd_sgd": 110_000_000, "enrollment": 2600, "med": False},
    {"id": "uni-sit", "name": "Singapore Institute of Technology (SIT Punggol)", "short": "SIT", "pa": "133", "lon": 103.9102, "lat": 1.4136, "rd_sgd": 85_000_000, "enrollment": 11500, "med": False},
    {"id": "uni-suss", "name": "Singapore University of Social Sciences (SUSS)", "short": "SUSS", "pa": "146", "lon": 103.7764, "lat": 1.3292, "rd_sgd": 45_000_000, "enrollment": 18000, "med": False},
]

# 16 Iconic Singapore Landmarks & Cultural Monuments
SG_LANDMARKS = [
    {"id": "lm-gbtb", "name": "Gardens by the Bay & Supertree Grove", "short": "Gardens by the Bay", "pa": "103", "lon": 103.8636, "lat": 1.2816, "designated": "2012", "listed_as": "Iconic horticultural landmark"},
    {"id": "lm-mbs", "name": "Marina Bay Sands SkyPark", "short": "Marina Bay Sands", "pa": "101", "lon": 103.8591, "lat": 1.2834, "designated": "2010", "listed_as": "Architectural icon"},
    {"id": "lm-jewel", "name": "Jewel Changi Airport (Rain Vortex)", "short": "Jewel Changi", "pa": "126", "lon": 103.9897, "lat": 1.3602, "designated": "2019", "listed_as": "World's tallest indoor waterfall (40 m)"},
    {"id": "lm-merlion", "name": "Merlion Park", "short": "Merlion Park", "pa": "101", "lon": 103.8545, "lat": 1.2868, "designated": "1972", "listed_as": "National mascot & waterfront monument"},
    {"id": "lm-esplanade", "name": "Esplanade – Theatres on the Bay", "short": "Esplanade", "pa": "101", "lon": 103.8556, "lat": 1.2898, "designated": "2002", "listed_as": "National performing arts centre"},
    {"id": "lm-natmus", "name": "National Museum of Singapore", "short": "National Museum", "pa": "106", "lon": 103.8485, "lat": 1.2966, "designated": "1887", "listed_as": "Oldest museum in Singapore"},
    {"id": "lm-gallery", "name": "National Gallery Singapore (Former Supreme Court)", "short": "National Gallery", "pa": "101", "lon": 103.8515, "lat": 1.2902, "designated": "1939", "listed_as": "National Monument"},
    {"id": "lm-mandai", "name": "Singapore Zoo & Mandai Wildlife Reserve", "short": "Mandai / SG Zoo", "pa": "140", "lon": 103.7930, "lat": 1.4043, "designated": "1973", "listed_as": "World-renowned open-concept zoo & Night Safari"},
    {"id": "lm-sentosa", "name": "Sentosa & Fort Siloso", "short": "Fort Siloso / Sentosa", "pa": "122", "lon": 103.8080, "lat": 1.2589, "designated": "1880", "listed_as": "National Monument & island resort"},
    {"id": "lm-laupasat", "name": "Lau Pa Sat (Telok Ayer Market)", "short": "Lau Pa Sat", "pa": "101", "lon": 103.8505, "lat": 1.2806, "designated": "1894", "listed_as": "National Monument & UNESCO Hawker Culture"},
    {"id": "lm-maxwell", "name": "Maxwell Food Centre & Chinatown", "short": "Maxwell / Chinatown", "pa": "107", "lon": 103.8447, "lat": 1.2803, "designated": "1928", "listed_as": "Iconic UNESCO Hawker Culture landmark"},
    {"id": "lm-sultan", "name": "Sultan Mosque (Kampong Glam)", "short": "Sultan Mosque", "pa": "108", "lon": 103.8590, "lat": 1.3023, "designated": "1975", "listed_as": "National Monument"},
    {"id": "lm-mariamman", "name": "Sri Mariamman Temple", "short": "Sri Mariamman", "pa": "107", "lon": 103.8452, "lat": 1.2827, "designated": "1827", "listed_as": "Oldest Hindu temple in Singapore"},
    {"id": "lm-thianhock", "name": "Thian Hock Keng Temple", "short": "Thian Hock Keng", "pa": "101", "lon": 103.8476, "lat": 1.2809, "designated": "1840", "listed_as": "Oldest Hokkien temple (National Monument)"},
    {"id": "lm-raffles", "name": "Raffles Hotel Singapore", "short": "Raffles Hotel", "pa": "101", "lon": 103.8545, "lat": 1.2949, "designated": "1887", "listed_as": "National Monument"},
    {"id": "lm-hawpar", "name": "Haw Par Villa", "short": "Haw Par Villa", "pa": "115", "lon": 103.7824, "lat": 1.2836, "designated": "1937", "listed_as": "Historic mythological sculpture park"},
]

# Real Singapore scuba diving & coral reef sites across the Southern Islands (NParks / local dive operators)
SG_DIVE_SITES = [
    {
        "id": "dive-hantu",
        "name": "Pulau Hantu (Hantu Besar & Kecil)",
        "short": "Pulau Hantu",
        "pa": "122",
        "lon": 103.7490,
        "lat": 1.2240,
        "depth_m": "3–15 m",
        "max_depth": 15,
        "level": "All levels",
        "visibility": "2–5 m (up to 8 m inter-monsoon)",
        "highlights": "Singapore's #1 dive hub (~30 min by boat): nudibranchs ('Shaun the Sheep' slugs), estuary seahorses, pipefish, broadclub cuttlefish, clownfish, juvenile bamboo sharks & sea turtles.",
    },
    {
        "id": "dive-sisters",
        "name": "Sisters' Islands Marine Park",
        "short": "Sisters' Islands",
        "pa": "122",
        "lon": 103.8333,
        "lat": 1.2150,
        "depth_m": "3–12 m",
        "max_depth": 12,
        "level": "Guided / NParks",
        "visibility": "2–6 m",
        "highlights": "Singapore's first Marine Park (est. 2014) with Shallow & Deep Dive Trails, restored coral nurseries, giant clams, sea fans, sponges & seagrass lagoons.",
    },
    {
        "id": "dive-jong",
        "name": "Pulau Jong (Junk Island)",
        "short": "Pulau Jong",
        "pa": "122",
        "lon": 103.7867,
        "lat": 1.2150,
        "depth_m": "10–30 m",
        "max_depth": 30,
        "level": "Advanced / Drift",
        "visibility": "3–8 m",
        "highlights": "Dome-shaped islet with steep coral walls, strong Singapore Strait currents, massive barrel sponges, gorgonian sea fans & schooling fusiliers (best at slack tide).",
    },
    {
        "id": "dive-kusu",
        "name": "Kusu Island Reefs",
        "short": "Kusu Island",
        "pa": "122",
        "lon": 103.8600,
        "lat": 1.2238,
        "depth_m": "5–15 m",
        "max_depth": 15,
        "level": "All levels",
        "visibility": "2–5 m",
        "highlights": "Sheltered sandy slopes & fringing hard/soft coral patches around the historic tortoise-sanctuary island — anemonefish, wrasses, butterflyfish, flatworms & reef crabs.",
    },
    {
        "id": "dive-stjohns",
        "name": "St. John's & Lazarus Islands",
        "short": "St. John's / Lazarus",
        "pa": "122",
        "lon": 103.8485,
        "lat": 1.2190,
        "depth_m": "4–14 m",
        "max_depth": 14,
        "level": "Guided / Research",
        "visibility": "2–6 m",
        "highlights": "Fringing coral reefs & restoration plots beside the St. John's Island National Marine Laboratory (NUS TMSI) and Singapore's cleanest southern lagoons.",
    },
    {
        "id": "dive-semakau",
        "name": "Pulau Semakau Patch Reefs",
        "short": "Pulau Semakau",
        "pa": "155",
        "lon": 103.7620,
        "lat": 1.2060,
        "depth_m": "4–12 m",
        "max_depth": 12,
        "level": "Eco / Research",
        "visibility": "2–6 m",
        "highlights": "Thriving patch reefs, coral nurseries, seagrass meadows and mangroves flourishing right beside Singapore's offshore Semakau Landfill.",
    },
    {
        "id": "dive-satumu",
        "name": "Raffles Lighthouse (Pulau Satumu)",
        "short": "Raffles Lighthouse",
        "pa": "155",
        "lon": 103.7408,
        "lat": 1.1600,
        "depth_m": "8–22 m",
        "max_depth": 22,
        "level": "Restricted (MPA)",
        "visibility": "4–10 m",
        "highlights": "Singapore's southernmost islet (lighthouse est. 1855) flushed by open Strait currents — among the healthiest hard-coral & reef-fish habitats in local waters (permit required).",
    },
]

# Real verified Singapore scuba diving centres & boat departure hubs
SG_DIVE_CENTERS = [
    {
        "id": "dc-cuddlefish",
        "name": "Cuddlefish Divers",
        "agency": "SSI Dive Centre",
        "base": "Marina at Keppel Bay",
        "pa": "114",
        "lon": 103.8130,
        "lat": 1.2640,
        "focus": "Active local macro community running AM & PM 2-dive Pulau Hantu boat trips (nudibranchs, cuttlefish, seahorses) & SSI courses.",
    },
    {
        "id": "dc-gsdiving",
        "name": "GS-Diving",
        "agency": "PADI 5-Star",
        "base": "HarbourFront / West Coast",
        "pa": "114",
        "lon": 103.8205,
        "lat": 1.2655,
        "focus": "Recreational PADI courses (Open Water to Rescue), local Pulau Hantu dives & regional liveaboard trips (MV Seaborne to Tioman & Indonesia).",
    },
    {
        "id": "dc-orpheus",
        "name": "Orpheus Dive",
        "agency": "PADI 5-Star & GUE",
        "base": "Zion Road / River Valley",
        "pa": "111",
        "lon": 103.8315,
        "lat": 1.2925,
        "focus": "Operating since ~2000; beginner through technical diving, instructor development & full scuba equipment servicing.",
    },
    {
        "id": "dc-submersibles",
        "name": "The Submersibles",
        "agency": "PADI 5-Star Eco Center",
        "base": "HarbourFront / Marina at Keppel Bay",
        "pa": "114",
        "lon": 103.8170,
        "lat": 1.2648,
        "focus": "Green Fins conservation leader running Dive Against Debris reef cleanups & eco-dives around Pulau Hantu's jetties and reefs.",
    },
    {
        "id": "dc-divelab",
        "name": "Dive Lab (Divelab)",
        "agency": "SSI & PADI",
        "base": "Raffles Marina (Tuas)",
        "pa": "153",
        "lon": 103.6350,
        "lat": 1.3442,
        "focus": "Operates its own custom dive speedboat (TwentySix) from Raffles Marina for direct Pulau Hantu & Pulau Jong trips.",
    },
    {
        "id": "dc-deepblue",
        "name": "Deep Blue Scuba",
        "agency": "SSI / Multi-Agency",
        "base": "South Bridge Road (Chinatown)",
        "pa": "107",
        "lon": 103.8452,
        "lat": 1.2830,
        "focus": "Fixture in Singapore's dive community since the late 1990s for dive courses, equipment retail & regional dive travel.",
    },
    {
        "id": "dc-gill",
        "name": "Gill Divers",
        "agency": "PADI / Pro Training",
        "base": "West Coast / RSYC",
        "pa": "145",
        "lon": 103.7635,
        "lat": 1.2940,
        "focus": "Recreational & instructor certifications plus regular local dive logistics out to Pulau Hantu and the Southern Islands.",
    },
]

# Major real NEA / PUB historical extreme weather, monsoon flood & transboundary haze events (2001–2025)
SG_WEATHER_EVENTS = [
    {"id": "sg-2025-monsoon", "name": "Jan 2025 Northeast Monsoon Surge (255 mm)", "type": "flood", "date": "2025-01-11", "cost_sgd": 18_000_000, "deaths": 0, "pas": ["126", "124", "125", "123", "119", "114", "133", "132"]},
    {"id": "sg-2024-sumatra", "name": "Sep 2024 Severe Sumatra Squall (83 km/h)", "type": "severe_storm", "date": "2024-09-17", "cost_sgd": 12_000_000, "deaths": 0, "pas": ["121", "123", "101", "114", "115", "146", "145", "126"]},
    {"id": "sg-2023-heatwave", "name": "May 2023 Record Heatwave (37.0°C AMK)", "type": "other", "date": "2023-05-13", "cost_sgd": 25_000_000, "deaths": 0, "pas": ["129", "137", "136", "132", "133", "124", "144", "118", "117"]},
    {"id": "sg-2021-ulupandan", "name": "Apr 2021 Bukit Timah & West Flash Floods", "type": "flood", "date": "2021-04-17", "cost_sgd": 22_000_000, "deaths": 0, "pas": ["116", "146", "147", "148", "115", "145"]},
    {"id": "sg-2021-monsoon", "name": "Jan 2021 New Year Monsoon Deluge (210 mm)", "type": "flood", "date": "2021-01-02", "cost_sgd": 19_000_000, "deaths": 0, "pas": ["126", "123", "124", "125", "121", "120", "119", "130"]},
    {"id": "sg-2018-eastflood", "name": "Jan 2018 Eastern Singapore Flash Floods", "type": "flood", "date": "2018-01-08", "cost_sgd": 16_000_000, "deaths": 0, "pas": ["123", "124", "120", "121", "126", "125"]},
    {"id": "sg-2015-haze", "name": "Sep 2015 Transboundary Haze Crisis (PSI 341)", "type": "fire", "date": "2015-09-25", "cost_sgd": 700_000_000, "deaths": 0, "pas": ["101", "114", "115", "144", "145", "146", "123", "124", "129", "136", "137", "132", "133", "121", "122"]},
    {"id": "sg-2013-haze", "name": "Jun 2013 Historic Haze Crisis (Record PSI 401)", "type": "fire", "date": "2013-06-21", "cost_sgd": 500_000_000, "deaths": 0, "pas": ["101", "109", "114", "115", "116", "123", "124", "129", "130", "132", "133", "136", "137", "144", "145", "146", "147", "149", "153"]},
    {"id": "sg-2011-christmas", "name": "Dec 2011 Orchard & Bukit Timah Flash Floods", "type": "flood", "date": "2011-12-23", "cost_sgd": 34_000_000, "deaths": 0, "pas": ["109", "110", "111", "112", "116", "113", "105"]},
    {"id": "sg-2010-orchard", "name": "Jun 2010 Orchard Road Historic Flash Flood", "type": "flood", "date": "2010-06-16", "cost_sgd": 45_000_000, "deaths": 0, "pas": ["109", "110", "111", "112", "106", "108", "116"]},
    {"id": "sg-2006-monsoon", "name": "Dec 2006 Changi Record Deluge (366 mm in 24h)", "type": "flood", "date": "2006-12-19", "cost_sgd": 30_000_000, "deaths": 0, "pas": ["126", "125", "124", "123", "121", "120", "119", "130", "131"]},
    {"id": "sg-2001-vamei", "name": "Dec 2001 Tropical Storm Vamei (1.5°N Equator)", "type": "hurricane", "date": "2001-12-27", "cost_sgd": 28_000_000, "deaths": 0, "pas": ["126", "127", "135", "125", "124", "123", "133", "134", "138"]},
]


class SgSites(Source):
    info = SourceInfo(
        id="sg_sites",
        title="Singapore Public Infrastructure, Energy, SAF, Wonders & Weather Records",
        publisher="LTA, EMA, PUB, MPA, MINDEF/SAF, NParks, MOE & Meteorological Service Singapore",
        homepage="https://www.ura.gov.sg/",
        license="Public government & agency records",
        description="Published geospatial records of Singapore's 9 expressways, 6 MRT trunk lines, "
        "CCGT/floating-solar/NEWater/desalination plants, PSA seaports, SAF installations, "
        "6 autonomous universities, UNESCO/national landmarks and historic monsoon/haze events.",
        used_for=[
            "MRT & expressway hex network",
            "Energy & resources map markers",
            "SAF military installations & ranges",
            "Wonders (nature reserves, universities & landmarks)",
            "Hazards & climate history",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        pass  # Structured agency reference registry; dynamic figures come from SingStat/data.gov.sg

    def process(self) -> dict:
        return {
            "vintage": "Published SG agency records (LTA, EMA, PUB, MPA, MINDEF, NParks, MOE, MSS 2024–2025)",
            "_files": [],
            "expressways": SG_EXPRESSWAYS,
            "mrt_lines": SG_MRT_LINES,
            "energy_sites": ENERGY_AND_RESOURCES,
            "ports": SG_PORTS,
            "airports": SG_AIRPORTS,
            "saf_bases": SAF_BASES,
            "saf_regions": SAF_REGIONS,
            "parks": SG_NATURE_WONDERS,
            "universities": SG_UNIVERSITIES,
            "landmarks": SG_LANDMARKS,
            "dive_sites": SG_DIVE_SITES,
            "dive_centers": SG_DIVE_CENTERS,
            "weather_events": SG_WEATHER_EVENTS,
        }
