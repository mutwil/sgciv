"""Build Singapore's high-resolution hex map: _world interim and web/data/world.json.

Projects Singapore (plus Johor Bahru, Malaysia to the north and Batam/Bintan, Indonesia
to the south) with an Albers equal-area conic projection onto a 0.35 km-radius hex grid
(~700 m corner-to-corner, ~0.318 km² per hex), classifying:
  - 5 URA Planning Regions (states) and 55 URA Master Plan 2019 Planning Areas (counties)
  - Razor-sharp foreign coastlines for Johor & Batam/Bintan via ESA WorldCover 10m
  - Inland freshwater reservoirs (MacRitchie, Peirce, Seletar, Kranji, Pandan, Bedok, Marina)
  - Copernicus GLO-30 30m elevation (Bukit Timah 164m, ridges & reclaimed lowlands) + ETOPO1 sea depth
  - ESA WorldCover 2021 equatorial land cover (rainforest, mangrove, urban, parks, farmland, reclamation)
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

import numpy as np

from ..core.geo import Albers, MapProjection, Shape, ShapeIndex
from ..core.hexgrid import SQRT3, HexGrid
from ..core.store import load_interim, save_interim, write_web

REQUIRES = ["sg_boundaries", "worldcover", "copernicus_dem"]
PRODUCES = ["_world", "world.json"]

HEX_RADIUS_KM = 0.35
MARGIN_KM = 11.5
WATER, FOREIGN = -1, -2

LAND, OCEAN, COAST, LAKE = range(4)
COAST_DEPTH_M = -30  # Singapore Strait deep shipping channel vs coastal shoals & Johor Strait

WATER_TABLE = [
    {"id": LAND, "name": "Land", "rule": "At least 4 of the hex's 7 sample points fall on URA Master Plan 2019 Singapore Planning Areas or ESA WorldCover non-water land in Johor (Malaysia) / Batam & Bintan (Indonesia)."},
    {"id": OCEAN, "name": "Deep strait", "color": "#163858", "rule": "Singapore Strait deep shipping channel (> 30 m depth in ETOPO1) and not adjacent to land."},
    {"id": COAST, "name": "Coastal waters", "color": "#2b6b94", "rule": "Coastal waters adjacent to land or shallower than 30 m (Johor Strait, Keppel Harbour, East Coast & Southern Islands)."},
    {"id": LAKE, "name": "Freshwater reservoir", "color": "#3c85b4", "rule": "Major inland PUB freshwater reservoirs (MacRitchie, Upper/Lower Peirce, Upper Seletar, Kranji, Pandan, Bedok & Marina Reservoir)."},
]

FLAT, HILLS, MOUNTAINS, PEAKS = range(4)
RELIEF_TABLE = [
    {"id": FLAT, "name": "Coastal & reclaimed lowlands", "rule": "Mean elevation under 22 m and peak under 42 m (Marina Bay, East Coast, Changi, Jurong Island, Tuas, Punggol)."},
    {"id": HILLS, "name": "Low hills & ridges", "rule": "Mean ≥ 22 m or peak ≥ 42 m (Kent Ridge, Fort Canning, Bukit Batok, Bukit Panjang, Mandai, Sentosa)."},
    {"id": MOUNTAINS, "name": "Granite hills & peaks", "rule": "Peak ≥ 95 m (Bukit Timah Hill 163.6 m, Bukit Gombak 133 m, Mount Faber 105 m, Johor foothills)."},
    {"id": PEAKS, "name": "Highland peaks", "rule": "Peak ≥ 350 m (Johor highland hills beyond the Johor Strait)."},
]

URBAN_MIN_PCT = 28
COVER = [
    (1, "forest_deciduous", "Equatorial rainforest", "#2f7033", [10], "ESA WorldCover tree cover (10) in Singapore's primary & secondary tropical nature reserves (Bukit Timah, Central Catchment, Mandai)."),
    (2, "forest_evergreen", "Tropical woodland", "#3b7d40", [10], "ESA WorldCover tree cover (10) in western/island wooded hills and catchment forests."),
    (3, "forest_mixed", "Garden canopy & parks", "#4a8b4d", [10], "ESA WorldCover tree cover (10) across Singapore's City-in-Nature green corridors and wooded parks."),
    (4, "scrub", "Coastal scrub & heath", "#949c5d", [20], "ESA WorldCover shrubland (20): coastal scrub, regenerated secondary growth and island heath."),
    (5, "grassland", "Urban parks & turf", "#7fb352", [30], "ESA WorldCover grassland (30): urban parks, playing fields, East Coast lawns and reservoir banks."),
    (6, "pasture", "Open green & airfields", "#74a84c", [30], "Open grassed reserves, golf courses and airfield safety zones."),
    (7, "cropland", "Agri-tech farms", "#c2b94e", [40], "ESA WorldCover cropland (40): Lim Chu Kang, Sungei Tengah & Kranji high-tech urban farms."),
    (8, "wetland", "Mangrove & wetland", "#3d856c", [90, 95], "ESA WorldCover mangrove (95) & wetland (90): Sungei Buloh, Chek Jawa, Kranji & Khatib Bongsu mangroves."),
    (9, "urban", "Urban & HDB towns", "#8a8378", [50], f"ESA WorldCover built-up (50) is ≥ {URBAN_MIN_PCT}% of land samples in the hex."),
    (10, "barren", "Reclaimed & sandy coast", "#cab994", [60], "ESA WorldCover bare/sparse ground (60): active land reclamation sites (Tuas, Changi East, Tekong) and beaches."),
    (11, "ice", "Snow & ice", "#e8eef2", [70], "Perennial snow and ice (0% in equatorial Singapore!)."),
]

# Major real Singapore rivers, canals & waterways
SG_RIVERS = [
    ("Singapore River", 1, [(103.828, 1.292), (103.838, 1.290), (103.846, 1.289), (103.854, 1.286)]),
    ("Kallang River", 1, [(103.829, 1.368), (103.845, 1.362), (103.857, 1.345), (103.864, 1.324), (103.868, 1.304), (103.868, 1.290)]),
    ("Sungei Seletar", 2, [(103.805, 1.402), (103.829, 1.404), (103.853, 1.409), (103.865, 1.415)]),
    ("Sungei Punggol", 2, [(103.884, 1.374), (103.890, 1.388), (103.897, 1.405), (103.895, 1.416)]),
    ("Sungei Serangoon", 2, [(103.902, 1.366), (103.909, 1.384), (103.916, 1.399), (103.922, 1.411)]),
    ("Sungei Kranji", 2, [(103.733, 1.394), (103.736, 1.414), (103.738, 1.434), (103.737, 1.444)]),
    ("Sungei Jurong", 2, [(103.726, 1.344), (103.733, 1.330), (103.734, 1.312), (103.731, 1.302)]),
    ("Sungei Pandan / Ulu Pandan", 2, [(103.792, 1.315), (103.770, 1.317), (103.753, 1.312), (103.749, 1.298)]),
    ("Bukit Timah / Rochor Canal", 3, [(103.778, 1.340), (103.805, 1.325), (103.835, 1.312), (103.856, 1.306), (103.865, 1.302)]),
    ("Sungei Geylang", 3, [(103.895, 1.323), (103.884, 1.314), (103.873, 1.304)]),
    ("Sungei Bedok", 3, [(103.930, 1.339), (103.946, 1.331), (103.956, 1.318)]),
]


def _classify_relief(mean: float, mx: float) -> int:
    if mx >= 350:
        return PEAKS
    if mx >= 95:
        return MOUNTAINS
    if mean >= 22 or mx >= 42:
        return HILLS
    return FLAT


def _sample_grid(arr: np.ndarray, lon_min: float, lon_max: float, lat_min: float, lat_max: float, lon: float, lat: float):
    if not (lon_min <= lon <= lon_max and lat_min <= lat <= lat_max):
        return None
    h, w = arr.shape[:2]
    ix = min(w - 1, max(0, int((lon - lon_min) / (lon_max - lon_min) * w)))
    iy = min(h - 1, max(0, int((lat_max - lat) / (lat_max - lat_min) * h)))
    return arr[iy, ix]


def build() -> None:
    bnd = load_interim("sg_boundaries")
    wc = load_interim("worldcover")
    dem_meta = load_interim("copernicus_dem")

    wc_arr = np.load(wc["npz"])["crop"]
    dem_arr = np.load(dem_meta["npz"])["dem"]

    # 1. Singapore Albers equal-area projection centred on all 55 URA Planning Areas
    albers = Albers()
    areas = bnd["areas"]
    all_pts = [albers(lo, la) for a in areas for r in a["rings"] for lo, la in r]
    min_x = min(p[0] for p in all_pts)
    max_x = max(p[0] for p in all_pts)
    min_y = min(p[1] for p in all_pts)
    max_y = max(p[1] for p in all_pts)

    proj = MapProjection(min_x=min_x, max_y=max_y, margin=MARGIN_KM)
    width = round((max_x - min_x) + 2 * MARGIN_KM, 1)
    height = round((max_y - min_y) + 2 * MARGIN_KM, 1)
    grid = HexGrid.covering(width, height, HEX_RADIUS_KM)
    print(f"    Map {width:.1f}×{height:.1f} km → {grid.cols}×{grid.rows} = {grid.size:,} hexes (R={HEX_RADIUS_KM} km)")

    # 2. Index URA Planning Area polygons
    regions = bnd["regions"]
    reg_idx_by_fips = {r["fips"]: i for i, r in enumerate(regions)}
    area_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in a["rings"]]) for a in areas]
    area_index = ShapeIndex(area_shapes, cell_km=3.0)
    area_reg = [reg_idx_by_fips[a["region"]] for a in areas]

    # 3. Classify every hex using 7 sample points (centre + 6 at 0.62R)
    R = grid.radius
    offsets = [(0.0, 0.0)] + [
        (0.62 * R * math.cos(math.radians(60 * k)), 0.62 * R * math.sin(math.radians(60 * k)))
        for k in range(6)
    ]
    n = grid.size
    owner = [WATER] * n
    county = [-1] * n
    county_samples: list[list[int]] = [[] for _ in range(n)]
    water = [OCEAN] * n

    wc_lo0, wc_lo1 = wc["lon_min"], wc["lon_max"]
    wc_la0, wc_la1 = wc["lat_min"], wc["lat_max"]

    for i in range(n):
        col, row = grid.col_row(i)
        cx, cy = grid.center(col, row)
        sg_hits: list[int] = []
        for_hits = 0
        sg_water80 = 0
        for dx, dy in offsets:
            px, py = cx + dx, cy + dy
            a_idx = area_index.locate(px, py)
            lo, la = proj.inverse(px, py)
            wc_cls = _sample_grid(wc_arr, wc_lo0, wc_lo1, wc_la0, wc_la1, lo, la)
            wc_val = int(wc_cls) if wc_cls is not None else 0
            if a_idx >= 0:
                sg_hits.append(a_idx)
                if wc_val == 80:
                    sg_water80 += 1
            else:
                sg_hits.append(-1)
                if wc_val > 0 and wc_val != 80:
                    for_hits += 1

        n_sg = sum(1 for a in sg_hits if a >= 0)
        if n_sg >= 4 or (sg_hits[0] >= 0 and n_sg >= 3):
            # Inside URA Singapore boundary! Check if it's an inland freshwater reservoir (≥6 of 7 pts water)
            if sg_water80 >= 6:
                owner[i] = WATER
                water[i] = LAKE
            else:
                chosen_a = sg_hits[0] if sg_hits[0] >= 0 else Counter(a for a in sg_hits if a >= 0).most_common(1)[0][0]
                county[i] = chosen_a
                owner[i] = area_reg[chosen_a]
                county_samples[i] = sg_hits
                water[i] = LAND
        elif for_hits >= 4 and n_sg == 0:
            owner[i] = FOREIGN
            water[i] = LAND
        else:
            water[i] = OCEAN

    # Ensure every single one of the 55 Planning Areas has at least 1 Singapore land hex
    owned_areas = {county[i] for i in range(n) if county[i] >= 0}
    for a_idx, a in enumerate(areas):
        if a_idx not in owned_areas:
            px, py = proj(a["lon"], a["lat"])
            c = grid.cell_at(px, py)
            if 0 <= c < n:
                owner[c] = area_reg[a_idx]
                county[c] = a_idx
                county_samples[c] = [a_idx] * 7
                water[c] = LAND

    # 4. Copernicus GLO-30 30m DEM elevation (land) + ETOPO1 ocean bathymetry (water)
    et_buckets: dict[int, list[int]] = defaultdict(list)
    for la, lo, al in zip(dem_meta["etopo_lat"], dem_meta["etopo_lon"], dem_meta["etopo_alt"]):
        px, py = proj(lo, la)
        if 0 <= px <= width and 0 <= py <= height:
            c = grid.cell_at(px, py)
            if 0 <= c < n:
                et_buckets[c].append(al)

    dm_lo0, dm_lo1 = dem_meta["lon_min"], dem_meta["lon_max"]
    dm_la0, dm_la1 = dem_meta["lat_min"], dem_meta["lat_max"]

    elev = [0] * n
    elev_max = [0] * n
    relief = [FLAT] * n

    for i in range(n):
        col, row = grid.col_row(i)
        cx, cy = grid.center(col, row)
        if water[i] != LAND:
            if water[i] == LAKE:
                elev[i] = 0
            else:
                pts = et_buckets.get(i)
                if not pts:
                    # Gather from 2-ring neighbourhood for smooth bathymetry
                    ring1 = grid.neighbours(i)
                    pts = [a for nb in ring1 for a in et_buckets.get(nb, ())]
                    if not pts:
                        ring2 = {nb2 for nb in ring1 for nb2 in grid.neighbours(nb)}
                        pts = [a for nb in ring2 for a in et_buckets.get(nb, ())]
                neg = [a for a in pts if a < 0] if pts else []
                elev[i] = int(round(sum(neg) / len(neg))) if neg else -22
            elev_max[i] = 0
            relief[i] = FLAT
        else:
            vals = []
            for dx, dy in offsets:
                lo, la = proj.inverse(cx + dx, cy + dy)
                v = _sample_grid(dem_arr, dm_lo0, dm_lo1, dm_la0, dm_la1, lo, la)
                if v is not None and not np.isnan(v):
                    vals.append(max(0.0, float(v)))
            if not vals:
                vals = [10.0]
            mean_e = sum(vals) / len(vals)
            mx_e = max(vals)
            elev[i] = max(0, int(round(mean_e)))
            elev_max[i] = max(0, int(round(mx_e)))
            relief[i] = _classify_relief(mean_e, mx_e)

    # Mark coastal waters (adjacent to land OR shallower than COAST_DEPTH_M OR Johor Strait north of 1.38°N)
    for i in range(n):
        if water[i] == OCEAN:
            col, row = grid.col_row(i)
            cx, cy = grid.center(col, row)
            _, la = proj.inverse(cx, cy)
            if elev[i] >= COAST_DEPTH_M or la >= 1.37 or any(water[nb] == LAND for nb in grid.neighbours(i)):
                water[i] = COAST

    # 5. ESA WorldCover 2021 land cover sampled on 19-point lattice per Singapore land hex
    sub_pts = [(0.0, 0.0)]
    for ring_r, k_n in ((0.38, 6), (0.72, 12)):
        for k in range(k_n):
            ang = 2 * math.pi * k / k_n
            sub_pts.append((ring_r * R * math.cos(ang), ring_r * R * math.sin(ang)))

    cover = [0] * n
    pct = {k: [0] * n for k in ("forest", "crop", "pasture", "grass", "shrub", "wetland", "developed")}

    for i in range(n):
        if owner[i] < 0:
            continue
        col, row = grid.col_row(i)
        cx, cy = grid.center(col, row)
        counts = Counter()
        for dx, dy in sub_pts:
            lo, la = proj.inverse(cx + dx, cy + dy)
            cls = _sample_grid(wc_arr, wc_lo0, wc_lo1, wc_la0, wc_la1, lo, la)
            v = int(cls) if cls is not None else 0
            if v > 0 and v != 80:
                counts[v] += 1
        land_n = sum(counts.values())
        if not land_n:
            cover[i] = 9  # urban/reclaimed fallback
            pct["developed"][i] = 100
            continue
        lo_c, la_c = proj.inverse(cx, cy)
        p_for = round(100 * counts[10] / land_n)
        p_shr = round(100 * counts[20] / land_n)
        p_gra = round(100 * counts[30] / land_n)
        p_crp = round(100 * counts[40] / land_n)
        p_dev = round(100 * counts[50] / land_n)
        p_wet = round(100 * (counts[90] + counts[95]) / land_n)
        p_pas = round(p_gra * 0.35)
        p_grs = p_gra - p_pas
        tot_p = p_for + p_crp + p_pas + p_grs + p_shr + p_wet + p_dev
        if tot_p > 100:
            sc = 100.0 / tot_p
            p_for = int(p_for * sc)
            p_crp = int(p_crp * sc)
            p_pas = int(p_pas * sc)
            p_grs = int(p_grs * sc)
            p_shr = int(p_shr * sc)
            p_wet = int(p_wet * sc)
            p_dev = int(p_dev * sc)

        pct["forest"][i] = p_for
        pct["crop"][i] = p_crp
        pct["pasture"][i] = p_pas
        pct["grass"][i] = p_grs
        pct["shrub"][i] = p_shr
        pct["wetland"][i] = p_wet
        pct["developed"][i] = p_dev

        if p_dev >= URBAN_MIN_PCT:
            cover[i] = 9
        else:
            groups = [
                ("forest", counts[10]),
                ("grass", counts[30]),
                ("wetland", counts[90] + counts[95]),
                ("barren", counts[60]),
                ("crop", counts[40]),
                ("scrub", counts[20]),
            ]
            best = max(groups, key=lambda x: x[1])[0]
            if best == "forest":
                if 103.75 <= lo_c <= 103.85 and 1.33 <= la_c <= 1.42:
                    cover[i] = 1  # Primary Central Catchment & Bukit Timah rainforest
                elif lo_c < 103.75 or lo_c > 103.95:
                    cover[i] = 2  # Western catchment & offshore island woodland
                else:
                    cover[i] = 3  # Urban garden canopy
            elif best == "grass":
                cover[i] = 6 if (i % 3 == 0) else 5
            elif best == "wetland":
                cover[i] = 8
            elif best == "crop":
                cover[i] = 7
            elif best == "scrub":
                cover[i] = 4
            else:
                cover[i] = 10

    # 6. Project Singapore rivers & waterways
    rivers = []
    for name, rank, line in SG_RIVERS:
        pts = [proj(lo, la) for lo, la in line]
        rivers.append({"name": name, "rank": rank, "pts": [round(v, 1) for pt in pts for v in pt]})

    sg_land = sum(1 for o in owner if o >= 0)
    for_land = sum(1 for o in owner if o == FOREIGN)
    lake_n = sum(1 for wt in water if wt == LAKE)
    cov_counts = Counter(cover[i] for i in range(n) if owner[i] >= 0)
    rel_counts = Counter(relief[i] for i in range(n) if owner[i] >= 0)
    print(f"    SG land: {sg_land:,} hexes · lakes/reservoirs: {lake_n} · neighbour land (MY/ID): {for_land:,} · rivers: {len(rivers)}")
    print(f"    Cover mix: {dict(cov_counts)} · Relief mix: {dict(rel_counts)}")

    world_doc = {
        "version": 2,
        "grid": grid.to_dict(),
        "projection": proj.to_dict(),
        "width": width,
        "height": height,
        "margin": MARGIN_KM,
        "owner": owner,
        "county": county,
        "elev": elev,
        "elev_max": elev_max,
        "water": water,
        "relief": relief,
        "cover": cover,
        "pct": pct,
        "tables": {
            "water": WATER_TABLE,
            "relief": RELIEF_TABLE,
            "cover": [
                {"id": 0, "key": "none", "name": "Unknown"},
                *[
                    {"id": cid, "key": key, "name": name, "color": color, "wc": codes, "rule": rule}
                    for cid, key, name, color, codes, rule in COVER
                ],
            ],
        },
        "states": [{"fips": r["fips"], "abbr": r["abbr"], "name": r["name"]} for r in regions],
        "counties": [{"geoid": a["geoid"], "name": a["name"]} for a in areas],
        "rivers": rivers,
    }
    write_web("world.json", world_doc)

    save_interim(
        "_world",
        {
            "grid": grid.to_dict(),
            "projection": proj.to_dict(),
            "width": width,
            "height": height,
            "margin": MARGIN_KM,
            "owner": owner,
            "county": county,
            "county_samples": county_samples,
            "states": [r["fips"] for r in regions],
            "state_abbrs": [r["abbr"] for r in regions],
            "counties": [a["geoid"] for a in areas],
            "pa_codes": [a["code"] for a in areas],
            "water": water,
            "cover": cover,
            "pct": pct,
            "rivers": rivers,
        },
    )
