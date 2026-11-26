"""Official Singapore geospatial boundaries & amenities from data.gov.sg:
  - URA Master Plan 2019 Planning Area Boundary (No Sea) — 55 exact Planning Areas & 5 Regions
  - NEA Hawker Centres (GeoJSON) — ~114–129 public hawker centres across Singapore
  - NParks Parks & Nature Reserves (GeoJSON) — ~400+ parks & green nodes
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from ..core.geo import geojson_rings
from ..core.sg_meta import PLANNING_AREAS, REGIONS, normalize_pa_code
from ..core.source import Source, SourceInfo

POLL_BASE = "https://api-open.data.gov.sg/v1/public/api/datasets/{ds}/poll-download"
DATASETS = [
    ("d_4765db0e87b9c86336792efe8a1f7a66", "ura_mp19_planning_areas.geojson"),
    ("d_4a086da0a5553be1d89383cd90d07ecd", "nea_hawker_centres.geojson"),
    ("d_0542d48f0991541706b58059381a6eca", "nparks_parks.geojson"),
]


def _extract_kml_field(props: dict, field: str) -> str:
    if field in props and props[field] is not None:
        return str(props[field]).strip()
    desc = props.get("Description") or ""
    m = re.search(rf"<th>{re.escape(field)}</th>\s*<td>([^<]*)</td>", desc, re.IGNORECASE)
    return m.group(1).strip() if m else ""


class SgBoundaries(Source):
    info = SourceInfo(
        id="sg_boundaries",
        title="URA Master Plan 2019 Planning Areas, NEA Hawker Centres & NParks Parks",
        publisher="Urban Redevelopment Authority (URA), NEA & NParks via data.gov.sg",
        homepage="https://data.gov.sg/",
        license="Singapore Open Data Licence v1.0",
        description="Official polygon boundaries for all 55 Singapore Planning Areas across 5 Planning Regions, "
        "plus point locations of NEA public hawker centres and NParks parks.",
        used_for=[
            "Singapore hex map coastline & Planning Area boundaries",
            "5 URA Planning Regions",
            "Hawker centre & park counts per Planning Area",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        for idx, (ds, fname) in enumerate(DATASETS):
            dest = self.raw_dir / fname
            if dest.exists() and dest.stat().st_size > 0 and not force:
                continue
            if idx > 0:
                time.sleep(3.0)  # respect data.gov.sg poll-download rate limit
            poll_fn = f"_poll_{ds}.json"
            p_poll = self.download(POLL_BASE.format(ds=ds), poll_fn, force=True, timeout=60)
            poll_doc = json.loads(p_poll.read_text(encoding="utf-8"))
            url = (poll_doc.get("data") or {}).get("url")
            if not url:
                raise RuntimeError(f"data.gov.sg poll-download returned no URL for {ds}: {poll_doc}")
            self.download(url, fname, force=force, timeout=120)

    def process(self) -> dict:
        # 1. URA Master Plan 2019 Planning Areas
        ura_doc = json.loads((self.raw_dir / "ura_mp19_planning_areas.geojson").read_text(encoding="utf-8"))
        areas_by_code: dict[str, dict] = {}
        for feat in ura_doc["features"]:
            props = feat.get("properties") or {}
            pa_name = _extract_kml_field(props, "PLN_AREA_N")
            code = normalize_pa_code(pa_name)
            if not code or code not in PLANNING_AREAS:
                print(f"    ! Unmatched URA Planning Area: {pa_name!r}")
                continue
            rfips, ura_nm, disp_nm, rep_lon, rep_lat = PLANNING_AREAS[code]
            rings = geojson_rings(feat.get("geometry"))
            if code not in areas_by_code:
                areas_by_code[code] = {
                    "code": code,
                    "geoid": f"70{int(code):03d}",
                    "region": rfips,
                    "ura_name": ura_nm,
                    "name": disp_nm,
                    "lon": rep_lon,
                    "lat": rep_lat,
                    "rings": [],
                }
            areas_by_code[code]["rings"].extend(rings)

        # Ensure exact sorted list of all 55 Planning Areas
        areas_list = [areas_by_code[c] for c in sorted(areas_by_code)]

        # 2. NEA Hawker Centres
        hawkers = []
        hc_doc = json.loads((self.raw_dir / "nea_hawker_centres.geojson").read_text(encoding="utf-8"))
        for feat in hc_doc["features"]:
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Point":
                continue
            lon, lat = float(geom["coordinates"][0]), float(geom["coordinates"][1])
            props = feat.get("properties") or {}
            name = props.get("NAME") or _extract_kml_field(props, "NAME") or "Hawker Centre"
            status = props.get("STATUS") or _extract_kml_field(props, "STATUS") or "Existing"
            if "proposed" in status.lower():
                continue
            hawkers.append({"name": name, "lon": round(lon, 5), "lat": round(lat, 5), "status": status})

        # 3. NParks Parks
        parks = []
        pk_doc = json.loads((self.raw_dir / "nparks_parks.geojson").read_text(encoding="utf-8"))
        for feat in pk_doc["features"]:
            geom = feat.get("geometry") or {}
            if geom.get("type") != "Point":
                continue
            lon, lat = float(geom["coordinates"][0]), float(geom["coordinates"][1])
            props = feat.get("properties") or {}
            name = props.get("NAME") or _extract_kml_field(props, "NAME") or "Park"
            parks.append({"name": name, "lon": round(lon, 5), "lat": round(lat, 5)})

        print(f"    {len(areas_list)} URA Planning Areas · {len(hawkers)} NEA hawker centres · {len(parks)} NParks parks")
        return {
            "vintage": "URA Master Plan 2019 (No Sea) · NEA Hawker Centres · NParks Parks",
            "_files": [fn for _, fn in DATASETS],
            "regions": REGIONS,
            "areas": areas_list,
            "hawkers": hawkers,
            "parks": parks,
        }
